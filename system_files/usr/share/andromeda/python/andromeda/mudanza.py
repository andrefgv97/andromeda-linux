"""De un escritorio a otro: lo que pasa por debajo cuando entras a una cara propia del Cubo, o vuelves.

Cada cara propia es una Actividad de Plasma. Aquí se crea la primera vez, se pasa a ella, se le pone su
fondo y su tema, y se abren las apps que tenía. Al volver, el tema que tenías regresa. Corre en un programa
aparte (andromeda-cubo mudar …), que andromeda-cubo.service enciende y espera, porque cambiar de tema toma
uno o dos segundos y el Cubo no se puede trabar.

De dónde venías queda anotado en cubo-base.json: si algo se cierra de golpe, o el equipo se apaga estando
en una cara, al iniciar sesión se vuelve al escritorio de siempre con su tema. Lo que tenía abierto se apunta
cada minuto (Memoria), porque al apagar las ventanas se cierran antes de que nadie pregunte.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import contextlib
import fcntl
import json
import subprocess
import sys
import time

import dbus
from dbus.mainloop.glib import DBusGMainLoop

from . import comun, constelaciones, propias, retoques, temas, ventanas
from .comun import t

ESPERA = 25                               # segundos para que aparezcan las ventanas de una cara
UNA_Y_OTRA = 0.9                          # entre una app y la siguiente
PASO = 0.7
ICONO = "andromeda-cubo"
# Así se reconocen las Actividades que hace el Cubo. El ícono no basta: cualquiera lo puede escoger para la suya.
SENAS = ("Un escritorio de tu Cubo", "A desktop of your Cube")

FONDO = """
var d = desktopsForActivity(%s), f = %s;
for (var i = 0; i < d.length; ++i) {
    d[i].wallpaperPlugin = f.plugin;
    d[i].currentConfigGroup = ["Wallpaper", f.plugin, "General"];
    for (var k in f.ajustes) d[i].writeConfig(k, f.ajustes[k]);
    d[i].reloadConfig();
}
print(d.length);
"""


class Actividades:
    """Lo justo de org.kde.ActivityManager."""

    def __init__(self):
        DBusGMainLoop(set_as_default=True)       # la misma conexión sirve luego para hablar con las ventanas
        self.di = dbus.Interface(dbus.SessionBus().get_object("org.kde.ActivityManager", "/ActivityManager/Activities", introspect=False), "org.kde.ActivityManager.Activities")

    def actual(self):
        return str(self.di.CurrentActivity(timeout=5))

    def todas(self):
        return [str(a) for a in self.di.ListActivities(timeout=5)]

    def crear(self, nombre):
        ident = str(self.di.AddActivity(nombre, signature="s", timeout=8))
        self.di.SetActivityIcon(ident, ICONO, signature="ss", timeout=5)
        self.di.SetActivityDescription(ident, t(*SENAS), signature="ss", timeout=5)
        return ident

    def es_de_una_cara(self, ident):
        """La hizo el Cubo, aunque su cara ya se haya vaciado."""
        return bool(propias.por_actividad(ident)) or str(self.di.ActivityDescription(ident, signature="s", timeout=5)) in SENAS

    def de_siempre(self, prefiere=""):
        """El escritorio que no es de ninguna cara: ese de donde venías o, si ya no está, el primero que haya."""
        otras = [a for a in self.todas() if not self.es_de_una_cara(a)]
        return prefiere if prefiere in otras else otras[0] if otras else ""

    def nombrar(self, ident, nombre):
        if str(self.di.ActivityName(ident, signature="s", timeout=5)) != nombre:
            self.di.SetActivityName(ident, nombre, signature="ss", timeout=5)
        if str(self.di.ActivityDescription(ident, signature="s", timeout=5)) not in SENAS:
            self.di.SetActivityDescription(ident, t(*SENAS), signature="ss", timeout=5)

    def ir(self, ident):
        """Pasa a ella y espera a estar ahí."""
        self.di.SetCurrentActivity(ident, signature="s", timeout=5)
        limite = time.monotonic() + 4
        while self.actual() != ident and time.monotonic() < limite:
            time.sleep(0.05)
        return self.actual() == ident

    def quitar(self, ident):
        self.di.RemoveActivity(ident, signature="s", timeout=5)


# ── De dónde venías ──────────────────────────────────────────────────────────
def ruta_base():
    return comun.carpeta_estado() / "cubo-base.json"


def base():
    datos = comun.leer_json(ruta_base())
    return datos if isinstance(datos, dict) else {}


@contextlib.contextmanager
def turno():
    """Una mudanza a la vez."""
    comun.carpeta_estado().mkdir(parents=True, exist_ok=True)
    with open(comun.carpeta_estado() / "cubo-mudanza.turno", "w", encoding="utf-8") as archivo:
        fcntl.flock(archivo, fcntl.LOCK_EX)
        yield


# ── Vestir el escritorio ─────────────────────────────────────────────────────
def poner_tema(tema, paquete=""):
    """El tema de Andromeda que se pida, sin tocar los fondos. Si tenías uno ajeno, `paquete` dice cuál era.
    Lo que la persona le haya cambiado a mano a cada uno, ahí se queda (retoques.py)."""
    if tema and temas.puesto() != tema:
        suyo = next((x for x in temas.lista() if x["id"] == tema), None)
        if not suyo:
            return False
        paquete = suyo["global"]
    elif tema or not paquete or not temas.puesto():
        return True
    retoques.guardar(temas.paquete())
    if tema:
        hecho = temas.poner(suyo, fondo=False)
    else:
        subprocess.run(["plasma-apply-lookandfeel", "--apply", paquete], capture_output=True, timeout=60, check=False)
        hecho = temas.seguir()
    retoques.devolver(temas.paquete())
    return hecho


def poner_fondo(cara, suya):
    """El fondo de una cara, solo si es otro que el último que se le puso: así se respeta el que le cambien desde adentro."""
    quiere = suya["fondo"] or f"tema:{suya['tema']}"
    if quiere == suya["puesto"]:
        return
    cual = propias.fondo(suya["fondo"], suya["tema"])
    if not cual:
        return
    guion = FONDO % (json.dumps(suya["actividad"]), json.dumps(cual))
    for _ in range(20):                   # al escritorio de una Actividad nueva Plasma lo hace un momento después
        hecho = subprocess.run(["busctl", "--user", "--no-pager", "call", "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell", "evaluateScript", "s", guion],
                               capture_output=True, text=True, timeout=20, check=False)
        if hecho.returncode == 0 and hecho.stdout.strip() not in ('s "0"', 's ""'):
            propias.cambiar(cara, {"puesto": quiere})
            return
        time.sleep(0.2)


# ── Sus ventanas ─────────────────────────────────────────────────────────────
def suyas(ojo, actividad):
    return [v for v in ojo.lista() if actividad in v["actividades"]]


def recordar(cara, ojo=None):
    """Apunta lo que tiene abierto una cara, y el tema si se lo cambiaron desde adentro."""
    suya = propias.leer(cara)
    if not suya or not suya["actividad"]:
        return
    puesto, tenia = temas.puesto(), base().get("suyo")
    if puesto and tenia and puesto != tenia:
        propias.cambiar(cara, {"tema": puesto})
    if suya["recuerda"]:
        try:
            propias.guardar_ventanas(cara, constelaciones.estrellas(suyas(ojo or ventanas.Ventanas(), suya["actividad"]), constelaciones.Menu()))
        except ventanas.SinVentanas:
            pass


class Memoria:
    """Lo que va habiendo abierto en una cara propia mientras estás en ella."""

    def __init__(self, cara, ojo):
        self.cara, self.ojo, self.visto, self.duda = cara, ojo, None, False

    def apuntar(self):
        suya = propias.leer(self.cara)
        if not suya or not suya["recuerda"] or not suya["actividad"]:
            return
        try:
            hay = suyas(self.ojo, suya["actividad"])
        except (ventanas.SinVentanas, dbus.DBusException):
            return
        ahora = [[v[k] for k in ("id", "titulo", "geo", "max", "min")] for v in hay]
        if ahora == self.visto or se_cierra():
            return
        # Si de pronto falta más de la mitad, quizá se está apagando el equipo: se espera a verlo dos veces.
        if not self.duda and len(hay) * 2 < len(propias.ventanas(self.cara)):
            self.duda = True
            return
        self.visto, self.duda = ahora, False
        propias.guardar_ventanas(self.cara, constelaciones.estrellas(hay, constelaciones.Menu()))


def abrir_ventanas(cara, actividad):
    """Abre las apps que recuerda y pone cada ventana donde estaba. Las que sigan abiertas, ahí están."""
    faltan = propias.ventanas(cara)
    if not faltan:
        return 0
    ojo, menu = ventanas.Ventanas(), constelaciones.Menu()
    antes = ojo.lista()
    if any(actividad in v["actividades"] for v in antes):
        return 0
    conocidas, puestas = {v["id"] for v in antes}, []
    limite, siguiente, ultima = time.monotonic() + ESPERA, 0.0, time.monotonic()
    por_abrir = list(faltan)
    while (por_abrir or faltan) and time.monotonic() < limite:
        if por_abrir and time.monotonic() >= siguiente:
            estrella = por_abrir.pop(0)
            unica = menu.apps.get(estrella["app"], {}).get("unica")
            ya = next((v for v in antes if unica and (menu.de(v) or {}).get("id") == estrella["app"]), None)
            if ya:                        # solo admite una ventana, y está en otro escritorio: se viene para acá
                ojo.traer([ya["id"]], actividad)
                conocidas.discard(ya["id"])
            else:
                orden = constelaciones.orden_para(estrella, menu)
                if orden:
                    subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                else:                     # la desinstalaron
                    faltan.remove(estrella)
            siguiente = ultima = time.monotonic() + UNA_Y_OTRA
        time.sleep(PASO)
        nuevas = [v for v in ojo.lista() if v["id"] not in conocidas and actividad in v["actividades"]]
        # Mientras lleguen, solo las que dicen qué archivo abrieron; al rato, la que haya de esa app.
        parejas = constelaciones.emparejar(faltan, nuevas, menu, estricto=time.monotonic() - ultima < 2.5)
        ojo.acomodar([constelaciones.lugar(faltan[i], v) for i, v in parejas.items()])
        puestas += [(faltan[i], v) for i, v in parejas.items()]
        conocidas |= {v["id"] for v in parejas.values()}
        faltan = [e for i, e in enumerate(faltan) if i not in parejas]
    if puestas:
        # Otra vez, ya que terminaron de abrir: hay apps que se acomodan solas después de aparecer.
        time.sleep(1.5)
        puestas.sort(key=lambda par: par[0].get("arriba") or 0)
        ojo.acomodar([constelaciones.lugar(e, v) for e, v in puestas])
        ojo.subir([v["id"] for e, v in puestas if not e.get("min")])
    return len(puestas)


# ── La mudanza ───────────────────────────────────────────────────────────────
def mudar(destino, llegue=lambda: None, apunta=True):
    """Te lleva a una cara propia, o de vuelta al escritorio («escritorio»). `llegue` se llama cuando ya se puede ver.
    Sin `apunta`, lo que recordaba la cara de donde vienes se queda como estaba."""
    with turno():
        actividades = Actividades()
        aqui, venias = actividades.actual(), base()
        # De qué cara vienes. Con Meta + Tab, para cuando esto corre ya estás en la otra Actividad: por eso se anota.
        era = venias.get("cara") or propias.por_actividad(aqui)
        if era and era != destino and apunta:
            recordar(era)
        suya = propias.leer(destino)
        if suya:
            if "tema" not in venias:
                venias = {"actividad": actividades.de_siempre(aqui), "tema": temas.puesto() or "", "paquete": temas.paquete()}
            venias["cara"] = destino
            comun.escribir_json(ruta_base(), {**venias, "suyo": ""})
            if suya["actividad"] not in actividades.todas():
                suya = propias.cambiar(destino, {"actividad": actividades.crear(suya["nombre"]), "puesto": ""})
            else:
                actividades.nombrar(suya["actividad"], suya["nombre"])
            if aqui != suya["actividad"] and not actividades.ir(suya["actividad"]):
                return False
            poner_fondo(destino, suya)
            poner_tema(suya["tema"])
            comun.escribir_json(ruta_base(), {**venias, "suyo": temas.puesto() or ""})
        else:
            if actividades.es_de_una_cara(aqui):    # si ya te fuiste a otra Actividad por tu cuenta, ahí te quedas
                de_siempre = actividades.de_siempre(venias.get("actividad"))
                if de_siempre:
                    actividades.ir(de_siempre)
            if venias:
                poner_tema(venias.get("tema"), venias.get("paquete", ""))
            ruta_base().unlink(missing_ok=True)
    llegue()
    if suya and suya["recuerda"] and era != destino:
        try:
            abrir_ventanas(destino, suya["actividad"])
        except (ventanas.SinVentanas, dbus.DBusException) as error:
            print(error, file=sys.stderr, flush=True)
    return True


def quitar(cuales):
    """Quita las Actividades de unas caras que se vaciaron, y las que hayan quedado sin cara. Lo que tuvieran abierto pasa al escritorio."""
    with turno():
        actividades = Actividades()
        for ident in actividades.todas():
            sin_cara = not propias.por_actividad(ident) and (ident in cuales or actividades.es_de_una_cara(ident))
            if sin_cara and ident != actividades.actual():
                actividades.quitar(ident)
    return True


def se_cierra():
    """¿Plasma está cerrando la sesión? Entonces las ventanas que faltan no las cerró la persona."""
    try:
        return bool(dbus.SessionBus().call_blocking("org.kde.ksmserver", "/KSMServer", "org.kde.KSMServerInterface", "isShuttingDown", "", (), timeout=2))
    except dbus.DBusException:
        return False


def se_apaga():
    """¿Se está cerrando la sesión? Entonces ya no hay a quién mudar: lo hace la siguiente (andromeda-cubo-pendiente.service)."""
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        return subprocess.run(["systemctl", "--user", "is-system-running"], capture_output=True, text=True, timeout=5, check=False).stdout.strip() == "stopping"
    return False


def regresar():
    """Si algo se cerró de golpe estando en una cara propia: al escritorio de siempre, con su tema."""
    if not base() or se_apaga():
        return True
    try:
        return mudar("escritorio", apunta=False)
    except (dbus.DBusException, OSError, subprocess.SubprocessError) as error:
        print(f"regresar: {error}", file=sys.stderr, flush=True)
        return False
