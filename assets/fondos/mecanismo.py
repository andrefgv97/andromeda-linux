#!/usr/bin/env python3
"""Lo que se le graba al reloj del tema Metal: el perlado de la platina, las franjas de los puentes, la esfera de
esmalte y las letras.

    mecanismo.py CARPETA                 lo que necesita modelos/calibre.py
    mecanismo.py CARPETA DESTINO         con las fotos ya tomadas, las imágenes del fondo

Las medidas van en milímetros.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from cinta import encoge_luz, guarda, sudo_saluda

RAIZ = Path(__file__).resolve().parents[2]
LETRAS = RAIZ / "system_files/usr/share/fonts/andromeda"
CAMPO = (40.0, 26.0)                                                             # lo que cubren las imágenes, con el centro en medio
TAU = 2 * math.pi


def letra(nombre, t):
    return ImageFont.truetype(str(LETRAS / nombre), round(t))


def perlado():
    """Manchitas redondas de lija, una encima de la otra. RG: hacia dónde van sus rayas; B: el relieve."""
    n, paso, r = 1024, 1024 / 8, 1024 / 8 * 0.86                                 # 8 manchas por lado; se repite sin costura
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    orden = np.full((n, n), -1.0, np.float32)
    dx, dy = np.zeros((n, n), np.float32), np.zeros((n, n), np.float32)
    for j in range(-2, 11):                                                      # la de abajo tapa a la de arriba y la derecha a la izquierda
        for i in range(-2, 11):
            cx, cy = (i + 0.5 * (j % 2)) * paso, j * paso
            u, v = x - cx, y - cy
            mejor = (u * u + v * v < r * r) & (j * 100 + i > orden)
            orden[mejor] = j * 100 + i
            dx[mejor], dy[mejor] = u[mejor], v[mejor]
    d = np.hypot(dx, dy)
    tx, ty = -dy / np.maximum(d, 1e-3), dx / np.maximum(d, 1e-3)
    g = np.random.default_rng(5)
    surcos = np.interp(d.ravel(), np.arange(200), cv2.GaussianBlur(g.standard_normal((1, 200)).astype(np.float32), (0, 0), 0.8).ravel()).reshape(d.shape)
    alto = 0.5 + 0.16 * surcos - 0.30 * (d / r) ** 2
    return np.dstack([tx * 0.5 + 0.5, -ty * 0.5 + 0.5, np.clip(alto, 0, 1)])


def franjas():
    """Las franjas de los puentes: cada una es una pasada de la muela, que deja arcos. Una franja, a lo ancho."""
    n = 512
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    s = x * 2 - 1
    g = np.random.default_rng(8)
    pendiente = np.clip(s * 1.25, -0.97, 0.97)
    tx, ty = np.sqrt(1 - pendiente ** 2), -pendiente
    # Los arcos: cada uno sube del centro a las orillas
    arco = (y + 0.40 * (1 - np.sqrt(np.maximum(0, 1 - (s * 0.78) ** 2)))) * n
    ruido = cv2.GaussianBlur(np.tile(g.standard_normal((1, n)).astype(np.float32), (1, 3)), (0, 0), 0.9)[0, n:2 * n]
    surcos = np.interp(arco % n, np.arange(n), ruido)
    alto = 0.55 + 0.13 * surcos + 0.22 * (1 - s * s)
    return np.dstack([tx * 0.5 + 0.5, ty * 0.5 + 0.5, np.clip(alto, 0, 1)])


def esfera():
    """La carita: esmalte blanco, números de pluma y su segundero chiquito."""
    n = 2048
    g = np.random.default_rng(4)
    b = np.zeros((n, n, 3), np.float32) + np.array([0.955, 0.945, 0.915], np.float32)
    b *= 1 + 0.006 * cv2.GaussianBlur(g.standard_normal((n, n)).astype(np.float32), (0, 0), 9)[..., None] * 9
    i = Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(i)
    c, tinta = n / 2, (24, 24, 30)
    def en(a, r, cx=c, cy=c):
        return cx + r * n / 2 * math.sin(a), cy - r * n / 2 * math.cos(a)
    for r in (0.925, 0.870):
        d.ellipse([c - r * c, c - r * c, c + r * c, c + r * c], None, tinta, 5)
    for m in range(60):
        a = TAU * m / 60
        d.line([en(a, 0.870), en(a, 0.925)], tinta, 15 if m % 5 == 0 else 6)
    f = letra("InstrumentSerif-Italic.ttf", 300)
    for h in range(1, 13):
        if h == 6:
            continue
        x, y = en(TAU * h / 12, 0.705)
        d.text((x, y), str(h), tinta, font=f, anchor="mm")
    cx, cy = en(math.pi, 0.500)                                                  # el segundero
    R = 0.268
    d.ellipse([cx - R * c, cy - R * c, cx + R * c, cy + R * c], (232, 229, 220), tinta, 4)
    d.ellipse([cx - (R - 0.030) * c, cy - (R - 0.030) * c, cx + (R - 0.030) * c, cy + (R - 0.030) * c], None, tinta, 3)
    for m in range(60):
        a = TAU * m / 60
        d.line([en(a, R - (0.062 if m % 15 == 0 else 0.030), cx, cy), en(a, R, cx, cy)], tinta, 9 if m % 15 == 0 else 5 if m % 5 == 0 else 3)
    f = letra("HankenGrotesk-Variable.ttf", 62)
    for q in (15, 30, 45, 60):
        x, y = en(TAU * q / 60, R - 0.110, cx, cy)
        d.text((x, y), str(q), tinta, font=f, anchor="mm")
    f = letra("InstrumentSerif-Regular.ttf", 112)
    t, aire = "ANDROMEDA", 20
    x = c - (sum(f.getlength(q) for q in t) + aire * (len(t) - 1)) / 2
    for q in t:
        d.text((x, c - 0.300 * c), q, tinta, font=f, anchor="lm")
        x += f.getlength(q) + aire
    return i


def grabado(sudo=None):
    """Lo que va grabado en los puentes, relleno de oro. Es una capa de todo el campo."""
    k = 150
    W, H = round(CAMPO[0] * k), round(CAMPO[1] * k)
    i = Image.new("L", (W, H), 0)
    def en(x, y):
        return round((x + CAMPO[0] / 2) * k), round((CAMPO[1] / 2 - y) * k)
    def pon(texto, x, y, alto, gira, fuente="InstrumentSerif-Italic.ttf", aire=0):
        f = letra(fuente, alto * k)
        w = sum(f.getlength(q) for q in texto) + aire * k * (len(texto) - 1)
        t = Image.new("L", (round(w + alto * k), round(alto * k * 1.6)), 0)
        d, px = ImageDraw.Draw(t), alto * k / 2
        for q in texto:
            d.text((px, t.height / 2), q, 255, font=f, anchor="lm")
            px += f.getlength(q) + aire * k
        t = t.rotate(gira, Image.BICUBIC, expand=True)
        cx, cy = en(x, y)
        i.paste(255, (cx - t.width // 2, cy - t.height // 2), t)
    def en_arco(texto, centro, r, medio, alto, fuente="InstrumentSerif-Italic.ttf", aire=0.0):
        """Letra por letra, alrededor de la esfera."""
        f = letra(fuente, alto * k)
        w = [f.getlength(q) / k + aire for q in texto]
        a = math.radians(medio) + sum(w) / r / 2
        for q, l in zip(texto, w):
            n = round(alto * k * 2.2)
            t = Image.new("L", (n, n), 0)
            ImageDraw.Draw(t).text((n / 2, n / 2 + alto * k * 0.30), q, 255, font=f, anchor="ms")
            b = a - l / r / 2
            t = t.rotate(math.degrees(b) - 90, Image.BICUBIC)
            cx, cy = en(centro[0] + r * math.cos(b), centro[1] + r * math.sin(b))
            i.paste(255, (cx - n // 2, cy - n // 2), t)
            a -= l / r
    en_arco("Andromeda", (-7.4, -0.2), 6.86, 115, 1.24)
    en_arco("DIECISIETE RUBÍES", (-7.4, -0.2), 6.92, 69.5, 0.52, "InstrumentSerif-Regular.ttf", 0.065)
    pon("Nº 36", 0.05, 7.55, 0.80, 0)
    if sudo is not None:                                                         # Sudo, grabado en el puente del volante
        s = cv2.resize(sudo.astype(np.float32), (round(2.35 * k),) * 2, interpolation=cv2.INTER_LANCZOS4)
        m = Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8))
        cx, cy = en(12.05, -4.45)
        i.paste(255, (cx - m.width // 2, cy - m.height // 2), m)
    # La letra, la orilla que deja el buril y qué tan hondo entra
    m = np.asarray(i, np.float32) / 255
    borra = lambda x, s: cv2.GaussianBlur(x, (0, 0), s * k)
    orilla = np.clip(borra(m, 0.016) * 2.6, 0, 1) * (1 - m)
    return np.dstack([m, orilla, 1 - borra(m, 0.022)])


def junta(d, destino):
    destino.mkdir(parents=True, exist_ok=True)
    for n in ("base", "abajo", "medio", "arriba"):
        x = np.load(d / f"{n}.npy").astype(np.float32)
        if n != "base":
            x = cv2.resize(x, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        guarda(destino / f"{n}.webp", encoge_luz(x), 91)
    x = np.load(d / "alto.npy").astype(np.float32)
    guarda(destino / "alto.webp", (x + 1.5) / 7.5, 101)                          # sin pérdida


if __name__ == "__main__":
    salida = Path(sys.argv[1])
    if len(sys.argv) > 2:
        junta(salida, Path(sys.argv[2]))
        sys.exit()
    salida.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(salida / "perlado.png"), (perlado()[:, :, ::-1] * 65535).round().astype(np.uint16))
    cv2.imwrite(str(salida / "franjas.png"), (franjas()[:, :, ::-1] * 65535).round().astype(np.uint16))
    esfera().save(salida / "esfera.png")
    cv2.imwrite(str(salida / "grabado.png"), (grabado(sudo_saluda())[:, :, ::-1] * 65535).round().astype(np.uint16))
