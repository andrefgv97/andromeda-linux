"""Un escritorio de mentira para probar los modos de punta a punta: su bus, un Plasma que presta
y anota lo que le piden y lo que le devuelven, y los programas del sistema que haga falta fingir.

El servicio que se prueba es el de verdad.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from apoyo import RAIZ, CasaDePrueba

try:
    import dbus
    from gi.repository import GLib  # noqa: F401
except ImportError:
    dbus = None

PLASMA = '''
import os, sys, dbus, dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
DBusGMainLoop(set_as_default=True)
bus = dbus.SessionBus()
def anotar(que, nombre): print(que, nombre, flush=True)
def pide(nombre, quien):
    anotar("pide", nombre)
    guarda = []
    guarda.append(bus.watch_name_owner(quien, lambda d: None if d else (anotar("suelta", nombre), guarda[0].cancel())))
    return dbus.UInt32(7)
N, S, P, E = "org.freedesktop.Notifications", "org.freedesktop.ScreenSaver", "org.freedesktop.PowerManagement.Inhibit", "org.freedesktop.UPower.PowerProfiles"
class Avisos(dbus.service.Object):
    @dbus.service.method(N, in_signature="ssa{sv}", out_signature="u", sender_keyword="quien")
    def Inhibit(self, app, motivo, datos, quien=None): return pide("avisos", quien)
class Pantalla(dbus.service.Object):
    @dbus.service.method(S, in_signature="ss", out_signature="u", sender_keyword="quien")
    def Inhibit(self, app, motivo, quien=None): return pide("bloqueo", quien)
class Suspension(dbus.service.Object):
    @dbus.service.method(P, in_signature="ss", out_signature="u", sender_keyword="quien")
    def Inhibit(self, app, motivo, quien=None): return pide("suspension", quien)
class Energia(dbus.service.Object):
    @dbus.service.method(E, in_signature="sss", out_signature="u", sender_keyword="quien")
    def HoldProfile(self, perfil, motivo, app, quien=None):
        assert perfil == "performance"
        return pide("energia", quien)
class Corriente(dbus.service.Object):
    @dbus.service.method("org.freedesktop.DBus.Properties", in_signature="ss", out_signature="v")
    def Get(self, interfaz, cual):
        assert cual == "OnBattery"
        return dbus.Boolean(open(os.environ["FINGIDO"] + "/bateria").read().strip() == "si")
U = "org.freedesktop.UPower"
vivos = [Corriente(dbus.service.BusName(U, bus), "/org/freedesktop/UPower"), Avisos(dbus.service.BusName(N, bus), "/org/freedesktop/Notifications"), Pantalla(dbus.service.BusName(S, bus), "/org/freedesktop/ScreenSaver"),
         Suspension(dbus.service.BusName(P, bus), "/org/freedesktop/PowerManagement/Inhibit"), Energia(dbus.service.BusName(E, bus), "/org/freedesktop/UPower/PowerProfiles")]
anotar("listo", "plasma")
GLib.MainLoop().run()
'''

# El actualizador contesta lo que diga el archivo «actualizador».
SYSTEMCTL = '''#!/bin/sh
echo "$*" >> "$FINGIDO/systemctl"
case "$*" in *is-active*) cat "$FINGIDO/actualizador" ;; esac
'''


def espera(que, segundos=15):
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        valor = que()
        if valor:
            return valor
        time.sleep(0.05)
    raise AssertionError("se acabó el tiempo")


@unittest.skipUnless(dbus and shutil.which("dbus-daemon"), "hacen falta python3-dbus y dbus-daemon")
class Escritorio(unittest.TestCase):
    PROGRAMA = ""                        # el que se prueba
    CARPETA = ""                         # la que systemd le crea en la sesión
    FINGIDOS = {}                        # {programa: guion}
    ARCHIVOS = {}                        # {archivo: lo que dice al empezar}

    def setUp(self):
        self.casa = CasaDePrueba()
        self.casa.__enter__()
        self.addCleanup(self.casa.__exit__)
        carpeta = tempfile.TemporaryDirectory(prefix="andromeda-escritorio-")
        self.addCleanup(carpeta.cleanup)
        self.fingido = Path(carpeta.name)
        for nombre, guion in {"systemctl": SYSTEMCTL, **self.FINGIDOS}.items():
            (self.fingido / nombre).write_text(guion)
            (self.fingido / nombre).chmod(0o755)
        for nombre, valor in {"actualizador": "inactive", "bateria": "no", **self.ARCHIVOS}.items():
            (self.fingido / nombre).write_text(valor + "\n")
        bus = subprocess.Popen(["dbus-daemon", "--session", "--nofork", "--print-address=1"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(lambda: (bus.terminate(), bus.wait(), bus.stdout.close()))
        direccion = bus.stdout.readline().strip()
        self.marca = Path(os.environ["XDG_RUNTIME_DIR"]) / self.CARPETA
        entorno = mock.patch.dict(os.environ, {
            "FINGIDO": str(self.fingido), "PATH": f"{self.fingido}:{os.environ['PATH']}", "ANDROMEDA_VIRTUAL": "0",
            "DBUS_SESSION_BUS_ADDRESS": direccion, "DBUS_SYSTEM_BUS_ADDRESS": direccion, "RUNTIME_DIRECTORY": str(self.marca)})
        entorno.start()
        self.addCleanup(entorno.stop)
        self.diario = self.fingido / "plasma"
        with open(self.diario, "w") as salida:
            plasma = subprocess.Popen([sys.executable, "-B", "-c", PLASMA], stdout=salida)
        self.addCleanup(lambda: (plasma.terminate(), plasma.wait()))
        espera(lambda: "listo" in self.diario.read_text())

    def diarios(self, que):
        """Lo que se pidió («pide») o se devolvió («suelta»), en orden alfabético."""
        return sorted(x.split()[1] for x in self.diario.read_text().splitlines() if x.startswith(que))

    def servir(self):
        servicio = subprocess.Popen([sys.executable, "-B", str(RAIZ / self.PROGRAMA), "servir"], stderr=subprocess.DEVNULL)
        self.addCleanup(lambda: servicio.poll() is None and (servicio.kill(), servicio.wait()))
        return servicio

    def soltar(self):
        """Lo que systemd corre siempre al terminar el servicio (ExecStopPost)."""
        subprocess.run([sys.executable, "-B", str(RAIZ / self.PROGRAMA), "soltar"], check=True)

    def llamar(self, nombre, objeto):
        """El servicio, desde otra conexión: la que se corta cuando alguien cierra su ventana."""
        conexion = dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        return conexion, dbus.Interface(conexion.get_object(nombre, objeto), nombre)
