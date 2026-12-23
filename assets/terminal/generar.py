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

BORDE = (24, 20, 58)
PUPILA = (14, 18, 52)
BRILLO = (255, 255, 255)
IRIS = (62, 128, 232)
CLARO = (150, 226, 255)
BLANCO = (222, 218, 240)
CEJA = (26, 38, 140)
PICO = (66, 70, 104)
PICO_CLARO = (138, 146, 188)
BOCA = (168, 44, 72)
NOCHE = (34, 31, 70)

# Un ojo de 4 × 5: el delineado, la pupila con su brillo y el iris, que se aclara abajo.
OJO = [".nn.",
       "nbpn",
       "nppn",
       "iiii",
       ".ll."]
# El superusuario frunce el ceño: la ceja baja hacia el pico.
OJO_SERIO_IZQ = ["cc..",
                 "nncc",
                 "nbpn",
                 "ippi",
                 ".ll."]
OJO_SERIO_DER = ["..cc",
                 "ccnn",
                 "nbpn",
                 "ippi",
                 ".ll."]
PICO_ABIERTO = [".hs.",
                "ssss",
                ".mm."]
PICO_CERRADO = [".hs.",
                "ssss",
                ".ss."]
# El vinilo del DJ, con su galaxia en la etiqueta.
VINILO = ["...rrrr...",
          ".rroootrr.",
          ".roooootr.",
          "roooeeooor",
          "rooevveoor",
          "rooevveoor",
          "roooeeooor",
          ".rtooooor.",
          ".rrtooorr.",
          "...rrrr..."]
# Sus audífonos: azul sobre azul no se verían, así que van más claros que las plumas.
AUDIFONOS = ["....aa.......aa....",
             "...a...........a...",
             "..a.............a..",
             ".a...............a.",
             ".a...............a.",
             "zz..............kz.",
             "zk..............kzz",
             "zk..............kyz",
             "zk..............kyz",
             "zk..............kzz",
             ".z...............z."]
TINTA = {"n": BORDE, "p": PUPILA, "b": BRILLO, "i": IRIS, "l": CLARO, "c": CEJA, "h": PICO_CLARO, "s": PICO, "m": BOCA, "w": BLANCO,
         "r": (92, 116, 214), "o": (20, 20, 40), "t": (188, 200, 246), "e": (104, 84, 214), "v": (196, 172, 255),
         "a": (150, 134, 255), "z": (112, 90, 240), "k": (70, 208, 226), "y": (186, 244, 255)}

# pose, alto en pixeles, recorte (izq, arriba, der, abajo), ojos (izq y der) y pico
DIBUJOS = {
    "piloto": ("sudo-piloto-saluda", 40, (1, 0, 30, 20), ((10, 11), (18, 9)), (14, 14), "normal"),
    "dj": ("sudo-dj", 38, (0, 0, 34, 20), ((15, 8), (23, 8)), (19, 12), "normal"),
    "superusuario": ("sudo-superusuario", 38, (4, 0, 29, 20), ((10, 8), (19, 8)), (15, 12), "serio"),
}


def reducir(nombre, alto):
    im = Image.open(POSES / f"{nombre}@2x.png").convert("RGBA")
    im = im.crop(im.getbbox())
    chica = im.resize((round(im.width * alto / im.height), alto), Image.BOX)
    chica = ImageEnhance.Contrast(ImageEnhance.Color(chica).enhance(1.25)).enhance(1.12)
    return chica


def dibuja(im, donde, dibujo):
    for y, renglon in enumerate(dibujo):
        for x, letra in enumerate(renglon):
            if letra in TINTA:
                im.putpixel((donde[0] + x, donde[1] + y), TINTA[letra] + (255,))


def limpia(im, donde, ancho=4, alto=5):
    """Quita el ojo chiquito y borroso: deja las plumas blancas de la cara."""
    dibuja(im, donde, ["w" * ancho] * alto)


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
        for donde, mirada in zip(ojos, (OJO_SERIO_IZQ, OJO_SERIO_DER) if gesto == "serio" else (OJO, OJO)):
            limpia(im, donde)
            dibuja(im, donde, mirada)
        dibuja(im, donde_pico, PICO_CERRADO if gesto == "serio" else PICO_ABIERTO)
        if nombre == "dj":
            im.paste((0, 0, 0, 0), (0, 3, 8, 16))
            dibuja(im, (0, 4), VINILO)
            dibuja(im, (12, 2), AUDIFONOS)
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
