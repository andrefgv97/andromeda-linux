"""El servicio del Modo Estudio («andromeda-estudio servir», andromeda-estudio.service).

Mientras corre, sostiene todo lo que hace falta para grabar sin interrupciones:

  buffer      PipeWire trabaja con pocas muestras (clock.force-quantum)
  energía     el procesador al máximo (la misma vía que el modo de energía de Plasma)
  despierto   el procesador no entra en sus sueños profundos (/dev/cpu_dma_latency)
  avisos      No molestar
  pantalla    ni se apaga, ni se bloquea, ni se suspende el equipo
  actualizar  las actualizaciones automáticas esperan

Nada se cambia de forma permanente: cada cosa se le pide prestada a quien la maneja y se
devuelve al apagar. Si este programa se cierra de golpe, el sistema las recupera solo,
porque van atadas a su conexión; el buffer lo regresa «andromeda-estudio soltar», que
systemd corre siempre al final.

Además cuenta los cortes de audio (pw-top) y publica cómo va en la carpeta de la sesión.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import signal
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

from . import comun, estudio, ocupado
from .comun import t

# El procesador puede descansar, pero solo en los modos de los que despierta en menos de
# esto. Con 0 no descansaría nunca: más calor y los ventiladores sonando en tu grabación.
MICROSEGUNDOS = 20
ACTUALIZADOR = "uupd.service"            # el de Bazzite; en ARM no existe y basta la condición


def carpeta_marca():
    """La carpeta que systemd crea al encender y borra al apagar (RuntimeDirectory)."""
    ruta = os.environ.get("RUNTIME_DIRECTORY", "").split(":")[0]
    return Path(ruta) if ruta else Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}") / "andromeda-estudio"


def metadatos(clave, valor=None):
    """Lee o cambia un ajuste vivo de PipeWire. Al leer devuelve su valor como texto."""
    orden = ["pw-metadata", "-n", "settings", "0", clave]
    if valor is not None:
        orden.append(str(valor))
    try:
        hecho = subprocess.run(orden, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if valor is not None:
        return hecho.returncode == 0 or None
    for linea in hecho.stdout.splitlines():
        if f"key:'{clave}'" in linea:
            return linea.split("value:'", 1)[1].split("'", 1)[0]
    return None


def actualizador(*orden):
    """systemctl con el actualizador de Bazzite. Su regla de polkit deja manejarlo sin contraseña."""
    try:
        return subprocess.run(["systemctl", "--no-ask-password", *orden, ACTUALIZADOR], capture_output=True,
                              text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None


class Servicio(dbus.service.Object):
    def __init__(self):
        self.pedido = estudio.ajustes()["buffer"]
        self.desde = time.time()
        self.puesto = {"buffer": False, "energia": False, "despierto": False, "avisos": False, "bloqueo": False, "suspension": False}
        self.esperando = set()           # lo que se pidió y todavía no contestan
        self.ficha = None                # el número del préstamo de energía
        self.candado = threading.Lock()
        self.cortes = estudio.Cortes()
        self.total = 0                   # cortes desde que se encendió
        self.ultimo = 0.0
        self.culpable = ""
        self.racha = 0                   # segundos seguidos con sonido y sin cortes
        guardado = comun.leer_json(self._ruta_record())
        self.guardado = guardado.get("racha", 0) if isinstance(guardado, dict) else 0
        self.record = self.guardado      # la racha más larga de siempre
        self.cuadro = {}
        self.interfaz = ""
        self.graba = False
        self.oyente = None
        self.renglones = []
        self.cerrando = False
        self.manija = None
        self.bucle = GLib.MainLoop()
        self.sesion = dbus.SessionBus()
        self.sistema = None

    @staticmethod
    def _ruta_record():
        return comun.carpeta_estado() / "estudio.json"

    # ── Poner ────────────────────────────────────────────────────────────────
    def poner_buffer(self):
        self.puesto["buffer"] = bool(metadatos("clock.force-quantum", estudio.buffer_real(self.pedido)))

    def sostener_despierto(self):
        try:
            self.manija = os.open("/dev/cpu_dma_latency", os.O_WRONLY | os.O_CLOEXEC)
            os.write(self.manija, struct.pack("i", MICROSEGUNDOS))
            self.puesto["despierto"] = True
        except OSError:
            self.puesto["despierto"] = False     # sin permiso, o este equipo no lo tiene

    def _pedir(self, clave, bus, nombre, objeto, metodo, *argumentos, al_lograr=None):
        """Pide algo sin quedarse esperando: si un servicio tarda, el modo ya está encendido."""
        def listo(respuesta=None):
            self.puesto[clave] = True
            self.esperando.discard(clave)
            if al_lograr:
                al_lograr(respuesta)

        def fallo(error):
            self.puesto[clave] = False
            self.esperando.discard(clave)
            print(f"{nombre}.{metodo}: {error}", file=sys.stderr, flush=True)
        self.esperando.add(clave)
        try:
            remoto = bus.get_object(nombre, objeto, introspect=False, follow_name_owner_changes=True)
            dbus.Interface(remoto, nombre).get_dbus_method(metodo)(*argumentos, reply_handler=listo, error_handler=fallo, timeout=20)
        except dbus.DBusException as error:
            fallo(error)

    def pedir_energia(self):
        nombre = "org.freedesktop.UPower.PowerProfiles"
        self._pedir("energia", self.sistema, nombre, "/org/freedesktop/UPower/PowerProfiles", "HoldProfile",
                    "performance", t("Modo Estudio", "Studio Mode"), "andromeda-estudio",
                    al_lograr=lambda ficha: setattr(self, "ficha", int(ficha)))

    def soltaron_energia(self, ficha):
        """Alguien eligió otro modo de energía a mano mientras tanto: manda la persona."""
        if self.ficha is not None and int(ficha) == self.ficha:
            self.puesto["energia"] = False

    def pedir_avisos(self):
        self._pedir("avisos", self.sesion, "org.freedesktop.Notifications", "/org/freedesktop/Notifications", "Inhibit",
                    "andromeda-estudio", t("Modo Estudio", "Studio Mode"), dbus.Dictionary({}, signature="sv"))

    def pedir_bloqueo(self):
        self._pedir("bloqueo", self.sesion, "org.freedesktop.ScreenSaver", "/org/freedesktop/ScreenSaver", "Inhibit",
                    "Andromeda", t("Modo Estudio: para que no se corte tu toma", "Studio Mode: so your take is not interrupted"))

    def pedir_suspension(self):
        self._pedir("suspension", self.sesion, "org.freedesktop.PowerManagement.Inhibit", "/org/freedesktop/PowerManagement/Inhibit",
                    "Inhibit", "Andromeda", t("Modo Estudio: para que no se corte tu toma", "Studio Mode: so your take is not interrupted"))

    def cuidar(self, bus, nombre, pedir):
        """Lo pide ahora y otra vez si quien lo maneja se reinicia (Plasma, por ejemplo)."""
        pedir()
        visto = []

        def cambio(dueno):
            if visto and dueno and dueno != visto[-1]:
                GLib.timeout_add(1500, lambda: pedir() and False)
            visto.append(dueno)
        bus.watch_name_owner(nombre, cambio)

    # ── Contar ───────────────────────────────────────────────────────────────
    def escuchar(self):
        """Sigue a pw-top. Si PipeWire se reinicia, vuelve a poner el buffer y sigue contando."""
        if self.cerrando:
            return False
        self.renglones = []
        self.cortes = estudio.Cortes()
        try:
            self.oyente = subprocess.Popen(estudio.PW_TOP, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                           stderr=subprocess.DEVNULL, text=True, bufsize=1, errors="replace")
        except OSError:
            return False
        self.poner_buffer()
        threading.Thread(target=self._leer, args=(self.oyente,), daemon=True).start()
        return False

    def _leer(self, proceso):
        for linea in proceso.stdout:
            if estudio.es_encabezado(linea):
                renglones, self.renglones = self.renglones, []
                self.anotar(renglones)
            else:
                r = estudio.leer_renglon(linea)
                if r:
                    self.renglones.append(r)
        proceso.wait()
        if not self.cerrando:
            GLib.timeout_add(2000, self.escuchar)

    def anotar(self, renglones):
        """Un cuadro de pw-top: un segundo. Los de la prueba de sonido no van a tu cuenta."""
        with self.candado:
            c = self.cortes.cuadro(renglones)
            self.cuadro = c
            if estudio.ruta_prueba().exists():
                return
            if c["cortes"]:
                self.total += c["cortes"]
                self.ultimo = time.time()
                self.culpable = c["culpable"]
                self.racha = 0
            elif c["suena"]:
                self.racha += 1
                self.record = max(self.record, self.racha)

    def asomarse(self):
        """Cada cinco segundos: qué interfaz es y si algo está grabando."""
        while not self.cerrando:
            lista = estudio.nodos()
            tarjetas = estudio.interfaces(lista)
            graba = ocupado.grabando(lista)
            conductor = self.cuadro.get("conductor", "")
            esta = next((i for i in tarjetas if conductor in i["nodos"]), tarjetas[0] if tarjetas else None)
            with self.candado:
                self.interfaz, self.graba = esta["nombre"] if esta else "", graba
            time.sleep(5)

    # ── Decir cómo va ────────────────────────────────────────────────────────
    def estado(self):
        with self.candado:
            c = self.cuadro
            buffer = c.get("buffer") or estudio.buffer_real(self.pedido)
            tasa = c.get("tasa") or estudio.TASA
            return {"activo": True, "desde": self.desde, "pedido": self.pedido, "buffer": buffer, "tasa": tasa,
                    "ms": estudio.milisegundos(buffer, tasa), "virtual": estudio.maquina_virtual(), "suena": c.get("suena", False),
                    "carga": round(100 * c.get("carga", 0.0)), "cortes": self.total, "ultimo": self.ultimo,
                    "culpable": self.culpable, "racha": self.racha, "record": self.record,
                    "interfaz": self.interfaz, "graba": self.graba, "puesto": dict(self.puesto),
                    "esperando": sorted(self.esperando)}

    def publicar(self):
        try:
            comun.escribir_json(estudio.ruta_estado(), self.estado())
        except OSError:
            pass
        return not self.cerrando

    @dbus.service.method(estudio.NOMBRE_BUS, in_signature="i", out_signature="s")
    def Buffer(self, muestras):
        """Cambia el buffer sin apagar el modo."""
        if int(muestras) in estudio.BUFFERS:
            self.pedido = int(muestras)
            self.poner_buffer()
            self.publicar()
        return json.dumps(self.estado(), ensure_ascii=False)

    # ── Vida ─────────────────────────────────────────────────────────────────
    def servir(self):
        marca = carpeta_marca()
        marca.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Lo que tuviera PipeWire antes (casi siempre 0: que cada app pida lo suyo).
        anterior = metadatos("clock.force-quantum") or "0"
        (marca / "anterior").write_text(anterior if anterior.isdigit() else "0")
        # Con esta marca, las actualizaciones automáticas esperan (ConditionPathExistsGlob).
        (marca / "activo").touch()
        hecho = actualizador("is-active")
        if hecho and hecho.stdout.strip() in ("active", "activating"):
            (marca / "detenida").touch()
            actualizador("stop", "--no-block")

        try:
            self.sistema = dbus.SystemBus()
            self.cuidar(self.sistema, "org.freedesktop.UPower.PowerProfiles", self.pedir_energia)
            self.sistema.add_signal_receiver(self.soltaron_energia, "ProfileReleased", "org.freedesktop.UPower.PowerProfiles")
        except dbus.DBusException:
            pass
        self.sostener_despierto()
        self.cuidar(self.sesion, "org.freedesktop.Notifications", self.pedir_avisos)
        self.cuidar(self.sesion, "org.freedesktop.ScreenSaver", self.pedir_bloqueo)
        self.cuidar(self.sesion, "org.freedesktop.PowerManagement.Inhibit", self.pedir_suspension)
        self.escuchar()
        threading.Thread(target=self.asomarse, daemon=True).start()
        self.publicar()
        GLib.timeout_add_seconds(1, self.publicar)
        for senal in (signal.SIGTERM, signal.SIGINT):
            GLib.unix_signal_add(GLib.PRIORITY_HIGH, senal, self.bucle.quit)

        # Tomar el nombre es lo último: para systemd, para el fondo de pantalla y para el
        # widget, el Modo Estudio está encendido mientras este nombre tenga dueño.
        nombre = dbus.service.BusName(estudio.NOMBRE_BUS, self.sesion, do_not_queue=True)
        dbus.service.Object.__init__(self, nombre, estudio.OBJETO)
        try:
            self.bucle.run()
        finally:
            self.cerrando = True
            if self.oyente and self.oyente.poll() is None:
                self.oyente.terminate()
            if self.record > self.guardado:
                comun.escribir_json(self._ruta_record(), {"racha": self.record, "cuando": time.time()})
            estudio.ruta_estado().unlink(missing_ok=True)


def saltada(desde):
    """¿Al actualizador le tocó correr mientras el modo estaba encendido y la condición lo detuvo?"""
    hecho = actualizador("show", "--timestamp=unix", "--property=ConditionResult,ConditionTimestamp")
    if not desde or hecho is None or hecho.returncode != 0:
        return False
    datos = dict(linea.split("=", 1) for linea in hecho.stdout.splitlines() if "=" in linea)
    cuando = datos.get("ConditionTimestamp", "").lstrip("@").split(".")[0]
    return datos.get("ConditionResult") == "no" and cuando.isdigit() and int(cuando) >= int(desde)


def soltar():
    """Lo corre systemd al terminar el servicio, también si se cerró de golpe."""
    marca = carpeta_marca()
    try:
        anterior = (marca / "anterior").read_text().strip()
        desde = (marca / "activo").stat().st_mtime
    except OSError:
        anterior, desde = "0", 0
    metadatos("clock.force-quantum", anterior if anterior.isdigit() else "0")
    estudio.ruta_estado().unlink(missing_ok=True)
    (marca / "activo").unlink(missing_ok=True)
    # Si por el Modo Estudio se detuvo o se saltó una actualización, se retoma.
    if (marca / "detenida").exists() or saltada(desde):
        actualizador("start", "--no-block")


def servir():
    DBusGMainLoop(set_as_default=True)
    Servicio().servir()
