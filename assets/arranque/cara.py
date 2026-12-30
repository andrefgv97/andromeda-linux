#!/usr/bin/env python3
"""La cara del disco: el emblema de Andromeda impreso sobre el vinilo, de orilla a orilla.

    python3 assets/arranque/cara.py SALIDA.png [LADO]

Sale del mismo dibujo que el logotipo (assets/logo/generar-logo.py), sin los brillos que ahí van
pintados: aquí la luz es de verdad y no gira con el disco.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: Apache-2.0
"""

import importlib.util
import io
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
BORDE = 241.5                     # el radio del aro en el dibujo de 512


def emblema():
    e = importlib.util.spec_from_file_location("logo", RAIZ / "assets/logo/generar-logo.py")
    logo = importlib.util.module_from_spec(e)
    e.loader.exec_module(logo)
    logo.glare = logo.streak = lambda: ""
    dibujo = logo.svg()
    # Fuera la sombra del cristal, el bisel del aro y su filo: son luz pintada.
    for quita in (r'<circle[^>]*fill="url\(#inner-shadow\)"/>', r'<circle[^>]*stroke="url\(#rim-light\)"[^>]*/>', r'<circle[^>]*r="229\.5"[^>]*/>', r'<circle[^>]*r="242\.5"[^>]*/>'):
        dibujo, veces = re.subn(quita, "", dibujo)
        assert veces == 1, quita
    return dibujo


def nube(lado, semilla, escala, vueltas=6):
    """Ruido suave de 0 a 1, para que el cielo del disco no se vea liso."""
    azar, suma, peso = np.random.default_rng(semilla), np.zeros((lado, lado), np.float32), 0.0
    for i in range(vueltas):
        n = max(2, int(escala * 2 ** i))
        chico = azar.random((n + 3, n + 3)).astype(np.float32)
        suma += cv2.resize(chico, (lado, lado), interpolation=cv2.INTER_CUBIC) * 0.55 ** i
        peso += 0.55 ** i
    suma /= peso
    return np.clip((suma - 0.3) / 0.4, 0, 1)


def cara(lado=1600):
    grande = lado * 256 / BORDE
    crudo = subprocess.run(["rsvg-convert", "-w", str(round(grande)), "-h", str(round(grande))], input=emblema().encode(), stdout=subprocess.PIPE, check=True).stdout
    i = np.asarray(Image.open(io.BytesIO(crudo)).convert("RGBA"), np.float32) / 255
    corte = (i.shape[0] - lado) // 2
    i = i[corte:corte + lado, corte:corte + lado]
    c = i[..., :3] * i[..., 3:4]
    y, x = (np.mgrid[0:lado, 0:lado].astype(np.float32) + 0.5) / lado * 2 - 1
    r = np.hypot(x, y)
    dentro = np.clip((0.945 - r) / 0.01, 0, 1)[..., None]
    # Gas alrededor de la galaxia y estrellas más finas que las del logotipo, que se dibuja chico.
    a = np.radians(28)
    u, v = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)
    cerca = np.exp(-(u / 0.75) ** 2 - (v / 0.42) ** 2)
    gas = nube(lado, 31, 4) * (0.35 + 0.65 * nube(lado, 7, 9))
    c += dentro * (gas * (0.10 + 0.34 * cerca))[..., None] * np.float32([0.42, 0.22, 0.95])
    c += dentro * (nube(lado, 110, 5) * nube(lado, 32, 11) * (0.05 + 0.20 * cerca))[..., None] * np.float32([0.95, 0.30, 0.72])
    azar = np.random.default_rng(31)
    for _ in range(1500):
        q, w = azar.uniform(0, 0.93) ** 0.5 * 0.94, azar.uniform(0, 2 * np.pi)
        px, py = (q * np.cos(w) + 1) / 2 * lado, (q * np.sin(w) + 1) / 2 * lado
        brillo, ancho = 0.10 + 0.75 * azar.random() ** 6, lado / 1600 * azar.uniform(0.6, 1.25)
        x0, y0, n = int(px), int(py), int(np.ceil(ancho * 3)) + 1
        zona = c[max(0, y0 - n):y0 + n + 1, max(0, x0 - n):x0 + n + 1]
        ys, xs = np.mgrid[max(0, y0 - n):max(0, y0 - n) + zona.shape[0], max(0, x0 - n):max(0, x0 - n) + zona.shape[1]].astype(np.float32)
        zona += (np.exp(-((xs + 0.5 - px) ** 2 + (ys + 0.5 - py) ** 2) / (2 * ancho ** 2)) * brillo)[..., None] * np.float32([(1, 1, 1), (0.86, 0.82, 1), (0.62, 0.92, 1), (1, 0.80, 0.92)][azar.integers(4)])
    # La orilla del vinilo, después del aro
    c *= np.clip((0.992 - r) / 0.004, 0, 1)[..., None]
    return np.clip(c, 0, 1)


if __name__ == "__main__":
    lado = int(sys.argv[2]) if len(sys.argv) > 2 else 1600
    Image.fromarray((cara(lado) * 255 + 0.5).astype(np.uint8), "RGB").save(sys.argv[1])
