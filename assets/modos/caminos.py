#!/usr/bin/env python3
"""Andromeda Linux — lo que se ve por el parabrisas del tablero de los Modos: un camino para cada modo.

  normal    de noche, por la carretera de siempre, con Andrómeda sobre la sierra
  eco       al amanecer, entre lomas verdes y aerogeneradores que giran despacio
  ia        una sierra de luz: cada curva es una capa de números, y el cielo es una red
  juegos    la misma carretera en una máquina de monedas: 320 pixeles de ancho y dieciséis colores
  estudio   el camino es el diapasón de una guitarra y la ciudad del fondo, un ecualizador

Aquí va lo que está quieto. Las rayas del camino, las aspas y lo que viene hacia ti lo mueve QML (Camino.qml), con el
punto de fuga y los anchos de CAMINOS.

    python3 assets/modos/caminos.py [modo…]
"""

import importlib.util
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

# Los materiales y las herramientas del tablero (assets/ventanas también tiene un generar.py: por eso se carga por su ruta).
_ficha = importlib.util.spec_from_file_location("tablero", Path(__file__).resolve().parent / "generar.py")
tablero = importlib.util.module_from_spec(_ficha)
_ficha.loader.exec_module(tablero)
E, MODOS, SUYAS, desenfocar, encima, escalon, guardar, malla, mat, svg = (getattr(tablero, x) for x in "E MODOS SUYAS desenfocar encima escalon guardar malla mat svg".split())

W, H = 960 * E, 170 * E
FUGA = (430 * E, 98 * E)                                  # el punto de fuga
# Dónde quedan las orillas y la raya de en medio: cuánto se abren por cada pixel que se baja del horizonte.
CAMINOS = {"normal": (-6.2, -1.95, 2.55), "eco": (-6.2, -1.95, 2.55), "ia": (-6.2, -1.95, 2.55), "juegos": (-3.6, 0.0, 3.6), "estudio": (-3.1, 0.0, 3.1)}


def color(hexa):
    return mat.rgb(hexa)


def ventana(w=W, h=H, k=1.0):
    """El hueco del parabrisas: lo que quede fuera de su marco no se pinta."""
    x, y = malla(w, h)
    d, _, _ = tablero.caja(x / k, y / k, W / 2, H, W - 14 * E, 2 * H - 14 * E, 77 * E)
    return escalon(0.8, -0.8, d)


def cielo(paradas):
    """Un degradado de arriba abajo: [(altura de 0 a 1, color)…]"""
    y = (np.arange(H) + 0.5) / FUGA[1]
    c = np.stack([np.interp(y, [p for p, _ in paradas], [color(h)[k] for _, h in paradas]) for k in range(3)], -1)
    return np.repeat(c[:, None], W, 1).astype(np.float32)


def suma(c, cuanto, tono):
    c += np.asarray(cuanto, np.float32)[..., None] * np.asarray(color(tono) if isinstance(tono, str) else tono, np.float32)
    return c


def estrellas(c, semilla, cuantas, techo, fuerza=1.0):
    azar = np.random.default_rng(semilla)
    capa = np.zeros((H, W), np.float32)
    for _ in range(cuantas):
        x, y = azar.uniform(0, W), azar.uniform(0, techo) ** 1.0
        s = azar.choice([0.7, 0.9, 1.2, 1.7], p=[0.5, 0.3, 0.15, 0.05])
        n = 6
        x0, y0 = int(x), int(y)
        if not (n <= x0 < W - n and n <= y0 < H - n):
            continue
        yy, xx = np.mgrid[y0 - n:y0 + n, x0 - n:x0 + n]
        capa[y0 - n:y0 + n, x0 - n:x0 + n] += azar.uniform(0.25, 1.0) * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * s * s))
    y = (np.arange(H) / FUGA[1])[:, None]
    capa *= np.clip(1.15 - y, 0, 1) * fuerza
    return suma(c, capa, (0.86, 0.86, 1.0))


def cresta(semilla, alto, celda, octavas=5, caida=0.5, base=0.0):
    """El perfil de una sierra: cuánto sube sobre el horizonte en cada columna, en pixeles."""
    r = np.zeros(W, np.float32)
    azar, peso, total = np.random.default_rng(semilla), 1.0, 0.0
    for _ in range(octavas):
        n = int(W / celda) + 4
        puntos = azar.random(n)
        x = np.arange(W) / celda + 1
        i, f = x.astype(int), x % 1
        f = f * f * (3 - 2 * f)
        r += peso * (puntos[i] * (1 - f) + puntos[i + 1] * f)
        total += peso
        peso *= caida
        celda /= 2.1
    return (r / total - base) * alto


def silueta(c, perfil, tono, piso=None, bruma=None, alto_bruma=40):
    """Pinta una sierra con ese perfil; hacia abajo se pierde en la bruma."""
    y = np.arange(H, dtype=np.float32)[:, None]
    orilla = FUGA[1] + (piso or 0) - perfil[None, :]
    m = escalon(-1, 1, y - orilla)
    pinta = np.broadcast_to(color(tono), c.shape).copy()
    if bruma is not None:
        b = np.clip((y - (FUGA[1] + (piso or 0) - alto_bruma)) / alto_bruma, 0, 1) ** 1.6
        pinta = pinta * (1 - b)[..., None] + color(bruma) * b[..., None]
    c[:] = c * (1 - m)[..., None] + pinta * m[..., None]
    return m


def suelo():
    """Para cada punto bajo el horizonte: cuánto baja, qué tan a un lado está y qué tan lejos."""
    x, y = malla(W, H)
    baja = np.maximum(y - FUGA[1], 0.35)
    return baja, (x - FUGA[0]) / baja, 72 * E / baja, escalon(-0.6, 0.6, y - FUGA[1])


def textura(lado, lejos, fina, semilla, estira=1.0, celda=10):
    """Ruido acostado en el suelo, que a lo lejos se empareja."""
    n = 1024
    r = mat.ruido(n, celda, semilla, 4)
    u, v = (lado * lejos * fina * 14) % n, (lejos * fina * 60 * estira) % n
    t = cv2.remap(np.pad(r, ((0, 2), (0, 2)), mode="wrap"), u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR)
    return (t - 0.5) * np.clip(1.6 / lejos, 0, 1)


def raya(lado, donde, ancho, baja):
    """Una raya pintada a lo largo del camino. `ancho`, en lo que se abre el camino."""
    return escalon(ancho / 2 + 0.7 / baja, ancho / 2 - 0.7 / baja, np.abs(lado - donde)) * np.clip(ancho * baja / 1.2, 0, 1)


# ── Normal ───────────────────────────────────────────────────────────────────
def galaxia(c, cx, cy, largo, giro, achata=0.30, fuerza=1.0):
    x, y = malla(W, H)
    g = math.radians(giro)
    u, v = (x - cx) * math.cos(g) + (y - cy) * math.sin(g), (-(x - cx) * math.sin(g) + (y - cy) * math.cos(g)) / achata
    r, a = np.hypot(u, v) / largo, np.arctan2(v, u)
    brazos = 0.5 + 0.5 * np.cos(2 * (a - 3.6 * np.log(np.maximum(r, 0.02)) - 0.6))
    polvo = mat.ruido(W, 46, 61, 5, H)
    disco = np.exp(-(r / 0.42) ** 1.25)
    luz = disco * (0.34 + 0.66 * brazos ** 1.6) * (0.55 + 0.9 * polvo)
    banda = 1 - 0.50 * np.exp(-((v / largo - 0.18 - 0.05 * (polvo - 0.5)) / 0.055) ** 2) * np.exp(-(u / largo / 0.55) ** 2)
    suma(c, luz * banda * 0.62 * fuerza, (0.62, 0.60, 1.0))
    suma(c, np.exp(-(r / 0.17) ** 1.5) * 0.55 * fuerza, (1.0, 0.86, 0.74))
    suma(c, np.exp(-(r / 0.05) ** 1.6) * 0.75 * fuerza, (1.0, 0.95, 0.88))
    suma(c, np.exp(-(r / 0.95) ** 2) * 0.10 * fuerza, (0.55, 0.36, 1.0))


def normal():
    c = cielo([(0, "#070719"), (0.45, "#141237"), (0.80, "#33255F"), (1.0, "#6A4684"), (1.8, "#6A4684")])
    c *= (0.90 + 0.24 * mat.ruido(W, 420, 7, 4, H))[..., None]
    estrellas(c, 5, 900, FUGA[1])
    galaxia(c, 1245, 84, 330, -21)
    x, y = malla(W, H)
    suma(c, np.exp(-(((x - FUGA[0] - 60) / 520) ** 2 + ((y - FUGA[1]) / 34) ** 2)) * 0.36, "#FF9A6B")          # el pueblo, detrás de la sierra
    silueta(c, 14 + cresta(21, 62, 330), "#3A2B63", bruma="#6B4A84", alto_bruma=30)
    silueta(c, 6 + cresta(22, 50, 240), "#241B48", bruma="#46315F", alto_bruma=24)
    cerca = cresta(23, 60, 300) - 16 + 26 * np.exp(-((np.arange(W) - 1720) / 260) ** 2) + 18 * np.exp(-((np.arange(W) - 120) / 200) ** 2)
    silueta(c, np.maximum(cerca, 0), "#120E2A", bruma="#1D1638", alto_bruma=16)
    # Las luces del pueblo.
    azar = np.random.default_rng(12)
    for _ in range(64):
        px, py = FUGA[0] + azar.normal(120, 210), FUGA[1] - azar.uniform(0.5, 9) ** 1
        t = azar.uniform(0.7, 1.25)
        suma(c, np.exp(-((x - px) ** 2 + (y - py) ** 2) / (2 * t * t)) * azar.uniform(0.4, 1.0), azar.choice(["#FFD9A0", "#FFB56B", "#FFF1D6"]))
    baja, lado, lejos, m = suelo()
    izq, _, der = CAMINOS["normal"]
    faro = np.exp(-((lado - 0.35) / 3.4) ** 2) * np.clip(baja / 60, 0, 1) ** 1.1           # hasta donde alumbran los faros
    campo = np.array([0.050, 0.046, 0.105]) * (1 + 1.5 * textura(lado, lejos, 1.0, 3))[..., None] + (faro * 0.16 * (1 + 2.2 * textura(lado, lejos, 2.0, 4)))[..., None] * np.array([0.72, 0.74, 0.62])
    huella = np.exp(-((np.abs(lado - 0.30) - 1.15) / 0.42) ** 2)          # por donde pasan las llantas va más oscuro
    asfalto = np.array([0.088, 0.084, 0.135]) * (1 + 1.1 * textura(lado, lejos, 9.0, 8, 0.10, 4))[..., None]
    asfalto = asfalto + (faro * 0.27 * (1 - 0.22 * huella) * (1 + 1.3 * textura(lado, lejos, 9.0, 9, 0.10, 4)))[..., None] * np.array([0.86, 0.82, 0.74])
    camino = escalon(izq - 0.8 / baja, izq + 0.8 / baja, lado) * escalon(der + 0.8 / baja, der - 0.8 / baja, lado)
    s = campo * (1 - camino)[..., None] + asfalto * camino[..., None]
    for donde in (izq + 0.30, der - 0.22):
        s += (raya(lado, donde, 0.13, baja) * (0.30 + 0.85 * faro))[..., None] * np.array([0.95, 0.92, 0.84])
    bruma = np.exp(-baja / 13)[..., None]
    s = s * (1 - bruma) + np.array([0.135, 0.095, 0.205]) * bruma
    return c * (1 - m)[..., None] + s * m[..., None]


# ── Eco ──────────────────────────────────────────────────────────────────────
ASPAS = ((655, 45, 25), (726, 55, 19), (606, 61, 14), (112, 57, 18))      # dónde va el centro de cada aerogenerador y qué largo tiene su aspa


def eco():
    c = cielo([(0, "#2C6E86"), (0.38, "#6FAFB0"), (0.72, "#CFE0B4"), (1.0, "#FFE3A3"), (1.8, "#FFE3A3")])
    x, y = malla(W, H)
    sx, sy = 960, FUGA[1] - 34
    d = np.hypot(x - sx, (y - sy) * 1.0)
    calor = np.clip(np.exp(-(d / 330) ** 1.25) * 0.80, 0, 1)[..., None]
    c[:] = c * (1 - calor) + color("#FFDD98") * calor
    suma(c, np.exp(-(d / 80) ** 1.4) * 0.16, "#FFF0C8")
    nubes = mat.ruido(W, 420, 33, 5, H, 46)
    velo = np.clip((nubes - 0.52) / 0.22, 0, 1) * np.clip(1 - np.abs(y - 0.42 * FUGA[1]) / (0.44 * FUGA[1]), 0, 1)
    c[:] = c * (1 - 0.55 * velo)[..., None] + np.array([1.0, 0.93, 0.80]) * (0.55 * velo)[..., None]
    suma(c, escalon(22, 20, d) * 0.9, "#FFF6DA")
    silueta(c, 20 + cresta(41, 40, 520, 3), "#86B39A", bruma="#E8DFA8", alto_bruma=44)
    postes = ""
    for px, py, aspa in ASPAS:
        px, py = px * E, py * E
        pie = FUGA[1] - 2
        postes += f'<path d="M{px - 1.300} {py} L{px + 1.300} {py} L{px + 2.600 * aspa / 19:.1f} {pie} L{px - 2.600 * aspa / 19:.1f} {pie} Z" fill="url(#torre)"/>'
    capa = svg(W, H, postes, '<linearGradient id="torre" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFFDF2"/><stop offset="1" stop-color="#9FB9B4"/></linearGradient>')
    c = encima(np.dstack([c, np.ones((H, W))]).astype(np.float32), capa)[..., :3].copy()
    silueta(c, 8 + cresta(42, 44, 430, 3), "#5E9A6E", bruma="#B9CF8E", alto_bruma=36)
    lomas = 2 + cresta(43, 40, 380, 3) + 34 * np.exp(-((np.arange(W) - 1690) / 330) ** 2)
    arboles(c, lomas, 44, "#2F6B49")
    silueta(c, lomas, "#3E7D4F", bruma="#8DB568", alto_bruma=30)
    baja, lado, lejos, m = suelo()
    izq, _, der = CAMINOS["eco"]
    sol = 0.5 + 0.5 * np.exp(-((lado - (sx - FUGA[0]) / 60) / 7) ** 2)
    pasto = np.array([0.225, 0.430, 0.190]) * (0.80 + 0.40 * sol + 1.5 * textura(lado, lejos, 1.6, 13, 0.6) + 0.8 * textura(lado, lejos, 5.0, 14, 0.5))[..., None]
    surcos = 0.5 + 0.5 * np.cos(lado * 5.2)                                # hileras sembradas que se van al horizonte
    pasto *= (0.88 + 0.20 * surcos * np.clip(baja / 30, 0, 1))[..., None]
    huella = np.exp(-((np.abs(lado - 0.30) - 1.15) / 0.42) ** 2)
    asfalto = np.array([0.420, 0.410, 0.388]) * ((0.97 - 0.10 * huella) * (1 + 0.55 * textura(lado, lejos, 9.0, 15, 0.10, 4)))[..., None]
    camino = escalon(izq - 0.8 / baja, izq + 0.8 / baja, lado) * escalon(der + 0.8 / baja, der - 0.8 / baja, lado)
    s = pasto * (1 - camino)[..., None] + asfalto * camino[..., None]
    azar = np.random.default_rng(16)
    for _ in range(420):                                                   # flores en las orillas
        b = azar.uniform(9, 74) * 1.0
        u = azar.choice([azar.uniform(der + 0.15, der + 5), azar.uniform(izq - 9, izq - 0.1)])
        px, py, t = FUGA[0] + u * b, FUGA[1] + b, 0.5 + b * 0.022
        if 2 < px < W - 2:
            suma_punto(s, px, py, t, azar.choice(["#FFF7E6", "#FFD84D", "#E9B6FF"]), 0.95)
    for donde in (izq + 0.30, der - 0.22):
        s += (raya(lado, donde, 0.13, baja) * 0.52)[..., None] * np.array([1.0, 0.97, 0.90])
    bruma = np.exp(-baja / 15)[..., None]
    s = s * (1 - bruma) + np.array([0.80, 0.83, 0.58]) * bruma
    return (c * (1 - m)[..., None] + s * m[..., None]) * 0.94


def suma_punto(c, px, py, t, tono, fuerza):
    n = int(3 * t) + 2
    x0, y0 = int(px), int(py)
    if not (n <= x0 < W - n and n <= y0 < H - n):
        return
    yy, xx = np.mgrid[y0 - n:y0 + n, x0 - n:x0 + n]
    g = (fuerza * np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / (2 * t * t)))[..., None]
    zona = c[y0 - n:y0 + n, x0 - n:x0 + n]
    zona[:] = zona * (1 - np.clip(g, 0, 1)) + color(tono) * np.clip(g, 0, 1)


def arboles(c, perfil, semilla, tono):
    """Copas redondas en lo alto de la loma."""
    azar = np.random.default_rng(semilla)
    forma = np.zeros((H, W), np.uint8)
    x = 0.0
    while x < W:
        x += azar.exponential(26) if azar.random() > 0.12 else azar.uniform(90, 260)
        if x >= W - 1:
            break
        r = azar.uniform(3.0, 8.0)
        yb = FUGA[1] - perfil[int(x)]
        for _ in range(4):
            cv2.circle(forma, (int((x + azar.normal(0, r * 0.45)) * 16), int((yb - r * azar.uniform(0.4, 1.4)) * 16)), int(r * azar.uniform(0.55, 0.9) * 16), 255, -1, cv2.LINE_AA, 4)
    m = forma.astype(np.float32) / 255
    c[:] = c * (1 - m)[..., None] + color(tono) * m[..., None]


# ── IA ───────────────────────────────────────────────────────────────────────
def ia():
    c = cielo([(0, "#07061A"), (0.5, "#130E38"), (0.85, "#2A1A66"), (1.0, "#4A2F97"), (1.8, "#4A2F97")])
    c *= (0.88 + 0.28 * mat.ruido(W, 380, 17, 4, H))[..., None]
    estrellas(c, 15, 420, FUGA[1], 0.7)
    x, y = malla(W, H)
    suma(c, np.exp(-(((x - FUGA[0]) / 620) ** 2 + ((y - FUGA[1]) / 40) ** 2)) * 0.34, "#8F6BFF")
    red(c)
    # La sierra: una curva detrás de otra, y cada una tapa a las de atrás.
    n = 1024
    mapa = mat.ruido(n, 150, 91, 5)
    for k in range(52):
        t = k / 51
        baja = 0.5 + 176 * t ** 2.3
        piso = FUGA[1] + baja
        ancho = np.arange(W, dtype=np.float32)
        lado = (ancho - FUGA[0]) / (W * (0.22 + 0.62 * t))
        u = (lado * 330 + 400) % n
        v = (k * 21) % n
        alto = mapa[int(v), u.astype(int)] * (1 - u % 1) + mapa[int(v), (u.astype(int) + 1) % n] * (u % 1)
        valle = 1 - np.exp(-(np.maximum(np.abs(lado * 1.0 + 0.02) - 0.13, 0) / 0.26) ** 1.6)
        cima = np.clip(alto - 0.34, 0, 1) ** 1.35 * (118 + 40 * t) * valle
        curva = piso - cima
        yy = np.arange(H, dtype=np.float32)[:, None]
        tapa = escalon(-0.6, 0.6, yy - curva[None, :])
        c *= (1 - 0.965 * tapa * np.exp(-np.maximum(yy - curva[None, :], 0) / 60))[..., None]
        c += (tapa * np.exp(-np.maximum(yy - curva[None, :], 0) / 26) * 0.030)[..., None] * np.array([0.6, 0.45, 1.4], np.float32)
        d = np.abs(yy - curva[None, :])
        grueso = 0.75 + 0.75 * t
        pend = np.hypot(1, np.gradient(curva))[None, :]
        linea = np.exp(-(d / pend / grueso) ** 2)
        tibio = np.clip(cima / 62, 0, 1)[None, :, None]
        tono = color("#7A55F0") * (1 - tibio) + color("#7DF0FF") * tibio
        fuerza = (0.28 + 0.62 * t) * (0.30 + 0.70 * np.clip(cima / 34, 0, 1))[None, :]
        c += (linea * fuerza)[..., None] * tono + (np.exp(-(d / pend / (grueso * 4.5)) ** 2) * fuerza * 0.20)[..., None] * tono
    baja, lado, lejos, m = suelo()
    izq, _, der = CAMINOS["ia"]
    camino = escalon(izq - 0.8 / baja, izq + 0.8 / baja, lado) * escalon(der + 0.8 / baja, der - 0.8 / baja, lado) * m
    vidrio = np.array([0.050, 0.036, 0.115]) + (np.exp(-baja / 34) * 0.42)[..., None] * np.array([0.44, 0.30, 0.95])
    c = c * (1 - camino)[..., None] + vidrio * camino[..., None]
    for donde in (izq, der):
        d = np.abs(lado - donde) * baja
        c += ((np.exp(-(d / 1.5) ** 2) * 0.95 + np.exp(-(d / 8) ** 2) * 0.28) * m)[..., None] * color("#B79DFF")
    return c


def red(c):
    """El cielo: estrellas unidas entre sí."""
    azar = np.random.default_rng(204)
    puntos = []
    for _ in range(4000):
        p = np.array([azar.uniform(20, W - 20), azar.uniform(18, FUGA[1] - 74)])
        if all(np.hypot(*(p - q)) > 74 for q in puntos):
            puntos.append(p)
        if len(puntos) > 62:
            break
    lineas = Image.new("L", (W * 2, H * 2), 0)
    d = ImageDraw.Draw(lineas)
    hechas = set()
    for i, p in enumerate(puntos):
        cerca = sorted(range(len(puntos)), key=lambda j: np.hypot(*(puntos[j] - p)))[1:4]
        for j in cerca:
            if (min(i, j), max(i, j)) in hechas or np.hypot(*(puntos[j] - p)) > 190:
                continue
            hechas.add((min(i, j), max(i, j)))
            q = puntos[j]
            d.line((p[0] * 2, p[1] * 2, q[0] * 2, q[1] * 2), fill=int(azar.uniform(90, 190)), width=2)
    trazo = np.asarray(lineas.resize((W, H), Image.LANCZOS), np.float32) / 255
    baja = np.clip(1.25 - (np.arange(H) / FUGA[1])[:, None], 0.2, 1)
    suma(c, trazo * 0.36 * baja, "#9C86FF")
    for p in puntos:
        t = azar.choice([1.3, 1.9, 2.7], p=[0.55, 0.33, 0.12])
        x0, y0, n = int(p[0]), int(p[1]), 22
        if not (n <= x0 < W - n and n <= y0 < H - n):
            continue
        yy, xx = np.mgrid[y0 - n:y0 + n, x0 - n:x0 + n]
        r2 = (xx - p[0]) ** 2 + (yy - p[1]) ** 2
        c[y0 - n:y0 + n, x0 - n:x0 + n] += (np.exp(-r2 / (2 * t * t)) * 0.95 + np.exp(-r2 / (2 * (t * 3.6) ** 2)) * 0.20)[..., None] * color("#DCD2FF" if t < 2.5 else "#A6F3FF")


# ── Juegos ───────────────────────────────────────────────────────────────────
PIX = 6                                                   # cada pixel de la máquina mide seis de la imagen (tres de la pantalla)
PALETA = ["#0B0720", "#1C0F42", "#3A1766", "#6A1F86", "#A52A8E", "#E2437F", "#FF7A5C", "#FFB04A", "#FFE27A", "#120A2E", "#24124F", "#3FE0E8", "#FFFFFF", "#2A2144", "#0D3B3A", "#F0425E"]
CUADROS = 8


def juegos():
    """En chico y con su paleta; QML lo agranda sin suavizar. El suelo va aparte, en ocho cuadros."""
    w, h = 320, 57
    fx, fy = FUGA[0] / PIX, round(FUGA[1] / PIX)
    p = [np.array([int(x[i:i + 2], 16) for i in (1, 3, 5)], np.uint8) for x in PALETA]
    im = np.zeros((h, w), np.uint8)
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32
    y, x = np.mgrid[0:h, 0:w]
    # El cielo, con su tramado.
    t = np.clip(y / fy, 0, 0.999) ** 0.92 * 7
    im[:] = np.minimum(t.astype(int) + ((t % 1) > bayer[y % 4, x % 4]), 7)
    azar = np.random.default_rng(8)
    for _ in range(70):
        sx, sy = azar.integers(0, w), azar.integers(0, 15)
        im[sy, sx] = 12 if azar.random() > 0.6 else 4
    # El sol, con sus rendijas.
    cx, cy, R = 190, fy - 7, 20
    sol = (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 < R * R
    rendija = np.isin(y - (cy - 6), [0, 4, 5, 8, 9, 12, 13])
    im[sol] = np.where(y[sol] < cy - 9, 8, np.where(y[sol] < cy + 1, 7, 6))
    im[sol & rendija & (y >= cy - 6)] = np.where(y[sol & rendija & (y >= cy - 6)] < cy + 2, 4, 5)
    # La ciudad: dos hileras de edificios con ventanas.
    for semilla, alto, tono, luces in ((3, 13, 3, None), (4, 11, 9, (11, 8, 5))):
        azar = np.random.default_rng(semilla)
        px = -3
        while px < w:
            ancho = int(azar.integers(5, 13))
            sube = int(azar.integers(3, alto + 1))
            if 150 < px + ancho / 2 < 232:
                sube = min(sube, 5 if luces else 4)
            y0 = fy - sube
            im[y0:fy, max(px, 0):max(px + ancho, 0)] = tono
            if azar.random() > 0.65 and luces:
                im[max(0, y0 - 3):y0, min(max(px + ancho // 2, 0), w - 1)] = tono
            if luces:
                for vy in range(y0 + 1, fy - 1, 2):
                    for vx in range(px + 1, px + ancho - 1, 2):
                        if 0 <= vx < w and azar.random() > 0.62:
                            im[vy, vx] = azar.choice(luces)
            px += ancho + int(azar.integers(0, 3))
    im[fy:] = 9
    im[ventana(w, h, 1 / PIX) < 0.5] = 16
    con_paleta(im, p, "camino-juegos")
    # El suelo: pasto a rayas, orillas rojas y blancas y la raya de en medio, que avanzan de cuadro en cuadro.
    alto = h - fy
    hoja = np.zeros((alto * CUADROS, w), np.uint8)
    yy, xx = np.mgrid[0:alto, 0:w]
    baja = yy + 0.6
    lejos = 26.0 / baja
    lado = (xx + 0.5 - fx) / baja
    for k in range(CUADROS):
        fase = (lejos + k / CUADROS * 2) % 2                     # una vuelta: una raya clara y una oscura
        clara = fase < 1
        s = np.where(clara, 10, 9)
        ancho = 3.6
        orilla = (np.abs(lado) >= ancho) & (np.abs(lado) < ancho * 1.16)
        s = np.where(np.abs(lado) < ancho, 13, s)
        s = np.where(orilla, np.where(clara, 12, 15), s)
        s = np.where((np.abs(lado) < 0.085) & clara & (baja > 1.2), 12, s)
        s = np.where((np.abs(np.abs(lado) - ancho * 0.90) < 0.05) & (baja > 3), 12, s)
        s = np.where((yy == 0), 5, s)
        s = np.where(ventana(w, h, 1 / PIX)[fy:] < 0.5, 16, s)
        hoja[k * alto:(k + 1) * alto] = s
    con_paleta(hoja, p, "camino-juegos-suelo")
    palmera(p)
    for n in ("camino-juegos", "camino-juegos-suelo", "palmera"):
        print(f"modos/{n}.png {Image.open(SUYAS / (n + '.png')).size} {(SUYAS / (n + '.png')).stat().st_size} B")


def con_paleta(indices, p, nombre):
    im = Image.fromarray(indices.astype(np.uint8), "P")
    im.putpalette(np.concatenate([*p, np.zeros(3, np.uint8)]).tobytes())
    im.save(SUYAS / f"{nombre}.png", optimize=True, transparency=16)


def palmera(p):
    """La palmera de la orilla, de 28 × 40 pixeles; viene hacia ti cada vez más grande."""
    dibujo = """
............................
.........aaa....aaaa........
.......aabbbaa.abbbbaa......
......abbbbbbbabbbbbbba.....
.....abbaaabbbbbbaaaabba....
....aba..aabbbbbbbaa..aba...
....a..aabbbbbbbbbbbaa..a...
......abbbabbbbbbabbbba.....
.....abba.abbaabba.abbba....
....aba..abba.cabba..abba...
....ba...aba..cd.aba..aba...
....a...aba...cd..aba..ba...
........ba...ccd..aba...a...
........a....cd....ab.......
.............cd.....a.......
.............cd.............
............ccd.............
............cd..............
............cd..............
............cd..............
...........ccd..............
...........cd...............
...........cd...............
...........cd...............
...........cd...............
..........ccd...............
..........cd................
..........cd................
..........cd................
..........cd................
..........cd................
.........ccd................
.........cd.................
.........cd.................
.........cd.................
.........cd.................
.........ccd................
........cccdd...............
........ccccdd..............
......aaccccddaa............"""
    tonos = {"a": p[14], "b": np.array([0x1E, 0x6B, 0x5C], np.uint8), "c": p[2], "d": p[5]}
    filas = dibujo.strip("\n").split("\n")
    im = np.zeros((len(filas), 28, 4), np.uint8)
    for j, fila in enumerate(filas):
        for i, s in enumerate(fila[:28]):
            if s in tonos:
                im[j, i] = [*tonos[s], 255]
    Image.fromarray(im).save(SUYAS / "palmera.png", optimize=True)


# ── Estudio ──────────────────────────────────────────────────────────────────
def estudio():
    c = cielo([(0, "#1A0D26"), (0.35, "#4A1C40"), (0.65, "#A33E41"), (0.88, "#F08A48"), (1.0, "#FFC777"), (1.8, "#FFC777")])
    x, y = malla(W, H)
    nubes = mat.ruido(W, 360, 53, 5, H, 30)
    velo = np.clip((nubes - 0.50) / 0.24, 0, 1) * np.clip(1.1 - np.abs(y - 0.40 * FUGA[1]) / (0.5 * FUGA[1]), 0, 1)
    c = c * (1 - 0.48 * velo)[..., None] + (np.array([0.96, 0.52, 0.40]) * (0.30 + 0.9 * (y / FUGA[1]))[..., None]) * (0.48 * velo)[..., None]
    estrellas(c, 25, 260, FUGA[1] * 0.45, 0.6)
    suma(c, np.exp(-(((x - FUGA[0]) / 560) ** 2 + ((y - FUGA[1]) / 46) ** 2)) * 0.30, "#FFD28A")
    ecualizador(c)
    baja, lado, lejos, m = suelo()
    izq, _, der = CAMINOS["estudio"]
    # A los lados, espuma acústica: hileras de cuñas.
    ax, az = lado * lejos * 0.42, lejos * 1.05
    volteada = (np.floor(az) + np.floor(ax)) % 2 == 0
    cuna = np.where(volteada, az % 1, ax % 1) * 3 % 1
    cerca = np.clip(2.6 / lejos, 0, 1) ** 1.5
    relieve = np.where(cuna < 0.42, 1.55 - 1.4 * cuna, 0.42 + 0.35 * cuna) * cerca + 0.80 * (1 - cerca)
    espuma = relieve[..., None] * np.array([0.170, 0.098, 0.138]) + (np.exp(-baja / 24) * 0.30)[..., None] * np.array([0.9, 0.42, 0.26])
    # El diapasón: palo de rosa con la veta a lo largo.
    veta = mat.ruido(2048, 26, 71, 4)
    u, v = ((lado + 4) * 230) % 2047, (lejos * 60) % 2047
    fibra = cv2.remap(veta, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR)
    palo = np.array([0.225, 0.118, 0.082]) * (0.62 + 0.85 * fibra)[..., None] * (1.10 - 0.05 * np.abs(lado) ** 1.3)[..., None]
    palo += (np.exp(-baja / 26) * 0.42 * np.exp(-(lado / 2.4) ** 2))[..., None] * np.array([1.0, 0.60, 0.32])
    camino = escalon(izq - 0.8 / baja, izq + 0.8 / baja, lado) * escalon(der + 0.8 / baja, der - 0.8 / baja, lado)
    s = espuma * (1 - camino)[..., None] + palo * camino[..., None]
    for donde in (izq + 0.05, der - 0.05):                                   # el filete marfil de la orilla
        s = s * (1 - raya(lado, donde, 0.14, baja))[..., None] + np.array([0.93, 0.84, 0.66]) * (raya(lado, donde, 0.14, baja) * 0.92)[..., None]
    bruma = np.exp(-baja / 11)[..., None] * 0.8
    s = s * (1 - bruma) + np.array([0.86, 0.46, 0.28]) * bruma
    return c * (1 - m)[..., None] + s * m[..., None]


def cuerdas():
    """Las seis cuerdas, que van encima de los trastes: por eso son otra imagen."""
    baja, lado, lejos, m = suelo()
    total = np.zeros((H, W, 4), np.float32)
    for i in range(6):
        donde = -2.42 + 4.84 * i / 5
        grueso = 0.115 - 0.013 * i
        ancho = np.maximum(grueso * baja, 0.9)
        d = (lado - donde) * baja
        sombra = np.exp(-((d - 0.10 * baja * 0.5 - 0.6) / (ancho * 0.8)) ** 2) * 0.60
        cuerpo = escalon(ancho / 2 + 0.55, ancho / 2 - 0.55, np.abs(d))
        t = np.clip(d / (ancho / 2), -1, 1)
        luz = 0.34 + 0.66 * np.exp(-((t + 0.25) / 0.42) ** 2)
        if i < 3:                                                              # las tres graves van entorchadas
            luz = luz * (0.86 + 0.14 * np.cos(lejos * 900) * np.clip(baja / 40, 0, 1))
        tono = np.array([0.98, 0.82, 0.58]) if i < 3 else np.array([0.94, 0.93, 0.98])
        encima(total, np.dstack([np.zeros((H, W, 3)), sombra * m]).astype(np.float32))
        encima(total, np.dstack([np.clip(luz[..., None] * tono, 0, 1), cuerpo * m * np.clip(baja / 5, 0, 1)]).astype(np.float32))
    guardar(np.clip(total[FUGA[1]:], 0, 1), "camino-estudio-cuerdas")


def ecualizador(c):
    """La ciudad: torres de luces apiladas, como las barras de un ecualizador a media canción."""
    azar = np.random.default_rng(93)
    ancho, hueco, alto, entre = 34, 12, 6, 3
    x = np.arange(W, dtype=np.float32)
    for i in range(int(W / (ancho + hueco)) + 2):
        x0 = i * (ancho + hueco) - 8
        lejos = abs(x0 + ancho / 2 - FUGA[0]) / 1000
        onda = 0.50 + 0.30 * math.sin(i * 0.55 + 1.2) + 0.24 * math.sin(i * 1.37 + 0.4) + azar.uniform(-0.16, 0.16)
        niveles = int(np.clip(round((2.2 + 12.5 * min(lejos, 1.0) ** 0.8) * np.clip(onda, 0.12, 1.1) + 1), 1, 14))
        a0, a1 = max(x0, 0), min(x0 + ancho, W)
        if a1 - a0 < 3:
            continue
        # El edificio, a oscuras, y su punto más alto: la luz que se queda arriba un momento.
        techo = FUGA[1] - (niveles + 2) * (alto + entre)
        c[techo:FUGA[1], a0:a1] = c[techo:FUGA[1], a0:a1] * 0.10 + np.array([0.060, 0.022, 0.052])
        for k in [*range(niveles), niveles + 1]:
            y1 = FUGA[1] - 3 - k * (alto + entre)
            y0 = y1 - alto
            tono = color("#FF4B36") if k >= 11 else color("#FFE07A") if k >= 8 else color("#FFA23F")
            c[y0:y1, a0 + 2:a1 - 2] = tono * (0.96 if k == niveles + 1 else 0.84)
            c[y0:y0 + 1, a0 + 2:a1 - 2] = np.clip(tono + 0.16, 0, 1)
            for v in range(x0 + 9, x0 + ancho - 4, 8):                              # cada luz son varias ventanas
                if 0 <= v < W - 2:
                    c[y0:y1, v:v + 2] *= 0.42
        # El resplandor que deja en el aire.
        cx = x0 + ancho / 2
        zona = slice(max(0, techo - 40), FUGA[1])
        yy = np.arange(zona.start, zona.stop)[:, None]
        c[zona] += (np.exp(-((x[None, :] - cx) / 30) ** 2) * np.exp(-(np.maximum(techo + 30 - yy, 0) / 26) ** 2) * 0.050)[..., None] * np.array([1.0, 0.55, 0.25])


def lo_que_pasa():
    """Lo que QML mueve por el camino: el poste de la orilla, la luz de IA y las aspas."""
    w, h = 12 * E, 52 * E
    x, y = malla(w, h)
    v = y / h
    t = np.clip((x - w / 2) / (w * 0.36), -1, 1)
    luz = (0.55 + 0.45 * np.sqrt(np.clip(1 - t * t, 0, 1))) * (1.0 - 0.35 * v) * (0.86 + 0.14 * (t < 0.2))
    c = luz[..., None] * np.array([0.93, 0.92, 0.95])
    franja = escalon(0.20, 0.215, v) * escalon(0.375, 0.36, v)
    c = c * (1 - franja)[..., None] + (franja * (0.75 + 0.35 * np.sqrt(np.clip(1 - t * t, 0, 1))))[..., None] * np.array([1.0, 0.30, 0.20])
    alfa = escalon(0.36 * w + 0.6, 0.36 * w - 0.6, np.abs(x - w / 2)) * escalon(0.02, 0.05, v + 0.03 * t * t)
    guardar(np.clip(np.dstack([c, alfa * (1 - 0.6 * np.clip((v - 0.8) / 0.2, 0, 1))]), 0, 1), "poste")
    n = 40 * E
    x, y = malla(n, n, -n / 2, -n / 2)
    r = np.hypot(x, y)
    luz = np.exp(-(r / 5.2) ** 2) + 0.55 * np.exp(-(r / 13) ** 1.6)
    guardar(np.clip(np.dstack([color("#CFE9FF") * np.exp(-(r / 9) ** 2)[..., None] + color("#A98BFF") * (1 - np.exp(-(r / 9) ** 2))[..., None], luz * escalon(n / 2, n / 3, r)]), 0, 1), "luz-del-camino")
    n = 64 * E
    aspa = "M-1.600 -2 C-4.400 -12 -3.200 -30 -.7 -61 L.8 -61 C1.200 -34 1.500 -14 1.600 -2 Z"
    aspas = "".join(f'<path d="{aspa}" transform="translate({n / 2} {n / 2}) rotate({120 * i})" fill="url(#a)"/>' for i in range(3))
    guardar(svg(n, n, aspas + f'<circle cx="{n / 2}" cy="{n / 2}" r="4.200" fill="#F6FBF4" stroke="#9FB9B4" stroke-width="1"/>', '<linearGradient id="a" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#B9CEC8"/></linearGradient>'), "aspas")


def main():
    pinta = {"normal": normal, "eco": eco, "ia": ia, "estudio": estudio}
    for modo in sys.argv[1:] or [*MODOS, "pasa"]:
        if modo == "pasa":
            lo_que_pasa()
            continue
        if modo == "juegos":
            juegos()
            continue
        c = np.clip(pinta[modo](), 0, 1)
        c = np.dstack([c + (np.random.default_rng(2).random((H, W, 1)) - 0.5) / 255 * 1.2, ventana()])      # sin franjas en los degradados
        ruta = SUYAS / f"camino-{modo}.webp"
        Image.fromarray(np.clip(c * 255 + 0.5, 0, 255).astype(np.uint8)).save(ruta, quality=90, method=6)
        print(f"modos/{ruta.name} {(W, H)} {ruta.stat().st_size // 1024} kB")
        if modo == "estudio":
            cuerdas()


if __name__ == "__main__":
    main()
