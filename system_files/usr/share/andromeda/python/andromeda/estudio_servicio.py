"""El servicio del Modo Estudio («andromeda-estudio servir», andromeda-estudio.service).

Mientras corre, sostiene todo lo que hace falta para grabar sin interrupciones:

  buffer      PipeWire trabaja con pocas muestras (clock.force-quantum)
  energía     el procesador al máximo (la misma vía que el modo de energía de Plasma)
  despierto   el procesador no entra en sus sueños profundos (/dev/cpu_dma_latency)
  avisos      No molestar
  pantalla    ni se apaga, ni se bloquea, ni se suspende el equipo
  actualizar  las actualizaciones automáticas esperan
  fusible     si hay un modelo de IA en la memoria y se acaba, cae él y no tu toma (fusible.py)

Nada se cambia de forma permanente: cada cosa se pide prestada (ver prestado.py) y se
devuelve al apagar, también si este programa se cierra de golpe. El buffer lo regresa
«andromeda-estudio soltar», que systemd corre siempre al final.

Además cuenta los cortes de audio (pw-top) y publica cómo va en la carpeta de la sesión.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import signal
import struct
import subprocess
import threading
import time

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

from . import comun, estudio, fusible, ocupado, prestado
from .prestado import metadatos
from .comun import t

# El procesador puede descansar, pero solo en los modos de los que despierta en menos de
# esto. Con 0 no descansaría nunca: más calor y los ventiladores sonando en tu grabación.
MICROSEGUNDOS = 20
CARPETA = "andromeda-estudio"


class Servicio(prestado.Prestamos, dbus.service.Object):
    MODO = ("Modo Estudio", "Studio Mode")
    QUIEN = "andromeda-estudio"
    RAZON = ("Modo Estudio: para que no se corte tu toma", "Studio Mode: so your take is not interrupted")

    def __init__(self):
        self.preparar("buffer", "despierto", "fusible")
        self.fusible = fusible.Fusible(self.se_fundio, pronto=True)
        self.fundido = None
        self.pedido = estudio.ajustes()["buffer"]
        self.desde = time.time()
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
        self.lectura = 0.0
        self.interfaz = ""
        self.graba = False
        self.oyente = None
        self.renglones = []
        self.cerrando = False
        self.manija = None
        self.bucle = GLib.MainLoop()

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
            self.lectura = time.monotonic()
            if estudio.ruta_prueba().exists():
                return
            if c["cortes"]:
                self.total += c["cortes"]
                self.ultimo = time.time()
                self.culpable = c["culpable"]
                self.racha = 0
            elif c.get("medido"):
                self.racha += 1
                self.record = max(self.record, self.racha)

    def asomarse(self):
        """Cada cinco segundos: qué interfaz es y si algo está grabando. A quien graba se le cuida: si la memoria se acaba,
        el núcleo lo deja para el final."""
        while not self.cerrando:
            lista = estudio.nodos()
            tarjetas = estudio.interfaces(lista)
            graba = ocupado.grabando(lista)
            fusible.cuidar(ocupado.quienes_graban(lista))
            conductor = self.cuadro.get("conductor", "")
            esta = next((i for i in tarjetas if conductor in i["nodos"]), tarjetas[0] if tarjetas else None)
            with self.candado:
                self.interfaz, self.graba = esta["nombre"] if esta else "", graba
            time.sleep(5)

    def se_fundio(self, fuera):
        self.fundido = fusible.anotar(fuera)
        self.publicar()

    # ── Decir cómo va ────────────────────────────────────────────────────────
    def estado(self):
        with self.candado:
            c = self.cuadro if time.monotonic() - self.lectura <= 2.25 else {}
            medido = c.get("medido", False)
            buffer = c.get("buffer") or estudio.buffer_real(self.pedido)
            tasa = c.get("tasa") or estudio.TASA
            return {"activo": True, "desde": self.desde, "pedido": self.pedido, "buffer": buffer, "tasa": tasa,
                    "medido": medido, "ms": estudio.milisegundos(buffer, tasa) if medido else None, "virtual": estudio.maquina_virtual(), "suena": c.get("suena", False),
                    "carga": round(100 * c.get("carga", 0.0)), "cortes": self.total, "ultimo": self.ultimo,
                    "culpable": self.culpable, "racha": self.racha, "record": self.record,
                    "interfaz": self.interfaz, "graba": self.graba, "puesto": dict(self.puesto),
                    "esperando": sorted(self.esperando), "fundido": self.fundido}

    def recuperar(self):
        """Si mataron al cliente durante la prueba, el bloqueo ya está libre y se devuelve el ajuste."""
        ruta = estudio.ruta_prueba()
        if not ruta.exists():
            return
        try:
            with estudio.prueba_exclusiva():
                d = comun.leer_json(ruta)
                if not isinstance(d, dict) or "era" not in d:
                    return
                anterior = str(d.get("anterior", ""))
                if d["era"] and anterior.isdigit() and not metadatos("clock.force-quantum", anterior):
                    return  # PipeWire se está reiniciando. Reintentar en la próxima publicación.
                ruta.unlink(missing_ok=True)
                if not d["era"]:
                    GLib.idle_add(self.bucle.quit)
                comun.escribir_json(estudio.ruta_resultado(), {"veredicto": "inconclusa", "recomendado": None, "cuando": time.time(),
                    "texto": t("Se interrumpió la prueba. Vuelve a intentarlo.", "The test stopped. Please try again.")})
        except OSError:
            pass  # La prueba aún es dueña del bloqueo o acaba de terminar.

    def publicar(self):
        self.recuperar()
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
        marca = prestado.carpeta_marca(CARPETA)
        marca.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Lo que tuviera PipeWire antes (casi siempre 0: que cada app pida lo suyo).
        anterior = metadatos("clock.force-quantum") or "0"
        (marca / "anterior").write_text(anterior if anterior.isdigit() else "0")
        prestado.apartar_actualizaciones(marca)
        self.pedir_prestado()
        self.sostener_despierto()
        self.puesto["fusible"] = self.fusible.poner()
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


def soltar():
    """Lo corre systemd al terminar el servicio, también si se cerró de golpe."""
    marca = prestado.carpeta_marca(CARPETA)
    try:
        anterior = (marca / "anterior").read_text().strip()
    except OSError:
        anterior = "0"
    metadatos("clock.force-quantum", anterior if anterior.isdigit() else "0")
    estudio.ruta_estado().unlink(missing_ok=True)
    prestado.retomar_actualizaciones(marca)


def servir():
    DBusGMainLoop(set_as_default=True)
    Servicio().servir()
