#!/usr/bin/env python3
"""Andromeda Linux — imágenes del fondo «Lluvia de código y notas».

Cada columna de la lluvia es una tira ya dibujada: caracteres de código en cian
(con la letra Martian Mono) y notas musicales dibujadas aquí a mano (negras,
corcheas y semicorcheas en violeta y rosa). La cabeza de la tira, abajo, brilla casi
blanca y la cola se apaga hacia arriba. En QML solo se mueven las tiras, que es muy
barato. También sale el fondo oscuro con su resplandor violeta y la vista previa.

    python3 assets/lluvia/generar.py <letra Martian Mono .ttf> <carpeta de imágenes> [carpeta contents del fondo fijo]

Lo normal es correr assets/lluvia/generar.sh, que baja la letra y lo deja todo en su lugar.
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

CODIGO = "01{}<>;=7AF3E9#ƒ[]()/*+-:x$&%"
TIRAS = 24          # tiras distintas
LARGO = 26          # caracteres por tira
CELDA = 22          # alto de cada carácter, a tamaño normal
ANCHO = 22
azar = np.random.default_rng(20261208)

CIAN = (34, 211, 238)
VIOLETA = (167, 139, 250)
ROSA = (244, 114, 182)


def nota(dibujo, x, y, tam, color, tipo):
    """Una nota musical dibujada a mano en una celda que empieza en (x, y)."""
    cabeza_w, cabeza_h = tam * 0.42, tam * 0.30
    cx, cy = x + tam * 0.36, y + tam * 0.74
    dibujo.ellipse((cx - cabeza_w / 2, cy - cabeza_h / 2, cx + cabeza_w / 2, cy + cabeza_h / 2), fill=color)
    plica_x = cx + cabeza_w / 2 - tam * 0.04
    arriba = y + tam * 0.12
    grosor = max(1, round(tam * 0.07))
    dibujo.line((plica_x, cy, plica_x, arriba), fill=color, width=grosor)
    if tipo >= 1:  # corchea: un gancho
        dibujo.line((plica_x, arriba, plica_x + tam * 0.24, arriba + tam * 0.24), fill=color, width=grosor)
    if tipo >= 2:  # semicorchea: dos
        dibujo.line((plica_x, arriba + tam * 0.16, plica_x + tam * 0.24, arriba + tam * 0.40), fill=color, width=grosor)


def tira(letra, escala, numero):
    """Una columna de caracteres; la cabeza abajo brilla y la cola se apaga arriba."""
    celda = CELDA * escala
    ancho = ANCHO * escala
    im = Image.new("RGBA", (ancho, celda * LARGO), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(1000 + numero)
    for i in range(LARGO):
        # 0 arriba (cola) … 1 abajo (cabeza).
        avance = (i + 1) / LARGO
        alfa = int(255 * (0.08 + 0.62 * avance ** 1.8))
        y = i * celda
        if rng.random() < 0.16:
            color = ROSA if rng.random() < 0.35 else VIOLETA
            nota(d, 0, y, celda, color + (min(255, alfa + 40),), int(rng.integers(0, 3)))
        else:
            caracter = CODIGO[int(rng.integers(0, len(CODIGO)))]
            color = CIAN + (alfa,)
            if i == LARGO - 1:
                color = (224, 250, 255, 255)  # la cabeza
            d.text((ancho / 2, y + celda / 2), caracter, font=letra, fill=color, anchor="mm")
    # Un poco de resplandor alrededor de los caracteres brillantes.
    brillo = im.filter(ImageFilter.GaussianBlur(2.2 * escala))
    return Image.alpha_composite(brillo, im)


def fondo(ancho, alto):
    yy, xx = np.mgrid[0:alto, 0:ancho]
    x = xx / ancho
    y = yy / alto
    base = np.array([5, 5, 13], float)
    color = np.broadcast_to(base, (alto, ancho, 3)).copy()
    # Resplandor violeta desde abajo, como en el lienzo, y un poco de cian arriba a la izquierda.
    violeta = np.exp(-(((x - 0.5) / 0.55) ** 2 + ((y - 1.15) / 0.5) ** 2))
    cian = np.exp(-(((x - 0.12) / 0.35) ** 2 + ((y + 0.05) / 0.35) ** 2))
    color += violeta[..., None] * np.array([70, 40, 150]) + cian[..., None] * np.array([6, 30, 40])
    color += azar.normal(0, 2.2, (alto, ancho))[..., None]
    return Image.fromarray(color.clip(0, 255).astype(np.uint8), "RGB")


def estatico(tiras, ancho, alto, escala=1.0):
    """Un cuadro fijo de la lluvia (para la lista de fondos y la vista previa).
    tiras: las de tamaño doble; escala: 1.0 = columnas de tamaño normal."""
    lienzo = fondo(ancho, alto).convert("RGBA")
    rng = np.random.default_rng(7)
    separacion = 26 * escala
    for c in range(int(ancho / separacion) + 1):
        lejos = rng.random() < 0.35
        factor = escala * (0.72 if lejos else 1.0) / 2
        t = tiras[int(rng.integers(0, len(tiras)))]
        t = t.resize((max(1, int(t.width * factor)), max(1, int(t.height * factor))), Image.LANCZOS)
        if lejos:
            t.putalpha(t.getchannel("A").point(lambda a: int(a * 0.5)))
        y = int(rng.integers(-t.height, alto))
        recorte = (0, -y if y < 0 else 0, t.width, t.height)
        lienzo.alpha_composite(t.crop(recorte), (int(c * separacion), max(0, y)))
    return lienzo.convert("RGB")


def main():
    letra_ruta, salida = sys.argv[1], Path(sys.argv[2])
    previa = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    salida.mkdir(parents=True, exist_ok=True)
    tiras_2x = []
    for escala, sufijo in ((1, ""), (2, "@2x")):
        letra = ImageFont.truetype(letra_ruta, int(CELDA * escala * 0.72))
        try:
            letra.set_variation_by_axes([500, 100])
        except (OSError, AttributeError):
            pass
        for n in range(TIRAS):
            imagen = tira(letra, escala, n)
            imagen.save(salida / f"tira-{n:02d}{sufijo}.png", optimize=True)
            if escala == 2:
                tiras_2x.append(imagen)
    fondo(1920, 1080).save(salida / "fondo.jpg", quality=90, optimize=True)
    fondo(3840, 2160).save(salida / "fondo@2x.jpg", quality=88, optimize=True)
    # La versión fija: para la lista de fondos normales, el inicio de sesión y el bloqueo.
    if previa:
        (previa / "images").mkdir(parents=True, exist_ok=True)
        grande = estatico(tiras_2x, 3840, 2160, escala=2.0)
        grande.save(previa / "images" / "3840x2160.jpg", quality=90, optimize=True)
        grande.resize((1920, 1080), Image.LANCZOS).save(previa / "images" / "1920x1080.jpg", quality=90, optimize=True)
        grande.resize((640, 360), Image.LANCZOS).save(previa / "screenshot.png", optimize=True)
    print("listo:", len(list(salida.glob("tira-*.png"))), "tiras")


if __name__ == "__main__":
    main()
