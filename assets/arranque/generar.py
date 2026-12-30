#!/usr/bin/env python3
"""El cielo y la contraseña de la pantalla de arranque (Plymouth).

    python3 assets/arranque/generar.py

El tocadiscos, sus cuadros y el nombre los hace armar.py, con las capas que saca tocadiscos.py.

Necesita numpy, pillow y cairosvg.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: Apache-2.0
"""

import io
from pathlib import Path

import cairosvg
import numpy as np
from PIL import Image

TEMA = Path(__file__).resolve().parents[2] / "system_files/usr/share/plymouth/themes/andromeda"


def sobre(abajo, arriba):
    """Pone una capa sobre otra (RGBA en flotantes, color multiplicado por su opacidad)."""
    return arriba + abajo * (1 - arriba[..., 3:4])


def estrellas(ancho_total=1920, alto_total=1200):
    """Un cielo que se repite sin costura, del tamaño de una pantalla para que casi nunca se repita."""
    azar = np.random.default_rng(31)
    cielo = np.zeros((alto_total, ancho_total, 4), np.float32)
    colores = np.float32([[230, 228, 255], [196, 181, 253], [165, 220, 255], [255, 214, 236]]) / 255
    for _ in range(620):
        x, y = azar.uniform(0, ancho_total), azar.uniform(0, alto_total)
        brillo = 0.12 + 0.75 * azar.uniform() ** 5
        ancho = 0.55 + brillo * 0.65
        ys, xs = np.mgrid[-5:6, -5:6].astype(np.float32)
        punto = np.exp(-((xs - x % 1) ** 2 + (ys - y % 1) ** 2) / (2 * ancho**2)) * brillo
        filas, columnas = (int(y) + np.arange(-5, 6)) % alto_total, (int(x) + np.arange(-5, 6)) % ancho_total
        zona = cielo[np.ix_(filas, columnas)]
        cielo[np.ix_(filas, columnas)] = sobre(zona, np.concatenate([colores[azar.integers(4)] * punto[..., None], punto[..., None]], -1))
    alfa = np.clip(cielo[..., 3:4], 0, 1)
    color = np.where(alfa > 0, cielo[..., :3] / np.maximum(alfa, 1e-6), 0)
    Image.fromarray((np.concatenate([np.clip(color, 0, 1), alfa], -1) * 255 + 0.5).astype(np.uint8), "RGBA").save(TEMA / "background-tile.png", compress_level=9)


def svg(nombre, ancho, alto, dibujo):
    pagina = f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}" viewBox="0 0 {ancho} {alto}">{dibujo}</svg>'
    imagen = Image.open(io.BytesIO(cairosvg.svg2png(pagina.encode(), output_width=ancho * 4, output_height=alto * 4))).convert("RGBa")
    imagen.resize((ancho, alto), Image.LANCZOS).convert("RGBA").save(TEMA / nombre, compress_level=9)


def contrasena():
    """Para los discos cifrados: el candado, el campo de vidrio y una estrella por cada letra."""
    svg("lock.png", 36, 34, '''
      <defs><linearGradient id="m" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F4F2FF"/><stop offset=".5" stop-color="#BDB8E6"/><stop offset="1" stop-color="#6F6AA6"/></linearGradient>
      <linearGradient id="c" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8B7CF0"/><stop offset="1" stop-color="#3B2F86"/></linearGradient></defs>
      <path d="M10 16 V11 a8 8 0 0 1 16 0 V16" fill="none" stroke="url(#m)" stroke-width="3.4" stroke-linecap="round"/>
      <rect x="5.5" y="14.5" width="25" height="18" rx="4.5" fill="url(#c)" stroke="#B9AEF7" stroke-width="1"/>
      <path d="M8 17.2 h20" stroke="#FFFFFF" stroke-opacity=".35" stroke-width="1"/>
      <circle cx="18" cy="22" r="2.7" fill="#14122E"/><path d="M18 22 v5.4" stroke="#14122E" stroke-width="2.4" stroke-linecap="round"/>''')
    svg("entry.png", 306, 34, '''
      <defs><linearGradient id="v" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0A0920" stop-opacity=".92"/><stop offset="1" stop-color="#1C1942" stop-opacity=".92"/></linearGradient>
      <linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4A4390"/><stop offset="1" stop-color="#9A8CF5"/></linearGradient></defs>
      <rect x="1" y="1" width="304" height="32" rx="10" fill="url(#v)" stroke="url(#b)" stroke-width="1.4"/>
      <path d="M12 31 h282" stroke="#FFFFFF" stroke-opacity=".10" stroke-width="1"/>''')
    svg("bullet.png", 12, 12, '''
      <path d="M6 0 C6.5 4 8 5.5 12 6 C8 6.5 6.5 8 6 12 C5.5 8 4 6.5 0 6 C4 5.5 5.5 4 6 0 Z" fill="#E4DEFF"/><circle cx="6" cy="6" r="1.5" fill="#FFFFFF"/>''')


if __name__ == "__main__":
    TEMA.mkdir(parents=True, exist_ok=True)
    estrellas()
    contrasena()
