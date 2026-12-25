#!/usr/bin/env python3
"""El invernadero que se refleja en las burbujas: un domo de hierro blanco, su ventana redonda, plantas y cielo.

    invernadero.py DESTINO      →  invernadero.webp (todo alrededor: 360° de ancho y 180° de alto, en luz sin tope)
                                   lejos.webp (lo que queda detrás de las burbujas, fuera de foco)

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math
import sys
from pathlib import Path

import cairocffi as cairo
import cv2
import numpy as np

W, H = 4096, 2048
TAU = 2 * math.pi
SOL = (24, 58)                                      # hacia dónde queda: vueltas y altura, en grados
VENTANA = (312, 33, 17)                             # la ventana redonda: vuelta, altura y radio


def luz(h, k=1.0):
    return (np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255) ** 2.2 * k


def X(lon):
    return lon / 360 * W


def Y(lat):
    return (90 - lat) / 180 * H


def capa(pinta):
    s = cairo.ImageSurface(cairo.FORMAT_A8, W, H)
    c = cairo.Context(s)
    for dx in (-W, 0, W):                           # lo que se sale por un lado entra por el otro
        c.save()
        c.translate(dx, 0)
        pinta(c)
        c.restore()
    s.flush()
    return np.frombuffer(bytes(s.get_data()), np.uint8).reshape(H, s.get_stride())[:, :W].astype(np.float32) / 255


def nubes(g):
    n = np.zeros((H, W), np.float32)
    for k in range(6):
        c = 5 * 2 ** k
        q = g.random((c // 2 + 3, c)).astype(np.float32)
        q = np.hstack([q, q[:, :3]])
        x, y = np.meshgrid(np.linspace(0, c, W, endpoint=False), np.linspace(0, c / 2 + 1, H))
        n += cv2.remap(q, x.astype(np.float32), y.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) * 0.55 ** k
    return n / sum(0.55 ** k for k in range(6))


def hoja_de_palma(c, x, y, a, largo, g, cae=0.9):
    """Un tallo que se dobla y sus hojitas a los lados."""
    n = 34
    px, py, d = x, y, a
    puntos = []
    for i in range(n):
        puntos.append((px, py, d))
        px += math.cos(d) * largo / n
        py -= math.sin(d) * largo / n
        d -= math.copysign(cae * (0.4 + 1.4 * i / n) / n, math.cos(a))
    c.set_line_width(max(2.0, largo * 0.010))
    c.move_to(*puntos[0][:2])
    for q in puntos[1:]:
        c.line_to(*q[:2])
    c.stroke()
    for i, (qx, qy, d) in enumerate(puntos[3:], 3):
        u = i / n
        l = largo * 0.34 * math.sin(math.pi * min(1, u * 0.88 + 0.13)) ** 0.8
        for s in (-1, 1):
            b = d + s * (1.05 - 0.55 * u) + g.normal(0, 0.05)
            ex, ey = qx + math.cos(b) * l, qy - math.sin(b) * l + l * 0.16
            w = largo * 0.011
            nx, ny = math.sin(b) * w, math.cos(b) * w
            c.move_to(qx, qy)
            c.curve_to(qx + (ex - qx) * 0.4 + nx, qy + (ey - qy) * 0.4 + ny, qx + (ex - qx) * 0.7 + nx, qy + (ey - qy) * 0.7 + ny, ex, ey)
            c.curve_to(qx + (ex - qx) * 0.7 - nx, qy + (ey - qy) * 0.7 - ny, qx + (ex - qx) * 0.4 - nx, qy + (ey - qy) * 0.4 - ny, qx, qy)
            c.fill()


def hoja_ancha(c, x, y, a, l):
    """Una hoja de platanillo."""
    c.save()
    c.translate(x, y)
    c.rotate(-a)
    w = l * 0.17
    c.move_to(0, 0)
    c.curve_to(l * 0.25, -w * 1.5, l * 0.7, -w * 1.2, l, 0)
    c.curve_to(l * 0.7, w * 1.2, l * 0.25, w * 1.5, 0, 0)
    c.fill()
    c.restore()


def desenfoca(foto, mira=(170, 24), ancho=1600, alto=1000, abre=64, disco=30):
    """Lo que ve la cámara, con el foco en otra parte: cada punto de luz se vuelve un disco, no una mancha."""
    lo, la = (math.radians(q) for q in mira)
    f = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
    d = np.array([math.sin(lo), -math.cos(lo), 0.0])
    u = np.cross(d, f)
    t = math.tan(math.radians(abre / 2))
    x, y = np.meshgrid((np.arange(ancho) + 0.5) / ancho * 2 - 1, 1 - (np.arange(alto) + 0.5) / alto * 2)
    v = f + x[..., None] * t * d + y[..., None] * t * alto / ancho * u
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    q = cv2.remap(np.hstack([foto, foto[:, :2]]), ((np.degrees(np.arctan2(v[..., 1], v[..., 0])) % 360) / 360 * foto.shape[1]).astype(np.float32),
                  ((90 - np.degrees(np.arcsin(v[..., 2]))) / 180 * foto.shape[0]).astype(np.float32), cv2.INTER_LINEAR)
    # Las burbujas se ven mejor sobre un cielo hondo: aquí se expone para ellas, no para las nubes.
    h = np.clip(np.arange(alto) / alto, 0, 1)[:, None, None]
    q = q * (luz("#3d86c9", 1.0) * (1 - h) ** 1.2 + luz("#7fd0e2", 1.0) * (1 - (1 - h) ** 1.2)) * 1.05
    g = np.random.default_rng(5)                    # el sol que se cuela entre las hojas y las gotas de rocío
    for _ in range(90):
        px, py = g.integers(ancho), int(np.clip(g.normal(0.86, 0.09), 0, 0.99) * alto)
        cv2.circle(q, (int(px), py), int(g.integers(2, 4)), tuple(float(c) for c in luz(("#fff4d6", "#d6fbff", "#c8ffd9")[g.integers(3)], g.uniform(3, 20))), -1, cv2.LINE_AA)
    k = np.zeros((2 * disco + 1, 2 * disco + 1), np.float32)
    cv2.circle(k, (disco, disco), disco - 1, 1.0, -1, cv2.LINE_AA)
    r = np.hypot(*np.mgrid[-disco:disco + 1, -disco:disco + 1]) / disco
    k *= 0.75 + 0.45 * r ** 4                       # el disco de un lente de verdad brilla un poco más en la orilla
    m = cv2.copyMakeBorder(q, disco, disco, disco, disco, cv2.BORDER_REFLECT)
    return cv2.filter2D(m, -1, k / k.sum())[disco:-disco, disco:-disco]


def main():
    destino = Path(sys.argv[1])
    destino.mkdir(parents=True, exist_ok=True)
    g = np.random.default_rng(21)
    lat = 90 - (np.arange(H) + 0.5) / H * 180
    lon = (np.arange(W) + 0.5) / W * 360
    LO, LA = np.meshgrid(lon, lat)
    v = np.stack([np.cos(np.radians(LA)) * np.cos(np.radians(LO)), np.cos(np.radians(LA)) * np.sin(np.radians(LO)), np.sin(np.radians(LA))], -1).astype(np.float32)

    def hacia(lo, la):
        lo, la = math.radians(lo), math.radians(la)
        return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)], np.float32)

    # ── El cielo ──
    t = np.clip(LA / 90, 0, 1)[..., None] ** 0.62
    foto = luz("#d9f4ff", 1.55) * (1 - t) + luz("#3f9fe6", 1.15) * t
    q = np.clip((nubes(g) - 0.49) / 0.17, 0, 1)[..., None] * np.clip(1.15 - t, 0, 1)
    foto = foto * (1 - q * 0.9) + luz("#ffffff", 2.2) * q * 0.9
    cerca = v @ hacia(*SOL)
    foto += (luz("#fff1cf", 2.4) * np.exp((cerca - 1) * 55)[..., None] + luz("#ffe9bd", 5.0) * np.exp((cerca - 1) * 700)[..., None] + luz("#fff6e2", 90.0) * np.clip((cerca - 0.99925) / 0.0002, 0, 1)[..., None])

    # ── El hierro del domo ──
    MERI, PARA = 20, (24, 43, 60, 75)

    def hierro(c, ancho, corre=0.0):
        c.set_source_rgba(0, 0, 0, 1)
        for i in range(MERI):
            a = 360 * i / MERI + 7
            # Cerca de la punta los grados se amontonan: ahí la costilla se dibuja más ancha.
            c.new_path()
            borde = []
            for la in np.linspace(24, 84, 40):
                w = ancho / max(0.10, math.cos(math.radians(la)))
                borde.append((X(a + corre / max(0.1, math.cos(math.radians(la)))), Y(la), w))
            c.move_to(borde[0][0] - borde[0][2], borde[0][1])
            for x, y, w in borde:
                c.line_to(x - w, y)
            for x, y, w in reversed(borde):
                c.line_to(x + w, y)
            c.close_path()
            c.fill()
        for k, la in enumerate(PARA):
            h = ancho * (2.0 if k == 0 else 1.0)
            c.rectangle(-10, Y(la) - h, W + 20, 2 * h)
            c.fill()
        c.rectangle(-10, 0, W + 20, Y(85) - 0)
        c.fill()
        # Arcos entre columna y columna
        c.set_line_width(ancho * 2.0)
        for i in range(MERI):
            a0, a1 = 360 * i / MERI + 7, 360 * (i + 1) / MERI + 7
            c.rectangle(X(a0) - ancho * 1.5, Y(24), ancho * 3, Y(-14) - Y(24))
            c.fill()
            m, r = X((a0 + a1) / 2), (X(a1) - X(a0)) / 2
            c.new_sub_path()
            c.save()
            c.translate(m, Y(12))
            c.scale(1, 1.05)
            c.arc(0, 0, r - ancho, math.pi, TAU)
            c.restore()
            c.stroke()

    lejos = capa(lambda c: hierro(c, 7.5))
    canto = capa(lambda c: hierro(c, 7.5, 0.10))
    foto = foto * (1 - lejos[..., None]) + luz("#f3fbff", 1.05) * lejos[..., None]
    brillo = np.clip(lejos - canto, 0, 1)[..., None]
    foto = foto * (1 - brillo * 0.6) + luz("#8fb7c9", 0.7) * brillo * 0.6

    # ── La ventana redonda, con su marco grueso ──
    lo, la, r = VENTANA
    ang = np.degrees(np.arccos(np.clip(v @ hacia(lo, la), -1, 1)))
    este = np.cross([0, 0, 1], hacia(lo, la)); este /= np.linalg.norm(este)
    norte = np.cross(hacia(lo, la), este)
    giro = np.arctan2(v @ norte, v @ este)

    def suave(a, b, x):
        t = np.clip((x - a) / (b - a), 0, 1)
        return (t * t * (3 - 2 * t))[..., None]

    dentro = suave(r + 0.12, r - 0.12, ang)
    foto = foto * (1 - dentro) + (luz("#eefaff", 3.6) * (0.75 + 0.5 * np.clip((LA - la) / r, -1, 1))[..., None] + foto * 0.25) * dentro
    rayos = np.abs(((giro / TAU * 12) % 1) - 0.5) * 2                       # doce rayos, y un aro chico al centro
    barra = np.maximum(np.maximum(suave(1 - 0.20 * 5 / np.maximum(ang, 2.5), 1.0, rayos) * (ang > r * 0.36)[..., None], suave(0.30, 0.16, np.abs(ang - r * 0.36))), suave(0.26, 0.12, np.abs(ang - r * 0.72)))
    foto = foto * (1 - barra * dentro) + luz("#dcebf2", 0.75) * barra * dentro
    marco = suave(1.5, 1.35, np.abs(ang - (r + 1.4)))
    tubo = np.cos(np.clip((ang - (r + 1.4)) / 1.5, -1, 1) * math.pi / 2)[..., None]
    foto = foto * (1 - marco) + luz("#ffffff", 1.25) * (0.35 + 0.75 * tubo) * (0.8 + 0.3 * np.sin(giro - 0.6))[..., None] * marco

    # ── El piso: mosaico claro que se aleja, y una fuente al centro del cuarto ──
    piso = suave(-13.5, -14.5, LA)
    dist = 1 / np.maximum(np.tan(np.radians(np.clip(-LA, 1, 89.9))), 1e-3)
    px, py = dist * np.cos(np.radians(LO)), dist * np.sin(np.radians(LO))
    losa = 0.86 + 0.14 * (((np.floor(px * 1.6) + np.floor(py * 1.6)) % 2))
    suelo = luz("#e9f3f2", 0.95) * losa[..., None] * (0.62 + 0.38 * np.exp(-((px - 0.6) ** 2 + (py + 0.8) ** 2) * 0.35))[..., None]
    foto = foto * (1 - piso) + suelo * piso

    # ── Las plantas, de atrás para adelante ──
    verdes = ("#2f7d4f", "#3f9a58", "#5fb765", "#1f6047", "#86cf7a", "#2c8f6b")
    for vuelta, (n, base, alto) in enumerate(((26, -9, 300), (22, -12, 380), (15, -15, 470))):
        for i in range(n):
            a = (360 * (i + g.uniform(-0.35, 0.35)) / n) % 360
            tipo, color = g.random(), luz(verdes[g.integers(len(verdes))], 0.55 + 0.25 * vuelta)
            x, y, l = X(a), Y(base), alto * g.uniform(0.6, 1.15)

            def pinta(c, x=x, y=y, l=l, tipo=tipo, r=np.random.default_rng(int(1000 * vuelta + i))):
                c.set_source_rgba(0, 0, 0, 1)
                if tipo < 0.6:
                    for k in range(9):
                        hoja_de_palma(c, x, y - l * 0.22, math.radians(8 + 164 * k / 8 + r.uniform(-7, 7)), l * r.uniform(0.7, 1.0), r)
                    c.rectangle(x - 5, y - l * 0.23, 10, l * 0.3)
                    c.fill()
                else:
                    for k in range(8):
                        hoja_ancha(c, x + r.uniform(-14, 14), y, math.radians(30 + 120 * k / 7 + r.uniform(-8, 8)), l * r.uniform(0.6, 1.0))
            m = capa(pinta)[..., None]
            tono = (0.70 + 0.75 * np.clip((LA - base) / 18, 0, 1))[..., None]
            foto = foto * (1 - m) + color * tono * m
    # Jardineras de hierro blanco, corridas
    m = (suave(-13.2, -13.0, LA) * 0 + ((LA < -11.5) & (LA > -16.5))[..., None]).astype(np.float32)
    foto = foto * (1 - m) + luz("#eef7f7", 0.80) * (0.72 + 0.28 * np.cos(np.radians(LO) * 60))[..., None] * m

    foto = cv2.resize(cv2.GaussianBlur(foto.astype(np.float32), (0, 0), 1.0), (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    for nombre, x, calidad in (("invernadero.webp", foto, 88), ("lejos.webp", cv2.resize(desenfoca(foto), (1280, 800), interpolation=cv2.INTER_AREA), 90)):
        x = np.maximum(x, 0)
        x = (x / (1 + x)) ** (1 / 2.2)
        cv2.imwrite(str(destino / nombre), (x[:, :, ::-1] * 255).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, calidad])
        print(nombre, (destino / nombre).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
