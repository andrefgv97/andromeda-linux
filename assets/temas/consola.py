"""Consola luminosa: vidrio negro con malla de panal, anillos de neón y botones grandes.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math

import materiales as m
import numpy as np
from pieles import ident, mezcla
from vidrio import BLANCO, NEGRO, Capa, Vidrio, corona, suma

LIMA, MENTA = "#a3e635", "#4ade80"
NOCHE = "#030803"
TINTA = "#0a1a04"                       # lo escrito sobre la luz


def panal(n, celda):
    """Qué tan cerca está cada punto de la orilla de su celda (0 a 1), en un panal que se repite."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) + 0.5
    ex, ey = n / round(n / celda), n / (2 * round(n / (celda * math.sqrt(3) / 2) / 2))
    mejor = np.full((n, n, 2), 1e9, np.float32)
    f0 = np.floor(y / ey).astype(int)
    for df in (-1, 0, 1, 2):
        f = f0 + df
        cx0 = np.floor(x / ex - 0.5 * (f % 2)).astype(int)
        for dc in (0, 1):
            cx = (cx0 + dc + 0.5 * (f % 2) + 0.0) * ex
            d = np.hypot(x - cx, (y - f * ey) * (math.sqrt(3) / 2 * ex) / ey)
            peor = d > mejor[..., 0]
            mejor[..., 1] = np.where(peor, np.minimum(mejor[..., 1], d), mejor[..., 0])
            mejor[..., 0] = np.where(peor, mejor[..., 0], d)
    return np.clip(1 - (mejor[..., 1] - mejor[..., 0]) / (ex * 0.16), 0, 1)


class Consola(Vidrio):
    id, clave = "consola", "Consola"
    corto = {"es": "consola", "en": "console"}
    nombre = {"es": "Consola luminosa", "en": "Glowing Console"}
    descripcion = {"es": "Vidrio negro, anillos de neón y botones grandes", "en": "Black glass, neon rings and big buttons"}
    letras = {"texto": "Red Hat Text", "titulos": "Chakra Petch", "ventana": "Chakra Petch"}
    borde_ventana = "Large"
    iconos = "Andromeda-Consola"
    fondo_vivo = ("org.andromeda.capas", {"Material": "consola"})
    fondo_fijo = "AndromedaConsola"
    sonidos = "andromeda-consola"
    alto_dock = 72
    terminal_ = dict(fondo="#040a05", texto="#d4ffb0", margen=14, opacidad=0.86, colores=["#14240f", "#ff8095", "#a3e635", "#facc15", "#6fc4ff", "#c4a7ff", "#4ade80", "#d9f5c8",
                                                                                        "#5d8052", "#ffa9b8", "#c6f56a", "#ffe066", "#a4dcff", "#dcc9ff", "#86efac", "#f4ffec"])
    c = dict(ventana="#0c170c", ventana2="#0f1e10", vista="#081008", vista2="#0e1a0e", cabeza="#13260f", cabeza2="#0f1d0e", boton="#15280f", boton2="#1a3113", texto="#ebffe0", texto2="#a8cc9c", titulo="#e2ffc9",
             sobre_boton="#ebffe0", seleccion=LIMA, seleccion2="#3c5a1b", sobre_seleccion=TINTA, globo="#0f1e0e", globo2="#0b160b", sobre_globo="#ebffe0",
             foco=LIMA, activo="#c6f56a", enlace="#7fe8a8", visitado="#c4b5fd", mal="#ff8095", ojo="#facc15", bien=MENTA,
             activo_osc="#3a5a08", enlace_osc="#0d5c34", visitado_osc="#4b2f91", mal_osc="#8f1028", ojo_osc="#5c4600", bien_osc="#14532d")

    neutro = ("#1d3515", "#0a1409")
    acento = (LIMA, "#5fae14")
    metal = ("#d9ff9a", "#6aa31c")
    rojo, ambar = ("#fb7185", "#9f1239"), ("#facc15", "#a16207")
    filo, borde, borde_op, marca = "#d9ffb0", LIMA, 0.72, LIMA
    velo, raya, luz, hondo = (LIMA, 0.14), (LIMA, 0.26), 0.0, 0.45
    canto, canto_bajo, fondo_canto = ("#eaffd0", 0.20), 0.05, (LIMA, 0.10)
    radio, radio_lista, radio_tarjeta, radio_dock = 11, 6, 20, 15
    margen_boton = margen_tecla = (13, 11, 13, 11)
    opaco, opaco_menu, opaco_barra, opaco_dock, opaco_tarjeta, opaco_widget = 0.90, 0.95, 0.78, 0.66, 0.93, 0.70
    signo_color, signo_opacidad = TINTA, 0.92
    resplandor = (LIMA, ((9, 0.34, 0), (2.4, 0.30, 0)))
    sombra_menu = ((3.4, 0.55, 2), (1.2, 0.40, 0))
    secciones_apps = {"Window": {"interior.element": "ventana-consola", "interior.x.patternsize": 168, "interior.y.patternsize": 168},
                      "TabFrame": {"interior.element": "panel-consola", "interior.x.patternsize": 168, "interior.y.patternsize": 168},
                      "Menu": {"interior.element": "menu-consola", "interior.x.patternsize": 168, "interior.y.patternsize": 168},
                      "PanelButtonCommand": {"frame.top": 11, "frame.bottom": 11, "frame.left": 13, "frame.right": 13, "text.margin.top": 0, "text.margin.bottom": 0, "text.margin.left": 4, "text.margin.right": 4},
                      "ComboBox": {"text.margin.left": 1, "text.margin.right": 1},
                      "LineEdit": {"frame.top": 9, "frame.bottom": 9, "frame.left": 11, "frame.right": 11, "text.margin.top": 1, "text.margin.bottom": 1},
                      "ProgressbarContents": {"frame": False, "interior.x.patternsize": 9}}
    ajustes_apps = Vidrio.ajustes_apps | {"check_size": 20, "slider_width": 4, "slider_handle_width": 24, "slider_handle_length": 24, "tickless_slider_handle_size": 24, "layout_spacing": 8, "menu_blur_radius": 10}

    lado_ = 168

    def __init__(self, salida):
        super().__init__(salida)
        self.red = panal(self.lado_, 14)

    def vidrio(self, color, opaco, fuerza=1.0):
        """Vidrio negro con una malla de panal que apenas agarra luz."""
        q = np.round(self.red * 5) / 5
        c = m.rgb(color) * (1 - .085 * q[..., None]) + m.rgb(LIMA) * (.085 * q[..., None]) * fuerza
        a = np.clip(opaco + .05 * q * fuerza, 0, 1)
        return m.ocho(np.dstack([c, a]))

    # ── Luces ───────────────────────────────────────────────────────────────
    @staticmethod
    def neon(orilla, r, op=1.0, color=LIMA, g=1.6):
        """Un tubo de neón: el resplandor hacia adentro y el hilo, casi blanco al centro."""
        return [corona(orilla, r, g + 5, (color, .07 * op)), corona(orilla, r, g + 2.4, (color, .15 * op)), corona(orilla, r, g, (color, .95 * op)), corona(suma(orilla, g * .3), max(r - g * .3, 0), g * .4, ("#f4ffe0", .60 * op))]

    def tecla(self, tono, r=None, sube=0, labio=None, apretado=False, aclara=0.0):
        r = self.radio if r is None else r
        if tono is self.neutro:
            a, b = (mezcla(t, LIMA, aclara) for t in tono)
            if apretado:
                return [Capa(0, r, [(0, "#24470f"), (1, "#335f14")]), *self.neon(0, r, 1.0)]
            return [Capa(0, r, [(0, a), (1, b)]), Capa(1, r - 1, [("1px", BLANCO, 0.16), ("8px", BLANCO, 0.0)]), *self.neon(0, r, .46 + aclara * 3)]
        if self.que_ == "teclas" or tono is not self.acento:
            # Encendido de lleno: lo escrito encima va en tinta oscura.
            a, b = (mezcla(t, NEGRO if apretado else BLANCO, .16 if apretado else aclara) for t in tono)
            return [Capa(0, r, [(0, mezcla(a, BLANCO, .30)), (.45, a), (1, mezcla(a, b, .55))]), corona(0, r, 1.4, (mezcla(a, BLANCO, .6), .95)), Capa(2, r - 2, [("2px", BLANCO, .55), ("7px", BLANCO, 0.0)])]
        # En las apps el botón principal lleva la letra clara: se enciende el tubo, no el fondo.
        return [Capa(0, r, [(0, "#2a5212"), (1, "#17330a")]), Capa(1, r - 1, [("-12px", LIMA, 0.0), ("-1px", LIMA, .34)]), *self.neon(0, r, 1.0, g=2.0)]

    def hueco(self, r=7, fondo=None, foco=None):
        fondo = fondo or (NOCHE, self.hondo)
        capas = [Capa(0, r, fondo), Capa(0, r, [("0px", NEGRO, .45), ("5px", NEGRO, 0.0)])]
        return [*capas, *self.neon(0, r, 1.0)] if foco else [*capas, corona(0, r, 1, (LIMA, .30))]

    def elegido(self, tono=None, r=None):
        r = self.radio_lista if r is None else r
        a, b = tono or self.acento
        return [Capa(0, r, [(0, mezcla(a, BLANCO, .28)), (.5, a), (1, mezcla(a, b, .55))]), corona(0, r, 1, (mezcla(a, BLANCO, .6), .8))]

    def aro(self, r, orilla=0):
        return [corona(orilla, r, 2, ("#f4ffe0", 0.95))]

    @staticmethod
    def anillo(k, r, color=LIMA, centro=1.0, lleno=False, op=1.0, g=2.0):
        """Un anillo de neón de radio r alrededor de (k, k)."""
        i = ident("a")
        d = f'<g opacity="{op}"><radialGradient id="{i}" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{color}" stop-opacity="{.95 if lleno else .30 * centro}"/><stop offset="{.62 if lleno else .55}" stop-color="{color}" stop-opacity="{.80 if lleno else .06}"/><stop offset="1" stop-color="{color}" stop-opacity="{.60 if lleno else .30}"/></radialGradient>'
        d += f'<circle cx="{k}" cy="{k}" r="{r}" fill="{NOCHE}"/><circle cx="{k}" cy="{k}" r="{r - .6}" fill="url(#{i})"/>'
        for q, o in ((g + 2.6, .16), (g, 1), (g * .36, .75)):
            d += f'<circle cx="{k}" cy="{k}" r="{r - (g + 1.4) / 2:.2f}" fill="none" stroke="{"#f7ffe8" if q < g else color}" stroke-opacity="{o}" stroke-width="{q:.2f}"/>'
        return d + "</g>"

    def pomo(self, lado=20, estado="normal"):
        k = lado / 2
        color = {"disabled": "#5d7a4f"}.get(estado, LIMA)
        return self.anillo(k, k * .92, color, {"focused": 2.2, "pressed": 3.0}.get(estado, 1.2), op=.6 if estado == "disabled" else 1) + f'<circle cx="{k}" cy="{k}" r="{k * .26}" fill="{mezcla(color, BLANCO, .55)}"/>'

    def bola(self, tono, s=16, lado=22, apagada=False, apretada=False, signo=""):
        color = mezcla(tono[0], "#2c3f26", .72) if apagada else tono[0]
        return self.anillo(lado / 2, s / 2 + .6, color, lleno=bool(signo) or apretada, g=1.9) + signo

    def redonda(self, tono, apretada=False):
        if tono is self.neutro:
            return self.anillo(20, 18.6, LIMA, 2.6 if apretada else 1.0, op=1, g=2.2)
        return self.anillo(20, 18.6, LIMA, lleno=True, g=2.4)

    def tono_boton(self, que):
        return {"close": self.rojo, "maximize": self.acento, "restore": self.acento, "minimize": self.ambar}.get(que, ("#86efac", "#166534"))

    # ── Barras de luz ───────────────────────────────────────────────────────
    def surco(self):
        return [Capa((3, 0, 3, 0), 3.5, (NOCHE, .70)), corona((3, 0, 3, 0), 3.5, .8, (LIMA, .22))]

    def rodillo(self, claro=0.0, orilla=3):
        o, f = orilla, 1 + claro * 2
        return [Capa((o, 0, o, 0), 3.5, {"dir": "x", "p": [(0, "#5fae14", min(1, .55 * f)), (.5, LIMA, min(1, .80 * f)), (1, "#5fae14", min(1, .55 * f))]}), corona((o, 0, o, 0), 3.5, .9, ("#eaffc0", min(1, .75 * f)))]

    def casilla(self, redondo, marca="", claro=False):
        lleno = marca in ("checked", "lleno")
        op = 1 if lleno or claro else .62
        if redondo:
            return self.anillo(9, 8.4, LIMA, 1.4 if claro else .5, op=1, g=1.7 if op == 1 else 1.3) + self.palomita(True, "checked" if marca == "lleno" else marca)
        d = f'<rect x=".8" y=".8" width="16.4" height="16.4" rx="5" fill="{"#1d3a0c" if lleno else NOCHE}"/>'
        for q, o in ((4.2, .16), (1.7, 1), (.6, .7)):
            d += f'<rect x="1.8" y="1.8" width="14.4" height="14.4" rx="4.2" fill="none" stroke="{"#f7ffe8" if q < 1 else LIMA}" stroke-opacity="{o * op}" stroke-width="{q}"/>'
        return d + self.palomita(False, marca)

    def palomita(self, redondo, marca, tinta="#efffcf", bajo=LIMA):
        if marca == "checked" and redondo:
            return f'<circle cx="9" cy="9" r="4.2" fill="{bajo}" fill-opacity=".35"/><circle cx="9" cy="9" r="3" fill="{tinta}"/>'
        if marca == "checked":
            d = "M5 9.2L7.9 12.1L13.2 6"
            return "".join(f'<path d="{d}" fill="none" stroke="{q}" stroke-opacity="{o}" stroke-width="{g}" stroke-linecap="round" stroke-linejoin="round"/>' for q, o, g in ((bajo, .30, 5), (bajo, 1, 2.6), (tinta, 1, 1.4)))
        return f'<rect x="5" y="7.9" width="8" height="2.2" rx="1.1" fill="{tinta}"/>' if marca == "tristate" else ""

    # ── Reflejos ────────────────────────────────────────────────────────────
    def reflejo(self, p):
        i = ident("r")
        if self.que_ == "barra":
            return f'<linearGradient id="{i}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{LIMA}" stop-opacity=".26"/><stop offset=".35" stop-color="{LIMA}" stop-opacity=".05"/><stop offset=".75" stop-color="{LIMA}" stop-opacity=".03"/><stop offset="1" stop-color="{LIMA}" stop-opacity=".16"/></linearGradient><rect width="200" height="120" fill="url(#{i})"/>'
        if self.que_ in ("tarjeta", "tarjeta_widget"):
            return f'<radialGradient id="{i}" cx="0" cy="0" r="1.1"><stop offset="0" stop-color="{LIMA}" stop-opacity=".24"/><stop offset=".55" stop-color="{LIMA}" stop-opacity=".05"/><stop offset="1" stop-color="{LIMA}" stop-opacity="0"/></radialGradient><rect width="200" height="120" fill="url(#{i})"/>'
        return ""

    def orilla(self, r, arriba=0.34):
        return [*self.neon(0, r, .92, g=1.5), Capa(2, r - 2, [("2px", self.canto[0], self.canto[1]), ("12px", self.canto[0], 0.0)], "arriba")]

    def capas_barra(self):
        return [Capa(0, 0, [("-7px", LIMA, 0.0), ("-1.6px", LIMA, .32), ("-1.5px", LIMA, .95), ("-.6px", "#f0ffd0", .95), (1, LIMA, .9)], "abajo")]

    # ── Marcos de ventana ───────────────────────────────────────────────────
    marco_ = dict(lados=6, abajo=6, titulo=38, sombra=(48, 32, 48, 62), radio=14, boton=22, entre=4, orilla=12, titulo_max=34)

    def margen_ventana(self):
        """La luz del título se apaga dentro de la esquina: la pieza de en medio se repite."""
        l, a, r, b = super().margen_ventana()
        return l + 70, a, r + 70, b

    def capas_marco(self, activa, p, dentro, R):
        l, a = p[0], p[1]
        T = dentro[1] - a
        cuerpo = [(f"{a}px", "#1b3411" if activa else "#121d10", .90), (f"{a + T}px", "#0d190b" if activa else "#0b130a", .92), (1, "#0a130a", .92)]
        capas = [Capa(p, R, cuerpo)]
        if activa:
            capas.append(Capa(p, R, {"dir": "x", "p": [(f"{max(l, 0)}px", LIMA, .40), (f"{max(l, 0) + 118}px", LIMA, .02), (1, LIMA, .02)]}, "arriba", hasta=dentro[1]))
        linea = [Capa((dentro[0], dentro[1] - 1.4, dentro[2], 0), 0, [(f"{dentro[1] - 1.4}px", LIMA, .85 if activa else .25), (f"{dentro[1]}px", LIMA, .85 if activa else .25), (f"{dentro[1] + .05}px", LIMA, 0.0)], "arriba")]
        return [*capas, *self.neon(p, R, 1.0 if activa else .30, g=1.7 if activa else 1.2), *linea]

    # ── Lo que cambia en las apps ───────────────────────────────────────────
    def pieza_apps(self, h, que):
        self.que_ = ""
        if que == "herramienta":
            h.marco("tbutton-normal", self.tecla(self.neutro, r=6), 40, 28, 6, centro="")
            h.marco("tbutton-focused", [Capa(0, 6, (LIMA, .13)), corona(0, 6, 1.2, (LIMA, .70))], 40, 28, 6, centro="")
            h.marco("tbutton-pressed", [Capa(0, 6, (LIMA, .34)), corona(0, 6, 1.4, (LIMA, 1))], 40, 28, 6, centro="")
            h.marco("tbutton-toggled", [Capa(0, 6, (LIMA, .22)), corona(0, 6, 1.4, (LIMA, .95))], 40, 28, 6, centro="")
            h.marco("tbutton-focus", self.aro(6), 40, 28, 6, centro="")
        elif que == "entrada":
            h.marco("lineedit-normal", self.hueco(9, (self.c["vista"], .86)), 44, 34, (11, 9, 11, 9), centro="")
            h.marco("lineedit-focused", self.hueco(9, (self.c["vista"], .92), LIMA), 44, 34, (11, 9, 11, 9), centro="")
        elif que == "deslizador":
            h.marco("slider-normal", [Capa(0, 2, ("#24401a", .95))], 4, 40, 2, centro="")
            h.marco("slider-toggled", [Capa(0, 2, {"dir": "x", "p": [(0, LIMA), (.5, "#efffc8"), (1, LIMA)]})], 4, 40, 2, centro="")
            h.suelta("slider-tick-normal", 5, 1.4, f'<rect width="5" height="1.4" fill="{LIMA}" fill-opacity=".6"/>')
            for e in ("normal", "focused", "pressed", "disabled"):
                h.suelta(f"slidercursor-{e}", 24, 24, self.pomo(24, e))
        elif que == "avance":
            h.marco("progress-normal", [Capa(0, 5, (NOCHE, .85)), corona(0, 5, 1, (LIMA, .40))], 40, 14, 6, centro="")
            for e, a, b in (("normal", LIMA, "#5fae14"), ("focused", LIMA, "#5fae14"), ("disabled", "#4d6640", "#33472a")):
                # Segmentos, como un medidor de leds.
                i = ident("s")
                h.suelta(f"progress-pattern-{e}", 9, 14, f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{mezcla(a, BLANCO, .5)}"/><stop offset=".5" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient><rect x="1" y="3" width="7" height="8" rx="1.4" fill="url(#{i})"/>')
        elif que == "barra":
            h.marco("toolbar-normal", [Capa(0, 0, [(0, LIMA, .07), (.7, LIMA, .02), (1, LIMA, .05)]), Capa(0, 0, [("-1.05px", LIMA, 0.0), ("-1px", LIMA, .42), (1, LIMA, .42)])], 40, 40, (0, 0, 0, 2), centro="")
            h.suelta("toolbar-separator", 5, 24, f'<rect x="2" y="4" width="1" height="16" fill="{LIMA}" fill-opacity=".35"/>')
            h.suelta("toolbar-handle", 8, 24, "".join(f'<circle cx="4" cy="{y}" r="1.3" fill="{LIMA}" fill-opacity=".7"/>' for y in (6, 12, 18)))
        else:
            super().pieza_apps(h, que)

    @staticmethod
    def led(color, luz, sube):
        """El punto de una app abierta. En un anillo casi no hay parte recta: tiene que caber en seis puntos."""
        def pinta(lado, x, y, w, hh):
            if lado != "bottom" or not luz:
                return ""
            cx, cy = x + w / 2, y + hh - sube
            return f'<circle cx="{cx}" cy="{cy}" r="{min(2.9, sube)}" fill="{color}" fill-opacity="{.30 * luz}"/><circle cx="{cx}" cy="{cy}" r="1.7" fill="{mezcla(color, BLANCO, .55)}" fill-opacity="{luz}"/>'
        return pinta

    def fichas(self, h):
        """Cada ícono del dock, dentro de un anillo. El de la app que se usa, encendido."""
        for sitio, o, r, lados in (("", (5, 7, 5, 9), 21, 1), ("north-", (2, 3, 2, 5), 7, 3)):
            mr = (o[0] + r, o[1] + r, o[2] + r, o[3] + r)
            for p, op, fondo, luz in (("", .42, .50, 0), ("launcher-hover", .95, .62, 0), ("normal", .55, .55, .85), ("hover", 1, .66, 1), ("minimized", .30, .45, .4), ("focus", 1, .80, 1), ("focus-hover", 1, .90, 1), ("attention", 1, .80, 1)):
                color = self.ambar[0] if p == "attention" else LIMA
                fuerte = p.startswith("focus") or p == "attention"
                capas = [Capa(o, r, [(0, mezcla("#24481f", color, .22 if fuerte else 0), fondo + .2), (1, "#050a05", fondo + .3)]), *self.neon(o, r, op, color, 2.4 if fuerte else 1.6)]
                h.marco((sitio + p).rstrip("-"), capas, 2 * mr[0] + 6, mr[1] + mr[3] + 6, mr, extra=self.led(color, luz, o[3] / 2 - .6))
            h.marco(f"{sitio}progress", [Capa(o, r, (LIMA, .35))], 2 * mr[0] + 6, mr[1] + mr[3] + 6, mr)
            for p in ("normal", ""):
                h.margenes((sitio + p).rstrip("-"), lados, o[1] + (4 if sitio else 5) - (3 if sitio else 0), lados, o[3] + (2 if sitio else 6))
        h.pista("hint-stretch-borders")
        for lado in ("top", "bottom", "left", "right"):
            h.suelta(f"group-expander-{lado}", 8, 8, f'<circle cx="4" cy="4" r="3.4" fill="{LIMA}"/><path d="M2.2 4H5.8M4 2.2V5.8" stroke="{TINTA}" stroke-width="1.1"/>')

    def carrete(self):
        """Lo que gira mientras algo carga: un arco de neón que persigue su cola."""
        t = "".join(f'<path d="M{24 + 18 * math.cos(a):.2f} {24 + 18 * math.sin(a):.2f}A18 18 0 0 1 {24 + 18 * math.cos(a + .30):.2f} {24 + 18 * math.sin(a + .30):.2f}" fill="none" stroke="{LIMA}" stroke-opacity="{.06 + .94 * (k / 15) ** 1.6:.2f}" stroke-width="{2 + 2.4 * k / 15:.2f}"/>' for k, a in ((k, math.radians(20 * k)) for k in range(16)))
        return f'<circle cx="24" cy="24" r="18" fill="none" stroke="{LIMA}" stroke-opacity=".14" stroke-width="5"/>{t}<circle cx="24" cy="24" r="5" fill="none" stroke="{LIMA}" stroke-opacity=".6" stroke-width="1.6"/>'


__all__ = ["Consola"]
