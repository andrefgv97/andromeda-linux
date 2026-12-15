"""El cursor de cada agente: el del tema Breeze teñido de su color, con su nombre al lado.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import struct
from pathlib import Path

BASE = Path("/usr/share/icons/breeze_cursors/cursors")
IMAGEN = 0xFFFD0002
# Los que más se ven; los demás los hereda el tema.
FORMAS = ("default", "left_ptr", "pointer", "text", "wait", "progress", "grab", "grabbing", "move", "crosshair", "help",
          "not-allowed", "col-resize", "row-resize", "size_hor", "size_ver", "size_fdiag", "size_bdiag", "all-scroll")
CON_NOMBRE = {"default", "left_ptr", "pointer", "text"}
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


def escribir(imagenes):
    cabeza = struct.pack("<4s3I", b"Xcur", 16, 0x10000, len(imagenes))
    lugar = 16 + 12 * len(imagenes)
    indice, cuerpo = b"", b""
    for tamano, ancho, alto, x, y, espera, pixeles in imagenes:
        indice += struct.pack("<3I", IMAGEN, tamano, lugar + len(cuerpo))
        cuerpo += struct.pack("<9I", 36, IMAGEN, tamano, 1, ancho, alto, x, y, espera) + pixeles
    return cabeza + indice + cuerpo


def _tenir(imagen, color, nombre, letra):
    from PIL import Image, ImageChops, ImageDraw, ImageFont
    tamano, ancho, alto, x, y, espera, pixeles = imagen
    # Los cursores guardan el color ya multiplicado por la transparencia («BGRa»).
    dibujo = Image.frombuffer("RGBa", (ancho, alto), pixeles, "raw", "BGRa", 0, 1).convert("RGBA")
    luz = dibujo.convert("RGB").convert("L")
    alfa = dibujo.getchannel("A")
    canales = [luz.point(lambda v, c=c: int(c + (255 - c) * v / 255)) for c in color]
    tenido = Image.merge("RGBA", (*canales, alfa))
    # La sombra (lo casi transparente) se queda oscura.
    solido = alfa.point(lambda v: 255 if v > 150 else 0)
    dibujo = Image.composite(tenido, dibujo, solido)
    if nombre:
        fuente = ImageFont.truetype(letra, max(9, round(tamano * 0.46))) if letra else ImageFont.load_default()
        caja = fuente.getbbox(nombre)
        margen = max(4, tamano // 5)
        largo, grueso = caja[2] - caja[0] + margen * 2, round(tamano * 0.46) + margen
        ix, iy = round(x + tamano * 0.62), round(y + tamano * 0.82)
        lienzo = Image.new("RGBA", (max(ancho, ix + largo + 2), max(alto, iy + grueso + 2)), (0, 0, 0, 0))
        lienzo.paste(dibujo, (0, 0))
        capa = Image.new("RGBA", lienzo.size, (0, 0, 0, 0))
        pluma = ImageDraw.Draw(capa)
        pluma.rounded_rectangle((ix, iy, ix + largo, iy + grueso), radius=grueso / 2.4, fill=(*color, 255),
                                outline=(255, 255, 255, 235), width=max(1, tamano // 24))
        claro = (color[0] * 299 + color[1] * 587 + color[2] * 114) / 1000 > 150
        pluma.text((ix + margen - caja[0], iy + grueso / 2), nombre, font=fuente, anchor="lm",
                   fill=(18, 14, 46, 255) if claro else (255, 255, 255, 255))
        dibujo = Image.alpha_composite(lienzo, capa)
        ancho, alto = dibujo.size
    r, g, b, a = dibujo.split()
    r, g, b = (ImageChops.multiply(c, a) for c in (r, g, b))
    return tamano, ancho, alto, x, y, espera, Image.merge("RGBA", (b, g, r, a)).tobytes()


def crear_tema(destino, color, nombre, letra="/usr/share/fonts/andromeda/Tomorrow-SemiBold.ttf", tamanos=(24, 48)):
    """Escribe en «destino» un tema de cursores de un color. Devuelve su nombre."""
    destino = Path(destino)
    (destino / "cursors").mkdir(parents=True, exist_ok=True)
    (destino / "index.theme").write_text(f"[Icon Theme]\nName={destino.name}\nInherits=breeze_cursors\n")
    letra = letra if Path(letra).is_file() else None
    for forma in FORMAS:
        origen = BASE / forma
        if not origen.is_file():
            continue
        imagenes = [_tenir(i, color, nombre if forma in CON_NOMBRE else "", letra)
                    for i in leer(origen.read_bytes()) if i[0] in tamanos]
        if imagenes:
            (destino / "cursors" / forma).write_bytes(escribir(imagenes))
    return destino.name


def flecha(color, tamano=24):
    """Solo la flecha, sin nombre, para las capturas que ve el agente: (imagen, x, y) de su punta."""
    from PIL import Image
    crudo = next(i for i in leer((BASE / "default").read_bytes()) if i[0] == tamano)
    _, ancho, alto, x, y, _, pixeles = _tenir(crudo, color, "", None)
    return Image.frombuffer("RGBa", (ancho, alto), pixeles, "raw", "BGRa", 0, 1).convert("RGBA"), x, y
