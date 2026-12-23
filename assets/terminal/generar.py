#!/usr/bin/env python3
"""Sudo en la terminal: lo pasa a pixeles y lo escribe con medios bloques de color.

Toma las poses de Despegue, las reduce a unas decenas de pixeles y vuelve a dibujar los
ojos y el pico a mano, porque a ese tamaño se pierden. Cada renglón de la terminal lleva
dos renglones de pixeles (▀ con un color arriba y otro abajo).

    python3 assets/terminal/generar.py              escribe los .ansi en system_files/
    python3 assets/terminal/generar.py muestra.png  además, una hoja ampliada para verlos

SPDX-FileCopyrightText: 2026 Andromeda Phantom
SPDX-License-Identifier: CC-BY-NC-4.0
"""

import pathlib
import sys

from PIL import Image, ImageEnhance

RAIZ = pathlib.Path(__file__).resolve().parents[2]
POSES = RAIZ / "system_files/usr/share/plasma/plasmoids/org.andromeda.despegue/contents/images"
DESTINO = RAIZ / "system_files/usr/share/andromeda/saludo"

ANILLO = (226, 240, 255)
IRIS = (34, 211, 238)
HONDO = (12, 132, 190)
PUPILA = (10, 10, 30)
BRILLO = (255, 255, 255)
PICO = (52, 60, 88)
PICO_CLARO = (112, 122, 156)
CEJA = (30, 24, 84)
NOCHE = (34, 31, 70)

# Un ojo de 4 × 4: anillo claro, iris cian, pupila y su brillo.
OJO = ["aiia",
       "ibpi",
       "ippd",
       "adda"]
# El superusuario frunce el ceño: la ceja tapa la mitad de arriba.
OJO_SERIO_IZQ = ["cc..",
                 "acca",
                 "ibpi",
                 "appa"]
OJO_SERIO_DER = ["..cc",
                 "acca",
                 "ibpi",
                 "appa"]
TINTA = {"a": ANILLO, "i": IRIS, "d": HONDO, "p": PUPILA, "b": BRILLO, "c": CEJA}

# pose, alto en pixeles, recorte (izq, arriba, der, abajo), ojos (izq y der) y pico
DIBUJOS = {
    "piloto": ("sudo-piloto-saluda", 40, (7, 0, 38, 20), ((15, 8), (21, 8)), (19, 13), "normal"),
    "dj": ("sudo-dj", 38, (0, 0, 37, 20), ((11, 5), (17, 5)), (15, 10), "normal"),
    "superusuario": ("sudo-superusuario", 38, (3, 0, 28, 20), ((10, 4), (17, 4)), (14, 9), "serio"),
}


def reducir(nombre, alto):
    im = Image.open(POSES / f"{nombre}@2x.png").convert("RGBA")
    im = im.crop(im.getbbox())
    chica = im.resize((round(im.width * alto / im.height), alto), Image.BOX)
    chica = ImageEnhance.Contrast(ImageEnhance.Color(chica).enhance(1.25)).enhance(1.12)
    return chica


def ojo(im, donde, dibujo):
    for y, renglon in enumerate(dibujo):
        for x, letra in enumerate(renglon):
            if letra in TINTA:
                im.putpixel((donde[0] + x, donde[1] + y), TINTA[letra] + (255,))


def pico(im, donde):
    x, y = donde
    for dx, dy, color in ((0, 0, PICO_CLARO), (1, 0, PICO), (2, 0, PICO), (1, 1, PICO)):
        im.putpixel((x + dx, y + dy), color + (255,))


def tinta(pixel):
    """El color opaco de un pixel, o nada si casi no se ve. La terminal no sabe de vidrio:
    lo translúcido (el casco, las orillas) se mezcla con una noche como la de Konsole."""
    r, g, b, a = pixel
    if a < 55:
        return None
    return tuple(round(c * a / 255 + n * (255 - a) / 255) for c, n in zip((r, g, b), NOCHE))


def ansi(im):
    """Los renglones de la terminal: dos renglones de pixeles en cada uno."""
    renglones = []
    ancho, alto = im.size
    for y in range(0, alto, 2):
        partes, antes = [], None
        for x in range(ancho):
            arriba = im.getpixel((x, y))
            abajo = im.getpixel((x, y + 1)) if y + 1 < alto else (0, 0, 0, 0)
            a, b = tinta(arriba), tinta(abajo)
            if a and b:
                estilo, letra = f"\033[38;2;{a[0]};{a[1]};{a[2]};48;2;{b[0]};{b[1]};{b[2]}m", "▀"
            elif a:
                estilo, letra = f"\033[0;38;2;{a[0]};{a[1]};{a[2]}m", "▀"
            elif b:
                estilo, letra = f"\033[0;38;2;{b[0]};{b[1]};{b[2]}m", "▄"
            else:
                estilo, letra = "\033[0m", " "
            if estilo != antes:
                partes.append(estilo)
                antes = estilo
            partes.append(letra)
        renglones.append("".join(partes) + "\033[0m")
    return "\n".join(renglones) + "\n"


def main():
    DESTINO.mkdir(parents=True, exist_ok=True)
    hechos = []
    for nombre, (pose, alto, corte, ojos, donde_pico, gesto) in DIBUJOS.items():
        im = reducir(pose, alto)
        if gesto == "serio":
            ojo(im, ojos[0], OJO_SERIO_IZQ)
            ojo(im, ojos[1], OJO_SERIO_DER)
        else:
            ojo(im, ojos[0], OJO)
            ojo(im, ojos[1], OJO)
        pico(im, donde_pico)
        busto = im.crop((corte[0], corte[1], min(corte[2], im.width), corte[3]))
        (DESTINO / f"{nombre}.ansi").write_text(ansi(busto), encoding="utf-8")
        (DESTINO / f"{nombre}-entero.ansi").write_text(ansi(im), encoding="utf-8")
        hechos.append((im, busto))
    if len(sys.argv) > 1:
        escala = 12
        hoja = Image.new("RGB", (sum(max(a.width, b.width) for a, b in hechos) * escala + 60, 70 * escala), (24, 22, 48))
        x = 0
        for entero, busto in hechos:
            for im, y in ((entero, 0), (busto, 46 * escala)):
                g = im.resize((im.width * escala, im.height * escala), Image.NEAREST)
                hoja.paste(g, (x, y), g)
            x += max(entero.width, busto.width) * escala + 20
        hoja.save(sys.argv[1])


if __name__ == "__main__":
    main()
