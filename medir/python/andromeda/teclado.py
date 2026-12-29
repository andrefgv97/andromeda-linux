"""El teclado de una cabina: el suyo, y el de la persona mientras ella tiene el control.

Las teclas llegan a la cabina por su número físico, y qué letra es cada una lo decide su KWin. El de la cabina es siempre
de EE. UU., porque con ese cuentan las combinaciones del agente (ei.TECLAS). Con la persona al mando se le presta el suyo:
las mismas distribuciones y opciones que usa en su escritorio, en la que tenga puesta, con Bloq Mayús y Bloq Num como los
trae y, si las usa, con sus teclas pegajosas. Si no, una ñ o una @ de una contraseña saldrían como otra cosa.

KWin 6.8 ya no atiende la señal «reloadConfig»: se entera de que cambiaron sus ajustes por el aviso de KConfig. Al cambiar
de distribución, además, le quita el teclado a quien manda las teclas y le da otro: hay que esperar al nuevo.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import glob
import os
import re
import time
from pathlib import Path

import dbus
import dbus.lowlevel
import dbus.mainloop

from . import comun

LUCES = os.environ.get("ANDROMEDA_LUCES", "/sys/class/leds")
# La tecla que traba cada una, y su señal en el estado del teclado.
MAYUS, NUM = (58, 1 << 1), (69, 1 << 4)


def ajustes(distribuciones, variantes="", opciones="", modelo="pc104"):
    """Un «kxkbrc» que lo dice todo: lo que falte, KWin lo tomaría del sistema o de la sesión de la persona."""
    return (f"[Layout]\nModel={modelo}\nLayoutList={distribuciones}\nVariantList={variantes}\nResetOldOptions=true\nOptions={opciones}\n"
            "SwitchMode=Global\nUse=true\n")


# El de EE. UU., con los acentos, la ñ y los signos del español en AltGr. Las teclas son las mismas, y así, lo que un agente
# escribe en una app de GTK no obliga a KWin a cambiar el mapa de teclas en cada letra con acento.
DE_LA_CABINA = ajustes("us", "altgr-intl")
# Sin teclas pegajosas. «Latch=false» suelta también las que se hayan quedado fijas.
SUELTAS = "[Keyboard]\nStickyKeys=false\nStickyKeysLatch=false\n"


# ── Lo que usa la persona ────────────────────────────────────────────────────
def _leer(archivo, grupo):
    """{clave: valor} de un grupo de ese archivo de KDE. Las marcas («clave[$i]=») se quitan; lo borrado («clave[$d]») queda vacío."""
    try:
        texto = Path(archivo).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    suyo = re.search(rf"^\[{grupo}\](?:\[\$i\])?[ \t]*$(.*?)(?=^\[|\Z)", texto, re.MULTILINE | re.DOTALL)
    pares = (x.partition("=") for x in suyo[1].splitlines()) if suyo else ()
    return {re.sub(r"\[\$\w+\]$", "", k.strip()): v.strip() for k, igual, v in pares if igual or k.rstrip().endswith("[$d]")}


def _suyos(archivo, grupo):
    """Sus ajustes, sobre los que traiga el sistema."""
    carpetas = [c for c in (os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg").split(":") if c]
    dice = {}
    for carpeta in (*reversed(carpetas), comun._xdg("XDG_CONFIG_HOME", ".config")):
        dice.update(_leer(Path(carpeta) / archivo, grupo))
    return dice


def _si(valor):
    return (valor or "").lower() in ("true", "1", "yes", "on")


def de_la_persona():
    """El «kxkbrc» con el que la cabina escribe igual que su escritorio. Se decide como lo decide su KWin: manda lo que ella
    escogió en Preferencias y, si no ha escogido, lo que Plasma tomó del sistema al iniciar la sesión."""
    dice = _suyos("kxkbrc", "Layout")
    sistema = {que: os.environ.get(f"XKB_DEFAULT_{que}", "") for que in ("LAYOUT", "VARIANT", "OPTIONS")}
    cuales, variantes = (dice["LayoutList"], dice.get("VariantList", "")) if dice.get("LayoutList") else (sistema["LAYOUT"], sistema["VARIANT"])
    opciones = dice.get("Options", "") if _si(dice.get("ResetOldOptions")) else sistema["OPTIONS"]
    return ajustes(cuales or "us", variantes, opciones, dice.get("Model") or "pc104")


def pegajosas():
    """El «kaccessrc» de la cabina si la persona aprieta las combinaciones tecla por tecla."""
    dice = _suyos("kaccessrc", "Keyboard")
    if not _si(dice.get("StickyKeys")):
        return SUELTAS
    return "[Keyboard]\nStickyKeys=true\n" + "".join(f"{k}={dice[k]}\n" for k in ("StickyKeysLatch", "StickyKeysAutoOff") if k in dice)


def puesta():
    """Cuál de sus distribuciones tiene puesta ahora en su escritorio, contando desde cero."""
    try:
        bus = _bus(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        try:
            return int(_teclado(bus).getLayout(timeout=2))
        finally:
            bus.close()
    except (KeyError, dbus.DBusException):
        return 0


def luces(ajustes=""):
    """{tecla: ¿está puesta?} según las luces de sus teclados, que su escritorio prende y apaga todas juntas. None si ninguno
    tiene esa luz, si no coinciden o si en sus ajustes esa luz dice otra cosa (qué distribución está puesta)."""
    def luz(nombre, opcion):
        vistas = set()
        for ruta in glob.glob(f"{glob.escape(LUCES)}/*::{nombre}/brightness"):
            try:
                vistas.add(int(Path(ruta).read_text()) > 0)
            except (OSError, ValueError):
                pass
        return vistas.pop() if len(vistas) == 1 and opcion not in ajustes else None
    return {MAYUS: luz("capslock", "grp_led:caps"), NUM: luz("numlock", "grp_led:num")}


# ── El de la cabina ──────────────────────────────────────────────────────────
def _bus(direccion):
    """Una conexión para usar y tirar: esto lo piden varios hilos."""
    return dbus.bus.BusConnection(direccion, mainloop=dbus.mainloop.NULL_MAIN_LOOP)


def _teclado(bus):
    return dbus.Interface(bus.get_object("org.kde.keyboard", "/Layouts", introspect=False), "org.kde.KeyboardLayouts")


class Teclado:
    """El de una cabina abierta. «direccion» es la de su bus privado y «config», la carpeta de ajustes de su KWin."""

    def __init__(self, direccion, config):
        self.direccion, self.config = direccion, Path(config)
        self.tiene, self.cual, self.teclas = DE_LA_CABINA, 0, SUELTAS

    def estrenar(self):
        """Antes de que arranque su KWin."""
        (self.config / "kxkbrc").write_text(self.tiene, encoding="utf-8")
        (self.config / "kaccessrc").write_text(self.teclas, encoding="utf-8")
        suyas = comun._xdg("XDG_CONFIG_HOME", ".config") / "xkb"         # por si la persona se hizo su propia distribución
        if suyas.is_dir():
            (self.config / "xkb").symlink_to(suyas)

    @property
    def prestado(self):
        """¿Está puesto uno que no es el suyo?"""
        return (self.tiene, self.cual, self.teclas) != (DE_LA_CABINA, 0, SUELTAS)

    def _escribir(self, bus, archivo, grupo, clave, texto):
        (self.config / archivo).write_text(texto, encoding="utf-8")
        aviso = dbus.lowlevel.SignalMessage(f"/{archivo}", "org.kde.kconfig.notify", "ConfigChanged")
        claves = dbus.Array([dbus.ByteArray(clave)], signature="ay")
        aviso.append(dbus.Dictionary({grupo: claves}, signature="saay"), signature="a{saay}")
        bus.send_message(aviso)

    def poner(self, manos, texto=DE_LA_CABINA, cual=0, teclas=SUELTAS):
        """Cambia de teclado y no regresa hasta que ya vale para la siguiente tecla. dbus.DBusException o RuntimeError si no se pudo."""
        if (texto, cual, teclas) == (self.tiene, self.cual, self.teclas):
            return
        bus = _bus(self.direccion)
        try:
            teclado = _teclado(bus)
            if teclas != self.teclas:
                self.teclas = None           # a medias no es ninguno: si algo falla, se vuelve a poner
                self._escribir(bus, "kaccessrc", "Keyboard", b"StickyKeys", teclas)
                teclado.getLayout(timeout=5)
                self.teclas = teclas
            if texto != self.tiene:
                antes, self.tiene, self.cual = manos.teclados, None, 0
                self._escribir(bus, "kxkbrc", "Layout", b"LayoutList", texto)
                # Los mensajes se atienden en orden: cuando conteste esto, ya leyó lo nuevo.
                quedaron, pedidas = [str(x[0]) for x in teclado.getLayoutsList(timeout=5)], _leer(self.config / "kxkbrc", "Layout")["LayoutList"].split(",")
                if not quedaron or quedaron != pedidas[:len(quedaron)]:
                    raise RuntimeError(f"KWin se quedó con {quedaron} y se le pidió {pedidas}")
                if not manos.esperar_teclado(antes):
                    raise RuntimeError("KWin no entregó el teclado nuevo")
                self.tiene = texto
            if cual != self.cual and teclado.setLayout(dbus.UInt32(cual), timeout=5):
                self.cual = cual
        finally:
            bus.close()


def trabar(manos, quiere):
    """Deja Bloq Mayús y Bloq Num como se pide, apretando solo la que haga falta."""
    manos.atender()
    for (tecla, senal), valor in quiere.items():
        if valor is None or bool(manos.trabadas & senal) == valor:
            continue
        manos.tecla(tecla, True)
        manos.tecla(tecla, False)
        limite = time.monotonic() + 0.3
        while bool(manos.trabadas & senal) != valor and time.monotonic() < limite:
            time.sleep(0.005)
            manos.atender()
