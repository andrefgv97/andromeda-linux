"""Los controles de juego, para moverse por la pared de teles del Cubo.

Mientras esa ventana está al frente se leen los que estén conectados, sin quitárselos a nadie: el
juego o Steam los siguen leyendo igual. En /proc/bus/input/devices cada aparato dice qué botones tiene
(un control tiene el de abajo, BTN_SOUTH), y systemd le da permiso a quien está frente al equipo.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import fcntl
import os
import re
import struct
from pathlib import Path

from gi.repository import GLib

EVENTO = struct.Struct("llHHi")           # cuándo, tipo, código y valor (linux/input.h)
TECLA, EJE = 1, 3
BOTONES = {0x130: "a", 0x131: "b", 0x133: "x", 0x134: "y", 0x136: "antes", 0x137: "despues", 0x13B: "menu",
           0x220: "arriba", 0x221: "abajo", 0x222: "izquierda", 0x223: "derecha"}
EJES = {0: ("izquierda", "derecha"), 1: ("arriba", "abajo"), 0x10: ("izquierda", "derecha"), 0x11: ("arriba", "abajo")}
ENTRA, SALE = 0.55, 0.35                  # qué tanto hay que mover la palanca para que cuente, y para que deje de contar


def conectados(raiz="/"):
    """Los «eventN» que son de un control de juego."""
    try:
        texto = (Path(raiz) / "proc/bus/input/devices").read_text(errors="replace")
    except OSError:
        return []
    sale = []
    for aparato in texto.split("\n\n"):
        evento = re.search(r"^H: Handlers=.*\b(event\d+)\b", aparato, re.MULTILINE)
        # Los botones van de 64 en 64, los primeros hasta la derecha.
        botones = (re.search(r"^B: KEY=([0-9a-f ]+)$", aparato, re.MULTILINE) or ["", ""])[1].split()[::-1]
        if evento and len(botones) > 4 and int(botones[4], 16) >> 48 & 1:       # 0x130 = 4 × 64 + 48
            sale.append(Path(raiz) / "dev/input" / evento[1])
    return sale


class Mandos:
    """Cuenta cada botón que se aprieta o se suelta: al_mover(nombre, apretado)."""

    def __init__(self, al_mover, raiz=None):
        self.al_mover = al_mover
        self.raiz = raiz or os.environ.get("ANDROMEDA_MANDOS") or "/"
        self.abiertos = {}                # ruta: (descriptor, vigía, estado)
        self.reloj = 0

    def empezar(self):
        if not self.reloj:
            self.buscar()
            self.reloj = GLib.timeout_add_seconds(2, self.buscar)

    def parar(self):
        if self.reloj:
            GLib.source_remove(self.reloj)
            self.reloj = 0
        for ruta in list(self.abiertos):
            self.cerrar(ruta)

    def buscar(self):
        """También los que se conectan mientras tanto."""
        for ruta in conectados(self.raiz):
            if ruta in self.abiertos:
                continue
            try:
                fd = os.open(ruta, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
            except OSError:
                continue                  # todavía sin permiso, o ya se desconectó
            estado = {"rangos": {eje: self.rango(fd, eje) for eje in EJES}, "ejes": dict.fromkeys(EJES, 0)}
            vigia = GLib.io_add_watch(fd, GLib.PRIORITY_DEFAULT, GLib.IOCondition.IN | GLib.IOCondition.HUP | GLib.IOCondition.ERR, self.leer, ruta)
            self.abiertos[ruta] = (fd, vigia, estado)
        return True

    @staticmethod
    def rango(fd, eje):
        """El mínimo y el máximo de un eje (EVIOCGABS). Las crucetas van de -1 a 1."""
        datos = bytearray(24)
        try:
            fcntl.ioctl(fd, 0x80184540 + eje, datos)
        except OSError:
            return (-1, 1) if eje >= 0x10 else (-32768, 32767)
        _, menos, mas, *_ = struct.unpack("6i", datos)
        return (menos, mas) if mas > menos else (-1, 1)

    def cerrar(self, ruta, quitar=True):
        fd, vigia, estado = self.abiertos.pop(ruta)
        if quitar:
            GLib.source_remove(vigia)
        os.close(fd)
        for eje, lado in estado["ejes"].items():
            if lado:                      # se fue con la palanca empujada
                self.al_mover(EJES[eje][lado > 0], False)

    def leer(self, fd, condicion, ruta):
        try:
            datos = os.read(fd, EVENTO.size * 64)
        except BlockingIOError:
            return True
        except OSError:
            datos = b""
        if not datos:
            self.cerrar(ruta, quitar=False)
            return False
        estado = self.abiertos[ruta][2]
        for _, _, tipo, codigo, valor in EVENTO.iter_unpack(datos[:len(datos) // EVENTO.size * EVENTO.size]):
            if tipo == TECLA and codigo in BOTONES and valor in (0, 1):
                self.al_mover(BOTONES[codigo], valor == 1)
            elif tipo == EJE and codigo in EJES:
                menos, mas = estado["rangos"][codigo]
                cuanto, antes = 2 * (valor - menos) / (mas - menos) - 1, estado["ejes"][codigo]
                ahora = (cuanto > 0) - (cuanto < 0) if abs(cuanto) > (SALE if antes else ENTRA) else 0
                if ahora != antes:
                    estado["ejes"][codigo] = ahora
                    if antes:
                        self.al_mover(EJES[codigo][antes > 0], False)
                    if ahora:
                        self.al_mover(EJES[codigo][ahora > 0], True)
        return True
