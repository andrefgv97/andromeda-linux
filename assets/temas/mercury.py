"""Mercury, el de Alchemia Arcana: tinta, oro, hueso y rubí.

Los colores, las esquinas y las luces son los de la app Mercury. Cada ventana es uno de sus paneles:
vidrio ahumado con grano, un filete de oro alrededor y la luz de su cielo en las esquinas, dorada de
un lado y rubí del otro. Los controles son sus gotas de azogue, su metal y la piedra de su sigilo.

`Azogue` es lo que comparten los dos; `Mercury` es el oscuro, y el claro está en mercuryclaro.py.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math

import materiales as m
import numpy as np
from pieles import ident, mezcla
from tema import sombra_en_piezas
from vidrio import BLANCO, NEGRO, Capa, Vidrio, corona, suma

# El oro de los botones es metal: igual en los dos, con letra de tinta.
METAL = ("#f2dfa8", "#d9b46a", "#9c742c")
TINTA = "#1a1407"
RUBI = ("#e85a4e", "#d5322a", "#8f1a14")
LETRA = "Alegreya Sans Andromeda"            # Alegreya Sans, con las cifras parejas (letras.py)


class Azogue(Vidrio):
    """Lo que tienen en común los dos: qué forma tiene cada cosa y dónde le pega la luz."""
    brillo = "#ffffff"                      # el velo que aclara (o entinta) lo que está encima
    alto_ = ("#ffffff", 0.08)               # la luz del canto de arriba
    pie_ = (NEGRO, 0.18)                    # y la sombra del de abajo
    hoja_ = ("#ffffff", 0.045)              # el velo que baja por una tarjeta
    oro = "#d9b46a"                         # el filete
    hondo_ = ("#0b0c0e", 0.82)              # adentro de un campo
    luces = 1.0                             # cuánto se ve el cielo a través del vidrio…
    lumbre = (0.085, 0.060)                 # …y en una tarjeta: el oro y el rubí
    de_dia = False                          # de qué lado le llega: de noche por la izquierda, de día por la derecha
    azogue_ = ("#fdfdfb", "#b9bfc7", "#565d66")
    grano_, humo_ = 1.6, 1.1                # el grano y el humo del vidrio, en niveles de 255
    apagada_ = "#2a2b31"                    # a dónde se apaga una gota
    perla_ = ("#fffdf6", "#fff8e6", "#cdbf9c", "#6d6046")

    letras = {"texto": LETRA, "titulos": "Marcellus SC", "ventana": LETRA}
    tamano_letra = 11                       # es una letra chica de ojo: a 10 se queda corta
    borde_ventana = "Large"
    alto_dock = 64
    metal, acento, ambar, rojo = (METAL[0], METAL[2]), (METAL[0], METAL[2]), ("#ffd98a", "#b86f14"), (RUBI[0], RUBI[2])
    radio, radio_lista, radio_tarjeta, radio_dock = 9, 5, 14, 15
    margen_boton = margen_tecla = (11, 9, 11, 9)
    signo_color, signo_opacidad = TINTA, 0.88
    opaco, opaco_menu, opaco_barra, opaco_dock, opaco_tarjeta, opaco_widget = 0.93, 0.97, 0.66, 0.74, 0.95, 0.74
    pagina = 0.50
    lado_ = 256
    marco_ = dict(lados=4, abajo=4, titulo=36, sombra=(46, 32, 46, 60), radio=13, boton=22, entre=5, orilla=12, titulo_max=32)
    ajustes_apps = Vidrio.ajustes_apps | {"slider_width": 5, "slider_handle_width": 20, "slider_handle_length": 20, "tickless_slider_handle_size": 20, "menu_blur_radius": 11, "tooltip_blur_radius": 7,
                                          "attach_active_tab": False, "progressbar_thickness": 12, "scroll_width": 12}

    @property
    def secciones_apps(self):
        q = self.id
        tintado = {"text.toggle.color": TINTA if self.oscuro else self.c["activo"]}
        return {"Window": {"interior.element": f"ventana-{q}", "interior.x.patternsize": 256, "interior.y.patternsize": 256},
                "TabFrame": {"interior.element": f"panel-{q}", "interior.x.patternsize": 256, "interior.y.patternsize": 256, "frame.top": 8, "frame.bottom": 8, "frame.left": 8, "frame.right": 8},
                "Menu": {"interior.element": f"menu-{q}", "interior.x.patternsize": 256, "interior.y.patternsize": 256, "frame.top": 11, "frame.bottom": 11, "frame.left": 11, "frame.right": 11},
                "Tab": {"frame.top": 10, "frame.bottom": 10, "frame.left": 10, "frame.right": 10, "text.margin.left": 5, "text.margin.right": 5, "text.margin.top": 0, "text.margin.bottom": 0,
                        "text.normal.color": self.c["texto2"], "text.focus.color": self.c["texto"], "text.press.color": self.c["texto"], "text.toggle.color": self.c["activo"]},
                "PanelButtonCommand": {"frame.top": 9, "frame.bottom": 9, "frame.left": 11, "frame.right": 11, "text.margin.top": 0, "text.margin.bottom": 0, "text.margin.left": 5, "text.margin.right": 5, "text.bold": True} | tintado,
                "ComboBox": {"text.margin.left": 2, "text.margin.right": 2, "text.bold": False, "text.toggle.color": self.c["sobre_boton"]},
                "GroupBox": {"frame.top": 9, "frame.bottom": 9, "frame.left": 9, "frame.right": 9},
                "LineEdit": {"frame.top": 8, "frame.bottom": 8, "frame.left": 9, "frame.right": 9, "text.margin.top": 1, "text.margin.bottom": 1},
                "ToolTip": {"frame.top": 8, "frame.bottom": 8, "frame.left": 9, "frame.right": 9},
                **{k: {"text.toggle.color": self.c["activo"], "text.press.color": self.c["activo"]} for k in ("ToolbarButton", "PanelButtonTool", "MenuBarItem")}}

    # ── El vidrio ahumado ───────────────────────────────────────────────────
    def humo(self, color, opaco, fuerza=1.0, semilla=71):
        """Un mosaico de vidrio con grano y un poco de humo. Lleva pocos tonos: cada app lo lee al abrir."""
        n = self.lado_
        grano = .72 * (m.ruido(n, 1.3, semilla) - .5) + .55 * (m.ruido(n, 2.7, semilla + 1) - .5)
        nivel = np.round(grano / grano.std() * .62 * self.grano_ * fuerza + 2 * self.humo_ * (m.ruido(n, n / 2, semilla + 2, 3) - .5))
        a = np.clip(m.rgb(color) * 255 + nivel[..., None] * np.array([1.0, .96, .84], np.float32), 0, 255).astype(np.uint8)
        return np.dstack([a, np.full((n, n), min(254, round(opaco * 255)), np.uint8)])

    def lamina(self, h, nombre, color, opaco, que):
        h.mosaico(nombre, self.humo(color, opaco, semilla=71 + 7 * (len(que) % 5)), self.lado_)

    @property
    def panel(self):
        return mezcla(self.c["ventana"], self.brillo, .035)

    def filete(self, fuerza=1.0, r=0, orilla=0, grueso=1):
        """El hilo de oro que lleva todo alrededor: un poco más vivo arriba, donde le pega la luz."""
        return corona(orilla, r, grueso, [(0, self.oro, min(1, .46 * fuerza)), (.5, self.oro, min(1, .30 * fuerza)), (1, self.oro, min(1, .36 * fuerza))])

    def luz_de_arriba(self, r, orilla=1, fuerza=1.0):
        c, op = self.alto_
        return corona(orilla, r, 1, [(0, c, min(1, op * fuerza)), (.35, c, op * fuerza * .25), (.7, c, 0.0)])

    # ── Teclas ──────────────────────────────────────────────────────────────
    def tecla(self, tono, r=None, sube=0, labio=None, apretado=False, aclara=0.0):
        r = self.radio if r is None else r
        if tono is self.acento:
            return self.dorada(r, apretado, aclara)
        if tono is self.ambar or tono is self.rojo:
            return self.piedra(r, apretado, aclara)
        b, claro = self.brillo, .045 if aclara else 0
        if apretado:
            return [Capa(0, r, [(0, b, .05), (1, b, .11)]), Capa(0, r, [("0px", *self.s(.34)), ("6px", *self.s(0.0))]), self.filete(1.5, r)]
        return [Capa(0, r, [(0, b, .105 + claro), (.5, b, .062 + claro), (1, b, .040 + claro)]), Capa(1, r - 1, [("-8px", self.pie_[0], 0.0), ("-1px", self.pie_[0], self.pie_[1])]),
                self.luz_de_arriba(r - 1), self.filete(1.0 if not aclara else 1.6, r)]

    @staticmethod
    def dorada(r, apretado=False, aclara=0.0):
        """El metal de los botones que mandan."""
        a, b, c = (mezcla(q, BLANCO, aclara) for q in METAL)
        if apretado:
            return [Capa(0, r, [(0, mezcla(c, NEGRO, .14)), (.45, mezcla(b, c, .45)), (1, mezcla(b, a, .30))]), Capa(0, r, [("0px", NEGRO, .34), ("6px", NEGRO, 0.0)]), corona(0, r, 1, [(0, "#5d420f"), (1, "#b8903f")])]
        return [Capa(0, r, [(0, a), (.48, b), (1, c)]), Capa(1, r - 1, [("-5px", NEGRO, 0.0), ("-1px", NEGRO, .20)]), corona(1, r - 1, 1, [(0, BLANCO, .66), (.30, BLANCO, .22), (.6, BLANCO, 0.0)]), corona(0, r, 1, [(0, "#c8a04c"), (1, "#7a571b")])]

    @staticmethod
    def piedra(r, apretado=False, aclara=0.0):
        """El rubí: lo que llama la atención."""
        a, b, c = (mezcla(q, BLANCO, aclara) for q in RUBI)
        if apretado:
            a, b, c = mezcla(c, NEGRO, .1), mezcla(b, c, .5), b
        return [Capa(0, r, [(0, a), (.5, b), (1, c)]), corona(1, r - 1, 1, [(0, BLANCO, .40), (.35, BLANCO, .10), (.6, BLANCO, 0.0)]), corona(0, r, 1, "#7a1710")]

    def principal(self, r):
        """El botón que se aprieta con Intro. Kvantum le pone la misma letra que a los demás: en el oscuro es de hueso, y
        por eso el oro va de tinte."""
        return [Capa(0, r, [(0, self.oro, .34), (1, self.oro, .15)]), Capa(1, r - 1, [("-8px", self.pie_[0], 0.0), ("-1px", self.pie_[0], self.pie_[1] * .8)]), self.luz_de_arriba(r - 1, fuerza=1.5), corona(0, r, 1.4, [(0, METAL[0] if self.oscuro else METAL[1]), (1, METAL[1] if self.oscuro else METAL[2])])]

    def hueco(self, r=8, fondo=None, foco=None):
        """Un campo: tinta adentro y el filete alrededor. Con el teclado puesto, dos aros de oro."""
        capas = [Capa(0, r, fondo or self.hondo_), Capa(0, r, [("0px", *self.s(.26)), ("5px", *self.s(0.0))])]
        if foco:
            return [*capas, corona(0, r, 1.8, (self.marca, .98)), corona(3.2, max(r - 3.2, 0), 1, (self.oro, .38))]
        return [*capas, self.filete(1.05, r)]

    def elegido(self, tono=None, r=None, ancho=30):
        """La fila elegida: el oro entra por la izquierda y se va deshaciendo, con su raya."""
        r = self.radio_lista if r is None else r
        f = .72 if tono not in (None, self.acento) else 1
        return [Capa(0, r, {"dir": "x", "p": [(0, self.oro, .40 * f), (.5, self.oro, .24 * f), (1, self.oro, .15 * f)]}), corona(0, r, 1, {"dir": "x", "p": [(0, self.oro, .62 * f), (1, self.oro, .26 * f)]}),
                Capa((0, 4, ancho - 2.4, 4), 1, self.marca)]

    def aro(self, r, orilla=0):
        return [corona(orilla, r, 1.8, (self.marca, .98))]

    # ── Gotas ───────────────────────────────────────────────────────────────
    @staticmethod
    def gota(k, r, tonos, op=1.0, halo=None, y=0.0, liso=False):
        """Una gota de metal líquido: el foco arriba a la izquierda, el horizonte oscuro y la luz que le rebota abajo.
        `tonos`: brillo, claro, medio y hondo."""
        i, j, q = ident("g"), ident("g"), ident("g")
        a, b, c, d = tonos
        cy = k + y
        s = (f'<g opacity="{op}"><radialGradient id="{i}" cx=".35" cy=".27" r=".86"><stop offset="0" stop-color="{a}"/><stop offset=".20" stop-color="{mezcla(a, b, .55)}"/><stop offset=".46" stop-color="{b}"/><stop offset=".78" stop-color="{c}"/><stop offset="1" stop-color="{d}"/></radialGradient>'
             f'<radialGradient id="{j}" cx=".46" cy=".34" r=".70"><stop offset=".80" stop-color="{b}" stop-opacity="0"/><stop offset=".94" stop-color="{mezcla(a, b, .3)}" stop-opacity=".62"/><stop offset="1" stop-color="{a}" stop-opacity=".30"/></radialGradient>')
        if halo:
            s += f'<radialGradient id="{q}"><stop offset=".55" stop-color="{halo}" stop-opacity=".62"/><stop offset="1" stop-color="{halo}" stop-opacity="0"/></radialGradient><circle cx="{k}" cy="{cy}" r="{min(r + 3.6, k)}" fill="url(#{q})"/>'
        s += f'<ellipse cx="{k}" cy="{cy + r * .13:.2f}" rx="{r + .5:.2f}" ry="{r + .3:.2f}" fill="#000" fill-opacity=".34"/><circle cx="{k}" cy="{cy}" r="{r}" fill="{mezcla(d, NEGRO, .35)}"/><circle cx="{k}" cy="{cy}" r="{r - .6:.2f}" fill="url(#{i})"/><circle cx="{k}" cy="{cy}" r="{r - .6:.2f}" fill="url(#{j})"/>'
        if not liso:
            x1, y1 = k - r * .33, cy - r * .42
            s += f'<ellipse cx="{x1:.2f}" cy="{y1:.2f}" rx="{r * .27:.2f}" ry="{r * .16:.2f}" fill="#fff" fill-opacity=".92" transform="rotate(-34 {x1:.2f} {y1:.2f})"/>'
        return s + "</g>"

    ORO_ = ("#fffaea", "#f0d692", "#b98c3a", "#5e4212")

    def pomo(self, lado=20, estado="normal"):
        k = lado / 2
        tonos = tuple(mezcla(q, "#8f8878", .62) for q in self.ORO_) if estado == "disabled" else (self.ORO_[1], METAL[1], METAL[2], "#4a330d") if estado == "pressed" else self.ORO_
        return self.gota(k, k * .72, tonos, .7 if estado == "disabled" else 1, halo=self.oro if estado in ("focused", "pressed") else None)

    def bola(self, tono, s=16, lado=22, apagada=False, apretada=False, signo=""):
        """Los botones de una ventana: la piedra del sigilo, en su aro; una gota de oro, y una de azogue."""
        k, r = lado / 2, s / 2
        piedra = tono is self.rojo
        tonos = self.azogue_ if tono == "azogue" else self.ORO_ if tono == "oro" else ("#8a8577", "#4c4a45", "#2b2b2c", "#141416")
        if len(tonos) == 3:
            tonos = (tonos[0], mezcla(tonos[0], tonos[1], .55), tonos[1], tonos[2])
        if piedra:
            return self.engaste(k, r, apagada, apretada) + signo
        if apagada:
            tonos = tuple(mezcla(q, self.apagada_, .66) for q in tonos)
        if apretada:
            tonos = (tonos[1], mezcla(tonos[1], tonos[2], .6), mezcla(tonos[2], tonos[3], .4), tonos[3])
        return self.gota(k, r - .3, tonos, .95 if apagada else 1, halo=tonos[1] if signo and not apretada else None) + signo

    def engaste(self, k, r, apagada=False, apretada=False):
        """El rubí tallado, en su aro de oro: como la piedra del sigilo."""
        i, j = ident("e"), ident("e")
        a, b, c = METAL
        p, q, s = RUBI
        if apagada:
            a, b, c, p, q, s = (mezcla(t, self.apagada_, .62) for t in (a, b, c, p, q, s))
        if apretada:
            p, q, s = mezcla(q, s, .4), s, mezcla(s, NEGRO, .3)
        d = (f'<linearGradient id="{i}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{mezcla(a, BLANCO, .35)}"/><stop offset=".45" stop-color="{b}"/><stop offset="1" stop-color="{mezcla(c, NEGRO, .30)}"/></linearGradient>'
             f'<radialGradient id="{j}" cx=".5" cy=".95" r="1"><stop offset="0" stop-color="{mezcla(p, "#ff8f7a", .55)}"/><stop offset=".5" stop-color="{q}"/><stop offset="1" stop-color="{s}"/></radialGradient>')
        d += f'<ellipse cx="{k}" cy="{k + .9}" rx="{r + .4}" ry="{r + .2}" fill="#000" fill-opacity=".34"/><circle cx="{k}" cy="{k}" r="{r - .2}" fill="{mezcla(c, NEGRO, .55)}"/><circle cx="{k}" cy="{k}" r="{r - .8}" fill="url(#{i})"/><circle cx="{k}" cy="{k}" r="{r - 2.0}" fill="{mezcla(s, NEGRO, .55)}"/>'
        g = r - 2.5
        punta = lambda t, z=1.0: f"{k + g * z * math.sin(math.radians(t)):.2f} {k - g * z * math.cos(math.radians(t)):.2f}"
        d += f'<circle cx="{k}" cy="{k}" r="{g}" fill="url(#{j})"/>'
        for t, tono, op in ((0, BLANCO, .34), (60, BLANCO, .10), (120, NEGRO, .20), (180, BLANCO, .16), (240, NEGRO, .12), (300, BLANCO, .24)):      # las caras, desde la mesa hasta el filo
            d += f'<path d="M{punta(t - 30, .46)}L{punta(t - 30)}A{g} {g} 0 0 1 {punta(t + 30)}L{punta(t + 30, .46)}Z" fill="{tono}" fill-opacity="{op * (.4 if apagada else 1)}"/>'
        return d

    def redonda(self, tono, apretada=False):
        """Una tecla redonda, de 40 × 40. Encima lleva su ícono."""
        i, j = ident("q"), ident("q")
        if tono is self.neutro:
            b = self.brillo
            y = (.05, .12) if apretada else (.13, .045)
            return (f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{b}" stop-opacity="{y[0]}"/><stop offset="1" stop-color="{b}" stop-opacity="{y[1]}"/></linearGradient>'
                    f'<linearGradient id="{j}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{self.oro}" stop-opacity=".62"/><stop offset="1" stop-color="{self.oro}" stop-opacity=".34"/></linearGradient>'
                    f'<circle cx="20" cy="20" r="17.4" fill="url(#{i})"/><circle cx="20" cy="20" r="17.4" fill="none" stroke="url(#{j})" stroke-width="1.1"/><path d="M6.4 14.4A14.8 14.8 0 0 1 33.6 14.4" fill="none" stroke="{self.alto_[0]}" stroke-opacity="{min(1, self.alto_[1] * 1.6)}" stroke-width="1"/>')
        a, b, c = METAL
        if apretada:
            a, b, c = c, mezcla(b, c, .5), b
        return (f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset=".48" stop-color="{b}"/><stop offset="1" stop-color="{c}"/></linearGradient><ellipse cx="20" cy="21.4" rx="17.8" ry="17.4" fill="#000" fill-opacity=".30"/>'
                f'<circle cx="20" cy="20" r="17.6" fill="#7a571b"/><circle cx="20" cy="20" r="16.7" fill="url(#{i})"/><path d="M5.8 14.8A15.2 15.2 0 0 1 34.2 14.8" fill="none" stroke="#fff" stroke-opacity="{.15 if apretada else .62}" stroke-width="1.2"/>')

    def tono_boton(self, que):
        return {"close": self.rojo, "maximize": "oro", "restore": "oro", "minimize": "azogue"}.get(que, "tinta")

    def signo(self, que):
        """Lo que enseña un botón de ventana al acercar el puntero: de tinta sobre el metal, de hueso sobre la piedra."""
        guardado = self.signo_color
        if que == "close" or que not in ("maximize", "restore", "minimize"):
            self.signo_color = "#fff3e2"
        d = super().signo(que)
        self.signo_color = guardado
        return d

    # ── Casillas, rieles y avances ──────────────────────────────────────────
    def casilla(self, redondo, marca="", claro=False):
        lleno = marca in ("checked", "lleno")
        i = ident("c")
        a, b, c = METAL
        d = f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset=".48" stop-color="{b}"/><stop offset="1" stop-color="{c}"/></linearGradient>'
        borde = f'stroke="{self.marca if claro or lleno and redondo else self.oro}" stroke-opacity="{.95 if claro or lleno else .62}" stroke-width="1.2"'
        if redondo:
            return d + f'<circle cx="9" cy="9" r="8" fill="{self.hondo_[0]}" fill-opacity="{self.hondo_[1]}"/><circle cx="9" cy="9" r="7.7" fill="none" {borde}/>' + self.palomita(True, "checked" if marca == "lleno" else marca)
        if lleno:
            return d + f'<rect x=".9" y=".9" width="16.2" height="16.2" rx="4.8" fill="#7a571b"/><rect x="1.7" y="1.7" width="14.6" height="14.6" rx="4.1" fill="url(#{i})"/><path d="M3.6 2.6H14.4" stroke="#fff" stroke-opacity=".7" stroke-width="1" stroke-linecap="round"/>' + self.palomita(False, marca)
        return d + f'<rect x=".9" y=".9" width="16.2" height="16.2" rx="4.8" fill="{self.hondo_[0]}" fill-opacity="{self.hondo_[1]}"/><rect x="1.4" y="1.4" width="15.2" height="15.2" rx="4.4" fill="none" {borde}/>' + self.palomita(False, marca)

    def palomita(self, redondo, marca, tinta=TINTA, bajo="#fff3cf"):
        if marca == "checked" and redondo:
            return f'<g transform="translate(9 9)">{self.gota(0, 4.2, self.ORO_)}</g>'
        if marca == "checked":
            d = "M5 9.2L7.9 12.1L13.1 6"
            return "".join(f'<path d="{d}" fill="none" stroke="{q}" stroke-opacity="{o}" stroke-width="{g}" stroke-linecap="round" stroke-linejoin="round" transform="translate(0 {dy})"/>' for q, o, g, dy in ((bajo, .55, 2.2, .9), (tinta, 1, 2.2, 0)))
        return f'<rect x="5" y="7.9" width="8" height="2.2" rx="1.1" fill="{self.marca}"/>' if marca == "tristate" else ""

    def surco(self):
        return [Capa((4, 0, 4, 0), 2, (self.brillo, .05))]

    def rodillo(self, claro=0.0, orilla=3):
        op = .36 if claro == 0 else .58 if claro > 0 else .72
        return [Capa((orilla, 1, orilla, 1), 3, {"dir": "x", "p": [(0, self.oro, op), (1, self.oro, op * .74)]})]

    def lleno(self, tono):
        return [Capa((1, 1, 1, 2), (5, 5, 4, 4), [(0, METAL[0]), (.48, METAL[1]), (1, METAL[2])]), Capa((1, 1, 1, 2), (5, 5, 4, 4), [("1px", BLANCO, .5), ("2.2px", BLANCO, 0.0)])]

    def pestanas(self, h):
        """Las pestañas son las de su barra: la abierta, con el oro encima."""
        for e in ("normal", "focused", "pressed", "toggled"):
            o, r = (1, 2, 1, 2), 8
            if e == "toggled":
                capas = [Capa(o, r, [(0, self.oro, .26), (1, self.oro, .10)]), self.luz_de_arriba(r - 1, suma(o, 1), 1.2), self.filete(1.7, r, o)]
            else:
                k = {"normal": .5, "focused": 1.3, "pressed": .8}[e]
                capas = [Capa(o, r, [(0, self.brillo, .07 * k), (1, self.brillo, .03 * k)]), self.filete({"normal": .45, "focused": 1.0, "pressed": 1.0}[e], r, o)]
            h.marco(f"tab-{e}", capas, 50, 36, 10, centro="")
        h.marco("tab-focus", self.aro(6, (3, 4, 3, 4)), 50, 36, 10, centro="")
        h.marco("tabframe-normal", [Capa(0, 8, (self.brillo, .030)), self.luz_de_arriba(7, 1, .8), self.filete(.8, 8)], 40, 40, 8, centro="")

    def menu(self, h):
        """Un menú: el panel casi sólido, con su filete."""
        s, r, q = 9, 11, 20
        cuerpo = (self.c["ventana"], self.opaco_menu)
        h.marco("menu-shadow", [Capa(s, r, cuerpo), Capa(s + 1, r - 1, [(f"{s + 1}px", self.brillo, .045), (f"{q}px", self.brillo, 0.0)]), self.luz_de_arriba(r - 1, s + 1), self.filete(1.15, r, s)], 90, 90, q, centro=None, extra=self.sombra_fuera(h, s, q, r))
        h.marco("menu-normal", [Capa(1, 0, cuerpo), self.filete(1.15)], None, None, 11, centro=None)
        for lado, (w, hh) in {"top": (10, s), "bottom": (10, s), "left": (s, 10), "right": (s, 10)}.items():
            h.pista(f"menu-shadow-hint-{lado}", w, hh)
        for e in ("pressed", "toggled", "focused"):
            h.marco(f"menuitem-{e}", self.elegido(), 30, 30, 5, centro="")
        h.suelta("menuitem-separator", 20, 9, f'<rect y="4" width="20" height="1" fill="{self.oro}" fill-opacity=".24"/>')
        for e in ("normal", "focused"):
            h.suelta(f"menuitem-tearoff-{e}", 20, 8, f'<rect x="4" y="3" width="12" height="2" rx="1" fill="{self.marca}" fill-opacity=".5"/>')

    def capas_globo(self, s, r):
        return [Capa(s, r, self.c["globo"]), Capa(s + 1, r - 1, [(f"{s + 1}px", self.brillo, .06), (f"{s + 9}px", self.brillo, 0.0)]), self.filete(1.25, r, s)]

    def globo(self, h):
        s, r, W = 6, 8, 60
        capas = self.capas_globo(s, r)
        h.marco("tooltip-shadow", capas, W, W, 15, centro=None, extra=sombra_en_piezas(h, s, 15, r, [(2.6, .5 * self.fuerza, 1.5), (.9, .3 * self.fuerza, 0)], self.color_sombra))
        h.marco("tooltip-normal", [Capa(0, r, self.c["globo"]), self.filete(1.25, r)], 48, 48, 9, centro="")
        for lado, (w, hh) in {"top": (10, s), "bottom": (10, s), "left": (s, 10), "right": (s, 10)}.items():
            h.pista(f"tooltip-shadow-hint-{lado}", w, hh)

    # ── Lo que cambia en las apps ───────────────────────────────────────────
    def pieza_apps(self, h, que):
        self.que_ = ""
        o, b = self.oro, self.brillo
        if que == "boton":
            super().pieza_apps(h, que)
            # La base la dibuja de metal, con la letra que no es: aquí va de tinte.
            quita = [p for p in h.piezas if p.startswith(('<g id="button-default', '<g id="button-toggled'))]
            h.piezas = [p for p in h.piezas if p not in quita]
            manda, tinte = self.dorada(self.radio), self.principal(self.radio)
            if self.oscuro:
                manda, tinte = tinte, manda
            h.marco("button-default", manda, 48, 34, self.margen_boton, centro="")
            h.marco("button-toggled", tinte, 48, 34, self.margen_boton, centro="")
            h.pieza("button-default-indicator", *h.lugar(1, 1), 1, 1)
        elif que == "herramienta":
            h.marco("tbutton-normal", self.tecla(self.neutro, r=6), 40, 28, 6, centro="")
            h.marco("tbutton-focused", [Capa(0, 6, (b, .075)), self.filete(.62, 6)], 40, 28, 6, centro="")
            h.marco("tbutton-pressed", [Capa(0, 6, [(0, o, .12), (1, o, .22)]), self.filete(1.3, 6)], 40, 28, 6, centro="")
            h.marco("tbutton-toggled", [Capa(0, 6, [(0, o, .25), (1, o, .11)]), self.luz_de_arriba(5), self.filete(1.25, 6)], 40, 28, 6, centro="")
            h.marco("tbutton-focus", self.aro(6), 40, 28, 6, centro="")
        elif que == "entrada":
            h.marco("lineedit-normal", self.hueco(8), 44, 34, (9, 8, 9, 8), centro="")
            h.marco("lineedit-focused", self.hueco(8, None, o), 44, 34, (9, 8, 9, 8), centro="")
        elif que == "marco":
            h.marco("common-normal", [self.filete(.75, 5)], 40, 40, 5, centro="")
        elif que == "grupo":
            h.marco("group-normal", [Capa(0, 9, [(0, b, .055), (.4, b, .026), (1, b, .026)]), self.luz_de_arriba(8, 1, .8), self.filete(.72, 9)], 44, 44, 9, centro="")
        elif que == "encabezado":
            for e, op in (("normal", .035), ("focused", .085), ("pressed", .02), ("toggled", .065)):
                h.marco(f"header-{e}", [Capa(0, 0, [(0, b, op + .025), (1, b, op)]), Capa(0, 0, [("-1.05px", o, 0.0), ("-1px", o, .34), (1, o, .34)])], 30, 28, (1, 1, 1, 2), centro="")
            h.suelta("header-separator", 1, 26, f'<rect y="6" width="1" height="14" fill="{o}" fill-opacity=".30"/>')
        elif que == "deslizador":
            h.marco("slider-normal", [Capa(0, 2.4, (b, .13)), corona(0, 2.4, .8, (o, .30))], 5, 40, 2.4, centro="")
            h.marco("slider-toggled", [Capa(0, 2.4, {"dir": "x", "p": [(0, METAL[0]), (.45, METAL[1]), (1, METAL[2])]})], 5, 40, 2.4, centro="")
            h.suelta("slider-tick-normal", 5, 1.2, f'<rect width="5" height="1.2" fill="{o}" fill-opacity=".60"/>')
            for e in ("normal", "focused", "pressed", "disabled"):
                h.suelta(f"slidercursor-{e}", 20, 20, self.pomo(20, e))
        elif que == "avance":
            h.marco("progress-normal", [Capa((0, 2, 0, 2), 4, (b, .11)), corona((0, 2, 0, 2), 4, .8, (o, .24))], 40, 12, 6, centro="")
            for e, k in (("normal", 1), ("focused", 1), ("disabled", 0)):
                # El hilo de azogue: nace en oro viejo y llega encendido a la punta.
                a, z, punta = (METAL[2], METAL[1], "#fff4d2") if k else (mezcla(METAL[2], self.apagada_, .6), mezcla(METAL[1], self.apagada_, .6), mezcla(METAL[1], self.apagada_, .4))
                h.marco(f"progress-pattern-{e}", [Capa((0, 2, 0, 2), 4, {"dir": "x", "p": [("4px", a), ("-9px", z), ("-2px", punta), (1, punta)]}), Capa((1, 2, 1, 2), 3.5, [("2px", BLANCO, .55), ("3.4px", BLANCO, 0.0)])], 40, 12, 6, centro="")
        elif que == "barra":
            h.marco("toolbar-normal", [Capa(0, 0, [("-1.05px", o, 0.0), ("-1px", o, .20), (1, o, .20)])], 40, 40, (0, 0, 0, 2), centro="")
            h.suelta("toolbar-separator", 5, 24, f'<rect x="2" y="5" width="1" height="14" fill="{o}" fill-opacity=".30"/>')
            h.suelta("toolbar-handle", 8, 24, "".join(f'<circle cx="4" cy="{y}" r="1.2" fill="{o}" fill-opacity=".70"/>' for y in (6, 12, 18)))
        elif que == "separador":
            for e, op in (("normal", .20), ("focused", .60), ("pressed", .80)):
                h.suelta(f"splitter-{e}", 2, 40, f'<rect x=".5" width="1" height="40" fill="{o}" fill-opacity="{op}"/>')
                h.suelta(f"splitter-grip-{e}", 2, 26, "".join(f'<rect y="{y}" width="2" height="2" rx="1" fill="{self.marca}" fill-opacity="{op + .2}"/>' for y in (6, 12, 18)))
        elif que == "lista":
            h.marco("itemview-focused", [Capa(0, self.radio_lista, (b, .065))], 30, 30, 5, centro="")
            for e, f in (("pressed", (1, 1)), ("toggled", self.acento)):
                h.marco(f"itemview-{e}", self.elegido(f if e == "toggled" else ("", "")), 30, 30, 5, centro="")
        elif que == "riel":
            h.marco("groove-normal", self.surco(), 12, 40, 6, centro="")
            for e, claro in (("normal", 0.0), ("focused", 0.14), ("pressed", -0.12)):
                h.marco(f"scrollbarslider-{e}", self.rodillo(claro), 12, 40, 6, centro="")
                h.suelta(f"grip-{e}", 11, 11, "")
        else:
            super().pieza_apps(h, que)

    # ── Barra, dock y tarjetas ──────────────────────────────────────────────
    def reflejo(self, p):
        """Las luces de su cielo, a través del vidrio: oro arriba a la izquierda, rubí abajo a la derecha."""
        i, j, q = ident("r"), ident("r"), ident("r")
        f, de = self.luces, (lambda x: 1 - x) if self.de_dia else (lambda x: x)
        luz = lambda k, cx, cy, r, color, op: f'<radialGradient id="{k}" cx="{de(cx):g}" cy="{cy}" r="{r}"><stop offset="0" stop-color="{color}" stop-opacity="{op:.3f}"/><stop offset=".5" stop-color="{color}" stop-opacity="{op * .42:.3f}"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>'
        hoja = f'<linearGradient id="{q}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{self.hoja_[0]}" stop-opacity="{self.hoja_[1]}"/><stop offset=".38" stop-color="{self.hoja_[0]}" stop-opacity="0"/></linearGradient>'
        tapa = lambda k: f'<rect width="200" height="120" fill="url(#{k})"/>'
        if self.que_ == "barra" and p == "north":
            return luz(i, .06, -.2, .36, METAL[1], .30 * f) + luz(j, .97, 1.2, .30, RUBI[1], .20 * f) + tapa(i) + tapa(j)
        if self.que_ in ("barra", "tarjeta", "tarjeta_widget", "globo"):
            return hoja + luz(i, .10, -.10, .78, METAL[1], self.lumbre[0]) + luz(j, 1.0, 1.08, .56, RUBI[1], self.lumbre[1]) + tapa(q) + tapa(i) + tapa(j)
        return ""

    def orilla(self, r, arriba=0.34):
        return [self.luz_de_arriba(r - 1), self.filete(1.05, r)]

    def capas_barra(self):
        return [Capa(0, 0, [("-1.05px", self.oro, 0.0), ("-1px", self.oro, .32), (1, self.oro, .32)], "abajo")]

    def fichas(self, h):
        """El dock es su riel: la app que se usa va en su ventanita de oro, y las abiertas llevan su punto."""
        color = [int(self.oro[i:i + 2], 16) for i in (1, 3, 5)]
        for sitio, o, r, lados in (("", (4, 5, 4, 8), 11, 1), ("north-", (2, 3, 2, 5), 6, 3)):
            mr = (o[0] + r, o[1] + r, o[2] + r, o[3] + r)
            brasa = sombra_en_piezas(h, o, mr, r, [(2.6 if not sitio else 1.6, .55 if self.oscuro else .34, 0)], color)
            for p, op, luz in (("", 0, 0), ("launcher-hover", .5, 0), ("normal", 0, .82), ("hover", .5, 1), ("minimized", 0, .40), ("focus", 1, 1), ("focus-hover", 1.25, 1), ("attention", 1, 1)):
                que, tono = (RUBI[1], RUBI[0]) if p == "attention" else (self.oro, self.oro)
                capas = []
                if p in ("launcher-hover", "hover"):
                    capas = [Capa(o, r, [(0, self.brillo, .11), (1, self.brillo, .05)]), self.filete(.75, r, o)]
                elif op:
                    capas = [Capa(o, r, [(0, que, min(1, .30 * op)), (1, que, min(1, .11 * op))]), self.luz_de_arriba(r - 1, suma(o, 1), 1.2), corona(o, r, 1, [(0, tono, min(1, .74 * op)), (1, tono, min(1, .44 * op))])]
                punto = self.punto(RUBI if p == "attention" else METAL, luz, o[3])
                h.marco((sitio + p).rstrip("-"), capas, 2 * mr[0] + 14, mr[1] + mr[3] + 6, mr, extra=(lambda *q, punto=punto: (brasa(*q) or "") + punto(*q)) if p in ("focus", "focus-hover") else punto)
            h.marco(f"{sitio}progress", [Capa(o, r, (self.oro, .30))], 2 * mr[0] + 14, mr[1] + mr[3] + 6, mr)
            for p in ("normal", ""):
                h.margenes((sitio + p).rstrip("-"), lados, o[1] + (3 if sitio else 4) - (3 if sitio else 0), lados, o[3] + (2 if sitio else 4))
        h.pista("hint-stretch-borders")
        for lado in ("top", "bottom", "left", "right"):
            h.suelta(f"group-expander-{lado}", 8, 8, f'<circle cx="4" cy="4" r="3.4" fill="{METAL[1]}"/><path d="M2.2 4H5.8M4 2.2V5.8" stroke="{TINTA}" stroke-width="1.1"/>')

    def punto(self, tonos, luz, alto):
        """El punto encendido de una app abierta."""
        i = ident("p")

        def pinta(lado, x, y, w, hh):
            if lado != "bottom" or not luz:
                return ""
            r = min(3.8, alto / 2 - .2)
            cx, cy = x + w / 2, y + hh - max(r + .1, alto / 2 - .3)
            centro = mezcla(tonos[0], BLANCO, .25) if self.oscuro else mezcla(tonos[2], NEGRO, .12)
            halo = tonos[1] if self.oscuro else tonos[2]
            return f'<radialGradient id="{i}"><stop offset=".2" stop-color="{halo}" stop-opacity="{.85 * luz}"/><stop offset="1" stop-color="{halo}" stop-opacity="0"/></radialGradient><circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{i})"/><circle cx="{cx}" cy="{cy}" r="{min(1.9, r * .55)}" fill="{centro}" fill-opacity="{luz}"/>'
        return pinta

    def pieza_plasma(self, h, que):
        self.que_ = que
        o, b, c = self.oro, self.brillo, self.c
        if que == "globo":
            self.tarjeta(h, "", 9, 12, c["globo"])
            h.margenes("", 9, 8, 9, 8)
            self.sombra_kwin(h, 9, 28, ((8, .40, 5), (2.5, .26, 2)))
        elif que in ("elegidos", "renglones"):
            h.marco("normal", [], 30, 30, 6)
            h.marco("hover", [Capa(0, 6, (b, .060)), self.filete(.4, 6)], 30, 30, 6)
            if que == "elegidos":
                h.marco("selected", self.elegido(r=6), 30, 30, 6)
                h.marco("selected+hover", [*self.elegido(r=6), Capa(0, 6, (b, .05))], 30, 30, 6)
            else:
                h.marco("pressed", [Capa(0, 6, (o, .16)), self.filete(.8, 6)], 30, 30, 6)
                h.marco("section", [Capa(0, 5, (b, .045))], 30, 30, 6)
                for p in ("normal", "pressed", "section"):
                    h.margenes(p, 6, 5, 6, 5)
                h.suelta("separator", 20, 2, f'<rect width="20" height="1" fill="{o}" fill-opacity=".24"/>')
        elif que == "teclas":
            super().pieza_plasma(h, que)
            quita = [p for p in h.piezas if p.startswith(('<g id="toolbutton-pressed', '<g id="hover'))]
            h.piezas = [p for p in h.piezas if p not in quita]
            h.marco("hover", [Capa(1, self.radio - 1, (b, .06)), self.filete(.9, self.radio)], 48, 34, self.margen_tecla)
            h.marco("toolbutton-pressed", [Capa(0, 6, [(0, o, .24), (1, o, .12)]), self.filete(1.1, 6)], 40, 30, 8)
        elif que == "entradas":
            m_ = (9, 8, 9, 8)
            h.marco("base", self.hueco(8), 44, 34, m_)
            h.marco("hover", [self.filete(1.6, 8)], 44, 34, m_)
            for p in ("focus", "focusframe"):
                h.marco(p, [corona(0, 8, 1.8, (self.marca, .98)), corona(3.2, 4.8, 1, (o, .38))], 44, 34, m_)
            for p in ("base", "hover", "focus", "focusframe"):
                h.margenes(p, 8, 6, 8, 6)
            h.pista("hint-focus-over-base")
        elif que == "cabeceras":
            h.marco("header", [Capa(0, 0, [("-1.05px", o, 0.0), ("-1px", o, .24), (1, o, .24)], "abajo")], 40, 40, (6, 6, 6, 8))
            h.marco("footer", [Capa(0, 0, [("0px", o, .24), ("1px", o, .24), ("1.05px", o, 0.0)], "arriba")], 40, 40, (6, 8, 6, 6))
            h.margenes("", 6, 6, 6, 6)
            h.pista("hint-stretch-borders")
        elif que == "corredera":
            h.marco("groove", [Capa(0, 4, (b, .13)), corona(0, 4, .9, (o, .28))], 30, 17, (4, 4, 4, 5))
            h.marco("groove-highlight", [Capa(0, 4, [(0, METAL[0]), (.48, METAL[1]), (1, METAL[2])]), Capa(1, 3, [("1px", BLANCO, .42), ("4px", BLANCO, 0.0)])], 30, 17, (4, 4, 4, 5))
            for eje in ("horizontal", "vertical"):
                h.suelta(f"{eje}-slider-handle", 22, 22, self.pomo(22))
                h.suelta(f"{eje}-slider-hover", 22, 22, self.pomo(22, "focused"))
                h.suelta(f"{eje}-slider-focus", 26, 26, f'<circle cx="13" cy="13" r="11" fill="none" stroke="{self.marca}" stroke-width="1.6"/>')
                h.suelta(f"{eje}-slider-shadow", 22, 22, "")
            h.pista("hint-handle-size", 22, 22)
            h.pista("hint-stretch-borders")
        elif que == "rodillo":
            for p, op in (("slider", .34), ("mouseover-slider", .60)):
                h.marco(p, [Capa(0, 4, (o, op))], 30, 30, 4)
                for lado in ("left", "right", "top", "bottom"):
                    h.pista(f"{p}-hint-{lado}-inset", 3, 3)
            for eje in ("vertical", "horizontal"):
                h.marco(f"background-{eje}", [Capa(4, 3, (b, .05))], 30, 30, 7)
            h.pista("hint-scrollbar-size", 14, 14)
            h.pista("hint-stretch-borders")
        elif que == "escritorios":
            h.marco("normal", [Capa(0, 3, (b, .05)), self.filete(.7, 3)], 24, 20, 4)
            h.marco("hover", [Capa(0, 3, (b, .10)), self.filete(1.0, 3)], 24, 20, 4)
            h.marco("active", [Capa(0, 3, [(0, o, .40), (1, o, .20)]), self.filete(1.9, 3)], 24, 20, 4)
        elif que == "marcos_p":
            h.marco("sunken", self.hueco(5), 40, 40, 7)
            h.marco("plain", [Capa(0, 5, (b, .04)), self.filete(.5, 5)], 40, 40, 7)
            h.marco("raised", [Capa(0, 6, [(0, b, .085), (1, b, .035)]), self.luz_de_arriba(5), self.filete(.9, 6)], 40, 40, 7)
            for p in ("sunken", "plain", "raised"):
                h.margenes(p, 6, 6, 6, 6)
        elif que in ("medidor", "medidor_v"):
            v = que == "medidor_v"
            medida = (18, 40) if v else (40, 18)
            h.marco("bar-inactive", [Capa(1, 4, (b, .13)), corona(1, 4, .9, (o, .28))], *medida, 5)
            p = [(0, METAL[0]), (.48, METAL[1]), (1, METAL[2])]
            h.marco("bar-active", [Capa(1, 4, {"dir": "x", "p": p} if v else p)], *medida, 5)
            h.pista("hint-bar-size", 11, 11)
            h.pista("hint-stretch-borders")
        elif que == "linea":
            h.suelta("horizontal-line", 40, 2, f'<rect width="40" height="1" fill="{o}" fill-opacity=".26"/>')
            h.suelta("vertical-line", 2, 40, f'<rect width="1" height="40" fill="{o}" fill-opacity=".26"/>')
        elif que == "menubar":
            h.marco("normal", [], 30, 24, 6)
            h.marco("hover", [Capa(0, 5, (b, .07))], 30, 24, 6)
            h.marco("pressed", [Capa(0, 5, (o, .18)), self.filete(.8, 5)], 30, 24, 6)
            for p in ("normal", "hover", "pressed"):
                h.margenes(p, 8, 2, 8, 2)
        else:
            return super().pieza_plasma(h, que)

    def interruptor(self, h):
        """Su interruptor: apagado, una pastilla de tinta; encendido, de metal. La perla corre."""
        h.marco("inactive", [Capa(0, 11, (self.apagada_, .95 if self.oscuro else .30)), Capa(0, 11, [("0px", *self.s(.30)), ("6px", *self.s(0.0))]), self.filete(1.1, 11)], 44, 30, 11)
        h.marco("active", [Capa(0, 11, [(0, METAL[1]), (1, METAL[2])]), Capa(0, 11, [("0px", NEGRO, .22), ("6px", NEGRO, 0.0)]), corona(0, 11, 1, "#7a571b")], 44, 30, 11)
        a, b, c, d = self.perla_
        for n, halo in (("handle", None), ("handle-hover", self.oro), ("handle-pressed", self.oro)):
            h.suelta(n, 22, 22, self.gota(11, 8.2, (a, b, mezcla(b, c, .55), d), halo=halo, liso=True))
        h.suelta("handle-focus", 26, 26, f'<circle cx="13" cy="13" r="11.4" fill="none" stroke="{self.marca}" stroke-width="1.7"/>')
        h.suelta("handle-shadow", 22, 22, "")
        h.pista("hint-bar-size", 46, 22)
        h.pista("hint-stretch-borders")

    def lengueta(self, h):
        for p, mg in (("north", (4, 2, 4, 4)), ("south", (4, 4, 4, 2))):
            abajo = p == "north"
            capas = [Capa(1, 6, [(0, self.oro, .20), (1, self.oro, .09)]), self.filete(.9, 6, 1), Capa((9, 26.4, 9, 1) if abajo else (9, 1, 9, 26.4), 1, self.marca)]
            h.marco(f"{p}-active-tab", capas, 44, 30, (11, 8, 11, 8))
            h.margenes(f"{p}-active-tab", *mg)
        for p in ("west", "east"):
            capas = [Capa(1, 6, {"dir": "x", "p": [(0, self.oro, .24), (1, self.oro, .08)]}), self.filete(.9, 6, 1), Capa((1, 9, 26.4, 9) if p == "east" else (26.4, 9, 1, 9), 1, self.marca)]
            h.marco(f"{p}-active-tab", capas, 30, 44, (8, 11, 8, 11))
            h.margenes(f"{p}-active-tab", 4, 4, 4, 4)
        h.pista("hint-stretch-borders")

    def carrete(self):
        """Lo que gira mientras algo carga: el aro del sigilo, con el azogue corriendo por él. La punta es una gota de
        oro y la cola se va volviendo rubí."""
        d, tramos = [], 34
        for k in range(tramos):
            t = k / (tramos - 1)                     # 0, la punta; 1, el final de la cola
            a = math.radians(-20 - 268 * t)
            tono = mezcla(METAL[0], METAL[1], min(1, t * 2.6)) if t < .40 else mezcla(METAL[1], RUBI[1], (t - .40) / .60)
            d.append(f'<circle cx="{24 + 17 * math.cos(a):.2f}" cy="{24 + 17 * math.sin(a):.2f}" r="{2.9 * (1 - t) ** .8 + .5:.2f}" fill="{tono}" fill-opacity="{(1 - t) ** .75:.2f}"/>')
        punta = math.radians(-14)
        x, y = 24 + 17 * math.cos(punta), 24 + 17 * math.sin(punta)
        return (f'<circle cx="24" cy="24" r="17" fill="none" stroke="{self.oro}" stroke-opacity=".22" stroke-width="1.6"/>{"".join(reversed(d))}<g transform="translate({x - 5:.2f} {y - 5:.2f})">{self.gota(5, 4.4, self.ORO_)}</g>')

    # ── Marcos de ventana ───────────────────────────────────────────────────
    titulo_ = ("#1d1e23", "#15161a")          # el panel, arriba y abajo de la barra del título…
    lumbre_titulo = (0.20, 0.06)              # …y lo que le llega del cielo, de oro y de rubí

    def margen_ventana(self):
        """El oro de su cielo vive en la esquina de arriba: la pieza de en medio se repite."""
        l, a, r, b = super().margen_ventana()
        return l + 70, a, r + 70, b

    def capas_marco(self, activa, p, dentro, R):
        l, a, T = p[0], p[1], dentro[1]
        k, q, r1 = 1 if activa else .45, suma(p, 1), max(R - 1, 0)
        ancho = max(l, 0) + 122
        color, op = self.alto_
        cuerpo = [(f"{a}px", self.titulo_[0], self.opaco + .02), (f"{T}px", self.titulo_[1], self.opaco), (1, self.titulo_[1], self.opaco)]
        izq, der = (METAL[1], RUBI[1]) if not self.de_dia else (RUBI[1], METAL[1])
        luz = lambda o, d: {"dir": "x", "p": [(f"{max(l, 0)}px", izq, o), (f"{max(l, 0) + ancho * .30:.0f}px", izq, o * .48), (f"{ancho}px", izq, 0.0), (f"-{ancho}px", der, 0.0), (f"-{max(l, 0) + ancho * .30:.0f}px", der, d * .48), (f"-{max(l, 0)}px", der, d)]}
        oro, rubi = (q * k for q in self.lumbre_titulo)
        return [Capa(p, R, cuerpo), Capa(p, R, luz(rubi, oro) if self.de_dia else luz(oro, rubi), "arriba", hasta=T), corona(q, r1, 1, [(f"{a + 1}px", color, min(1, op * 1.5)), (f"{a + 16}px", color, 0.0)]),
                corona(p, R, 1, [(f"{a}px", self.oro, .72 if activa else .34), (f"{T + 40}px", self.oro, .46 if activa else .24), (1, self.oro, .46 if activa else .24)])]


class Mercury(Azogue):
    id, clave = "mercury", "Mercury"
    corto = {"es": "mercury", "en": "mercury"}
    nombre = {"es": "Mercury oscuro", "en": "Mercury Dark"}
    descripcion = {"es": "Tinta y vidrio ahumado, con filetes de oro y el sigilo de Alchemia Arcana", "en": "Ink and smoked glass, with gold fillets and the Alchemia Arcana sigil"}
    iconos = "Andromeda-Mercury"
    fondo_vivo = ("org.andromeda.capas", {"Material": "mercury"})
    fondo_fijo = "AndromedaMercury"
    sonidos = "andromeda-mercury"
    terminal_ = dict(fondo="#0b0c0e", texto="#e4dccb", margen=14, opacidad=0.94, cursor_color="#d9b46a",
                     colores=["#24252b", "#f47362", "#8fc79a", "#d9b46a", "#8db7e8", "#d3a6cf", "#8fcfc9", "#d8d0bf", "#7d7768", "#ff9a8a", "#b3e0bb", "#f0dca6", "#b5d2f5", "#e6c6e3", "#b7e6e0", "#fff8e6"])
    c = dict(ventana="#15161a", ventana2="#1c1d22", vista="#0e0f12", vista2="#15161a", cabeza="#1a1b20", cabeza2="#131418", boton="#222329", boton2="#2a2b31", texto="#ede6d6", texto2="#b9b1a1", titulo="#ede6d6",
             sobre_boton="#ede6d6", seleccion="#665431", seleccion2="#3b3424", sobre_seleccion="#fff8e6", globo="#1a1b20", globo2="#101114", sobre_globo="#ede6d6",
             foco="#d9b46a", roce="#d9b46a", activo="#f0dca6", enlace="#8db7e8", visitado="#c9b3e6", mal="#f47362", ojo="#f0b45a", bien="#8fc79a")
    neutro = ("#303138", "#1c1d22")
    filo, borde, marca = METAL[0], "#000000", METAL[1]
    velo, raya, luz, hondo = ("#ffffff", .07), (METAL[1], .22), 0.0, .40
    sombra_menu = ((3.4, .55, 2), (1.2, .35, 0))
    codigo_ = dict(palabra="#d9b46a", funcion="#8db7e8", tipo="#8fcfc9", cadena="#8fc79a", numero="#f0b45a", raro="#d3a6cf")


__all__ = ["METAL", "RUBI", "TINTA", "Azogue", "Mercury"]
