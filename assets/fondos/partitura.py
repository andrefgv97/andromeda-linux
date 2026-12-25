#!/usr/bin/env python3
"""La partitura del tema Papel: el pliego, y la tinta con la hora en que se escribe cada trazo.

    partitura.py CARPETA            hoja.png (el papel, para modelos/escritorio.py), tinta.png y camino.js
    partitura.py CARPETA DESTINO    con las fotos ya tomadas, las imágenes del fondo

El vals es nuestro y es el mismo que toca la música del tema. Cada nota se dibuja con los trazos que haría una
plumilla ancha: gruesos o delgados según hacia dónde van. La tinta guarda qué tan cubierto está cada punto
(rojo), en qué momento de su renglón se escribió (verde) y qué renglón es (azul); camino.js, por dónde va la
punta de la pluma.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[2]
LETRAS = RAIZ / "system_files/usr/share/fonts/andromeda"
ANCHO, ALTO = 2048, 1448
S = 17.0                                        # el espacio entre dos líneas
RENGLONES = (470, 726, 982, 1238)               # dónde va la línea de sol de cada uno
MARGEN = (170, 1880)
# Nota y duración en tiempos; el compás es de 3/4.
VALS = [
    [("E5", 1), ("G5", 2)], [("F5", .5), ("E5", .5), ("D5", 1), ("E5", 1)], [("C5", 2), ("G4", 1)], [("A4", 3)],
    [("D5", 1), ("F5", 2)], [("E5", .5), ("D5", .5), ("C5", 1), ("D5", 1)], [("B4", 2), ("G4", 1)], [("C5", 3)],
    [("E5", 1), ("A5", 2)], [("G5", .5), ("F5", .5), ("E5", 1), ("F5", 1)], [("E5", 2), ("C5", 1)], [("D5", 3)],
    [("C5", .5), ("D5", .5), ("E5", 1), ("G5", 1)], [("A5", 2), ("F5", 1)], [("E5", 1), ("D5", .5), ("B4", .5), ("D5", 1)], [("C5", 3)],
]
LIGADURAS = {0: ((0, 0), (1, 3)), 1: ((2, 0), (3, 0)), 2: ((4, 0), (5, 3)), 3: ((6, 0), (7, 0)), 4: ((8, 0), (9, 3)), 5: ((10, 0), (11, 0)), 6: ((12, 0), (13, 1)), 7: ((14, 0), (15, 0))}
MATICES = {0: "p  dolce", 6: "rit.", 8: "mf", 13: "dim.", 15: "pp"}


def altura(nota):
    """En espacios, desde la línea de sol."""
    return ("CDEFGAB".index(nota[0]) + 7 * int(nota[1]) - (4 + 7 * 4)) / 2


def curva(p, paso=0.9):
    """Una línea suave que pasa por los puntos, con uno cada tantos."""
    p = [np.array(q, float) for q in p]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    r = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        n = max(2, int(np.hypot(*(c - b)[:2]) / paso))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        r.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - 3 * c + d - a) * t ** 3))
    return np.vstack([*r, p[-2][None]])


class Pluma:
    def __init__(self):
        self.cubre = np.zeros((ALTO, ANCHO), np.float32)
        self.hora = np.zeros((ALTO, ANCHO), np.float32)
        self.cual = np.zeros((ALTO, ANCHO), np.uint8)
        self.t, self.camino, self.renglon, self.donde = 0.0, [], 0, None

    def punto(self, x, y, r):
        q = math.ceil(r + 1)
        x0, x1, y0, y1 = max(0, int(x) - q), min(ANCHO, int(x) + q + 2), max(0, int(y) - q), min(ALTO, int(y) + q + 2)
        if x0 >= x1 or y0 >= y1:
            return
        yy, xx = np.ogrid[y0:y1, x0:x1]
        c = np.clip(r + 0.5 - np.hypot(xx - x, yy - y), 0, 1)
        v = self.cubre[y0:y1, x0:x1]
        nuevo = (c > 0.02) & (v < 0.35)
        self.hora[y0:y1, x0:x1][nuevo] = self.t
        self.cual[y0:y1, x0:x1][nuevo] = self.renglon + 1
        np.maximum(v, c, out=v)

    def anota(self, x, y, z):
        self.camino.append((self.t, x, y, z))

    def va(self, x, y):
        """Levanta la pluma y la lleva al siguiente trazo."""
        if self.donde:
            l = math.hypot(x - self.donde[0], y - self.donde[1])
            self.t += 0.05 + 0.0011 * l
            self.anota((x + self.donde[0]) / 2, (y + self.donde[1]) / 2, min(1.0, 0.16 + l / 380))
            self.t += 0.05 + 0.0011 * l
        self.anota(x, y, 0)
        self.donde = (x, y)

    def traza(self, p, dura, grueso=None, delgado=1.5, ancho=4.4, angulo=40):
        """p: puntos seguidos. grueso: el ancho de cada uno; si no se da, el de una plumilla ancha."""
        p = np.asarray(p, float)
        self.va(*p[0, :2])
        if grueso is None:
            d = np.gradient(p[:, :2], axis=0)
            a = np.arctan2(d[:, 1], d[:, 0])
            grueso = delgado + (ancho - delgado) * np.abs(np.sin(a - math.radians(-angulo))) ** 1.3
            grueso = np.convolve(np.pad(grueso, 4, mode="edge"), np.ones(9) / 9, "valid")
        t0, ultimo = self.t, -1
        for i, (x, y) in enumerate(p[:, :2]):
            self.t = t0 + dura * i / max(1, len(p) - 1)
            self.punto(x, y, max(0.55, grueso[i] * 0.60))
            if self.t - ultimo > 0.07:
                self.anota(x, y, 0)
                ultimo = self.t
        self.t = t0 + dura
        self.anota(*p[-1, :2], 0)
        self.donde = tuple(p[-1, :2])

    def linea(self, x0, y0, x1, y1, dura, g):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 0.8))
        self.traza(np.stack([np.linspace(x0, x1, n), np.linspace(y0, y1, n)], 1), dura, np.full(n, g))

    def escribe(self, x, y, texto, letra, dura):
        """Letra cursiva: se va descubriendo de izquierda a derecha y la punta sube y baja con ella."""
        b = letra.getbbox(texto)
        i = Image.new("L", (ANCHO, ALTO), 0)
        ImageDraw.Draw(i).text((x, y), texto, 255, font=letra, anchor="ls")
        m = np.asarray(i, np.float32) / 255
        w = b[2] - b[0]
        self.va(x, y)
        t0 = self.t
        ys, xs = np.nonzero(m > 0.02)
        self.hora[ys, xs] = t0 + dura * np.clip((xs - x) / w, 0, 1)
        self.cual[ys, xs] = self.renglon + 1
        np.maximum(self.cubre, m, out=self.cubre)
        for k in range(1, int(dura / 0.08) + 1):
            u = k * 0.08 / dura
            self.t = t0 + dura * min(1, u)
            self.anota(x + w * min(1, u), y - 9 - 9 * math.sin(k * 2.4), 0)
        self.t = t0 + dura
        self.donde = (x + w, y - 8)


def clave(u, x, y):
    p = [(0.35, -0.50), (-0.25, -0.45), (-0.50, 0.05), (-0.20, 0.55), (0.40, 0.62), (0.95, 0.20), (0.92, -0.45), (0.35, -0.98), (-0.45, -0.92), (-1.10, -0.30),
         (-1.05, 0.60), (-0.45, 1.45), (0.25, 2.20), (0.62, 3.00), (0.50, 3.75), (0.20, 4.05), (-0.12, 3.60), (-0.15, 2.70), (0.05, 1.40), (0.25, 0.0), (0.42, -1.40), (0.35, -2.10), (-0.10, -2.45), (-0.50, -2.20), (-0.42, -1.85)]
    u.traza(curva([(x + a * S, y - b * S) for a, b in p]), 1.7, ancho=4.8, delgado=1.5)
    u.punto(x - 0.40 * S, y + 1.95 * S, 4.6)


def cifra(u, x, y):
    """El 3 y el 4 del compás."""
    u.traza(curva([(x + a * S, y - b * S) for a, b in ((-0.55, 2.62), (-0.05, 2.95), (0.45, 2.55), (0.0, 2.05), (0.52, 1.58), (0.0, 1.06), (-0.62, 1.42))]), 0.45, ancho=5.0, delgado=1.5)
    u.traza(curva([(x + a * S, y - b * S) for a, b in ((0.18, 0.95), (-0.25, 0.30), (-0.66, -0.35), (0.0, -0.36), (0.66, -0.33))]), 0.32, ancho=4.4, delgado=1.5)
    u.linea(x + 0.24 * S, y - 0.35 * S, x + 0.20 * S, y + 1.0 * S, 0.16, 4.2)


def cabeza(u, x, y, llena):
    """Una cabeza ladeada. Llena: un trazo gordo; hueca: una vuelta de plumilla."""
    a, b, g = 0.66 * S, 0.45 * S, math.radians(-24)
    if llena:
        q = np.linspace(-1, 1, 26)
        p = np.stack([x + a * q * math.cos(g), y + a * q * math.sin(g)], 1)
        u.traza(p, 0.17, 2 * b * np.sqrt(np.clip(1 - q ** 2, 0.02, 1)))
    else:
        t = np.linspace(0, 2 * math.pi * 1.03, 60) + 2.6
        ex, ey = a * np.cos(t), b * np.sin(t)
        p = np.stack([x + ex * math.cos(g) - ey * math.sin(g), y + ex * math.sin(g) + ey * math.cos(g)], 1)
        u.traza(p, 0.27, 2.0 + 2.6 * np.abs(np.sin(t - 0.5)) ** 1.5)


def escribe_vals():
    u = Pluma()
    cursiva = ImageFont.truetype(str(LETRAS / "IMFellEnglish-Italic.ttf"), 46)
    g = np.random.default_rng(3)
    limites, lugares = [], {}
    for r, y in enumerate(RENGLONES):
        u.renglon = r
        t0 = u.t
        x = MARGEN[0] + 34
        clave(u, x, y)
        x += 2.7 * S
        if r == 0:
            cifra(u, x, y)
            x += 2.1 * S
        compases = range(r * 4, r * 4 + 4)
        ancho = (MARGEN[1] - x) / 4
        for c in compases:
            x0 = x + (c - r * 4) * ancho
            libre = ancho - 1.6 * S
            antes = 0.0
            barra = []
            for k, (nota, dura) in enumerate(VALS[c]):
                nx = x0 + 1.5 * S + libre * (antes + 0.0) / 3.05 + g.uniform(-1.5, 1.5)
                antes += dura
                ny = y - altura(nota) * S + g.uniform(-0.6, 0.6)
                lugares[c, k] = (nx, ny)
                cabeza(u, nx, ny, dura < 2)
                for l in range(4, int(altura(nota)) + 1):                       # la rayita de las que se salen
                    u.linea(nx - 1.15 * S, y - l * S, nx + 1.15 * S, y - l * S - 1, 0.10, 2.0)
                abajo = altura(nota) >= 1
                px, py = (nx - 0.60 * S, ny + 0.16 * S) if abajo else (nx + 0.60 * S, ny - 0.16 * S)
                fin = ny + (3.3 if abajo else -3.3) * S
                if dura == 0.5:
                    barra.append((px, py, fin))
                    if len(barra) == 2:
                        f0, f1 = max(barra[0][2], barra[1][2] - 0.4 * S), max(barra[1][2], barra[0][2] - 0.4 * S)
                        u.linea(barra[0][0], barra[0][1], barra[0][0], f0, 0.13, 2.0)
                        u.linea(barra[1][0], barra[1][1], barra[1][0], f1, 0.13, 2.0)
                        u.linea(barra[0][0], f0 - 0.2 * S, barra[1][0], f1 - 0.2 * S, 0.20, 0.46 * S)
                        barra = []
                else:
                    u.linea(px, py, px + g.uniform(-0.8, 0.8), fin, 0.14, 2.0)
                if dura == 3:
                    u.traza([(nx + 1.25 * S, ny - 0.28 * S), (nx + 1.27 * S, ny - 0.26 * S)], 0.05, np.full(2, 6.0))
            if c < 15:
                u.linea(x0 + ancho, y - 3 * S, x0 + ancho + g.uniform(-1, 1), y + S, 0.20, 2.2)
            else:
                u.linea(x0 + ancho - 11, y - 3 * S, x0 + ancho - 11, y + S, 0.20, 2.2)
                u.linea(x0 + ancho, y - 3 * S, x0 + ancho, y + S, 0.24, 6.5)
            for q, ((c0, k0), (c1, k1)) in LIGADURAS.items():
                if c1 == c:
                    (xa, ya), (xb, yb) = lugares[c0, k0], lugares[c1, k1]
                    arriba = min(p[1] for (i, _), p in lugares.items() if c0 <= i <= c1 and i in (c0, c1))
                    ya, yb = ya - 0.95 * S, yb - 0.95 * S
                    alto = min(arriba, ya, yb) - 1.6 * S
                    p = curva([(xa, ya), (xa + (xb - xa) * 0.22, (ya * 0.45 + alto * 0.55)), ((xa + xb) / 2, alto), (xa + (xb - xa) * 0.78, (yb * 0.45 + alto * 0.55)), (xb, yb)])
                    v = np.linspace(0, 1, len(p))
                    u.traza(p, 0.55, 1.2 + 3.4 * np.sin(math.pi * v) ** 1.2)
            if c in MATICES:
                u.escribe(x0 + 1.0 * S, y + 3.75 * S, MATICES[c], cursiva, 0.16 * len(MATICES[c]))
        limites.append((t0, u.t))
        u.t += 4.2                                                               # a mojar la pluma
        u.donde = None
    return u, limites


def pliego():
    """Papel de algodón, amarillento de las orillas, con los pentagramas rayados a mano y su título."""
    g = np.random.default_rng(8)
    def nube(n, s):
        return cv2.resize(g.standard_normal((ALTO // n + 2, ANCHO // n + 2)).astype(np.float32), (ANCHO, ALTO), interpolation=cv2.INTER_CUBIC) * s
    y, x = np.mgrid[0:ALTO, 0:ANCHO].astype(np.float32)
    orilla = np.minimum(np.minimum(x, ANCHO - x), np.minimum(y, ALTO - y))
    vieja = np.exp(-np.maximum(0, orilla + nube(180, 13) + nube(46, 5)) / 58)
    fibra = sum(cv2.GaussianBlur(g.standard_normal((ALTO, ANCHO)).astype(np.float32), (0, 0), sigmaX=a, sigmaY=b) * 4 for a, b in ((7, 0.8), (0.8, 7)))
    tono = 1 + nube(260, 0.022) + nube(60, 0.012) + 0.016 * fibra
    c = np.array([0.925, 0.868, 0.745], np.float32) * tono[..., None]
    c = c * (1 - np.clip(vieja, 0, 1)[..., None] * np.array([0.13, 0.21, 0.33], np.float32))
    for _ in range(26):                                                          # pecas de humedad
        px, py, r = g.uniform(0, ANCHO), g.uniform(0, ALTO), g.uniform(3, 15)
        d = np.exp(-((x - px) ** 2 + (y - py) ** 2) / r ** 2)
        c -= d[..., None] * np.array([0.05, 0.08, 0.10], np.float32) * g.uniform(0.3, 1)
    raya = np.zeros((ALTO, ANCHO), np.float32)
    for yy in RENGLONES:
        for l in range(-1, 4):
            p = [(px, yy - l * S + g.uniform(-0.45, 0.45)) for px in np.linspace(MARGEN[0], MARGEN[1], 14)]
            q = (curva(p, 3) * 16).round().astype(np.int32)
            cv2.polylines(raya, [q.reshape(-1, 1, 2)], False, 1.0, 1, cv2.LINE_AA, 4)
    raya = np.clip(cv2.GaussianBlur(raya, (0, 0), 0.7) * 2.1, 0, 1)
    raya *= 0.82 + 0.18 * np.clip(nube(40, 0.6) + 0.5, 0, 1)
    c = c * (1 - 0.82 * raya[..., None]) + np.array([0.28, 0.19, 0.14], np.float32) * 0.82 * raya[..., None]
    i = Image.new("L", (ANCHO, ALTO), 0)
    d = ImageDraw.Draw(i)
    d.text((ANCHO / 2, 212), "Vals de papel", 255, font=ImageFont.truetype(str(LETRAS / "IMFellEnglish-Italic.ttf"), 128), anchor="ms")
    d.text((MARGEN[1], 296), "Andromeda", 235, font=ImageFont.truetype(str(LETRAS / "IMFellEnglishSC-Regular.ttf"), 46), anchor="rs")
    d.text((MARGEN[0], 296), "Lento, como una caja de música", 235, font=ImageFont.truetype(str(LETRAS / "IMFellEnglish-Italic.ttf"), 46), anchor="ls")
    t = np.asarray(i, np.float32)[..., None] / 255 * (0.90 + 0.10 * np.clip(nube(14, 0.8)[..., None], -1, 1))
    c = c * (1 - 0.90 * t) + np.array([0.125, 0.085, 0.075], np.float32) * 0.90 * t
    return np.clip(c, 0, 1)


def encoge_luz(luz):
    """La misma de modelos/comun.py: luz sin tope, de 0 a 1."""
    x = np.maximum(luz.astype(np.float32), 0)
    return (x / (1 + x)) ** (1 / 2.2)


def guarda(ruta, x, calidad):
    x = (np.clip(x, 0, 1) * 255).round().astype(np.uint8)
    if x.ndim == 3:
        x = x[:, :, [2, 1, 0, 3][:x.shape[2]]]
    cv2.imwrite(str(ruta), x, [cv2.IMWRITE_WEBP_QUALITY, calidad])
    print(ruta.name, x.shape, ruta.stat().st_size // 1024, "KB")


def junta(d, destino):
    destino.mkdir(parents=True, exist_ok=True)
    for cual in ("dia", "vela"):
        x = np.load(d / f"mesa-{cual}.npy").astype(np.float32)
        if cual == "vela":                                                      # lo que está junto a la flama no se debe quemar
            m = np.maximum(x.max(2), 1e-4)
            x *= (np.where(m < 0.25, m, 0.25 + 0.5 * (1 - np.exp(-np.maximum(0, m - 0.25) / 0.5))) / m)[:, :, None]
        guarda(destino / f"mesa-{cual}.webp", encoge_luz(x), 90)
        x = np.load(d / f"pluma-{cual}.npy").astype(np.float32)
        a = x[:, :, 3:]
        w = min(x.shape[1], 1000)
        x = cv2.resize(np.dstack([np.where(a > 1e-3, encoge_luz(x[:, :, :3] / np.maximum(a, 1e-3)), 0) * a, a]), (w, round(w * x.shape[0] / x.shape[1])), interpolation=cv2.INTER_AREA)
        a = x[:, :, 3:]
        guarda(destino / f"pluma-{cual}.webp", np.dstack([np.where(a > 1e-3, x[:, :, :3] / np.maximum(a, 1e-3), 0), a]), 90)
    s = [np.load(d / f"sombra-{c}.npy").astype(np.float32) for c in ("dia", "vela")]
    s = cv2.resize(np.dstack([s[0], s[1], s[0] * 0]), (700, round(700 * s[0].shape[0] / s[0].shape[1])), interpolation=cv2.INTER_AREA)
    guarda(destino / "sombra.webp", s, 90)
    (destino / "tinta.png").write_bytes((d / "tinta.png").read_bytes())


def main():
    d = Path(sys.argv[1])
    if len(sys.argv) > 2:
        return junta(d, Path(sys.argv[2]))
    d.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(d / "hoja.png"), (pliego()[:, :, ::-1] * 255).round().astype(np.uint8))
    u, limites = escribe_vals()
    # La hora de cada punto, dentro de su renglón, y un poco más allá de la orilla de la tinta
    local = np.zeros_like(u.hora)
    for r, (a, b) in enumerate(limites):
        m = u.cual == r + 1
        local[m] = (u.hora[m] - a) / (b - a)
    hora, cual = (local * 255).round().astype(np.uint8), u.cual * 60
    hay = (u.cual > 0).astype(np.uint8)
    k = np.ones((3, 3), np.uint8)
    for _ in range(4):
        mas = cv2.dilate(hay, k)
        nuevo = (mas > 0) & (hay == 0)
        hora = np.where(nuevo, cv2.dilate(hora, k), hora)
        cual = np.where(nuevo, cv2.dilate(cual, k), cual)
        hay = mas
    t = np.dstack([(u.cubre * 255).round().astype(np.uint8), hora, cual])
    cv2.imwrite(str(d / "tinta.png"), t[:, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 9])
    # El camino, sin lo que sobra: de centésima en centésima y a décimas de punto
    c = [[round(a, 2), round(x), round(y), round(z, 2)] for a, x, y, z in u.camino]
    limpio = [c[0]]
    for a, b in zip(c[1:], c[2:] + [None]):
        if b is None or a[0] > limpio[-1][0]:
            limpio.append(a)
    texto = "// Lo escribe assets/fondos/partitura.py: [segundo, x, y, qué tan levantada] y dónde empieza y acaba cada renglón.\n// SPDX-FileCopyrightText: 2026 Andromeda Linux\n// SPDX-License-Identifier: GPL-2.0-or-later\n.pragma library\n"
    texto += "var renglones = " + json.dumps([[round(a, 2), round(b, 2)] for a, b in limites]) + ";\n"
    texto += "var camino = " + json.dumps(limpio, separators=(",", ":")) + ";\n"
    (d / "camino.js").write_text(texto)
    print("tinta", (d / "tinta.png").stat().st_size // 1024, "KB, camino", len(limpio), "puntos,", len(texto) // 1024, "KB,", limites)
    v = pliego() * (1 - 0.92 * u.cubre[..., None]) + np.array([0.10, 0.07, 0.08], np.float32) * 0.92 * u.cubre[..., None]
    cv2.imwrite(str(d / "prueba.jpg"), (np.clip(v, 0, 1)[:, :, ::-1] * 255).round().astype(np.uint8))


if __name__ == "__main__":
    main()
