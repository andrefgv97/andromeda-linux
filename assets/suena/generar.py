#!/usr/bin/env python3
"""Andromeda Linux — imágenes de «¿Por qué no suena?»: una pedalera que se enciende.

El camino del sonido es una fila de pedales. El cable trae luz mientras hay señal y se queda
a oscuras justo donde se corta; pisar ese pedal lo arregla. Al final está el bafle, con su
cono, y detrás se asoma Sudo.

La luz viene de arriba a la izquierda. Cada pedal tiene su acabado: crema en polvo (la
entrada), chispa metálica violeta (el programa), martillado turquesa (su volumen) y aluminio
cepillado (el equipo). Lo que se mueve o se enciende va en su propia imagen. Todo al doble de
tamaño. Los textos los pone QML, porque cambian con el idioma.

    python3 assets/suena/generar.py [NOMBRE…]     requiere numpy, opencv, pillow y rsvg-convert
"""

import importlib.util
import math
import sys
from pathlib import Path

import cv2
import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "assets/ventanas"))
import generar as taller  # noqa: E402  (las herramientas de las otras ventanas)
from generar import escalon, grano, ruido, svg  # noqa: E402

ficha = importlib.util.spec_from_file_location("rack", REPO / "assets/estudio/generar.py")
rack = importlib.util.module_from_spec(ficha)
ficha.loader.exec_module(rack)
CROMO, encima, tornillo = rack.CROMO, rack.encima, rack.tornillo

taller.azar = np.random.default_rng(20261223)
azar = taller.azar

E = 2                                                    # todo va al doble
MARGEN = 20 * E                                          # lugar para la sombra alrededor de cada pieza
PEDAL = (186, 288)
CENTRO = (93, 120)                                       # la perilla, la aguja o la mirilla
CONECTORES = (40, 146)                                   # en el canto de arriba
RENDIJA = (28, 182, 130, 14)                             # x, y, ancho, alto de la escalera de luces
INTERRUPTOR = (93, 258)
BAFLE = (212, 260)
TABLERO = (770, 372)
LETRERO = (1008, 164)


def guardar(a, nombre, **opciones):
    return taller.guardar(a, "suena", nombre, **opciones)


def suave(a, radio):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), radio)


def caja(h, w, x, y, ancho, alto, r):
    """Una caja de esquinas redondas, de 0 a 1."""
    return svg(w, h, f'<rect x="{x}" y="{y}" width="{ancho}" height="{alto}" rx="{r}" fill="#fff"/>')[..., 3].astype(np.float32)


def canto(mascara, ancho, r=1.0):
    """La luz sobre un borde redondeado: positiva donde mira a la lámpara, negativa donde no."""
    d = cv2.distanceTransform((mascara > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    p = np.clip(d / ancho, 0, 1)
    alto = suave(np.sqrt(np.clip(1 - (1 - p) ** 2, 0, 1)), r) * ancho
    gy, gx = np.gradient(alto)
    return np.clip(gx * 0.50 + gy * 0.78, -1.4, 1.4) * (mascara > 0.02)


def sombra(mascara, dx, dy, radio, fuerza):
    m = np.roll(np.roll(suave(mascara, radio), dy, 0), dx, 1)
    return np.dstack([np.full((*m.shape, 3), 0.012, np.float32), m * fuerza])


def tinta(color):
    return np.array([int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


# ── Acabados ─────────────────────────────────────────────────────────────────
def relieve(alto, fuerza):
    gy, gx = np.gradient(alto)
    return (gx * 0.5 + gy * 0.78) * fuerza


def crema(h, w):
    """Pintura en polvo color crema: piel de naranja muy fina y una pátina que la oscurece abajo."""
    piel = suave(azar.random((h, w)), 1.5)
    piel = (piel - piel.mean()) / piel.std()
    mancha = ruido(h, w, 190, 3)
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    luz = 0.90 - 0.13 * y + relieve(piel, 0.070) + 0.055 * (mancha - 0.5) + grano(h, w, 0.006)
    return luz[..., None] * tinta("#F2E6C6") * np.array([1.0, 1.0 - 0.012, 0.985 - 0.05])


def chispa(h, w):
    """Laca violeta con hojuelas de metal: cada una mira a un lado y brilla distinto."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    fondo = 0.30 + 0.20 * np.exp(-(((x / w - 0.30) / 0.55) ** 2 + ((y / h - 0.20) / 0.42) ** 2)) - 0.09 * y / h
    color = fondo[..., None] * np.array([0.98, 0.56, 1.62], np.float32)
    for lado, cuantas, fuerza in ((2, 0.050, 0.55), (3, 0.020, 0.80), (4, 0.007, 1.05)):
        celdas = azar.random((h // lado + 2, w // lado + 2)).astype(np.float32)
        brillo = np.where(celdas > 1 - cuantas, azar.random(celdas.shape) ** 1.6, 0).astype(np.float32)
        tono = azar.random(celdas.shape).astype(np.float32)
        brillo = np.kron(brillo, np.ones((lado, lado), np.float32))[:h, :w]
        tono = np.kron(tono, np.ones((lado, lado), np.float32))[:h, :w]
        brillo = suave(brillo, 0.55) * fuerza
        matiz = np.stack([0.75 + 0.25 * np.sin(6.28 * tono), 0.62 + 0.30 * np.sin(6.28 * tono + 2.0), np.ones_like(tono)], -1)
        color = color + brillo[..., None] * matiz * (0.55 + 0.9 * fondo[..., None])
    return color + grano(h, w, 0.008)[..., None]


def charcos(h, w, celda):
    """A qué distancia queda la orilla del charco de pintura más cercano (0 en la orilla)."""
    n, m = h // celda + 3, w // celda + 3
    sy, sx = azar.random((n, m)).astype(np.float32), azar.random((n, m)).astype(np.float32)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / celda + 1
    fy, fx = np.floor(y).astype(int), np.floor(x).astype(int)
    cerca, segundo = np.full((h, w), 9, np.float32), np.full((h, w), 9, np.float32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cy, cx = np.clip(fy + dy, 0, n - 1), np.clip(fx + dx, 0, m - 1)
            d = np.hypot(cy + 0.15 + 0.7 * sy[cy, cx] - y, cx + 0.15 + 0.7 * sx[cy, cx] - x)
            segundo = np.where(d < cerca, cerca, np.minimum(segundo, d))
            cerca = np.minimum(cerca, d)
    return segundo - cerca


def martillado(h, w):
    """Esmalte martillado turquesa: charquitos de pintura redondos, con una vena oscura entre uno y otro."""
    hondo = charcos(h, w, 23)
    alto = suave(1 - np.exp(-hondo / 0.42), 3.0) + 0.10 * ruido(h, w, 9, 2)
    luz = relieve(alto, 4.4)
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    base = 0.66 - 0.19 * y - 0.13 * suave(np.exp(-hondo / 0.13), 1.8) + 0.10 * (ruido(h, w, 120, 2) - 0.5)
    tono = np.clip(base + luz, 0.04, 1.3)
    brillo = np.clip(luz - 0.20, 0, 1) * 1.7
    return tono[..., None] * tinta("#1C8FA6") * 1.12 + brillo[..., None] * np.array([0.75, 0.98, 1.0]) + grano(h, w, 0.006)[..., None]


def aluminio(h, w, color="#8D89A2"):
    """Aluminio cepillado a lo largo: vetas finas y dos franjas de brillo."""
    veta = ruido(h, w, (1.2, 260), 2) * 0.55 + ruido(h, w, (2.4, 90), 2) * 0.45
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    franja = 0.20 * np.exp(-((y - 0.16) / 0.13) ** 2) + 0.10 * np.exp(-((y - 0.72) / 0.10) ** 2)
    luz = 0.60 + franja - 0.10 * y + 0.27 * (veta - 0.5) + grano(h, w, 0.008)
    return luz[..., None] * tinta(color) * 1.30


def desgaste(mascara, color, cuanto):
    """Los golpes de los años: en las orillas la pintura saltó y se ve el metal."""
    h, w = mascara.shape
    d = cv2.distanceTransform((mascara > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    roto = ruido(h, w, 34, 4) * 0.62 + ruido(h, w, 7, 2) * 0.38
    marca = escalon(0.80 - cuanto, 0.83 - cuanto, roto - np.clip(d - 3, 0, 40) / 62)
    marca = suave(marca, 0.7)
    orilla = np.clip(suave(marca, 2.0) - marca, 0, 1)        # el filo de la pintura que quedó
    metal = (0.66 + 0.30 * (ruido(h, w, (3, 40), 2) - 0.5))[..., None] * np.array([0.90, 0.89, 0.98])
    return (color * (1 - marca[..., None]) + metal * marca[..., None]) * (1 - 0.55 * orilla[..., None])


# ── Los pedales ──────────────────────────────────────────────────────────────
def pedal(nombre, acabado, serigrafia, cuanto=0.0, tipo="perilla"):
    w, h = PEDAL[0] * E, PEDAL[1] * E
    W, H = w + 2 * MARGEN, h + 2 * MARGEN
    m = caja(H, W, MARGEN, MARGEN, w, h, 26)
    a = sombra(m, 12, 20, 15, 0.80)
    # Los conectores asoman por el canto de arriba: rosca, tuerca y arandela.
    tuercas = "".join(f'<g transform="translate({MARGEN + x * E} {MARGEN})"><rect x="-13" y="-17" width="26" height="14" rx="2" fill="url(#cromoh)"/>'
                      + "".join(f'<path d="M-13 {y} h26" stroke="#1A1630" stroke-opacity=".65" stroke-width="1.600"/>' for y in (-15, -11.5, -8))
                      + '<rect x="-24" y="-9" width="48" height="12" rx="3" fill="url(#cromoh)"/><path d="M-9 -9 v12 M9 -9 v12" stroke="#14102A" stroke-opacity=".5" stroke-width="2"/><rect x="-24" y="-9" width="48" height="2" rx="1" fill="#fff" opacity=".55"/></g>' for x in CONECTORES)
    encima(a, svg(W, H, tuercas, CROMO))
    color = acabado(H, W).astype(np.float32)
    if cuanto:
        color = desgaste(m, color, cuanto)
    # El canto de la caja fundida y un segundo filo donde empieza la tapa.
    luz = canto(m, 17, 1.4)
    tapa = caja(H, W, MARGEN + 15, MARGEN + 15, w - 30, h - 30, 17)
    filo = canto(tapa, 5, 0.8)
    color = color * (1 + 0.62 * np.clip(luz, 0, 2) + 0.60 * np.clip(luz, -2, 0))[..., None] + np.clip(luz - 0.45, 0, 1)[..., None] * 0.42
    color = color * (1 + 0.24 * filo[..., None])
    encima(a, np.dstack([np.clip(color, 0, 1), m]))
    cx, cy = MARGEN + CENTRO[0] * E, MARGEN + CENTRO[1] * E
    rx, ry, rw, rh = (v * E for v in RENDIJA)
    ix, iy = MARGEN + INTERRUPTOR[0] * E, MARGEN + INTERRUPTOR[1] * E
    piezas = ""
    if tipo == "perilla":
        # La escala: once marcas, de 0 a 10, como en cualquier pedal.
        for i in range(11):
            ang = math.radians(-138 + 27.6 * i)
            s, c = math.sin(ang), -math.cos(ang)
            r1, r2 = 104, 118 if i % 5 == 0 else 113
            piezas += f'<path d="M{cx + r1 * s:.1f} {cy + r1 * c:.1f} L{cx + r2 * s:.1f} {cy + r2 * c:.1f}" stroke="{serigrafia}" stroke-width="{4.5 if i % 5 == 0 else 2.6}" stroke-linecap="round"/>'
    # El canal de la escalera de luces, hundido, y el asiento del interruptor.
    piezas += rack.hueco(MARGEN + rx, MARGEN + ry, rw, rh, 8, "#0A0813")
    piezas += (f'<circle cx="{ix + 3}" cy="{iy + 6}" r="39" fill="#04030C" opacity=".55" filter="url(#b5)"/>')
    piezas += "".join(tornillo(MARGEN + x, MARGEN + y, g) for x, y, g in ((34, 40, 18), (w - 34, 40, 64), (34, h - 36, 41), (w - 34, h - 36, 7)))
    encima(a, svg(W, H, piezas, CROMO))
    guardar(a, nombre, paleta=False)


def perilla():
    """Baquelita negra con costillas y una tapa de aluminio torneado; la marca gira aparte."""
    lado = 112 * E
    r, ang = taller.polar(lado)
    px = 2 / lado
    m = 1 - escalon(0.80 - px, 0.80 + px, r + 0.018 * np.cos(ang * 24))
    a = sombra(m.astype(np.float32), 9, 15, 9, 0.78)
    costilla = 0.5 + 0.5 * np.cos(ang * 24)
    lampara = np.cos(ang + 2.15)                         # arriba a la izquierda
    falda = 0.085 + 0.12 * np.clip(lampara, 0, 1) * (0.35 + 0.65 * costilla) + 0.05 * costilla
    cuerpo = 0.10 + 0.17 * np.clip(lampara, 0, 1) ** 2 + 0.05 * np.clip(-lampara, 0, 1) ** 3
    luz = np.where(r > 0.66, falda, cuerpo)
    luz = luz + 0.34 * np.exp(-((r - 0.655) / 0.012) ** 2) * (0.35 + 0.65 * np.clip(lampara, 0, 1))
    color = luz[..., None] * np.array([1.0, 0.94, 1.22])
    # La tapa: círculos de torno y los brillos en abanico del metal torneado.
    vuelta = np.interp(r.ravel(), np.linspace(0, 1.5, 700), azar.random(700)).reshape(r.shape)
    abanico = sum(f * np.exp(-(np.angle(np.exp(1j * (ang - g))) / s) ** 2) for g, s, f in ((-2.15, 0.42, 0.42), (0.99, 0.36, 0.30), (-0.55, 0.16, 0.09), (2.6, 0.18, 0.10)))
    tapa = 0.46 + abanico + 0.10 * (vuelta - 0.5)
    dentro = 1 - escalon(0.47 - px, 0.47 + px, r)
    color = color * (1 - dentro[..., None]) + (tapa[..., None] * np.array([0.90, 0.87, 1.02])) * dentro[..., None]
    color *= (1 - 0.6 * np.exp(-((r - 0.485) / 0.012) ** 2))[..., None]
    color += (0.5 * np.exp(-((r - 0.462) / 0.006) ** 2) * np.clip(lampara, 0, 1))[..., None]
    encima(a, np.dstack([np.clip(color + grano(lado, lado, 0.008)[..., None], 0, 1), m]).astype(np.float32))
    guardar(a, "perilla")
    guardar(svg(lado, lado, '<rect x="107.500" y="24" width="9" height="50" rx="4.500" fill="#04030C" opacity=".6"/><rect x="108" y="22" width="8" height="50" rx="4" fill="#FFF6E0"/><rect x="109" y="23" width="2.500" height="47" rx="1.200" fill="#fff"/>'), "perilla-marca")


def pisada():
    """El interruptor de pie: tuerca hexagonal, vástago y botón de cromo. Arriba y pisado."""
    lado = 64 * E
    c = lado / 2
    hexa = " ".join(f"{c + 41 * math.cos(math.radians(60 * i + 12)):.1f},{c + 41 * math.sin(math.radians(60 * i + 12)):.1f}" for i in range(6))
    defs = CROMO + """<radialGradient id="domo" cx=".36" cy=".28" r=".82"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".20" stop-color="#DEDAF0"/><stop offset=".46" stop-color="#8F88AE"/><stop offset=".70" stop-color="#3C3658"/><stop offset=".86" stop-color="#6E6790"/><stop offset="1" stop-color="#17122C"/></radialGradient>
      <linearGradient id="hex" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F2EFFC"/><stop offset=".42" stop-color="#8A83A8"/><stop offset="1" stop-color="#2A2444"/></linearGradient>"""
    base = f'<polygon points="{hexa}" fill="url(#hex)" stroke="#14102A" stroke-opacity=".5" stroke-width="1.500"/><circle cx="{c}" cy="{c}" r="34" fill="#0B0816"/><circle cx="{c}" cy="{c}" r="34" fill="none" stroke="#fff" stroke-opacity=".28" stroke-width="1.500"/>'
    for nombre, radio, baja in (("pisada", 30, 0), ("pisada-abajo", 27.5, 1)):
        botón = (f'<circle cx="{c + 3 - baja}" cy="{c + 6 - 3 * baja}" r="{radio}" fill="#000" opacity=".65" filter="url(#b2)"/><circle cx="{c}" cy="{c}" r="{radio}" fill="url(#domo)"/>'
                 f'<ellipse cx="{c - 8}" cy="{c - 12}" rx="12" ry="6.500" fill="#fff" opacity="{.78 - .3 * baja}" transform="rotate(-32 {c - 8} {c - 12})" filter="url(#b2)"/><path d="M{c - 20} {c + 14} A25 25 0 0 0 {c + 20} {c + 14}" fill="none" stroke="#C9B8FF" stroke-opacity=".40" stroke-width="3" filter="url(#b2)"/>'
                 f'<circle cx="{c}" cy="{c}" r="{radio - .8}" fill="none" stroke="#fff" stroke-opacity=".30"/>')
        guardar(svg(lado, lado, base + botón + (f'<circle cx="{c}" cy="{c}" r="{radio}" fill="#000" opacity=".16"/>' if baja else ""), defs), nombre)


def foquitos():
    """La luz de cada pedal: apagada, encendida, ámbar (ojo) y roja (aquí se corta)."""
    lado = 72 * E                                        # con aire alrededor: el halo no debe cortarse
    c = lado / 2
    for nombre, claro, medio, hondo, halo in (("apagado", "#5B5570", "#2A2540", "#100C1E", 0), ("encendido", "#F2FFFF", "#4FE6F7", "#0A6E86", .62),
                                              ("ambar", "#FFF9E4", "#FFC04A", "#A35A08", .62), ("rojo", "#FFF0F0", "#FF4B5C", "#8E0E22", .70)):
        aro = f'<circle cx="{c + 1.5}" cy="{c + 3}" r="21" fill="#000" opacity=".55" filter="url(#b2)"/><circle cx="{c}" cy="{c}" r="20" fill="url(#aro)"/><circle cx="{c}" cy="{c}" r="15" fill="#090613"/>'
        luz = f'<circle cx="{c}" cy="{c}" r="66" fill="url(#h)"/>' if halo else ""
        lente = f'<circle cx="{c}" cy="{c}" r="13.500" fill="url(#l)"/><ellipse cx="{c - 4}" cy="{c - 5}" rx="5" ry="3.200" fill="#fff" opacity="{.95 if halo else .35}" transform="rotate(-30 {c - 4} {c - 5})"/>'
        guardar(svg(lado, lado, luz + aro + (f'<circle cx="{c}" cy="{c}" r="17" fill="{medio}" opacity=".5" filter="url(#b5)"/>' if halo else "") + lente,
                    CROMO + f'<linearGradient id="aro" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F6F3FF"/><stop offset=".5" stop-color="#7C759C"/><stop offset="1" stop-color="#231D3C"/></linearGradient><radialGradient id="h"><stop offset="0" stop-color="{medio}" stop-opacity="{halo}"/><stop offset=".45" stop-color="{medio}" stop-opacity="{halo * .42:.3f}"/><stop offset="1" stop-color="{medio}" stop-opacity="0"/></radialGradient><radialGradient id="l" cx=".42" cy=".38" r=".7"><stop offset="0" stop-color="{claro}"/><stop offset=".45" stop-color="{medio}"/><stop offset="1" stop-color="{hondo}"/></radialGradient>'), f"foco-{nombre}")


def mirilla():
    """El portillo del pedal del programa: aro de latón con cuatro tornillos y vidrio abombado."""
    lado = 112 * E
    c = lado / 2
    defs = CROMO + """<linearGradient id="laton" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFF3C8"/><stop offset=".28" stop-color="#D9AE55"/><stop offset=".55" stop-color="#8A5F1E"/><stop offset=".78" stop-color="#C6963C"/><stop offset="1" stop-color="#4A2F0C"/></linearGradient>
      <radialGradient id="fondo" cx=".5" cy=".42" r=".62"><stop offset="0" stop-color="#2B2150"/><stop offset=".7" stop-color="#120C28"/><stop offset="1" stop-color="#05030E"/></radialGradient>"""
    aro = f'<circle cx="{c + 4}" cy="{c + 8}" r="94" fill="#04030C" opacity=".6" filter="url(#b5)"/><circle cx="{c}" cy="{c}" r="92" fill="url(#laton)"/><circle cx="{c}" cy="{c}" r="91" fill="none" stroke="#FFF7DC" stroke-opacity=".6" stroke-width="2"/><circle cx="{c}" cy="{c}" r="73" fill="none" stroke="#3A2408" stroke-opacity=".8" stroke-width="5"/><circle cx="{c}" cy="{c}" r="71" fill="url(#fondo)"/>'
    for g in (45, 135, 225, 315):
        x, y = c + 82 * math.cos(math.radians(g)), c + 82 * math.sin(math.radians(g))
        aro += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6.500" fill="#5A3C10"/><circle cx="{x - .7:.1f}" cy="{y - .9:.1f}" r="5.400" fill="#E9C679"/><path d="M{x - 4:.1f} {y - 2:.1f} l7 4" stroke="#4A2F0C" stroke-width="1.800"/>'
    a = svg(lado, lado, aro, defs)
    cepillo = np.interp(taller.polar(lado)[1].ravel(), np.linspace(-math.pi, math.pi, 900), azar.random(900)).reshape(lado, lado)
    r = taller.polar(lado)[0]
    zona = ((r > 0.66) & (r < 0.81))[..., None]
    a[..., :3] = np.where(zona, a[..., :3] * (0.93 + 0.14 * cepillo[..., None]), a[..., :3])
    guardar(a, "mirilla")
    # El vidrio va encima del ícono: reflejo de ventana arriba y un filo abajo.
    guardar(svg(lado, lado, f'<circle cx="{c}" cy="{c}" r="71" fill="url(#v)"/><path d="M{c - 56} {c - 18} A60 60 0 0 1 {c + 34} {c - 48} A84 84 0 0 0 {c - 56} {c - 18}" fill="#fff" opacity=".34" filter="url(#b2)"/><path d="M{c - 30} {c + 55} A62 62 0 0 0 {c + 50} {c + 36}" fill="none" stroke="#CFC4FF" stroke-opacity=".38" stroke-width="4" filter="url(#b2)"/>',
                CROMO + '<radialGradient id="v" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".78" stop-color="#0A0618" stop-opacity=".10"/><stop offset="1" stop-color="#04020C" stop-opacity=".78"/></radialGradient>'), "mirilla-vidrio")


def aguja():
    """El medidor redondo de la entrada: carátula de papel, escala y vidrio. La aguja la mueve QML."""
    lado = 112 * E
    c = lado / 2
    px, py, radio = c, c + 34, 78                        # de dónde nace la aguja y hasta dónde llega
    r, _ = taller.polar(lado)
    fibra = ruido(lado, lado, (3, 12), 2)
    y = np.linspace(0, 1, lado, dtype=np.float32)[:, None]
    papel = (0.97 - 0.10 * y + 0.04 * (fibra - 0.5) + grano(lado, lado, 0.010))[..., None] * np.array([0.99, 0.93, 0.78])
    papel *= (1 - 0.30 * escalon(0.42, 0.66, r))[..., None]
    marcas = ""
    for i in range(13):
        ang = math.radians(-50 + 100 * i / 12)
        s, k = math.sin(ang), -math.cos(ang)
        largo = 15 if i % 3 == 0 else 9
        color = "#C41E3A" if i > 9 else "#2D201C"
        marcas += f'<path d="M{px + radio * s:.1f} {py + radio * k:.1f} L{px + (radio + largo) * s:.1f} {py + (radio + largo) * k:.1f}" stroke="{color}" stroke-width="{4 if i % 3 == 0 else 2.2}"/>'
    def arco(a, b, rr):
        a, b = math.radians(a), math.radians(b)
        return f"M{px + rr * math.sin(a):.1f} {py - rr * math.cos(a):.1f} A{rr} {rr} 0 0 1 {px + rr * math.sin(b):.1f} {py - rr * math.cos(b):.1f}"
    marcas += f'<path d="{arco(-50, 29, radio)}" fill="none" stroke="#2D201C" stroke-width="2.600"/><path d="{arco(29, 50, radio + 2)}" fill="none" stroke="#C41E3A" stroke-width="7"/>'
    defs = CROMO + '<linearGradient id="aro" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".3" stop-color="#B8B1D2"/><stop offset=".56" stop-color="#4A4468"/><stop offset=".8" stop-color="#8D86AE"/><stop offset="1" stop-color="#1B1632"/></linearGradient>'
    a = svg(lado, lado, f'<circle cx="{c + 4}" cy="{c + 8}" r="94" fill="#04030C" opacity=".6" filter="url(#b5)"/><circle cx="{c}" cy="{c}" r="92" fill="url(#aro)"/><circle cx="{c}" cy="{c}" r="91" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="2"/><circle cx="{c}" cy="{c}" r="81" fill="#0A0715"/>', defs)
    disco = 1 - escalon(0.695, 0.712, r)
    encima(a, np.dstack([papel, disco]).astype(np.float32))
    m = svg(lado, lado, marcas)
    m[..., 3] *= disco
    encima(a, m)
    guardar(a, "aguja")
    vidrio = svg(lado, lado, f'<path d="M{c - 74} {c + 34} A81 81 0 0 0 {c + 74} {c + 34} Z" fill="#14101F"/><path d="M{c - 74} {c + 34} H{c + 74}" stroke="#fff" stroke-opacity=".20" stroke-width="2"/><circle cx="{c}" cy="{c + 40}" r="7" fill="url(#tornillo)"/><circle cx="{c}" cy="{c}" r="80" fill="url(#v)"/><path d="M{c - 62} {c - 22} A66 66 0 0 1 {c + 38} {c - 54} A92 92 0 0 0 {c - 62} {c - 22}" fill="#fff" opacity=".40" filter="url(#b2)"/>',
                 CROMO + '<radialGradient id="v" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".82" stop-color="#1A1208" stop-opacity=".05"/><stop offset="1" stop-color="#0A0604" stop-opacity=".60"/></radialGradient>')
    vidrio[..., 3] *= 1 - escalon(0.715, 0.728, r)
    guardar(vidrio, "aguja-vidrio")


def cintas():
    """Cinta de carrocero, la que se usa para apuntar qué es cada cosa. Tres pedazos rotos distinto."""
    w, h = 158 * E, 32 * E
    for n in range(3):
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        fibra = ruido(h, w, (60, 2.2), 2) * 0.6 + ruido(h, w, (3, 30), 2) * 0.4
        arruga = suave(ruido(h, w, (90, 9), 2), 1.2)
        luz = 0.95 + 0.09 * (fibra - 0.5) + relieve(arruga, 1.1) - 0.05 * y / h + grano(h, w, 0.010)
        color = luz[..., None] * tinta("#EFE3BE")
        # Los dos cortes, a mano: picos irregulares.
        izq = 8 + 5 * ruido(h, 8, (7, 8), 2)[:, :1] + 2 * ((np.arange(h) // 5) % 2)[:, None]
        der = w - 8 - 5 * ruido(h, 8, (6, 8), 2)[:, :1] - 2 * ((np.arange(h) // 4) % 2)[:, None]
        m = (np.clip(x - izq, 0, 1) * np.clip(der - x, 0, 1) * np.clip(y - 5, 0, 1) * np.clip(h - 9 - y, 0, 1)).astype(np.float32)
        a = sombra(m, 2, 4, 2.4, 0.5)
        encima(a, np.dstack([np.clip(color, 0, 1), m * 0.97]).astype(np.float32))
        guardar(a, f"cinta-{n + 1}")


def clavijas():
    """La clavija de cada cable, de pie: conectada (entra en el pedal) y suelta (con la punta al aire)."""
    w, h = 26 * E, 92 * E
    c = w / 2
    defs = CROMO + """<linearGradient id="funda" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0B0816"/><stop offset=".22" stop-color="#4A4368"/><stop offset=".40" stop-color="#1D1832"/><stop offset=".8" stop-color="#100C20"/><stop offset="1" stop-color="#2A2444"/></linearGradient>
      <linearGradient id="oro" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5A3C10"/><stop offset=".24" stop-color="#FFF0BF"/><stop offset=".45" stop-color="#D4A548"/><stop offset=".8" stop-color="#7A531A"/><stop offset="1" stop-color="#C6963C"/></linearGradient>"""
    resorte = "".join(f'<rect x="{c - 7}" y="{y}" width="14" height="4.200" rx="2" fill="url(#cromoh)"/>' for y in range(4, 34, 5))
    cuerpo = (f'<rect x="{c - 8}" y="0" width="16" height="36" rx="5" fill="url(#funda)"/>{resorte}<rect x="{c - 13}" y="32" width="26" height="14" rx="3" fill="url(#cromoh)"/>'
              f'<path d="M{c - 15} 46 h30 v62 a4 4 0 0 1 -4 4 h-22 a4 4 0 0 1 -4 -4 z" fill="url(#cromoh)"/>' + "".join(f'<path d="M{c - 15} {y} h30" stroke="#14102A" stroke-opacity=".42" stroke-width="1.500"/>' for y in range(52, 80, 4))
              + f'<rect x="{c - 15}" y="84" width="30" height="7" fill="#22D3EE" opacity=".85"/><rect x="{c - 15}" y="84" width="30" height="7" fill="url(#cromoh)" opacity=".35"/>')
    punta = f'<rect x="{c - 5}" y="112" width="10" height="42" fill="url(#oro)"/><rect x="{c - 5}" y="140" width="10" height="4" fill="#0C0916"/><path d="M{c - 5} 144 h10 l-1.500 9 l1.500 5 q-1 12 -5 15 q-4 -3 -5 -15 l1.500 -5 z" fill="url(#oro)"/>'
    for nombre, partes in (("clavija", cuerpo), ("clavija-suelta", punta + cuerpo)):
        a = svg(w, h, partes, defs)
        s = sombra(a[..., 3].astype(np.float32), 5, 5, 3, 0.55)
        guardar(encima(s, a.astype(np.float32)), nombre)


# ── La pedalera ──────────────────────────────────────────────────────────────
def tablero():
    """Rieles de aluminio, alfombra de lazo para pegar los pedales y dos tapas de nogal."""
    w, h = TABLERO[0] * E, TABLERO[1] * E
    W, H = w + 2 * MARGEN, h + 2 * MARGEN
    m = caja(H, W, MARGEN, MARGEN, w, h, 20)
    a = sombra(m, 10, 26, 20, 0.85)
    # La alfombra: lazos cortos y desordenados, con luz de arriba.
    lazo = ruido(H, W, 5, 2) * 0.62 + ruido(H, W, (4, 9), 1) * 0.38
    peine = ruido(H, W, (150, 60), 2)
    luz = relieve(suave(lazo, 0.9), 1.25)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    foco = 0.75 + 0.65 * np.exp(-(((x / W - 0.36) / 0.55) ** 2 + ((y / H - 0.10) / 0.62) ** 2))
    tono = np.clip(0.105 + 0.050 * (lazo - 0.5) + 0.030 * (peine - 0.5) + luz * 0.62, 0.012, 1) * foco
    color = tono[..., None] * np.array([1.0, 0.88, 1.55])
    encima(a, np.dstack([np.clip(color, 0, 1), m]).astype(np.float32))
    # Los dos rieles, con su canal.
    for ry, rh in ((0, 34), (h - 42, 42)):
        riel = aluminio(rh, w, "#A7A2BC")
        yy = np.linspace(0, 1, rh, dtype=np.float32)[:, None]
        perfil = 1.0 + 0.50 * np.exp(-((yy - 0.07) / 0.06) ** 2) - 0.68 * np.exp(-((yy - 0.52) / 0.13) ** 2) + 0.24 * np.exp(-((yy - 0.70) / 0.05) ** 2) - 0.45 * np.exp(-((yy - 1.0) / 0.08) ** 2)
        riel = np.clip(riel * perfil[..., None], 0, 1)
        capa = np.zeros((H, W, 4), np.float32)
        capa[MARGEN + ry:MARGEN + ry + rh, MARGEN:MARGEN + w] = np.dstack([riel, np.ones((rh, w))])
        capa[..., 3] *= m
        s = sombra(capa[..., 3].copy(), 0, 8, 6, 0.75)
        s[..., 3] *= m
        encima(a, s)
        encima(a, capa)
    # Las tapas de madera, a los lados.
    for lado in (0, w - 28 * E):
        t = 28 * E
        n = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        onda = (ruido(h, t, (260, 30), 2) - 0.5) * 26
        xx = np.arange(t, dtype=np.float32)[None, :] + onda
        anillos = 0.5 + 0.5 * np.sin(xx * 0.62 + 5 * ruido(h, t, (340, 60), 1))
        poro = (ruido(h, t, (34, 1.6), 1) > 0.80) * 0.20
        madera = (0.34 + 0.20 * anillos + 0.10 * ruido(h, t, (90, 4), 2) - poro - 0.06 * n)[..., None] * np.array([1.02, 0.56, 0.38])
        borde = caja(H, W, MARGEN + lado, MARGEN - 4, t, h + 8, 14)
        cc = np.zeros((H, W, 3), np.float32)
        cc[MARGEN - 4:MARGEN + h + 4, MARGEN + lado:MARGEN + lado + t] = np.pad(madera, ((4, 4), (0, 0), (0, 0)), mode="edge")
        l = canto(borde, 12, 1.2)
        cc = cc * (1 + 0.75 * l)[..., None] + np.clip(l - 0.3, 0, 1)[..., None] * 0.30
        encima(a, sombra(borde, 6, 6, 7, 0.65))
        encima(a, np.dstack([np.clip(cc, 0, 1), borde]))
        encima(a, svg(W, H, tornillo(MARGEN + lado + t / 2, MARGEN + 40, 25) + tornillo(MARGEN + lado + t / 2, MARGEN + h - 40, 70), CROMO))
    guardar(a, "tablero", paleta=True)


# ── El bafle ─────────────────────────────────────────────────────────────────
CONO = (106, 104, 82)                                    # centro y radio del altavoz, en el bafle


def bafle():
    w, h = BAFLE[0] * E, BAFLE[1] * E
    W, H = w + 2 * MARGEN, h + 2 * MARGEN
    m = caja(H, W, MARGEN, MARGEN, w, h, 22)
    a = sombra(m, 12, 22, 17, 0.85)
    # Vinil con grano de cuero, como el de los amplificadores.
    celdas = suave(1 - np.abs(2 * ruido(H, W, 9, 2) - 1), 0.8)
    luz = relieve(celdas, 0.95)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    tono = 0.155 - 0.045 * y + 0.045 * (celdas - 0.5) + luz + np.clip(luz - 0.05, 0, 1) * 1.1 + grano(H, W, 0.004)
    color = np.clip(tono, 0.01, 1)[..., None] * np.array([0.98, 0.74, 1.52])
    l = canto(m, 20, 1.6)
    color = color * (1 + 0.85 * l)[..., None] + np.clip(l - 0.4, 0, 1)[..., None] * 0.20
    encima(a, np.dstack([np.clip(color, 0, 1), m]))
    # La boca, hundida, con su cordón claro alrededor.
    bx, by, bw, bh = MARGEN + 26, MARGEN + 26, w - 52, 182 * E - 26
    encima(a, svg(W, H, f'<rect x="{bx - 7}" y="{by - 7}" width="{bw + 14}" height="{bh + 14}" rx="17" fill="#05030C"/><rect x="{bx - 3}" y="{by - 3}" width="{bw + 6}" height="{bh + 6}" rx="14" fill="none" stroke="#E9DFC4" stroke-width="5"/>'
                        f'<rect x="{bx - 4.500}" y="{by - 5}" width="{bw + 9}" height="{bh + 9}" rx="15" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1.200"/>'))
    trenza = np.zeros((H, W), np.float32)
    trenza[(np.add.outer(np.arange(H), np.arange(W)) // 4) % 2 == 0] = 1
    cordon = svg(W, H, f'<rect x="{bx - 3}" y="{by - 3}" width="{bw + 6}" height="{bh + 6}" rx="14" fill="none" stroke="#3A2F1C" stroke-width="5"/>')
    cordon[..., 3] *= trenza * 0.34
    encima(a, cordon)
    # La tela: trama plateada y violeta. Se ve a través, por eso se abre la boca en el alfa.
    boca = caja(H, W, bx, by, bw, bh, 11)
    ty, tx = np.mgrid[0:H, 0:W]
    trama = 0.5 + 0.5 * np.sin(tx * math.pi / 2.5) * np.where((ty // 5) % 2 == 0, 1, -1)
    hilo = 0.5 + 0.5 * np.sin(ty * math.pi / 2.5)
    brillo = 0.18 + 0.17 * trama * (0.55 + 0.45 * hilo) + 0.10 * (ruido(H, W, (5, 40), 2) - 0.5)
    rayo = ((tx // 5 + ty // 5) % 9 == 0) * 0.17
    tela = (brillo + rayo)[..., None] * np.array([0.92, 0.84, 1.24]) * (1.12 - 0.42 * (ty / H))[..., None]
    alfa_tela = np.clip(0.60 + 0.34 * trama - 0.16 * hilo, 0, 1)
    dentro = canto(boca, 26, 3) * -1
    tela = tela * (1 + 0.30 * np.clip(dentro, -1, 1))[..., None]
    b = boca[..., None]
    a[..., :3] = a[..., :3] * (1 - b) + np.clip(tela, 0, 1) * b
    a[..., 3] = a[..., 3] * (1 - boca) + alfa_tela * boca
    techo = svg(W, H, f'<rect x="{bx}" y="{by}" width="{bw}" height="34" fill="url(#t)"/><rect x="{bx}" y="{by}" width="16" height="{bh}" fill="url(#i)"/>',
                '<linearGradient id="t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity=".75"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient><linearGradient id="i" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000" stop-opacity=".5"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>')
    techo[..., 3] *= boca
    encima(a, techo)
    # Las esquineras, la placa del nombre y el conector de arriba.
    piezas = ""
    for x, yy, sx, sy in ((0, 0, 1, 1), (w, 0, -1, 1), (0, h, 1, -1), (w, h, -1, -1)):
        piezas += (f'<g transform="translate({MARGEN + x} {MARGEN + yy}) scale({sx} {sy})"><path d="M-3 46 V18 A21 21 0 0 1 18 -3 H46 A46 46 0 0 1 -3 46 Z" fill="#000" opacity=".5" transform="translate(2 4)" filter="url(#b2)"/>'
                   f'<path d="M-3 46 V18 A21 21 0 0 1 18 -3 H46 A46 46 0 0 1 -3 46 Z" fill="url(#esq)"/><path d="M-1.500 44 V18 A19.500 19.500 0 0 1 18 -1.500 H44" fill="none" stroke="#fff" stroke-opacity="{.75 if sx + sy == 2 else .3}" stroke-width="2"/><circle cx="17" cy="17" r="6" fill="#2A2444"/><circle cx="16.400" cy="16.400" r="5" fill="url(#tornillo)"/></g>')
    px, py, pw, ph = MARGEN + 28 * E, MARGEN + 200 * E, w - 56 * E, 42 * E
    piezas += (f'<rect x="{px + 3}" y="{py + 6}" width="{pw}" height="{ph}" rx="9" fill="#000" opacity=".6" filter="url(#b2)"/><rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="9" fill="url(#placa)"/><rect x="{px + 1}" y="{py + 1}" width="{pw - 2}" height="{ph - 2}" rx="8" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="1.600"/>'
               + "".join(f'<circle cx="{px + dx}" cy="{py + ph / 2}" r="5" fill="#2A2444"/><circle cx="{px + dx - .6}" cy="{py + ph / 2 - .8}" r="4.200" fill="url(#tornillo)"/>' for dx in (12, pw - 12)))
    jx = MARGEN + 34 * E
    piezas += f'<g transform="translate({jx} {MARGEN})"><rect x="-13" y="-17" width="26" height="14" rx="2" fill="url(#cromoh)"/><path d="M-13 -15 h26 M-13 -11.500 h26 M-13 -8 h26" stroke="#1A1630" stroke-opacity=".65" stroke-width="1.600"/><rect x="-24" y="-9" width="48" height="12" rx="3" fill="url(#cromoh)"/><path d="M-9 -9 v12 M9 -9 v12" stroke="#14102A" stroke-opacity=".5" stroke-width="2"/></g>'
    capa = svg(W, H, piezas, CROMO + '<linearGradient id="esq" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F8F6FF"/><stop offset=".35" stop-color="#A69FC2"/><stop offset=".7" stop-color="#544D74"/><stop offset="1" stop-color="#8D86AE"/></linearGradient><linearGradient id="placa" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F3F0FC"/><stop offset=".5" stop-color="#BDB7D2"/><stop offset="1" stop-color="#8780A2"/></linearGradient>')
    veta = ruido(H, W, (1.4, 200), 2)
    zona = np.zeros((H, W), np.float32)
    zona[py:py + ph, px:px + pw] = 1
    capa[..., :3] *= (1 + 0.16 * (veta - 0.5) * zona)[..., None]
    encima(a, capa)
    guardar(a, "bafle", paleta=False)


def cono():
    """El altavoz, detrás de la tela: aro de goma, cono de papel y el domo. Se mueve con el sonido."""
    lado = CONO[2] * 2 * E
    r, ang = taller.polar(lado)
    px = 2 / lado
    m = 1 - escalon(0.985 - px, 0.985 + px, r)
    lampara = np.cos(ang + 2.15)
    luz = np.full_like(r, 0.10)
    goma = np.exp(-((r - 0.86) / 0.055) ** 2)
    luz += goma * (0.14 + 0.20 * lampara)
    papel = (r < 0.80) & (r >= 0.30)
    fibra = ruido(lado, lado, (9, 9), 3)
    luz = np.where(papel, 0.21 - 0.17 * lampara * (r - 0.25) + 0.08 * (fibra - 0.5) + 0.018 * np.cos(r * 90), luz)
    domo = r < 0.30
    luz = np.where(domo, 0.24 + 0.34 * np.exp(-(((r * np.cos(ang) + 0.10) / 0.12) ** 2 + ((r * np.sin(ang) + 0.12) / 0.10) ** 2)) + 0.12 * lampara * r / 0.3, luz)
    luz *= 1 - 0.55 * np.exp(-((r - 0.305) / 0.014) ** 2) - 0.45 * np.exp(-((r - 0.795) / 0.014) ** 2)
    color = np.clip(luz + grano(lado, lado, 0.007), 0, 1)[..., None] * np.array([1.0, 0.90, 1.32])
    guardar(np.dstack([color, m]), "cono")
    # Y la luz que lo acompaña cuando llega el sonido.
    halo = np.exp(-(r / 0.52) ** 2)
    guardar(np.dstack([0.45 + 0.35 * r, 0.62 + 0.20 * (1 - r), np.ones_like(r), np.clip(halo * 0.75 * (1 - escalon(0.86, 1.0, r)), 0, 1)]), "cono-luz")


def letrero():
    """La pantalla de abajo: acrílico ahumado en un marco de aluminio, con la malla de puntos apenas visible."""
    w, h = LETRERO[0] * E, LETRERO[1] * E
    W, H = w + 2 * MARGEN, h + 2 * MARGEN
    m = caja(H, W, MARGEN, MARGEN, w, h, 24)
    a = sombra(m, 8, 18, 14, 0.75)
    marco = aluminio(H, W, "#8F8AA6")
    l = canto(m, 9, 0.9)
    marco = marco * (1 + 0.60 * l)[..., None] + np.clip(l - 0.3, 0, 1)[..., None] * 0.35
    encima(a, np.dstack([np.clip(marco, 0, 1), m]).astype(np.float32))
    vidrio = caja(H, W, MARGEN + 18, MARGEN + 18, w - 36, h - 36, 13)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    puntos = ((x % 6 < 3.4) & (y % 6 < 3.4)).astype(np.float32)
    tono = 0.028 + 0.010 * puntos + 0.022 * np.exp(-((y / H - 0.12) / 0.20) ** 2)
    color = np.clip(tono, 0, 1)[..., None] * np.array([1.0, 0.86, 1.9])
    encima(a, np.dstack([np.full((H, W, 3), 0.012, np.float32), caja(H, W, MARGEN + 14, MARGEN + 14, w - 28, h - 28, 16)]))
    encima(a, np.dstack([color, vidrio]).astype(np.float32))
    b = MARGEN + 18
    reflejo = svg(W, H, f'<path d="M{b} {b} H{b + 620} L{b + 420} {H - b} H{b} Z" fill="#fff" opacity=".030"/><path d="M{b + 700} {b} H{b + 790} L{b + 590} {H - b} H{b + 500} Z" fill="#fff" opacity=".024"/><rect x="{b}" y="{b}" width="{w - 36}" height="26" fill="url(#t)"/><rect x="{b}" y="{H - b - 3}" width="{w - 36}" height="3" fill="#B9A8FF" opacity=".16"/>',
                  '<linearGradient id="t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity=".7"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>')
    reflejo[..., 3] *= vidrio
    encima(a, reflejo)
    guardar(a, "letrero", paleta=False)


def sudo():
    """Sudo DJ sin sus notas: las notas van aparte, para que solo floten cuando hay sonido."""
    from PIL import Image
    a = np.asarray(Image.open(rack.SUDO).convert("RGBA"), np.float32) / 255
    cuantas, partes, datos, _ = cv2.connectedComponentsWithStats((a[..., 3] > 0.02).astype(np.uint8), connectivity=8)
    cuerpo = 1 + int(np.argmax(datos[1:, cv2.CC_STAT_AREA]))
    notas = [i for i in range(1, cuantas) if i != cuerpo and datos[i, cv2.CC_STAT_AREA] > 300 and datos[i, cv2.CC_STAT_TOP] < 170]
    solo = a.copy()
    for n, i in enumerate(sorted(notas, key=lambda i: datos[i, cv2.CC_STAT_LEFT])):
        x, y, w, h = datos[i, :4]
        nota = a[y - 2:y + h + 2, x - 2:x + w + 2].copy()
        nota[..., 3] *= partes[y - 2:y + h + 2, x - 2:x + w + 2] == i
        guardar(nota, f"nota-{n + 1}")
        solo[..., 3] = np.where(partes == i, 0, solo[..., 3])
    guardar(solo, "sudo")


PIEZAS = {
    "pedal-entrada": lambda: pedal("pedal-entrada", crema, "#3A2A20", 0.16, "aguja"),
    "pedal-programa": lambda: pedal("pedal-programa", chispa, "#F6EFFF", 0.0, "mirilla"),
    "pedal-suyo": lambda: pedal("pedal-suyo", martillado, "#EFFFFF", 0.10),
    "pedal-equipo": lambda: pedal("pedal-equipo", aluminio, "#1B1530", 0.0),
    "perilla": perilla, "pisada": pisada, "focos": foquitos, "mirilla": mirilla, "aguja": aguja, "cintas": cintas, "clavijas": clavijas,
    "tablero": tablero, "bafle": bafle, "cono": cono, "letrero": letrero, "sudo": sudo,
}

if __name__ == "__main__":
    for nombre in sys.argv[1:] or PIEZAS:
        PIEZAS[nombre]()
