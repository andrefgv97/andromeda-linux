#!/usr/bin/env python3
"""Lo que va grabado en las pinzas del oído: las frecuencias que se oyen, de 20 Hz a 20 kHz, en su escala.

    escala.py CHAKRAPETCH.ttf CARPETA

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 2048, 128
im = Image.new("RGB", (W, H))
d = ImageDraw.Draw(im)
letra = ImageFont.truetype(sys.argv[1], 46)


def lugar(f):
    return 90 + (W - 180) * math.log(f / 20) / math.log(1000)


for decada in (10, 100, 1000, 10000):
    for n in range(1, 10):
        f = decada * n
        if 20 <= f <= 20000:
            largo = 46 if n in (1, 2, 5) else 28
            d.rectangle((lugar(f) - 2, H - 14 - largo, lugar(f) + 2, H - 14), fill=(255,) * 3)
for f, texto in ((20, "20"), (50, "50"), (100, "100"), (200, "200"), (440, "440"), (1000, "1k"), (2000, "2k"), (5000, "5k"), (10000, "10k"), (20000, "20k")):
    d.text((lugar(f), 34), texto, font=letra, fill=(255,) * 3, anchor="mm")
d.rectangle((60, H - 14, W - 60, H - 10), fill=(255,) * 3)
im.save(Path(sys.argv[2]) / "escala.webp", lossless=True, quality=100, method=6)
