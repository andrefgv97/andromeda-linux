#!/usr/bin/env python3
"""Las estrellas fugaces del fondo «Andromeda cósmico»: la estela (que se estira) y la
cabeza (que no), por separado.

Tres colores, como los de verdad: azul blanco, verdoso (el oxígeno y el magnesio de las más
rápidas) y dorado (el sodio de las lentas).

    python3 assets/tema/fugaces.py CARPETA

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import pathlib
import sys

import numpy as np
from PIL import Image

ANCHO, ALTO = 512, 40
CABEZA = 64
COLORES = {
    "azul": ((0.72, 0.84, 1.0), (0.55, 0.62, 1.0)),
    "verde": ((0.62, 1.0, 0.86), (0.45, 0.80, 0.95)),
    "dorada": ((1.0, 0.88, 0.62), (1.0, 0.66, 0.46)),
}


def imagen(luz):
    """Se dibuja encima del cielo: el color va limpio y la luz, en la transparencia."""
    fuerza = luz.max(axis=2)
    limpio = np.clip(luz / np.maximum(fuerza, 1e-6)[..., None], 0, 1)
    return Image.fromarray((np.dstack((limpio, np.clip(fuerza, 0, 1))) * 255 + 0.5).astype(np.uint8), "RGBA")


def estela(cerca, lejos):
    y, x = np.mgrid[0:ALTO, 0:ANCHO].astype(np.float64)
    y -= (ALTO - 1) / 2
    cerca_de = x / (ANCHO - 1)                              # 0 en la punta, 1 en la cabeza
    vida = cerca_de ** 2.1
    nucleo = np.exp(-(y / (1.0 + 1.3 * cerca_de ** 3)) ** 2) * vida
    halo = np.exp(-(y / (3.0 + 3.2 * cerca_de ** 2)) ** 2) * vida ** 1.6
    color = np.array(lejos) * (1 - cerca_de[..., None]) + np.array(cerca) * cerca_de[..., None]
    return imagen(color * (0.6 * halo)[..., None] + (0.6 * color + 0.4) * nucleo[..., None])


def cabeza(cerca):
    y, x = np.mgrid[0:CABEZA, 0:CABEZA].astype(np.float64) - (CABEZA - 1) / 2
    d = np.hypot(x, y)
    orilla = np.clip((CABEZA / 2 - d) / 8, 0, 1)
    color = np.array(cerca)
    luz = (0.25 * color + 0.75) * np.exp(-(d / 4.6) ** 2)[..., None]
    luz = luz + color * (0.42 * np.exp(-d / 6.5) * orilla)[..., None]
    return imagen(luz)


def main():
    carpeta = pathlib.Path(sys.argv[1])
    for nombre, (cerca, lejos) in COLORES.items():
        estela(cerca, lejos).save(carpeta / f"fugaz-{nombre}.png")
        cabeza(cerca).save(carpeta / f"fugaz-{nombre}-cabeza.png")


if __name__ == "__main__":
    main()
