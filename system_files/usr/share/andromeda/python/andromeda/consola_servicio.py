"""El servicio de la consola («andromeda-cubo consola servir», org.andromedalinux.Consola).

Tiene el ritmo y corre el motor de sonido. También le toca sus notas a las demás caras del Cubo. Lo
despierta D-Bus cuando alguien lo llama; sin nadie que lo use y sin nada sonando, el motor se apaga
a los pocos segundos y el servicio poco después.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import signal
import subprocess
import threading
import time

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

from . import consola, cubo
from .comun import t

CALLADO = 12                              # segundos sin sonar para apagar el motor
DORMIDO = 60                              # y sin que nadie llame, para terminar
# Qué tan fuerte se oye el ritmo desde cada cara. En las demás se detiene.
CERCA = {"consola": 1.0, "cubo": 0.75, "papel": 0.5, "torre": 0.35}


class Motor:
    """andromeda-consola: se le mandan órdenes por la entrada y por la salida cuenta cómo va."""

    def __init__(self, al_contar):
        self.al_contar = al_contar
        self.proceso = None

    def vivo(self):
        return self.proceso is not None and self.proceso.poll() is None

    def encender(self):
        self.apagar()
        self.proceso = subprocess.Popen([os.environ.get("ANDROMEDA_CONSOLA") or consola.MOTOR, t("Consola de ideas", "Idea console"), t("El Cubo", "The Cube")],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        threading.Thread(target=self._contar, args=(self.proceso,), daemon=True).start()

    def _contar(self, proceso):
        for linea in proceso.stdout:
            if linea.startswith(b"c "):
                GLib.idle_add(self.al_contar, linea[2:].decode("ascii", "replace").strip())
        proceso.wait()

    def mandar(self, orden):
        try:
            self.proceso.stdin.write(orden.encode())
            self.proceso.stdin.flush()
            return True
        except (OSError, ValueError, AttributeError):
            return False

    def apagar(self):
        if self.proceso and self.proceso.poll() is None:
            self.proceso.terminate()
            try:
                self.proceso.wait(2)
            except subprocess.TimeoutExpired:
                self.proceso.kill()
        self.proceso = None


class Servicio(dbus.service.Object):
    def __init__(self):
        self.sesion = dbus.SessionBus()
        self.ritmo = consola.leer()
        self.sucio = False
        self.suena = False
        self.donde = cubo.estado()["cara"]
        self.motor = Motor(self.cuadro)
        self.miran = {}
        self.ultimo = self.llamada = time.monotonic()
        self.bucle = GLib.MainLoop()

    # ── El motor ─────────────────────────────────────────────────────────────
    def decirle(self, orden):
        """Una orden para el motor. Si estaba apagado lo enciende, y le cuenta cómo va todo."""
        self.ultimo = self.llamada = time.monotonic()
        if not self.motor.vivo():
            try:
                self.motor.encender()
            except OSError as error:
                raise dbus.DBusException(str(error), name=f"{consola.NOMBRE_BUS}.SinMotor") from error
            self.motor.mandar(consola.renglon(self.ritmo) + f"a {CERCA.get(self.donde, 1.0)}\n" + ("t 1\n" if self.suena else ""))
        return self.motor.mandar(orden)

    def cuadro(self, texto):
        self.ultimo = time.monotonic()
        if self.miran:
            self.Cuadro(texto)
        return False

    def cuidar(self):
        """Cada segundo: guarda lo que cambió, revive el motor si se cayó y apaga lo que sobra."""
        ahora = time.monotonic()
        if self.sucio:
            self.sucio = False
            try:
                consola.guardar(self.ritmo)
            except OSError:
                pass
        if self.suena and not self.motor.vivo():
            self.decirle("")
        if self.motor.proceso and not self.suena and ahora - self.ultimo > CALLADO:
            self.motor.apagar()
        if not self.suena and not self.miran and ahora - max(self.ultimo, self.llamada) > DORMIDO:
            self.bucle.quit()
        return True

    def contar(self):
        self.Cambio(self.Estado())

    # ── Lo que se le pide ────────────────────────────────────────────────────
    @dbus.service.method(consola.NOMBRE_BUS, in_signature="", out_signature="s")
    def Estado(self):
        self.llamada = time.monotonic()
        return json.dumps({**self.ritmo, "suena": self.suena, "donde": self.donde}, ensure_ascii=False)

    @dbus.service.method(consola.NOMBRE_BUS, in_signature="s", out_signature="s")
    def Cambiar(self, cambios):
        try:
            pedido = json.loads(str(cambios))
        except ValueError:
            pedido = {}
        nuevo = consola.limpia({**self.ritmo, **{k: v for k, v in (pedido if isinstance(pedido, dict) else {}).items() if k in consola.DE_FABRICA}})
        if nuevo != self.ritmo:
            self.ritmo, self.sucio = nuevo, True
            if self.motor.vivo():
                self.motor.mandar(consola.renglon(nuevo))
            self.contar()
        return self.Estado()

    @dbus.service.method(consola.NOMBRE_BUS, in_signature="b", out_signature="s")
    def Tocar(self, si):
        if bool(si) != self.suena:
            self.decirle("t 1\n" if si else "t 0\n")
            self.suena = bool(si)
            self.contar()
        return self.Estado()

    @dbus.service.method(consola.NOMBRE_BUS, in_signature="s", out_signature="")
    def Cerca(self, donde):
        """En qué cara estás: el ritmo te acompaña, más bajito. Donde estorbaría, se detiene."""
        self.donde = str(donde)
        if self.donde not in CERCA:
            self.Tocar(False)
        elif self.motor.vivo():
            self.motor.mandar(f"a {CERCA[self.donde]}\n")

    @dbus.service.method(consola.NOMBRE_BUS, in_signature="ii", out_signature="")
    def Probar(self, pista, valor):
        """Oír un canal una vez, sin echar a andar el ritmo."""
        if 0 <= int(pista) < len(consola.PISTAS):
            self.decirle(f"d {int(pista)} {int(valor)}\n")

    @dbus.service.method(consola.NOMBRE_BUS, in_signature="ddddd", out_signature="")
    def Nota(self, hz, volumen, dura, en, brillo):
        self.decirle(f"n {float(hz):.3f} {float(volumen):.4f} {float(dura):.3f} {float(en):.3f} {float(brillo):.0f}\n")

    @dbus.service.method(consola.NOMBRE_BUS, in_signature="dd", out_signature="")
    def Voz(self, hz, volumen):
        """Una nota sostenida que se desliza a donde le digas. Hay que repetirla: si no, se calla sola."""
        self.decirle(f"v {float(hz):.2f} {float(volumen):.3f}\n")

    @dbus.service.method(consola.NOMBRE_BUS, in_signature="dd", out_signature="")
    def Golpe(self, volumen, hz):
        self.decirle(f"g {float(volumen):.3f} {float(hz):.2f}\n")

    @dbus.service.method(consola.NOMBRE_BUS, in_signature="", out_signature="s", async_callbacks=("listo", "fallo"))
    def Guardar(self, listo, fallo):
        """La idea, en un WAV y un MIDI. Se arma aparte para que el ritmo no se detenga."""
        ritmo = dict(self.ritmo)
        self.llamada = time.monotonic()

        def armar():
            try:
                datos = consola.guardar_idea(ritmo)
            except (OSError, subprocess.SubprocessError) as error:
                datos = {"error": str(error)}
            GLib.idle_add(lambda: listo(json.dumps(datos, ensure_ascii=False)) and False)
        threading.Thread(target=armar, daemon=True).start()

    @dbus.service.method(consola.NOMBRE_BUS, in_signature="", out_signature="", sender_keyword="quien")
    def Mirar(self, quien=None):
        """Desde ahora le llegan los cuadros (el paso y las agujas). Al cerrar su ventana, dejan de llegarle."""
        if quien not in self.miran:
            self.miran[quien] = self.sesion.watch_name_owner(quien, lambda dueno: None if dueno else self.Dejar(quien))

    @dbus.service.method(consola.NOMBRE_BUS, in_signature="", out_signature="", sender_keyword="quien")
    def Dejar(self, quien=None):
        vigia = self.miran.pop(quien, None)
        if vigia:
            vigia.cancel()
        self.llamada = time.monotonic()

    @dbus.service.signal(consola.NOMBRE_BUS, signature="s")
    def Cuadro(self, texto):
        pass

    @dbus.service.signal(consola.NOMBRE_BUS, signature="s")
    def Cambio(self, estado):
        pass

    # ── Vida ─────────────────────────────────────────────────────────────────
    def servir(self):
        for senal in (signal.SIGTERM, signal.SIGINT):
            GLib.unix_signal_add(GLib.PRIORITY_HIGH, senal, self.bucle.quit)
        nombre = dbus.service.BusName(consola.NOMBRE_BUS, self.sesion, do_not_queue=True)
        dbus.service.Object.__init__(self, nombre, consola.OBJETO)
        GLib.timeout_add_seconds(1, self.cuidar)
        try:
            self.bucle.run()
        finally:
            self.motor.apagar()
            if self.sucio:
                consola.guardar(self.ritmo)


def servir():
    DBusGMainLoop(set_as_default=True)
    Servicio().servir()
