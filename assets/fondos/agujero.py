#!/usr/bin/env python3
"""Las tablas del agujero negro vivo: por dónde pasa cada rayo de luz y de qué está hecho el gas de su disco.

    agujero.py DESTINO      →  rayos.png, gas.webp y niebla.webp

La luz que pasa cerca se dobla. Como el agujero es redondo, el camino solo depende de qué tan lejos del centro
apunta el rayo: se calcula una vez (la órbita de un fotón, u″ = −u + 3u²/2, en radios del agujero) y el sombreador
nada más busca en la tabla en qué lugar del disco pega. Es el mismo agujero de assets/agujero/fondo.c.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math
import sys
from pathlib import Path

import cv2
import numpy as np

LEJOS, CRITICO, TOPE = 30.0, None, 40.0      # desde dónde se ve; a partir de aquí cae; hasta dónde llega la tabla
COLUMNAS, FILAS, VUELTAS = 512, 512, 3 * math.pi
DENTRO, ORILLA = 2.6, 13.0


def critico():
    """El tino justo para quedarse dando vueltas: b = 3√3/2, visto desde donde estamos."""
    b = 1.5 * math.sqrt(3)
    return LEJOS * math.tan(math.asin(b / LEJOS))


def caminos(s, pasos=12000, hasta=4 * math.pi):
    """u = 1/r a lo largo del ángulo, y en qué ángulo se escapa."""
    h = hasta / pasos
    u, v = np.full_like(s, 1 / LEJOS), 1 / s
    escapa, vivo = np.full_like(s, hasta), np.ones(len(s), bool)
    todo = np.zeros((pasos + 1, len(s)), np.float64)
    todo[0] = u
    f = lambda u: -u + 1.5 * u * u  # noqa: E731
    for i in range(1, pasos + 1):
        k1u, k1v = v, f(u)
        k2u, k2v = v + h / 2 * k1v, f(u + h / 2 * k1u)
        k3u, k3v = v + h / 2 * k2v, f(u + h / 2 * k2u)
        k4u, k4v = v + h * k3v, f(u + h * k3u)
        nu, nv = u + h / 6 * (k1u + 2 * k2u + 2 * k3u + k4u), v + h / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
        sale = vivo & (nu <= 0)
        escapa[sale] = (i - 1 + u[sale] / (u[sale] - nu[sale])) * h
        vivo &= ~sale & (nu < 1)
        u, v = np.where(vivo, nu, np.where(nu >= 1, 1.0, np.where(u >= 1, 1.0, 0.0))), np.where(vivo, nv, 0)
        u = np.where(sale, 0.0, u)
        todo[i] = u
    return todo, escapa, h


def tabla(destino):
    sc = critico()
    w = (np.arange(COLUMNAS) + 0.5) / COLUMNAS * 2 - 1
    s = np.where(w < 0, sc * (1 - np.abs(w) ** 3), sc + (TOPE - sc) * np.abs(w) ** 3)
    todo, escapa, h = caminos(np.maximum(s, 1e-3))
    foto = np.zeros((FILAS + 2, COLUMNAS, 4), np.uint8)
    for j in range(FILAS):
        x = (j + 0.5) / FILAS * VUELTAS / h
        i = int(x)
        u = todo[i] * (1 - (x - i)) + todo[i + 1] * (x - i)
        n = np.round(np.clip(u, 0, 1) * 65535).astype(int)
        foto[j, :, 0], foto[j, :, 1], foto[j, :, 2], foto[j, :, 3] = n >> 8, n & 255, 0, 255
    n = np.round(np.clip(escapa / (4 * math.pi), 0, 1) * 65535).astype(int)
    foto[FILAS:, :, 0], foto[FILAS:, :, 1], foto[FILAS:, :, 3] = n >> 8, n & 255, 255
    cv2.imwrite(str(destino / "rayos.png"), foto[:, :, [2, 1, 0, 3]], [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print("critico", sc)


# ── El gas ───────────────────────────────────────────────────────────────────

def azar(x, y, s):
    h = (x.astype(np.uint32) * np.uint32(374761393) + y.astype(np.uint32) * np.uint32(668265263) + np.uint32(s * 2246822519 & 0xffffffff))
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
    h ^= h >> np.uint32(16)
    return (h & np.uint32(0xffffff)).astype(np.float32) / 16777216


def ruido(x, y, n, s):
    """Da la vuelta en x cada n celdas."""
    fx, fy = np.floor(x), np.floor(y)
    u, v = x - fx, y - fy
    ix, iy = fx.astype(np.int64) % n, fy.astype(np.int64)
    jx = (ix + 1) % n
    u, v = (q * q * q * (q * (q * 6 - 15) + 10) for q in (u, v))
    a, b, c, d = azar(ix, iy, s), azar(jx, iy, s), azar(ix, iy + 1, s), azar(jx, iy + 1, s)
    return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v


def gas(destino, ancho=1024, alto=1024, orilla=16, fino=4):
    """De lado a lado, una vuelta; de arriba abajo, de adentro hacia afuera. En los lados sobra un poco, para que no haya costura."""
    a = ((np.arange(ancho + 2 * orilla) + 0.5 - orilla) / ancho).astype(np.float32)
    lr = ((np.arange(alto * fino) + 0.5) / (alto * fino) * math.log(ORILLA / DENTRO)).astype(np.float32)
    a, lr = np.meshgrid(a, lr)
    n, peso, p = np.zeros_like(a), 0.0, 1.0
    for i in range(8):
        na, nr = int(3 * 1.75 ** i), 5.5 * 2.05 ** i
        f = ruido((a + i * 0.137) * na, lr * nr, na, i + 1)
        n += (1 - np.abs(2 * f - 1) if i > 2 else f) * p
        peso += p
        p *= 0.66
    huecos = ruido(a * 5, lr * 9, 5, 31) * 0.6 + ruido(a * 11, lr * 24, 11, 32) * 0.4
    nudos = ruido(a * 37, lr * 60, 37, 41)
    foto = cv2.resize(np.dstack([n / peso, huecos, nudos]), (ancho + 2 * orilla, alto), interpolation=cv2.INTER_AREA)
    foto[:, :, 0] = (foto[:, :, 0] - 0.2) / 0.7
    cv2.imwrite(str(destino / "gas.webp"), (np.clip(foto, 0, 1)[:, :, ::-1] * 255).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])


def niebla(destino, lado=384, abarca=16.0, altura=0.18):
    """El resplandor de lo que flota junto al disco, visto desde aquí: se suma a lo largo de cada rayo."""
    g = ((np.arange(lado) + 0.5) / lado * 2 - 1) * abarca
    sx, sy = np.meshgrid(g, -g)
    c, s = math.cos(altura), math.sin(altura)
    ade, der, arr = np.array([0, -s, c]), np.array([1.0, 0, 0]), np.array([0, c, s])
    p = np.broadcast_to(-ade * LEJOS, sx.shape + (3,)).copy()
    d = ade * LEJOS + der * sx[..., None] + arr * sy[..., None]
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    h2 = (np.cross(p, d) ** 2).sum(-1, keepdims=True)
    suma, vivo = np.zeros_like(sx), np.ones(sx.shape, bool)
    suave = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))  # noqa: E731
    for _ in range(420):
        r = np.linalg.norm(p, axis=-1, keepdims=True)
        dl = 0.09 * np.maximum(r - 0.78, 0.16)
        acel = -1.5 * h2 * p / r ** 5
        d = d + acel * dl * vivo[..., None]
        p = p + d * dl * vivo[..., None]
        plano = np.hypot(p[..., 0], p[..., 2])
        suma += vivo * dl[..., 0] * np.exp(-np.abs(p[..., 1]) * 2.1 - plano * 0.30) * suave(1.6, 3.2, plano) * (1 - suave(6, 18, plano))
        vivo &= np.linalg.norm(p, axis=-1) > 1
    suma = cv2.GaussianBlur(suma.astype(np.float32), (0, 0), 1.2)
    print("niebla hasta", suma.max())
    cv2.imwrite(str(destino / "niebla.webp"), (np.sqrt(np.clip(suma / 2.0, 0, 1)) * 255).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90])


if __name__ == "__main__":
    donde = Path(sys.argv[1])
    donde.mkdir(parents=True, exist_ok=True)
    tabla(donde)
    gas(donde)
    niebla(donde)
