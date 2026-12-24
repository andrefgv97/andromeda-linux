"""Las piezas de un tema, a partir de unas cuantas: la tecla, el hueco, la fila elegida, la perilla
y la superficie. Un tema nuevo cambia esas y ya tiene botones, menús, deslizadores, barra y dock;
lo que quiera hacer distinto lo vuelve a dibujar.
"""

import itertools
import math

from piezas import Capa, cuatro
from tema import Tema, mezcla, sombra_en_piezas

_cuenta = itertools.count()
NEGRO, BLANCO = "#000000", "#ffffff"


def ident(letra="g"):
    return f"{letra}{next(_cuenta)}"


def recorre(pintura, arriba, abajo):
    """Una pintura con medidas en pixeles, recorrida cuando la pieza no toca la orilla."""
    if not isinstance(pintura, list):
        return pintura
    return [(f"{float(p[0][:-2]) + (abajo if p[0].startswith('-') else arriba)}px" if isinstance(p[0], str) else p[0], *p[1:]) for p in pintura]


def mete(capas, orillas):
    """Las mismas capas, metidas hacia adentro por esas orillas."""
    o = cuatro(orillas)
    return [Capa(tuple(a + b for a, b in zip(o, cuatro(c.orilla))), c.radio, recorre(c.pintura, o[1], -o[3]), c.ancla, c.grueso) for c in capas]


def grad(i, a, b, x=False, op=(1, 1)):
    eje = 'x1="0" y1="0" x2="1" y2="0"' if x else 'x1="0" y1="0" x2="0" y2="1"'
    return f'<linearGradient id="{i}" {eje}><stop offset="0" stop-color="{a}" stop-opacity="{op[0]}"/><stop offset="1" stop-color="{b}" stop-opacity="{op[1]}"/></linearGradient>'


class Piel(Tema):
    # Tonos de las piezas que se tocan: (arriba, abajo).
    neutro = ("#6c7079", "#33363c")     # teclas
    acento = ("#5f92e0", "#24559c")     # lo elegido y lo principal
    metal = ("#ead7ac", "#a8854c")      # perillas
    rojo = ("#e0685a", "#9e2a1f")
    ambar = ("#f0b04a", "#a8641c")
    filo = "#ffe1be"                    # la luz que toca los cantos
    borde = "#140a05"                   # la línea de afuera de tarjetas y menús
    marca = "#f0d9b0"                   # aro del teclado, costuras y puntos
    velo = ("#ffe9c8", 0.13)            # lo que se enciende al pasar el puntero
    raya = (NEGRO, 0.46)                # la línea que separa…
    luz = 0.13                          # …y el filo de luz que lleva debajo
    hondo = 0.30                        # qué tan oscuro es el fondo de un hueco
    sombra_, fuerza = NEGRO, 1.0        # de qué color y con cuánta fuerza caen las sombras (en un material claro, menos)
    radio = 6                           # teclas y campos
    radio_lista = 5
    radio_tarjeta = 12
    radio_dock = 14                     # no más: Plasma no deja la barra más delgada que dos de sus esquinas
    sombra_menu = ((3.4, 0.55, 2), (1.2, 0.35, 0))
    sombra_tarjeta = ((14, 0.50, 11), (4, 0.32, 3))
    sombra_dock = ((11, 0.44, 7), (3, 0.30, 2))
    alto_dock = 66
    margen_boton = (9, 7, 9, 8)         # las esquinas de un botón tienen que caber aquí (y en PanelButtonCommand)
    margen_tecla = (9, 8, 9, 9)         # lo mismo, en Plasma
    signo_color, signo_opacidad = "#1a0c05", 0.78

    def s(self, cuanto):
        """Una sombra de esa opacidad, con la fuerza del tema."""
        return self.sombra_, round(min(1, max(0, cuanto * self.fuerza)), 4)

    # ── Las que cambian con cada tema ───────────────────────────────────────
    def tecla(self, tono, r=None, sube=2, labio=None, apretado=False, aclara=0.0):
        """Una tecla de gel: canto oscuro abajo, borde, cuerpo en degradado y brillo partido a la mitad."""
        r = self.radio if r is None else r
        labio = labio or mezcla(tono[1], NEGRO, 0.64)
        a, b = (mezcla(t, BLANCO, aclara) for t in tono)
        if apretado:
            # Se hunde: baja, se oscurece y le cae sombra desde arriba.
            a, b = mezcla(b, NEGRO, 0.28), mezcla(a, NEGRO, 0.18)
            q, p = (r - 1, r - 1, r, r), (r - 2, r - 2, r - 1, r - 1)
            return [Capa((0, sube, 0, 0), q, (self.filo, self.luz)), Capa((0, sube, 0, 1), q, self.s(0.72)), Capa((1, sube + 1, 1, 2), p, [(0, a), (1, b)]),
                    Capa((1, sube + 1, 1, 2), p, [(0, *self.s(0.42)), (f"{sube + 6}px", *self.s(0.0))]),
                    Capa((1, sube + 1, 1, 2), p, [(0.5, BLANCO, 0.0), (0.51, BLANCO, 0.07), (1, BLANCO, 0.02)])]
        return [Capa((0, 1, 0, 0), r, labio), Capa((0, 0, 0, sube), r, self.s(0.78)), Capa((1, 1, 1, sube + 1), r - 1, [(0, a), (1, b)]),
                Capa((1, 1, 1, sube + 1), r - 1, [(f"-{sube + 5}px", *self.s(0.0)), (f"-{sube + 1}px", *self.s(0.26))]),
                Capa((1, 1, 1, sube + 1), r - 1, [("1px", BLANCO, 0.56), ("2px", BLANCO, 0.40), (0.47, BLANCO, 0.13), (0.49, BLANCO, 0.0), (1, BLANCO, 0.0)])]

    def hueco(self, r=5, fondo=None, foco=None):
        """Un hueco en el material: sombra adentro, arriba, y un filo de luz abajo."""
        fondo = fondo or (NEGRO, self.hondo)
        borde = foco or self.s(0.66)
        capas = [Capa((0, 1, 0, 0), r, (self.filo, 0.15)), Capa((0, 0, 0, 1), r, borde), Capa((1, 1, 1, 2), r - 1, fondo),
                 Capa((1, 1, 1, 2), r - 1, [("1px", *self.s(0.50)), ("3px", *self.s(0.20)), ("7px", *self.s(0.0))])]
        if foco:
            capas.insert(3, Capa((1, 1, 1, 2), r - 1, (self.acento[0], 0.55)))
            capas.insert(4, Capa((2, 2, 2, 3), r - 2, fondo))
        return capas

    def elegido(self, tono=None, r=None):
        """La fila elegida de una lista o de un menú."""
        tono, r = tono or self.acento, self.radio_lista if r is None else r
        return [Capa(0, r, mezcla(tono[1], NEGRO, 0.42)), Capa(1, r - 1, [(0, tono[0]), (1, tono[1])]),
                Capa(1, r - 1, [("1px", BLANCO, 0.42), ("2px", BLANCO, 0.30), (0.48, BLANCO, 0.08), (0.50, BLANCO, 0.0), (1, BLANCO, 0.0)])]

    def aro(self, r, orilla=0):
        """El aro de quien tiene el teclado."""
        return [Capa(orilla, r, (self.marca, 0.92), grueso=1.5)]

    def pomo(self, lado=20, estado="normal"):
        """La perilla de un deslizador, de lado × lado."""
        k, i = lado / 2, ident("p")
        r = k * 0.86
        claro = {"focused": 0.14, "pressed": -0.12}.get(estado, 0)
        a, b = self.metal
        t = [mezcla(q, BLANCO if claro >= 0 else NEGRO, abs(claro)) for q in (mezcla(a, BLANCO, 0.45), mezcla(a, b, 0.35), b, mezcla(b, NEGRO, 0.42))]
        osc = mezcla(b, NEGRO, 0.45)
        return (f'<g opacity="{.55 if estado == "disabled" else 1}"><radialGradient id="{i}" cx=".38" cy=".30" r=".78"><stop offset="0" stop-color="{t[0]}"/><stop offset=".45" stop-color="{t[1]}"/><stop offset=".85" stop-color="{t[2]}"/><stop offset="1" stop-color="{t[3]}"/></radialGradient>'
                f'<circle cx="{k}" cy="{k * 1.12}" r="{r}" fill="{NEGRO}" fill-opacity=".38"/><circle cx="{k}" cy="{k}" r="{r}" fill="{mezcla(b, NEGRO, 0.78)}"/><circle cx="{k}" cy="{k}" r="{r - .9}" fill="url(#{i})"/>'
                f'<circle cx="{k}" cy="{k}" r="{r * .54}" fill="none" stroke="{osc}" stroke-opacity=".55"/><circle cx="{k}" cy="{k * 1.07}" r="{r * .54}" fill="none" stroke="{t[0]}" stroke-opacity=".5" stroke-width=".7"/>'
                f'<ellipse cx="{k * .78}" cy="{k * .62}" rx="{r * .40}" ry="{r * .20}" fill="{BLANCO}" fill-opacity=".55" transform="rotate(-24 {k * .78} {k * .62})"/></g>')

    def bola(self, tono, s=16, lado=22, apagada=False, apretada=False, signo=""):
        """Un botón de ventana: gota de gel redonda. `signo`: lo que enseña al acercar el puntero."""
        a, b = tono
        if apagada:
            a, b = mezcla(a, self.c["cabeza2"], 0.55), mezcla(b, mezcla(self.c["cabeza2"], NEGRO, 0.35), 0.55)
        if apretada:
            a, b = mezcla(b, NEGRO, 0.15), mezcla(a, NEGRO, 0.25)
        k, r, i = lado / 2, s / 2, ident("b")
        return (grad(i, a, b) + f'<circle cx="{k}" cy="{k + 1}" r="{r}" fill="{self.filo}" fill-opacity=".16"/><circle cx="{k}" cy="{k}" r="{r}" fill="{mezcla(b, NEGRO, 0.86)}"/><circle cx="{k}" cy="{k}" r="{r - 1}" fill="url(#{i})"/>'
                f'<ellipse cx="{k}" cy="{k + r * 0.52}" rx="{r * 0.62}" ry="{r * 0.34}" fill="{BLANCO}" fill-opacity="{0.10 if apagada else 0.24}"/>'
                f'<path d="M{k - r + 1.4} {k}A{r - 1.4} {r - 1.4} 0 0 1 {k + r - 1.4} {k}Z" fill="{BLANCO}" fill-opacity="{0.0 if apretada else 0.16 if apagada else 0.40}"/>'
                f'<ellipse cx="{k}" cy="{k - r * 0.52}" rx="{r * 0.52}" ry="{r * 0.24}" fill="{BLANCO}" fill-opacity="{0.0 if apretada else 0.16 if apagada else 0.45}"/>' + signo)

    def redonda(self, tono, apretada=False):
        """Una tecla redonda, de 40 × 40."""
        a, b = tono
        if apretada:
            a, b = mezcla(b, NEGRO, 0.28), mezcla(a, NEGRO, 0.18)
        i, y = ident("q"), 20.6 if apretada else 19.4
        brillo = "" if apretada else (f'<path d="M3.4 {y}A16.6 16.6 0 0 1 36.6 {y}Z" fill="{BLANCO}" fill-opacity=".20"/><path d="M5.6 {y - 6.4}A15.8 15.8 0 0 1 34.4 {y - 6.4}" fill="none" stroke="{BLANCO}" stroke-opacity=".5" stroke-width="1.1"/>')
        return (grad(i, a, b) + f'<circle cx="20" cy="21" r="18.6" fill="{self.filo}" fill-opacity=".16"/><circle cx="20" cy="20.4" r="18.6" fill="{NEGRO}" fill-opacity=".78"/><circle cx="20" cy="{y}" r="18" fill="{mezcla(b, NEGRO, 0.62)}"/>'
                f'<circle cx="20" cy="{y}" r="17" fill="url(#{i})"/>{brillo}')

    def tono_boton(self, que):
        """De qué color es cada botón de ventana."""
        return {"close": self.rojo, "maximize": self.acento, "restore": self.acento, "minimize": self.metal}.get(que, self.neutro)

    def superficies(self, h):
        """El material de las ventanas, de las páginas con pestañas y de los menús de las apps."""

    def superficie(self, h, p, color):
        """El centro de una pieza de la barra, el dock, un menú o un aviso."""
        h.marco(p, [Capa(0, 0, color)], 40, 40, 4, solo=("center",))

    def orilla(self, r, arriba=0.34):
        """El canto de una tarjeta: línea de afuera, luz arriba y sombra abajo."""
        return [Capa(0, r, self.borde, grueso=1), Capa(1, r - 1, [("1px", self.filo, arriba), ("2px", self.filo, arriba * 0.4), ("9px", self.filo, 0.0)], "arriba"),
                Capa(1, r - 1, [("-8px", *self.s(0.0)), ("-1px", *self.s(0.32))], "abajo")]

    def hilo(self, orilla, radio, lados=None):
        """La costura de una tarjeta, si el tema lleva."""
        return

    # ── Apps ────────────────────────────────────────────────────────────────
    def pieza_apps(self, h, que):
        c = self.c
        filo, r = self.filo, self.radio
        if que == "ventana":
            self.superficies(h)
        elif que in ("boton", "combo"):
            n = "button" if que == "boton" else "combo"
            for e, k in {"normal": {}, "focused": {"aclara": 0.10}, "pressed": {"apretado": True}, "toggled": {} if que == "boton" else {"aclara": 0.06}}.items():
                h.marco(f"{n}-{e}", self.tecla(self.acento if e == "toggled" and que == "boton" else self.neutro, **k), 48, 34, self.margen_boton, centro="")
            h.marco(f"{n}-focus", self.aro(r, (0, 0, 0, 2)), 48, 34, self.margen_boton, centro="")
            if que == "boton":
                h.marco("button-default", self.tecla(self.acento), 48, 34, self.margen_boton, centro="")
                h.pieza("button-default-indicator", *h.lugar(1, 1), 1, 1)
        elif que == "herramienta":
            h.marco("tbutton-normal", self.tecla(self.neutro, r=5, sube=1), 40, 28, 6, centro="")
            h.marco("tbutton-focused", [Capa(0, 6, self.velo), Capa(0, 6, [("0px", BLANCO, 0.10), (0.5, BLANCO, 0.0)])], 40, 28, 6, centro="")
            for e in ("pressed", "toggled"):
                h.marco(f"tbutton-{e}", self.hueco(5, (NEGRO, 0.26 if e == "toggled" else 0.36)), 40, 28, 6, centro="")
            h.marco("tbutton-focus", self.aro(6), 40, 28, 6, centro="")
        elif que == "entrada":
            h.marco("lineedit-normal", self.hueco(5, c["vista"]), 40, 32, (7, 6, 7, 6), centro="")
            h.marco("lineedit-focused", self.hueco(5, c["vista"], self.acento[0]), 40, 32, (7, 6, 7, 6), centro="")
        elif que == "marco":
            h.marco("common-normal", [Capa((0, 1, 0, 0), 4, (filo, self.luz)), Capa((0, 0, 0, 1), 4, self.s(0.55)), Capa((1, 1, 1, 2), 3, c["vista"]), Capa((1, 1, 1, 2), 3, [("1px", *self.s(0.42)), ("4px", *self.s(0.0))])], 40, 40, 5, centro="")
        elif que == "grupo":
            h.marco("group-normal", [Capa((0, 1, 0, 0), 5, (filo, self.luz * 0.8)), Capa((0, 0, 0, 1), 5, self.s(0.42)), Capa((1, 1, 1, 2), 4, (c["ventana2"], 0.9)), Capa((1, 1, 1, 2), 4, [("1px", *self.s(0.30)), ("4px", *self.s(0.0))])], 40, 40, 6, centro="")
        elif que in ("casilla", "punto"):
            self.casillas(h, que)
        elif que == "foco":
            h.marco("focus", [Capa(0, 2, (self.marca, 0.75), grueso=1.2)], 30, 30, 2, centro=None)
        elif que == "pestana":
            self.pestanas(h)
        elif que == "encabezado":
            for e, op in (("normal", 0.0), ("focused", 0.09), ("pressed", -0.18), ("toggled", 0.05)):
                h.marco(f"header-{e}", [Capa(0, 0, c["cabeza2"]), Capa(0, 0, [("0px", filo, 0.16), ("1px", filo, 0.10), (0.5, filo, 0.02), (1, *self.s(0.14))]),
                                        Capa(0, 0, (self.velo[0], op) if op > 0 else (NEGRO, -op)), Capa(0, 0, [("-2px", *self.s(0.0)), ("-1.9px", *self.raya), ("-1px", *self.raya), ("-0.9px", filo, self.luz)])], 30, 28, (1, 1, 1, 2), centro="")
            h.suelta("header-separator", 1, 26, f'<rect width="1" height="26" fill="{self.raya[0]}" fill-opacity="{self.raya[1]}"/>')
        elif que == "barra":
            h.marco("toolbar-normal", [Capa(0, 0, [("-2px", self.raya[0], 0.0), ("-1.95px", *self.raya), ("-1px", *self.raya), ("-0.95px", filo, self.luz), (1, filo, self.luz)])], 40, 40, (0, 0, 0, 2), centro="")
            h.suelta("toolbar-separator", 5, 24, f'<rect x="1.5" y="3" width="1" height="18" fill="{self.raya[0]}" fill-opacity="{self.raya[1]}"/><rect x="2.5" y="3" width="1" height="18" fill="{filo}" fill-opacity="{self.luz}"/>')
            h.suelta("toolbar-handle", 8, 24, "".join(f'<circle cx="4" cy="{y}" r="1.5" fill="{NEGRO}" fill-opacity=".5"/><circle cx="4" cy="{y + .8}" r="1.1" fill="{filo}" fill-opacity=".25"/>' for y in (6, 12, 18)))
        elif que == "riel":
            h.marco("groove-normal", self.surco(), 13, 40, 6, centro="")
            for e, claro in (("normal", 0.0), ("focused", 0.14), ("pressed", -0.12)):
                h.marco(f"scrollbarslider-{e}", self.rodillo(claro), 13, 40, 6, centro="")
                h.suelta(f"grip-{e}", 11, 11, "".join(f'<rect x="3" y="{y}" width="5" height="1" fill="{NEGRO}" fill-opacity=".45"/><rect x="3" y="{y + 1}" width="5" height="1" fill="{BLANCO}" fill-opacity=".22"/>' for y in (2, 5, 8)))
        elif que == "deslizador":
            x = lambda *p: {"dir": "x", "p": list(p)}
            h.marco("slider-normal", [Capa(0, 3, self.s(0.62)), Capa(1, 2, x((0, mezcla(c["ventana"], NEGRO, 0.62)), (1, mezcla(c["ventana"], NEGRO, 0.22))))], 6, 40, 3, centro="")
            h.marco("slider-toggled", [Capa(0, 3, mezcla(self.acento[1], NEGRO, 0.45)), Capa(1, 2, x((0, self.acento[0]), (1, self.acento[1]))), Capa((1, 1, 3, 1), (1.5, 0, 0, 1.5), (BLANCO, 0.30))], 6, 40, 3, centro="")
            h.suelta("slider-tick-normal", 5, 1, f'<rect width="5" height="1" fill="{self.marca}" fill-opacity=".45"/>')
            for e in ("normal", "focused", "pressed", "disabled"):
                h.suelta(f"slidercursor-{e}", 20, 20, self.pomo(20, e))
        elif que == "avance":
            h.marco("progress-normal", self.hueco(5, self.s(0.34)), 40, 14, 6, centro="")
            for e, tono in (("normal", self.acento), ("focused", self.acento), ("disabled", self.neutro)):
                h.marco(f"progress-pattern-{e}", self.lleno(tono), 40, 14, 6, centro="")
        elif que == "lista":
            h.marco("itemview-focused", [Capa(0, self.radio_lista, self.velo)], 30, 30, 5, centro="")
            for e, tono in (("pressed", tuple(mezcla(t, NEGRO, 0.16) for t in self.acento)), ("toggled", self.acento)):
                h.marco(f"itemview-{e}", self.elegido(tono), 30, 30, 5, centro="")
        elif que == "separador":
            for e, op in (("normal", 0.30), ("focused", 0.50), ("pressed", 0.60)):
                # Dos puntos: el doblez y su filo. Más ancho no cabe el texto de la barra de estado de Archivos,
                # que reserva su lugar según el divisor; Qt deja agarrarlo desde cinco puntos.
                h.suelta(f"splitter-{e}", 2, 40, f'<rect width="1" height="40" fill="{NEGRO}" fill-opacity="{op}"/><rect x="1" width="1" height="40" fill="{filo}" fill-opacity="{self.luz}"/>')
                h.suelta(f"splitter-grip-{e}", 2, 26, "".join(f'<rect y="{y}" width="2" height="2" rx=".6" fill="{self.marca}" fill-opacity=".5"/>' for y in (6, 12, 18)))
        elif que == "menu":
            self.menu(h)
        elif que == "globo":
            self.globo(h)
        elif que == "flechas":
            self.flechas(h)
        elif que == "perilla":
            self.perilla(h)
        elif que == "ventanita":
            h.suelta("titlebar-normal", 40, 26, f'<rect width="40" height="26" fill="{c["cabeza2"]}"/>')
            h.suelta("titlebar-focused", 40, 26, f'<rect width="40" height="26" fill="{c["cabeza"]}"/>')
            for que_ in ("close", "maximize", "restore", "minimize", "shade", "menu"):
                for e in ("normal", "focused", "pressed", "disabled"):
                    h.suelta(f"mdi-{que_}-{e}", 22, 22, self.bola(self.tono_boton(que_), apagada=e == "disabled", apretada=e == "pressed", signo=self.signo(que_) if e != "disabled" else ""))
            for e in ("normal", "pressed", "focused", "disabled", "toggled"):
                h.suelta(f"tab-close-{e}", 15, 15, self.tache(e))
            h.suelta("tab-tear", 2, 30, f'<rect width="1" height="30" fill="{NEGRO}" fill-opacity=".4"/>')
        elif que == "agarre":
            for e, op in (("normal", 0.42), ("focused", 0.75)):
                h.suelta(f"sizegrip-{e}", 13, 13, "".join(f'<path d="M{12 - d} 12L12 {12 - d}" stroke="{self.marca}" stroke-opacity="{op}" stroke-width="1.2"/>' for d in (3, 6, 9)))

    # ── Piezas sueltas ──────────────────────────────────────────────────────
    def surco(self):
        """Por donde corre la barra de desplazamiento (13 de ancho)."""
        return [Capa((2, 0, 2, 0), 4, self.s(0.20)), Capa((2, 0, 2, 0), 4, {"dir": "x", "p": [("2px", *self.s(0.30)), ("5px", *self.s(0.0))]})]

    def rodillo(self, claro=0.0, orilla=2):
        a, b = (mezcla(t, BLANCO if claro >= 0 else NEGRO, abs(claro)) for t in (mezcla(self.neutro[0], self.filo, 0.22), mezcla(self.neutro[1], self.filo, 0.12)))
        o = orilla
        return [Capa((o, 0, o, 0), 4, self.s(0.72)), Capa((o + 1, 1, o + 1, 1), 3, {"dir": "x", "p": [(0.2, a), (0.8, b)]}),
                Capa((o + 1, 1, o + 1, 1), 3, {"dir": "x", "p": [(f"{o + 1}px", BLANCO, 0.40), (f"{o + 4}px", BLANCO, 0.14), (f"{o + 4.3}px", BLANCO, 0.0)]})]

    def lleno(self, tono):
        """Lo que ya avanzó una barra de progreso."""
        return [Capa((1, 1, 1, 2), (5, 5, 4, 4), [(0, tono[0]), (1, tono[1])]), Capa((1, 1, 1, 2), (5, 5, 4, 4), [("1px", BLANCO, 0.52), (0.46, BLANCO, 0.16), (0.50, BLANCO, 0.0), (0.8, BLANCO, 0.0), (1, BLANCO, 0.16)])]

    def casilla(self, redondo, marca="", claro=False):
        """Una casilla o un botón de opción, de 18 × 18. `marca`: "", "checked" o "tristate"."""
        lleno = marca == "checked"
        i, s = ident("c"), ident("c")
        a, b = (mezcla(t, BLANCO, 0.12 if claro else 0) for t in self.acento)
        forma = lambda q, relleno: (f'<circle cx="9" cy="{9 - (0.5 if q else 0)}" r="{8.5 - q}" {relleno}/>' if redondo else f'<rect x="{.5 + q}" y="{.5 + q}" width="{17 - 2 * q}" height="{16 - 2 * q}" rx="{max(4.5 - q, 1)}" {relleno}/>')
        d = grad(i, a, b) + f'<linearGradient id="{s}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity=".55"/><stop offset=".45" stop-color="#000" stop-opacity=".12"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>'
        d += ('<circle cx="9" cy="9.6" r="8.4"' if redondo else '<rect x=".5" y="1.5" width="17" height="16" rx="4.5"') + f' fill="{self.filo}" fill-opacity=".18"/>'
        d += forma(0, f'fill="{NEGRO if not lleno else mezcla(b, NEGRO, 0.62)}" fill-opacity="{.72 if not lleno else 1}"')
        if lleno:
            d += forma(1, f'fill="url(#{i})"') + ('<path d="M2.6 8.4A6.6 6.6 0 0 1 15.4 8.4Z"' if redondo else '<path d="M1.8 8.4V5A3.2 3.2 0 0 1 5 1.8H13A3.2 3.2 0 0 1 16.2 5V8.4Z"') + ' fill="#fff" fill-opacity=".34"/>'
        else:
            d += forma(1, f'fill="{mezcla(self.c["vista"], BLANCO, 0.10 if claro else 0.0)}"') + forma(1, f'fill="url(#{s})"')
        return d + self.palomita(redondo, marca)

    def palomita(self, redondo, marca, tinta="#fff7e6", bajo="#04122b"):
        if marca == "checked":
            return (f'<circle cx="9" cy="9.2" r="3" fill="{NEGRO}" fill-opacity=".45"/><circle cx="9" cy="8.6" r="3" fill="{tinta}"/>' if redondo else
                    f'<path d="M4.8 9.2L7.8 12.3L13.4 5.6" fill="none" stroke="{bajo}" stroke-opacity=".6" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
                    f'<path d="M4.8 8.5L7.8 11.6L13.4 4.9" fill="none" stroke="{tinta}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
        return f'<rect x="5" y="7.6" width="8" height="2.2" rx="1.1" fill="{self.marca}"/>' if marca == "tristate" else ""

    def casillas(self, h, que):
        redondo = que == "punto"
        for marca in ("", "checked", "tristate"):
            if not (redondo and marca == "tristate"):
                for e in ("normal", "focused"):
                    h.suelta(f"{'radio' if redondo else 'checkbox'}{'-' if marca else ''}{marca}-{e}", 18, 18, self.casilla(redondo, marca, e == "focused"))

    def pestanas(self, h):
        c, r, r1, k = self.c, (7, 7, 0, 0), (6, 6, 0, 0), mezcla(self.borde, NEGRO, 0.4)
        alta, baja = mezcla(c["ventana"], self.filo, 0.10), mezcla(c["ventana"], NEGRO, 0.18)
        for e in ("normal", "focused", "pressed", "toggled"):
            if e == "toggled":
                capas = [Capa((0, 1, 0, 0), r, (k, 0.85)), Capa((1, 2, 1, 0), r1, alta), Capa((1, 2, 1, 0), r1, [("2px", self.filo, 0.42), ("3px", self.filo, 0.17), (1, self.filo, 0.02)])]
            else:
                capas = [Capa((0, 2, 0, 1), r, (k, 0.72)), Capa((1, 3, 1, 1), r1, {"normal": baja, "focused": mezcla(baja, alta, 0.55), "pressed": mezcla(baja, NEGRO, 0.25)}[e]),
                         Capa((1, 3, 1, 1), r1, [("3px", self.filo, 0.20), ("4px", self.filo, 0.07), (0.7, *self.s(0.0)), (1, *self.s(0.28))]), Capa(0, 0, [("-1.02px", k, 0.0), ("-1px", k, 0.72)])]
            h.marco(f"tab-{e}", capas, 50, 34, (8, 9, 8, 5), centro="")
        h.marco("tab-focus", self.aro((4, 4, 2, 2), (3, 5, 3, 3)), 50, 34, (8, 9, 8, 5), centro="")
        h.marco("tabframe-normal", [Capa((0, 1, 0, 0), (0, 4, 4, 4), (self.filo, 0.12)), Capa((0, 0, 0, 1), (0, 4, 4, 4), (k, 0.72)), Capa((1, 1, 1, 2), (0, 3, 3, 3), self.panel),
                                    Capa((1, 1, 1, 2), (0, 3, 3, 3), [("1px", self.filo, 0.12), ("2px", self.filo, 0.0)])], 40, 40, 5, centro="")

    @property
    def panel(self):
        """El fondo de la página de una pestaña."""
        return mezcla(self.c["ventana"], self.filo, 0.045)

    def menu(self, h):
        """Un menú de las apps, con su sombra."""
        s, r = 9, 8
        filo = [Capa(s, r, self.borde), Capa(s + 1, r - 1, self.c["ventana"]), Capa(s + 1, r - 1, [(f"{s + 1}px", self.filo, 0.30), (f"{s + 2}px", self.filo, 0.10), (f"{s + 8}px", self.filo, 0.0)])]
        hilo = self.hilo(s + 4, 5)
        h.marco("menu-shadow", filo, None if hilo else 80, None if hilo else 80, 18, centro=None, costura=hilo, extra=sombra_en_piezas(h, s, 18, r, self.sombra_menu))
        h.marco("menu-normal", [Capa(0, 0, self.borde), Capa(1, 0, self.c["ventana"])], None, None, 9, centro=None)
        for lado, (w, hh) in {"top": (10, s), "bottom": (10, s), "left": (s, 10), "right": (s, 10)}.items():
            h.pista(f"menu-shadow-hint-{lado}", w, hh)
        for e in ("pressed", "toggled", "focused"):
            h.marco(f"menuitem-{e}", self.elegido(), 30, 30, 5, centro="")
        h.suelta("menuitem-separator", 20, 9, f'<rect y="4" width="20" height="1" fill="{self.raya[0]}" fill-opacity="{self.raya[1]}"/><rect y="5" width="20" height="1" fill="{self.filo}" fill-opacity="{self.luz}"/>')
        for e in ("normal", "focused"):
            h.suelta(f"menuitem-tearoff-{e}", 20, 8, f'<rect x="4" y="3" width="12" height="2" rx="1" fill="{self.marca}" fill-opacity=".5"/>')

    def capas_globo(self, s, r):
        """La plaquita del globo de ayuda."""
        a, b = self.c["globo"], self.c["globo2"]
        return [Capa(s, r, mezcla(b, NEGRO, 0.70)), Capa(s + 1, r - 1, [(0.1, mezcla(a, BLANCO, 0.35)), (0.5, a), (0.9, b)]), Capa(s + 1, r - 1, [(f"{s + 1}px", BLANCO, 0.75), (f"{s + 2}px", BLANCO, 0.0)])]

    def globo(self, h):
        s, r, W = 6, 5, 60
        capas = self.capas_globo(s, r)
        h.marco("tooltip-shadow", capas, W, W, 12, centro=None, extra=sombra_en_piezas(h, s, 12, r, [(2.4, 0.5, 1.5), (0.9, 0.3, 0)]))
        h.marco("tooltip-normal", [Capa(x.orilla - s, max(x.radio, 0), x.pintura) for x in capas], W - 2 * s, W - 2 * s, 6, centro="")
        for lado, (w, hh) in {"top": (10, s), "bottom": (10, s), "left": (s, 10), "right": (s, 10)}.items():
            h.pista(f"tooltip-shadow-hint-{lado}", w, hh)

    def flechas(self, h):
        t = self.c["texto"]
        claro = {"normal": (t, .92), "focused": (mezcla(t, BLANCO, 0.5), 1), "pressed": (mezcla(t, BLANCO, 0.5), 1), "toggled": (self.c["sobre_seleccion"], 1), "disabled": (self.c["texto2"], .45)}
        caminos = {"up": "M2 7.4L5.5 3.8L9 7.4", "down": "M2 3.8L5.5 7.4L9 3.8", "left": "M7.2 2L3.6 5.5L7.2 9", "right": "M3.8 2L7.4 5.5L3.8 9", "plus": "M5.5 1.8V9.2M1.8 5.5H9.2", "minus": "M1.8 5.5H9.2"}
        for base in ("arrow", "tree", "menuitem", "combo", "flat-arrow"):
            for lado, d in caminos.items():
                if base == "tree" and lado not in ("plus", "minus") or base == "menuitem" and lado not in ("left", "right") or base == "combo" and lado != "down":
                    continue
                if base == "tree":
                    d = caminos["right" if lado == "plus" else "down"]
                for e, (color, op) in claro.items():
                    if base in ("combo", "arrow") and e != "disabled":
                        color = self.c["sobre_boton"]
                    h.suelta(f"{base}-{lado}-{e}", 11, 11, (f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".55" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" transform="translate(0 -.9)"/>' if self.oscuro else "")
                             + f'<path d="{d}" fill="none" stroke="{color}" stroke-opacity="{op}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')

    def perilla(self, h):
        a, b = self.metal
        osc, i, j = mezcla(b, NEGRO, 0.72), ident("w"), ident("w")
        vuelta = lambda de, a_, r1, r2, paso, color, op, g: "".join(f'<path d="M{50 + r1 * math.cos(t):.2f} {50 + r1 * math.sin(t):.2f}L{50 + r2 * math.cos(t):.2f} {50 + r2 * math.sin(t):.2f}" stroke="{color}" stroke-opacity="{op}" stroke-width="{g}"/>' for t in (math.radians(q) for q in range(de, a_, paso)))
        h.suelta("dial", 100, 100, f'<radialGradient id="{i}" cx=".36" cy=".28" r=".85"><stop offset="0" stop-color="{mezcla(a, BLANCO, 0.45)}"/><stop offset=".5" stop-color="{mezcla(a, b, 0.4)}"/><stop offset="1" stop-color="{mezcla(b, NEGRO, 0.35)}"/></radialGradient>'
                 f'<radialGradient id="{j}" cx=".5" cy=".9" r="1"><stop offset="0" stop-color="{mezcla(a, BLANCO, 0.2)}"/><stop offset="1" stop-color="{b}"/></radialGradient>'
                 f'<circle cx="50" cy="53" r="37" fill="#000" fill-opacity=".45"/><circle cx="50" cy="50" r="37" fill="{osc}"/><circle cx="50" cy="50" r="36" fill="url(#{i})"/>{vuelta(0, 360, 31, 35.5, 9, osc, .55, 1.5)}'
                 f'<circle cx="50" cy="50" r="28" fill="{mezcla(b, NEGRO, 0.5)}"/><circle cx="50" cy="50" r="27" fill="url(#{j})"/>')
        h.suelta("dial-notches", 100, 100, vuelta(-240, 61, 41, 47, 30, self.marca, .7, 1.6))
        h.suelta("dial-handle", 20, 20, f'<circle cx="10" cy="10" r="5" fill="{osc}"/><circle cx="10" cy="10.8" r="4" fill="{self.acento[0]}"/>')

    def signo(self, que):
        k = f'fill="none" stroke="{self.signo_color}" stroke-opacity="{self.signo_opacidad}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"'
        return {"close": f'<path d="M8.5 8.5L13.5 13.5M13.5 8.5L8.5 13.5" {k}/>', "maximize": f'<path d="M11 8V14M8 11H14" {k}/>', "restore": f'<path d="M8.4 9.2H12.8V13.6" {k}/><path d="M8.4 9.2V13.6H12.8" {k}/>',
                "minimize": f'<path d="M8 11H14" {k}/>', "shade": f'<path d="M8.2 12.4L11 9.6L13.8 12.4" {k}/>', "menu": f'<path d="M8.4 9.5H13.6M8.4 12.5H13.6" {k}/>',
                "keepabove": f'<path d="M8.2 12L11 9.2L13.8 12" {k}/>', "keepbelow": f'<path d="M8.2 10L11 12.8L13.8 10" {k}/>', "alldesktops": f'<circle cx="11" cy="11" r="2.2" fill="{self.signo_color}" fill-opacity="{self.signo_opacidad}"/>',
                "help": f'<path d="M9.2 9.4A1.9 1.9 0 1 1 11.6 11.1C11.1 11.3 11 11.6 11 12.1M11 14.2V14.3" {k}/>'}.get(que, "")

    def tache(self, e):
        fondo = {"focused": f'<circle cx="7.5" cy="7.5" r="7" fill="{mezcla(*self.rojo, 0.5)}"/><path d="M1.6 7.2A5.9 5.9 0 0 1 13.4 7.2Z" fill="#fff" fill-opacity=".3"/>', "pressed": f'<circle cx="7.5" cy="7.5" r="7" fill="{mezcla(self.rojo[1], NEGRO, 0.2)}"/>'}.get(e, "")
        op = {"disabled": .3, "normal": .62, "toggled": .85}.get(e, 1)
        return f'{fondo}<path d="M5 5L10 10M10 5L5 10" fill="none" stroke="{BLANCO if fondo else self.c["texto"]}" stroke-opacity="{op}" stroke-width="1.6" stroke-linecap="round"/>'

    # ── Barra, dock, menús y avisos ─────────────────────────────────────────
    def tarjeta(self, h, p, r, margen, color, hilo=None, arriba=0.34, orilla=None):
        """Una tarjeta de Plasma: canto, costura si lleva, material en medio y su silueta para recortar."""
        h.marco(p, self.orilla(r, arriba) if orilla is None else orilla, None if hilo else 2 * cuatro(margen)[0] + 40, None if hilo else 2 * cuatro(margen)[1] + 40, margen, centro=None, costura=hilo)
        self.superficie(h, p, color)
        h.marco(f"mask-{p}" if p else "mask", [Capa(0, r, NEGRO)], 2 * cuatro(margen)[0] + 40, 2 * cuatro(margen)[1] + 40, margen)

    def barra_arriba(self, h):
        """La barra pegada al borde de arriba: solo lleva canto abajo."""
        k = mezcla(self.borde, NEGRO, 0.4)
        self.tarjeta(h, "north", 0, 10, self.c["cabeza"], self.hilo(4, 4, ("bottom",)), orilla=[Capa(0, 0, [("-6px", *self.s(0.0)), ("-1.05px", *self.s(0.30)), ("-1px", k, 0.95)])])

    def punto_abierta(self, ancho, fuerza, sube):
        """La luz bajo una app abierta."""
        def pinta(lado, x, y, w, hh):
            if lado != "bottom" or not ancho:
                return ""
            cx, cy = x + w / 2, y + hh - sube
            q = min(3.7, sube)                       # el resplandor no se sale de su pieza
            return (f'<rect x="{cx - ancho / 2 - 2.5}" y="{cy - q}" width="{ancho + 5}" height="{2 * q}" rx="{q}" fill="{self.marca}" fill-opacity="{0.20 * fuerza}"/>'
                    f'<rect x="{cx - ancho / 2}" y="{cy - 1.6}" width="{ancho}" height="3.2" rx="1.6" fill="{mezcla(self.marca, BLANCO, 0.4)}" fill-opacity="{fuerza}"/>')
        return pinta

    def ficha(self, tono, r, **k):
        """La tecla que lleva debajo cada ícono del dock."""
        return self.tecla(tono, r=r, **k)

    def fichas(self, h):
        """Cada ícono del dock va sobre una tecla; un punto de luz abajo dice que está abierto. En la
        barra de arriba, que es delgada, la tecla casi la llena."""
        for sitio, o, m, sube, lados, r in (("", (6, 8, 6, 10), (17, 19, 17, 23), 4.9, 1, 9), ("north-", (2, 3, 2, 5), (9, 10, 9, 14), 2.4, 3, 5)):
            for p, tono, ancho, fuerza, k in (("", self.neutro, 0, 0, {}), ("launcher-hover", self.neutro, 0, 0, {"aclara": .14}), ("normal", self.neutro, 5, .95, {}), ("hover", self.neutro, 5, 1, {"aclara": .14}),
                                              ("minimized", self.neutro, 5, .45, {}), ("focus", self.acento, 18, 1, {}), ("focus-hover", self.acento, 18, 1, {"aclara": .1}), ("attention", self.ambar, 5, 1, {})):
                h.marco((sitio + p).rstrip("-"), mete(self.ficha(tono, r, **k), o), 60, 60, m, extra=self.punto_abierta(ancho, fuerza, sube))
            h.marco(f"{sitio}progress", mete([Capa((2, 1, 2, 4), r - 2, (self.acento[0], 0.45))], o), 60, 60, m)
            for p in ("normal", ""):
                h.margenes((sitio + p).rstrip("-"), lados, o[1] + (4 if sitio else 5) - (3 if sitio else 0), lados, o[3] + (2 if sitio else 6))
        h.pista("hint-stretch-borders")
        for lado in ("top", "bottom", "left", "right"):
            h.suelta(f"group-expander-{lado}", 8, 8, f'<circle cx="4" cy="4" r="3.4" fill="{mezcla(self.borde, NEGRO, 0.2)}"/><path d="M2.2 4H5.8M4 2.2V5.8" stroke="{self.marca}" stroke-width="1.1"/>')

    def pieza_plasma(self, h, que):
        c, filo = self.c, self.filo
        velo = lambda r: [Capa(0, r, self.velo)]
        if que == "barra":
            for p in ("", "south"):
                self.tarjeta(h, p, self.radio_dock, max(14, self.radio_dock), c["cabeza2"], self.hilo(5, self.radio_dock - 5))
            self.barra_arriba(h)
            for p in ("", "north", "south"):
                h.margenes(p, 4, 4, 4, 4)
            h.margenes("thick", 6, 6, 6, 6)
            h.suelta("thick-center", 4, 4, "")
            self.sombra_kwin(h, self.radio_dock, 30, self.sombra_dock)
        elif que in ("tarjeta", "tarjeta_widget"):
            self.tarjeta(h, "", self.radio_tarjeta, self.radio_tarjeta + 4, c["cabeza2"], self.hilo(6, self.radio_tarjeta - 5))
            h.margenes("", 13, 13, 13, 13)
            self.sombra_kwin(h, self.radio_tarjeta, 38, self.sombra_tarjeta)
        elif que == "globo":
            self.tarjeta(h, "", 9, 12, c["cabeza2"], arriba=0.28)
            h.margenes("", 9, 9, 9, 9)
            self.sombra_kwin(h, 9, 28, ((9, 0.46, 6), (2.5, 0.3, 2)))
        elif que == "fichas":
            self.fichas(h)
        elif que in ("elegidos", "renglones"):
            h.marco("normal", [], 30, 30, 6)
            h.marco("hover", velo(6), 30, 30, 6)
            if que == "elegidos":
                h.marco("selected", self.elegido(r=6), 30, 30, 6)
                h.marco("selected+hover", self.elegido(tuple(mezcla(x, BLANCO, 0.10) for x in self.acento), 6), 30, 30, 6)
            else:
                h.marco("pressed", self.hueco(4, self.s(0.24)), 30, 30, 6)
                h.marco("section", [Capa(0, 5, self.s(0.16))], 30, 30, 6)
                for p in ("normal", "pressed", "section"):
                    h.margenes(p, 6, 5, 6, 5)
                h.suelta("separator", 20, 2, f'<rect width="20" height="1" fill="{self.raya[0]}" fill-opacity="{self.raya[1]}"/><rect y="1" width="20" height="1" fill="{filo}" fill-opacity="{self.luz}"/>')
        elif que == "teclas":
            m = self.margen_tecla
            for p, k in (("normal", {}), ("pressed", {"apretado": True})):
                h.marco(p, self.tecla(self.neutro, **k), 48, 34, m)
                h.margenes(p, 8, 6, 8, 7)
            # Para los widgets de Andromeda: el botón principal y los redondos.
            for p, tono, k in (("principal-normal", self.acento, {}), ("principal-pressed", self.acento, {"apretado": True})):
                h.marco(p, self.tecla(tono, **k), 48, 34, m)
            for p, tono in (("", self.neutro), ("principal-", self.acento)):
                for e in ("normal", "pressed"):
                    h.suelta(f"redondo-{p}{e}", 40, 40, self.redonda(tono, e == "pressed"))
            h.marco("hover", [Capa((1, 1, 1, 3), self.radio - 1, (BLANCO, 0.12))], 48, 34, m)
            h.marco("focus", self.aro(self.radio, (0, 0, 0, 2)), 48, 34, m)
            h.marco("shadow", [], 48, 34, m)
            h.marco("toolbutton-hover", velo(6), 40, 30, 8)
            h.marco("toolbutton-pressed", self.hueco(5, self.s(0.30)), 40, 30, 8)
            h.marco("toolbutton-focus", self.aro(6), 40, 30, 8)
            for p in ("toolbutton-hover", "toolbutton-pressed", "toolbutton-focus"):
                h.margenes(p, 6, 5, 6, 5)
        elif que == "entradas":
            h.marco("base", self.hueco(5, c["vista"]), 40, 32, 7)
            for p, op, g in (("hover", 0.7, 1), ("focus", 1.0, 2), ("focusframe", 1.0, 2)):
                h.marco(p, [Capa((0, 0, 0, 1), 5, (self.acento[0], op), grueso=g)], 40, 32, 7)
            for p in ("base", "hover", "focus", "focusframe"):
                h.margenes(p, 7, 6, 7, 6)
            h.pista("hint-focus-over-base")
        elif que == "cabeceras":
            k, op = self.raya
            h.marco("header", [Capa(0, 0, [("-2px", k, 0.0), ("-1.95px", k, op), ("-1px", k, op), ("-0.95px", filo, self.luz), (1, filo, self.luz)], "abajo")], 40, 40, (6, 6, 6, 8))
            h.marco("footer", [Capa(0, 0, [("0px", k, op), ("1px", k, op), ("1.05px", filo, self.luz), ("2px", filo, self.luz), ("2.05px", filo, 0.0)], "arriba")], 40, 40, (6, 8, 6, 6))
            h.margenes("", 6, 6, 6, 6)
            h.pista("hint-stretch-borders")
        elif que == "menubar":
            h.marco("normal", [], 30, 24, 6)
            h.marco("hover", velo(5), 30, 24, 6)
            h.marco("pressed", self.hueco(4, self.s(0.32)), 30, 24, 6)
            for p in ("normal", "hover", "pressed"):
                h.margenes(p, 8, 2, 8, 2)
        elif que == "interruptor":
            self.interruptor(h)
        elif que == "corredera":
            h.marco("groove", [Capa((0, 1, 0, 0), 4, (filo, self.luz + .05)), Capa((0, 0, 0, 1), 4, self.s(0.70)), Capa((1, 1, 1, 2), 3, mezcla(c["ventana"], NEGRO, 0.55)), Capa((1, 1, 1, 2), 3, [("1px", *self.s(0.5)), ("4px", *self.s(0.0))])], 30, 17, (4, 4, 4, 5))
            a, b = self.acento
            h.marco("groove-highlight", [Capa((0, 0, 0, 1), 4, mezcla(b, NEGRO, 0.5)), Capa((1, 1, 1, 2), 3, [(0, mezcla(a, BLANCO, 0.12)), (1, b)]), Capa((1, 1, 1, 2), 3, [("1px", BLANCO, 0.42), ("4px", BLANCO, 0.18), ("4.2px", BLANCO, 0.0)])], 30, 17, (4, 4, 4, 5))
            for eje in ("horizontal", "vertical"):
                h.suelta(f"{eje}-slider-handle", 22, 22, self.pomo(22))
                h.suelta(f"{eje}-slider-hover", 22, 22, self.pomo(22, "focused"))
                h.suelta(f"{eje}-slider-focus", 26, 26, f'<circle cx="13" cy="13" r="11.6" fill="none" stroke="{self.marca}" stroke-width="1.6"/>')
                h.suelta(f"{eje}-slider-shadow", 22, 22, "")
            h.pista("hint-handle-size", 22, 22)
            h.pista("hint-stretch-borders")
        elif que == "rodillo":
            # La misma pieza sirve acostada: por eso el degradado va de arriba a abajo y es suave.
            for p, claro in (("slider", 0.0), ("mouseover-slider", 0.16)):
                a, b = (mezcla(mezcla(t, filo, 0.18), BLANCO, claro) for t in self.neutro)
                h.marco(p, [Capa(0, 4, self.s(0.66)), Capa(1, 3, mezcla(a, b, 0.42)), Capa(1, 3, [("1px", BLANCO, 0.34), ("2px", BLANCO, 0.0)]), Capa(1, 3, {"dir": "x", "p": [("1px", BLANCO, 0.30), ("4px", BLANCO, 0.08), ("4.2px", BLANCO, 0.0)]})], 30, 30, 4)
                for lado in ("left", "right", "top", "bottom"):
                    h.pista(f"{p}-hint-{lado}-inset", 3, 3)
            for eje in ("vertical", "horizontal"):
                h.marco(f"background-{eje}", [Capa(3, 4, self.s(0.16))], 30, 30, 7)
            h.pista("hint-scrollbar-size", 14, 14)
            h.pista("hint-stretch-borders")
        elif que == "marcas":
            h.suelta("checkbox", 18, 18, self.palomita(False, "checked"))
            h.suelta("radiobutton", 18, 18, self.palomita(True, "checked"))
        elif que == "radio":
            h.suelta("normal", 18, 18, self.casilla(True))
            h.suelta("checked", 18, 18, self.casilla(True, "lleno"))
            h.suelta("symbol", 18, 18, self.palomita(True, "checked"))
            h.suelta("hover", 18, 18, f'<circle cx="9" cy="8.5" r="8" fill="none" stroke="{self.acento[0]}" stroke-width="1.2"/>')
            h.suelta("focus", 22, 22, f'<circle cx="11" cy="10.6" r="10" fill="none" stroke="{self.marca}" stroke-width="1.5"/>')
            h.suelta("shadow", 18, 18, "")
            h.pista("hint-size", 18, 18)
        elif que in ("medidor", "medidor_v"):
            v = que == "medidor_v"
            h.marco("bar-inactive", self.hueco(4, self.s(0.34)), *((18, 40) if v else (40, 18)), 5)
            a, b = self.acento
            h.marco("bar-active", [Capa((1, 1, 1, 2), 4, [(0, mezcla(a, BLANCO, 0.10)), (1, b)]), Capa((1, 1, 1, 2), 4, {"dir": "x", "p": [("1px", BLANCO, 0.42), ("5px", BLANCO, 0.18), ("5.2px", BLANCO, 0.0)]} if v else [("1px", BLANCO, 0.42), ("5px", BLANCO, 0.18), ("5.2px", BLANCO, 0.0)])], *((18, 40) if v else (40, 18)), 5)
            h.pista("hint-bar-size", 11, 11)
            h.pista("hint-stretch-borders")
        elif que == "lengueta":
            self.lengueta(h)
        elif que == "escritorios":
            h.marco("normal", self.hueco(3, self.s(0.30)), 24, 20, 4)
            h.marco("hover", self.hueco(3, self.s(0.12)), 24, 20, 4)
            h.marco("active", self.elegido(r=4), 24, 20, 4)
        elif que == "marcos_p":
            h.marco("sunken", self.hueco(5, self.s(0.18)), 40, 40, 7)
            h.marco("plain", [Capa(0, 5, self.s(0.12))], 40, 40, 7)
            h.marco("raised", [Capa((0, 1, 0, 0), 6, self.s(0.40)), Capa((0, 0, 0, 1), 6, self.borde), Capa((1, 1, 1, 2), 5, mezcla(c["cabeza2"], filo, 0.08)), Capa((1, 1, 1, 2), 5, [("1px", filo, 0.32), ("2px", filo, 0.10), ("8px", filo, 0.0)])], 40, 40, 7)
            for p in ("sunken", "plain", "raised"):
                h.margenes(p, 6, 6, 6, 6)
        elif que == "linea":
            k, op = self.raya
            h.suelta("horizontal-line", 40, 2, f'<rect width="40" height="1" fill="{k}" fill-opacity="{op}"/><rect y="1" width="40" height="1" fill="{filo}" fill-opacity="{self.luz}"/>')
            h.suelta("vertical-line", 2, 40, f'<rect width="1" height="40" fill="{k}" fill-opacity="{op}"/><rect x="1" width="1" height="40" fill="{filo}" fill-opacity="{self.luz}"/>')
        elif que == "carrete":
            h.suelta("busywidget", 48, 48, self.carrete())
            h.suelta("22-22-busywidget", 22, 22, f'<g transform="scale({22 / 48})">{self.carrete()}</g>')
            h.suelta("16-16-busywidget", 16, 16, f'<g transform="scale({16 / 48})">{self.carrete()}</g>')
            h.pista("hint-rotation-angle", 6, 6)
        elif que == "placa":
            return self.placa(h)
        else:
            return False

    def placa(self, h):
        """La placa de metal de los medidores, si el tema tiene."""
        return False

    def interruptor(self, h):
        """Un interruptor: canal hundido y una perilla que corre."""
        riel = lambda tono, borde: [Capa((0, 1, 0, 0), 10, (self.filo, self.luz + .05)), Capa((0, 0, 0, 1), 10, borde), Capa((1, 1, 1, 2), 9, tono), Capa((1, 1, 1, 2), 9, [("1px", *self.s(0.46)), ("8px", *self.s(0.0))])]
        a, b = self.acento
        h.marco("inactive", riel(mezcla(self.c["ventana"], NEGRO, 0.45), self.s(0.7)), 44, 30, 11)
        h.marco("active", riel([(0, b), (1, a)], mezcla(b, NEGRO, 0.5)), 44, 30, 11)
        for n, e in (("handle", "normal"), ("handle-hover", "focused"), ("handle-pressed", "pressed")):
            h.suelta(n, 22, 22, self.pomo(22, e))
        h.suelta("handle-focus", 26, 26, f'<circle cx="13" cy="13" r="11.6" fill="none" stroke="{self.marca}" stroke-width="1.6"/>')
        h.suelta("handle-shadow", 22, 22, "")
        h.pista("hint-bar-size", 46, 22)
        h.pista("hint-stretch-borders")

    def lengueta(self, h):
        """La pestaña abierta en un menú: una muesca con su barrita de luz."""
        a = self.acento[0]
        for p, m in (("north", (4, 2, 4, 4)), ("south", (4, 4, 4, 2))):
            abajo = p == "north"
            capas = [Capa((1, 1, 1, 1), 4, self.s(0.15)), Capa((6, 26, 6, 1) if abajo else (6, 1, 6, 26), 1.5, [(0, mezcla(a, BLANCO, 0.20)), (1, a)])]
            h.marco(f"{p}-active-tab", capas, 40, 30, (8, 6, 8, 5) if abajo else (8, 5, 8, 6))
            h.margenes(f"{p}-active-tab", *m)
        for p in ("west", "east"):
            capas = [Capa(1, 4, self.s(0.15)), Capa((26, 6, 1, 6) if p == "west" else (1, 6, 26, 6), 1.5, a)]
            h.marco(f"{p}-active-tab", capas, 30, 40, (6, 8, 5, 8) if p == "west" else (5, 8, 6, 8))
            h.margenes(f"{p}-active-tab", 4, 4, 4, 4)
        h.pista("hint-stretch-borders")

    def carrete(self):
        """Lo que gira mientras algo carga: un carrete de cinta (48 × 48)."""
        a, b = self.metal
        i = ident("r")
        ojos = "".join(f'<path d="M24 24" transform="rotate({q} 24 24)"/><path transform="rotate({q} 24 24)" d="M24 7.5A16.5 16.5 0 0 1 33.6 10.6L28.4 18A7.4 7.4 0 0 0 24 16.6A7.4 7.4 0 0 0 19.6 18L14.4 10.6A16.5 16.5 0 0 1 24 7.5Z" fill="{mezcla(b, NEGRO, 0.82)}" fill-opacity=".9"/>' for q in (0, 120, 240))
        return (f'<radialGradient id="{i}" cx=".38" cy=".30" r=".85"><stop offset="0" stop-color="{mezcla(a, BLANCO, 0.45)}"/><stop offset=".5" stop-color="{mezcla(a, b, 0.4)}"/><stop offset="1" stop-color="{mezcla(b, NEGRO, 0.30)}"/></radialGradient>'
                f'<circle cx="24" cy="24.8" r="22" fill="{NEGRO}" fill-opacity=".35"/><circle cx="24" cy="24" r="22" fill="{mezcla(b, NEGRO, 0.75)}"/><circle cx="24" cy="24" r="21" fill="url(#{i})"/>{ojos}'
                f'<circle cx="24" cy="24" r="5" fill="{mezcla(b, NEGRO, 0.6)}"/><circle cx="24" cy="24" r="3.4" fill="{a}"/><path d="M24 20.6V23M21 25.8L23.1 24.6M27 25.8L24.9 24.6" stroke="{mezcla(b, NEGRO, 0.7)}" stroke-width="1.2" stroke-linecap="round"/>')
