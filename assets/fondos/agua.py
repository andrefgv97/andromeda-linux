#!/usr/bin/env python3
"""El fondo de la alberca: la galaxia de Andromeda en mosaico de vidrio, tesela por tesela.

    agua.py DESTINO [ancho] [teselas]      →  mosaico.webp
    agua.py DESTINO sudo CARPETA           →  sudo.webp, con las fotos de modelos/nadador.py

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

AQUI = Path(__file__).resolve().parent


def luz(h):
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
    return c ** 2.2


def dibujo(ancho, alto):
    """El color que toca en cada lugar y hacia dónde van las hileras: siguen los brazos de la galaxia."""
    y, x = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    cx, cy, u = ancho * 0.60, alto * 0.52, alto
    dx, dy = (x - cx) / u, (y - cy) / u
    g = math.radians(-24)
    p, q = dx * math.cos(g) + dy * math.sin(g), (-dx * math.sin(g) + dy * math.cos(g)) / 0.62
    r, a = np.hypot(p, q) + 1e-6, np.arctan2(q, p)
    aprieta = 2.7
    fase = a * 2 - np.log(r / 0.05) * aprieta * 2
    brazo = 0.5 + 0.5 * np.cos(fase)
    brazo = brazo ** 1.6
    hondo, azul, turquesa, claro, espuma, oro, nieve = (luz(h) for h in ("#0a4a7c", "#1273ae", "#1fa8c9", "#6fd3de", "#c9f1ee", "#f0c668", "#fffdf4"))
    f = np.clip((r - 0.06) / 0.62, 0, 1)[..., None]
    c = (turquesa * 0.75 + claro * 0.25) * (1 - f) + (azul * 0.62 + hondo * 0.38) * f
    b = (brazo * np.exp(-((r / 0.52) ** 2.2)))[..., None]
    c = c * (1 - b * 0.92) + (espuma * 0.75 + claro * 0.25) * b * 0.92
    filo = (np.clip((brazo - 0.80) / 0.2, 0, 1) * np.exp(-((r / 0.33) ** 2)))[..., None]
    c = c * (1 - filo * 0.75) + oro * filo * 0.75
    nucleo = np.exp(-((r / 0.062) ** 2))[..., None]
    c = c * (1 - nucleo) + nieve * nucleo
    espiral = a - np.log(r) * aprieta
    sy, sx = np.gradient(np.sin(espiral)), np.gradient(np.cos(espiral))
    gx = -np.sin(espiral) * sx[1] + np.cos(espiral) * sy[1]
    gy = -np.sin(espiral) * sx[0] + np.cos(espiral) * sy[0]
    campo = np.arctan2(gy, gx)
    return c, campo.astype(np.float32), r


def nadador(destino, carpeta, columnas=8):
    fotos = [np.load(f).astype(np.float32) for f in sorted(carpeta.glob("nadador-*.npy"))]
    n = fotos[0].shape[0]
    hoja = np.zeros((-(-len(fotos) // columnas) * n, columnas * n, 4), np.float32)
    for i, f in enumerate(fotos):
        x = np.maximum(f[:, :, :3] / np.maximum(f[:, :, 3:], 1e-3), 0)
        c = np.where(f[:, :, 3:] > 1e-3, (x / (1 + x)) ** (1 / 2.2), 0)         # encoge_luz, de modelos/comun.py
        hoja[i // columnas * n:(i // columnas + 1) * n, i % columnas * n:(i % columnas + 1) * n] = np.dstack([c[:, :, ::-1], np.clip(f[:, :, 3:], 0, 1)])
    cv2.imwrite(str(destino / "sudo.webp"), (hoja * 255).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88])
    print("sudo.webp", (destino / "sudo.webp").stat().st_size // 1024, "KB")


def main():
    if sys.argv[2:3] == ["sudo"]:
        return nadador(Path(sys.argv[1]), Path(sys.argv[3]))
    destino, ancho, n = Path(sys.argv[1]), int((sys.argv[2:] or [2560])[0]), int((sys.argv[3:] or [15000])[0])
    alto = round(ancho * 10 / 16)
    c, campo, r = dibujo(ancho, alto)
    g = np.random.default_rng(12)
    lado = math.sqrt(ancho * alto / n)
    sitios = np.stack([g.uniform(0, ancho - 1, n), g.uniform(0, alto - 1, n), np.zeros(n)], 1).astype(np.float32)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", AQUI / "mosaico.c", "-o", d / "mosaico", "-lm"], check=True)
        campo.tofile(d / "campo.f32")
        sitios.tofile(d / "sitios.f32")
        subprocess.run([d / "mosaico", str(ancho), str(alto), str(n), "26", d / "campo.f32", d / "salida.i32", d / "sitios.f32"], check=True)
        de = np.fromfile(d / "salida.i32", np.int32).reshape(alto, ancho)
        s = np.fromfile(d / "sitios.f32", np.float32).reshape(n, 3)
    # Cada tesela, de un solo color: el del dibujo en su centro, con su propia variación de horno
    ix, iy = np.clip(s[:, 0], 0, ancho - 1).astype(int), np.clip(s[:, 1], 0, alto - 1).astype(int)
    color = c[iy, ix]
    tono = g.normal(0, 1, (n, 1)).astype(np.float32)
    color = color * np.exp(tono * 0.16) * np.exp(g.normal(0, 0.05, (n, 3)))
    raras = g.random(n)
    color[raras > 0.9955] = luz("#e9b94e") * 0.9
    color[(raras > 0.984) & (raras <= 0.9955)] = luz("#d9f4ef") * 0.85
    y, x = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    dx, dy = x - s[de, 0], y - s[de, 1]
    co, se = np.cos(s[de, 2]), np.sin(s[de, 2])
    a, b = (dx * co + dy * se) / lado * 2, (-dx * se + dy * co) / lado * 2
    # La junta: la orilla entre una tesela y otra
    orilla = np.zeros((alto, ancho), np.uint8)
    orilla[:, 1:] |= de[:, 1:] != de[:, :-1]
    orilla[1:] |= de[1:] != de[:-1]
    lejos = cv2.distanceTransform(1 - orilla, cv2.DIST_L2, 5) / lado
    junta = np.clip((lejos - 0.036) / 0.050, 0, 1)
    junta = (junta * junta * (3 - 2 * junta))[..., None]
    # Vidrio: cada una quedó un poquito chueca, así que cada una brilla distinto; adentro tiene nubes.
    chueca = g.normal(0, 1, (n, 2)).astype(np.float32)
    plano = 1 + 0.10 * (chueca[de, 0] * a + chueca[de, 1] * b) + 0.06 * chueca[de, 0]
    canto = np.clip(1 - (lejos - 0.05) / 0.13, 0, 1)
    lado_luz = np.clip(-(dx + dy) / (np.hypot(dx, dy) + 1e-3), -1, 1)
    nube = cv2.resize(g.standard_normal((alto // 5, ancho // 5)).astype(np.float32), (ancho, alto), interpolation=cv2.INTER_CUBIC)
    vidrio = color[de] * (plano * (1 + 0.045 * nube) + 0.30 * canto * lado_luz)[..., None] + (0.10 * canto * np.clip(lado_luz, 0, 1) ** 2)[..., None]
    pasta = (luz("#8fb9c4") * 0.30 + color[de] * 0.42) * (1 + 0.10 * nube)[..., None]
    x = pasta * (1 - junta) + vidrio * junta
    x = np.clip(x, 0, 1) ** (1 / 2.2)
    destino.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(destino / "mosaico.webp"), (x * 255).round().astype(np.uint8)[:, :, ::-1], [cv2.IMWRITE_WEBP_QUALITY, 80])
    print((destino / "mosaico.webp").stat().st_size // 1024, "KB", "tesela de", round(lado, 1), "puntos")


if __name__ == "__main__":
    main()
