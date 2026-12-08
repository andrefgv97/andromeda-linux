"""Compone el fondo estático con las mismas medidas que usa el fondo animado (QML)."""
import sys
import numpy as np
from PIL import Image
import os
SAL = os.environ.get('SALIDA', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'salida')) + '/'
# Medidas compartidas con main.qml (proporciones de la pantalla)
CX, CY = 0.58, 0.47      # centro de la galaxia
DIAM = 0.78              # diámetro del disco respecto a la altura
APLANADO = 0.44          # inclinación (escala vertical)
GIRO = -22               # grados, como en QML (negativo = antihorario)
RADIO_EN_LIENZO = 0.82   # el disco ocupa 82 % del lienzo de disco.png
SAT = [  # (archivo, dx, dy, tamaño, giro) en fracciones del diámetro
    ('m32.png', 0.11, -0.12, 0.07, 0),
    ('m110.png', -0.30, 0.20, 0.13, 38),
]

def componer(W, H, angulo_disco=0.0, cielo=None):
    base = (cielo or Image.open(SAL + 'cielo.jpg')).convert('RGB').resize((W, H), Image.LANCZOS).convert('RGBA')
    D = DIAM * H
    disco = Image.open(SAL + 'disco.png')
    lado = int(round(D / RADIO_EN_LIENZO))
    d = disco.resize((lado, lado), Image.LANCZOS)
    if angulo_disco:
        d = d.rotate(-angulo_disco, resample=Image.BICUBIC)
    d = d.resize((lado, max(1, int(round(lado * APLANADO)))), Image.LANCZOS)
    d = d.rotate(-GIRO, resample=Image.BICUBIC, expand=True)
    cx, cy = CX * W, CY * H
    base.alpha_composite(d, (int(round(cx - d.width / 2)), int(round(cy - d.height / 2))))
    for arch, dx, dy, t, g in SAT:
        s = Image.open(SAL + arch)
        n = max(4, int(round(t * D)))
        s = s.resize((n, n), Image.LANCZOS)
        if g:
            s = s.rotate(g, resample=Image.BICUBIC, expand=True)
        base.alpha_composite(s, (int(round(cx + dx * D - s.width / 2)), int(round(cy + dy * D - s.height / 2))))
    return base.convert('RGB')

if __name__ == '__main__':
    W, H = int(sys.argv[1]), int(sys.argv[2])
    componer(W, H).save(sys.argv[3], quality=int(sys.argv[4]) if len(sys.argv) > 4 else 90, subsampling=0, optimize=True)
