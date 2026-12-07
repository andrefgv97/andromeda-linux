#!/usr/bin/env python3
"""Íconos del Modo Phantom y del Navegador Phantom.

Idea: el fantasma es un eclipse. Una capucha tapa la luz de la galaxia y solo deja
ver su corona; donde iría la cara hay vacío, con dos rendijas de luz. En el ícono
del navegador, la misma figura va delante de un globo de meridianos.

Como el emblema: solo degradados, elipses y trazos (sin filtros ni clipPath), para
que el renderizador SVG de Qt los dibuje igual que un navegador.

Uso:  python3 assets/phantom/generar-iconos.py
"""

import math
import random
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "system_files/usr/share/icons/hicolor/scalable/apps"

VOID = "#0B0B1E"
INDIGO = "#1B1440"
VIOLET = "#8B5CF6"
CYAN = "#22D3EE"
PINK = "#F472B6"
STARLIGHT = "#FDF4FF"


def f(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def stars(seed: int, count: int) -> str:
    """Grano de estrellas sobre el fondo, fuera de la figura."""
    rnd = random.Random(seed)
    out = []
    placed = 0
    while placed < count:
        r = 232 * math.sqrt(rnd.random())
        a = rnd.uniform(0, 2 * math.pi)
        x, y = 256 + r * math.cos(a), 256 + r * math.sin(a)
        if ((x - 256) / 150) ** 2 + ((y - 280) / 190) ** 2 < 1:
            continue
        size = rnd.choice([0.7, 0.9, 1.1, 1.4, 1.8])
        colour = rnd.choice([STARLIGHT, STARLIGHT, CYAN, PINK, VIOLET])
        out.append(
            f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(size)}" fill="{colour}" opacity="{f(rnd.uniform(0.3, 0.9))}"/>'
        )
        placed += 1
    return "\n    ".join(out)


def globe() -> str:
    """Globo de meridianos y paralelos, detrás de la figura (solo en el navegador)."""
    parts = [f'<circle cx="256" cy="250" r="196" fill="none" stroke="url(#linea)" stroke-width="5" opacity="0.75"/>']
    for rx in (66, 132):
        parts.append(
            f'<ellipse cx="256" cy="250" rx="{rx}" ry="196" fill="none" stroke="url(#linea)" stroke-width="3.5" opacity="0.5"/>'
        )
    for dy, half in ((-98, 170), (0, 196), (98, 170)):
        parts.append(
            f'<path d="M {256 - half} {250 + dy} Q 256 {250 + dy + 34} {256 + half} {250 + dy}" fill="none" '
            f'stroke="url(#linea)" stroke-width="3.5" opacity="0.5"/>'
        )
    return "\n    ".join(parts)


def phantom(scale: float, dy: float) -> str:
    """La figura: corona, capucha con pliegues, vacío de la cara y rendijas de luz."""
    # Borde inferior ondulado, como tela que se deshace.
    hem = "L 372 398 Q 349 438 326 402 Q 303 366 279 404 Q 256 442 233 404 Q 209 366 186 402 Q 163 438 140 398 "
    hood = (
        "M 256 74 C 176 74 132 142 132 232 C 132 300 140 350 140 398 "
        + hem.replace("L 372 398 ", "", 1)
    )
    # El contorno se recorre de derecha a izquierda en el dobladillo.
    hood = (
        "M 256 74 C 336 74 380 142 380 232 C 380 300 372 350 372 398 "
        "Q 349 438 326 402 Q 303 366 279 404 Q 256 442 233 404 Q 209 366 186 402 Q 163 438 140 398 "
        "C 140 350 132 300 132 232 C 132 142 176 74 256 74 Z"
    )
    folds = [
        ("M 196 300 C 190 340 190 372 186 400", 0.35),
        ("M 256 318 C 256 350 256 380 256 418", 0.28),
        ("M 316 300 C 322 340 322 372 326 400", 0.35),
        ("M 160 250 C 156 300 158 350 152 392", 0.22),
        ("M 352 250 C 356 300 354 350 360 392", 0.22),
    ]
    fold_paths = "\n      ".join(
        f'<path d="{d}" fill="none" stroke="{VOID}" stroke-width="7" stroke-linecap="round" opacity="{o}"/>'
        for d, o in folds
    )
    return f"""<g transform="translate({f(256 - 256 * scale)} {f(dy)}) scale({f(scale)})">
      <!-- corona del eclipse -->
      <ellipse cx="256" cy="226" rx="176" ry="176" fill="url(#corona)"/>
      <path d="M 96 250 A 162 162 0 0 1 416 250" fill="none" stroke="url(#linea)" stroke-width="7" stroke-linecap="round" opacity="0.9"/>
      <!-- capucha -->
      <path d="{hood}" fill="url(#tela)"/>
      <path d="{hood}" fill="url(#luz)"/>
      {fold_paths}
      <path d="M 256 74 C 336 74 380 142 380 232" fill="none" stroke="{STARLIGHT}" stroke-width="5" stroke-linecap="round" opacity="0.45"/>
      <path d="M 256 74 C 176 74 132 142 132 232" fill="none" stroke="{CYAN}" stroke-width="4" stroke-linecap="round" opacity="0.35"/>
      <!-- el vacío de la cara -->
      <ellipse cx="256" cy="214" rx="86" ry="104" fill="url(#vacio)"/>
      <ellipse cx="256" cy="214" rx="86" ry="104" fill="none" stroke="{VOID}" stroke-width="6" opacity="0.55"/>
      <!-- rendijas de luz -->
      <ellipse cx="220" cy="210" rx="22" ry="9" fill="url(#ojo)" transform="rotate(12 220 210)"/>
      <ellipse cx="292" cy="210" rx="22" ry="9" fill="url(#ojo)" transform="rotate(-12 292 210)"/>
      <ellipse cx="220" cy="210" rx="40" ry="20" fill="url(#halo)" transform="rotate(12 220 210)"/>
      <ellipse cx="292" cy="210" rx="40" ry="20" fill="url(#halo)" transform="rotate(-12 292 210)"/>
    </g>"""


def icon(with_globe: bool, seed: int) -> str:
    scale, dy = (0.72, 82) if with_globe else (1.0, 6)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    <radialGradient id="fondo" cx="50%" cy="42%" r="62%">
      <stop offset="0" stop-color="#2A1F63"/>
      <stop offset="0.55" stop-color="{INDIGO}"/>
      <stop offset="1" stop-color="{VOID}"/>
    </radialGradient>
    <radialGradient id="corona" cx="50%" cy="50%" r="50%">
      <stop offset="0.55" stop-color="{VIOLET}" stop-opacity="0.55"/>
      <stop offset="0.8" stop-color="{PINK}" stop-opacity="0.18"/>
      <stop offset="1" stop-color="{PINK}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="linea" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{CYAN}"/>
      <stop offset="0.55" stop-color="{VIOLET}"/>
      <stop offset="1" stop-color="{PINK}"/>
    </linearGradient>
    <linearGradient id="tela" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#A78BFA"/>
      <stop offset="0.45" stop-color="{VIOLET}"/>
      <stop offset="1" stop-color="#3B1F8F"/>
    </linearGradient>
    <linearGradient id="luz" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{VOID}" stop-opacity="0.5"/>
      <stop offset="0.35" stop-color="{VOID}" stop-opacity="0"/>
      <stop offset="0.7" stop-color="{STARLIGHT}" stop-opacity="0.12"/>
      <stop offset="1" stop-color="{VOID}" stop-opacity="0.35"/>
    </linearGradient>
    <radialGradient id="vacio" cx="50%" cy="38%" r="70%">
      <stop offset="0" stop-color="#050510"/>
      <stop offset="0.75" stop-color="{VOID}"/>
      <stop offset="1" stop-color="#241A57"/>
    </radialGradient>
    <radialGradient id="ojo" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{STARLIGHT}"/>
      <stop offset="0.55" stop-color="{CYAN}"/>
      <stop offset="1" stop-color="{CYAN}" stop-opacity="0.2"/>
    </radialGradient>
    <radialGradient id="halo" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{CYAN}" stop-opacity="0.35"/>
      <stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <circle cx="256" cy="256" r="244" fill="url(#fondo)"/>
  <circle cx="256" cy="256" r="241" fill="none" stroke="url(#linea)" stroke-width="6" opacity="0.8"/>
  <g>
    {stars(seed, 46)}
  </g>
  {('<g>' + chr(10) + '    ' + globe() + chr(10) + '  </g>') if with_globe else ''}
  {phantom(scale, dy)}
</svg>
"""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "andromeda-phantom.svg").write_text(icon(False, 13), encoding="utf-8")
    (OUT / "andromeda-phantom-browser.svg").write_text(icon(True, 29), encoding="utf-8")
    print("Íconos del Modo Phantom generados en", OUT.relative_to(REPO))


if __name__ == "__main__":
    main()
