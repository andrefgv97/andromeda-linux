#!/usr/bin/env python3
"""La mesa donde ruedan las gotas: laca negra con polvo de oro, o pergamino con tinta.

    mesa_alquimista.py CARPETA

Encima lleva la figura con la que los alquimistas dibujaban la piedra filosofal (un círculo en un cuadro, en un
triángulo, en otro círculo) y, alrededor, los siete metales con los signos de sus planetas. En la laca va
incrustada en oro; en el pergamino, trazada con compás y pluma. Todo sale de fórmulas.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, X = 2560, 1440, 2          # se dibuja al doble y se reduce
CENTRO = (0.5, 0.47)
SIGNOS = "☉☽☿♀♂♃♄"
LETRA = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
azar = np.random.default_rng(7)


def ruido(alto, ancho, octavas, semilla, cae=0.5):
    """Manchas suaves de varios tamaños, de −1 a 1."""
    r, suma, fuerza = np.random.default_rng(semilla), np.zeros((alto, ancho), np.float32), 1.0
    for n in octavas:
        chico = r.standard_normal((max(2, round(n * alto / ancho)) + 3, n + 3)).astype(np.float32)
        suma += cv2.resize(chico, (ancho, alto), interpolation=cv2.INTER_CUBIC) * fuerza
        fuerza *= cae
    return suma / np.abs(suma).max()


def figura(grueso=1.0, temblor=0.0):
    """La figura en blanco sobre negro: las líneas y, aparte, los signos."""
    w, h = W * X, H * X
    lineas = np.zeros((h, w), np.uint8)
    c = np.array([CENTRO[0] * w, CENTRO[1] * h])
    r = np.random.default_rng(3)

    def traza(puntos, ancho, cerrado=False):
        p = np.array(puntos, float)
        if temblor:
            n = len(p)
            onda = sum(r.standard_normal() * np.sin(np.linspace(0, 2 * np.pi * k, n) + r.uniform(0, 6)) for k in (2, 3, 5, 9)) * temblor
            p = p + np.stack([onda, np.roll(onda, n // 3)], 1)
        cv2.polylines(lineas, [np.round((p + c) * 16).astype(np.int32)], cerrado, 255, max(1, round(ancho * grueso * X)), cv2.LINE_AA, 4)

    def circulo(radio, ancho, x=0.0, y=0.0):
        t = np.linspace(0, 2 * np.pi, 721)[:-1]
        traza(np.stack([np.cos(t), np.sin(t)], 1) * radio * h + (x * h, y * h), ancho, True)

    def recta(a, b, ancho):
        t = np.linspace(0, 1, 160)[:, None]
        traza((np.array(a) * (1 - t) + np.array(b) * t) * h, ancho)

    for radio, ancho in ((0.436, 1.3), (0.4275, 2.6), (0.366, 2.6), (0.358, 1.2)):
        circulo(radio, ancho)
    for i in range(360):
        a = i * math.pi / 180
        largo = 0.0075 if i % 10 == 0 else 0.0052 if i % 5 == 0 else 0.0034
        recta((math.cos(a) * 0.436, math.sin(a) * 0.436), (math.cos(a) * (0.436 + largo), math.sin(a) * (0.436 + largo)), 1.0)
    R = 0.358
    v = [(R * math.sin(a), -R * math.cos(a)) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]
    for i in range(3):
        recta(v[i], v[(i + 1) % 3], 2.2)
    s = R * math.sqrt(3) * 1.5 / (math.sqrt(3) + 1.5)
    abajo, arriba = R / 2, R / 2 - s
    cuadro = [(-s / 2, arriba), (s / 2, arriba), (s / 2, abajo), (-s / 2, abajo)]
    for i in range(4):
        recta(cuadro[i], cuadro[(i + 1) % 4], 2.0)
    circulo(s / 2, 2.4, 0, (arriba + abajo) / 2)
    circulo(s / 2 - 0.007, 1.0, 0, (arriba + abajo) / 2)
    # Las siete líneas que unen los metales, por donde pasa el triángulo no.
    signos = Image.new("L", (w, h))
    letra = ImageFont.truetype(LETRA, round(0.043 * h))
    for i, x in enumerate(SIGNOS):
        a = 2 * math.pi * i / 7
        hoja = Image.new("L", (round(0.10 * h),) * 2)
        ImageDraw.Draw(hoja).text((hoja.width / 2, hoja.height / 2), x, font=letra, fill=255, anchor="mm")
        caja = hoja.getbbox()
        hoja = Image.fromarray(np.roll(np.asarray(hoja), (hoja.height // 2 - (caja[1] + caja[3]) // 2, hoja.width // 2 - (caja[0] + caja[2]) // 2), (0, 1))).rotate(-math.degrees(a), Image.BICUBIC)
        x0, y0 = c + np.array([math.sin(a), -math.cos(a)]) * 0.397 * h - hoja.width / 2
        signos.paste(255, (round(x0), round(y0)), hoja)
        # Un punto entre cada dos signos.
        b = a + math.pi / 7
        cv2.circle(lineas, tuple(int(q) for q in c + np.array([math.sin(b), -math.cos(b)]) * 0.397 * h), round(0.0030 * h), 255, -1, cv2.LINE_AA)
    return (cv2.resize(np.asarray(q, np.float32) / 255, (W, H), interpolation=cv2.INTER_AREA) for q in (lineas, signos))


def laca():
    lineas, signos = figura(1.30)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    p = np.hypot((x / W - CENTRO[0]) * W / H, y / H - CENTRO[1])
    fondo = np.float32([0.023, 0.022, 0.026])[None, None] * (1 + 0.35 * ruido(H, W, (3, 7, 15), 1)[..., None])
    fondo += np.float32([0.016, 0.009, 0.005])[None, None] * np.exp(-(p / 0.55) ** 2)[..., None]
    # Pulida a mano: rayitas finísimas en círculos.
    raya = cv2.GaussianBlur(np.random.default_rng(5).standard_normal((H, W)).astype(np.float32), (0, 0), 0.7)
    polar = cv2.warpPolar(cv2.GaussianBlur(np.random.default_rng(6).standard_normal((1024, 2048)).astype(np.float32), (1, 121), 0), (W, H), (W * CENTRO[0], H * CENTRO[1]), 1700, cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR)
    fondo *= (1 + 0.05 * raya + 0.35 * polar)[..., None]
    # Polvo de oro rociado: casi nada al centro y más en las esquinas, como en las cajas de laca.
    lejos = np.clip((p - 0.50) / 0.62, 0, 1)
    nube = np.clip(ruido(H, W, (4, 9, 21, 45), 11, 0.62) * 1.6 + 0.1, 0, 1)
    polvo = np.zeros((H, W), np.float32)
    n = 60000
    px, py, brillo = azar.integers(0, W, n), azar.integers(0, H, n), azar.random(n).astype(np.float32) ** 3
    queda = azar.random(n) < (0.03 + 0.97 * lejos * nube)[py, px]
    for a, b, l, g in zip(px[queda], py[queda], brillo[queda], azar.random(queda.sum())):
        cv2.circle(polvo, (int(a), int(b)), 1 if g < 0.93 else 2, float(0.18 + 0.82 * l), -1, cv2.LINE_AA)
    polvo = np.maximum(polvo * 0.9, cv2.GaussianBlur(polvo, (0, 0), 0.8))
    oro = np.clip(lineas * 0.92 + signos, 0, 1)
    # El oro de la incrustación está gastado: no brilla parejo.
    gasto = np.clip(0.72 + 0.45 * ruido(H, W, (40, 90, 200), 21, 0.7), 0.25, 1)
    hondo = cv2.GaussianBlur(oro, (0, 0), 1.6)
    fondo *= (1 - 0.55 * hondo)[..., None]
    tono = np.float32([0.78, 0.55, 0.24])[None, None]
    return fondo + tono * (oro * gasto * 0.80)[..., None] + np.float32([0.86, 0.62, 0.28])[None, None] * (polvo * 0.55)[..., None]


def pergamino():
    lineas, signos = figura(1.15, 1.1)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    p = np.hypot((x / W - 0.5) * 1.15, (y / H - 0.5) * 1.0)
    piel = np.float32([0.905, 0.835, 0.690])[None, None] * np.ones((H, W, 1), np.float32)
    piel *= (1 + 0.050 * ruido(H, W, (3, 6, 13, 29), 31, 0.66) + 0.030 * ruido(H, W, (60, 140, 320), 32, 0.8))[..., None]
    # Los poros de la piel, las venas y las fibras.
    poro = cv2.GaussianBlur(np.random.default_rng(33).standard_normal((H, W)).astype(np.float32), (0, 0), 1.1)
    piel *= (1 + 0.040 * poro / poro.std() * 0.45)[..., None]
    vena = np.abs(ruido(H, W, (5, 11, 24, 50), 34, 0.6))
    piel *= (1 - 0.055 * np.exp(-(vena / 0.012) ** 2) * np.clip(ruido(H, W, (4, 8), 35) + 0.3, 0, 1))[..., None]
    fibra = np.zeros((H, W), np.float32)
    for _ in range(1500):
        a, b, t, l = azar.integers(0, W), azar.integers(0, H), azar.uniform(0, math.pi), azar.uniform(8, 34)
        cv2.line(fibra, (int(a), int(b)), (int(a + math.cos(t) * l), int(b + math.sin(t) * l)), float(azar.uniform(-1, 1)), 1, cv2.LINE_AA)
    piel *= (1 + 0.030 * cv2.GaussianBlur(fibra, (0, 0), 0.7))[..., None]
    # Más tostado en las orillas, y una mancha de taza que nadie planeó.
    piel *= 1 - np.clip((p - 0.36) * 1.0, 0, 1)[..., None] * np.float32([0.42, 0.56, 0.78])[None, None]
    t = np.hypot(x - 0.865 * W, y - 0.835 * H) / H + 0.0035 * ruido(H, W, (9, 20, 45), 36)
    taza = np.exp(-((t - 0.088) / 0.0034) ** 2) * 0.55 + np.exp(-((t - 0.080) / 0.010) ** 2) * 0.18 + (t < 0.088) * 0.05
    piel *= 1 - (taza * np.clip(0.55 + ruido(H, W, (6, 14, 30), 37), 0.1, 1))[..., None] * np.float32([0.30, 0.42, 0.60])[None, None]
    # La tinta: ferrogálica, café en lo delgado y casi negra donde se juntó; se corre un poco en las fibras.
    tinta = np.clip(lineas + signos, 0, 1)
    corre = ruido(H, W, (120, 260, 500), 38, 0.9)
    tinta = cv2.remap(tinta, x + corre * 0.9, y + np.roll(corre, 300, 1) * 0.9, cv2.INTER_LINEAR)
    carga = np.clip(0.82 + 0.40 * ruido(H, W, (14, 33, 80), 39, 0.7), 0.28, 1)
    halo = cv2.GaussianBlur(tinta, (0, 0), 2.2) * 0.22
    k = np.clip(tinta * carga + halo, 0, 1)[..., None]
    return piel * (1 - k) + piel * np.float32([0.22, 0.115, 0.055])[None, None] * k


def main():
    salida = Path(sys.argv[1])
    salida.mkdir(parents=True, exist_ok=True)
    for nombre, luz in (("laca", laca()), ("pergamino", pergamino())):
        # Se guarda como se ve (sRGB); el grano de una milésima evita franjas en lo oscuro.
        s = np.where(luz <= 0.0031308, luz * 12.92, 1.055 * np.clip(luz, 1e-6, 1) ** (1 / 2.4) - 0.055)
        s += (azar.random((H, W, 1)).astype(np.float32) - 0.5) / 128
        Image.fromarray((np.clip(s, 0, 1) * 255).round().astype(np.uint8)).save(salida / f"{nombre}.jpg", quality=90, subsampling=0, progressive=True, optimize=True)
        print(nombre, (salida / f"{nombre}.jpg").stat().st_size)


main()
