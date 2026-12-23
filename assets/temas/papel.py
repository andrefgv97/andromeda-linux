"""Cuero y papel: la mesa de quien escribe canciones. Hojas de cuaderno con pastas de cuero y filete
dorado, una regla de maple por barra, íconos en estampillas, tinta, marcatextos y sellos de lacre.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math

import cv2
import materiales as m
import numpy as np
from pieles import BLANCO, NEGRO, Piel, ident, mete
from piezas import Capa
from tema import mezcla

SEPIA = "#2a1d12"                       # la tinta de siempre, y la sombra de todo
ORO = ("#f0d48a", "#b98a34")


def pulso(puntos, semilla=1, temblor=0.35, cierra=False):
    """Un trazo hecho a mano: pasa por esos puntos, con un poco de temblor."""
    azar = np.random.default_rng(semilla)
    p = [(x + float(azar.uniform(-temblor, temblor)), y + float(azar.uniform(-temblor, temblor))) for x, y in puntos]
    d = f"M{p[0][0]:.2f} {p[0][1]:.2f}"
    vueltas = p[1:] + ([p[0]] if cierra else [])
    for i, (x, y) in enumerate(vueltas):
        ax, ay = (p[0], *vueltas)[i]
        mx, my = (ax + x) / 2 + float(azar.uniform(-temblor, temblor)) * 1.4, (ay + y) / 2 + float(azar.uniform(-temblor, temblor)) * 1.4
        d += f"Q{mx:.2f} {my:.2f} {x:.2f} {y:.2f}"
    return d + ("Z" if cierra else "")


def gota(cx, cy, r, semilla=3, onda=0.07, lados=26):
    """El contorno de un sello de lacre: redondo, pero no tanto."""
    azar = np.random.default_rng(semilla)
    f1, f2 = azar.uniform(0, 6.28, 2)
    q = [r * (1 + onda * (0.6 * math.sin(3 * t + f1) + 0.4 * math.sin(5 * t + f2))) for t in (2 * math.pi * k / lados for k in range(lados))]
    return "M" + "L".join(f"{cx + q[k] * math.cos(2 * math.pi * k / lados):.2f} {cy + q[k] * math.sin(2 * math.pi * k / lados):.2f}" for k in range(lados)) + "Z"


class Papel(Piel):
    id, clave = "papel", "Papel"
    corto = {"es": "papel", "en": "paper"}
    nombre = {"es": "Cuero y papel", "en": "Leather & Paper"}
    descripcion = {"es": "Hojas de cuaderno, tinta y lacre sobre madera", "en": "Notebook pages, ink and sealing wax on wood"}
    oscuro = False
    letras = {"texto": "Newsreader", "titulos": "Young Serif", "ventana": "Young Serif"}
    tamano_letra = 11
    borde_ventana = "Large"
    iconos = "Andromeda-Papel"
    fondo_vivo = ("org.andromeda.mesa", {"Material": "papel"})
    fondo_fijo = "AndromedaPapel"
    sonidos = "andromeda-papel"
    alto_dock = 68
    # La terminal es una hoja de máquina de escribir.
    terminal_ = dict(fondo="#f8f1df", texto="#2a1d12", margen=14, letra=("Courier Prime", 11), cursor=0, colores=["#3a2b1d", "#a3221b", "#2f6627", "#7d5400", "#1f47a8", "#7a2f86", "#12616a", "#6b5a45",
                                                                                                                 "#5b4936", "#b8362c", "#3b7a31", "#8f6206", "#2f5bc4", "#8d3f9a", "#1b727c", "#4a3a2a"])
    c = dict(ventana="#f3ead6", ventana2="#e8dcc2", vista="#fcf8ec", vista2="#f4edda", cabeza="#e2cfa9", cabeza2="#ead9b8", boton="#faf4e4", boton2="#eee2c9", texto="#2a1d12", texto2="#5f4c39",
             marco="#5d2b1f", marco2="#6f4436", titulo="#f7e8c8", sobre_boton="#2a1d12", seleccion="#ffdf5e", seleccion2="#eadcae", sobre_seleccion="#2a1d12", globo="#fff0a2", globo2="#f8e07e", sobre_globo="#3a2a08",
             foco="#2b4fb0", activo="#9c1f18", enlace="#1f47a8", visitado="#6a3a98", mal="#a81f16", ojo="#7d5400", bien="#2f6627")

    neutro = ("#fffdf5", "#efe4cb")
    acento = ("#d0483a", "#9c1f16")
    metal = ("#f6e2ac", "#b1853a")
    rojo, ambar = ("#d0483a", "#9c1f16"), ("#e3a53a", "#a96a12")
    filo, borde, marca = "#fffef8", "#8c714c", "#2b4fb0"
    velo, raya, luz, hondo = ("#ffdf5e", 0.38), ("#6b4d2a", 0.34), 0.75, 0.07
    sombra_, fuerza = "#4a3216", 0.55
    radio, radio_lista, radio_tarjeta, radio_dock = 3, 2, 3, 6
    signo_color, signo_opacidad = "#fff1da", 0.95
    sombra_menu = ((3.4, 0.50, 3), (1.2, 0.35, 0.6))
    secciones_apps = {"Toolbar": {"interior.element": "kraft", "interior.x.patternsize": 384, "interior.y.patternsize": 384},
                      "Window": {"interior.element": "ventana-papel", "interior.x.patternsize": 384, "interior.y.patternsize": 384},
                      "TabFrame": {"interior.element": "panel-papel", "interior.x.patternsize": 384, "interior.y.patternsize": 384},
                      "Menu": {"interior.element": "menu-papel", "interior.x.patternsize": 384, "interior.y.patternsize": 384},
                      "ScrollbarSlider": {"frame.top": 15, "frame.bottom": 15, "frame.left": 0, "frame.right": 0, "indicator.size": 0}}
    ajustes_apps = {"slider_width": 4, "scroll_min_extent": 54}

    def __init__(self, salida):
        super().__init__(salida)
        self.fibra = m.papel(384, 4, 0.55)
        self.piel = m.cuero(576, 6.5, 21, grieta=0.75, arruga=0.2)

    # ── Papel, cartulina, cuero y maderas ───────────────────────────────────
    def hoja(self, color, contraste=0.55, renglones=0.0):
        a = m.tinte(m.rgb(color), self.fibra, contraste)
        if renglones:                               # los de un cuaderno, cada 24 puntos
            a[23::24] = a[23::24] * (1 - renglones) + m.rgb("#6f94cf") * renglones
        return m.ocho(a)

    def kraft(self, color, contraste=1.0):
        """Cartulina: más fibra, con motitas y una que otra hebra."""
        d, _ = self.fibra
        motas = np.clip(m.ruido(384, 2.2, 41) - 0.86, 0, 1) * 1.6 + np.clip(m.ruido(384, 9, 42, celda_y=1.5) - 0.88, 0, 1) * 1.1
        grano = m.ruido(384, 1.5, 43) - 0.5
        return m.ocho(m.tinte(m.rgb(color), (d * (1 - 0.22 * motas) + 0.05 * grano, 0), contraste))

    def cuero(self, color, contraste=0.75):
        return cv2.resize(m.ocho(m.tinte(m.rgb(color), self.piel, contraste, 0.25)), (384, 384), interpolation=cv2.INTER_AREA)

    @property
    def panel(self):
        return mezcla(self.c["ventana"], BLANCO, 0.35)

    def superficies(self, h):
        h.mosaico(f"ventana-{self.id}-normal", self.hoja(self.c["ventana"], renglones=0.22), 384)
        h.mosaico(f"panel-{self.id}-normal", self.hoja(self.panel), 384)
        h.mosaico(f"menu-{self.id}-normal", self.hoja(self.c["vista"]), 384)
        h.mosaico("kraft-normal", self.kraft(self.c["cabeza"]), 384)

    material_ = "hoja"

    def superficie(self, h, p, color):
        """La barra es una regla de maple; el dock, una repisa de nogal; lo demás, papel."""
        que = self.material_ if p != "north" else "maple"
        p = p + "-" if p else ""
        if que == "hoja":
            h.mosaico(f"{p}center", self.hoja(self.c["vista"]), 384)
        else:
            claro, oscuro, semilla = {"maple": ("#f2dfb6", "#cfa468", 8), "nogal": ("#8a5a36", "#3c2010", 12)}[que]
            h.mosaico(f"{p}center", m.ocho(m.tabla(claro, oscuro, m.madera(1024, semilla, 2.2, 128, onda=0.5, poro=0.8), 0.85 if que == "maple" else 1.05)), 1024, 128)
        h.pista(f"{p}hint-tile-center")
        h.pista(f"{p}hint-compose-over-border")

    # ── Etiquetas, tinta y marcatextos ──────────────────────────────────────
    def etiqueta(self, tinta, fondo=None, r=None, grueso=1.0, apretada=False, aclara=0.0):
        """Un botón: una etiqueta de papel con su borde de tinta."""
        r = self.radio if r is None else r
        a, b = fondo or self.neutro
        a, b = mezcla(a, BLANCO, aclara), mezcla(b, BLANCO, aclara * 1.4)
        if apretada:
            return [Capa((0, 1, 0, 1), r, tinta), Capa((grueso, 1 + grueso, grueso, 1 + grueso), max(r - grueso, 0), [(0, mezcla(b, SEPIA, 0.10)), (1, mezcla(a, SEPIA, 0.03))]), Capa((grueso, 1 + grueso, grueso, 1 + grueso), max(r - grueso, 0), [("2px", SEPIA, 0.22), ("6px", SEPIA, 0.0)])]
        return [Capa((0, 1, 0, 0), r, (SEPIA, 0.24)), Capa((0, 0, 0, 1), r, tinta), Capa((grueso, grueso, grueso, 1 + grueso), max(r - grueso, 0), [(0, a), (1, b)])]

    def tecla(self, tono, r=None, sube=1, labio=None, apretado=False, aclara=0.0):
        r = self.radio if r is None else r
        if tono is self.neutro:
            return self.etiqueta("#9a7f58", r=r, apretada=apretado, aclara=aclara * 3)
        # Con color: un sello de tinta, con el papel asomándose en los bordes.
        a, b = (mezcla(t, BLANCO, aclara) for t in tono)
        if apretado:
            a, b = mezcla(b, SEPIA, 0.18), mezcla(a, SEPIA, 0.10)
        return [Capa((0, 1, 0, 0), r, (SEPIA, 0.26)), Capa((0, 0, 0, 1), r, mezcla(b, SEPIA, 0.30)), Capa((1, 1, 1, 2), max(r - 1, 0), [(0, a), (1, b)]), Capa((2.5, 2.5, 2.5, 3.5), max(r - 2, 0), ("#fff1da", 0.55), grueso=0.8)]

    def hueco(self, r=2, fondo=None, foco=None):
        """Un renglón para escribir."""
        fondo = fondo or ("#7a5c34", self.hondo)
        capas = [Capa(0, r, ("#a88d64", 0.85) if not foco else foco), Capa(1, max(r - 1, 0), fondo), Capa(1, max(r - 1, 0), [("1px", SEPIA, 0.12), ("4px", SEPIA, 0.0)])]
        capas.append(Capa(0, 0, [("-2px", self.marca, 0.0), ("-1.95px", self.marca, 1.0 if foco else 0.42), (1, self.marca, 1.0 if foco else 0.42)]))
        return capas

    def elegido(self, tono=None, r=None):
        """Pasado con marcatextos: más cargado donde empieza y donde termina la raya."""
        amarillo = self.c["seleccion"] if tono in (None, self.acento) else mezcla(self.c["seleccion"], "#c98f00", 0.16)
        x = lambda *p: {"dir": "x", "p": list(p)}
        return [Capa((0, 1, 0, 1), 2, amarillo), Capa((0, 1, 0, 1), 2, x((0, "#e2a800", 0.55), ("4px", "#e2a800", 0.10), ("-4px", "#e2a800", 0.10), (1, "#e2a800", 0.50))), Capa((0, 1, 0, 1), 2, [("2px", "#e2a800", 0.30), ("4px", "#e2a800", 0.0), ("-4px", "#e2a800", 0.0), ("-1px", "#e2a800", 0.26)])]

    def aro(self, r, orilla=0):
        return [Capa(orilla, r, (self.marca, 0.92), grueso=1.6)]

    def pomo(self, lado=20, estado="normal", eje="horizontal"):
        """Una chinche vista desde arriba."""
        k, i, j = lado / 2, ident("p"), ident("p")
        r = k * 0.80
        a, b = {"focused": ("#ef7466", "#b32a1e"), "pressed": ("#b33226", "#7c150e")}.get(estado, ("#e25a4b", "#9c1f16"))
        if estado == "disabled":
            a, b = "#cdbfa6", "#a08c6c"
        return (f'<radialGradient id="{i}" cx=".38" cy=".30" r=".80"><stop offset="0" stop-color="{mezcla(a, BLANCO, .35)}"/><stop offset=".45" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></radialGradient>'
                f'<radialGradient id="{j}" cx=".40" cy=".32" r=".85"><stop offset="0" stop-color="{mezcla(a, BLANCO, .30)}"/><stop offset=".6" stop-color="{a}"/><stop offset="1" stop-color="{mezcla(b, NEGRO, .25)}"/></radialGradient>'
                f'<ellipse cx="{k + 1.2}" cy="{k + 1.9}" rx="{r}" ry="{r * .94}" fill="{SEPIA}" fill-opacity=".34"/><circle cx="{k}" cy="{k}" r="{r}" fill="{mezcla(b, NEGRO, .35)}"/><circle cx="{k}" cy="{k}" r="{r - .7}" fill="url(#{i})"/>'
                f'<circle cx="{k + .4}" cy="{k + .6}" r="{r * .58}" fill="{NEGRO}" fill-opacity=".20"/><circle cx="{k}" cy="{k}" r="{r * .55}" fill="url(#{j})"/><ellipse cx="{k - r * .20}" cy="{k - r * .26}" rx="{r * .20}" ry="{r * .11}" fill="#fff" fill-opacity=".75" transform="rotate(-28 {k - r * .20} {k - r * .26})"/>')

    LACRES = {"close": ("#d8493a", "#8f170f", 3), "maximize": ("#4a74cf", "#1c3b8a", 5), "restore": ("#4a74cf", "#1c3b8a", 5), "minimize": ("#e0a63c", "#9c640e", 8)}

    def bola(self, tono, s=16, lado=22, apagada=False, apretada=False, signo="", semilla=3):
        """Un sello de lacre, con el hueco que dejó el anillo."""
        k, r, i, j = lado / 2, s / 2, ident("b"), ident("b")
        a, b = tono
        if apagada:
            a, b = mezcla(a, self.c["marco2"], 0.55), mezcla(b, self.c["marco2"], 0.50)
        if apretada:
            a, b = mezcla(a, NEGRO, 0.18), mezcla(b, NEGRO, 0.18)
        borde = gota(k, k, r, semilla)
        return (f'<radialGradient id="{i}" cx=".36" cy=".28" r=".85"><stop offset="0" stop-color="{mezcla(a, BLANCO, .38)}"/><stop offset=".40" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></radialGradient>'
                f'<linearGradient id="{j}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{mezcla(b, NEGRO, .18)}"/><stop offset="1" stop-color="{mezcla(a, b, .35)}"/></linearGradient>'
                f'<path d="{borde}" fill="{NEGRO}" fill-opacity=".45" transform="translate(.4 1.2)"/><path d="{borde}" fill="{mezcla(b, NEGRO, .45)}"/><path d="{gota(k, k, r - .8, semilla)}" fill="url(#{i})"/>'
                f'<circle cx="{k}" cy="{k}" r="{r * .60}" fill="url(#{j})"/><circle cx="{k}" cy="{k + .5}" r="{r * .60}" fill="none" stroke="#fff" stroke-opacity=".30" stroke-width=".7"/><circle cx="{k}" cy="{k - .4}" r="{r * .60}" fill="none" stroke="{NEGRO}" stroke-opacity=".35" stroke-width=".7"/>{signo}')

    def redonda(self, tono, apretada=False):
        if tono is self.neutro:
            i = ident("q")
            a, b = tono if not apretada else (mezcla(tono[1], SEPIA, .10), tono[0])
            return (f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient><circle cx="20" cy="21" r="18.4" fill="{SEPIA}" fill-opacity=".26"/>'
                    f'<circle cx="20" cy="20" r="18.4" fill="#8c714c"/><circle cx="20" cy="20" r="17.3" fill="url(#{i})"/><circle cx="20" cy="20" r="14.6" fill="none" stroke="#8c714c" stroke-opacity=".55" stroke-width=".8"/>')
        return self.bola(tono, 37, 40, apretada=apretada, semilla=11)

    def casilla(self, redondo, marca="", claro=False):
        """Dibujada a mano: un cuadrito o un círculo de tinta, y encima la palomita."""
        fondo = "#fffdf6" if claro else "#fdf9ee"
        if redondo:
            aro = "".join(f'<path d="{pulso([(9 + q * math.cos(t), 9 + q * math.sin(t)) for t in (2 * math.pi * k / 9 for k in range(9))], s, .22, True)}" fill="none" stroke="{SEPIA}" stroke-width="{g}" stroke-opacity="{o}"/>' for q, s, g, o in ((7.0, 4, 1.25, .9), (7.3, 9, .7, .5)))
            return f'<circle cx="9" cy="9" r="7" fill="{fondo}"/>{aro}' + self.palomita(True, "checked" if marca == "lleno" else marca)
        lados = pulso([(2.2, 2.6), (15.6, 2.0), (16.0, 15.4), (2.0, 15.9)], 6, .30, True)
        return f'<rect x="2" y="2" width="14" height="14" rx="1.5" fill="{fondo}"/><path d="{lados}" fill="none" stroke="{SEPIA}" stroke-width="1.35" stroke-linejoin="round"/>' + self.palomita(False, marca)

    def palomita(self, redondo, marca, tinta="#1f47a8", bajo=""):
        if marca == "tristate":
            return f'<path d="{pulso([(4.6, 9.4), (9, 8.8), (13.6, 9.2)], 2, .3)}" fill="none" stroke="{tinta}" stroke-width="2.4" stroke-linecap="round"/>'
        if marca != "checked":
            return ""
        if redondo:
            return f'<path d="{gota(9, 9.1, 3.9, 6, .10)}" fill="{tinta}"/>'
        # Una palomita de plumón, que se sale del cuadro.
        return f'<path d="M4.0 9.2C5.2 10.0 6.4 11.8 7.4 14.0C8.8 9.4 11.8 4.6 16.8 0.8C13.0 5.6 9.8 11.0 8.2 16.4C7.6 16.9 6.8 16.8 6.5 16.1C5.6 13.8 4.4 11.6 3.0 10.2C3.1 9.5 3.5 9.1 4.0 9.2Z" fill="{tinta}"/>'

    # ── Lápiz, regla y tinta ────────────────────────────────────────────────
    def surco(self):
        return [Capa((3, 0, 3, 0), 3, ("#7a5c34", 0.13)), Capa((3, 0, 3, 0), 3, ("#7a5c34", 0.30), grueso=0.8)]

    def lapiz(self, h, nombre, claro=0.0):
        """La barra de desplazamiento es un lápiz: goma y casquillo arriba, punta abajo."""
        q = lambda c: mezcla(c, BLANCO if claro >= 0 else NEGRO, abs(claro))
        x0, w, t = 2, 9, 15
        caras = lambda y, al: "".join(f'<rect x="{x0 + dx}" y="{y}" width="{an}" height="{al}" fill="{q(c)}"/>' for dx, an, c in ((0, 2.6, "#f7c948"), (2.6, 3.8, "#eeb122"), (6.4, 2.6, "#c98a10")))
        lado = lambda y, al: f'<rect x="{x0 - .6}" y="{y}" width=".8" height="{al}" fill="#6b4708"/><rect x="{x0 + w - .2}" y="{y}" width=".8" height="{al}" fill="#6b4708"/>'
        _, y = h.lugar(13, 2 * t + 30)
        tapa = (f'<path d="M{x0 - .6} {y + 7}V{y + 3.4}A3 3 0 0 1 {x0 + 2.4} {y + .4}H{x0 + w - 2.4}A3 3 0 0 1 {x0 + w + .6} {y + 3.4}V{y + 7}Z" fill="#8f4b45"/><path d="M{x0 + .2} {y + 7}V{y + 3.6}A2.4 2.4 0 0 1 {x0 + 2.6} {y + 1.2}H{x0 + w - 2.6}A2.4 2.4 0 0 1 {x0 + w - .2} {y + 3.6}V{y + 7}Z" fill="{q("#ef9a90")}"/><rect x="{x0 + 1.6}" y="{y + 2}" width="1.8" height="4.6" rx=".9" fill="#fff" fill-opacity=".45"/>'
                f'<rect x="{x0 - .6}" y="{y + 6.4}" width="{w + 1.2}" height="6.6" fill="#5f6a63"/>' + "".join(f'<rect x="{x0 + dx}" y="{y + 6.8}" width="{an}" height="5.8" fill="{q(c)}"/>' for dx, an, c in ((0, 2.6, "#dfe8dc"), (2.6, 3.8, "#a9b8aa"), (6.4, 2.6, "#7c8a80")))
                + "".join(f'<rect x="{x0}" y="{y + dy}" width="{w}" height=".7" fill="#4d5751" fill-opacity=".6"/>' for dy in (8.2, 10.6)) + caras(y + 13, 2) + lado(y + 13, 2))
        z = y + t + 30
        punta = (caras(z, 2.6) + lado(z, 2.6) + f'<path d="M{x0 - .6} {z + 2}L{x0 + w / 2 - 1.2} {z + 13.6}A1.4 1.4 0 0 0 {x0 + w / 2 + 1.2} {z + 13.6}L{x0 + w + .6} {z + 2}C{x0 + w - .6} {z + 4} {x0 + 6.6} {z + 4} {x0 + 6.2} {z + 2.2}C{x0 + 5} {z + 4.2} {x0 + 3.6} {z + 4.2} {x0 + 2.8} {z + 2.2}C{x0 + 2.2} {z + 4} {x0 + .4} {z + 4} {x0 - .6} {z + 2}Z" fill="{q("#e9c795")}" stroke="#6b4708" stroke-width=".7"/>'
                 f'<path d="M{x0 + w / 2 - 2.0} {z + 10}L{x0 + w / 2 - 1.0} {z + 13.2}A1.2 1.2 0 0 0 {x0 + w / 2 + 1.0} {z + 13.2}L{x0 + w / 2 + 2.0} {z + 10}Z" fill="#2d2a28"/>')
        h.pieza(f"{nombre}-top", 0, y, 13, t, tapa)
        h.pieza(nombre, 0, y + t, 13, 30, caras(y + t, 30) + lado(y + t, 30) + f'<rect x="{x0 + 1}" y="{y + t}" width=".9" height="30" fill="#fff" fill-opacity=".5"/>')
        h.pieza(f"{nombre}-bottom", 0, z, 13, t, punta)

    def lleno(self, tono):
        """Tinta azul que va llenando el renglón."""
        return [Capa((1, 1, 1, 1), 1, [(0, "#4a72d0"), (0.5, "#2f55b4"), (1, "#27479a")]), Capa((1, 1, 1, 1), 1, {"dir": "x", "p": [(0, "#16306f", 0.0), ("-6px", "#16306f", 0.0), (1, "#16306f", 0.55)]})]

    def capas_globo(self, s, r):
        """Una nota adhesiva."""
        a, b = self.c["globo"], self.c["globo2"]
        return [Capa(s, 1, mezcla(b, "#a8860c", 0.45)), Capa(s + 0.8, 0.6, [(0, mezcla(b, "#e8c64a", 0.35)), (0.22, a), (1, b)])]

    # ── La regla, la repisa y las estampillas ───────────────────────────────
    def barra_arriba(self, h):
        """Una regla de maple con sus marcas: cada diez, una larga."""
        marcas = lambda x, y, w, al: "".join(f'<rect x="{x + 5 + 10 * k - .5}" y="{y + al - (6.2 if k == 9 else 4.8 if k == 4 else 3.2)}" width="1" height="{6.2 if k == 9 else 4.8 if k == 4 else 3.2}" fill="{SEPIA}" fill-opacity=".72"/>' for k in range(10))
        pinta = lambda lado, x, y, w, al: marcas(x, y - 1, w, al) if lado == "bottom" else ""
        orilla = [Capa(0, 0, [("-2.2px", SEPIA, 0.0), ("-1.1px", SEPIA, 0.12), ("-1px", SEPIA, 0.85)])]
        h.marco("north", orilla, 120, 60, 10, centro=None, extra=pinta)
        self.superficie(h, "north", "")
        h.marco("mask-north", [Capa(0, 0, NEGRO)], 60, 60, 10)

    def orilla(self, r, arriba=0.34):
        """El canto de una tarjeta de papel."""
        return [Capa(0, r, ("#7a5f3a", 0.75), grueso=1), Capa(1, max(r - 1, 0), (BLANCO, 0.75), grueso=1), Capa(1, max(r - 1, 0), [("-14px", "#7a5c34", 0.0), ("-1px", "#7a5c34", 0.14)], "abajo")]

    @staticmethod
    def estampilla(o, paso, papel, tinta, punto):
        """Una estampilla de correo perforada, cortada en sus nueve piezas: los agujeros de cada pieza
        siguen a los de la pieza de al lado. `paso`: de un agujero al otro."""
        l, a, r, b = o
        q, dentro = paso * 0.31, paso * 0.80

        def centros(de, hasta, orilla):
            """Dónde van los agujeros de un lado: en las esquinas se cuentan desde la punta."""
            if orilla:
                return [de + paso * k for k in (1, 2)] if orilla > 0 else [hasta - paso * k for k in (2, 1)]
            n_ = round((hasta - de) / paso)
            return [de + (hasta - de) * (k + 0.5) / n_ for k in range(n_)]

        def pinta(lado, x, y, w, hh):
            izq, der, arr, aba = "left" in lado, "right" in lado, lado.startswith("top"), lado.startswith("bottom")
            X0, X1, Y0, Y1 = x + (l if izq else 0), x + w - (r if der else 0), y + (a if arr else 0), y + hh - (b if aba else 0)
            ox, oy = 1 if izq else -1 if der else 0, 1 if arr else -1 if aba else 0

            def contorno(cae=0.0):
                """El papel con sus agujeros; `cae`: cuánto baja la sombra (los lados que se juntan con otra pieza no se mueven)."""
                y0, y1 = Y0 + (cae if arr else 0), Y1 + (cae if aba else 0)
                d = f"M{X0:.2f} {y0:.2f}"
                d += "".join(f"H{c - q:.2f}A{q:.2f} {q:.2f} 0 0 0 {c + q:.2f} {y0:.2f}" for c in centros(X0, X1, ox)) if arr else ""
                d += f"H{X1:.2f}" + ("".join(f"V{c + cae - q:.2f}A{q:.2f} {q:.2f} 0 0 0 {X1:.2f} {c + cae + q:.2f}" for c in centros(Y0, Y1, oy)) if der else "")
                d += f"V{y1:.2f}" + ("".join(f"H{c + q:.2f}A{q:.2f} {q:.2f} 0 0 0 {c - q:.2f} {y1:.2f}" for c in reversed(centros(X0, X1, ox))) if aba else "")
                return d + f"H{X0:.2f}" + ("".join(f"V{c + cae + q:.2f}A{q:.2f} {q:.2f} 0 0 0 {X0:.2f} {c + cae - q:.2f}" for c in reversed(centros(Y0, Y1, oy))) if izq else "") + "Z"
            # El marquito de tinta, por dentro de los agujeros.
            g = paso * .25
            xi, xf, yi, yf = X0 + dentro - g / 2 if izq else X0, X1 - dentro + g / 2 if der else X1, Y0 + dentro - g / 2 if arr else Y0, Y1 - dentro + g / 2 if aba else Y1
            raya = lambda x_, y_, an, al: f'<rect x="{x_:.2f}" y="{y_:.2f}" width="{an:.2f}" height="{al:.2f}" fill="{tinta}" fill-opacity=".85"/>'
            marco = (raya(xi, yi, xf - xi, g) if arr else "") + (raya(xi, yf - g, xf - xi, g) if aba else "")
            sin = (g if arr else 0, g if aba else 0)      # las esquinas no se pintan dos veces
            marco += (raya(xi, yi + sin[0], g, yf - yi - sum(sin)) if izq else "") + (raya(xf - g, yi + sin[0], g, yf - yi - sum(sin)) if der else "")
            sombra = f'<path d="{contorno(paso * .18)}" fill="{NEGRO}" fill-opacity=".42"/>' if lado != "center" else ""
            return sombra + f'<path d="{contorno()}" fill="{papel}"/>' + marco + punto(lado, x, y, w, hh)
        return pinta

    def fichas(self, h):
        """Cada ícono de la repisa va en su estampilla. La de la app que se usa, en tinta roja."""
        azul, rojo_, ocre = "#5b7da6", "#b32a1e", "#a96a12"
        for sitio, o, m_, sube, lados in (("", (6, 8, 6, 10), (17, 19, 17, 21), 4.9, 1), ("north-", (2, 3, 2, 5), (9, 10, 9, 12), 2.4, 3)):
            paso = (m_[0] - o[0]) / 2.5
            ancho, alto = m_[0] + m_[2] + 6 * paso, m_[1] + m_[3] + 6 * paso
            for p, papel, tinta, largo, fuerza in (("", "#f8f1de", azul, 0, 0), ("launcher-hover", "#ffffff", azul, 0, 0), ("normal", "#f8f1de", azul, 5, .95), ("hover", "#ffffff", azul, 5, 1), ("minimized", "#efe5cc", azul, 5, .45),
                                                   ("focus", "#fff6e0", rojo_, 18, 1), ("focus-hover", "#ffffff", rojo_, 18, 1), ("attention", "#ffeeb0", ocre, 5, 1)):
                h.marco((sitio + p).rstrip("-"), [], ancho, alto, m_, extra=self.estampilla(o, paso, papel, tinta, self.punto_abierta(largo, fuerza, sube)))
            h.marco(f"{sitio}progress", mete([Capa((4, 4, 4, 4), 1, ("#4a72d0", 0.40))], o), 60, 60, m_)
            for p in ("normal", ""):
                h.margenes((sitio + p).rstrip("-"), lados, o[1] + (4 if sitio else 5) - (3 if sitio else 0), lados, o[3] + (2 if sitio else 6))
        h.pista("hint-stretch-borders")
        for lado in ("top", "bottom", "left", "right"):
            h.suelta(f"group-expander-{lado}", 8, 8, f'<circle cx="4" cy="4" r="3.4" fill="{rojo_}"/><path d="M2.2 4H5.8M4 2.2V5.8" stroke="#fff6e0" stroke-width="1.1"/>')

    def punto_abierta(self, ancho, fuerza, sube):
        """Una tachuela de latón en la repisa: la app está abierta. La que se usa, un listón rojo."""
        def pinta(lado, x, y, w, hh):
            if lado != "bottom" or not ancho:
                return ""
            cx, cy, k = x + w / 2, y + hh - sube, min(1, sube / 3.8)      # en la barra de arriba, más chica
            if ancho > 10:
                q, m_ = 2.6 * k, min(9, w / 2)
                liston = lambda dy: f"M{cx - m_} {cy - q + dy}H{cx + m_}L{cx + m_ - 2.4} {cy + dy}L{cx + m_} {cy + q + dy}H{cx - m_}L{cx - m_ + 2.4} {cy + dy}Z"
                return f'<path d="{liston(.8 * k)}" fill="{SEPIA}" fill-opacity=".45"/><path d="{liston(0)}" fill="#c8362a"/><rect x="{cx - m_ + 2.4}" y="{cy - q + .6}" width="{2 * m_ - 4.8}" height="{.9 * k}" fill="#ff9a86" fill-opacity=".75"/>'
            i = ident("n")
            return (f'<radialGradient id="{i}" cx=".36" cy=".30" r=".85"><stop offset="0" stop-color="#fff3c8"/><stop offset=".5" stop-color="#d9ac52"/><stop offset="1" stop-color="#7a5414"/></radialGradient><circle cx="{cx + .4 * k}" cy="{cy + .8 * k}" r="{2.9 * k}" fill="{NEGRO}" fill-opacity=".45"/>'
                    f'<circle cx="{cx}" cy="{cy}" r="{2.7 * k}" fill="url(#{i})" fill-opacity="{1 if fuerza > .5 else .55}"/>')
        return pinta

    def esquineros(self, g, lado=17):
        """Las esquinas de cartulina negra de los álbumes, que sostienen la hoja."""
        def pon(cual, x, y, w, hh):
            if cual not in ("topleft", "topright", "bottomleft", "bottomright"):
                return ""
            sx, sy = (1 if "left" in cual else -1), (1 if "top" in cual else -1)
            ox, oy = x if sx > 0 else x + w, y if sy > 0 else y + hh
            i = ident("e")
            p = lambda a, b: f"{ox + sx * a:.2f} {oy + sy * b:.2f}"
            return (f'<linearGradient id="{i}" x1="{0 if sx > 0 else 1}" y1="{0 if sy > 0 else 1}" x2="{1 if sx > 0 else 0}" y2="{1 if sy > 0 else 0}"><stop offset="0" stop-color="#54392a"/><stop offset=".5" stop-color="#3a251a"/><stop offset="1" stop-color="#4a3022"/></linearGradient>'
                    f'<path d="M{p(0, 0)}L{p(lado + 1.6, 0)}L{p(0, lado + 1.6)}Z" fill="{SEPIA}" fill-opacity=".28"/><path d="M{p(0, 0)}L{p(lado, 0)}L{p(0, lado)}Z" fill="url(#{i})"/>'
                    f'<path d="M{p(lado - 1.6, .8)}L{p(.8, lado - 1.6)}" stroke="{ORO[0]}" stroke-opacity=".75" stroke-width=".9" fill="none"/><path d="M{p(.6, .6)}H{ox + sx * (lado - 2):.2f}" stroke="#fff" stroke-opacity="{.22 if sy > 0 else 0}" stroke-width="1"/>')
        return pon

    def pieza_apps(self, h, que):
        if que == "boton":
            for e, k in {"normal": self.tecla(self.neutro), "focused": self.tecla(self.neutro, aclara=0.3), "pressed": self.tecla(self.neutro, apretado=True), "toggled": self.etiqueta("#2b4fb0", ("#e4ebfa", "#cfdcf4"), grueso=1.4)}.items():
                h.marco(f"button-{e}", k, 48, 34, (9, 7, 9, 8), centro="")
            h.marco("button-focus", self.aro(self.radio, (0, 0, 0, 1)), 48, 34, (9, 7, 9, 8), centro="")
            # El principal: el mismo papel, con doble marco de tinta roja, como un sello.
            h.marco("button-default", [*self.etiqueta("#b32a1e", ("#fff8ee", "#fbe6d8"), grueso=1.5), Capa((3.4, 3.4, 3.4, 4.4), 1, ("#b32a1e", 0.75), grueso=0.9)], 48, 34, (9, 7, 9, 8), centro="")
            h.pieza("button-default-indicator", *h.lugar(1, 1), 1, 1)
        elif que == "herramienta":
            h.marco("tbutton-normal", self.tecla(self.neutro), 40, 28, 6, centro="")
            h.marco("tbutton-focused", [Capa(0, 3, ("#fffdf4", 0.70)), Capa(0, 3, ("#8c714c", 0.55), grueso=1)], 40, 28, 6, centro="")
            h.marco("tbutton-pressed", [Capa(0, 3, ("#7a5c34", 0.26)), Capa(0, 3, ("#6b4d2a", 0.60), grueso=1)], 40, 28, 6, centro="")
            h.marco("tbutton-toggled", self.etiqueta("#2b4fb0", ("#e4ebfa", "#cfdcf4"), grueso=1.3), 40, 28, 6, centro="")
            h.marco("tbutton-focus", self.aro(3), 40, 28, 6, centro="")
        elif que == "riel":
            h.marco("groove-normal", self.surco(), 13, 40, 6, centro="")
            for e, claro in (("normal", 0.0), ("focused", 0.16), ("pressed", -0.10)):
                self.lapiz(h, f"scrollbarslider-{e}", claro)
        elif que == "deslizador":
            h.marco("slider-normal", [Capa((1, 0, 1, 0), 1, (SEPIA, 0.70))], 4, 40, 1.5, centro="")
            h.marco("slider-toggled", [Capa(0, 1.5, "#2f55b4")], 4, 40, 1.5, centro="")
            h.suelta("slider-tick-normal", 6, 1, f'<rect width="6" height="1" fill="{SEPIA}" fill-opacity=".65"/>')
            for e in ("normal", "focused", "pressed", "disabled"):
                h.suelta(f"slidercursor-{e}", 20, 20, self.pomo(20, e))
        elif que == "avance":
            h.marco("progress-normal", [Capa(0, 2, ("#8c714c", 0.85)), Capa(1, 1, "#fdf9ee"), Capa(1, 1, [("1px", SEPIA, 0.14), ("4px", SEPIA, 0.0)])], 40, 14, 4, centro="")
            for e in ("normal", "focused", "disabled"):
                h.marco(f"progress-pattern-{e}", self.lleno(None) if e != "disabled" else [Capa(1, 1, "#b9a98c")], 40, 14, 4, centro="")
        else:
            super().pieza_apps(h, que)

    def pestanas(self, h):
        """Separadores de carpeta: la abierta es la misma hoja; las demás, cartulina."""
        r, r1, k = (5, 5, 0, 0), (4, 4, 0, 0), ("#7a5f3a", 0.80)
        cartulina = self.c["cabeza"]
        for e in ("normal", "focused", "pressed", "toggled"):
            if e == "toggled":
                capas = [Capa((0, 1, 0, 0), r, k), Capa((1, 2, 1, 0), r1, self.panel), Capa((1, 2, 1, 0), r1, [("3px", BLANCO, 0.9), ("4px", BLANCO, 0.0)])]
            else:
                tono = {"normal": cartulina, "focused": mezcla(cartulina, BLANCO, 0.35), "pressed": mezcla(cartulina, SEPIA, 0.10)}[e]
                capas = [Capa((0, 3, 0, 1), r, k), Capa((1, 4, 1, 1), r1, tono), Capa((1, 4, 1, 1), r1, [("4px", BLANCO, 0.45), ("5px", BLANCO, 0.0), (0.7, "#7a5c34", 0.0), (1, "#7a5c34", 0.22)]), Capa(0, 0, [("-1.02px", k[0], 0.0), ("-1px", *k)])]
            h.marco(f"tab-{e}", capas, 50, 34, (8, 9, 8, 5), centro="")
        h.marco("tab-focus", self.aro((3, 3, 2, 2), (3, 5, 3, 3)), 50, 34, (8, 9, 8, 5), centro="")
        h.marco("tabframe-normal", [Capa((0, 1, 0, 0), (0, 2, 2, 2), ("#7a5c34", 0.20)), Capa((0, 0, 0, 1), (0, 2, 2, 2), k), Capa((1, 1, 1, 2), (0, 1, 1, 1), self.panel)], 40, 40, 5, centro="")

    def pieza_plasma(self, h, que):
        self.material_ = "nogal" if que == "barra" else "hoja"
        if que == "tarjeta_widget":
            g = 24
            h.marco("", self.orilla(3), 2 * g + 40, 2 * g + 40, g, centro=None, extra=self.esquineros(g))
            h.mosaico("center", self.hoja(self.c["vista"], renglones=0.16), 384)
            h.pista("hint-tile-center")
            h.pista("hint-compose-over-border")
            h.marco("mask", [Capa(0, 3, NEGRO)], 2 * g + 40, 2 * g + 40, g)
            h.margenes("", 13, 13, 13, 13)
            self.sombra_kwin(h, 3, 38, ((12, 0.42, 10), (3, 0.34, 3)))
            return None
        if que == "cabeceras":
            # La raya roja del margen, abajo de cada encabezado.
            h.marco("header", [Capa(0, 0, [("-3px", "#c0392b", 0.0), ("-2.95px", "#c0392b", 0.62), ("-2px", "#c0392b", 0.62), ("-1.95px", "#c0392b", 0.0), ("-1px", "#c0392b", 0.30), (1, "#c0392b", 0.30)], "abajo")], 40, 40, (6, 6, 6, 8))
            h.marco("footer", [Capa(0, 0, [("0px", "#6f94cf", 0.60), ("1px", "#6f94cf", 0.60), ("1.05px", "#6f94cf", 0.0)], "arriba")], 40, 40, (6, 8, 6, 6))
            h.margenes("", 6, 6, 6, 6)
            h.pista("hint-stretch-borders")
            return None
        return super().pieza_plasma(h, que)

    def placa(self, h):
        """La de los medidores: cuero con filete dorado, como la tapa de un libro."""
        g, r = 24, 5
        h.marco("", [Capa(0, r, "#1f0c07", grueso=1), Capa(1, r - 1, [("1px", "#ffd9b8", 0.45), ("2px", "#ffd9b8", 0.12), ("12px", "#ffd9b8", 0.0)], "arriba"), Capa(1, r - 1, [("-10px", NEGRO, 0.0), ("-1px", NEGRO, 0.40)], "abajo"),
                     Capa((6, 6.8, 6, 5.2), 2, (NEGRO, 0.45), grueso=1.4), Capa(6, 2, (ORO[0], 0.92), grueso=1.3), Capa(8.6, 1, (ORO[1], 0.80), grueso=0.7)], 2 * g + 40, 2 * g + 40, g, centro=None)
        h.mosaico("center", self.cuero(self.c["marco"]), 384)
        h.pista("hint-tile-center")
        h.pista("hint-compose-over-border")
        h.marco("mask", [Capa(0, r, NEGRO)], 2 * g + 40, 2 * g + 40, g)
        h.margenes("", 14, 14, 14, 14)
        self.sombra_kwin(h, r, 38, ((12, 0.46, 10), (3, 0.34, 3)))

    def interruptor(self, h):
        """Una cinta que tapa o destapa el sí."""
        riel = lambda tono, tinta: [Capa(0, 11, tinta), Capa(1.2, 10, tono), Capa(1.2, 10, [("2px", SEPIA, 0.16), ("7px", SEPIA, 0.0)])]
        h.marco("inactive", riel("#efe3c8", ("#8c714c", 0.95)), 44, 30, 11)
        h.marco("active", riel([(0, "#2f55b4"), (1, "#4a72d0")], "#1c3b8a"), 44, 30, 11)
        for nombre, e in (("handle", "normal"), ("handle-hover", "focused"), ("handle-pressed", "pressed")):
            h.suelta(nombre, 22, 22, self.pomo(22, e))
        h.suelta("handle-focus", 26, 26, f'<circle cx="13" cy="13" r="11.6" fill="none" stroke="{self.marca}" stroke-width="1.7"/>')
        h.suelta("handle-shadow", 22, 22, "")
        h.pista("hint-bar-size", 46, 22)
        h.pista("hint-stretch-borders")

    def carrete(self):
        """Lo que gira mientras algo carga: un reloj de arena de tinta."""
        return (f'<g stroke="{SEPIA}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="{pulso([(12, 6), (24, 5.4), (36, 6)], 3, .5)}"/><path d="{pulso([(12, 42), (24, 42.6), (36, 42)], 4, .5)}"/>'
                f'<path d="M14.6 7C14.6 16 21.4 19.6 22.6 24C21.4 28.4 14.6 32 14.6 41"/><path d="M33.4 7C33.4 16 26.6 19.6 25.4 24C26.6 28.4 33.4 32 33.4 41"/></g><path d="M17.6 14.6H30.4C28.6 18.6 25 20.4 24 23C23 20.4 19.4 18.6 17.6 14.6Z" fill="#2f55b4"/><path d="M16.8 40.4C17.4 35.4 22 33.6 24 30C26 33.6 30.6 35.4 31.2 40.4Z" fill="#2f55b4"/><path d="M24 23V31" stroke="#2f55b4" stroke-width="1.3"/>')

    def papel_terminal(self):
        return self.hoja(self.terminal_["fondo"], 0.5)

    # ── Marcos de ventana ───────────────────────────────────────────────────
    marco_ = dict(lados=6, abajo=7, titulo=38, sombra=(44, 28, 44, 58), radio=7, boton=22, entre=5, orilla=11, titulo_max=34)

    def marco_ventana(self, h, nombre, activa):
        """Las pastas de un cuaderno: cuero y, en la barra del título, un doble filete dorado."""
        k = self.marco_
        (l, a, r, b), L, B, T, R = k["sombra"], k["lados"], k["abajo"], k["titulo"], k["radio"]
        cae = [(15, 0.46, 14), (5, 0.30, 4), (1.2, 0.28, 1)] if activa else [(12, 0.30, 10), (4, 0.20, 3), (1.2, 0.20, 1)]
        margen, dentro, p = self.margen_ventana(), (l + L, a + T, r + L, b + B), (l, a, r, b)
        mas = lambda q: tuple(v + q for v in p)
        op = 1 if activa else 0.55
        capas = [Capa(p, R, "#1f0c07", grueso=1), Capa(mas(1), R - 1, [(f"{a + 1}px", "#ffd9b8", 0.42 * op), (f"{a + 2}px", "#ffd9b8", 0.14 * op), (f"{a + 18}px", "#ffd9b8", 0.0)], "arriba"),
                 Capa(mas(1), R - 1, [(f"-{b + 7}px", NEGRO, 0.0), (f"-{b + 1}px", NEGRO, 0.38)], "abajo"), Capa(tuple(v - 1 for v in dentro), 0, ("#1f0c07", 0.80), grueso=1)]
        cae_en = self.sombra_ventana(h, cae)

        def filete(q, radio, color, opaco, g, dy=0.0):
            """El doble filete del título, que solo cabe en las piezas de arriba. Va relleno, entre dos
            contornos: un trazo se asomaría por la orilla y dejaría rendijas."""
            def pinta(lado, x, y, w, hh):
                if not lado.startswith("top"):
                    return ""
                y0, y1 = y + a + q + dy, y + a + T - q - 1 + dy
                if lado == "top":
                    return "".join(f'<rect x="{x}" y="{v - g / 2:.2f}" width="{w}" height="{g}" fill="{color}" fill-opacity="{opaco}"/>' for v in (y0, y1))
                s = 1 if lado == "topleft" else -1
                x0, fin = (x + l + q, x + w) if s > 0 else (x + w - r - q, x)
                vuelta = lambda e: (y0 - e, x0 - s * e, y1 + e, radio + e)
                (t0, i0, b0, r0), (t1, i1, b1, r1) = vuelta(g / 2), vuelta(-g / 2)
                d = (f"M{fin} {t0:.2f}H{i0 + s * r0:.2f}Q{i0:.2f} {t0:.2f} {i0:.2f} {t0 + r0:.2f}V{b0 - r0:.2f}Q{i0:.2f} {b0:.2f} {i0 + s * r0:.2f} {b0:.2f}H{fin}"
                     f"V{b1:.2f}H{i1 + s * r1:.2f}Q{i1:.2f} {b1:.2f} {i1:.2f} {b1 - r1:.2f}V{t1 + r1:.2f}Q{i1:.2f} {t1:.2f} {i1 + s * r1:.2f} {t1:.2f}H{fin}Z")
                return f'<path d="{d}" fill="{color}" fill-opacity="{opaco}"/>'
            return pinta
        dorados = (filete(5, 3, NEGRO, 0.42, 1.4, 0.9), filete(5, 3, ORO[0], 0.92 * op, 1.2), filete(7.6, 2, ORO[1], 0.80 * op, 0.7))
        h.marco(nombre, capas, 2 * margen[0] + 60, margen[1] + margen[3] + 60, margen, centro=None, extra=lambda *q: cae_en(*q) + "".join(d(*q) for d in dorados))
        piel = self.cuero(self.c["marco"] if activa else self.c["marco2"], 0.80 if activa else 0.55)
        for q in (nombre, nombre.replace("decoration", "decoration-maximized")):
            h.mosaico(f"{q}-center", piel, 384)
            h.pista(f"{q}-hint-tile-center")
        h.pista(f"{nombre}-hint-compose-over-border")
        h.marco(f"mask-{nombre}", [Capa(p, R, NEGRO)], margen[0] + margen[2] + 40, margen[1] + margen[3] + 40, margen)

    def boton_ventana(self, que, estado, activa, lado):
        a, b, semilla = self.LACRES.get(que, ("#a08c6c", "#5f4c39", 7))
        return self.bola((a, b), 17, lado, apagada=estado == "deactivated" or not activa and estado == "inactive", apretada=estado == "pressed", semilla=semilla,
                         signo=self.signo(que) if estado in ("hover", "pressed") else "")
