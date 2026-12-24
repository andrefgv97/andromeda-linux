"""Andromeda cósmico, el de fábrica: vidrio violeta con un pedazo de cielo adentro.

Cada ventana es una lámina de cristal que encerró una nebulosa; sus cantos agarran la luz de la
atmósfera (cian de un lado, rosa del otro) y los controles son astros: orbes, estrellas y cometas.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math

import materiales as m
import numpy as np
from pieles import ident, mezcla
from vidrio import BLANCO, NEGRO, Capa, Vidrio, corona, suma

NOCHE = "#0a071e"
CIAN, VIOLETA, ROSA, LILA = "#22d3ee", "#8b5cf6", "#f472b6", "#b8a5ff"


def nebulosa(n, fuerza=1.0, semilla=21, grano=.012):
    """Un pedazo de cielo que se repite sin costura: violeta hondo, con nubes azules y magentas."""
    a, b, c, d = (m.ruido(n, n / q, semilla + i, o) for i, (q, o) in enumerate(((2.0, 5), (2.0, 5), (3.0, 5), (5.0, 4))))
    s = m.suave
    t = m.rgb("#120d30") * np.ones((n, n, 1), np.float32)
    t += (m.rgb("#33227c") - m.rgb("#120d30")) * (s(.30, .76, a) * fuerza)[..., None]
    t += m.rgb("#1f7fc4") * (.34 * fuerza * s(.50, .82, b) * (.55 + .9 * (d - .5)))[..., None]
    t += m.rgb("#b0359a") * (.26 * fuerza * s(.54, .84, c) * (.55 + .9 * (d - .5)))[..., None]
    t *= (1 + .30 * (d - .5) * fuerza)[..., None]
    return np.clip(t + grano * 2 * (m.ruido(n, 1.5, semilla + 9) - .5)[..., None], 0, 1)


def estrella(x, y, r, color=BLANCO, op=1.0, fina=.16):
    """Un lucero de cuatro puntas."""
    d = "".join(f"{'M' if k == 0 else 'L'}{x + (r if k % 2 == 0 else r * fina * 1.5) * math.sin(math.pi / 4 * k):.2f} {y - (r if k % 2 == 0 else r * fina * 1.5) * math.cos(math.pi / 4 * k):.2f}" for k in range(8))
    return f'<path d="{d}Z" fill="{color}" fill-opacity="{op}"/>'


class Cosmico(Vidrio):
    id, clave = "cosmico", "Cosmico"
    corto = {"es": "cosmico", "en": "cosmic"}
    nombre = {"es": "Andromeda cósmico", "en": "Andromeda Cosmic"}
    descripcion = {"es": "Cristal violeta y una galaxia que gira como un disco", "en": "Violet glass and a galaxy that spins like a record"}
    letras = {"texto": "Tomorrow", "titulos": "Syncopate", "ventana": "Tomorrow"}
    borde_ventana, ficha_propia = None, True
    iconos = "Andromeda-Cosmico"
    fondo_vivo = ("org.andromeda.vivos", {"Escena": "galaxia"})
    fondo_fijo = "AndromedaCosmico"
    sonidos = "andromeda-cosmico"
    alto_dock = 62
    terminal_ = dict(fondo="#0d0a24", texto="#e8e6ff", margen=14, opacidad=0.86, colores=["#1d1848", "#fb7185", "#34d399", "#fbbf24", "#8f9dff", "#c4a2ff", "#22d3ee", "#d6d1f7",
                                                                                        "#7a72b8", "#ff9aae", "#7df0c0", "#ffd97a", "#b3bdff", "#dcc6ff", "#8aeefc", "#ffffff"])
    c = dict(ventana="#1a1543", ventana2="#221b56", vista="#110e2e", vista2="#191541", cabeza="#241c5a", cabeza2="#1b1648", boton="#2d2570", boton2="#382e86", texto="#e8e6ff", texto2="#b0a9e0", titulo="#ece8ff",
             sobre_boton="#f0edff", seleccion="#7a4ff0", seleccion2="#4a3699", sobre_seleccion="#ffffff", globo="#1d174c", globo2="#151034", sobre_globo="#ece8ff",
             foco=VIOLETA, roce=CIAN, activo=CIAN, enlace="#67e8f9", visitado="#c4b5fd", mal="#fb7185", ojo="#fbbf24", bien="#34d399")

    neutro = ("#5346ab", "#2b2369")
    acento = ("#a07bff", "#6236dc")
    metal = ("#f1ebff", "#9a83f2")
    rojo, ambar = ("#fda4d2", "#c02a78"), ("#fde68a", "#c08410")
    filo, borde, borde_op, marca = "#c9bcff", "#05031a", 0.62, "#67e8f9"
    velo, raya, luz, hondo = ("#a78bfa", 0.20), ("#05031a", 0.45), 0.12, 0.42
    canto, canto_bajo, fondo_canto = (LILA, 0.52), 0.26, (VIOLETA, 0.12)
    radio, radio_lista, radio_tarjeta, radio_dock = 9, 6, 16, 15
    margen_boton = margen_tecla = (11, 9, 11, 9)
    opaco, opaco_menu, opaco_barra, opaco_dock, opaco_tarjeta, opaco_widget = 0.88, 0.94, 0.72, 0.62, 0.92, 0.66
    signo_color, signo_opacidad = "#14082e", 0.80
    resplandor = (VIOLETA, ((13, 0.26, 0), (3, 0.16, 0)))
    sombra_menu = ((3.4, 0.55, 2), (1.2, 0.35, 0))
    lado_ = 640
    secciones_apps = {"Window": {"interior.element": "ventana-cosmico", "interior.x.patternsize": 640, "interior.y.patternsize": 640},
                      "TabFrame": {"interior.element": "panel-cosmico", "interior.x.patternsize": 160, "interior.y.patternsize": 160},
                      "Menu": {"interior.element": "menu-cosmico", "interior.x.patternsize": 640, "interior.y.patternsize": 640},
                      "PanelButtonCommand": {"frame.top": 9, "frame.bottom": 9, "frame.left": 11, "frame.right": 11, "text.margin.top": 0, "text.margin.bottom": 0, "text.margin.left": 5, "text.margin.right": 5},
                      "ComboBox": {"text.margin.left": 2, "text.margin.right": 2},
                      "LineEdit": {"frame.top": 8, "frame.bottom": 8, "frame.left": 9, "frame.right": 9, "text.margin.top": 1, "text.margin.bottom": 1}}
    ajustes_apps = Vidrio.ajustes_apps | {"slider_width": 4, "slider_handle_width": 22, "slider_handle_length": 22, "tickless_slider_handle_size": 22, "menu_blur_radius": 10}

    # ── El vidrio ───────────────────────────────────────────────────────────
    # Cuánto se ve la nebulosa: poco donde se lee, más en el dock y en las tarjetas.
    CIELO = {"ventana": .62, "menu": .60, "barra": .55, "dock": 1.0, "tarjeta": .70, "tarjeta_widget": 1.05}

    def lamina(self, h, nombre, color, opaco, que):
        if que not in self.CIELO:                        # la hoja de una pestaña y los globos: esmerilado sin nubes
            h.mosaico(nombre, self.vidrio(color, opaco), 160)
            return
        h.mosaico(nombre, nebulosa(self.lado_, self.CIELO[que], 21 if que != "dock" else 41), self.lado_, calidad=88, opacidad=opaco)

    @property
    def panel(self):
        return mezcla(self.c["ventana"], LILA, .07)

    @staticmethod
    def aurora(op=1.0, medio=VIOLETA):
        """La luz de la atmósfera, de un canto al otro: cian, violeta y rosa."""
        return {"dir": "x", "p": [(0, CIAN, op), (.30, mezcla(CIAN, medio, .72), op * .82), (.5, LILA, op * .74), (.70, mezcla(ROSA, medio, .72), op * .82), (1, ROSA, op)]}

    def tecla(self, tono, r=None, sube=0, labio=None, apretado=False, aclara=0.0):
        """Un cabujón de vidrio: luz arriba, y la que se junta en el fondo."""
        r = self.radio if r is None else r
        a, b = (mezcla(t, BLANCO, aclara) for t in tono)
        op = .86 if tono is self.neutro else 1
        if apretado:
            a, b = mezcla(b, NEGRO, .30), mezcla(b, NEGRO, .06)
            return [Capa(0, r, [(0, a, op), (1, b, op)]), Capa(0, r, [("0px", NEGRO, .42), ("7px", NEGRO, 0.0)]), corona(0, r, 1, [(0, "#05031a", .80), (1, LILA, .50)])]
        pie = CIAN if tono is self.neutro else ROSA
        return [Capa(0, r, [(0, a, op), (.52, mezcla(a, b, .72), op), (1, b, op)]), Capa(1, r - 1, [("-9px", pie, 0.0), ("-1px", pie, .20 if tono is self.neutro else .26)]),
                Capa((1.5, 1.5, 1.5, 1.5), r - 1.5, [("1.5px", BLANCO, .30), (.46, BLANCO, .07), (.50, BLANCO, 0.0)]),
                corona(0, r, 1, [(0, mezcla(a, BLANCO, .62), .92), (.5, mezcla(a, LILA, .5), .60), (1, mezcla(b, LILA, .42), .62)])]

    def hueco(self, r=8, fondo=None, foco=None):
        """Un pozo de noche."""
        fondo = fondo or (NOCHE, self.hondo)
        capas = [Capa(0, r, fondo), Capa(0, r, [("0px", "#03010f", .50), ("6px", "#03010f", 0.0)])]
        if foco:
            return [*capas, corona(0, r, 3.4, (VIOLETA, .30)), corona(0, r, 1.4, self.aurora(.95))]
        return [*capas, corona(0, r, 1, [(0, "#05031a", .70), (1, LILA, .34)])]

    def elegido(self, tono=None, r=None):
        r = self.radio_lista if r is None else r
        a, b = tono or self.acento
        return [Capa(0, r, [(0, mezcla(a, b, .30)), (1, mezcla(b, NEGRO, .04))]), Capa(1, r - 1, [("1px", BLANCO, .24), (.5, BLANCO, .03), (.52, BLANCO, 0.0)]), corona(0, r, 1, [(0, "#d6c8ff", .80), (1, LILA, .42)])]

    def aro(self, r, orilla=0):
        return [corona(orilla, r, 1.6, (CIAN, .95))]

    # ── Astros ──────────────────────────────────────────────────────────────
    @staticmethod
    def orbe(k, r, tono, op=1.0, apagado=False, apretado=False, halo=None, liso=False):
        """Un planeta: la luz le pega arriba a la izquierda y la atmósfera brilla del otro lado."""
        a, b = tono
        i, j = ident("o"), ident("o")
        if apagado:
            a, b = mezcla(a, "#3a3178", .72), mezcla(b, "#1d1848", .72)
        if apretado:
            a, b = mezcla(a, b, .55), mezcla(b, NEGRO, .25)
        d = f'<g opacity="{op}"><radialGradient id="{i}" cx=".36" cy=".30" r=".80"><stop offset="0" stop-color="{mezcla(a, BLANCO, .12 if liso else .20 if apagado else .72)}"/><stop offset=".34" stop-color="{a}"/><stop offset=".80" stop-color="{b}"/><stop offset="1" stop-color="{mezcla(b, NEGRO, .42)}"/></radialGradient>'
        d += f'<radialGradient id="{j}" cx=".40" cy=".36" r=".68"><stop offset=".78" stop-color="{a}" stop-opacity="0"/><stop offset=".95" stop-color="{mezcla(a, BLANCO, .5)}" stop-opacity="{.25 if apagado else .75}"/><stop offset="1" stop-color="{BLANCO}" stop-opacity="{.25 if apagado else .85}"/></radialGradient>'
        if halo:
            d += f'<circle cx="{k}" cy="{k}" r="{r + 2.6}" fill="{halo}" fill-opacity=".20"/><circle cx="{k}" cy="{k}" r="{r + 1.3}" fill="{halo}" fill-opacity=".42"/>'
        d += f'<circle cx="{k}" cy="{k + r * .10:.2f}" r="{r + .7:.2f}" fill="#04021a" fill-opacity=".55"/><circle cx="{k}" cy="{k}" r="{r}" fill="url(#{i})"/><circle cx="{k}" cy="{k}" r="{r}" fill="url(#{j})"/>'
        if not apagado and not apretado and not liso:
            d += f'<ellipse cx="{k - r * .34:.2f}" cy="{k - r * .44:.2f}" rx="{r * .30:.2f}" ry="{r * .17:.2f}" fill="{BLANCO}" fill-opacity=".85" transform="rotate(-32 {k - r * .34:.2f} {k - r * .44:.2f})"/>'
        return d + "</g>"

    def pomo(self, lado=20, estado="normal"):
        k, lejos = lado / 2, {"focused": 1.0, "pressed": 1.0}.get(estado)
        return self.orbe(k, k * .78, ("#c4b0ff", "#6d3fe6"), .55 if estado == "disabled" else 1, apretado=estado == "pressed", halo=CIAN if lejos else VIOLETA) + estrella(k, k, k * .46, BLANCO, .50 if estado == "disabled" else 1)

    def bola(self, tono, s=16, lado=22, apagada=False, apretada=False, signo=""):
        return self.orbe(lado / 2, s / 2 - .4, tono, apagado=apagada, apretado=apretada, halo=tono[0] if signo and not apretada else None) + signo

    def redonda(self, tono, apretada=False):
        # Encima lleva su ícono: sin el reflejo, que lo taparía.
        return self.orbe(20, 17.4, ("#7060d6", "#2a2169") if tono is self.neutro else ("#a583ff", "#5a2fd2"), apretado=apretada, liso=True)

    def tono_boton(self, que):
        return {"close": self.rojo, "maximize": ("#c9b2ff", "#5b34c9"), "restore": ("#c9b2ff", "#5b34c9"), "minimize": ("#8ff1ff", "#0e7f9d")}.get(que, ("#e4defc", "#7d72b8"))

    # ── Casillas, rieles y avances ──────────────────────────────────────────
    def casilla(self, redondo, marca="", claro=False):
        lleno = marca in ("checked", "lleno")
        i = ident("c")
        if redondo:
            # Un planeta en su órbita.
            d = f'<circle cx="9" cy="9" r="8.3" fill="{NOCHE}" fill-opacity=".70"/><circle cx="9" cy="9" r="7.7" fill="none" stroke="{CIAN if lleno else LILA}" stroke-opacity="{.95 if lleno or claro else .62}" stroke-width="1.2"/>'
            return d + self.palomita(True, "checked" if marca == "lleno" else marca)
        d = f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{self.acento[0]}"/><stop offset="1" stop-color="{self.acento[1]}"/></linearGradient>'
        d += f'<rect x=".8" y=".8" width="16.4" height="16.4" rx="5" fill="{f"url(#{i})" if lleno else NOCHE}" fill-opacity="{1 if lleno else .70}"/><rect x="1.4" y="1.4" width="15.2" height="15.2" rx="4.4" fill="none" stroke="{"#e0d5ff" if lleno else LILA}" stroke-opacity="{.90 if lleno or claro else .60}" stroke-width="1.2"/>'
        if lleno:
            d += '<path d="M2.4 8.6V5.8A3.4 3.4 0 0 1 5.8 2.4H12.2A3.4 3.4 0 0 1 15.6 5.8V8.6Z" fill="#fff" fill-opacity=".20"/>'
        return d + self.palomita(False, marca)

    def palomita(self, redondo, marca, tinta=BLANCO, bajo="#2a0f7a"):
        if marca == "checked" and redondo:
            return f'<g transform="translate(9 9)">{self.orbe(0, 3.9, ("#8ff1ff", "#0e8fb0"))}</g>'
        if marca == "checked":
            d = "M5 9.3L7.9 12.2L13.2 6.1"
            return "".join(f'<path d="{d}" fill="none" stroke="{q}" stroke-opacity="{o}" stroke-width="{g}" stroke-linecap="round" stroke-linejoin="round"/>' for q, o, g in ((bajo, .55, 3.6), (tinta, 1, 2.1)))
        return f'<rect x="5" y="7.9" width="8" height="2.2" rx="1.1" fill="{CIAN}"/>' if marca == "tristate" else ""

    def surco(self):
        return [Capa((3, 0, 3, 0), 3.5, (NOCHE, .46)), corona((3, 0, 3, 0), 3.5, .8, (LILA, .16))]

    def rodillo(self, claro=0.0, orilla=3):
        o, a, b = orilla, *(mezcla(t, BLANCO if claro >= 0 else NEGRO, abs(claro)) for t in ("#8f74f4", "#5a3fc4"))
        return [Capa((o, 0, o, 0), 3.5, {"dir": "x", "p": [(0, a), (1, b)]}), corona((o, 0, o, 0), 3.5, .9, ("#d9ccff", .60))]

    def pieza_apps(self, h, que):
        self.que_ = ""
        if que == "herramienta":
            h.marco("tbutton-normal", self.tecla(self.neutro, r=6), 40, 28, 6, centro="")
            h.marco("tbutton-focused", [Capa(0, 6, [(0, LILA, .26), (1, VIOLETA, .16)]), corona(0, 6, 1, (LILA, .46))], 40, 28, 6, centro="")
            h.marco("tbutton-pressed", self.hueco(6, (NOCHE, .55)), 40, 28, 6, centro="")
            h.marco("tbutton-toggled", [Capa(0, 6, [(0, VIOLETA, .50), (1, VIOLETA, .30)]), corona(0, 6, 1, ("#d6c8ff", .70))], 40, 28, 6, centro="")
            h.marco("tbutton-focus", self.aro(6), 40, 28, 6, centro="")
        elif que == "entrada":
            h.marco("lineedit-normal", self.hueco(8, (self.c["vista"], .80)), 44, 34, (9, 8, 9, 8), centro="")
            h.marco("lineedit-focused", self.hueco(8, (self.c["vista"], .90), CIAN), 44, 34, (9, 8, 9, 8), centro="")
        elif que == "marco":
            h.marco("common-normal", [corona(0, 5, 1, [(0, "#05031a", .60), (1, LILA, .26)])], 40, 40, 5, centro="")
        elif que == "grupo":
            h.marco("group-normal", [Capa(0, 6, (LILA, .055)), corona(0, 6, 1, (LILA, .22))], 40, 40, 6, centro="")
        elif que == "encabezado":
            for e, op in (("normal", .06), ("focused", .16), ("pressed", .02), ("toggled", .11)):
                h.marco(f"header-{e}", [Capa(0, 0, [(0, LILA, op + .06), (1, LILA, op)]), Capa(0, 0, [("-1.05px", LILA, 0.0), ("-1px", LILA, .34), (1, LILA, .34)])], 30, 28, (1, 1, 1, 2), centro="")
            h.suelta("header-separator", 1, 26, f'<rect y="5" width="1" height="16" fill="{LILA}" fill-opacity=".30"/>')
        elif que == "deslizador":
            h.marco("slider-normal", [Capa(0, 2, (NOCHE, .75)), corona(0, 2, .8, (LILA, .42))], 4, 40, 2, centro="")
            h.marco("slider-toggled", [Capa(0, 2, {"dir": "x", "p": [(0, "#7be9fb"), (.5, "#d9f7ff"), (1, "#7be9fb")]})], 4, 40, 2, centro="")
            h.suelta("slider-tick-normal", 5, 1.2, f'<rect width="5" height="1.2" fill="{LILA}" fill-opacity=".60"/>')
            for e in ("normal", "focused", "pressed", "disabled"):
                h.suelta(f"slidercursor-{e}", 22, 22, self.pomo(22, e))
        elif que == "avance":
            h.marco("progress-normal", [Capa((0, 2, 0, 2), 5, (NOCHE, .70)), corona((0, 2, 0, 2), 5, 1, (LILA, .32))], 40, 14, 6, centro="")
            for e, a, b, luz in (("normal", "#5b34c9", CIAN, .95), ("focused", "#5b34c9", CIAN, .95), ("disabled", "#3a3270", "#6d66a0", .4)):
                # La cola de un cometa: nace violeta y llega cian, con la cabeza encendida.
                cola = {"dir": "x", "p": [("6px", a), ("-6px", b), (1, mezcla(b, BLANCO, .70 * luz))]}
                h.marco(f"progress-pattern-{e}", [Capa((1, 3, 1, 3), 4, cola), Capa((1, 3, 1, 3), 4, [("3px", BLANCO, .42), (.5, BLANCO, .06), (.52, BLANCO, 0.0)])], 40, 14, 6, centro="")
        elif que == "barra":
            h.marco("toolbar-normal", [Capa(0, 0, [("-1.05px", LILA, 0.0), ("-1px", LILA, .26), (1, LILA, .26)])], 40, 40, (0, 0, 0, 2), centro="")
            h.suelta("toolbar-separator", 5, 24, f'<rect x="2" y="4" width="1" height="16" fill="{LILA}" fill-opacity=".30"/>')
            h.suelta("toolbar-handle", 8, 24, "".join(f'<circle cx="4" cy="{y}" r="1.2" fill="{LILA}" fill-opacity=".70"/>' for y in (6, 12, 18)))
        else:
            super().pieza_apps(h, que)

    # ── Barra, dock y tarjetas ──────────────────────────────────────────────
    def reflejo(self, p):
        i, j = ident("r"), ident("r")
        if self.que_ == "barra" and p == "north":
            # La atmósfera, a todo lo largo de la barra.
            paradas = "".join(f'<stop offset="{d}" stop-color="{q}" stop-opacity="{o}"/>' for d, q, o in ((0, CIAN, .95), (.28, VIOLETA, .70), (.5, LILA, .55), (.74, VIOLETA, .70), (1, ROSA, .95)))
            tenue = "".join(f'<stop offset="{d}" stop-color="{q}" stop-opacity="{o}"/>' for d, q, o in ((0, CIAN, .13), (.30, VIOLETA, .08), (.72, VIOLETA, .06), (1, ROSA, .12)))
            return f'<linearGradient id="{i}" x1="0" y1="0" x2="1" y2="0">{paradas}</linearGradient><linearGradient id="{j}" x1="0" y1="0" x2="1" y2="0">{tenue}</linearGradient><rect width="200" height="120" fill="url(#{j})"/><rect y="116.5" width="200" height="3.5" fill="url(#{i})"/>'
        if self.que_ in ("barra", "tarjeta", "tarjeta_widget"):
            f = {"barra": .9, "tarjeta": .8}.get(self.que_, 1)
            return (f'<radialGradient id="{i}" cx="0" cy="0" r=".95"><stop offset="0" stop-color="#7fe3f7" stop-opacity="{.17 * f}"/><stop offset=".5" stop-color="{VIOLETA}" stop-opacity="{.07 * f}"/><stop offset="1" stop-color="{VIOLETA}" stop-opacity="0"/></radialGradient>'
                    f'<radialGradient id="{j}" cx="1" cy="1" r=".80"><stop offset="0" stop-color="{ROSA}" stop-opacity="{.13 * f}"/><stop offset="1" stop-color="{ROSA}" stop-opacity="0"/></radialGradient><rect width="200" height="120" fill="url(#{i})"/><rect width="200" height="120" fill="url(#{j})"/>')
        return ""

    def orilla(self, r, arriba=0.34):
        color, op = self.canto
        return [corona(0, r, 1, (self.borde, self.borde_op)), corona(1, r - 1, 1, [(0, color, op), (.5, color, self.canto_bajo * .9), (1, color, self.canto_bajo)]), corona(2, r - 2, 2, self.fondo_canto),
                Capa(2, r - 2, [("2px", BLANCO, .10), ("14px", BLANCO, 0.0)], "arriba")]

    def capas_barra(self):
        return []

    def fichas(self, h):
        """El dock: los íconos flotan; el de la app que se usa, en su lámina de vidrio. Las abiertas llevan su lucero."""
        for sitio, o, r, lados in (("", (4, 5, 4, 8), 12, 1), ("north-", (2, 3, 2, 5), 6, 3)):
            mr = (o[0] + r, o[1] + r, o[2] + r, o[3] + r)
            for p, op, luz in (("", 0, 0), ("launcher-hover", .55, 0), ("normal", .16, .80), ("hover", .62, 1), ("minimized", 0, .42), ("focus", 1, 1), ("focus-hover", 1.15, 1), ("attention", 1, 1)):
                a, b = (self.ambar if p == "attention" else ("#a58bff", "#4c35b0"))
                capas = [] if not op else [Capa(o, r, [(0, a, .58 * min(op, 1)), (1, b, .50 * min(op, 1))]), Capa(suma(o, 1), r - 1, [(f"{o[1] + 1}px", BLANCO, .30 * min(op, 1)), (.45, BLANCO, .03 * op), (.5, BLANCO, 0.0)]),
                                            corona(o, r, 1, [(0, "#e2d8ff", min(1, .90 * op)), (1, a, min(1, .62 * op))])]
                h.marco((sitio + p).rstrip("-"), capas, 2 * mr[0] + 14, mr[1] + mr[3] + 6, mr, extra=self.lucero(self.ambar[0] if p == "attention" else CIAN, luz, o[3]))
            h.marco(f"{sitio}progress", [Capa(o, r, (CIAN, .34))], 2 * mr[0] + 14, mr[1] + mr[3] + 6, mr)
            for p in ("normal", ""):
                h.margenes((sitio + p).rstrip("-"), lados, o[1] + (3 if sitio else 4) - (3 if sitio else 0), lados, o[3] + (2 if sitio else 4))
        h.pista("hint-stretch-borders")
        for lado in ("top", "bottom", "left", "right"):
            h.suelta(f"group-expander-{lado}", 8, 8, f'<circle cx="4" cy="4" r="3.4" fill="{VIOLETA}"/><path d="M2.2 4H5.8M4 2.2V5.8" stroke="{BLANCO}" stroke-width="1.1"/>')

    @staticmethod
    def lucero(color, luz, alto):
        """La estrella de una app abierta, debajo de su ícono."""
        def pinta(lado, x, y, w, hh):
            if lado != "bottom" or not luz:
                return ""
            r = min(3.4, alto / 2 - .3)
            cx, cy = x + w / 2, y + hh - max(r + .1, alto / 2 - .4)
            return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" fill-opacity="{.26 * luz}"/>' + estrella(cx, cy, r, mezcla(color, BLANCO, .45), luz, .22)
        return pinta

    def lleno(self, tono):
        return [Capa((1, 1, 1, 2), (5, 5, 4, 4), {"dir": "x", "p": [(0, "#6236dc"), (1, CIAN)]}), Capa((1, 1, 1, 2), (5, 5, 4, 4), [("1px", BLANCO, .40), (.5, BLANCO, .05), (.52, BLANCO, 0.0)])]

    def carrete(self):
        """Lo que gira mientras algo carga: la galaxia, brazo tras brazo."""
        d = []
        for brazo in (0, math.pi):
            for k in range(26):
                t = k / 25
                r, a = 4 + 17 * t, brazo + 4.4 * t
                g = (3.0 - 1.9 * t) * (1 if k % 3 else 1.25)
                d.append(f'<circle cx="{24 + r * math.cos(a):.2f}" cy="{24 + r * math.sin(a):.2f}" r="{g:.2f}" fill="{mezcla(LILA, CIAN if brazo else ROSA, t)}" fill-opacity="{.95 - .62 * t:.2f}"/>')
        i = ident("n")
        return f'<radialGradient id="{i}" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="#e9dcff"/><stop offset="1" stop-color="{VIOLETA}" stop-opacity="0"/></radialGradient>{"".join(d)}<circle cx="24" cy="24" r="9" fill="url(#{i})"/>'

    # ── Marcos de ventana ───────────────────────────────────────────────────
    marco_ = dict(lados=4, abajo=4, titulo=36, sombra=(46, 32, 46, 60), radio=13, boton=22, entre=4, orilla=11, titulo_max=32)

    def margen_ventana(self):
        """La luz de la atmósfera vive en las dos esquinas de arriba: la pieza de en medio se repite."""
        l, a, r, b = super().margen_ventana()
        return l + 56, a, r + 56, b

    def capas_marco(self, activa, p, dentro, R):
        l, a = p[0], p[1]
        T = dentro[1]
        k = 1 if activa else .55
        cuerpo = [(f"{a}px", "#4a3796" if activa else "#231c56", .74 if activa else .82), (f"{T}px", "#231a5c" if activa else "#1a1545", .84), (f"{T + .05}px", "#1a1446", .90), (1, "#151038", .92)]
        ancho = 104 + 4
        luz = lambda op: {"dir": "x", "p": [(f"{max(l, 0)}px", CIAN, op), (f"{max(l, 0) + ancho * .6}px", mezcla(CIAN, VIOLETA, .7), op * .75), (f"{max(l, 0) + ancho}px", LILA, op * .62), (f"-{max(l, 0) + ancho}px", LILA, op * .62),
                                          (f"-{max(l, 0) + ancho * .6}px", mezcla(ROSA, VIOLETA, .7), op * .75), (f"-{max(l, 0)}px", ROSA, op)]}
        velo = {"dir": "x", "p": [(f"{max(l, 0)}px", CIAN, .17 * k), (f"{max(l, 0) + ancho}px", CIAN, 0.0), (f"-{max(l, 0) + ancho}px", ROSA, 0.0), (f"-{max(l, 0)}px", ROSA, .16 * k)]}
        q = suma(p, 1)
        return [Capa(p, R, cuerpo), Capa(p, R, velo, "arriba", hasta=T), Capa(q, max(R - 1, 0), [(f"{a + 1}px", BLANCO, .16 * k), (f"{a + 15}px", BLANCO, 0.0)], "arriba"),
                Capa((dentro[0], T - 1, dentro[2], 0), 0, (LILA, .30 * k), "arriba", hasta=T),
                corona(p, R, 1, ("#05031a", .62)),
                Capa(q, max(R - 1, 0), luz(.95 * k), "arriba", grueso=1.1, hasta=T), corona(q, max(R - 1, 0), 1, (LILA, .30 * k))]


__all__ = ["Cosmico"]
