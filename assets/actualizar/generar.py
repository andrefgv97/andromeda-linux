#!/usr/bin/env python3
"""Andromeda Linux — imágenes de «Actualizar ahora»: el correo neumático.

En los edificios de antes, las cartas viajaban en cápsulas empujadas por aire dentro de tubos.
Aquí llega así cada versión: la cápsula sale de lo publicado, cruza el tubo de vidrio mientras
baja y cae en la ventanilla de tu equipo. En la pared, de duela pintada, cuelgan el aviso con
lo que trae, el manómetro que mide la velocidad y el botón.

La lámpara está arriba a la izquierda. Lo que se enciende va en su propia imagen y los textos
los pone QML (salvo los sellos). Todo al doble de tamaño.

    python3 assets/actualizar/generar.py [NOMBRE…]     requiere numpy, opencv, pillow y rsvg-convert
"""

import importlib.util
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "assets/ventanas"))
import generar as taller  # noqa: E402
from generar import LETRAS, escalon, grano, polar, ruido, svg  # noqa: E402

ficha = importlib.util.spec_from_file_location("pedalera", REPO / "assets/suena/generar.py")
pedalera = importlib.util.module_from_spec(ficha)
ficha.loader.exec_module(pedalera)
suave, caja, canto, tinta, encima = (getattr(pedalera, n) for n in ("suave", "caja", "canto", "tinta", "encima"))

azar = taller.azar = np.random.default_rng(20261223)

E = 2
ANCHO, ALTO = 960, 600
MARGEN = 18 * E
# La pared y el tubo siguen más allá del marco: así llenan una ventana de cualquier forma.
PARED = (-160, -200, 1280, 1000)          # desde dónde y cuánto; la textura, a 1.5
TUBO_DESDE = -320
# El camino del tubo, por su centro: derecho hasta CODO_X, una curva de radio CODO y hacia abajo.
TUBO_Y, CODO_X, CODO, GRUESO = 74, 770, 110, 56
BAJADA_X = CODO_X + CODO
RECEPTOR = (800, 206, 160 - 16, 170)     # dónde va y cuánto mide
VENTANA = (822 - 800, 24, 100, 104)      # el hueco, dentro del receptor
LETRERO = (540, 391, 390, 74)            # el letrero que dice cómo va
CHAPA = (30, 7, 118, 25)                 # la plaquita de donde sale el tubo
CUELLO = 44                              # lo que mide el tubito del que cuelga el manómetro

LATON = """<linearGradient id="lv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5B3A10"/><stop offset=".10" stop-color="#E9BE62"/><stop offset=".24" stop-color="#FFF3CC"/><stop offset=".40" stop-color="#D79E3C"/><stop offset=".66" stop-color="#8A5B1B"/><stop offset=".86" stop-color="#4A2D0B"/><stop offset="1" stop-color="#A9742A"/></linearGradient>
  <linearGradient id="lh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5B3A10"/><stop offset=".10" stop-color="#E9BE62"/><stop offset=".24" stop-color="#FFF3CC"/><stop offset=".40" stop-color="#D79E3C"/><stop offset=".66" stop-color="#8A5B1B"/><stop offset=".86" stop-color="#4A2D0B"/><stop offset="1" stop-color="#A9742A"/></linearGradient>
  <linearGradient id="ld" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFF0C2"/><stop offset=".30" stop-color="#D9A244"/><stop offset=".62" stop-color="#8F611F"/><stop offset="1" stop-color="#C48E3A"/></linearGradient>
  <radialGradient id="lt" cx=".36" cy=".30" r=".9"><stop offset="0" stop-color="#FFF6DA"/><stop offset=".40" stop-color="#D59C3B"/><stop offset="1" stop-color="#4E300C"/></radialGradient>
  <filter id="b1" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="1.600"/></filter><filter id="b4" x="-40%" y="-40%" width="180%" height="190%"><feGaussianBlur stdDeviation="5"/></filter><filter id="b9" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="11"/></filter>"""


def guardar(a, nombre, grande=False):
    if not grande:
        return taller.guardar(np.asarray(a, np.float32), "actualizar", nombre)
    destino = taller.PLASMOIDES / "org.andromeda.actualizar/contents/images" / f"{nombre}.webp"
    destino.parent.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    im.save(destino, quality=88, alpha_quality=95, method=6)
    print(f"actualizar/{nombre}.webp", im.size, destino.stat().st_size // 1024, "kB")
    return im


def tornillo(x, y, giro, r=9.5):
    return (f'<circle cx="{x + 2}" cy="{y + 3.500}" r="{r}" fill="#04020C" opacity=".6"/><circle cx="{x}" cy="{y}" r="{r}" fill="url(#lt)"/>'
            f'<g transform="rotate({giro} {x} {y})"><path d="M{x - r * 0.72} {y} h{r * 1.44}" stroke="#2A1804" stroke-width="{r * 0.30}" stroke-linecap="round"/><path d="M{x - r * 0.72} {y + r * 0.2} h{r * 1.44}" stroke="#FFE9B0" stroke-opacity=".55" stroke-width="1"/></g>')


def distancia(x, y):
    """Para cada punto: a qué lado del centro del tubo queda (−1 en la orilla de afuera, 1 en la de adentro)."""
    recto = y - TUBO_Y
    curva = CODO - np.hypot(x - CODO_X, y - (TUBO_Y + CODO))
    baja = BAJADA_X - x
    d = np.where(x < CODO_X, recto, np.where(y < TUBO_Y + CODO, curva, baja))
    d = np.where(((x < CODO_X) & (y > TUBO_Y + CODO)) | (y > 215), 999, d)
    # Cuánto se ha recorrido, para las luces que siguen al tubo.
    angulo = np.arctan2(x - CODO_X, (TUBO_Y + CODO) - y)
    s = np.where(x < CODO_X, x, np.where(y < TUBO_Y + CODO, CODO_X + CODO * np.clip(angulo, 0, math.pi / 2), CODO_X + CODO * math.pi / 2 + y - (TUBO_Y + CODO)))
    return d / (GRUESO / 2), s


def corre(a, dx, dy):
    """Lo mismo, corrido: sin que lo que sale por un lado vuelva a entrar por el otro."""
    return cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), a.shape[1::-1])


def pared():
    """Duela pintada de noche: tablas a lo alto con su junta y sus clavos, brochazos y pintura saltada."""
    e = 1.5
    x0, y0, ancho, alto = PARED
    w, h = round(ancho * e), round(alto * e)
    tabla = round(80 * e)
    px = np.arange(w)
    cual, dentro = px // tabla, (px % tabla)[None].astype(np.float32) / e
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = xx / e + x0, yy / e + y0                       # en las medidas de la ventana
    tono = azar.permutation(np.linspace(-0.042, 0.040, cual.max() + 1)).astype(np.float32)[cual][None]
    veta = np.zeros((h, w), np.float32)
    for i in range(cual.max() + 1):
        # La veta serpentea: cada tabla con la suya.
        onda = 9 * e * (ruido(h, 1, (130 * e, 1), 2) - 0.5)
        sobra = round(30 * e)
        plano = ruido(h, tabla + 2 * sobra, (350 * e, 7.5 * e), 3) * 0.7 + ruido(h, tabla + 2 * sobra, (105 * e, 2 * e), 2) * 0.3
        mapa = np.tile(np.arange(tabla, dtype=np.float32) + sobra, (h, 1)) + onda
        veta[:, i * tabla:(i + 1) * tabla] = cv2.remap(plano, mapa, np.tile(np.arange(h, dtype=np.float32)[:, None], (1, tabla)), cv2.INTER_LINEAR)[:, :min(tabla, w - i * tabla)]
    _, gx = np.gradient(suave(veta, 0.7 * e))
    brocha = ruido(h, w, (165 * e, 1.2 * e), 2) - 0.5
    lampara = 0.52 + 0.66 * np.exp(-(((x / 960 - 0.32) / 0.64) ** 2 + ((y / 600 - 0.10) / 0.82) ** 2))
    luz = (0.255 + tono + 0.045 * (ruido(h, w, 130 * e, 3) - 0.5) + 0.030 * brocha + 0.45 * e * gx) * lampara + grano(h, w, 0.0050)
    # La junta: machihembrada, con luz de un lado y sombra del otro.
    izq, der = dentro, 80 - 1 / e - dentro
    lejos = np.minimum(izq, der)
    luz *= 1 - 0.90 * np.exp(-(lejos / 1.7) ** 2)
    luz += (0.150 * np.exp(-((izq - 4.2) / 1.5) ** 2) - 0.075 * np.exp(-((der - 5.0) / 2.6) ** 2)) * lampara
    color = luz[..., None] * tinta("#7D68DE") * np.array([0.94, 0.90, 1.10])
    # Donde saltó la pintura se ve la madera, casi siempre junto a la orilla.
    roto = ruido(h, w, (27 * e, 6.5 * e), 4) * 0.62 + ruido(h, w, (9.5 * e, 3 * e), 2) * 0.38
    falta = suave(escalon(0.700, 0.720, roto - np.clip(lejos - 1, 0, 30) / 105 + 0.05 * np.clip(y / 600 - 0.4, -1, 0.6)), 0.4 * e) * (lejos > 1.2)
    madera = (0.30 + 0.42 * veta)[..., None] * tinta("#B27A42") * lampara[..., None] * 1.15
    filo = np.clip(corre(falta, e, 1.5 * e) - falta, 0, 1)
    borde = np.clip(corre(falta, -e, -e) - falta, 0, 1)
    color = color * (1 - falta[..., None]) + madera * falta[..., None] + (0.12 * borde * lampara)[..., None] - (0.10 * filo * lampara)[..., None]
    # Dos clavos por tabla en cada travesaño, hundidos y pintados con todo lo demás.
    for i in range(cual.max() + 1):
        for cx, cy in ((18, 24), (62, 26), (18, 578), (62, 574)):
            r = np.hypot(x - x0 - i * 80 - cx, y - cy)
            color *= (1 - 0.55 * np.exp(-((r - 2.9) / 0.9) ** 2) - 0.18 * (r < 2.6))[..., None]
            r = np.hypot(x - x0 - i * 80 - cx - 1.4, y - cy - 2.0)
            color += (0.12 * np.exp(-((r - 3.0) / 0.8) ** 2) * lampara)[..., None] * np.array([0.8, 0.75, 1.0])

    # Las sombras de lo que va encima: el tubo, el receptor, el manómetro, el letrero y el botón.
    def bulto(bx, by, bw, bh, r):
        return caja(h, w, round((bx - x0) * e), round((by - y0) * e), round(bw * e), round(bh * e), round(r * e))
    d, _ = distancia(x, y)
    m = (np.abs(d) < 1).astype(np.float32)
    m = np.maximum(m, bulto(*RECEPTOR, 10))
    m = np.maximum(m, bulto(542, 480, 386, 80, 40))
    m = np.maximum(m, bulto(*LETRERO, 9))
    m = np.maximum(m, bulto(*CHAPA, 4))
    m = np.maximum(m, (np.hypot(x - 600, y - 208) < 54).astype(np.float32))
    for dx, dy, r, f in ((3.5, 6, 3.5, 0.42), (6, 13, 11, 0.44)):
        color *= (1 - f * corre(suave(m, r * e), dx * e, dy * e))[..., None]
    guardar(np.clip(color, 0, 1), "pared", grande=True)


def tubo():
    """El tubo de vidrio en dos capas: lo de atrás y el brillo de enfrente. La cápsula pasa en medio."""
    w, h = (ANCHO - TUBO_DESDE) * E, 220 * E
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / E
    d, s = distancia(xx + TUBO_DESDE, yy)
    dentro = np.clip((1 - np.abs(d)) * GRUESO / 2 * E, 0, 1)
    hondo = np.sqrt(np.clip(1 - d * d, 0, 1))
    # Atrás: el vidrio oscurece más en las orillas, donde se ve de lado.
    luz = 0.030 + 0.050 * hondo + 0.045 * np.exp(-((d - 0.52) / 0.20) ** 2)
    alfa = (0.80 - 0.40 * hondo) * dentro
    guardar(np.dstack([luz * 0.80, luz * 0.92, luz * 1.55, alfa]), "tubo-atras")
    # Enfrente: la raya de la lámpara, el rebote de abajo, el canto y las ventanas reflejadas.
    raya = 0.90 * np.exp(-((d + 0.60) / 0.085) ** 2) + 0.30 * np.exp(-((d + 0.44) / 0.17) ** 2)
    rebote = 0.24 * np.exp(-((d - 0.76) / 0.10) ** 2)
    filo = 0.50 * escalon(0.90, 0.985, np.abs(d))
    sigue = 0.72 + 0.28 * np.sin(s * 0.021) * np.sin(s * 0.0071 + 1)
    ventanas = 0.13 * np.clip(np.sin(s / 62) * 6 - 4.4, 0, 1) * np.exp(-((d + 0.10) / 0.38) ** 4)
    brillo = np.clip(raya * sigue + rebote + filo + ventanas, 0, 1) * dentro
    a = np.dstack([np.full((h, w), 0.90), np.full((h, w), 0.96), np.ones((h, w)), brillo]).astype(np.float32)
    # Los aros de latón: donde se unen los tramos y donde el tubo entra a la pared.
    piezas = ""
    for cx, ancho in ((-300, 22), (-146, 22), (14, 20), (168, 22), (600, 40)):
        x, y0, alto = (cx - TUBO_DESDE - ancho / 2) * E, (TUBO_Y - 35) * E, 70 * E
        piezas += (f'<rect x="{x + 5}" y="{y0 + 9}" width="{ancho * E}" height="{alto}" rx="7" fill="#04020C" opacity=".55" filter="url(#b4)"/><rect x="{x}" y="{y0}" width="{ancho * E}" height="{alto}" rx="7" fill="url(#lv)"/>'
                   f'<rect x="{x + 5}" y="{y0 - 5}" width="9" height="{alto + 10}" rx="4" fill="url(#lv)"/><rect x="{x + ancho * E - 14}" y="{y0 - 5}" width="9" height="{alto + 10}" rx="4" fill="url(#lv)"/>'
                   f'<path d="M{x + 14.500} {y0 + 2} v{alto - 4} M{x + ancho * E - 14.500} {y0 + 2} v{alto - 4}" stroke="#2A1804" stroke-opacity=".7" stroke-width="1.600"/>')
    for cy in (TUBO_Y + CODO + 13,):
        y, x0, ancho = (cy - 10) * E, (BAJADA_X - TUBO_DESDE - 35) * E, 70 * E
        piezas += (f'<rect x="{x0 + 6}" y="{y + 8}" width="{ancho}" height="{20 * E}" rx="7" fill="#04020C" opacity=".55" filter="url(#b4)"/><rect x="{x0}" y="{y}" width="{ancho}" height="{20 * E}" rx="7" fill="url(#lh)"/>'
                   f'<rect x="{x0 - 5}" y="{y + 5}" width="{ancho + 10}" height="9" rx="4" fill="url(#lh)"/><rect x="{x0 - 5}" y="{y + 26}" width="{ancho + 10}" height="9" rx="4" fill="url(#lh)"/><path d="M{x0 + 2} {y + 15} h{ancho - 4} M{x0 + 2} {y + 25} h{ancho - 4}" stroke="#2A1804" stroke-opacity=".7" stroke-width="1.600"/>')
    encima(a, svg(w, h, piezas, LATON))
    guardar(a, "tubo-frente")


def capsula():
    """La cápsula, acostada y apuntando a la derecha: latón, fieltro y vidrio con el pliego adentro."""
    w, h = 92 * E, 56 * E
    cy = h / 2
    piezas = f"""<rect x="{16 * E}" y="{cy - 17 * E}" width="{56 * E}" height="{34 * E}" rx="8" fill="#0A0620"/>
      <rect x="{20 * E}" y="{cy - 13 * E}" width="{48 * E}" height="{26 * E}" rx="5" fill="url(#pliego)"/><path d="M{20 * E} {cy - 4 * E} h{48 * E} M{20 * E} {cy + 5 * E} h{48 * E}" stroke="#B79C62" stroke-opacity=".45" stroke-width="1.600"/>
      <rect x="{40 * E}" y="{cy - 13.5 * E}" width="{8 * E}" height="{27 * E}" fill="url(#liston)"/><circle cx="{44 * E}" cy="{cy}" r="{8 * E}" fill="#7A1233"/><circle cx="{44 * E}" cy="{cy}" r="{7.2 * E}" fill="url(#lacre)"/>
      <g transform="translate({44 * E} {cy}) rotate(-24)" fill="none" stroke="#FFD9E3" stroke-opacity=".85" stroke-linecap="round"><ellipse rx="9" ry="3.600" stroke-width="1.700"/><circle r="1.900" fill="#FFD9E3" stroke="none"/></g>
      <rect x="{16 * E}" y="{cy - 17 * E}" width="{56 * E}" height="{34 * E}" rx="8" fill="url(#vidrio)"/><rect x="{17 * E}" y="{cy - 14 * E}" width="{54 * E}" height="{5 * E}" rx="5" fill="#fff" opacity=".55" filter="url(#b1)"/><rect x="{18 * E}" y="{cy + 11 * E}" width="{52 * E}" height="3" rx="1.500" fill="#fff" opacity=".22"/>"""
    for x, lado in ((8, -1), (66, 1)):
        px = x * E
        piezas += (f'<rect x="{px}" y="{cy - 21 * E}" width="{18 * E}" height="{42 * E}" rx="8" fill="url(#lv)"/><rect x="{px + 4 * E}" y="{cy - 23 * E}" width="{9 * E}" height="{46 * E}" rx="7" fill="url(#fieltro)"/>'
                   + "".join(f'<path d="M{px + 4 * E + k} {cy - 22 * E} v{44 * E}" stroke="#000" stroke-opacity=".16" stroke-width="1"/>' for k in (4, 8, 12, 15))
                   + f'<path d="M{px + (15.5 if lado > 0 else 2.5) * E} {cy - 19 * E} v{38 * E}" stroke="#FFF0C2" stroke-opacity=".55" stroke-width="1.600"/>')
    piezas += f'<path d="M{84 * E} {cy - 9 * E} q{7 * E} {9 * E} 0 {18 * E} z" fill="url(#ld)"/><path d="M{8 * E} {cy - 7 * E} h{-4 * E} v{14 * E} h{4 * E} z" fill="url(#lv)"/>'
    defs = LATON + """<linearGradient id="pliego" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#CDB98A"/><stop offset=".28" stop-color="#FFF8E2"/><stop offset=".6" stop-color="#EBDDB4"/><stop offset="1" stop-color="#8F7A4C"/></linearGradient>
      <linearGradient id="liston" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4B2AA8"/><stop offset=".28" stop-color="#A98BFF"/><stop offset=".6" stop-color="#7A54E8"/><stop offset="1" stop-color="#341A7C"/></linearGradient>
      <radialGradient id="lacre" cx=".38" cy=".30" r=".9"><stop offset="0" stop-color="#FF8FAE"/><stop offset=".45" stop-color="#D0245A"/><stop offset="1" stop-color="#6A0C2C"/></radialGradient>
      <linearGradient id="vidrio" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#CFE8FF" stop-opacity=".50"/><stop offset=".25" stop-color="#fff" stop-opacity=".06"/><stop offset=".75" stop-color="#06021A" stop-opacity=".10"/><stop offset="1" stop-color="#06021A" stop-opacity=".62"/></linearGradient>
      <linearGradient id="fieltro" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3A0A20"/><stop offset=".25" stop-color="#B2315E"/><stop offset=".6" stop-color="#7C1B3F"/><stop offset="1" stop-color="#2A0615"/></linearGradient>"""
    a = svg(w, h, piezas, defs)
    a[..., :3] += (grano(h, w, 0.022) * (a[..., 3] > 0.9))[..., None]
    guardar(a, "capsula")


def receptor():
    """La ventanilla de tu equipo: caja de nogal con frente de latón, vidrio y una repisa de fieltro."""
    rw, rh = RECEPTOR[2] * E, RECEPTOR[3] * E
    W, H = rw + 2 * MARGEN, rh + 2 * MARGEN
    vx, vy, vw, vh = (v * E for v in VENTANA)
    vx, vy = vx + MARGEN, vy + MARGEN
    # Atrás: el nicho, con fieltro violeta y un cojín.
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    fieltro = 0.20 + 0.10 * (ruido(H, W, (3, 3), 2) - 0.5) + 0.06 * (ruido(H, W, 60, 2) - 0.5) + grano(H, W, 0.015)
    fondo = caja(H, W, vx - 4, vy - 4, vw + 8, vh + 8, 34)
    hondo = np.roll(np.roll(suave(1 - fondo, 13), 12, 0), 7, 1)
    luz = np.clip(fieltro * (1 - 0.86 * np.clip(hondo, 0, 1)), 0, 1)
    cojin = escalon(vy + vh - 40, vy + vh - 32, y + 6 * np.cos((x - vx - vw / 2) / vw * math.pi))
    color = luz[..., None] * tinta("#6A4BD8") * 1.5 * (1 - cojin[..., None]) + ((0.30 + 0.8 * fieltro - 0.24 * (y - vy - vh + 40) / 40)[..., None] * tinta("#B7295C") * 1.3) * cojin[..., None]
    guardar(np.dstack([np.clip(color, 0, 1), fondo]), "receptor-atras")

    m = caja(H, W, MARGEN, MARGEN, rw, rh, 20)
    hueco = svg(W, H, f'<path d="M{vx} {vy + vh} V{vy + 62} A{vw / 2} 62 0 0 1 {vx + vw} {vy + 62} V{vy + vh} Z" fill="#fff"/>')[..., 3]
    cepillo = ruido(H, W, (1.4, 170), 2) * 0.55 + ruido(H, W, (90, 90), 2) * 0.45
    luz = 0.56 + 0.18 * np.exp(-(((x / W - 0.28) / 0.38) ** 2 + ((y / H - 0.16) / 0.30) ** 2)) - 0.17 * y / H + 0.17 * (cepillo - 0.5) + 0.36 * canto(m, 9) + grano(H, W, 0.008)
    # El latón viejo se mancha: donde nadie lo toca se pone café.
    patina = escalon(0.50, 0.86, ruido(H, W, 70, 4))
    color = luz[..., None] * (tinta("#E5B253") * (1 - 0.42 * patina[..., None]) + tinta("#7A4A22") * 0.42 * patina[..., None]) * 1.28
    marco = suave((hueco > 0.5).astype(np.float32), 5)
    anillo = np.clip(marco * (1 - hueco) * 4, 0, 1)
    color = color * (1 - 0.55 * anillo[..., None]) + anillo[..., None] * np.array([0.26, 0.17, 0.05])
    a = np.dstack([np.clip(color, 0, 1), m * (1 - hueco)]).astype(np.float32)
    k = MARGEN
    piezas = "".join(tornillo(k + px * E, k + py * E, g) for px, py, g in ((11, 11, 24), (133, 11, 70), (11, 159, 112), (133, 159, 8)))
    piezas += f'<path d="M{vx - 7} {vy + vh + 4} V{vy + 62} A{vw / 2 + 7} 69 0 0 1 {vx + vw + 7} {vy + 62} V{vy + vh + 4}" fill="none" stroke="url(#ld)" stroke-width="7"/><path d="M{vx - 3.500} {vy + vh} V{vy + 62} A{vw / 2 + 3.5} 65.500 0 0 1 {vx + vw + 3.5} {vy + 62} V{vy + vh}" fill="none" stroke="#2A1804" stroke-opacity=".75" stroke-width="2"/>'
    piezas += f'<rect x="{vx - 16}" y="{vy + vh - 4}" width="{vw + 32}" height="15" rx="5" fill="url(#lv)"/>'
    # La plaquita para el nombre y el hueco de la luz.
    piezas += f'<rect x="{k + 21 * E}" y="{k + 141 * E}" width="{82 * E}" height="{19 * E}" rx="5" fill="#1B1034"/><rect x="{k + 21 * E}" y="{k + 141 * E}" width="{82 * E}" height="{19 * E}" rx="5" fill="none" stroke="#FFE3A0" stroke-opacity=".5" stroke-width="1.500"/>'
    piezas += f'<circle cx="{k + 118 * E}" cy="{k + 150.5 * E}" r="{8.5 * E}" fill="url(#ld)"/><circle cx="{k + 118 * E}" cy="{k + 150.5 * E}" r="{6.6 * E}" fill="#0B0718"/>'
    # El vidrio de la ventanilla.
    piezas += f'<path d="M{vx} {vy + vh} V{vy + 62} A{vw / 2} 62 0 0 1 {vx + vw} {vy + 62} V{vy + vh} Z" fill="url(#cristal)"/><path d="M{vx + 18} {vy + vh - 16} V{vy + 66} Q{vx + 22} {vy + 30} {vx + 62} {vy + 16}" fill="none" stroke="#fff" stroke-opacity=".50" stroke-width="7" stroke-linecap="round" filter="url(#b1)"/>'
    encima(a, svg(W, H, piezas, LATON + '<linearGradient id="cristal" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#DDEBFF" stop-opacity=".26"/><stop offset=".4" stop-color="#fff" stop-opacity=".03"/><stop offset=".72" stop-color="#fff" stop-opacity=".09"/><stop offset="1" stop-color="#fff" stop-opacity=".02"/></linearGradient>'))
    guardar(a, "receptor-frente")
    # La luz de la ventanilla, de los cuatro colores.
    for nombre, tono in (("ambar", "#FFC04D"), ("cian", "#6FF0FF"), ("verde", "#5CFFB4"), ("rojo", "#FF5A6E")):
        guardar(svg(68, 68, f'<circle cx="34" cy="34" r="21" fill="{tono}" opacity=".72" filter="url(#b9)"/><circle cx="34" cy="34" r="12" fill="{tono}"/><circle cx="33" cy="32" r="7" fill="#fff" opacity=".75" filter="url(#b1)"/>', LATON), f"foco-{nombre}")


def manometro():
    """El manómetro: carátula marfil, aro de latón y su tubito al tubo grande. La aguja va aparte."""
    lado = 124 * E
    W, H = lado, lado + CUELLO * E
    cx, cy = W / 2, CUELLO * E + lado / 2
    r = 54 * E
    piezas = f'<rect x="{cx - 13}" y="0" width="26" height="{(CUELLO + 10) * E}" fill="url(#lh)"/><rect x="{cx - 24}" y="{(CUELLO - 24) * E}" width="48" height="{11 * E}" rx="4" fill="url(#lh)"/><path d="M{cx - 24} {(CUELLO - 18.5) * E} h48" stroke="#2A1804" stroke-opacity=".5" stroke-width="1.500"/>'
    piezas += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#ld)"/><circle cx="{cx}" cy="{cy}" r="{r - 3}" fill="none" stroke="#FFF3CC" stroke-opacity=".7" stroke-width="2"/><circle cx="{cx}" cy="{cy}" r="{r - 15}" fill="#2A1804"/><circle cx="{cx}" cy="{cy}" r="{r - 19}" fill="url(#cara)"/>'
    for i in range(26):
        a = math.radians(-220 + 260 * i / 25)
        largo = 12 if i % 5 == 0 else 7
        r1 = r - 27
        piezas += f'<path d="M{cx + r1 * math.cos(a):.1f} {cy + r1 * math.sin(a):.1f} L{cx + (r1 - largo) * math.cos(a):.1f} {cy + (r1 - largo) * math.sin(a):.1f}" stroke="#2B2040" stroke-width="{3.4 if i % 5 == 0 else 1.8}" stroke-linecap="round"/>'
    # Donde va rápido, en cian.
    a0, a1 = math.radians(-220 + 260 * 0.6), math.radians(40)
    rr = r - 23
    piezas += f'<path d="M{cx + rr * math.cos(a0):.1f} {cy + rr * math.sin(a0):.1f} A{rr} {rr} 0 0 1 {cx + rr * math.cos(a1):.1f} {cy + rr * math.sin(a1):.1f}" fill="none" stroke="#1497B4" stroke-width="5"/>'
    defs = LATON + '<radialGradient id="cara" cx=".40" cy=".34" r=".85"><stop offset="0" stop-color="#FFFBEE"/><stop offset=".6" stop-color="#F1E5C6"/><stop offset="1" stop-color="#B9A578"/></radialGradient>'
    a = svg(W, H, piezas, defs)
    a[..., :3] += (0.05 * (ruido(H, W, 40, 3) - 0.5) + grano(H, W, 0.010))[..., None] * (a[..., 3:] > 0.95)
    guardar(a, "manometro")
    vidrio = svg(W, H, f'<circle cx="{cx}" cy="{cy}" r="{12}" fill="url(#lt)"/><ellipse cx="{cx - 16}" cy="{cy - 32}" rx="52" ry="28" fill="#fff" opacity=".20" filter="url(#b4)"/><path d="M{cx - 66} {cy + 10} A68 68 0 0 1 {cx - 18} {cy - 64}" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="6" stroke-linecap="round" filter="url(#b1)"/>', LATON)
    guardar(vidrio, "manometro-vidrio")
    # La aguja apunta hacia arriba; gira por el centro de su cuadro.
    n = 100 * E
    c = n / 2
    guardar(svg(n, n, f'<g transform="translate(3 5)" opacity=".35" filter="url(#b1)"><path d="M{c - 4} {c + 18} L{c - 1.500} {c - 66} h3 L{c + 4} {c + 18} Z" fill="#000"/></g><path d="M{c - 4.500} {c + 20} L{c - 1.500} {c - 68} h3 L{c + 4.500} {c + 20} Z" fill="#B3163F"/><path d="M{c} {c + 20} L{c + 1.500} {c - 68} L{c + 4.500} {c + 20} Z" fill="#6E0B26"/>', LATON), "aguja")


def letrero():
    """Donde se lee cómo va: lámina esmaltada de azul noche, con filete dorado y la orilla despostillada."""
    w, h = LETRERO[2] * E, LETRERO[3] * E
    W, H = w + 2 * MARGEN, h + 2 * MARGEN
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    m = caja(H, W, MARGEN, MARGEN, w, h, 18)
    onda = suave(azar.random((H, W)), 16)
    onda = (onda - onda.mean()) / onda.std()
    luz = 0.250 - 0.080 * (y - MARGEN) / h + 0.010 * onda + 0.16 * canto(m, 12, 2.0) + grano(H, W, 0.0045)
    luz += 0.11 * np.exp(-(((x - MARGEN) / w - 0.16 - 0.10 * (y - MARGEN) / h) / 0.055) ** 2) + 0.05 * np.exp(-(((x - MARGEN) / w - 0.27 - 0.10 * (y - MARGEN) / h) / 0.016) ** 2)
    color = luz[..., None] * tinta("#5E63D6") * np.array([0.90, 0.95, 1.18]) * 1.15
    # Los despostillados: se ve la lámina, y alrededor el óxido.
    lejos = np.minimum(np.minimum(x - MARGEN, MARGEN + w - x), np.minimum(y - MARGEN, MARGEN + h - y))
    roto = ruido(H, W, 21, 4) * 0.7 + ruido(H, W, 8, 2) * 0.3 - np.clip(lejos, 0, 60) / 84
    oxido, lamina = escalon(0.58, 0.62, roto), escalon(0.63, 0.66, roto)
    color = color * (1 - oxido[..., None]) + oxido[..., None] * tinta("#5A2E1C") * 0.75
    color = color * (1 - lamina[..., None]) + lamina[..., None] * tinta("#8C8498") * (0.42 + 0.35 * ruido(H, W, 5, 2))[..., None]
    a = np.dstack([np.clip(color, 0, 1), m]).astype(np.float32)
    k = MARGEN
    encima(a, svg(W, H, f'<rect x="{k + 12}" y="{k + 12}" width="{w - 24}" height="{h - 24}" rx="11" fill="none" stroke="#E9C46A" stroke-opacity=".72" stroke-width="2.400"/>'
                  + "".join(tornillo(k + px, k + h / 2, g, 8.5) for px, g in ((24, 34), (w - 24, 118))), LATON))
    guardar(a, "letrero")


def chapa():
    """La plaquita de latón que dice de dónde sale el tubo."""
    w, h = CHAPA[2] * E, CHAPA[3] * E
    m = caja(h, w, 1, 1, w - 2, h - 2, 8)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    luz = 0.60 + 0.16 * np.exp(-((x / w - 0.3) / 0.22) ** 2) - 0.12 * y / h + 0.17 * (ruido(h, w, (1.4, 120), 2) - 0.5) + 0.34 * canto(m, 6) + grano(h, w, 0.008)
    patina = escalon(0.5, 0.85, ruido(h, w, 46, 3))
    a = np.dstack([np.clip(luz[..., None] * (tinta("#E5B253") * (1 - 0.35 * patina[..., None]) + tinta("#7A4A22") * 0.35 * patina[..., None]) * 1.28, 0, 1), m]).astype(np.float32)
    encima(a, svg(w, h, tornillo(15, h / 2, 60, 5.5) + tornillo(w - 15, h / 2, 12, 5.5) + f'<rect x="4" y="4" width="{w - 8}" height="{h - 8}" rx="5" fill="none" stroke="#4A2D0B" stroke-opacity=".55" stroke-width="1.500"/>', LATON))
    guardar(a, "chapa")


def boton():
    """El botón: aro de latón y tapa de esmalte. La tapa baja al apretarla y tiene su versión encendida."""
    w, h = 390 * E, 84 * E
    W, H = w + 2 * MARGEN, h + 2 * MARGEN
    R = 40 * E
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    m = caja(H, W, MARGEN, MARGEN, w, h, R)
    luz = 0.60 + 0.26 * np.exp(-((y - MARGEN) / h / 0.20) ** 2) - 0.22 * (y - MARGEN) / h + 0.07 * (ruido(H, W, (1.5, 240), 2) - 0.5) + 0.40 * canto(m, 14) + grano(H, W, 0.007)
    aro = np.dstack([np.clip(luz[..., None] * tinta("#E5B253") * 1.28, 0, 1), m]).astype(np.float32)
    pozo = caja(H, W, MARGEN + 16, MARGEN + 16, w - 32, h - 32, R - 16)
    aro[..., :3] = aro[..., :3] * (1 - pozo[..., None]) + pozo[..., None] * np.array([0.030, 0.018, 0.060])
    filo = np.clip(suave(pozo, 2.5) - pozo, 0, 1) * 2.2
    aro[..., :3] *= (1 - 0.6 * np.clip(filo, 0, 1))[..., None]
    encima(aro, svg(W, H, tornillo(MARGEN + 8 * E + 14, H / 2, 40, 0.1), LATON))
    guardar(aro, "boton-aro")

    tapa = caja(H, W, MARGEN + 24, MARGEN + 20, w - 48, h - 46, R - 22)
    t = np.clip((y - MARGEN - 20) / (h - 46), 0, 1)
    borde = canto(tapa, 18, 2.0)
    onda = suave(azar.random((H, W)), 9)
    onda = (onda - onda.mean()) / onda.std()                # el esmalte nunca queda del todo parejo
    gloss = 0.34 * np.exp(-((t - 0.17 - 0.012 * onda) / 0.085) ** 2) * escalon(0, 0.12, (x - MARGEN - 40) / w) * escalon(0, 0.12, (W - MARGEN - 40 - x) / w)
    for nombre, prendido in (("boton-tapa", 0), ("boton-tapa-luz", 1)):
        if prendido:
            centro = np.exp(-(((x - W / 2) / (w * 0.42)) ** 2 + ((y - H / 2) / (h * 0.55)) ** 2))
            luz = 0.50 + 0.30 * centro - 0.10 * t + 0.34 * borde + 0.020 * onda
            color = luz[..., None] * tinta("#12A9B6") * 1.02 + (0.10 * centro)[..., None] * np.array([0.5, 1.0, 0.95])
        else:
            luz = 0.63 - 0.26 * t + 0.34 * borde + 0.018 * onda
            color = luz[..., None] * tinta("#0E8C97")
        color = color + gloss[..., None] * np.array([0.92, 1.0, 1.0]) + grano(H, W, 0.005)[..., None]
        a = np.dstack([np.clip(color, 0, 1), tapa]).astype(np.float32)
        if prendido:
            halo = suave(caja(H, W, MARGEN + 12, MARGEN + 12, w - 24, h - 24, R - 12), 15) * 0.50
            a = np.where(a[..., 3:] > 0.5, a, np.dstack([np.broadcast_to(np.array([0.35, 0.95, 1.0], np.float32), (H, W, 3)), halo * (1 - m * 0.62)]))
        guardar(a, nombre)


def papel():
    """El aviso: papel marfil con membrete, doblado en tres para caber en la cápsula, y su pinza de latón."""
    w, h = 456 * E, 432 * E
    W, H = w + 2 * MARGEN, h + 2 * MARGEN
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    orilla = 1.6 * E * (ruido(H, W, 26, 3) - 0.5) + 0.5 * E * (ruido(H, W, 5, 2) - 0.5)
    m = np.clip(np.minimum(np.minimum(x - MARGEN, MARGEN + w - x), np.minimum(y - MARGEN, MARGEN + h - y)) + orilla + 0.5, 0, 1)
    fibra = suave(azar.random((H, W)), 1.1)
    fibra = (fibra - fibra.mean()) / fibra.std()
    luz = 0.935 + 0.010 * fibra + 0.045 * (ruido(H, W, 230, 3) - 0.5) - 0.075 * (y - MARGEN) / h + grano(H, W, 0.006)
    # Los dos dobleces: el papel sube de un lado y baja del otro.
    for i in (1, 2):
        d = (y - MARGEN - h * i / 3) / E + 1.2 * (ruido(H, W, (40, 160), 2) - 0.5)
        luz += np.where(d < 0, 0.050, -0.070) * np.exp(-np.abs(d) / 9) - 0.13 * np.exp(-(d / 0.75) ** 2)
    luz -= 0.10 * np.clip(suave(1 - m, 12), 0, 1)
    color = luz[..., None] * tinta("#FBF1D8")
    # El membrete: dos filetes y, entre ellos, la franja de correo aéreo.
    franja = (y > MARGEN + 12 * E) & (y < MARGEN + 19 * E) & (x > MARGEN + 16 * E) & (x < MARGEN + w - 16 * E)
    ciclo = ((x - y) / (15 * E)) % 3
    tintas = np.where(ciclo[..., None] < 1, tinta("#7C5CE6"), np.where((ciclo[..., None] >= 1.5) & (ciclo[..., None] < 2.5), tinta("#1FA8C4"), np.array([2, 2, 2], np.float32)))
    pinta = franja[..., None] & (tintas < 1.5) & ((ciclo[..., None] < 1) | (ciclo[..., None] >= 1.5))
    tinta_rala = (0.80 + 0.2 * escalon(0.3, 0.7, ruido(H, W, 5, 2)))[..., None]
    color = np.where(pinta, color * (1 - 0.86 * tinta_rala) + tintas * 0.86 * tinta_rala * luz[..., None], color)
    cae = np.roll(np.roll(suave(m, 9), 14, 0), 6, 1) * 0.55
    a = np.dstack([np.clip(color, 0, 1) * m[..., None], np.maximum(m, cae)]).astype(np.float32)
    a[..., :3] = np.where(a[..., 3:] > 1e-3, a[..., :3] / np.maximum(a[..., 3:], 1e-3), 0)
    guardar(a, "papel", grande=True)

    # La pinza, con su resorte.
    pw, ph = 104 * E, 50 * E
    guardar(svg(pw, ph, f"""<rect x="16" y="20" width="{pw - 32}" height="{ph - 34}" rx="9" fill="#04020C" opacity=".55" filter="url(#b4)"/><path d="M{pw / 2 - 26} 34 a26 26 0 1 1 52 0" fill="none" stroke="url(#ld)" stroke-width="7"/>
      <path d="M14 44 h{pw - 28} l6 30 q0 8 -8 8 h-{pw - 24} q-8 0 -8 -8 z" fill="url(#lv)"/><path d="M14 44 h{pw - 28}" stroke="#FFF3CC" stroke-opacity=".8" stroke-width="2"/><rect x="24" y="33" width="{pw - 48}" height="15" rx="7" fill="url(#lv)"/>"""
                + "".join(f'<path d="M{30 + i * 7.4:.1f} 34 q4 7 0 14" fill="none" stroke="#3A230A" stroke-opacity=".55" stroke-width="1.600"/>' for i in range(20)), LATON), "pinza")


def sellos():
    for clave, es, en, color in (("nueva", "NUEVA", "NEW", (0.76, 0.07, 0.25)), ("al-dia", "AL DÍA", "UP TO DATE", (0.03, 0.42, 0.44)), ("lista", "LISTA", "READY", (0.36, 0.20, 0.80))):
        for idioma, texto in (("es", es), ("en", en)):
            letra = ImageFont.truetype(str(LETRAS / "Syncopate-Bold.ttf"), 116)
            caja_ = letra.getbbox(texto)
            w, h = (caja_[2] - caja_[0]) // 2 + 96, 132
            m = Image.new("L", (w * 2, h * 2), 0)
            d = ImageDraw.Draw(m)
            d.rounded_rectangle((12, 12, w * 2 - 12, h * 2 - 12), 110, outline=255, width=13)
            d.rounded_rectangle((34, 34, w * 2 - 34, h * 2 - 34), 92, outline=255, width=4)
            d.text((w, h), texto, font=letra, fill=255, anchor="mm")
            m = m.resize((w, h), Image.LANCZOS)
            forma = np.asarray(m, np.float32) / 255
            junta = np.asarray(m.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
            falta = escalon(0.66, 0.86, ruido(h, w, 6, 3) * 0.62 + ruido(h, w, (70, 130), 2) * 0.52)
            alfa = forma * (0.80 + 0.5 * np.clip(forma - junta, 0, 1)) * (1 - 0.8 * falta) * (0.86 + 0.14 * ruido(h, w, 2, 1))
            guardar(np.dstack([np.full((h, w), c) for c in color] + [alfa]), f"sello-{clave}-{idioma}")


def estampilla():
    """El timbre postal: orilla dentada, el cielo de fondo (Sudo va encima, en QML) y el matasellos."""
    w, h = 78 * E, 92 * E
    dientes = "".join(f'<circle cx="{x}" cy="{y}" r="5" fill="#000"/>' for x in np.linspace(8, w - 8, 12) for y in (6, h - 6)) + "".join(f'<circle cx="{x}" cy="{y}" r="5" fill="#000"/>' for y in np.linspace(6, h - 6, 14) for x in (8, w - 8))
    hueco = svg(w, h, dientes)[..., 3]
    m = caja(h, w, 8, 6, w - 16, h - 12, 0) * (1 - hueco)
    fibra = grano(h, w, 0.012) + 0.03 * (ruido(h, w, 30, 2) - 0.5)
    color = (0.95 + fibra)[..., None] * tinta("#FFF9EA")
    marco = caja(h, w, 20, 18, w - 40, h - 36, 3)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    cielo = np.stack([0.16 + 0.30 * y / h, 0.10 + 0.16 * y / h, 0.42 + 0.34 * y / h], -1) * (1 + 2.2 * fibra[..., None])
    for _ in range(46):
        sx, sy, sr = azar.uniform(22, w - 22), azar.uniform(20, h - 20), azar.uniform(0.6, 1.7)
        cielo += (np.exp(-(((x - sx) ** 2 + (y - sy) ** 2) / sr ** 2)) * azar.uniform(0.4, 0.9))[..., None]
    color = color * (1 - marco[..., None]) + np.clip(cielo, 0, 1) * marco[..., None]
    guardar(np.dstack([np.clip(color, 0, 1), m]), "estampilla")
    n = 150 * E
    ondas = "".join(f'<path d="M{n * 0.44:.0f} {n * 0.30 + i * 17:.0f} q22 -13 44 0 t44 0 t44 0" fill="none" stroke="#1E1838" stroke-width="3.600"/>' for i in range(6))
    a = svg(n, int(n * 0.70), f'<g opacity=".74"><circle cx="{n * 0.24}" cy="{n * 0.36}" r="60" fill="none" stroke="#1E1838" stroke-width="4"/><circle cx="{n * 0.24}" cy="{n * 0.36}" r="41" fill="none" stroke="#1E1838" stroke-width="2.600"/><g transform="translate({n * 0.24} {n * 0.36}) rotate(-28)" fill="none" stroke="#1E1838"><ellipse rx="30" ry="11" stroke-width="3"/><ellipse rx="17" ry="5.500" stroke-width="3"/><circle r="4" fill="#1E1838"/></g>{ondas}</g>')
    a[..., 3] *= 1 - 0.75 * escalon(0.55, 0.78, ruido(a.shape[0], a.shape[1], 6, 3) * 0.6 + ruido(a.shape[0], a.shape[1], (60, 120), 2) * 0.5)
    guardar(a, "matasellos")


def barra():
    """El botoncito de la barra: el mismo esmalte, con la flecha que da la vuelta. La luz va aparte."""
    n = 128
    c = n / 2
    r, _ = polar(n)
    m = np.clip((0.90 - r) * n / 2, 0, 1)
    a = svg(n, n, f'<circle cx="{c}" cy="{c}" r="57" fill="url(#ld)"/><circle cx="{c}" cy="{c}" r="48" fill="#120A24"/><circle cx="{c}" cy="{c}" r="45" fill="url(#es)"/><ellipse cx="{c - 6}" cy="{c - 24}" rx="28" ry="13" fill="#fff" opacity=".30"/>',
            LATON + '<radialGradient id="es" cx=".40" cy=".28" r=".90"><stop offset="0" stop-color="#5BE3E6"/><stop offset=".45" stop-color="#12939E"/><stop offset="1" stop-color="#06434E"/></radialGradient>')
    a[..., :3] += (grano(n, n, 0.012) * m)[..., None]
    guardar(a, "barra")
    # La flecha da la vuelta como el reloj: empieza a la derecha, pasa por abajo y la punta va arriba.
    rr = 24
    a0, a1 = math.radians(24), math.radians(312)
    x0, y0, x1, y1 = c + rr * math.cos(a0), c + rr * math.sin(a0), c + rr * math.cos(a1), c + rr * math.sin(a1)
    tx, ty, nx, ny = -math.sin(a1), math.cos(a1), math.cos(a1), math.sin(a1)
    punta = f"M{x1 + 18 * tx:.1f} {y1 + 18 * ty:.1f} L{x1 + 15 * nx - 3 * tx:.1f} {y1 + 15 * ny - 3 * ty:.1f} L{x1 - 15 * nx - 3 * tx:.1f} {y1 - 15 * ny - 3 * ty:.1f} Z"
    flecha = f'<path d="M{x0:.1f} {y0:.1f} A{rr} {rr} 0 1 1 {x1:.1f} {y1:.1f}" fill="none" stroke-width="10.500" stroke-linecap="round"/><path d="{punta}" stroke-width="3" stroke-linejoin="round"/>'
    guardar(svg(n, n, f'<g transform="translate(1.500 3)" stroke="#032B33" fill="#032B33" opacity=".7">{flecha}</g><g stroke="#F4FFFF" fill="#F4FFFF">{flecha}</g>'), "barra-flecha")
    halo = suave((r < 0.70).astype(np.float32), 9)
    guardar(np.dstack([np.full((n, n), 0.45), np.full((n, n), 0.97), np.ones((n, n)), np.clip(halo * 1.05, 0, 1)]), "barra-luz")


if __name__ == "__main__":
    todas = {f.__name__: f for f in (pared, tubo, capsula, receptor, manometro, letrero, chapa, boton, papel, sellos, estampilla, barra)}
    for cual in sys.argv[1:] or todas:
        todas[cual]()
