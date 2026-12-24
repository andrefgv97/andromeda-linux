"""El fondo «El agujero negro»: el de la ventana de Agujero Negro, trazado rayo por rayo a 3840×2400.

    python3 assets/agujero/fondo.py            (necesita gcc, numpy y opencv; tarda minuto y medio)

El cielo es el de «Andromeda cósmico». La luz que pasa cerca del agujero se dobla, así que la galaxia sale dos
veces: grande a la izquierda y, chiquita y volteada, del otro lado del anillo.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

AQUI = Path(__file__).resolve().parent
FONDOS = AQUI.parents[1] / "system_files/usr/share/wallpapers"
CIELO = (3840, 2400)
# Dónde está y cuánto mide; desde dónde se ve; brillo; cuánto se corre el cielo (ver fondo.c).
VISTA = (0.61, 0.50, 0.048, 0.18, 0.7, 0.24, 0.34, 0.31, 0.13)


def trazar(ancho, alto, muestras):
    """La luz de cada punto y qué tanto tapa el agujero."""
    foto = cv2.imread(str(FONDOS / "AndromedaCosmico/contents/images/3840x2160.jpg"))
    veces = CIELO[1] / foto.shape[0]
    foto = cv2.resize(foto, None, fx=veces, fy=veces, interpolation=cv2.INTER_CUBIC)
    sobra = (foto.shape[1] - CIELO[0]) // 2
    with tempfile.TemporaryDirectory() as carpeta:
        programa, cielo, salida = (str(Path(carpeta) / x) for x in ("fondo", "cielo.rgb", "salida.f32"))
        foto[:, sobra : sobra + CIELO[0], ::-1].tofile(cielo)
        subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", AQUI / "fondo.c", "-o", programa, "-lm"], check=True)
        subprocess.run([programa, *map(str, (ancho, alto, muestras)), cielo, *map(str, CIELO), salida, *map(str, VISTA)], check=True)
        datos = np.fromfile(salida, np.float32).reshape(alto, ancho, 4)
    return datos[..., :3], datos[..., 3:]


def revelar(luz, hueco):
    """Lo muy brillante se riega un poco; después, los brillos se comprimen sin perder su color."""
    alto, ancho = luz.shape[:2]
    chica = cv2.resize(np.maximum(luz - 0.55, 0), None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    riega = sum(peso * cv2.GaussianBlur(chica, (0, 0), radio * alto / 2400) for radio, peso in ((3, 0.30), (11, 0.20), (38, 0.14), (110, 0.08)))
    luz = luz + cv2.resize(riega, (ancho, alto), interpolation=cv2.INTER_CUBIC) * (1 - 0.86 * np.clip(hueco, 0, 1))
    mas = np.maximum(luz.max(2, keepdims=True), 1e-5)
    luz = 0.38 * (1 - np.exp(-luz * 1.25)) + 0.62 * luz / mas * (1 - np.exp(-mas * 1.25))
    grano = np.random.default_rng(7).random((alto, ancho, 1), np.float32) - 0.5              # quita las franjas
    return np.clip(np.clip(luz, 0, 1) ** (1 / 1.9) * 255 + grano * 1.5, 0, 255).astype(np.uint8)[..., ::-1]


def main():
    foto = revelar(*trazar(*(int(x) for x in (sys.argv[1:4] or (3840, 2400, 2)))))
    if len(sys.argv) > 4:                                           # una prueba chica: fondo.py 960 600 1 prueba.jpg
        cv2.imwrite(sys.argv[4], foto)
        return
    destino = FONDOS / "AndromedaAgujero/contents"
    (destino / "images").mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(destino / "images/3840x2400.jpg"), foto, [cv2.IMWRITE_JPEG_QUALITY, 92, cv2.IMWRITE_JPEG_OPTIMIZE, 1])
    cv2.imwrite(str(destino / "screenshot.png"), cv2.resize(foto[120:-120], (640, 360), interpolation=cv2.INTER_AREA))


if __name__ == "__main__":
    main()
