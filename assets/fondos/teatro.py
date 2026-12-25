#!/usr/bin/env python3
"""Las piezas del teatro de papel: un volcán, un pueblo, un lago y papel picado, cada una recortada, con su
grosor y su sombra. El color que les toca según la hora lo pone papel.frag.

    teatro.py DESTINO

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math
import sys
from pathlib import Path

import cairocffi as cairo
import cv2
import numpy as np

TAU = 2 * math.pi
azar = np.random.default_rng(31)


def tono(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def grano(w, h, semilla):
    """Papel de algodón: fibras, motas y una mancha muy suave."""
    g = np.random.default_rng(semilla)
    fino = cv2.GaussianBlur(g.standard_normal((h, w)).astype(np.float32), (0, 0), 0.8) * 1.6
    fibra = cv2.GaussianBlur(g.standard_normal((h, w)).astype(np.float32), (0, 0), sigmaX=5, sigmaY=0.7) * 3
    fibra2 = cv2.GaussianBlur(g.standard_normal((h, w)).astype(np.float32), (0, 0), sigmaX=0.7, sigmaY=5) * 3
    mancha = cv2.resize(g.standard_normal((h // 60 + 2, w // 60 + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    return 1 + 0.016 * fino + 0.014 * fibra + 0.014 * fibra2 + 0.022 * mancha


def corre(m, dx, dy):
    """La misma máscara, corrida; lo que sale por un lado no vuelve a entrar por el otro."""
    h, w = m.shape
    r = np.zeros_like(m)
    r[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return r


class Hoja:
    """Un pliego donde se van pegando piezas, de atrás para adelante."""

    def __init__(self, w, h, semilla=1):
        self.w, self.h = w, h
        self.rgb, self.a = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)       # ya multiplicado por su transparencia
        self.focos = np.zeros((h, w), np.float32)                                              # las ventanas que de noche se prenden
        self.papel = grano(w, h, semilla)

    def mascara(self, pinta):
        s = cairo.ImageSurface(cairo.FORMAT_A8, self.w, self.h)
        c = cairo.Context(s)
        c.set_source_rgba(0, 0, 0, 1)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        pinta(c)
        s.flush()
        return np.frombuffer(bytes(s.get_data()), np.uint8).reshape(self.h, s.get_stride())[:, :self.w].astype(np.float32) / 255

    def pega(self, pinta, color, alto=6.0, sombra=0.42, degrada=None, canto=1.0, deja=1.0, foco=False):
        """alto: qué tan separada queda de lo de atrás. degrada: otro color hacia abajo. deja: qué tanto tapa."""
        m = self.mascara(pinta) if callable(pinta) else pinta
        if alto > 0:
            d = max(1, round(alto * 0.55))
            s = cv2.GaussianBlur(corre(m, d, round(d * 1.35)), (0, 0), 0.8 + alto * 0.62) * sombra
            s2 = cv2.GaussianBlur(corre(m, 0, 1), (0, 0), 1.1 + alto * 0.12) * sombra * 0.55
            s = 1 - (1 - s) * (1 - s2)
            self.rgb *= (1 - s)[..., None]
            self.a = self.a + s * (1 - self.a)
        c = tono(color)[None, None]
        if degrada:
            ys = np.where(m.max(1) > 0.01)[0]
            t = np.clip((np.arange(self.h) - ys[0]) / max(1, ys[-1] - ys[0]), 0, 1).astype(np.float32)[:, None, None]
            c = c * (1 - t) + tono(degrada)[None, None] * t
        luz = self.papel.copy()
        if canto:
            # El grosor del papel: el canto que mira a la luz se ve claro; el otro, oscuro.
            luz = luz + canto * (0.20 * np.clip(m - corre(m, 1, 2), 0, 1) - 0.16 * np.clip(m - corre(m, -1, -2), 0, 1))
        x = np.clip(c * luz[..., None], 0, 1)
        m = m * deja
        self.rgb = x * m[..., None] + self.rgb * (1 - m)[..., None]
        self.a = m + self.a * (1 - m)
        self.focos = np.maximum(self.focos, m) if foco else self.focos * (1 - m)
        return m

    def guarda(self, ruta, calidad=86):
        a = np.clip(self.a, 0, 1)
        c = np.where(a[..., None] > 1e-3, self.rgb / np.maximum(a, 1e-3)[..., None], 0)
        cv2.imwrite(str(ruta), (np.dstack([c[:, :, ::-1], a]) * 255).round().clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, calidad])
        print(ruta.name, (self.w, self.h), ruta.stat().st_size // 1024, "KB")


    def guarda_luces(self, ruta, ancho=16):
        """Lo que de noche se prende: la ventana y su resplandor, en una imagen aparte."""
        m = self.focos
        halo = cv2.GaussianBlur(m, (0, 0), ancho * 0.32) * 0.75 + cv2.GaussianBlur(m, (0, 0), ancho) * 0.75
        a = np.clip(m + halo, 0, 1)
        c = (tono("#ffd37a")[None, None] * m[..., None] + tono("#ff9d3c")[None, None] * (halo * (1 - m))[..., None]) / np.maximum(a, 1e-3)[..., None]
        cv2.imwrite(str(ruta), (np.dstack([np.clip(c, 0, 1)[:, :, ::-1], a]) * 255).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 80])


def poligono(puntos):
    def f(c):
        c.move_to(*puntos[0])
        for p in puntos[1:]:
            c.line_to(*p)
        c.close_path()
        c.fill()
    return f


def suelta(puntos):
    """Una curva que pasa por los puntos."""
    def f(c):
        n = len(puntos)
        c.move_to(*puntos[0])
        for i in range(n - 1):
            p0, p1, p2, p3 = (np.array(puntos[min(max(k, 0), n - 1)], float) for k in (i - 1, i, i + 1, i + 2))
            a, b = p1 + (p2 - p0) / 6, p2 - (p3 - p1) / 6
            c.curve_to(*a, *b, *p2)
        c.close_path()
        c.fill()
    return f


def circulo(x, y, r):
    def f(c):
        c.arc(x, y, r, 0, TAU)
        c.fill()
    return f


def varios(*fs):
    def f(c):
        for g in fs:
            c.new_path()
            g(c)
    return f


def loma(w, base, alto, vueltas, semilla, h):
    g = np.random.default_rng(semilla)
    x = np.linspace(-40, w + 40, 60)
    y = base - alto * sum(np.sin(x / w * TAU * k * vueltas + g.uniform(0, TAU)) / k ** 1.4 for k in (1, 2, 3, 5)) * 0.5
    return list(zip(x, y)), [(w + 60, h + 40), (-60, h + 40)]


# ── Las piezas ───────────────────────────────────────────────────────────────

def volcan(d):
    w, h = 2700, 900
    o = Hoja(w, h, 3)
    cima, x0 = 90, 1010
    def lado(x):
        u = abs(x - x0)
        return cima + 26 + 760 * (1 - math.exp(-max(0, u - 62) / 560)) * 1.04
    xs = np.linspace(-60, w + 60, 220)
    g = np.random.default_rng(4)
    ys = [lado(x) + g.normal(0, 2.4) for x in xs]
    crater = [(x0 - 62, cima + 26), (x0 - 40, cima + 12), (x0 - 12, cima + 22), (x0 + 20, cima + 8), (x0 + 48, cima + 20), (x0 + 62, cima + 26)]
    pts = [(x, y) for x, y in zip(xs, ys) if x < x0 - 62] + crater + [(x, y) for x, y in zip(xs, ys) if x > x0 + 62]
    o.pega(poligono(pts + [(w + 80, h + 50), (-80, h + 50)]), "#a9b9c4", 10, degrada="#c3cfd4")
    # La nieve baja en picos
    borde = []
    n = 26
    for i in range(n + 1):
        u = i / n * 2 - 1
        x = x0 + u * 330
        prof = lado(x) + 8 + (96 + 60 * g.random()) * (1 - abs(u)) ** 0.7 * (1.45 if i % 2 else 0.55)
        borde.append((x, prof))
    arriba = [(x, lado(x)) for x in np.linspace(x0 + 330, x0 + 62, 24)] + crater[::-1] + [(x, lado(x)) for x in np.linspace(x0 - 62, x0 - 330, 24)]
    o.pega(poligono(borde + arriba), "#f4f3ee", 5)
    o.guarda(d / "volcan.webp")


def sierra(d):
    w, h = 2700, 620
    o = Hoja(w, h, 5)
    for k, (base, alto, color, hacia, s) in enumerate(((250, 190, "#8ea5ad", "#a7b9ba", 7), (350, 170, "#7b9798", "#92a99d", 11))):
        g = np.random.default_rng(s)
        x, pts = -60.0, []
        while x < w + 60:
            pts.append((x, base - alto * (0.25 + 0.75 * g.random()) * (0.55 + 0.45 * math.sin(x / 420 + k * 2))))
            x += g.uniform(60, 130)
            pts.append((x, base + 26 * g.random()))
            x += g.uniform(50, 110)
        o.pega(poligono(pts + [(w + 80, h + 50), (-80, h + 50)]), color, 11, degrada=hacia)
        for i in range(0, len(pts) - 1, 2):                                     # el doblez de cada pico: su lado en sombra
            (px, py), (qx, qy) = pts[i], pts[i + 1]
            o.pega(poligono([(px, py), (qx, qy), (px + (qx - px) * 0.25, qy + 70), (px + 14, py + 90)]), color, 0, canto=0, deja=0.0)
    o.guarda(d / "sierra.webp")


def casa(o, x, y, w, h, color, techo, ventanas=2, puerta=True):
    o.pega(lambda c: (c.rectangle(x, y - h, w, h + 60), c.fill()), color, 5)
    if techo == "plano":
        o.pega(lambda c: (c.rectangle(x - 5, y - h - 9, w + 10, 13), c.fill()), "#efe4cc", 3)
    else:
        o.pega(poligono([(x - 11, y - h + 3), (x + w * 0.16, y - h - 34), (x + w * 0.84, y - h - 34), (x + w + 11, y - h + 3)]), techo, 4)
        for k in range(1, 4):
            yk = y - h + 3 - k * 9.5
            o.pega(lambda c, yk=yk, k=k: (c.rectangle(x - 9 + k * 4, yk, w + 18 - k * 8, 1.6), c.fill()), "#7c3520", 0, canto=0, deja=0.55)
    n = ventanas
    for i in range(n):
        vx, vy, vw, vh = x + w * (i + 0.5) / n - 8, y - h * 0.72, 16, 23
        def hueco(c, vx=vx, vy=vy, vw=vw, vh=vh):
            c.move_to(vx, vy + vh)
            c.line_to(vx, vy + 8)
            c.arc(vx + vw / 2, vy + 8, vw / 2, math.pi, TAU)
            c.line_to(vx + vw, vy + vh)
            c.close_path()
            c.fill()
        o.pega(lambda c, vx=vx, vy=vy: (c.rectangle(vx - 3, vy + vh, vw + 6, 4), c.fill()), "#f3ead6", 1.5)
        o.pega(hueco, "#4a3a36", 0, canto=-0.8, foco=True)
    if puerta:
        px = x + w * 0.5 - 9 if n != 1 else x + w * 0.76
        o.pega(lambda c: (c.rectangle(px, y - 30, 18, 60), c.fill()), "#6d3f27", 0, canto=-0.6)


def pueblo(d):
    w, h = 2700, 860
    o = Hoja(w, h, 9)
    a, b = loma(w, 330, 120, 1.0, 2, h)
    o.pega(suelta([(-60, h + 40), *a, (w + 60, h + 40)]), "#9aa978", 13, degrada="#b3b887")
    xs, ys = np.array([p[0] for p in a]), np.array([p[1] for p in a])
    suelo = lambda x: float(np.interp(x, xs, ys))  # noqa: E731
    muros = ("#e9d7ae", "#d98a5c", "#c9506b", "#e3b04b", "#5f93a8", "#f1ead9", "#8fb3a4", "#b9604a", "#d9c3cf")
    tejas = ("#b5563a", "#a84b32", "#c06a45", "plano", "plano")
    g = np.random.default_rng(14)
    # Casas en terrazas: primero las de más arriba
    for fila, (baja, escala) in enumerate(((22, 0.72), (78, 0.86), (146, 1.0))):
        x = 1290 - fila * 90 + g.uniform(0, 30)
        while x < 2280 + fila * 70:
            q = g.uniform(74, 124) * escala
            if not (1716 < x + q / 2 < 1964 and fila < 2):
                casa(o, x, suelo(x + q / 2) + baja, q, g.uniform(62, 104) * escala, muros[g.integers(len(muros))], tejas[g.integers(len(tejas))], int(g.integers(1, 4)) if q > 90 else 2)
            x += q + g.uniform(-4, 26)
    # La iglesia: dos torres con campanario y una cúpula de talavera
    x, y = 1748, suelo(1840) + 92
    o.pega(lambda c: (c.rectangle(x + 34, y - 172, 128, 240), c.fill()), "#f3ead8", 6)
    cx, cy, r = x + 98, y - 178, 52
    o.pega(lambda c: (c.rectangle(cx - 46, cy - 14, 92, 20), c.fill()), "#e7d9bd", 3)
    o.pega(lambda c: (c.arc(cx, cy - 12, r, math.pi, TAU), c.close_path(), c.fill()), "#2f7f98", 5, degrada="#255f7c")
    for k in range(-2, 3):
        def gajo(c, k=k):
            c.save()
            c.translate(cx, cy - 12)
            c.scale(max(0.06, abs(k) / 2.6), 1)
            c.arc(0, 0, r, math.pi if k < 0 else -math.pi / 2, -math.pi / 2 if k < 0 else 0)
            c.restore()
            c.set_line_width(2.6)
            c.stroke()
        o.pega(gajo, "#f0c75c", 0, canto=0)
    o.pega(varios(lambda c: (c.rectangle(cx - 9, cy - 12 - r - 20, 18, 24), c.fill()), lambda c: (c.arc(cx, cy - 12 - r - 20, 9, math.pi, TAU), c.fill()), lambda c: (c.rectangle(cx - 1.6, cy - 12 - r - 52, 3.2, 26), c.fill()), lambda c: (c.rectangle(cx - 8, cy - 12 - r - 44, 16, 3.2), c.fill())), "#e9b94e", 2)
    for tx in (x, x + 152):
        o.pega(lambda c: (c.rectangle(tx, y - 214, 46, 290), c.fill()), "#f7efde", 6)
        for yy in (y - 214, y - 158):
            o.pega(lambda c, yy=yy: (c.rectangle(tx - 5, yy, 56, 8), c.fill()), "#d98a5c", 2)
            def arco(c, yy=yy):
                c.move_to(tx + 13, yy + 46)
                c.line_to(tx + 13, yy + 26)
                c.arc(tx + 23, yy + 26, 10, math.pi, TAU)
                c.line_to(tx + 33, yy + 46)
                c.close_path()
                c.fill()
            o.pega(arco, "#4a3a36", 0, canto=-0.8, foco=True)
        o.pega(lambda c: (c.arc(tx + 23, y - 214, 24, math.pi, TAU), c.close_path(), c.fill()), "#c9506b", 4)
        o.pega(varios(lambda c: (c.rectangle(tx + 21.6, y - 262, 2.8, 26), c.fill()), lambda c: (c.rectangle(tx + 16, y - 255, 14, 2.8), c.fill())), "#e9b94e", 1.5)
    def porton(c):
        c.move_to(cx - 20, y + 60)
        c.line_to(cx - 20, y - 24)
        c.arc(cx, y - 24, 20, math.pi, TAU)
        c.line_to(cx + 20, y + 60)
        c.close_path()
        c.fill()
    o.pega(porton, "#7a452a", 0, canto=-0.8)
    o.pega(circulo(cx, y - 88, 17), "#e9b94e", 2)
    o.pega(circulo(cx, y - 88, 12.5), "#4a3a36", 0, canto=-0.8, foco=True)
    # Cipreses, y el campo de agaves azules
    for q in (1236, 1262, 1680, 1990, 2020, 2362, 2390, 2440, 1130):
        yq, t = suelo(q) + 60, g.uniform(0.8, 1.2)
        o.pega(suelta([(q, yq - 128 * t), (q + 13 * t, yq - 84 * t), (q + 15 * t, yq - 30 * t), (q + 6, yq + 6), (q - 6, yq + 6), (q - 15 * t, yq - 30 * t), (q - 13 * t, yq - 84 * t), (q, yq - 128 * t)]), "#5f7d57", 4)
    a2, _ = loma(w, 500, 46, 1.3, 8, h)
    o.pega(suelta([(-60, h + 40), *a2, (w + 60, h + 40)]), "#c2b06f", 12, degrada="#a99a5e")
    xs2, ys2 = np.array([p[0] for p in a2]), np.array([p[1] for p in a2])
    for fila in range(4):
        paso = 74 + fila * 16
        for q in np.arange(-20 + (fila % 2) * paso / 2, w + 20, paso):
            maguey(o, q + g.uniform(-6, 6), float(np.interp(q, xs2, ys2)) + 34 + fila * 40, 24 + fila * 7, g, "#6f9c98" if (fila + int(q)) % 2 else "#5f8d92")
    o.guarda(d / "pueblo.webp")
    o.guarda_luces(d / "luces.webp")


def maguey(o, x, y, l, g, color, alto=2.5):
    """Un agave: pencas que se abren en abanico, las de los lados primero."""
    n = 9
    orden = sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2))
    def penca(i):
        a = math.radians(-90 + (i - (n - 1) / 2) * 19 + g.uniform(-3, 3))
        k = l * (1.12 - 0.045 * abs(i - (n - 1) / 2) ** 1.4)
        nx, ny = -math.sin(a), math.cos(a)
        p = l * 0.105
        ex, ey = x + math.cos(a) * k, y + math.sin(a) * k + 0.10 * k * abs(math.cos(a))
        def f(c):
            c.move_to(x + nx * p * 0.6, y + ny * p * 0.6)
            c.curve_to(x + math.cos(a) * k * 0.4 + nx * p * 1.5, y + math.sin(a) * k * 0.4 + ny * p * 1.5, x + math.cos(a) * k * 0.7 + nx * p, y + math.sin(a) * k * 0.7 + ny * p, ex, ey)
            c.curve_to(x + math.cos(a) * k * 0.7 - nx * p, y + math.sin(a) * k * 0.7 - ny * p, x + math.cos(a) * k * 0.4 - nx * p * 1.5, y + math.sin(a) * k * 0.4 - ny * p * 1.5, x - nx * p * 0.6, y - ny * p * 0.6)
            c.close_path()
            c.fill()
        return f
    if alto < 4:
        o.pega(varios(*(penca(i) for i in range(n))), color, alto)
    else:
        for i in orden:
            o.pega(penca(i), color, alto, sombra=0.36)


def olas(d):
    """Cuatro hileras de olas, cada una de un papel; se repiten cada tantos puntos para poder correrlas."""
    for k, (paso, alto, color, hacia) in enumerate(((150, 26, "#8fc3c8", "#7bb4bd"), (180, 32, "#6fb0bb", "#5a9dac"), (216, 40, "#4f97a8", "#3f8497"), (270, 50, "#3a7d92", "#2c6a80"))):
        w, h = 2700 + 2 * paso, 330
        o = Hoja(w, h, 40 + k)
        def cresta(c, paso=paso, alto=alto):
            c.move_to(-paso, h + 40)
            c.line_to(-paso, 70)
            for i in range(-1, w // paso + 2):
                x = i * paso
                # Sube despacio y se enrosca al final, como en los grabados.
                c.curve_to(x + paso * 0.30, 70 + alto * 0.30, x + paso * 0.62, 70 - alto * 0.55, x + paso * 0.86, 70 - alto)
                c.curve_to(x + paso * 0.99, 70 - alto * 1.02, x + paso * 1.03, 70 - alto * 0.45, x + paso * 0.93, 70 - alto * 0.38)
                c.curve_to(x + paso * 0.99, 70 - alto * 0.30, x + paso, 70 - alto * 0.05, x + paso, 70)
            c.line_to(w + paso, h + 40)
            c.close_path()
            c.fill()
        def espuma(c, cresta=cresta):
            c.translate(0, -5.5 - k)
            cresta(c)
        o.pega(espuma, "#e4f1ec", 9)
        o.pega(cresta, color, 4, degrada=hacia)
        for j in range(3):
            def raya(c, j=j, paso=paso, alto=alto):
                c.set_line_width(3.2 - j * 0.6)
                y = 70 + 26 + j * 24
                for i in range(-1, w // paso + 2):
                    x = i * paso + (j % 2) * paso * 0.42
                    c.move_to(x + paso * 0.18, y + 4)
                    c.curve_to(x + paso * 0.34, y + 8, x + paso * 0.50, y - alto * 0.24, x + paso * 0.66, y - alto * 0.18)
                    c.stroke()
            o.pega(raya, "#dff1ef", 0, canto=0, deja=0.50 - 0.12 * j)
        o.guarda(d / f"olas-{k}.webp")


def barco(d):
    """Un barquito de papel doblado, con sus dobleces."""
    w, h = 460, 330
    o = Hoja(w, h, 60)
    b, p, q = (60, 170), (400, 170), 262
    o.pega(poligono([(230, 34), (318, 178), (142, 178)]), "#f3eee2", 6)
    o.pega(poligono([(230, 34), (318, 178), (230, 178)]), "#d9d0bd", 0, canto=0.4)
    o.pega(poligono([b, (142, q), (318, q), p, (230, 196)]), "#fbf7ee", 6, degrada="#ece4d2")
    o.pega(poligono([p, (318, q), (230, q), (230, 196)]), "#dcd3c0", 0, canto=0.4)
    o.pega(poligono([b, (142, q), (150, q), (84, 172)]), "#ffffff", 0, canto=0, deja=0.6)
    # Escrito a mano en la proa, como un cuaderno
    def rayas(c):
        c.set_line_width(1.3)
        for k in range(4):
            c.move_to(112 + k * 9, 192 + k * 17)
            c.line_to(226, 206 + k * 14)
            c.stroke()
    o.pega(rayas, "#7fa3b8", 0, canto=0, deja=0.45)
    o.pega(lambda c: (c.rectangle(228.5, 4, 3, 36), c.fill()), "#8a5a34", 1.5)
    o.pega(poligono([(231, 6), (276, 17), (231, 29)]), "#c9506b", 3)
    # Y un farolito en la popa, que de noche se prende
    def palo(c):
        c.set_line_width(4)
        c.move_to(112, 196)
        c.curve_to(104, 150, 96, 96, 78, 92)
        c.stroke()
    o.pega(palo, "#8a5a34", 2.5)
    def farol(c):
        c.save()
        c.translate(78, 118)
        c.scale(1, 0.86)
        c.arc(0, 0, 19, 0, TAU)
        c.restore()
        c.fill()
    o.pega(farol, "#e0523f", 3, foco=True)
    def aros(c):
        c.set_line_width(1.6)
        for q in (0.34, 0.74):
            c.save()
            c.translate(78, 118)
            c.scale(q, 0.86)
            c.arc(0, 0, 19, 0, TAU)
            c.restore()
            c.stroke()
    f = o.focos.copy()
    o.pega(aros, "#a5321f", 0, canto=0, deja=0.6)
    o.focos = f
    o.pega(varios(lambda c: (c.rectangle(70, 99, 16, 4), c.fill()), lambda c: (c.rectangle(70, 133, 16, 4), c.fill())), "#7c3520", 1)
    o.guarda(d / "barco.webp")
    o.guarda_luces(d / "farol.webp", 22)


def ajolote(d):
    """Se asoma entre las olas."""
    w, h = 380, 470
    o = Hoja(w, h, 63)
    rosa, claro, agalla = "#eba7b0", "#f6c9cd", "#c9506b"
    x, y = 190, 190
    for s in (-1, 1):
        for k, (a, l) in enumerate(((58, 104), (22, 116), (-14, 100))):
            a = math.radians(a)
            ex, ey = x + s * (72 + math.cos(a) * l * 0.86), y - 26 - math.sin(a) * l
            bx, by = x + s * 78, y - 22 + k * 15
            def pluma(c, ex=ex, ey=ey, bx=bx, by=by, s=s):
                c.set_line_width(12)
                c.move_to(bx - s * 18, by)
                c.curve_to(bx + s * 18, by - 4, ex - s * 22, ey + 16, ex, ey)
                c.stroke()
                for u in np.linspace(0.22, 1.0, 8):
                    px = bx + (ex - bx) * u
                    py = by + (ey - by) * u ** 1.12
                    dx, dy = ex - bx, ey - by
                    m = math.hypot(dx, dy)
                    for t in (-1, 1):
                        c.set_line_width(5.4)
                        c.move_to(px, py)
                        c.line_to(px + (dx / m * 0.62 - t * dy / m * 0.78) * 19, py + (dy / m * 0.62 + t * dx / m * 0.78) * 19)
                        c.stroke()
            o.pega(pluma, agalla, 4)
    o.pega(suelta([(x - 70, 520), (x - 68, 330), (x - 60, y + 40), (x, y + 20), (x + 60, y + 40), (x + 68, 330), (x + 70, 520)]), rosa, 5)
    def cabeza(c):
        c.save()
        c.translate(x, y)
        c.scale(1.0, 0.72)
        c.arc(0, 0, 100, 0, TAU)
        c.restore()
        c.fill()
    o.pega(cabeza, rosa, 7, degrada=claro)
    for s in (-1, 1):
        o.pega(circulo(x + s * 56, y - 10, 11.5), "#3a2a30", 0, canto=-0.6)
        o.pega(circulo(x + s * 56 - 3.4, y - 14, 3.8), "#fff7f2", 0, canto=0)
        o.pega(circulo(x + s * 70, y + 20, 12), "#e78794", 0, canto=0, deja=0.55)
    def sonrisa(c):
        c.set_line_width(4)
        c.move_to(x - 34, y + 16)
        c.curve_to(x - 18, y + 34, x + 18, y + 34, x + 34, y + 16)
        c.stroke()
    o.pega(sonrisa, "#8a3f4d", 0, canto=0)
    o.guarda(d / "ajolote.webp")


def orilla(d):
    """Lo de hasta adelante, uno por cada esquina: agaves, un nopal con tunas y cempasúchil."""
    for lado in ("izquierda", "derecha"):
        w, h = 760, 720
        o = Hoja(w, h, 70 if lado == "izquierda" else 71)
        g = np.random.default_rng(80 if lado == "izquierda" else 81)
        m = (lambda x: x) if lado == "izquierda" else (lambda x: w - x)
        o.pega(suelta([(m(-60), h + 40), (m(-60), 470), (m(120), 440), (m(330), 520), (m(520), 610), (m(700), 700), (m(760), h + 40)]), "#56683f", 14, degrada="#42532f")
        if lado == "izquierda":
            maguey(o, m(150), 500, 270, g, "#5d8f8c", 7)
            maguey(o, m(400), 640, 170, g, "#6d9e93", 6)
        else:
            verdes = ("#5f8f5b", "#6b9a60", "#568453")
            def penca(px, py, a, l, an, color):
                def f(c):
                    c.save()
                    c.translate(px, py)
                    c.rotate(math.radians(a))
                    c.scale(an / l, 1)
                    c.arc(0, -l * 0.52, l * 0.52, 0, TAU)
                    c.restore()
                    c.fill()
                o.pega(f, color, 6)
                def espinas(c):
                    c.save()
                    c.translate(px, py)
                    c.rotate(math.radians(a))
                    c.set_line_width(2.4)
                    for ry in np.arange(0.18, 0.92, 0.17):
                        for rx in (-0.27, 0.0, 0.27):
                            if (rx / 0.5) ** 2 + ((ry - 0.52) / 0.52) ** 2 > 0.72:
                                continue
                            ex, ey = rx * an, -ry * l + (0.04 * l if rx == 0 else 0)
                            for t in (-0.6, 0, 0.6):
                                c.move_to(ex, ey)
                                c.line_to(ex + math.sin(t) * 7, ey - math.cos(t) * 7)
                                c.stroke()
                    c.restore()
                o.pega(espinas, "#e9e2bd", 0, canto=0, deja=0.85)
                return px + math.sin(math.radians(a)) * l, py - math.cos(math.radians(a)) * l
            def tuna(px, py, a):
                o.pega(lambda c: (c.save(), c.translate(px, py), c.rotate(math.radians(a)), c.scale(0.66, 1), c.arc(0, -17, 20, 0, TAU), c.restore(), c.fill()), "#c9385c", 3)
                o.pega(lambda c: (c.save(), c.translate(px, py), c.rotate(math.radians(a)), c.rectangle(-8, -38, 16, 5), c.restore(), c.fill()), "#f0c75c", 0)
            base = penca(m(170), 560, 4, 200, 138, verdes[0])
            u = penca(base[0] - 34, base[1] + 26, -34, 168, 116, verdes[1])
            v = penca(base[0] + 30, base[1] + 22, 30, 176, 120, verdes[2])
            z = penca(base[0], base[1] + 14, -2, 150, 104, verdes[1])
            q = penca(m(300), 640, 26 if lado == "izquierda" else -22, 150, 108, verdes[2])
            for (px, py), a in ((u, -34), (v, 30), (z, -2), (q, -22)):
                for da in (-34, 0, 34):
                    b = math.radians(a + da)
                    tuna(px + math.sin(b) * 6 + math.cos(math.radians(a)) * da * 0.75, py + abs(da) * 0.36, a + da * 0.8)
        for _ in range(9):
            px, py = m(g.uniform(20, 560)), 0
            u = (px if lado == "izquierda" else w - px)
            py = float(np.interp(u, [0, 120, 330, 520, 700], [470, 440, 520, 610, 700])) + g.uniform(60, 120)
            r = g.uniform(22, 36)
            o.pega(lambda c: (c.set_line_width(5), c.move_to(px, py), c.curve_to(px + 6, py + 40, px - 4, py + 80, px, py + 160), c.stroke()), "#3f5a33", 2)
            for k, (f, color) in enumerate(((1.0, "#e07f1f"), (0.74, "#f0981f"), (0.48, "#f7b733"), (0.22, "#d9771c"))):
                n = 17 - 3 * k
                giro = g.uniform(0, TAU)
                o.pega(varios(*(circulo(px + math.cos(giro + TAU * i / n) * r * f * 0.80, py + math.sin(giro + TAU * i / n) * r * f * 0.80, r * f * (0.27 + 0.04 * k)) for i in range(n)), circulo(px, py, r * f * 0.82)), color, 2.2)
        o.guarda(d / f"orilla-{lado}.webp")


def astros(d):
    w = 560
    c0 = w / 2
    o = Hoja(w, w, 90)
    n = 16
    def rayos(c, giro, r1, ancho, ondula):
        for i in range(n):
            a = TAU * i / n + giro
            c.save()
            c.translate(c0, c0)
            c.rotate(a)
            if ondula:
                c.move_to(118, -ancho)
                c.curve_to(150, -ancho * 2.2, 176, ancho * 1.2, r1, 0)
                c.curve_to(178, ancho * 2.6, 148, -ancho * 0.2, 118, ancho)
            else:
                c.move_to(118, -ancho)
                c.line_to(r1, 0)
                c.line_to(118, ancho)
            c.close_path()
            c.restore()
            c.fill()
    o.pega(lambda c: rayos(c, 0, 238, 19, False), "#e2932f", 6)
    o.pega(lambda c: rayos(c, TAU / n / 2, 214, 15, True), "#f2bd45", 5)
    o.pega(circulo(c0, c0, 132), "#f0a838", 6)
    o.pega(circulo(c0, c0, 116), "#f8cf62", 4, degrada="#f3b545")
    def cara(c):
        c.set_line_width(4.6)
        for s in (-1, 1):
            c.move_to(c0 + s * 62, c0 - 14)
            c.curve_to(c0 + s * 52, c0 + 2, c0 + s * 32, c0 + 2, c0 + s * 22, c0 - 14)
            c.stroke()
        c.move_to(c0 - 30, c0 + 42)
        c.curve_to(c0 - 14, c0 + 58, c0 + 14, c0 + 58, c0 + 30, c0 + 42)
        c.stroke()
        c.move_to(c0 + 2, c0 - 6)
        c.curve_to(c0 + 6, c0 + 8, c0 + 11, c0 + 16, c0 - 3, c0 + 18)
        c.stroke()
    o.pega(cara, "#a3541c", 0, canto=0)
    for s in (-1, 1):
        o.pega(circulo(c0 + s * 68, c0 + 26, 15), "#ec7f4a", 0, canto=0, deja=0.55)
    o.guarda(d / "sol.webp")

    o = Hoja(w, w, 91)
    def luna(c):
        c.arc(c0, c0, 150, 0, TAU)
        c.fill()
        c.set_operator(cairo.OPERATOR_CLEAR)
        c.arc(c0 + 74, c0 - 34, 128, 0, TAU)
        c.fill()
        c.set_operator(cairo.OPERATOR_OVER)
    o.pega(luna, "#f4ead0", 7, degrada="#e2d3ae")
    for x, y, r in ((-104, 34, 13), (-78, 84, 20), (-24, 118, 12), (-122, -18, 8), (-52, 116, 6)):
        o.pega(circulo(c0 + x, c0 + y, r), "#d3c194", 0, canto=-0.7)
    def ojo(c):
        c.set_line_width(4.4)
        c.move_to(c0 - 96, c0 + 2)
        c.curve_to(c0 - 88, c0 + 13, c0 - 74, c0 + 14, c0 - 64, c0 + 6)
        c.stroke()
        c.move_to(c0 - 62, c0 + 62)
        c.curve_to(c0 - 54, c0 + 72, c0 - 42, c0 + 72, c0 - 34, c0 + 64)
        c.stroke()
    o.pega(ojo, "#8f7a4b", 0, canto=0)
    o.guarda(d / "luna.webp")


def nubes(d):
    g = np.random.default_rng(44)
    for k, (w, h) in enumerate(((620, 260), (460, 200), (540, 220))):
        o = Hoja(w, h, 100 + k)
        for capa, (f, color) in enumerate(((1.0, "#dfe6e6"), (0.78, "#f7f5ee"))):
            bolas = []
            n = 7
            for i in range(n):
                u = i / (n - 1) * 2 - 1
                r = h * (0.17 + 0.20 * (1 - u * u)) * f * g.uniform(0.85, 1.1)
                bolas.append(circulo(w / 2 + u * w * 0.33 * f + (6 if capa else 0), h * 0.70 - r * 0.62 + capa * 6, r))
            base = lambda c, f=f, capa=capa: (c.rectangle(w / 2 - w * 0.36 * f, h * 0.62 + capa * 6, w * 0.72 * f, h * 0.10), c.fill())  # noqa: E731
            o.pega(varios(*bolas, base), color, 8 - capa * 2)
        o.guarda(d / f"nube-{k}.webp")
    w, h = 520, 420                                                             # el humo del volcán, en rizos
    o = Hoja(w, h, 110)
    for k, (x, y, r) in enumerate(((330, 90, 78), (240, 130, 66), (392, 150, 52), (176, 196, 50), (270, 220, 54), (208, 286, 38), (238, 344, 28), (226, 390, 18))[::-1]):
        o.pega(circulo(x, y, r), "#efe9dd", 5)
        def rizo(c, x=x, y=y, r=r):
            c.set_line_width(max(2.0, r * 0.06))
            for i in range(60):
                a = 0.6 + i / 59 * 7.4
                q = r * 0.80 * (1 - i / 59 * 0.82)
                (c.line_to if i else c.move_to)(x + math.cos(a) * q, y + math.sin(a) * q)
            c.stroke()
        o.pega(rizo, "#c9bfae", 0, canto=0, deja=0.8)
    o.guarda(d / "humo.webp")


def picado(d):
    """Papel picado: papel de china de seis colores, cortado a cincel. Los dibujos son nuestros."""
    w, h, n = 330, 400, 6
    colores = ("#d6336c", "#f08c1f", "#6a4bc4", "#1f9e8f", "#e3b72a", "#2f74c0")
    todo = np.zeros((h, w * n, 4), np.float32)
    for k in range(n):
        o = Hoja(w, h, 120 + k)
        def hueco(c, k=k):
            c.rectangle(14, 0, w - 28, 330)
            c.fill()
            for i in range(7):                                                   # la orilla de abajo, en ondas
                c.arc(14 + (w - 28) * (i + 0.5) / 7, 330, (w - 28) / 14, 0, TAU)
                c.fill()
            c.set_operator(cairo.OPERATOR_CLEAR)
            m = w / 2
            for i in range(7):
                c.arc(14 + (w - 28) * (i + 0.5) / 7, 334, 7.5, 0, TAU)
                c.fill()
            for i in range(11):
                x = 30 + (w - 60) * i / 10
                for y in (40, 300):
                    c.move_to(x, y - 8); c.line_to(x + 7, y); c.line_to(x, y + 8); c.line_to(x - 7, y); c.close_path(); c.fill()
            for i in range(8):
                y = 72 + i * 28.5
                for x in (32, w - 32):
                    c.arc(x, y, 6, 0, TAU)
                    c.fill()
            cy = 170
            if k == 0:                                                           # la galaxia
                for b in range(2):
                    for i in range(26):
                        u = i / 25
                        a, r = b * math.pi + u * 5.4, 16 + 74 * u
                        c.arc(m + math.cos(a) * r, cy + math.sin(a) * r * 0.92, 5.6 - 2.6 * abs(u - 0.45), 0, TAU)
                        c.fill()
                c.arc(m, cy, 9, 0, TAU); c.fill()
            elif k == 1:                                                         # el sol
                c.arc(m, cy, 27, 0, TAU); c.fill()
                for i in range(12):
                    a = TAU * i / 12
                    c.save(); c.translate(m, cy); c.rotate(a)
                    c.move_to(40, -8); c.line_to(82 if i % 2 else 66, 0); c.line_to(40, 8); c.close_path(); c.restore(); c.fill()
            elif k == 2:                                                         # notas
                for x, y in ((m - 40, cy + 40), (m + 34, cy + 26)):
                    c.save(); c.translate(x, y); c.rotate(-0.35); c.scale(1.35, 1); c.arc(0, 0, 15, 0, TAU); c.restore(); c.fill()
                    c.rectangle(x + 13, y - 96, 7, 92); c.fill()
                c.move_to(m - 27, cy - 56); c.line_to(m + 54, cy - 70); c.line_to(m + 54, cy - 48); c.line_to(m - 27, cy - 34); c.close_path(); c.fill()
                for x, y in ((m - 72, cy - 40), (m + 78, cy + 68), (m - 6, cy + 72)):
                    c.arc(x, y, 7, 0, TAU); c.fill()
            elif k == 3:                                                         # una flor
                for i in range(8):
                    c.save(); c.translate(m, cy); c.rotate(TAU * i / 8); c.translate(48, 0); c.scale(1.5, 0.72); c.arc(0, 0, 19, 0, TAU); c.restore(); c.fill()
                c.arc(m, cy, 14, 0, TAU); c.fill()
                for i in range(8):
                    a = TAU * (i + 0.5) / 8
                    c.arc(m + math.cos(a) * 82, cy + math.sin(a) * 82, 6, 0, TAU); c.fill()
            elif k == 4:                                                         # la guitarra
                c.save(); c.translate(m, cy); c.rotate(0.62)
                c.arc(0, 46, 35, 0, TAU); c.fill(); c.arc(0, 2, 26, 0, TAU); c.fill()
                c.rectangle(-5.5, -92, 11, 80); c.fill(); c.rectangle(-11, -112, 22, 24); c.fill()
                c.restore()
                c.set_operator(cairo.OPERATOR_OVER)
                c.save(); c.translate(m, cy); c.rotate(0.62); c.arc(0, 26, 10, 0, TAU); c.fill(); c.rectangle(-13, 56, 26, 5); c.fill(); c.restore()
                c.set_operator(cairo.OPERATOR_CLEAR)
                for x, y in ((m - 74, cy - 62), (m - 84, cy + 14), (m + 82, cy + 60), (m + 20, cy + 92)):
                    c.arc(x, y, 7, 0, TAU); c.fill()
            else:                                                                # un colibrí y su flor
                c.move_to(m - 78, cy + 52)
                c.curve_to(m - 40, cy + 20, m - 30, cy - 20, m + 6, cy - 30)
                c.curve_to(m + 26, cy - 36, m + 36, cy - 22, m + 34, cy - 14)
                c.line_to(m + 88, cy - 34)
                c.line_to(m + 36, cy - 4)
                c.curve_to(m + 30, cy + 30, m - 14, cy + 48, m - 78, cy + 52)
                c.fill()
                c.move_to(m - 14, cy - 20); c.curve_to(m - 26, cy - 60, m - 54, cy - 84, m - 78, cy - 88); c.curve_to(m - 70, cy - 52, m - 54, cy - 22, m - 30, cy + 2); c.close_path(); c.fill()
                for i in range(5):
                    a = TAU * i / 5
                    c.arc(m + 78 + math.cos(a) * 15, cy + 62 + math.sin(a) * 15, 9, 0, TAU); c.fill()
            c.set_operator(cairo.OPERATOR_OVER)
        o.pega(hueco, colores[k], 7, sombra=0.30, canto=0.5)
        # El doblez de donde cuelga
        o.pega(lambda c: (c.rectangle(12, 0, w - 24, 15), c.fill()), colores[k], 2, sombra=0.35)
        a = np.clip(o.a, 0, 1)
        c = np.where(a[..., None] > 1e-3, o.rgb / np.maximum(a, 1e-3)[..., None], 0)
        todo[:, k * w:(k + 1) * w] = np.dstack([c, a])
    cv2.imwrite(str(d / "picado.webp"), (todo[:, :, [2, 1, 0, 3]] * 255).round().clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 86])
    print("picado.webp", (d / "picado.webp").stat().st_size // 1024, "KB")


def cielo(d):
    """El papel del cielo: solo su grano (el color cambia con la hora) y, aparte, los agujeritos de las estrellas."""
    w, h = 1600, 1000
    p = np.clip((grano(w, h, 200) - 1) * 2.2 + 0.5, 0, 1)
    g = np.random.default_rng(77)
    s = np.zeros((h * 2, w * 2), np.float32)
    for _ in range(230):
        x, y, r = int(g.integers(w * 2)), int(abs(g.normal(0, 0.42)) * h * 2 * 0.72), g.choice([2.0, 2.6, 3.4, 5.0], p=[0.45, 0.3, 0.18, 0.07])
        cv2.circle(s, (x * 16, y * 16), int(r * 16), float(g.uniform(0.55, 1.0)), -1, cv2.LINE_AA, 4)
    s = cv2.resize(s, (w, h), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(d / "cielo.webp"), (p * 255).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 78])
    cv2.imwrite(str(d / "estrellas.webp"), (s * 255).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88])


if __name__ == "__main__":
    donde = Path(sys.argv[1])
    donde.mkdir(parents=True, exist_ok=True)
    piezas = {"volcan": volcan, "sierra": sierra, "pueblo": pueblo, "olas": olas, "barco": barco, "ajolote": ajolote, "orilla": orilla, "astros": astros, "nubes": nubes, "picado": picado, "cielo": cielo}
    for nombre in sys.argv[2:] or piezas:
        piezas[nombre](donde)
