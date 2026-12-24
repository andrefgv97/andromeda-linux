"""El servicio del Cubo («andromeda-cubo servir», andromeda-cubo.service).

Mientras estás en una cara sostiene lo que esa cara necesita, y al salir lo devuelve:

  avisos      No molestar
  internet    tus programas no salen, pero el Wi-Fi sigue conectado (cerrojos.py)
  energía     ahorro o todo el rendimiento (la misma vía que el modo de energía de Plasma)
  estudio     el Modo Estudio, si estaba apagado

Cada estancia va por sus propias conexiones. Al cerrarlas, Plasma, el modo de energía y el internet
recuperan lo suyo solos: también si este programa se cierra de golpe. El Modo Estudio lo apaga
«andromeda-cubo soltar», que systemd corre siempre al final.

La ventana de la cara la acompaña: si se cierra o se cae, la estancia termina. También guarda las
hojas de Papel (hojas.py), porque una ventana de QML no escribe archivos, y le cuenta a la consola
del Estudio en qué cara estás, para que el ritmo te siga bajito o se calle.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import signal
import subprocess
import sys
import threading
import time

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

from . import cerrojos, comun, consola, cubo, estudio, hojas, juegos, mando, prestado

PACIENCIA = 25                            # segundos sin caras ni preguntas para irse a dormir
PERFILES = {"ahorro": "power-saver", "toda": "performance"}
PAPEL = f"{cubo.NOMBRE_BUS}.Papel"
JUEGOS = f"{cubo.NOMBRE_BUS}.Juegos"


def propia(bus):
    """Una conexión solo para una estancia. Por omisión, cerrarla cerraría el programa entero."""
    conexion = bus(private=True)
    conexion.set_exit_on_disconnect(False)
    return conexion


# ── El Modo Estudio, prestado ────────────────────────────────────────────────
def marca_estudio():
    """Está mientras el Modo Estudio lo haya encendido una cara, y no la persona."""
    return comun.carpeta_sesion() / "cubo-estudio"


def modo_estudio(*orden):
    """systemctl con la unidad del Modo Estudio: (si salió bien, lo que dijo)."""
    try:
        hecho = subprocess.run(["systemctl", "--user", *orden, estudio.UNIDAD], capture_output=True, text=True, timeout=10)
        return hecho.returncode == 0, hecho.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return False, ""


def encender_estudio():
    # Si apenas se está apagando («deactivating»), no cuenta: se vuelve a encender.
    if modo_estudio("is-active")[1] in ("active", "activating", "reloading"):
        return True                      # ya lo tenías: al salir se queda como estaba
    marca_estudio().touch()
    return modo_estudio("--no-block", "start")[0]


def apagar_estudio():
    if marca_estudio().exists():
        marca_estudio().unlink(missing_ok=True)
        modo_estudio("--no-block", "stop")


class Estancia(prestado.Prestamos):
    """El tiempo que pasas en una cara, y lo que tiene prestado."""

    QUIEN = "andromeda-cubo"

    def __init__(self, cara, pide, al_cambiar):
        self.cara, self.pide, self.al_cambiar = cara, pide, al_cambiar
        self.MODO = cubo.CARAS[cara]
        self.preparar("internet", "estudio")
        self.sesion, self.sistema = propia(dbus.SessionBus), None
        self.guardia = None
        self.terminada = False
        perfil = PERFILES.get(pide["energia"])
        if perfil:
            self.PERFIL = perfil

    def empezar(self):
        if self.pide.get("estudio"):
            self.puesto["estudio"] = encender_estudio()
        if not self.pide["avisos"]:
            self.cuidar(self.sesion, prestado.AVISOS, self.pedir_avisos)
        if self.pide["internet"] == "no":
            self.cerrar("internet")
        try:
            self.sistema = propia(dbus.SystemBus)
        except dbus.DBusException:
            return
        if self.pide["energia"] in PERFILES:
            self.cuidar(self.sistema, prestado.ENERGIA, self.pedir_energia)
            self.sistema.add_signal_receiver(self.soltaron_energia, "ProfileReleased", prestado.ENERGIA)

    def cerrar(self, cual):
        """Lo que solo el sistema puede cerrar. Si no se deja, se dice."""
        self.guardia = cerrojos.Guardia()
        self.esperando.add(cual)

        def listo(dice):
            self.puesto[cual] = (dice.get("cerrado") or {}).get(cual) is True
            if cual not in self.esperando and not self.terminada:
                self.al_cambiar()        # nadie lo esperaba: quien lo cerraba se cayó y se le volvió a pedir
            self.esperando.discard(cual)
        self.guardia.pedir(f"cerrar {cual}", listo)

    def _pedir(self, clave, bus, *resto, **mas):
        if not self.terminada:
            super()._pedir(clave, bus, *resto, **mas)

    def terminar(self):
        """Devuelve todo: al colgar, cada quien recupera lo suyo."""
        self.terminada = True
        apagar_estudio()
        if self.guardia:
            self.guardia.terminar()
        for conexion in (self.sesion, self.sistema):
            if conexion:
                conexion.close()


class Servicio(dbus.service.Object):
    def __init__(self):
        self.sesion = dbus.SessionBus()
        self.estancia = None
        self.companias = {}              # las ventanas de la cara, y quién vigila a cada una
        self.mandos = mando.Mandos(self.Boton)
        self.bucle = GLib.MainLoop()
        self.dormir = 0

    # ── Entrar y salir ───────────────────────────────────────────────────────
    def cambiar(self, cara):
        self.mandos.parar()
        if self.estancia:
            anterior, self.estancia = self.estancia, None
            anterior.terminar()
        if cara in cubo.VENTANAS:
            self.estancia = Estancia(cara, cubo.ajustes(cara), self.publicar)
            self.estancia.empezar()
        self.acompanar(cara)
        self.publicar()

    def acompanar(self, cara):
        """El ritmo del Estudio te sigue a las otras caras. A la consola no se le despierta para esto."""
        if self.sesion.name_has_owner(consola.NOMBRE_BUS):
            donde = cara if cara == "consola" or cubo.ajustes("consola")["sigue"] else ""
            self.sesion.call_async(consola.NOMBRE_BUS, consola.OBJETO, consola.NOMBRE_BUS, "Cerca", "s", (donde,), lambda *_: None, lambda error: print(f"consola: {error}", file=sys.stderr, flush=True))

    def estado(self):
        e = self.estancia
        if not e:
            return {"cara": "escritorio", "puesto": {}}
        return {"cara": e.cara, "puesto": dict(e.puesto), "esperando": sorted(e.esperando), "ajustes": cubo.ajustes(e.cara)}

    def publicar(self):
        """Deja el estado en la sesión y lo cuenta a quien esté oyendo. Al rato, otra vez: lo prestado tarda en contestar."""
        def decir():
            datos = self.estado()
            if datos["cara"] == "escritorio":
                cubo.ruta_estado().unlink(missing_ok=True)
            else:
                comun.escribir_json(cubo.ruta_estado(), datos)
            self.Cambio(json.dumps(datos, ensure_ascii=False))
            return bool(datos.get("esperando"))
        if decir():
            GLib.timeout_add(300, decir)
        self.despierto()

    def despierto(self):
        """Sin caras abiertas y sin preguntas, se va solo."""
        if self.dormir:
            GLib.source_remove(self.dormir)
        self.dormir = GLib.timeout_add_seconds(PACIENCIA, lambda: self.bucle.quit() if not self.estancia else True)

    @dbus.service.method(cubo.NOMBRE_BUS, in_signature="s", out_signature="s", sender_keyword="quien")
    def Entrar(self, cara, quien=None):
        """La llama la ventana de la cara. Si después se va sin avisar, la estancia termina."""
        cara = str(cara)
        if cara not in cubo.VENTANAS:
            raise dbus.DBusException(f"no conozco la cara «{cara}»", name=f"{cubo.NOMBRE_BUS}.Desconocida")
        if not self.estancia or self.estancia.cara != cara:
            self.cambiar(cara)
        if quien not in self.companias:
            def cambio(dueno):
                if not dueno and quien in self.companias:
                    self.olvidar(quien)
                    if not any(c == cara for _, c in self.companias.values()) and self.estancia and self.estancia.cara == cara:
                        self.cambiar("escritorio")
            self.companias[quien] = (self.sesion.watch_name_owner(quien, cambio), cara)
        else:
            self.companias[quien] = (self.companias[quien][0], cara)
        return json.dumps(self.estado(), ensure_ascii=False)

    def olvidar(self, quien):
        vigia, _ = self.companias.pop(quien)
        vigia.cancel()

    @dbus.service.method(cubo.NOMBRE_BUS, in_signature="", out_signature="s")
    def Salir(self):
        self.cambiar("escritorio")
        return json.dumps(self.estado(), ensure_ascii=False)

    @dbus.service.method(cubo.NOMBRE_BUS, in_signature="", out_signature="s")
    def Estado(self):
        self.despierto()
        return json.dumps(self.estado(), ensure_ascii=False)

    @dbus.service.method(cubo.NOMBRE_BUS, in_signature="ss", out_signature="s")
    def Ajustar(self, cara, cambios):
        """Guarda ajustes de una cara. Si estás en ella y cambia lo que pide prestado, se aplica al momento."""
        cara = str(cara)
        antes = cubo.ajustes(cara)
        try:
            pedido = json.loads(str(cambios))
        except ValueError:
            pedido = {}
        ahora = cubo.guardar(cara, pedido if isinstance(pedido, dict) else {})
        if self.estancia and self.estancia.cara == cara and any(antes.get(c) != ahora.get(c) for c in cubo.CONDICIONES):
            self.cambiar(cara)
        elif self.estancia and self.estancia.cara == cara and antes != ahora:
            self.publicar()              # también si se cambió desde la terminal, la ventana se entera
        self.despierto()
        return json.dumps(ahora, ensure_ascii=False)

    @dbus.service.signal(cubo.NOMBRE_BUS, signature="s")
    def Cambio(self, estado):
        pass

    # ── Las hojas de Papel ───────────────────────────────────────────────────
    def _hojas(self, hacer, *argumentos):
        self.despierto()
        try:
            return json.dumps(hacer(*argumentos), ensure_ascii=False)
        except OSError as error:
            return json.dumps({"error": error.strerror or str(error)}, ensure_ascii=False)

    @dbus.service.method(PAPEL, in_signature="", out_signature="s")
    def Hojas(self):
        return self._hojas(hojas.lista)

    @dbus.service.method(PAPEL, in_signature="s", out_signature="s")
    def Leer(self, nombre):
        return self._hojas(hojas.leer, str(nombre))

    @dbus.service.method(PAPEL, in_signature="ssd", out_signature="s")
    def Guardar(self, nombre, texto, cuando):
        return self._hojas(hojas.guardar, str(nombre), str(texto), float(cuando))

    @dbus.service.method(PAPEL, in_signature="ss", out_signature="s")
    def Renombrar(self, antes, despues):
        return self._hojas(hojas.renombrar, str(antes), str(despues))

    @dbus.service.method(PAPEL, in_signature="s", out_signature="s")
    def Tirar(self, nombre):
        return self._hojas(hojas.tirar, str(nombre))

    @dbus.service.method(PAPEL, in_signature="s", out_signature="s")
    def ALetras(self, nombre):
        return self._hojas(hojas.a_letras, str(nombre))

    # ── La pared de Juegos ───────────────────────────────────────────────────
    @dbus.service.method(JUEGOS, in_signature="", out_signature="s", async_callbacks=("listo", "fallo"))
    def Lista(self, listo, fallo):
        """Los juegos que hay. Con cientos en un disco lento tarda: se buscan aparte."""
        self.despierto()
        ajustes = cubo.ajustes("juegos")

        def buscar():
            try:
                datos = juegos.lista(ajustes)
            except OSError as error:
                datos = {"error": str(error)}
            GLib.idle_add(lambda: listo(json.dumps(datos, ensure_ascii=False)) and False)
        threading.Thread(target=buscar, daemon=True).start()

    @dbus.service.method(JUEGOS, in_signature="s", out_signature="b")
    def Lanzar(self, ident):
        """Abre uno de los de la lista, y solo de esos."""
        orden = juegos.orden_para(str(ident))
        if not orden:
            return False
        try:
            subprocess.Popen(orden, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            return False
        cubo.guardar("juegos", {"jugados": {**cubo.ajustes("juegos")["jugados"], str(ident): int(time.time())}})
        return True

    @dbus.service.method(JUEGOS, in_signature="b", out_signature="")
    def Mando(self, si):
        """Leer los controles de juego, o dejarlos en paz: solo mientras la pared está al frente."""
        if si and self.estancia and self.estancia.cara == "juegos":
            self.mandos.empezar()
        else:
            self.mandos.parar()

    @dbus.service.signal(JUEGOS, signature="sb")
    def Boton(self, nombre, apretado):
        pass

    # ── Vida ─────────────────────────────────────────────────────────────────
    def servir(self):
        for senal in (signal.SIGTERM, signal.SIGINT):
            GLib.unix_signal_add(GLib.PRIORITY_HIGH, senal, self.bucle.quit)
        nombre = dbus.service.BusName(cubo.NOMBRE_BUS, self.sesion, do_not_queue=True)
        dbus.service.Object.__init__(self, nombre, cubo.OBJETO)
        self.despierto()
        try:
            self.bucle.run()
        finally:
            if self.estancia:
                self.estancia.terminar()
            cubo.ruta_estado().unlink(missing_ok=True)


def soltar():
    """Lo corre systemd al terminar el servicio, también si se cerró de golpe."""
    apagar_estudio()
    cubo.ruta_estado().unlink(missing_ok=True)


def servir():
    DBusGMainLoop(set_as_default=True)
    Servicio().servir()
