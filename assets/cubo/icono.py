#!/usr/bin/env python3
"""El ícono del Cubo: el mismo cubo, con la misma cámara, dibujado en SVG.

    python3 assets/cubo/icono.py > system_files/usr/share/icons/hicolor/scalable/apps/andromeda-cubo.svg

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""
import math
import random

random.seed(7)
YAW, PIT, LADO, LEJOS = -0.52, 0.36, 230, 7.18
CX, CY = 252, 262
HUECO, FUERA = 0.70, 0.93


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def pinta(p):
    """Un punto del Cubo, en el dibujo."""
    x, y, z = p
    x, z = x * math.cos(YAW) + z * math.sin(YAW), -x * math.sin(YAW) + z * math.cos(YAW)
    y, z = y * math.cos(PIT) - z * math.sin(PIT), y * math.sin(PIT) + z * math.cos(PIT)
    k = LEJOS * LADO / 2 / (LEJOS - z)
    return CX + x * k, CY - y * k


CARAS = {"frente": lambda u, v, w=1.0: (u, v, w), "lado": lambda u, v, w=1.0: (w, v, -u), "arriba": lambda u, v, w=1.0: (u, w, -v)}


def poli(cara, puntos, w=1.0):
    return "M" + "L".join(f"{f(x)} {f(y)}" for x, y in (pinta(CARAS[cara](u, v, w)) for u, v in puntos)) + "Z"


def marco(cara, tonos):
    """Los cuatro listones, cada uno con la luz que le toca, y su inglete."""
    a, b = FUERA, HUECO
    lados = [((-a, a), (a, a), (b, b), (-b, b)), ((a, a), (a, -a), (b, -b), (b, b)), ((a, -a), (-a, -a), (-b, -b), (b, -b)), ((-a, -a), (-a, a), (-b, b), (-b, -b))]
    sale = "".join(f'<path d="{poli(cara, l)}" fill="{t}"/>' for l, t in zip(lados, tonos[:4]))
    m = (a + b) / 2 + 0.05
    borde = [(-m, m), (m, m), (m, -m), (-m, -m)]
    sale += f'<path d="{poli(cara, borde)}" fill="none" stroke="{tonos[4]}" stroke-width="2.6" opacity="0.75"/>'
    sale += "".join("<path d=\"M{} {}L{} {}\" stroke=\"#05030F\" stroke-width=\"1.6\" opacity=\"0.55\"/>".format(*map(f, (*pinta(CARAS[cara](sx * a, sy * a)), *pinta(CARAS[cara](sx * b, sy * b))))) for sx in (-1, 1) for sy in (-1, 1))
    h = [(-b, b), (b, b), (b, -b), (-b, -b)]
    return sale + f'<path d="{poli(cara, h)}" fill="{tonos[5]}"/>'


def espiral(giro, color, ancho, opaco):
    pts = []
    for i in range(34):
        a = i / 33 * 5.0
        r = 0.075 * math.exp(0.435 * a)
        x, y = r * math.cos(a + giro), r * math.sin(a + giro) * 0.56
        x, y = x * 0.93 - y * 0.36, y * 0.93 + x * 0.36
        pts.append(pinta(CARAS["frente"](max(-HUECO, min(HUECO, x)), max(-HUECO, min(HUECO, y)))))
    return f'<path d="M{"L".join(f"{f(x)} {f(y)}" for x, y in pts)}" fill="none" stroke="{color}" stroke-width="{ancho}" stroke-linecap="round" stroke-linejoin="round" opacity="{opaco}"/>'


galaxia = "".join(espiral(g, c, w, o) for w, c, o in ((19, "#6D3BE0", 0.26), (10, "#A66BFF", 0.42), (4, "#F3D3FF", 0.95)) for g in (0.2, 0.2 + math.pi))
nucleo = pinta(CARAS["frente"](0, 0))
galaxia += "".join(f'<ellipse cx="{f(nucleo[0])}" cy="{f(nucleo[1])}" rx="{a}" ry="{b}" fill="{c}" opacity="{o}"/>' for a, b, c, o in ((26, 19, "#A66BFF", 0.35), (15, 11, "#E9C9FF", 0.7), (8, 6.5, "#FFFFFF", 1)))
estrellas = ""
for _ in range(16):
    x, y = pinta(CARAS["frente"](random.uniform(-0.64, 0.64), random.uniform(-0.64, 0.64)))
    estrellas += f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(random.uniform(0.9, 2.0))}" fill="#fff" opacity="{f(random.uniform(0.4, 0.9))}"/>'

PADS = [("#5EE89A", (1, 1, 1, 1)), ("#35D3F4", (1, 0, 1, 1)), ("#FFC23D", (0, 1, 0, 0)), ("#FF5B45", (1, 0, 0, 1)), ("#A57BFF", (0, 1, 1, 0))]
pads = ""
for r, (color, puestos) in enumerate(PADS):
    for c, si in enumerate(puestos):
        x0, y0 = -0.63 + c * 0.32, 0.60 - r * 0.247
        q = [(x0, y0), (x0 + 0.285, y0), (x0 + 0.285, y0 - 0.21), (x0, y0 - 0.21)]
        pads += f'<path d="{poli("lado", q)}" fill="{color if si else "#24212B"}"/>'
        if si:
            q = [(x0 + 0.06, y0 - 0.05), (x0 + 0.225, y0 - 0.05), (x0 + 0.225, y0 - 0.14), (x0 + 0.06, y0 - 0.14)]
            pads += f'<path d="{poli("lado", q)}" fill="#fff" opacity="0.38"/>'

b = HUECO
# Cabinas: el planeta por la ventana, el sol en su orilla y una nave que sale.
def globo(r, x0=-0.10, y0=-2.05):
    """La parte del planeta que cabe en la cara, de lado a lado."""
    return [(x, min(b, y0 + math.sqrt(r * r - (x - x0) ** 2))) for x in (-b + 2 * b * i / 14 for i in range(15))] + [(b, -b), (-b, -b)]


planeta = f'<path d="{poli("arriba", globo(2.20))}" fill="#2F7FE0" opacity="0.45"/><path d="{poli("arriba", globo(2.13))}" fill="#BFEFFF"/><path d="{poli("arriba", globo(2.09))}" fill="url(#mar)"/>'
planeta += f'<path d="{poli("arriba", [(-0.60, -0.30), (-0.36, -0.16), (-0.16, -0.20), (-0.22, -0.40), (-0.44, -0.52), (-0.60, -0.48)])}" fill="#3E9B6E"/><path d="{poli("arriba", [(0.02, -0.26), (0.30, -0.22), (0.56, -0.34), (0.32, -0.34)])}{poli("arriba", [(-0.10, -0.52), (0.18, -0.46), (0.42, -0.56), (0.14, -0.58)])}" fill="#fff" opacity="0.75"/>'
sol = pinta(CARAS["arriba"](0.30, 0.10))
planeta += f'<ellipse cx="{f(sol[0])}" cy="{f(sol[1])}" rx="24" ry="9" fill="#FFF3CF" opacity="0.30"/><ellipse cx="{f(sol[0])}" cy="{f(sol[1])}" rx="12" ry="4.6" fill="#FFF8E2"/>'
for x, y, r in ((-0.52, 0.50, 1.5), (-0.30, 0.34, 1.1), (-0.04, 0.54, 1.6), (0.18, 0.40, 1.1), (0.54, 0.52, 1.5), (-0.56, 0.20, 1.0)):
    x, y = pinta(CARAS["arriba"](x, y))
    planeta += f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="#fff" opacity="0.9"/>'
planeta += f'<path d="{poli("arriba", [(-0.46, 0.00), (-0.20, 0.15), (-0.23, 0.18)])}" fill="#67E8F9" opacity="0.9"/><path d="{poli("arriba", [(-0.24, 0.12), (-0.10, 0.17), (-0.02, 0.27), (-0.15, 0.24), (-0.29, 0.20)])}" fill="#fff"/><path d="{poli("arriba", [(-0.22, 0.14), (-0.10, 0.02), (-0.13, 0.17)])}{poli("arriba", [(-0.25, 0.19), (-0.33, 0.33), (-0.17, 0.23)])}" fill="#FFC23D"/>'

# Las aristas que se ven: un tubo de luz por cada una, del color de sus dos caras.
E = 0.972
V = {n: (sx * E, sy * E, sz * E) for n, sx, sy, sz in (("aif", -1, 1, 1), ("adf", 1, 1, 1), ("bif", -1, -1, 1), ("bdf", 1, -1, 1), ("adt", 1, 1, -1), ("ait", -1, 1, -1), ("bdt", 1, -1, -1))}
ARISTAS = [("ait", "adt", "#3DDC97"), ("ait", "aif", "#3DDC97"), ("adt", "bdt", "#FF9A3D"), ("bdt", "bdf", "#FF9A3D"), ("aif", "bif", "#A98BFF"), ("bif", "bdf", "#A98BFF"), ("aif", "adf", "#74C6E8"), ("adf", "adt", "#C9D15A"), ("adf", "bdf", "#E79BD6")]
tubos = ""
for ancho, opaco, blanco in ((26, 0.10, 0), (17, 0.18, 0), (9, 1, 0), (3.4, 0.85, 1)):
    for p, q, color in ARISTAS:
        (x0, y0), (x1, y1) = pinta(V[p]), pinta(V[q])
        tubos += f'<path d="M{f(x0)} {f(y0)}L{f(x1)} {f(y1)}" stroke="{"#fff" if blanco else color}" stroke-width="{ancho}" stroke-linecap="round" opacity="{opaco}"/>'
esferas = "".join(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="url(#acero)"/><circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="none" stroke="#0B0818" stroke-width="1.4" opacity="0.6"/><ellipse cx="{f(x - r * 0.28)}" cy="{f(y - r * 0.40)}" rx="{f(r * 0.34)}" ry="{f(r * 0.20)}" fill="#fff" opacity="0.95"/>'
                  for (x, y), r in ((pinta(V[n]), 11.5 if n in ("ait", "adt", "bdt") else 14.5) for n in ("ait", "adt", "bdt", "aif", "bif", "bdf", "adf")))
polvo = ""
for i in range(150):
    a, r = random.uniform(0, 2 * math.pi), random.uniform(196, 236) + random.gauss(0, 7)
    x, y = 256 + r * math.cos(a), 270 + r * math.sin(a) * 0.40
    if (x - 256) ** 2 + (y - 256) ** 2 < 232 ** 2:
        polvo += f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(random.uniform(0.7, 2.3))}" fill="{random.choice(("#BFE9FF", "#D8C4FF", "#FFC6E6", "#FFFFFF"))}" opacity="{f(random.uniform(0.35, 1))}"/>'

print(f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- El Cubo. Lo dibuja assets/cubo/icono.py. SPDX-FileCopyrightText: 2026 Andromeda Linux. SPDX-License-Identifier: GPL-2.0-or-later -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    <linearGradient id="linea" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#22D3EE"/><stop offset="0.55" stop-color="#8B5CF6"/><stop offset="1" stop-color="#F472B6"/></linearGradient>
    <radialGradient id="cielo" cx="50%" cy="52%" r="52%"><stop offset="0" stop-color="#5A2FC4"/><stop offset="0.45" stop-color="#2A1470"/><stop offset="1" stop-color="#07041A"/></radialGradient>
    <radialGradient id="nube" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#22D3EE" stop-opacity="0.34"/><stop offset="1" stop-color="#22D3EE" stop-opacity="0"/></radialGradient>
    <radialGradient id="rosa" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#F472B6" stop-opacity="0.36"/><stop offset="1" stop-color="#F472B6" stop-opacity="0"/></radialGradient>
    <radialGradient id="acero" cx="38%" cy="30%" r="78%"><stop offset="0" stop-color="#FFFFFF"/><stop offset="0.30" stop-color="#B9B4E6"/><stop offset="0.62" stop-color="#4B3F96"/><stop offset="0.86" stop-color="#1B1442"/><stop offset="1" stop-color="#8F7BE8"/></radialGradient>
    <linearGradient id="cristal" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9FB4FF"/><stop offset="0.25" stop-color="#4B3FE0"/><stop offset="0.5" stop-color="#7A5BFF"/><stop offset="0.75" stop-color="#3A28C4"/><stop offset="1" stop-color="#8FA0FF"/></linearGradient>
    <linearGradient id="cristal2" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#2B1C98"/><stop offset="0.5" stop-color="#5A46F0"/><stop offset="1" stop-color="#24178A"/></linearGradient>
    <linearGradient id="nogal" x1="0" y1="0" x2="1" y2="0.3"><stop offset="0" stop-color="#5E2F18"/><stop offset="0.3" stop-color="#8A4A26"/><stop offset="0.55" stop-color="#6A351B"/><stop offset="0.8" stop-color="#955330"/><stop offset="1" stop-color="#4E2512"/></linearGradient>
    <linearGradient id="esmalte" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5FD6A8"/><stop offset="0.4" stop-color="#1F8F6A"/><stop offset="0.7" stop-color="#3DBB8C"/><stop offset="1" stop-color="#176B50"/></linearGradient>
    <radialGradient id="noche" cx="50%" cy="50%" r="60%"><stop offset="0" stop-color="#3A1C86"/><stop offset="1" stop-color="#080419"/></radialGradient>
    <linearGradient id="orbita" x1="0" y1="0" x2="0.1" y2="1"><stop offset="0" stop-color="#1A1240"/><stop offset="1" stop-color="#0C1C4C"/></linearGradient>
    <linearGradient id="mar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3E9BE6"/><stop offset="1" stop-color="#0F3C80"/></linearGradient>
    <mask id="disco"><circle cx="256" cy="256" r="240" fill="#fff"/></mask>
  </defs>
  <circle cx="256" cy="256" r="244" fill="#05030F"/>
  <g mask="url(#disco)">
    <rect width="512" height="512" fill="url(#cielo)"/>
    <ellipse cx="96" cy="150" rx="190" ry="150" fill="url(#nube)"/><ellipse cx="420" cy="390" rx="190" ry="150" fill="url(#rosa)"/>
    {polvo}
  </g>
  <circle cx="256" cy="256" r="240" fill="none" stroke="url(#linea)" stroke-width="10"/>
  <circle cx="256" cy="256" r="234" fill="none" stroke="#FFFFFF" stroke-width="1.5" opacity="0.18"/>
  <path d="{poli("frente", [(-1, 1), (1, 1), (1, -1), (-1, -1)], 0.955)}{poli("lado", [(-1, 1), (1, 1), (1, -1), (-1, -1)], 0.955)}{poli("arriba", [(-1, 1), (1, 1), (1, -1), (-1, -1)], 0.955)}" fill="#08051A"/>
  {marco("arriba", ("#2BA57B", "url(#esmalte)", "#7CE6BD", "url(#esmalte)", "#C8FFE8", "url(#orbita)"))}{planeta}
  {marco("lado", ("#A3603A", "url(#nogal)", "#4A2412", "url(#nogal)", "#D98F5C", "#15121B"))}{pads}
  {marco("frente", ("url(#cristal)", "url(#cristal2)", "url(#cristal)", "url(#cristal2)", "#D6E0FF", "url(#noche)"))}{estrellas}{galaxia}
  {tubos}
  {esferas}
</svg>''')
