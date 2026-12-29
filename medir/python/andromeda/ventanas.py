"""Las ventanas abiertas: cuáles son, dónde están, acomodarlas y cerrarlas.

KWin sabe correr guiones chicos, los mismos con que cualquiera lo personaliza. Aquí cada orden es
uno: se carga, contesta por D-Bus a esta misma conexión y se quita. No se compila nada contra
KWin, así que no hay que rehacerlo con cada versión de Plasma.

    ojo = Ventanas()
    ojo.lista()                      [{"id", "titulo", "app", "clase", "pid", "geo", "max", …}]
    ojo.acomodar([{"id", "geo", …}])
    ojo.subir([id, …])               al frente, en ese orden
    ojo.cerrar([id, …])              les pide que se cierren: si hay algo sin guardar, preguntan
    ojo.traer([id, …], actividad)    las pasa a otra Actividad
    ojo.vigilar(al_cambiar)          avisa de cada ventana que llega o cambia de título, hasta soltar()

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import secrets
from pathlib import Path

import dbus
import dbus.mainloop.glib
import dbus.service
from gi.repository import GLib

from . import comun
from .comun import t

BUZON = "/org/andromedalinux/Ventanas"
INTERFAZ = "org.andromedalinux.Ventanas"

COMUN = """
const decir = (que) => callDBus(DE, "%s", "%s", "Dime", FICHA, JSON.stringify(que));
const sirve = (w) => w && !w.deleted && w.normalWindow && !w.skipTaskbar && !w.transientFor;
const ficha = (w) => ({
    id: String(w.internalId), titulo: w.caption, app: w.desktopFileName, clase: String(w.resourceClass), programa: String(w.resourceName), pid: w.pid,
    geo: [w.frameGeometry.x, w.frameGeometry.y, w.frameGeometry.width, w.frameGeometry.height].map(Math.round),
    max: Number(w.maximizeMode) || 0, entera: w.fullScreen, min: w.minimized, arriba: w.stackingOrder,
    salida: w.output ? w.output.name : "", escritorio: w.desktops.length === 1 ? w.desktops[0].x11DesktopNumber : 0,
    actividades: Array.from(w.activities || [], String)
});
const abiertas = () => workspace.windowList().filter(sirve);
""" % (BUZON, INTERFAZ)

LISTA = "decir(abiertas().map(ficha));"

VIGILAR = """
const mirar = (w) => {
    if (!w) return;
    const avisar = () => { if (sirve(w)) decir(ficha(w)); };
    avisar();
    w.captionChanged.connect(avisar);
};
workspace.windowAdded.connect(mirar);
"""

# Una ventana guardada en una pantalla que hoy no está conectada se trae a la que haya, sin que se salga.
ACOMODAR = """
const dentro = (g, s) => {
    const ancho = Math.min(g[2], s.width), alto = Math.min(g[3], s.height);
    return { x: Math.max(s.x, Math.min(g[0], s.x + s.width - ancho)), y: Math.max(s.y, Math.min(g[1], s.y + s.height - alto)), width: ancho, height: alto };
};
const puestas = [];
PEDIDO.forEach((p) => {
    const w = abiertas().find((x) => String(x.internalId) === p.id);
    if (!w) return;
    const cx = p.geo[0] + p.geo[2] / 2, cy = p.geo[1] + p.geo[3] / 2;
    const ahi = workspace.screens.find((s) => cx >= s.geometry.x && cx < s.geometry.x + s.geometry.width && cy >= s.geometry.y && cy < s.geometry.y + s.geometry.height);
    const pantalla = workspace.screens.find((s) => s.name === p.salida) || ahi || workspace.activeScreen;
    const lugar = workspace.desktops.find((d) => d.x11DesktopNumber === p.escritorio);
    if (lugar) w.desktops = [lugar];
    if (w.fullScreen) w.fullScreen = false;
    w.setMaximize(false, false);
    w.frameGeometry = dentro(p.geo, ahi ? ahi.geometry : pantalla.geometry);
    if (p.max) w.setMaximize((p.max & 1) !== 0, (p.max & 2) !== 0);
    if (p.entera) w.fullScreen = true;
    if (p.min) w.minimized = true;
    puestas.push(p.id);
});
decir(puestas);
"""

SUBIR = """
const estas = PEDIDO.map((id) => abiertas().find((w) => String(w.internalId) === id)).filter((w) => w);
estas.forEach((w) => workspace.raiseWindow(w));
if (estas.length) workspace.activeWindow = estas[estas.length - 1];
decir(estas.length);
"""

ENCIMA = """
const w = abiertas().find((x) => String(x.internalId) === PEDIDO.id);
if (w) w.keepAbove = PEDIDO.si;
decir(!!w);
"""

CERRAR = """
const estas = abiertas().filter((w) => PEDIDO.includes(String(w.internalId)));
decir(estas.map((w) => String(w.internalId)));
estas.forEach((w) => w.closeWindow());
"""


TRAER = """
const estas = abiertas().filter((w) => PEDIDO.estas.includes(String(w.internalId)));
estas.forEach((w) => { w.activities = [PEDIDO.a]; });
decir(estas.length);
"""


class SinVentanas(Exception):
    """KWin no contesta: no hay escritorio de Plasma en esta sesión."""

    def __str__(self):
        return t("No pude hablar con el escritorio. ¿Está abierta la sesión de Plasma?", "I could not talk to the desktop. Is the Plasma session running?")


class _Buzon(dbus.service.Object):
    """Donde contestan los guiones. Cada uno trae una ficha al azar: lo que no la traiga no es nuestro."""

    def __init__(self, bus):
        super().__init__(bus, BUZON)
        self.esperan = {}

    @dbus.service.method(INTERFAZ, in_signature="ss")
    def Dime(self, ficha, texto):                                    # noqa: N802
        if str(ficha) in self.esperan:
            self.esperan[str(ficha)](json.loads(texto))


class Ventanas:
    def __init__(self, bus=None):
        dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
        self.bus = bus or dbus.SessionBus()
        self.buzon = _Buzon(self.bus)
        self.vigilante = None

    def _cargar(self, cuerpo, pedido, al_contestar):
        """Carga un guion y lo pone a correr. Devuelve cómo quitarlo."""
        ficha = secrets.token_hex(8)
        archivo = Path(comun.carpeta_sesion()) / f"kwin-{ficha}.js"
        archivo.write_text(f"const DE = {json.dumps(self.bus.get_unique_name())}, FICHA = {json.dumps(ficha)}, PEDIDO = {json.dumps(pedido)};\n{COMUN}\n{cuerpo}\n", encoding="utf-8")
        self.buzon.esperan[ficha] = al_contestar

        def quitar():
            self.buzon.esperan.pop(ficha, None)
            archivo.unlink(missing_ok=True)
            try:
                guiones.unloadScript(f"andromeda-{ficha}", signature="s", timeout=4)
            except dbus.DBusException:
                pass
        try:
            guiones = dbus.Interface(self.bus.get_object("org.kde.KWin", "/Scripting", introspect=False), "org.kde.kwin.Scripting")
            numero = int(guiones.loadScript(str(archivo), f"andromeda-{ficha}", signature="ss", timeout=4))
            dbus.Interface(self.bus.get_object("org.kde.KWin", f"/Scripting/Script{numero}", introspect=False), "org.kde.kwin.Script").run(timeout=4)
        except dbus.DBusException as error:
            self.buzon.esperan.pop(ficha, None)
            archivo.unlink(missing_ok=True)
            raise SinVentanas from error
        return quitar

    def _pedir(self, cuerpo, pedido=None, espera=4):
        """Corre un guion y espera lo que contesta."""
        respuesta, contexto = [], GLib.MainContext.default()
        quitar = self._cargar(cuerpo, pedido, respuesta.append)
        tarde = []
        reloj = GLib.timeout_add(int(espera * 1000), lambda: tarde.append(True))
        while not respuesta and not tarde:
            contexto.iteration(True)
        if not tarde:
            GLib.source_remove(reloj)
        quitar()
        if not respuesta:
            raise SinVentanas
        return respuesta[0]

    def lista(self):
        """Las ventanas de la barra de tareas, de la de más abajo a la de más arriba."""
        return sorted((v for v in self._pedir(LISTA) if v["pid"] != os.getpid()), key=lambda v: v["arriba"])

    def acomodar(self, lugares):
        """Pone cada ventana en su lugar: [{"id", "geo", "max", "entera", "min", "escritorio", "salida"}]. Devuelve las que encontró."""
        return self._pedir(ACOMODAR, lugares) if lugares else []

    def subir(self, cuales):
        """Las pone al frente en ese orden: la última queda arriba de todas y con el teclado."""
        return self._pedir(SUBIR, list(cuales)) if cuales else 0

    def encima(self, cual, si=True):
        """La deja encima de las demás, aunque se abran otras, o la suelta."""
        return self._pedir(ENCIMA, {"id": cual, "si": si})

    def cerrar(self, cuales):
        return self._pedir(CERRAR, list(cuales)) if cuales else []

    def traer(self, cuales, actividad):
        return self._pedir(TRAER, {"estas": list(cuales), "a": actividad}) if cuales else 0

    def vigilar(self, al_cambiar):
        """Desde ahora avisa de cada ventana nueva, y otra vez cuando cambia de título."""
        self.soltar()
        self.vigilante = self._cargar(VIGILAR, None, al_cambiar)

    def soltar(self):
        if self.vigilante:
            self.vigilante()
            self.vigilante = None
