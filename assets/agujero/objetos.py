"""Lo que cae en Agujero Negro, los íconos de cada categoría y las tres pesas de la intensidad.

    caidos-es.webp, caidos-en.webp   ocho cosas, en cuatro por dos: oferta, etiqueta, galleta,
                                     botón, premio, +18, ficha y corazón (ver agujero.frag)
    tipo-*.png                       los íconos de la lista
    pesa-*.png                       aluminio, hierro y oro
    luna.png                         los sitios que se dejan pasar

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import io
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFont

from cielo import nube, suave

LETRAS = Path(__file__).resolve().parents[2] / "system_files/usr/share/fonts/andromeda"
W, H = 512, 320                                # cada cosa se dibuja al doble y se achica al final


def fuentes():
    ruta = Path(tempfile.gettempdir()) / "andromeda-letras.conf"
    ruta.write_text(f'<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><dir>{LETRAS}</dir><cachedir>{tempfile.gettempdir()}/andromeda-letras</cachedir></fontconfig>')
    return {**os.environ, "FONTCONFIG_FILE": str(ruta)}


ENTORNO = fuentes()


def svg(ancho, alto, cuerpo, defs=""):
    texto = f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}" viewBox="0 0 {ancho} {alto}"><defs>{defs}</defs>{cuerpo}</svg>'
    png = subprocess.run(["rsvg-convert", "-w", str(ancho), "-h", str(alto)], input=texto.encode(), capture_output=True, check=True, env=ENTORNO).stdout
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"), np.float32) / 255


def letrero(x, y, tam, texto, color, familia="Tomorrow", peso=700, filo="", ancho_filo=0, extra="", ancla="middle"):
    borde = f'stroke="{filo}" stroke-width="{ancho_filo}" stroke-linejoin="round" paint-order="stroke"' if filo else ""
    if filo:                                   # rsvg pinta el trazo encima: se dibuja dos veces
        return (f'<text x="{x}" y="{y}" font-family="{familia}" font-weight="{peso}" font-size="{tam}" text-anchor="{ancla}" fill="{filo}" stroke="{filo}" stroke-width="{ancho_filo}" stroke-linejoin="round" {extra}>{texto}</text>'
                f'<text x="{x}" y="{y}" font-family="{familia}" font-weight="{peso}" font-size="{tam}" text-anchor="{ancla}" fill="{color}" {extra}>{texto}</text>')
    return f'<text x="{x}" y="{y}" font-family="{familia}" font-weight="{peso}" font-size="{tam}" text-anchor="{ancla}" fill="{color}" {borde} {extra}>{texto}</text>'


def mide(texto, tam, archivo="Tomorrow-Bold.ttf"):
    return ImageFont.truetype(str(LETRAS / archivo), 200).getlength(texto) * tam / 200


def volumen(img, ancho=7.0, alza=1.0, papel=0.05, brillo=0.0, semilla=1):
    """Le da cuerpo a un dibujo plano: canto redondeado, fibra del papel y un reflejo."""
    a = img[..., 3]
    azar = np.random.default_rng(semilla)
    d = cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    p = np.clip(d / ancho, 0, 1)
    alto = cv2.GaussianBlur(np.sqrt(np.clip(1 - (1 - p) ** 2, 0, 1)), (0, 0), 1.2) * ancho
    fibra = nube(img.shape[0], img.shape[1], 80, 128, azar, octavas=2)
    gx, gy = cv2.Sobel(alto, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(alto, cv2.CV_32F, 0, 1, ksize=3) / 8
    luz = 1 + alza * np.clip(gx * 0.42 + gy * 0.62, -0.75, 0.75) + papel * (fibra - 0.5) * 2
    c = img[..., :3] * luz[..., None]
    if brillo:
        y = np.linspace(0, 1, img.shape[0], dtype=np.float32)[:, None]
        c = c + (brillo * suave(0.52, 0.10, y) * p)[..., None]
    return np.dstack([np.clip(c, 0, 1), a])


def junta(abajo, arriba):
    a = arriba[..., 3:] + abajo[..., 3:] * (1 - arriba[..., 3:])
    c = (arriba[..., :3] * arriba[..., 3:] + abajo[..., :3] * abajo[..., 3:] * (1 - arriba[..., 3:])) / np.maximum(a, 1e-4)
    return np.dstack([c, a])


def picos(cx, cy, rx, ry, cuantos, hondo, azar):
    p = []
    for i in range(cuantos * 2):
        r = 1.0 if i % 2 == 0 else hondo
        r *= 1 + azar.uniform(-0.025, 0.025)
        t = math.pi * i / cuantos
        p.append(f"{cx + rx * r * math.cos(t):.1f},{cy + ry * r * math.sin(t):.1f}")
    return " ".join(p)


# ── Lo que cae ───────────────────────────────────────────────────────────────
def oferta(t):
    azar = np.random.default_rng(3)
    defs = '<radialGradient id="g" cx=".45" cy=".38" r=".75"><stop offset="0" stop-color="#FFF27A"/><stop offset=".55" stop-color="#FFD21C"/><stop offset="1" stop-color="#F7A400"/></radialGradient>'
    tam = 82 if len(t) > 6 else 104
    return volumen(svg(W, H, f'<polygon points="{picos(256, 160, 246, 152, 22, 0.84, azar)}" fill="#D3131B"/><polygon points="{picos(256, 160, 226, 136, 22, 0.84, azar)}" fill="url(#g)"/>'
                       + f'<g transform="rotate(-7 256 160)">{letrero(256, 160 + tam * 0.34, tam, t, "#C40F1C", "Permanent Marker", 400, "#FFF9D8", 11)}</g>', defs), 5, 0.9, semilla=2)


def etiqueta(t, tam=0):
    tam = tam or min(124, 124 * 330 / mide(t, 124))
    defs = '<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF4A44"/><stop offset="1" stop-color="#C8131F"/></linearGradient><linearGradient id="o" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFF4CC"/><stop offset=".5" stop-color="#C9923A"/><stop offset="1" stop-color="#6E4715"/></linearGradient>'
    forma = "M112 46 H474 Q496 46 496 68 V252 Q496 274 474 274 H112 Q102 274 95 266 L24 178 Q10 160 24 142 L95 54 Q102 46 112 46 Z"
    cuerpo = volumen(svg(W, H, f'<path d="{forma}" fill="url(#g)"/><path d="M118 62 H470 Q480 62 480 72 V248 Q480 258 470 258 H118 L42 166 Q37 160 42 154 Z" fill="none" stroke="#FFFFFF" stroke-opacity=".55" stroke-width="4" stroke-dasharray="13 9"/>'
                         + letrero(300, 160 + tam * 0.35, tam, t, "#FFFFFF", "Tomorrow", 700, "#8C0913", 6), defs), 6, 0.9, semilla=4)
    # El ojal, con su cordón: entra por enfrente y sale por detrás.
    ojal = svg(W, H, '<circle cx="86" cy="160" r="25" fill="url(#o)"/><circle cx="86" cy="160" r="14" fill="#1A0A16"/><path d="M86 158 C62 150 40 126 26 98 C16 78 20 50 34 34" fill="none" stroke="#5E4A34" stroke-width="10" stroke-linecap="round"/><path d="M86 157 C62 149 40 125 26 97 C16 77 20 49 34 33" fill="none" stroke="#E8D3AC" stroke-width="6" stroke-linecap="round"/><path d="M86 157 C62 149 40 125 26 97 C16 77 20 49 34 33" fill="none" stroke="#A98A5E" stroke-width="6" stroke-dasharray="2 7"/>', defs)
    return junta(cuerpo, ojal)


def galleta(_):
    azar = np.random.default_rng(12)
    cx, cy, r = 256, 160, 146
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    ang, dist = np.arctan2(y - cy, x - cx), np.hypot(x - cx, y - cy)
    orilla = r + 4.5 * np.sin(5 * ang + 1) + 3.0 * np.sin(9 * ang + 2.2) + 2.0 * np.sin(17 * ang)
    d = orilla - dist
    # La mordida: tres dientes en la esquina de arriba.
    for bx, by, br in ((cx + 128, cy - 96, 46), (cx + 88, cy - 134, 40), (cx + 150, cy - 46, 38)):
        d = np.minimum(d, np.hypot(x - bx, y - by) - br)
    a = np.clip(d + 0.5, 0, 1)
    masa = nube(H, W, 26, 42, azar, octavas=4)
    bulto = np.sqrt(np.clip(1 - (1 - np.clip(d / 44, 0, 1)) ** 2, 0, 1)) * 24 + 7.0 * masa
    grietas = suave(0.66, 0.80, nube(H, W, 12, 19, azar, octavas=3)) * suave(12, 40, d)
    bulto -= 3.6 * grietas
    color = np.array([0.80, 0.53, 0.27], np.float32) * (0.80 + 0.34 * masa)[..., None]
    color = color * (1 - 0.30 * suave(34, 4, d))[..., None] * (1 - 0.25 * grietas)[..., None]
    chispas = np.zeros((H, W), np.float32)
    for px, py, pr in ((-72, -62, 21), (6, -88, 17), (-108, 14, 17), (-38, 6, 24), (40, -22, 20), (92, 30, 19), (26, 66, 23), (-58, 82, 19), (-8, 118, 13), (86, 88, 15), (-118, -36, 12)):
        g = azar.uniform(0, np.pi)
        dx, dy = x - cx - px, y - cy - py
        q = np.hypot((dx * np.cos(g) + dy * np.sin(g)) / 1.16, (dy * np.cos(g) - dx * np.sin(g)) * 1.10) + 1.8 * np.sin(4 * np.arctan2(dy, dx) + g * 5)
        s = np.clip((pr - q) + 0.5, 0, 1)
        bulto = np.where(q < pr + 5, np.maximum(bulto - 2.0 * np.clip((pr + 5 - q) / 5, 0, 1), 0) + 11 * np.sqrt(np.clip(1 - (q / pr) ** 2, 0, 1)), bulto)
        chispas = np.maximum(chispas, s)
    color = color * (1 - chispas[..., None]) + np.array([0.23, 0.115, 0.06], np.float32) * chispas[..., None]
    bulto = cv2.GaussianBlur(bulto.astype(np.float32), (0, 0), 1.3)
    gx, gy = cv2.Sobel(bulto, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(bulto, cv2.CV_32F, 0, 1, ksize=3) / 8
    largo = np.sqrt(gx**2 + gy**2 + 1)
    luz = np.clip((0.50 * gx + 0.62 * gy + 0.72) / largo, 0, 1)
    espejo = np.clip((0.33 * gx + 0.42 * gy + 0.85) / largo, 0, 1) ** 40 * (0.05 + 0.42 * chispas)
    return np.dstack([np.clip(color * (0.30 + 1.05 * luz)[..., None] + espejo[..., None], 0, 1), a.astype(np.float32)])


def boton(t):
    defs = '<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8CC8FF"/><stop offset=".49" stop-color="#2F7DF0"/><stop offset=".51" stop-color="#0F56D6"/><stop offset="1" stop-color="#2E93FF"/></linearGradient>'
    tam = min(80, 80 * 330 / mide(t, 80))
    cuerpo = volumen(svg(W, H, f'<rect x="10" y="62" width="492" height="172" rx="86" fill="#0A3C9C"/><rect x="18" y="68" width="476" height="158" rx="79" fill="url(#g)"/><rect x="40" y="76" width="432" height="62" rx="31" fill="#FFFFFF" fill-opacity=".26"/>'
                         + letrero(222, 147 + tam * 0.35, tam, t, "#FFFFFF", "Tomorrow", 700, "#0A3C9C", 5), defs), 9, 0.9, 0.0, semilla=5)
    # La manita del cursor: índice arriba, los otros dedos doblados y el pulgar a un lado.
    mano = "M392 176 V120 Q392 104 406 104 Q420 104 420 120 V166 Q422 158 433 158 Q446 158 447 171 Q450 163 460 164 Q472 165 472 178 Q476 171 485 173 Q495 176 495 189 V236 Q495 284 447 284 H436 Q413 284 400 265 L369 221 Q360 207 371 199 Q380 193 392 206 Z"
    return junta(cuerpo, svg(W, H, f'<path d="{mano}" fill="#000" fill-opacity=".35" transform="translate(5 7)"/><path d="{mano}" fill="#FFFFFF" stroke="#0B0B1E" stroke-width="7" stroke-linejoin="round"/><path d="M420 168 V204 M447 173 V206 M472 180 V208" stroke="#0B0B1E" stroke-width="5" stroke-linecap="round"/>'))


def premio(t):
    arriba, grito = t
    defs = '<linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6FB3F2"/><stop offset="1" stop-color="#1D5FC4"/></linearGradient><linearGradient id="f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5B1A9C"/><stop offset="1" stop-color="#C81E7C"/></linearGradient><linearGradient id="x" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF8A72"/><stop offset="1" stop-color="#C5200E"/></linearGradient><linearGradient id="r" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF6B8"/><stop offset=".5" stop-color="#FFD02E"/><stop offset="1" stop-color="#E58B00"/></linearGradient>'
    rayos = "".join(f'<path d="M256 214 L{256 + 420 * math.cos(a - 0.09):.0f} {214 + 420 * math.sin(a - 0.09):.0f} L{256 + 420 * math.cos(a + 0.09):.0f} {214 + 420 * math.sin(a + 0.09):.0f} Z" fill="#FFFFFF" fill-opacity=".11"/>' for a in (i * math.tau / 14 for i in range(14)))
    tam = 74 if len(grito) < 10 else 66
    regalo = ('<rect x="216" y="222" width="80" height="60" rx="4" fill="#FFD02E"/><rect x="208" y="206" width="96" height="22" rx="4" fill="#FFE27A"/><rect x="247" y="206" width="18" height="76" fill="#E11D48"/>'
              '<path d="M256 206 C236 170 206 180 218 198 C224 206 242 207 256 206 C270 207 288 206 294 198 C306 180 276 170 256 206 Z" fill="none" stroke="#E11D48" stroke-width="10" stroke-linejoin="round"/>')
    return volumen(svg(W, H, f'<rect x="14" y="14" width="484" height="292" rx="14" fill="#123C86"/><rect x="20" y="20" width="472" height="46" rx="9" fill="url(#b)"/><rect x="20" y="58" width="472" height="8" fill="#1D5FC4"/>'
                       f'<clipPath id="c"><rect x="22" y="66" width="468" height="232"/></clipPath><rect x="22" y="66" width="468" height="232" fill="url(#f)"/><g clip-path="url(#c)">{rayos}</g>'
                       + letrero(36, 53, 27, arriba, "#FFFFFF", "Tomorrow", 600, ancla="start") + '<rect x="448" y="26" width="36" height="30" rx="6" fill="url(#x)" stroke="#fff" stroke-width="2.500"/><path d="M459 34 L473 48 M473 34 L459 48" stroke="#fff" stroke-width="5" stroke-linecap="round"/>'
                       + letrero(256, 150, tam, grito, "url(#r)", "Tomorrow", 700, "#3B0A5E", 12) + regalo, defs), 6, 0.7, 0.03, semilla=6)


def mayores(_):
    defs = '<radialGradient id="g" cx=".40" cy=".32" r=".8"><stop offset="0" stop-color="#3A3644"/><stop offset="1" stop-color="#0C0A12"/></radialGradient><linearGradient id="r" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF5A5F"/><stop offset="1" stop-color="#B80D1E"/></linearGradient>'
    return volumen(svg(W, H, '<circle cx="256" cy="160" r="150" fill="url(#r)"/><circle cx="256" cy="160" r="122" fill="url(#g)"/>' + letrero(252, 206, 126, "+18", "#FFFFFF", "Tomorrow", 700), defs), 11, 1.0, 0.03, 0.10, semilla=7)


def ficha(_):
    """Una ficha de casino y, recargado en ella, un dado."""
    defs = '<radialGradient id="g" cx=".40" cy=".34" r=".8"><stop offset="0" stop-color="#2FB36A"/><stop offset="1" stop-color="#0C6B37"/></radialGradient>'
    cx, cy = 218, 160
    marcas = "".join(f'<path d="M{cx} {cy} L{cx + 160 * math.cos(a - 0.17):.1f} {cy + 160 * math.sin(a - 0.17):.1f} L{cx + 160 * math.cos(a + 0.17):.1f} {cy + 160 * math.sin(a + 0.17):.1f} Z" fill="#F6F1E4"/>' for a in (0.2 + i * math.tau / 8 for i in range(8)))
    f = volumen(svg(W, H, f'<clipPath id="c"><circle cx="{cx}" cy="{cy}" r="148"/></clipPath><circle cx="{cx}" cy="{cy}" r="148" fill="url(#g)"/><g clip-path="url(#c)">{marcas}</g><circle cx="{cx}" cy="{cy}" r="108" fill="#F6F1E4"/><circle cx="{cx}" cy="{cy}" r="99" fill="url(#g)"/><circle cx="{cx}" cy="{cy}" r="86" fill="none" stroke="#F6F1E4" stroke-width="3" stroke-dasharray="7 8"/>'
                    + letrero(cx - 6, cy + 34, 96, "$", "#F6F1E4", "Tomorrow", 700), defs), 9, 1.0, 0.03, semilla=8)
    # El dado, en tres caras: arriba 5, izquierda 3, derecha 1 (las opuestas suman siete).
    def cara(o, u, v, puntos, relleno):
        def lugar(a, b):
            return o[0] + u[0] * a + v[0] * b, o[1] + u[1] * a + v[1] * b
        esquinas = " ".join(f"{x:.1f},{y:.1f}" for x, y in (lugar(0, 0), lugar(1, 0), lugar(1, 1), lugar(0, 1)))
        s = f'<polygon points="{esquinas}" fill="{relleno}" stroke="{relleno}" stroke-width="12" stroke-linejoin="round"/>'
        for a, b in puntos:
            x, y = lugar(a, b)
            m = f"matrix({u[0] / 90:.4f} {u[1] / 90:.4f} {v[0] / 90:.4f} {v[1] / 90:.4f} {x:.1f} {y:.1f})"
            s += f'<circle r="9.500" fill="#7A0F1C" transform="{m}"/><circle cx="-1.500" cy="-2" r="7.500" fill="#C31B30" transform="{m}"/>'
        return s
    cinco = [(0.24, 0.24), (0.76, 0.24), (0.5, 0.5), (0.24, 0.76), (0.76, 0.76)]
    o = (400, 142)                               # la esquina de arriba más cercana
    izq, der, baja = (-80, -34), (78, -40), (4, 104)
    lejana = (o[0] + izq[0] + der[0], o[1] + izq[1] + der[1])
    dado = svg(W, H, '<ellipse cx="398" cy="262" rx="92" ry="20" fill="#000" fill-opacity=".34"/>'
               + cara((o[0] + izq[0], o[1] + izq[1]), (-izq[0], -izq[1]), baja, [(0.24, 0.24), (0.5, 0.5), (0.76, 0.76)], "#DDD3C4") + cara(o, der, baja, [(0.5, 0.5)], "#B9AC9C")
               + cara(lejana, (-der[0], -der[1]), (-izq[0], -izq[1]), cinco, "#FFFBF0"))
    return junta(f, dado)


def corazon(_):
    defs = '<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF7A9C"/><stop offset="1" stop-color="#E11D55"/></linearGradient>'
    globo = "M66 34 H446 Q482 34 482 70 V196 Q482 232 446 232 H196 L140 288 Q132 296 132 284 V232 H66 Q30 232 30 196 V70 Q30 34 66 34 Z"
    c = "M150 184 C112 156 92 136 92 111 C92 90 107 77 124 77 C137 77 146 84 150 94 C154 84 163 77 176 77 C193 77 208 90 208 111 C208 136 188 156 150 184 Z"
    return volumen(svg(W, H, f'<path d="{globo}" fill="url(#g)"/><path d="{c}" fill="#FFFFFF"/>' + letrero(342, 171, 108, "99+", "#FFFFFF", "Tomorrow", 700), defs), 12, 0.95, 0.02, 0.10, semilla=9)


def bicho():
    """Un escarabajo de caparazón metálico: seis patas que salen del tórax, tres por lado."""
    n = 384
    c = n / 2
    patas = ""
    for lado in (-1, 1):
        for (y0, codo, pie) in ((150, (74, -52), (128, -86)), (186, (92, -4), (150, 6)), (214, (82, 48), (126, 104))):
            x0 = c + lado * 34
            patas += f'<path d="M{x0} {y0} L{c + lado * codo[0]} {y0 + codo[1]} L{c + lado * pie[0]} {y0 + pie[1]}" fill="none" stroke="#120A1E" stroke-width="15" stroke-linejoin="round" stroke-linecap="round"/>'
            patas += f'<path d="M{x0} {y0 - 3} L{c + lado * codo[0]} {y0 + codo[1] - 3} L{c + lado * pie[0]} {y0 + pie[1] - 3}" fill="none" stroke="#5B4A86" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>'
        patas += f'<path d="M{c + lado * 16} 92 C{c + lado * 30} 62 {c + lado * 58} 60 {c + lado * 74} 36" fill="none" stroke="#120A1E" stroke-width="9" stroke-linecap="round"/>'
    defs = ('<radialGradient id="e" cx=".34" cy=".26" r=".95"><stop offset="0" stop-color="#E6FFB0"/><stop offset=".22" stop-color="#7BE05A"/><stop offset=".55" stop-color="#1C8A4C"/><stop offset="1" stop-color="#0A2E2A"/></radialGradient>'
            '<radialGradient id="t" cx=".36" cy=".26" r=".9"><stop offset="0" stop-color="#C9F7FF"/><stop offset=".35" stop-color="#2FA7A0"/><stop offset="1" stop-color="#0B2B3A"/></radialGradient>')
    cuerpo = (f'<ellipse cx="{c}" cy="106" rx="38" ry="31" fill="url(#t)"/><circle cx="{c - 27}" cy="96" r="9" fill="#FFB3C7"/><circle cx="{c + 27}" cy="96" r="9" fill="#FFB3C7"/><circle cx="{c - 28}" cy="94" r="3.500" fill="#fff"/><circle cx="{c + 26}" cy="94" r="3.500" fill="#fff"/>'
              f'<path d="M{c - 62} 168 Q{c - 58} 122 {c} 122 Q{c + 58} 122 {c + 62} 168 Q{c} 188 {c - 62} 168 Z" fill="url(#t)"/>'
              f'<path d="M{c} 170 Q{c - 70} 172 {c - 74} 236 Q{c - 74} 322 {c} 342 Q{c + 74} 322 {c + 74} 236 Q{c + 70} 172 {c} 170 Z" fill="url(#e)"/><path d="M{c} 176 V338" stroke="#06201C" stroke-width="5"/>'
              f'<path d="M{c - 34} 186 Q{c - 52} 250 {c - 26} 318 M{c + 34} 186 Q{c + 52} 250 {c + 26} 318" fill="none" stroke="#06201C" stroke-opacity=".42" stroke-width="3.500"/>')
    return junta(svg(n, n, patas), volumen(svg(n, n, cuerpo, defs), 14, 0.8, 0.02, semilla=10))


# ── Las pesas ────────────────────────────────────────────────────────────────
METALES = {"suave": ((0.80, 0.83, 0.90), (0.34, 0.36, 0.44)), "normal": ((0.56, 0.55, 0.60), (0.17, 0.16, 0.21)), "estricta": ((1.00, 0.76, 0.34), (0.46, 0.24, 0.05))}


def pesa(nombre, ancho, alto, soles):
    """Una pesa de laboratorio torneada: su contorno da la forma, y de la forma sale el reflejo."""
    e = 4
    n_w, n_h = (ancho + 12) * e, (alto + 12) * e
    y = (np.arange(n_h, dtype=np.float32) + 0.5) / e - 6
    x = (np.arange(n_w, dtype=np.float32) + 0.5) / e - (ancho + 12) / 2
    R = ancho / 2
    perilla, cuello, hombro = 0.40 * R, 0.21 * R, 0.30 * alto
    puntos = [(0, 0.0), (0.6, perilla * 0.62), (0.030 * alto, perilla * 0.90), (0.075 * alto, perilla), (0.125 * alto, perilla * 0.86), (0.165 * alto, cuello * 1.25), (0.20 * alto, cuello), (0.245 * alto, cuello * 1.12),
              (0.285 * alto, cuello * 1.9), (hombro, R * 0.62), (hombro + 0.025 * alto, R * 0.86), (hombro + 0.06 * alto, R * 0.97), (hombro + 0.10 * alto, R), (alto * 0.55, R), (alto * 0.562, R * 0.965), (alto * 0.578, R * 0.965), (alto * 0.59, R),
              (alto - 3.2, R), (alto - 1.2, R * 0.965), (alto, R * 0.90)]
    py, pr = np.array(puntos, np.float32).T
    radio = np.interp(y, py, pr, left=0, right=0)
    radio = cv2.GaussianBlur(radio[:, None], (0, 0), 1.6)[:, 0] * (y >= -0.2) * (y <= alto + 0.2)
    sube = np.gradient(radio) * e
    xx, rr, ss = np.meshgrid(x, radio)[0], radio[:, None], sube[:, None]
    q = np.clip(xx / np.maximum(rr, 1e-3), -1, 1)
    nx, ny, nz = q, -ss * np.ones_like(q), np.sqrt(np.clip(1 - q * q, 0, 1))
    largo = np.sqrt(nx**2 + ny**2 + nz**2)
    nx, ny, nz = nx / largo, ny / largo, nz / largo
    # Lo que se refleja: de aquí para allá, un cuarto oscuro con el disco a la izquierda y una ventana a la derecha.
    rx, ry = 2 * nz * nx, 2 * nz * ny
    def franja(centro, ancho_f):
        return np.exp(-((rx - centro) / ancho_f) ** 2)
    entorno = 0.10 + 1.05 * franja(-0.62, 0.17) + 0.34 * franja(-0.18, 0.30) + 0.62 * franja(0.70, 0.13) + 0.55 * np.exp(-((ry + 0.80) / 0.28) ** 2) - 0.10 * np.clip(ry, 0, 1)
    azar = np.random.default_rng(len(nombre))
    torno = cv2.GaussianBlur(azar.random((n_h, 1), np.float32), (0, 0), 1.0) - 0.5
    entorno = np.clip(entorno * (1 + 0.55 * torno), 0, 2)
    claro, oscuro = (np.array(c, np.float32) for c in METALES[nombre])
    c = oscuro + (claro - oscuro) * np.clip(entorno, 0, 1)[..., None] + np.clip(entorno - 0.80, 0, 1)[..., None] * 0.75
    c *= (0.55 + 0.45 * np.clip(nz * 1.6, 0, 1))[..., None]
    # El grabado: cuántos soles pesa. Hundido: sombra arriba, luz abajo.
    tam, cy = 0.27 * alto, alto * 0.785
    numero, hueco, sol = mide(str(soles), tam), tam * 0.16, tam * 0.27
    x0 = (ancho + 12 - numero - hueco - 2 * sol) / 2
    sx, sy = x0 + numero + hueco + sol, cy + 6
    marca = svg(n_w, n_h, f'<g transform="scale({e})">{letrero(x0, sy + tam * 0.35, tam, str(soles), "#fff", "Tomorrow", 700, ancla="start")}'
                f'<circle cx="{sx}" cy="{sy}" r="{sol}" fill="none" stroke="#fff" stroke-width="1.450"/><circle cx="{sx}" cy="{sy}" r="1.250" fill="#fff"/></g>')[..., 3]
    abajo = np.roll(marca, round(0.8 * e), axis=0)
    c = c * (1 - 0.72 * marca[..., None]) + (np.clip(abajo - marca, 0, 1) * 0.34)[..., None] * claro
    a = np.clip((rr - np.abs(xx)) * e + 0.5, 0, 1) * ((y >= 0) & (y <= alto))[:, None]
    img = np.dstack([np.clip(c, 0, 1), a.astype(np.float32)])
    # La sombra donde se apoya.
    piso = np.zeros((n_h, n_w), np.float32)
    cv2.ellipse(piso, (n_w // 2, round((alto + 6 - 0.5) * e)), (round(R * 1.04 * e), round(3.0 * e)), 0, 0, 360, 0.85, -1)
    piso = cv2.GaussianBlur(piso, (0, 0), 1.5 * e)
    return junta(np.dstack([np.zeros((n_h, n_w, 3), np.float32), piso]), img)


def luna(lado=128):
    """Una lunita con cráteres, alumbrada desde la izquierda: los sitios que se dejan pasar."""
    azar = np.random.default_rng(77)
    y, x = np.mgrid[0:lado, 0:lado].astype(np.float32)
    r = lado / 2 - 6
    u, v = (x + 0.5 - lado / 2) / r, (y + 0.5 - lado / 2) / r
    d = np.hypot(u, v)
    z = np.sqrt(np.clip(1 - d * d, 0, 1))
    alto = 5.0 * nube(lado, lado, 6, 6, azar, octavas=4)
    for _ in range(26):
        a, c, s = azar.uniform(0, 2 * np.pi), azar.uniform(0, 0.92), azar.uniform(0.05, 0.22)
        q = np.hypot(u - c * np.cos(a), v - c * np.sin(a)) / s
        alto += s * lado * 0.20 * (np.where(q < 1, q**2 - 1, 0) + 0.6 * np.exp(-((q - 1) / 0.22) ** 2))
    alto = cv2.GaussianBlur(alto.astype(np.float32), (0, 0), 0.9)
    gx, gy = cv2.Sobel(alto, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(alto, cv2.CV_32F, 0, 1, ksize=3) / 8
    luz = np.clip(-0.80 * (u - 0.30 * gx) - 0.34 * (v - 0.30 * gy) + 0.50 * z, 0, 1)
    tono = 0.62 + 0.30 * nube(lado, lado, 4, 4, azar, octavas=3)
    c = (tono * (0.10 + 1.05 * luz))[..., None] * np.array([0.86, 0.95, 1.0], np.float32)
    c += (np.clip(u - 0.2, 0, 1) * (1 - z) * 0.20)[..., None] * np.array([0.25, 0.85, 0.95], np.float32)
    return np.dstack([np.clip(c, 0, 1), np.clip((1 - d) * r + 0.5, 0, 1).astype(np.float32)])


def achicar(img, ancho, alto):
    """Con el color ya multiplicado por su opacidad: sin orillas oscuras."""
    p = np.dstack([img[..., :3] * img[..., 3:], img[..., 3]]).astype(np.float32)
    p = cv2.resize(p, (ancho, alto), interpolation=cv2.INTER_AREA)
    return np.dstack([p[..., :3] / np.maximum(p[..., 3:], 1e-4), p[..., 3]])


def guardar(img, ruta, calidad=None):
    bgra = np.clip(img[..., [2, 1, 0, 3]] * 255 + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(str(ruta), bgra, [cv2.IMWRITE_WEBP_QUALITY, calidad] if calidad else [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print(f"{ruta.name}  {ruta.stat().st_size / 1e3:.0f} kB")


def cuadrado(img, lado, de=None):
    """Un ícono: lo dibujado, centrado en un cuadro."""
    ys, xs = np.where(img[..., 3] > 0.02)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    n = max(y1 - y0, x1 - x0) + 8
    q = np.zeros((n, n, 4), np.float32)
    oy, ox = (n - (y1 - y0)) // 2, (n - (x1 - x0)) // 2
    q[oy:oy + y1 - y0, ox:ox + x1 - x0] = img[y0:y1, x0:x1]
    return achicar(q, lado, lado)


if __name__ == "__main__":
    destino = Path(sys.argv[1])
    TEXTOS = {"es": ("¡OFERTA!", "−50 %", "", "Clic aquí", ("Ganador nº 1 000 000", "¡GANASTE!"), "", "", ""), "en": ("SALE!", "−50%", "", "Click here", ("Winner no. 1,000,000", "YOU WON!"), "", "", "")}
    quienes = (oferta, etiqueta, galleta, boton, premio, mayores, ficha, corazon)
    for idioma, textos in TEXTOS.items():
        hoja = np.zeros((320, 1024, 4), np.float32)
        for i, (hacer, texto) in enumerate(zip(quienes, textos)):
            f, k = divmod(i, 4)
            hoja[f * 160 + 2:f * 160 + 158, k * 256 + 2:k * 256 + 254] = achicar(hacer(texto), 252, 156)
        guardar(hoja, destino / f"caidos-{idioma}.webp", 90)
    for nombre, img in (("anuncios", etiqueta("%", 190)), ("malware", bicho()), ("adultos", mayores("")), ("apuestas", ficha("")), ("social", corazon(""))):
        guardar(cuadrado(img, 104), destino / f"tipo-{nombre}.png")
    guardar(achicar(luna(), 40, 40), destino / "luna.png")
    for nombre, ancho, alto, soles in (("suave", 40, 50, 5), ("normal", 50, 62, 10), ("estricta", 60, 74, 20)):
        img = pesa(nombre, ancho, alto, soles)
        guardar(achicar(img, (ancho + 12) * 2, (alto + 12) * 2), destino / f"pesa-{nombre}.png")
