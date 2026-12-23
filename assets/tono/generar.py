#!/usr/bin/env python3
"""Andromeda Linux — imágenes del widget «Tonalidad»: una rueda de cartulina, como las de bolsillo.

El disco de afuera es cartulina crema impresa a tres tintas (violeta, rosa y turquesa, con su
trama de puntos), con las tonalidades mayores en el orden del círculo de quintas; encima va
pegado un disco de cartulina violeta con las menores. Cada tonalidad tiene un agujero por el
que pasa la luz de atrás. Todo gira sobre un remache de latón y un aro marca la que está puesta.

Lo que gira no lleva luz ni sombra, porque daría vueltas con el disco: eso va en imágenes
fijas, encima y debajo. La lámpara está arriba a la izquierda. Todo al doble de tamaño.

    python3 assets/tono/generar.py     requiere numpy, opencv, pillow, fonttools y rsvg-convert
"""

import math
import sys
from pathlib import Path

import cv2
import numpy as np
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "assets/ventanas"))
import generar as taller  # noqa: E402
from generar import escalon, grano, polar, ruido, svg  # noqa: E402

taller.azar = np.random.default_rng(20261224)
azar = taller.azar
LETRAS = REPO / "system_files/usr/share/fonts/andromeda"

E = 2
RADIO = 111                              # el del disco, a tamaño normal
LADO = 252                               # la imagen: con aire para la sombra y el aro
R = RADIO * E
L = LADO * E
MENORES = 0.685                          # hasta dónde llega el disco violeta (1 = la orilla del grande)
CENTRO = 0.385                           # y hasta dónde el dibujo de en medio
AGUJEROS = (0.735, 0.455)                # a qué altura van: los de las mayores y los de las menores
QUINTAS_ES = (("Do", "Sol", "Re", "La", "Mi", "Si", "Fa♯", "Re♭", "La♭", "Mi♭", "Si♭", "Fa"),
              ("La", "Mi", "Si", "Fa♯", "Do♯", "Sol♯", "Mi♭", "Si♭", "Fa", "Do", "Sol", "Re"))
QUINTAS_EN = (("C", "G", "D", "A", "E", "B", "F♯", "D♭", "A♭", "E♭", "B♭", "F"),
              ("A", "E", "B", "F♯", "C♯", "G♯", "E♭", "B♭", "F", "C", "G", "D"))
TINTAS = {"violeta": "#5A35C8", "rosa": "#E0407F", "turquesa": "#0E93A6", "negra": "#1D1436"}


def color(hexa):
    return np.array([int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def suave(a, radio):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), radio)


def guardar(a, nombre, **mas):
    return taller.guardar(a, "tono", nombre, **mas)


def disco(radio, r=None):
    """Un círculo lleno de 0 a 1, con la orilla suavizada."""
    r = polar(L)[0] * (L / 2) / R if r is None else r
    return 1 - escalon(radio - 0.75 / R, radio + 0.75 / R, r)


# ── Las letras, como trazos ──────────────────────────────────────────────────
SOSTENIDO = ("M112 20H186V790H112Z M270 100H344V870H270Z M30 222L426 326V462L30 358Z M30 486L426 590V726L30 622Z", 456)
BEMOL = ("M46 900H122V446C196 506 292 506 350 446C424 366 392 240 296 142C226 72 140 14 46 -40Z M122 330V104C184 148 232 198 254 256C278 320 252 362 206 360C168 358 144 346 122 330Z", 430)
_fuentes = {}


def trazo(texto, fuente, tam):
    """El texto como trazos de SVG, con la línea base en y = 0, y su ancho. Los sostenidos y bemoles son propios:
    las letras del tema no los traen."""
    if fuente not in _fuentes:
        f = TTFont(LETRAS / f"{fuente}.ttf")
        _fuentes[fuente] = f, f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm
    f, formas, mapa, em = _fuentes[fuente]
    x, partes = 0.0, []
    for letra in texto:
        if letra in "♯♭":
            d, ancho = SOSTENIDO if letra == "♯" else BEMOL
            k = tam * 0.00080
            partes.append(f'<path fill-rule="{"nonzero" if letra == "♯" else "evenodd"}" transform="translate({x + tam * 0.02:.2f} {-tam * 0.20:.2f}) scale({k:.5f} {-k:.5f})" d="{d}"/>')
            x += ancho * k + tam * 0.04
            continue
        nombre = mapa[ord(letra)]
        pluma = SVGPathPen(formas)
        formas[nombre].draw(pluma)
        k = tam / em
        partes.append(f'<path transform="translate({x:.2f} 0) scale({k:.5f} {-k:.5f})" d="{pluma.getCommands()}"/>')
        x += formas[nombre].width * k
    return "".join(partes), x


def en_rueda(texto, fuente, tam, radio, grados, relleno):
    """Un texto derecho hacia afuera, centrado en ese radio y ese ángulo (0 = arriba, a favor del reloj)."""
    d, ancho = trazo(texto, fuente, tam)
    cabe = radio * R * math.radians(30) * 0.80           # que no se junte con el de la casilla de al lado
    if ancho > cabe:
        tam *= cabe / ancho
        d, ancho = trazo(texto, fuente, tam)
    return (f'<g fill="{relleno}" transform="rotate({grados} {L / 2} {L / 2}) translate({L / 2 - ancho / 2:.2f} {L / 2 - radio * R + tam * 0.35:.2f})">{d}</g>')


# ── Cartulina e imprenta ─────────────────────────────────────────────────────
def cartulina(tono, fuerza=1.0):
    """Fibras sueltas hacia todos lados, motas y manchas muy suaves."""
    fibra = np.zeros((L, L), np.float32)
    for _ in range(1500):
        x, y, a, largo = azar.random() * L, azar.random() * L, azar.random() * math.pi, azar.uniform(6, 26)
        q = (int(x + largo * math.cos(a)), int(y + largo * math.sin(a)))
        cv2.line(fibra, (int(x), int(y)), q, float(azar.choice([-1.0, 1.0])), 1, cv2.LINE_AA)
    fibra = suave(fibra, 0.7)
    luz = 1 + fuerza * (0.045 * fibra + 0.050 * (ruido(L, L, 120, 3) - 0.5) + 0.030 * (ruido(L, L, 7, 2) - 0.5)) + grano(L, L, 0.011 * fuerza)
    return luz[..., None] * color(tono)


def tramas(angulo, paso=4.4):
    """Los puntos de imprenta de una tinta: más grandes donde hay más color. Contesta quien los hace."""
    y, x = np.mgrid[0:L, 0:L].astype(np.float32)
    a = math.radians(angulo)
    u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
    puntos = 0.5 + 0.25 * (np.cos(2 * math.pi * u / paso) + np.cos(2 * math.pi * v / paso))
    # Cuánto papel tapa cada tamaño de punto, medido, para que la tinta salga tan clara como se pide.
    orden = np.sort(puntos.ravel()[::37])

    def con(densidad):
        corte = np.interp(1 - np.clip(densidad, 0, 1), np.linspace(0, 1, len(orden)), orden)
        return suave(escalon(corte - 0.12, corte + 0.12, puntos), 0.45) * escalon(0.004, 0.03, densidad)
    return con


def imprimir(papel, cubre, hexa):
    """Una tinta sobre el papel: lo oscurece, no lo tapa, y no pega parejo."""
    cubre = cubre * (0.86 + 0.14 * escalon(0.18, 0.42, ruido(L, L, 5, 2)))
    return papel * (1 - cubre[..., None] * (1 - color(hexa)))


def rueda():
    r, ang = polar(L)
    r = r * (L / 2) / R
    grados = (np.degrees(ang) + 90) % 360                # 0 arriba, a favor del reloj
    casilla = (np.floor((grados + 15) / 30) % 12).astype(int)
    grande, chico = disco(1.0, r), disco(MENORES, r)

    # El disco de las mayores.
    papel = cartulina("#F3E9D2")
    papel *= (1 - 0.13 * escalon(0.93, 1.0, r) * (0.55 + 0.45 * ruido(L, L, 40, 3)))[..., None] * np.array([1, 0.985, 0.95])     # la orilla, manoseada
    anillo = disco(0.955, r) * (1 - disco(MENORES + 0.012, r))
    separa = np.abs((grados + 15) % 30 - 15) * math.pi / 180 * r * R                 # distancia a la raya entre casillas
    separa = np.minimum(np.abs((grados - 15) % 30), 30 - np.abs((grados - 15) % 30)) * math.pi / 180 * r * R
    dentro = anillo * escalon(1.6, 3.0, separa)
    # El color se aclara donde va el nombre, para que se lea de lejos.
    banda = 1 - 0.80 * np.exp(-((r - 0.850) / 0.052) ** 4)
    for tinta, centro, giro in (("violeta", 0, 45), ("turquesa", 120, 15), ("rosa", 240, 75)):
        puntos = tramas(giro)
        for n in range(12):
            cuanto = max(0.0, math.cos(math.radians(30 * n - centro))) ** 1.15 * 0.44 + 0.02
            papel = imprimir(papel, puntos(cuanto * banda) * dentro * (casilla == n), TINTAS[tinta])
    rayas = "".join(f'<path d="M{L / 2 + R * 0.957 * math.sin(math.radians(g)):.1f} {L / 2 - R * 0.957 * math.cos(math.radians(g)):.1f}L{L / 2 + R * (0.975 if g % 30 else 0.985) * math.sin(math.radians(g)):.1f} {L / 2 - R * (0.975 if g % 30 else 0.985) * math.cos(math.radians(g)):.1f}"/>'
                    for g in range(0, 360, 5))
    lineas = svg(L, L, f'<g fill="none" stroke="#fff"><circle cx="{L / 2}" cy="{L / 2}" r="{R * 0.955}" stroke-width="2"/><g stroke-width="1.600">{rayas}</g></g>')[..., 3]
    papel = imprimir(papel, lineas * 0.85, TINTAS["negra"])

    # Encima, el de las menores: cartulina violeta con tinta crema.
    violeta = cartulina("#3A2A74", 1.7)
    violeta *= (0.94 + 0.10 * escalon(0.2, 0.7, r))[..., None]
    estrellas = "".join(f'<circle cx="{L / 2 + R * q * math.cos(a):.1f}" cy="{L / 2 + R * q * math.sin(a):.1f}" r="{s:.2f}" opacity="{o:.2f}"/>'
                        for q, a, s, o in zip(azar.uniform(0.13, CENTRO - 0.03, 46), azar.uniform(0, 6.283, 46), azar.uniform(0.7, 1.9, 46), azar.uniform(0.35, 1, 46), strict=True))
    brazo = ""
    for vuelta in (0, math.pi):                          # la galaxia, con los brazos de la del fondo
        puntos = [(L / 2 + R * (0.055 + 0.074 * t) * math.cos(vuelta + 1.15 * t), L / 2 + R * (0.055 + 0.074 * t) * 0.92 * math.sin(vuelta + 1.15 * t)) for t in np.linspace(0, 3.6, 40)]
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(puntos, puntos[1:])):
            brazo += f'<path d="M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}" stroke-width="{7.5 * (1 - i / 44) + 1:.1f}" opacity="{0.80 * (1 - i / 42) + 0.05:.2f}"/>'
    adorno = svg(L, L, f'<g fill="#fff">{estrellas}</g><g stroke="#fff" fill="none" stroke-linecap="round">{brazo}</g>'
                 f'<g fill="none" stroke="#fff"><circle cx="{L / 2}" cy="{L / 2}" r="{R * CENTRO}" stroke-width="2"/><circle cx="{L / 2}" cy="{L / 2}" r="{R * (MENORES - 0.018)}" stroke-width="1.500" opacity=".7"/></g>')[..., 3]
    rayado = np.clip(1.5 - separa, 0, 1) * disco(MENORES - 0.018, r) * (1 - disco(CENTRO, r)) * 0.55
    oro = (0.93 + 0.12 * (ruido(L, L, (3, 60), 2) - 0.5))[..., None] * color("#E8C98A")
    m = np.clip(np.maximum(adorno * 0.92, rayado), 0, 1) * (0.84 + 0.16 * escalon(0.2, 0.45, ruido(L, L, 5, 2)))
    violeta = violeta * (1 - m[..., None]) + oro * m[..., None]
    violeta *= (1 + 0.55 * np.exp(-((r - MENORES) / 0.006) ** 2) * (0.6 + 0.4 * ruido(L, L, 14, 2)))[..., None]     # el canto del corte, más claro
    todo = papel * (1 - chico[..., None]) + violeta * chico[..., None]

    # Los agujeros: perforados con sacabocados, con su orilla.
    alfa = grande.copy()
    for radio, mide in zip(AGUJEROS, (6.6, 5.4), strict=True):
        for n in range(12):
            a = math.radians(30 * n)
            x, y = L / 2 + radio * R * math.sin(a), L / 2 - radio * R * math.cos(a)
            yy, xx = np.mgrid[0:L, 0:L].astype(np.float32)
            d = np.hypot(xx - x, yy - y)
            todo *= (1 - 0.40 * np.exp(-((d - mide - 0.6) / 1.4) ** 2))[..., None]
            alfa *= escalon(mide - 0.8, mide + 0.8, d)
    guardar(np.dstack([np.clip(todo, 0, 1), alfa]).astype(np.float32), "rueda")

    # Los nombres van aparte, uno por idioma: la tinta negra hunde un poco el papel.
    for lengua, (mayores, menores) in (("es", QUINTAS_ES), ("en", QUINTAS_EN)):
        capa = np.zeros((L, L, 4), np.float32)
        for nombres, radio, tam, fuente, hexa, sufijo in ((mayores, 0.848, 30, "Tomorrow-Bold", TINTAS["negra"], ""), (menores, 0.572, 23, "Tomorrow-SemiBold", "#FFF1D2", "m")):
            m = svg(L, L, "".join(en_rueda(n + sufijo, fuente, tam, radio, 30 * i, "#fff") for i, n in enumerate(nombres)))[..., 3]
            m = m * (0.88 + 0.12 * escalon(0.2, 0.4, ruido(L, L, 4, 2)))
            capa[..., :3] = np.where(m[..., None] > capa[..., 3:], color(hexa), capa[..., :3])
            capa[..., 3] = np.maximum(capa[..., 3], m)
        guardar(capa, f"nombres-{lengua}")


def fijas():
    """Lo que no gira: la sombra de abajo, y la luz y la penumbra de encima."""
    r, ang = polar(L)
    r = r * (L / 2) / R
    m = disco(1.0, r)
    s = np.roll(np.roll(suave(m, 9), 13, 0), 6, 1) * 0.62 + np.roll(suave(m, 2.5), 3, 0) * 0.35
    a = np.dstack([np.full((L, L, 3), (0.015, 0.010, 0.05), np.float32), np.clip(s, 0, 0.9)])
    # Por los agujeros se ve lo oscuro de atrás.
    fondo = np.dstack([np.full((L, L, 3), (0.055, 0.040, 0.12), np.float32), disco(0.97, r)])
    a = np.where(fondo[..., 3:] > 0.5, fondo, a)
    guardar(a.astype(np.float32), "sombra")

    lampara = np.cos(ang + math.radians(128))            # 1 = mira a la lámpara (arriba a la izquierda)
    claro = np.zeros((L, L), np.float32)
    oscuro = np.zeros((L, L), np.float32)
    # Los cantos de los dos discos.
    for radio, fuerza in ((0.992, 0.60), (MENORES - 0.006, 0.42)):
        canto = np.exp(-((r - radio) / 0.0075) ** 2)
        claro += canto * np.clip(lampara, 0, 1) * fuerza
        oscuro += canto * np.clip(-lampara, 0, 1) * fuerza * 0.9
    # La sombra del disco violeta sobre el crema: cae abajo a la derecha.
    chico = disco(MENORES, r)
    caida = np.roll(np.roll(suave(chico, 4.5), 7, 0), 4, 1) * (1 - chico)
    oscuro += caida * 0.42
    # Fuera de la familia de la tonalidad (la de arriba y sus vecinas) queda en penumbra.
    grados = np.degrees(ang) + 90
    grados = np.abs((grados + 180) % 360 - 180)
    fuera = escalon(44.6, 45.8, grados)
    penumbra = fuera * (0.30 + 0.12 * escalon(60, 180, grados)) * (1 - 0.6 * disco(CENTRO, r))
    claro += (1 - fuera) * 0.10 * np.exp(-((grados / 34) ** 2)) * (1 - disco(CENTRO, r))
    y, x = np.mgrid[0:L, 0:L].astype(np.float32) / L
    claro += 0.10 * np.exp(-(((x - 0.30) / 0.22) ** 2 + ((y - 0.22) / 0.18) ** 2))
    oscuro = np.clip(oscuro + penumbra, 0, 1)
    total = np.clip(claro + oscuro, 1e-4, 0.92)
    blanco = (claro / np.maximum(claro + oscuro, 1e-4))[..., None]
    capa = np.dstack([blanco * np.array([1.0, 0.97, 0.90]) + (1 - blanco) * np.array([0.035, 0.018, 0.12]), total * m])
    guardar(capa.astype(np.float32), "luz-fija")


LATON = """<linearGradient id="laton" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFF6D2"/><stop offset=".26" stop-color="#DDB45C"/><stop offset=".52" stop-color="#8F6522"/><stop offset=".76" stop-color="#CFA046"/><stop offset="1" stop-color="#4C310D"/></linearGradient>
  <linearGradient id="revés" x1="1" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#FFEFC0"/><stop offset=".35" stop-color="#C6963C"/><stop offset="1" stop-color="#4A2F0C"/></linearGradient>
  <filter id="b1"><feGaussianBlur stdDeviation="1.300"/></filter><filter id="b3"><feGaussianBlur stdDeviation="3.200"/></filter><filter id="b6"><feGaussianBlur stdDeviation="6"/></filter>"""


def aro():
    """El aro de latón que marca la tonalidad puesta, con su vidrio."""
    lado = 52 * E
    c = lado / 2
    cuerpo = f"""<circle cx="{c + 3}" cy="{c + 7}" r="36" fill="none" stroke="#06030F" stroke-width="9" opacity=".55" filter="url(#b3)"/>
      <circle cx="{c}" cy="{c}" r="35" fill="#fff" opacity=".07"/>
      <circle cx="{c}" cy="{c}" r="36.500" fill="none" stroke="url(#laton)" stroke-width="7"/>
      <circle cx="{c}" cy="{c}" r="39.600" fill="none" stroke="#FFF7DC" stroke-opacity=".65" stroke-width="1.200"/>
      <circle cx="{c}" cy="{c}" r="33.200" fill="none" stroke="url(#revés)" stroke-width="1.600"/>
      <path d="M{c - 27} {c - 9} A28.500 28.500 0 0 1 {c + 6} {c - 27.500} A40 40 0 0 0 {c - 27} {c - 9}" fill="#fff" opacity=".55" filter="url(#b1)"/>
      <path d="M{c + 12} {c + 25} A28 28 0 0 0 {c + 26} {c + 10}" fill="none" stroke="#CFC4FF" stroke-opacity=".5" stroke-width="2.600" stroke-linecap="round" filter="url(#b1)"/>"""
    guardar(svg(lado, lado, cuerpo, LATON), "aro")


def remache():
    lado = 34 * E
    c = lado / 2
    a = svg(lado, lado, f"""<circle cx="{c + 2.500}" cy="{c + 6}" r="22" fill="#06030F" opacity=".65" filter="url(#b3)"/>
      <circle cx="{c}" cy="{c}" r="22" fill="url(#laton)"/><circle cx="{c}" cy="{c}" r="21.400" fill="none" stroke="#FFF7DC" stroke-opacity=".6" stroke-width="1.200"/>
      <circle cx="{c}" cy="{c}" r="14.500" fill="url(#revés)"/><circle cx="{c}" cy="{c}" r="13" fill="url(#domo)"/>
      <ellipse cx="{c - 4.500}" cy="{c - 5.500}" rx="5" ry="3" fill="#fff" opacity=".85" transform="rotate(-38 {c - 4.500} {c - 5.500})" filter="url(#b1)"/>""",
            LATON + '<radialGradient id="domo" cx=".36" cy=".30" r=".85"><stop offset="0" stop-color="#FFF8DC"/><stop offset=".35" stop-color="#DDB45C"/><stop offset=".75" stop-color="#8A5F1E"/><stop offset="1" stop-color="#3A2408"/></radialGradient>')
    r, g = polar(lado)
    vuelta = np.interp(g.ravel(), np.linspace(-math.pi, math.pi, 500), azar.random(500)).reshape(g.shape)
    zona = ((r > 0.44) & (r < 0.64))[..., None]
    a[..., :3] = np.where(zona, a[..., :3] * (0.92 + 0.16 * vuelta[..., None]), a[..., :3])
    guardar(a, "remache")


def chinche():
    """La que detiene la rueda cuando la tonalidad se puso a mano: cabeza de plástico violeta, vista de lado."""
    ancho, alto = 40 * E, 46 * E
    cuerpo = """<path d="M30 74 L58 50" stroke="#06030F" stroke-width="7" opacity=".45" stroke-linecap="round" filter="url(#b3)"/>
      <path d="M26.500 77 L42 57 L46 60 Z" fill="url(#acero)"/>
      <g transform="translate(47 52) rotate(38)">
        <path d="M-15.500 0 C-15.500 -5 15.500 -5 15.500 0 L15.500 3.500 C15.500 8.500 -15.500 8.500 -15.500 3.500 Z" fill="url(#hondo)"/>
        <ellipse cx="0" cy="0" rx="15.500" ry="5" fill="url(#claro)"/>
        <path d="M-7.500 -1 C-6 -9 -6.500 -14 -10.500 -21 L10.500 -21 C6.500 -14 6 -9 7.500 -1 C5 1.200 -5 1.200 -7.500 -1 Z" fill="url(#cuello)"/>
        <path d="M-13 -22 C-13 -17.500 13 -17.500 13 -22 L13 -26 L-13 -26 Z" fill="url(#hondo)"/>
        <ellipse cx="0" cy="-26" rx="13" ry="4.600" fill="url(#claro)"/>
        <ellipse cx="-4" cy="-27" rx="5" ry="1.500" fill="#fff" opacity=".8"/>
        <path d="M-4.600 -18 C-3.400 -13 -3.600 -8 -4.400 -3" stroke="#fff" stroke-opacity=".6" stroke-width="2" fill="none" stroke-linecap="round" filter="url(#b1)"/>
      </g>"""
    defs = LATON + """<linearGradient id="acero" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#6A6488"/></linearGradient>
      <linearGradient id="cuello" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8F6BFF"/><stop offset=".3" stop-color="#B9A0FF"/><stop offset=".62" stop-color="#6A3FE0"/><stop offset="1" stop-color="#35189A"/></linearGradient>
      <linearGradient id="hondo" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7A53F2"/><stop offset=".35" stop-color="#9C7BFF"/><stop offset="1" stop-color="#2E1488"/></linearGradient>
      <linearGradient id="claro" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#D6C8FF"/><stop offset=".5" stop-color="#9270FA"/><stop offset="1" stop-color="#5A31D0"/></linearGradient>"""
    guardar(svg(ancho, alto, cuerpo, defs), "chinche")


def destello():
    """La luz que pasa por un agujero: el puntito encendido y su halo sobre el papel."""
    lado = 40 * E
    r, _ = polar(lado)
    punto = 1 - escalon(0.13, 0.19, r)
    halo = np.exp(-(r / 0.30) ** 2) * 0.62 + np.exp(-(r / 0.60) ** 2) * 0.16
    halo *= 1 - escalon(0.80, 1.0, r)
    a = np.clip(punto + halo * (1 - punto), 0, 1)
    c = punto[..., None] * np.array([1.0, 0.88, 0.50]) + (1 - punto[..., None]) * np.array([1.0, 0.70, 0.28])
    guardar(np.dstack([c, a]).astype(np.float32), "destello")


def alteraciones():
    """El sostenido y el bemol del nombre grande, del color de las letras del tema."""
    for nombre, signo in (("sostenido", "♯"), ("bemol", "♭")):
        d, ancho = trazo(signo, "Tomorrow-Bold", 60)
        guardar(svg(math.ceil(ancho) + 2, 64, f'<g fill="#E8E6FF" transform="translate(0 46)">{d}</g>'), nombre)


if __name__ == "__main__":
    rueda()
    fijas()
    aro()
    remache()
    chinche()
    destello()
    alteraciones()
