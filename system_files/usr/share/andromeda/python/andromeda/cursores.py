"""El cursor de cada agente: la flecha del tema Breeze teñida de su color.

Va en las capturas que ve el agente. En la ventana de Cabinas, el cursor lo dibuja la propia
ventana (Cursor.qml), con el nombre al lado y del mismo color.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import struct
from pathlib import Path

BASE = Path("/usr/share/icons/breeze_cursors/cursors")
IMAGEN = 0xFFFD0002
COLORES = {"violeta": (139, 92, 246), "cian": (34, 211, 238), "rosa": (244, 114, 182), "ambar": (251, 191, 36),
           "verde": (52, 211, 153), "coral": (251, 113, 98)}


def leer(datos):
    """Las imágenes de un archivo Xcursor: [(tamaño, ancho, alto, x, y, espera, octetos BGRA)]."""
    if datos[:4] != b"Xcur":
        raise ValueError("no es un cursor")
    imagenes = []
    for i in range(struct.unpack_from("<I", datos, 12)[0]):
        tipo, tamano, lugar = struct.unpack_from("<3I", datos, 16 + 12 * i)
        if tipo == IMAGEN:
            ancho, alto, x, y, espera = struct.unpack_from("<5I", datos, lugar + 16)
            imagenes.append((tamano, ancho, alto, x, y, espera, datos[lugar + 36:lugar + 36 + ancho * alto * 4]))
    return imagenes


def flecha(color, tamano=24):
    """(imagen, x, y): la flecha de ese color y dónde está su punta."""
    from PIL import Image
    _, ancho, alto, x, y, _, pixeles = next(i for i in leer((BASE / "default").read_bytes()) if i[0] == tamano)
    # Los cursores guardan el color ya multiplicado por la transparencia («BGRa»).
    dibujo = Image.frombuffer("RGBa", (ancho, alto), pixeles, "raw", "BGRa", 0, 1).convert("RGBA")
    luz, alfa = dibujo.convert("RGB").convert("L"), dibujo.getchannel("A")
    canales = [luz.point(lambda v, c=c: int(c + (255 - c) * v / 255)) for c in color]
    # La sombra (lo casi transparente) se queda oscura.
    return Image.composite(Image.merge("RGBA", (*canales, alfa)), dibujo, alfa.point(lambda v: 255 if v > 150 else 0)), x, y
