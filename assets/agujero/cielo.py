"""El cielo de atrás de Agujero Negro y el gas de su disco. Todo con números, sin fotos.

    cielo.webp   la galaxia del emblema entre estrellas: el agujero la dobla (ver agujero.frag)
    gas.webp     turbulencia en vueltas (a lo ancho) por radio (a lo alto); da la vuelta sin costura

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import sys
from pathlib import Path

import cv2
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "tema"))
import galaxia  # noqa: E402

ANCHO, ALTO = 2048, 1280


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ruido(alto, ancho, celdas_y, celdas_x, azar, vuelta=False):
    """Ruido suave; con «vuelta», el lado derecho sigue en el izquierdo."""
    g = azar.random((celdas_y + 3, celdas_x + (0 if vuelta else 3)), np.float32)
    if vuelta:
        g = np.concatenate([g[:, -2:], g, g[:, :4]], axis=1)
        orilla = 2
    else:
        orilla = 1
    x = (np.arange(ancho, dtype=np.float32) + 0.5) * celdas_x / ancho + orilla - 0.5
    y = (np.arange(alto, dtype=np.float32) + 0.5) * celdas_y / alto + 0.5
    mx, my = np.meshgrid(x, y)
    return cv2.remap(g, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def nube(alto, ancho, cy, cx, azar, octavas=5, persiste=0.52, vuelta=False):
    total, fuerza, suma = np.zeros((alto, ancho), np.float32), 1.0, 0.0
    for o in range(octavas):
        total += fuerza * ruido(alto, ancho, cy * 2**o, cx * 2**o, azar, vuelta)
        suma += fuerza
        fuerza *= persiste
    total /= suma
    a, b = np.percentile(total, [0.5, 99.5])
    return np.clip((total - a) / (b - a), 0, 1)


def estrellas(lienzo, cuantas, azar, fuerza, grueso):
    """Puntos de luz dibujados con decimales, para que no caigan en cuadrícula."""
    alto, ancho = lienzo.shape[:2]
    tonos = np.array([[1.0, 0.98, 0.94], [0.80, 0.90, 1.0], [1.0, 0.84, 0.90], [0.88, 0.82, 1.0], [1.0, 0.90, 0.72]], np.float32)
    radio = int(np.ceil(grueso * 4)) + 1
    yy, xx = np.mgrid[-radio:radio + 1, -radio:radio + 1].astype(np.float32)
    for _ in range(cuantas):
        x, y = azar.uniform(radio + 1, ancho - radio - 2), azar.uniform(radio + 1, alto - radio - 2)
        ix, iy = int(x), int(y)
        d2 = (xx - (x - ix)) ** 2 + (yy - (y - iy)) ** 2
        v = fuerza * azar.pareto(1.55) * 0.5
        punto = min(v, 2.6) * np.exp(-d2 / (2 * grueso**2))
        lienzo[iy - radio:iy + radio + 1, ix - radio:ix + radio + 1] += punto[..., None] * tonos[azar.integers(0, len(tonos))]


def hacer_cielo():
    azar = np.random.default_rng(140)
    y, x = np.mgrid[0:ALTO, 0:ANCHO].astype(np.float32)
    u, v = x / ANCHO, y / ALTO
    base = np.empty((ALTO, ANCHO, 3), np.float32)
    base[:] = np.array([0.010, 0.008, 0.026], np.float32)

    def mancha(cx, cy, rx, ry, giro=0.0):
        dx, dy = (u - cx) * ANCHO / ALTO, v - cy
        c, s = np.cos(giro), np.sin(giro)
        return np.exp(-(((dx * c + dy * s) / rx) ** 2 + ((dy * c - dx * s) / ry) ** 2))

    n1, n2 = nube(ALTO, ANCHO, 4, 6, azar), nube(ALTO, ANCHO, 7, 11, azar)
    violeta, cian, rosa = (np.array(c, np.float32) for c in ((0.42, 0.25, 0.92), (0.08, 0.52, 0.70), (0.86, 0.28, 0.56)))
    base += (mancha(0.22, 0.70, 0.75, 0.42, 0.5) * n1**1.7 * 0.16)[..., None] * violeta
    base += (mancha(0.80, 0.22, 0.60, 0.36, -0.4) * n2**1.9 * 0.12)[..., None] * cian
    base += (mancha(0.70, 0.84, 0.50, 0.30, 0.2) * n2**2.0 * 0.12)[..., None] * rosa
    base *= (1 - 0.55 * suave(0.52, 0.80, nube(ALTO, ANCHO, 6, 9, azar)))[..., None]
    estrellas(base, 9000, azar, 0.16, 0.72)
    estrellas(base, 420, azar, 0.62, 1.05)

    # La galaxia de Andrómeda (el disco del emblema), de tres cuartos.
    disco = np.asarray(galaxia.disco(1536)).astype(np.float32) / 255
    disco = np.dstack([disco[..., :3] * disco[..., 3:], disco[..., 3]])
    centro, ladeo, aplana, tam = (ANCHO * 0.466, ALTO * 0.421), np.radians(-31), 0.40, 0.60
    c, s = np.cos(ladeo), np.sin(ladeo)
    # De la pantalla al disco: mover, girar y desaplanar.
    m = np.array([[c / tam, s / tam], [-s / tam / aplana, c / tam / aplana]], np.float32)
    corre = np.array([768, 768], np.float32) - m @ np.array(centro, np.float32)
    puesto = cv2.warpAffine(disco, np.hstack([m, corre[:, None]]), (ANCHO, ALTO), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP)
    # Más contraste: el centro casi blanco y la orilla apenas.
    base = base * (1 - 0.88 * puesto[..., 3:]) + np.clip(puesto[..., :3], 0, 1) ** 1.45 * 0.95
    return base


def hacer_gas():
    """Rojo: hebras finas que se alargan con el giro. Verde: grumos grandes. Azul: chispas."""
    azar = np.random.default_rng(23)
    alto, ancho = 256, 1024
    hebras = nube(alto, ancho, 22, 5, azar, octavas=4, persiste=0.62, vuelta=True)
    grumos = nube(alto, ancho, 4, 7, azar, octavas=4, persiste=0.5, vuelta=True)
    chispas = nube(alto, ancho, 48, 40, azar, octavas=2, persiste=0.6, vuelta=True)
    return np.dstack([suave(0.12, 0.92, hebras), suave(0.15, 0.9, grumos), suave(0.62, 0.98, chispas)])


def guardar(ruta, rgb, calidad, azar=None):
    if azar is not None:                         # un grano menor que un tono: sin franjas en lo oscuro
        rgb = rgb + (azar.random(rgb.shape[:2], np.float32)[..., None] - 0.5) / 255
    img = np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(str(ruta), img[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, calidad])
    print(f"{ruta.name}  {ruta.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    destino = Path(sys.argv[1])
    destino.mkdir(parents=True, exist_ok=True)
    # Se guarda con gamma: el shader la quita al leer.
    guardar(destino / "cielo.webp", np.clip(hacer_cielo(), 0, 1) ** (1 / 1.6), 90, np.random.default_rng(1))
    guardar(destino / "gas.webp", hacer_gas(), 92)
