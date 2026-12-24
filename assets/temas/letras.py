#!/usr/bin/env python3
"""La letra de los temas de Mercury: Alegreya Sans, con las cifras parejas.

Alegreya Sans escribe los números a la antigua: unos suben y otros bajan. En un libro es precioso; en
un reloj, la hora baila. Trae también las cifras de altura completa y del mismo ancho, escondidas en una
función que casi ninguna app enciende. Aquí se hace una letra hermana que ya las trae puestas, con otro
nombre (Alegreya Sans Andromeda) para no confundirse con la original.

    letras.py CARPETA_CON_LAS_ORIGINALES RAÍZ_DEL_REPOSITORIO

Las originales son las de google/fonts (ofl/alegreyasans), de Juan Pablo del Peral para Huerta
Tipográfica, con licencia SIL OFL 1.1: la letra hermana lleva la misma.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import sys
from pathlib import Path

from fontTools.ttLib import TTFont

ESTILOS = ("Regular", "Italic", "Medium", "Bold", "BoldItalic")
CIFRAS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
# Espacios y guiones que no se parten («8:10 p. m.»): sin ellos, esas palabras se escriben con otra letra y se ven chuecas.
FALTAN = {0x202F: 0x2009, 0x2011: 0x2010, 0x2060: 0x200B, 0x200D: 0x200B}
AVISO = """Alegreya Sans Andromeda
Es Alegreya Sans con dos diferencias: sus cifras de siempre son las parejas (de altura completa y del mismo
ancho), y conoce los espacios y guiones que no se parten. La hace assets/temas/letras.py, en
https://github.com/andrefgv97/andromeda-linux
It is Alegreya Sans with two changes: its default figures are the lining, tabular ones, and it knows the
no-break spaces and hyphens.

"""


def hermana(origen, destino):
    letra = TTFont(origen, recalcTimestamp=False)
    for tabla in letra["cmap"].tables:
        for k, cifra in enumerate(CIFRAS):
            if ord("0") + k in tabla.cmap:
                tabla.cmap[ord("0") + k] = f"{cifra}.tf"
        if tabla.isUnicode():
            for este, por in FALTAN.items():
                igual = tabla.cmap.get(por) or tabla.cmap.get(0x2D if este == 0x2011 else por)
                if igual:
                    tabla.cmap.setdefault(este, igual)
    for n in letra["name"].names:
        if n.nameID in (1, 3, 4, 6, 16):
            n.string = str(n).replace("Alegreya Sans", "Alegreya Sans Andromeda").replace("AlegreyaSans", "AlegreyaSansAndromeda")
    if "DSIG" in letra:
        del letra["DSIG"]                           # la firma era de la original
    letra.save(destino)


if __name__ == "__main__":
    de, raiz = Path(sys.argv[1]), Path(sys.argv[2])
    comparte = raiz / "system_files/usr/share"
    for estilo in ESTILOS:
        hermana(next(de.glob(f"*AlegreyaSans-{estilo}.ttf")), comparte / f"fonts/andromeda/AlegreyaSansAndromeda-{estilo}.ttf")
    licencia = next(de.glob("*legreya*OFL.txt")).read_text(encoding="utf-8")
    (comparte / "licenses/andromeda-fonts/AlegreyaSansAndromeda-OFL.txt").write_text(AVISO + licencia, encoding="utf-8")
