"""El servicio del Modo Escenario («andromeda-escenario servir», andromeda-escenario.service).

Mientras corre, nada interrumpe una presentación: No molestar, los sonidos de aviso en silencio
(que no salgan por las bocinas del lugar), la pantalla sin apagarse ni bloquearse, el equipo sin
suspenderse, las actualizaciones esperando y, si está conectado a la corriente, el procesador al
máximo. Todo es prestado (ver prestado.py) y se devuelve al apagar.

La ventana del modo lo acompaña: si se cierra o se cae, el servicio se apaga solo y el equipo
vuelve a la normalidad.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import signal
import time

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

from . import comun, escenario, prestado
from .prestado import metadatos

# El volumen de «Sonidos de notificación» de Plasma, que PipeWire recuerda aparte.
SONIDOS = "restore.stream.Output/Audio.media.role:Notification"


def callar_sonidos(marca):
    """Conserva el estado anterior y silencia los sonidos de aviso."""
    antes = metadatos(SONIDOS, cuales="route-settings")
    try:
        datos = json.loads(antes) if antes else {"channels": ["MONO"], "volumes": [1.0]}
    except ValueError:
        return None
    if not isinstance(datos, dict):
        return False
    # Que ExecStopPost pueda devolverlos incluso si nos cierran al pedir silencio.
    # pw-metadata recibe una sola línea.
    (marca / "sonidos").write_text(json.dumps(datos if antes else {**datos, "mute": False}))
    return bool(metadatos(SONIDOS, json.dumps({**datos, "mute": True}), cuales="route-settings"))


class Servicio(prestado.Prestamos, dbus.service.Object):
    MODO = ("Modo Escenario", "Stage Mode")
    QUIEN = "andromeda-escenario"
    RAZON = ("Modo Escenario: estás tocando en vivo", "Stage Mode: you are playing live")

    def __init__(self):
        self.preparar("sonidos")
        self.desde = time.time()
        self.bucle = GLib.MainLoop()
        self.companias = set()

    def sin_ventana(self):
        if not self.companias:
            self.bucle.quit()
        return False

    def pedir_energia(self):
        """Solo conectado a la corriente: con batería importa más que alcance para todo el concierto."""
        try:
            corriente = dbus.Interface(self.sistema.get_object("org.freedesktop.UPower", "/org/freedesktop/UPower", introspect=False), "org.freedesktop.DBus.Properties")
            if corriente.Get("org.freedesktop.UPower", "OnBattery", timeout=5):
                return
        except dbus.DBusException:
            pass
        super().pedir_energia()

    def estado(self):
        return {"activo": True, "desde": self.desde, "puesto": dict(self.puesto), "esperando": sorted(self.esperando), "ventana": bool(self.companias)}

    def publicar(self):
        try:
            comun.escribir_json(escenario.ruta_estado(), self.estado())
        except OSError:
            pass
        return True

    @dbus.service.method(escenario.NOMBRE_BUS, in_signature="", out_signature="s", sender_keyword="quien")
    def Acompanar(self, quien=None):
        """La llama la ventana del modo. Si después se va sin avisar, el modo se apaga."""
        if quien not in self.companias:
            self.companias.add(quien)

            def cambio(dueno):
                if not dueno:
                    self.companias.discard(quien)
                    GLib.timeout_add_seconds(6, self.sin_ventana)
            self.sesion.watch_name_owner(quien, cambio)
        return json.dumps(self.estado(), ensure_ascii=False)

    @dbus.service.method(escenario.NOMBRE_BUS, in_signature="sii", out_signature="b", sender_keyword="quien")
    def Marcar(self, huella, numero, renglon, quien=None):
        """Solo la ventana que acompaña la sesión puede dejar una posición para retomar."""
        return quien in self.companias and escenario.marcar(str(huella), int(numero), int(renglon))

    def esperar_ventana(self):
        GLib.timeout_add_seconds(15, self.sin_ventana)
        return False

    def servir(self):
        marca = prestado.carpeta_marca(escenario.CARPETA)
        marca.mkdir(mode=0o700, parents=True, exist_ok=True)
        if escenario.espera_ventana():
            # Si se cerró mientras arrancaba el servicio no alcanzó a llamar Acompanar.
            # El plazo corre al llegar al bucle, después de las operaciones de arranque.
            GLib.idle_add(self.esperar_ventana)
        self.puesto["sonidos"] = bool(callar_sonidos(marca))
        prestado.apartar_actualizaciones(marca)
        self.pedir_prestado()
        self.publicar()
        GLib.timeout_add_seconds(1, self.publicar)
        for senal in (signal.SIGTERM, signal.SIGINT):
            GLib.unix_signal_add(GLib.PRIORITY_HIGH, senal, self.bucle.quit)
        # Tomar el nombre es lo último: mientras tenga dueño, el modo está encendido.
        nombre = dbus.service.BusName(escenario.NOMBRE_BUS, self.sesion, do_not_queue=True)
        dbus.service.Object.__init__(self, nombre, escenario.OBJETO)
        try:
            self.bucle.run()
        finally:
            escenario.ruta_estado().unlink(missing_ok=True)


def soltar():
    """Lo corre systemd al terminar el servicio, también si se cerró de golpe."""
    marca = prestado.carpeta_marca(escenario.CARPETA)
    try:
        metadatos(SONIDOS, (marca / "sonidos").read_text(), cuales="route-settings")
    except OSError:
        pass
    escenario.ruta_estado().unlink(missing_ok=True)
    prestado.retomar_actualizaciones(marca)


def servir():
    DBusGMainLoop(set_as_default=True)
    Servicio().servir()
