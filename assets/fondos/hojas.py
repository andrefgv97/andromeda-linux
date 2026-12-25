#!/usr/bin/env python3
"""Las sombras del fondo «Sombra de hojas»: tres ramas de olivo a distintas distancias, Sudo saludando, y la
etiqueta de cuero cosida en la tela.

    hojas.py DESTINO [CARPETA_CON_LAS_SILUETAS]

El Sol no es un punto: por eso la sombra de algo lejano se difumina, y cada huequito entre las hojas deja un
redondel de luz. Aquí se hace igual, con un disco y no con una campana.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math
import sys
from pathlib import Path

import cairocffi as cairo
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[2]

TAU = 2 * math.pi
LADO = 1400
LETRA = "system_files/usr/share/fonts/andromeda/AlfaSlabOne-Regular.ttf"


def hoja(c, x, y, a, largo, ancho, curva):
    """Una hoja de olivo: angosta, más ancha pasando la mitad, con su puntita."""
    c.save()
    c.translate(x, y)
    c.rotate(a)
    c.move_to(0, 0)
    c.curve_to(largo * 0.12, ancho * 0.25, largo * 0.30, ancho * 0.62 + curva, largo * 0.58, ancho * 0.50 + curva)
    c.curve_to(largo * 0.80, ancho * 0.36 + curva, largo * 0.93, ancho * 0.10 + curva * 0.6, largo, curva * 0.3)
    c.curve_to(largo * 0.93, -ancho * 0.12 + curva * 0.5, largo * 0.78, -ancho * 0.40 + curva, largo * 0.56, -ancho * 0.50 + curva)
    c.curve_to(largo * 0.30, -ancho * 0.60 + curva, largo * 0.12, -ancho * 0.24, 0, 0)
    c.close_path()
    c.restore()
    c.fill()


def rama(c, g, x, y, a, largo, talla, nivel, tuerce=0.0):
    """Un tallo que se dobla con hojas en pares, y ramitas que salen de él."""
    n = max(6, int(largo / (talla * 0.42)))
    paso, px, py = largo / n, x, y
    tuerce = tuerce or g.uniform(-0.5, 0.5)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(n):
        u = i / n
        a += tuerce / n + g.normal(0, 0.035)
        qx, qy = px + math.cos(a) * paso, py + math.sin(a) * paso
        c.set_line_width(max(1.4, talla * (0.085 if nivel else 0.15) * (1 - 0.72 * u)))
        c.move_to(px, py)
        c.line_to(qx, qy)
        c.stroke()
        if u > (0.10 if nivel else 0.24):
            for s in (-1, 1):
                if g.random() < 0.90:
                    l = talla * g.uniform(0.72, 1.12) * (1.0 - 0.42 * u ** 2)
                    hoja(c, qx, qy, a + s * g.uniform(0.42, 0.95), l, l * g.uniform(0.15, 0.24), g.normal(0, l * 0.045))
        if nivel > 0 and 0.10 < u < 0.86 and g.random() < 0.42:
            rama(c, g, qx, qy, a + g.choice((-1, 1)) * g.uniform(0.45, 0.95), largo * g.uniform(0.30, 0.50) * (1 - 0.45 * u), talla * 0.92, nivel - 1)
        px, py = qx, qy
    hoja(c, px, py, a, talla, talla * 0.18, 0)


def dibuja(pinta):
    s = cairo.ImageSurface(cairo.FORMAT_A8, LADO, LADO)
    c = cairo.Context(s)
    c.set_source_rgba(0, 0, 0, 1)
    pinta(c)
    s.flush()
    return np.frombuffer(bytes(s.get_data()), np.uint8).reshape(LADO, s.get_stride())[:, :LADO].astype(np.float32) / 255


def al_sol(m, radio):
    """La sombra con el tamaño que el Sol tiene desde ahí."""
    r = math.ceil(radio)
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    d = np.clip(radio + 0.5 - np.hypot(x, y), 0, 1).astype(np.float32)
    return cv2.filter2D(m, -1, d / d.sum(), borderType=cv2.BORDER_REPLICATE)


def etiqueta(d):
    """Cuero grabado y cosido. A la izquierda su color; a la derecha su altura, para que le pegue la luz de verdad."""
    w, h = 460, 190
    g = np.random.default_rng(5)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    def caja(m, r):
        dx, dy = np.abs(x - (w - 1) / 2) - (w / 2 - m - r), np.abs(y - (h - 1) / 2) - (h / 2 - m - r)
        return np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - r
    borde = caja(4, 17)
    m = np.clip(0.5 - borde, 0, 1)
    # El grano del cuero: celdas chicas y grandes, con su surco
    def celdas(n, semilla):
        q = np.random.default_rng(semilla)
        p = np.full((h, w), 255, np.uint8)
        p[q.integers(0, h, n), q.integers(0, w, n)] = 0
        return cv2.GaussianBlur(cv2.distanceTransform(p, cv2.DIST_L2, 5), (0, 0), 0.7)
    grano = np.clip(celdas(2600, 1) / 4.2, 0, 1) * 0.6 + np.clip(celdas(700, 2) / 8.0, 0, 1) * 0.4
    suave = cv2.GaussianBlur(g.standard_normal((h, w)).astype(np.float32), (0, 0), 14) * 14
    # La palabra, hundida con calor
    letra = ImageFont.truetype(str(RAIZ / LETRA), 58)
    t = Image.new("L", (w, h), 0)
    ImageDraw.Draw(t).text((w / 2, h / 2 + 1), "Andromeda", 255, font=letra, anchor="mm")
    t = np.asarray(t).astype(np.float32) / 255
    hondo = cv2.GaussianBlur(t, (0, 0), 1.1)
    alto = np.clip(-borde / 9, 0, 1) ** 0.5 * 5.0 - grano * 0.85 * (1 - 0.65 * hondo) + suave * 0.10 - hondo * 2.6
    color = np.array([0.640, 0.440, 0.280], np.float32)[None, None] * (1 + 0.10 * suave - 0.22 * grano)[..., None]
    color = color * (1 - 0.70 * hondo)[..., None] * (0.80 + 0.20 * np.clip(-borde / 10, 0, 1))[..., None]
    # Las puntadas, a lo largo de su orilla
    cx, cy, r = w / 2, h / 2, 9
    lx, ly = w / 2 - 21, h / 2 - 21
    camino = []
    for k in range(4):
        a0 = math.pi * 1.5 + k * math.pi / 2
        ex, ey = (1 if k in (0, 1) else -1), (1 if k in (1, 2) else -1)
        for i in range(9):
            a = a0 + i / 8 * math.pi / 2
            camino.append((cx + ex * (lx - r) + r * math.cos(a), cy + ey * (ly - r) + r * math.sin(a)))
    camino = np.array(camino + camino[:1])
    tramo = np.hypot(*np.diff(camino, axis=0).T)
    s_ = np.concatenate([[0], np.cumsum(tramo)])
    n = round(s_[-1] / 15.5)
    hilo, hoyo = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    for i in range(n):
        q = [(np.interp(u * s_[-1] / n, s_, camino[:, 0]), np.interp(u * s_[-1] / n, s_, camino[:, 1])) for u in (i + 0.16, i + 0.84)]
        a = tuple(int(v * 16) for v in q[0]), tuple(int(v * 16) for v in q[1])
        cv2.line(hilo, *a, 1.0, 5, cv2.LINE_AA, 4)
        for v in a:
            cv2.circle(hoyo, v, 40, 1.0, -1, cv2.LINE_AA, 4)
    lomo = cv2.GaussianBlur(hilo, (0, 0), 1.3)
    hundido = cv2.GaussianBlur(hoyo, (0, 0), 1.6)
    alto = alto - 1.8 * hundido + 3.6 * lomo
    torcido = 0.88 + 0.12 * np.sin((x + y) * 1.5)
    color = color * (1 - 0.45 * hundido)[..., None] * (1 - hilo)[..., None] + np.array([0.86, 0.79, 0.64], np.float32) * (hilo * torcido)[..., None]
    a = np.clip((alto + 6) / 16, 0, 1)
    t = np.zeros((h, w * 2, 4), np.float32)
    t[:, :w, :3], t[:, :w, 3] = np.clip(color, 0, 1), m
    t[:, w:, :3], t[:, w:, 3] = a[..., None], 1
    cv2.imwrite(str(d / "etiqueta.webp"), (t[:, :, [2, 1, 0, 3]] * 255).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])
    print("etiqueta.webp", (d / "etiqueta.webp").stat().st_size // 1024, "KB")


def main():
    d = Path(sys.argv[1])
    d.mkdir(parents=True, exist_ok=True)
    g = np.random.default_rng(12)
    # La más cercana entra por arriba a la derecha y se dobla hacia la mitad.
    cerca = dibuja(lambda c: (rama(c, g, 1330, -60, 2.36, 1120, 118, 1, 0.45), rama(c, g, 1460, 300, 2.86, 720, 112, 1, -0.35)))
    g = np.random.default_rng(23)
    media = dibuja(lambda c: [rama(c, g, *p, 1) for p in ((700, -80, 1.75, 900, 96), (1180, -80, 1.95, 1100, 96), (1480, 520, 3.00, 900, 92), (1480, 1000, 3.2, 820, 92), (250, -80, 1.45, 620, 90))])
    g = np.random.default_rng(37)
    lejos = dibuja(lambda c: [rama(c, g, g.uniform(-60, LADO + 60), g.uniform(-160, 900), g.uniform(1.0, 2.4), g.uniform(420, 760), 80, 1) for _ in range(15)])
    rgb = np.dstack([al_sol(cerca, 5.5), al_sol(media, 13), al_sol(lejos, 27)])
    cv2.imwrite(str(d / "ramas.webp"), (np.clip(rgb, 0, 1)[:, :, ::-1] * 255).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90])
    print("ramas.webp", (d / "ramas.webp").stat().st_size // 1024, "KB")
    etiqueta(d)
    if len(sys.argv) > 2:
        f = sorted(Path(sys.argv[2]).glob("sombra-*.npy"))
        assert len(f) == 24, len(f)
        x = [cv2.resize(cv2.GaussianBlur(np.load(p).astype(np.float32), (0, 0), 0.9), (224, 224), interpolation=cv2.INTER_AREA) for p in f]
        t = np.vstack([np.hstack(x[i:i + 6]) for i in range(0, 24, 6)])
        cv2.imwrite(str(d / "sudo.webp"), (np.clip(t, 0, 1) * 255).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88])
        print("sudo.webp", (d / "sudo.webp").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
