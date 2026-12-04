#!/usr/bin/env python3
"""Emblema provisional de Andromeda Linux.

Idea: la galaxia de Andrómeda, que desde la Tierra se ve como un disco inclinado,
se convierte en un disco de vinilo cósmico: sus brazos son surcos, su núcleo es
la etiqueta encendida y la luz corre sobre los surcos como sobre un disco.
Junto al disco van sus dos galaxias satélite reales, M32 y M110.

Solo usa degradados, elipses y trazos (sin filtros ni clipPath) para que el
renderizador SVG de Qt lo dibuje igual que un navegador.

Uso:  python3 assets/logo/generar-logo.py
Genera el SVG y el PNG (con rsvg-convert) dentro de system_files/.
"""

import math
import random
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SVG_OUT = REPO / "system_files/usr/share/icons/hicolor/scalable/apps/andromeda-logo.svg"
PNG_OUT = REPO / "system_files/usr/share/pixmaps/andromeda-logo.png"

VOID = "#0B0B1E"
INDIGO = "#1B1440"
VIOLET = "#8B5CF6"
CYAN = "#22D3EE"
PINK = "#F472B6"
STARLIGHT = "#FDF4FF"

C = 256.0  # centro
TILT = -28  # inclinación del disco, en grados
SQUASH = 0.29  # cuánto se aplana el disco (vista de canto)


def f(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def stars() -> str:
    """Grano de estrellas: textura del vacío, más denso lejos del disco."""
    rnd = random.Random(31)  # M31
    palette = [STARLIGHT, STARLIGHT, STARLIGHT, CYAN, PINK, VIOLET]
    out = []
    placed = 0
    while placed < 95:
        r = 218 * math.sqrt(rnd.random())
        a = rnd.uniform(0, 2 * math.pi)
        x, y = C + r * math.cos(a), C + r * math.sin(a)
        # menos estrellas encima del disco brillante
        dx, dy = x - C, y - C
        t = math.radians(-TILT)
        u = dx * math.cos(t) - dy * math.sin(t)
        v = dx * math.sin(t) + dy * math.cos(t)
        if (u / 190) ** 2 + (v / 62) ** 2 < 1 and rnd.random() < 0.8:
            continue
        size = rnd.choice([0.55, 0.7, 0.85, 1.0, 1.2, 1.5]) if rnd.random() < 0.92 else rnd.uniform(1.6, 2.1)
        op = rnd.uniform(0.25, 0.9)
        out.append(
            f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(size)}" fill="{rnd.choice(palette)}" opacity="{f(op)}"/>'
        )
        placed += 1
    # tres destellos de cuatro puntas (los únicos «vivos» del fondo)
    for (x, y, s, col) in [(118, 150, 7.5, STARLIGHT), (392, 372, 6, CYAN), (372, 128, 4.5, PINK)]:
        k = s * 0.22
        d = (
            f"M{f(x)} {f(y - s)} L{f(x + k)} {f(y - k)} L{f(x + s)} {f(y)} L{f(x + k)} {f(y + k)} "
            f"L{f(x)} {f(y + s)} L{f(x - k)} {f(y + k)} L{f(x - s)} {f(y)} L{f(x - k)} {f(y - k)} Z"
        )
        out.append(f'<path d="{d}" fill="{col}" opacity="0.9"/>')
        out.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(s * 0.9)}" fill="url(#sparkle)"/>')
    return "\n    ".join(out)


def grooves() -> str:
    """Surcos del vinilo = órbitas del disco galáctico."""
    out = []
    n = 16
    for i in range(n):
        rx = 44 + i * 7.6
        ry = rx * SQUASH
        fade = (1 - i / n) ** 1.4
        col = CYAN if i % 2 == 0 else STARLIGHT
        op = 0.04 + 0.32 * fade
        w = 1.05 if i % 2 == 0 else 0.8
        out.append(
            f'<ellipse cx="{f(C)}" cy="{f(C)}" rx="{f(rx)}" ry="{f(ry)}" fill="none" '
            f'stroke="{col}" stroke-width="{f(w)}" opacity="{f(op)}"/>'
        )
    # bandas de polvo: más marcadas del lado cercano, como en la M31 real
    # Bandas de polvo: franjas oscuras que se adelgazan en las puntas, solo del lado
    # cercano (abajo del núcleo), como en las fotos de la M31.
    lanes = [
        # radio, grosor máximo, opacidad, desplazamiento, ángulo inicial y final
        (101, 5.5, 0.42, 2.4, 6, 168),
        (127, 7.0, 0.5, 3.6, -4, 182),
        (152, 4.5, 0.32, 4.4, 18, 160),
    ]
    for r, wmax, op, dy, t0, t1 in lanes:
        outer, inner = [], []
        steps = 48
        for k in range(steps + 1):
            t = math.radians(t0 + (t1 - t0) * k / steps)
            w = wmax * math.sin(math.pi * k / steps) ** 0.8
            for rr, bucket in ((r + w / 2, outer), (r - w / 2, inner)):
                bucket.append((C + rr * math.cos(t), C + dy + rr * math.sin(t) * SQUASH))
        pts = outer + inner[::-1]
        d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts) + " Z"
        out.append(f'<path d="{d}" fill="{VOID}" opacity="{f(op)}"/>')
    return "\n      ".join(out)


def arms() -> str:
    """Dos brazos espirales tenues que salen del núcleo."""
    out = []
    for phase, col, op in [(0.0, PINK, 0.42), (math.pi, VIOLET, 0.5)]:
        pts = []
        for k in range(0, 90):
            th = k * 0.075
            r = 30 * math.exp(0.235 * th)
            if r > 160:
                break
            x = C + r * math.cos(th + phase)
            y = C + r * math.sin(th + phase) * SQUASH
            pts.append((x, y))
        d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts)
        out.append(
            f'<path d="{d}" fill="none" stroke="{col}" stroke-width="6" '
            f'stroke-linecap="round" opacity="{f(op * 0.35)}"/>'
        )
        out.append(
            f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2.2" '
            f'stroke-linecap="round" opacity="{f(op * 0.7)}"/>'
        )
    return "\n      ".join(out)


def streak() -> str:
    """Brillo que corre sobre los surcos, como la luz sobre un vinilo."""
    out = []
    for t0, t1 in [(192, 210), (12, 30)]:
        rx, ry = 176, 176 * SQUASH
        p0 = (C + rx * math.cos(math.radians(t0)), C + ry * math.sin(math.radians(t0)))
        p1 = (C + rx * math.cos(math.radians(t1)), C + ry * math.sin(math.radians(t1)))
        out.append(
            f'<path d="M{f(C)} {f(C)} L{f(p0[0])} {f(p0[1])} A{f(rx)} {f(ry)} 0 0 1 {f(p1[0])} {f(p1[1])} Z" '
            f'fill="url(#streak)"/>'
        )
    return "\n      ".join(out)


def glare() -> str:
    """Reflejo del cristal: media luna que sigue el aro arriba a la izquierda."""
    a0, a1, outer, thick = 196, 302, 225, 34
    pts_out, pts_in = [], []
    for k in range(41):
        a = a0 + (a1 - a0) * k / 40
        w = thick * math.sin(math.pi * k / 40) ** 1.2
        pts_out.append((C + outer * math.cos(math.radians(a)), C + outer * math.sin(math.radians(a))))
        pts_in.append((C + (outer - w) * math.cos(math.radians(a)), C + (outer - w) * math.sin(math.radians(a))))
    pts = pts_out + pts_in[::-1]
    worst = max(math.hypot(x - C, y - C) for x, y in pts)
    assert worst < 229, f"el reflejo se sale del cristal ({worst:.1f})"
    d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts) + " Z"
    return f'<path d="{d}" fill="url(#glare)"/>'


def nebula() -> str:
    """Polvo de nebulosa muy tenue: textura del vacío, sin taparlo."""
    out = []
    for cx, cy, rx, ry, rot, grad in [
        (338, 360, 150, 62, -28, "neb-pink"),
        (170, 176, 138, 54, -28, "neb-cyan"),
        (226, 404, 120, 40, -12, "neb-violet"),
    ]:
        out.append(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#{grad})" transform="rotate({rot} {cx} {cy})"/>'
        )
    return "\n  ".join(out)


def svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <title>Andromeda Linux</title>
  <defs>
    <radialGradient id="void" cx="42%" cy="36%" r="72%">
      <stop offset="0" stop-color="#2A1D5C"/>
      <stop offset="0.5" stop-color="{INDIGO}"/>
      <stop offset="1" stop-color="{VOID}"/>
    </radialGradient>
    <radialGradient id="inner-shadow" cx="50%" cy="50%" r="50%">
      <stop offset="0.78" stop-color="{VOID}" stop-opacity="0"/>
      <stop offset="1" stop-color="#000000" stop-opacity="0.6"/>
    </radialGradient>
    <radialGradient id="halo" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{VIOLET}" stop-opacity="0.65"/>
      <stop offset="0.55" stop-color="{VIOLET}" stop-opacity="0.22"/>
      <stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="disk" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{STARLIGHT}"/>
      <stop offset="0.13" stop-color="{PINK}" stop-opacity="0.95"/>
      <stop offset="0.4" stop-color="{VIOLET}" stop-opacity="0.85"/>
      <stop offset="0.78" stop-color="{CYAN}" stop-opacity="0.3"/>
      <stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="core" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#FFFFFF"/>
      <stop offset="0.35" stop-color="{STARLIGHT}" stop-opacity="0.95"/>
      <stop offset="1" stop-color="{PINK}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="streak" gradientUnits="userSpaceOnUse" cx="{f(C)}" cy="{f(C)}" r="178">
      <stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="0.3" stop-color="#E9FBFF" stop-opacity="0.32"/>
      <stop offset="0.75" stop-color="{CYAN}" stop-opacity="0.16"/>
      <stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="m32" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#FFFFFF"/>
      <stop offset="0.3" stop-color="{STARLIGHT}" stop-opacity="0.85"/>
      <stop offset="1" stop-color="{PINK}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="m110" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{STARLIGHT}" stop-opacity="0.8"/>
      <stop offset="0.45" stop-color="{VIOLET}" stop-opacity="0.45"/>
      <stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="sparkle" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.7"/>
      <stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="glare" gradientUnits="userSpaceOnUse" x1="70" y1="90" x2="260" y2="210">
      <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.34"/>
      <stop offset="0.6" stop-color="#FFFFFF" stop-opacity="0.08"/>
      <stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="neb-pink" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{PINK}" stop-opacity="0.16"/>
      <stop offset="1" stop-color="{PINK}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="neb-cyan" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{CYAN}" stop-opacity="0.12"/>
      <stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="neb-violet" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{VIOLET}" stop-opacity="0.2"/>
      <stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="rim" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{CYAN}"/>
      <stop offset="0.5" stop-color="{VIOLET}"/>
      <stop offset="1" stop-color="{PINK}"/>
    </linearGradient>
    <linearGradient id="rim-light" x1="0.2" y1="0" x2="0.8" y2="1">
      <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.55"/>
      <stop offset="0.35" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="0.7" stop-color="#000000" stop-opacity="0"/>
      <stop offset="1" stop-color="#000000" stop-opacity="0.45"/>
    </linearGradient>
  </defs>

  <!-- vacío con profundidad -->
  <circle cx="{f(C)}" cy="{f(C)}" r="236" fill="url(#void)"/>
  {nebula()}
  <g>
    {stars()}
  </g>

  <!-- la galaxia-disco -->
  <g transform="rotate({TILT} {f(C)} {f(C)})">
    <ellipse cx="{f(C)}" cy="{f(C)}" rx="214" ry="78" fill="url(#halo)"/>
    <ellipse cx="{f(C)}" cy="{f(C)}" rx="182" ry="{f(182 * SQUASH)}" fill="url(#disk)"/>
    <g>
      {arms()}
    </g>
    <g>
      {grooves()}
    </g>
    <g>
      {streak()}
    </g>
    <ellipse cx="{f(C)}" cy="{f(C)}" rx="46" ry="25" fill="url(#core)"/>
    <ellipse cx="{f(C)}" cy="{f(C)}" rx="9" ry="6" fill="#FFFFFF"/>
    <!-- M32, pegada al disco -->
    <circle cx="{f(C + 40)}" cy="{f(C - 52)}" r="13" fill="url(#m32)"/>
    <circle cx="{f(C + 40)}" cy="{f(C - 52)}" r="2.6" fill="#FFFFFF"/>
    <!-- M110, más lejos y difusa -->
    <ellipse cx="{f(C - 112)}" cy="{f(C + 86)}" rx="19" ry="12" fill="url(#m110)" transform="rotate(18 {f(C - 112)} {f(C + 86)})"/>
  </g>

  <!-- cristal: sombra donde toca el aro, reflejo arriba a la izquierda -->
  <circle cx="{f(C)}" cy="{f(C)}" r="236" fill="url(#inner-shadow)"/>
  {glare()}

  <!-- aro con bisel: luz arriba a la izquierda, sombra abajo a la derecha -->
  <circle cx="{f(C)}" cy="{f(C)}" r="242.5" fill="none" stroke="{VOID}" stroke-width="2" opacity="0.8"/>
  <circle cx="{f(C)}" cy="{f(C)}" r="236" fill="none" stroke="url(#rim)" stroke-width="11"/>
  <circle cx="{f(C)}" cy="{f(C)}" r="236" fill="none" stroke="url(#rim-light)" stroke-width="11"/>
  <circle cx="{f(C)}" cy="{f(C)}" r="229.5" fill="none" stroke="{STARLIGHT}" stroke-width="1.4" opacity="0.2"/>
</svg>
"""


def main() -> None:
    SVG_OUT.parent.mkdir(parents=True, exist_ok=True)
    PNG_OUT.parent.mkdir(parents=True, exist_ok=True)
    SVG_OUT.write_text(svg(), encoding="utf-8")
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-w", "512", "-h", "512", "-o", str(PNG_OUT), str(SVG_OUT)], check=True)
    else:
        raise SystemExit("Falta rsvg-convert para generar el PNG")
    print(SVG_OUT)
    print(PNG_OUT)


if __name__ == "__main__":
    main()
