#!/usr/bin/env python3
"""Revisa que cada pieza de un tema mida justo lo que dice medir.

Qt mide una pieza con todo y el grueso de sus trazos: si una línea se asoma medio punto por la
orilla, la pieza se dibuja encogida y entre una y otra queda una rendija. Los dibujos que cruzan de
una pieza a la de al lado van rellenos, no trazados.

  python3 revisa.py CARPETA_COMPARTIDA TEMA…      (necesita PyQt6; generar.sh la llama si está)

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import gzip
import json
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QByteArray      # noqa: E402
from PyQt6.QtSvg import QSvgRenderer     # noqa: E402

PIEZA = re.compile(r'<g id="([^"]+)"><rect x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)" fill="#000" fill-opacity="0"/>')
LADOS = ("top", "bottom", "left", "right", "topleft", "topright", "bottomleft", "bottomright", "center")


def revisa(ruta):
    """Las piezas de un archivo que se salen de su sitio por el lado que se junta con otra."""
    crudo = ruta.read_bytes()
    crudo = gzip.decompress(crudo) if crudo[:2] == b"\x1f\x8b" else crudo
    dibujo, malas = QSvgRenderer(QByteArray(crudo)), []
    for nombre, *medidas in PIEZA.findall(crudo.decode()):
        x, y, w, h = map(float, medidas)
        b = dibujo.boundsOnElement(nombre)
        fuera = max(x - b.x(), y - b.y(), b.right() - x - w, b.bottom() - y - h)
        if fuera > 0.02:
            malas.append((nombre, round(fuera, 2)))
    return malas


if __name__ == "__main__":
    compartida, mal = Path(sys.argv[1]), 0
    for tema in sys.argv[2:]:
        nombre = json.loads((compartida / f"andromeda/temas/{tema}.json").read_text(encoding="utf-8"))["colores"]
        rutas = [compartida / f"Kvantum/{nombre}/{nombre}.svg", *sorted((compartida / f"aurorae/themes/{nombre}").glob("*.svg")), *sorted((compartida / f"plasma/desktoptheme/andromeda-{tema}").rglob("*.svgz"))]
        for ruta in rutas:
            for pieza, fuera in revisa(ruta):
                # Las piezas sueltas (una flecha, una perilla) no se juntan con ninguna: solo se avisa.
                marco = pieza.rsplit("-", 1)[-1] in LADOS
                if marco or fuera > 1:
                    print(f"  {'MAL' if marco else 'ojo'}: {ruta.relative_to(compartida)}, {pieza} se sale {fuera} puntos")
                mal += marco
    sys.exit(1 if mal else 0)
