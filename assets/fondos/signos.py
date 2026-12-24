#!/usr/bin/env python3
"""Las letras de la lluvia de código: una hoja con 128 signos (código y música).

    signos.py MARTIANMONO.ttf NOTOMUSIC.ttf CARPETA

En la hoja, el rojo es el signo; el verde, su resplandor; y el azul dice si es de música. Los signos de
música salen de Noto Music y los de código, de Martian Mono (las dos con licencia OFL).

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

CODIGO = "0123456789ABCDEFGHJKLMNPQRSTUVXYZ{}[]()<>;:=+*/\\|&%$#@!?~^_-ƒ¥£€¢µß≈≠øð÷×±§¶†‡«»¿abdefhknqtyzruj"
MUSICA = "𝄞𝄢𝄡♩♪♫♬♭♮♯𝄪𝄫𝄐𝄽𝄾𝄿𝅘𝅥𝅮𝅘𝅥𝅯𝄆𝄇𝄋𝄌𝆑𝆏𝆮𝇇𝄴𝄵𝅗𝅥𝄔𝄇𝄞"
COLUMNAS, RENGLONES, ANCHO, ALTO = 16, 8, 64, 88


def grafemas(texto):
    """Las notas con plica son varios signos pegados: van juntos."""
    juntos = []
    for x in texto:
        if juntos and 0x1D165 <= ord(x) <= 0x1D172:
            juntos[-1] += x
        else:
            juntos.append(x)
    return juntos


def signo(texto, ruta, alto_util, volteado):
    letra = ImageFont.truetype(str(ruta), 200)
    if "Martian" in str(ruta):
        letra.set_variation_by_axes([600, 100])
    caja = letra.getbbox(texto)
    if caja[2] - caja[0] < 2:
        return np.zeros((ALTO, ANCHO), np.uint8)
    im = Image.new("L", (caja[2] - caja[0] + 8, caja[3] - caja[1] + 8))
    ImageDraw.Draw(im).text((4 - caja[0], 4 - caja[1]), texto, font=letra, fill=255)
    a = np.asarray(im)
    if volteado:
        a = a[:, ::-1]
    e = min(46 / a.shape[1], alto_util / a.shape[0])
    a = cv2.resize(a, (max(1, round(a.shape[1] * e)), max(1, round(a.shape[0] * e))), interpolation=cv2.INTER_AREA)
    celda = np.zeros((ALTO, ANCHO), np.uint8)
    y, x = (ALTO - a.shape[0]) // 2, (ANCHO - a.shape[1]) // 2
    celda[y:y + a.shape[0], x:x + a.shape[1]] = a
    return celda


def main():
    mono, musica, salida = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    salida.mkdir(parents=True, exist_ok=True)
    codigo, notas = list(CODIGO)[:96], grafemas(MUSICA)[:32]
    assert len(codigo) == 96, len(codigo)
    todos = [(x, mono, i % 3 == 1) for i, x in enumerate(codigo)] + [(notas[i % len(notas)], musica, False) for i in range(32)]
    hoja = np.zeros((RENGLONES * ALTO, COLUMNAS * ANCHO, 3), np.uint8)
    for i, (x, ruta, volteado) in enumerate(todos):
        # Los signos bajitos (menos, guion bajo) no se inflan: se quedan de su tamaño.
        util = 60 if ruta == musica else 15 if x in "-_~=" else 46
        celda = signo(x, ruta, util, volteado)
        brillo = cv2.GaussianBlur(celda, (0, 0), 7).astype(np.float32) * 1.9
        y, c = i // COLUMNAS * ALTO, i % COLUMNAS * ANCHO
        hoja[y:y + ALTO, c:c + ANCHO] = np.dstack([celda, np.clip(brillo, 0, 255).astype(np.uint8), np.full_like(celda, 255 if ruta == musica else 0)])
    Image.fromarray(hoja).save(salida / "signos.webp", lossless=True, quality=100, method=6)


main()
