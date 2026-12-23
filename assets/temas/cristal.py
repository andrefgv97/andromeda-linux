"""Cristal brillante: vidrio grueso y frío, con reflejos, y controles como gotas de agua.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math

from pieles import ident, mezcla
from vidrio import BLANCO, NEGRO, Capa, Vidrio, corona, suma

MAR = "#06284a"                         # el azul hondo: la tinta y las sombras
AGUA = "#38c6f4"                        # la luz que se junta en el fondo de una gota


class Cristal(Vidrio):
    id, clave = "cristal", "Cristal"
    corto = {"es": "cristal", "en": "crystal"}
    nombre = {"es": "Cristal brillante", "en": "Bright Crystal"}
    descripcion = {"es": "Vidrio grueso con reflejos y controles como gotas", "en": "Thick glass with reflections and controls like water drops"}
    oscuro = False
    letras = {"texto": "Instrument Sans", "titulos": "Instrument Serif", "ventana": "Instrument Sans"}
    borde_ventana = "Large"
    iconos = "Andromeda-Cristal"
    fondo_vivo = ("org.andromeda.capas", {"Material": "cristal"})
    fondo_fijo = "AndromedaCristal"
    sonidos = "andromeda-cristal"
    alto_dock = 68
    terminal_ = dict(fondo="#071c33", texto="#d8f0ff", margen=14, opacidad=0.86, colores=["#0e2a48", "#ff8f8f", "#7fe8b0", "#ffe08a", "#7cc4ff", "#c9b2ff", "#67e8f9", "#cfe6f8",
                                                                                        "#5f86a8", "#ffb3b3", "#a9f5cc", "#fff0b8", "#a9d9ff", "#dccdff", "#a5f3fc", "#f4fbff"])
    c = dict(ventana="#e8f3fc", ventana2="#d2e5f5", vista="#f8fcff", vista2="#e8f3fc", cabeza="#d3e8f8", cabeza2="#c3dcf0", boton="#eef7fe", boton2="#d5e8f7", texto="#0a2540", texto2="#3d5f80",
             titulo="#0a2a48", sobre_boton="#0a2540", seleccion="#8fd3f8", seleccion2="#c4dff2", sobre_seleccion="#062038", globo="#f4fbff", globo2="#d6ecfb", sobre_globo="#0a2540",
             foco="#0b86c9", activo="#0b6aa8", enlace="#0a62b0", visitado="#6b4bb8", mal="#b3202a", ojo="#8a5a00", bien="#0f7038")
    # La barra, sus menús y los widgets son del vidrio de noche: azul hondo, con letra blanca.
    c_plasma = dict(ventana="#0c3156", ventana2="#0a2745", vista="#0a2745", vista2="#0e3a66", cabeza="#0d3a68", cabeza2="#0e3458", boton="#1b5386", boton2="#174873", texto="#f2f9ff", texto2="#b4d2ea",
                    titulo="#f2f9ff", sobre_boton="#f2f9ff", seleccion="#1a78bd", seleccion2="#1d5580", sobre_seleccion="#ffffff", globo="#0c3156", globo2="#0a2745", sobre_globo="#f2f9ff",
                    foco="#67d8fb", activo="#8fe3ff", enlace="#8fd3ff", visitado="#cdbcff", mal="#ff9a9a", ojo="#ffd98a", bien="#8ff0b8")

    neutro = ("#ffffff", "#c4def4")
    acento = ("#cdf3ff", "#6ac8f5")      # claro, porque lo escrito encima va en azul hondo
    metal = ("#ffffff", "#9cc6e8")
    rojo, ambar = ("#ff9a9a", "#c0141a"), ("#ffe08a", "#c58a00")
    verde = ("#9df5b4", "#138a36")
    filo, borde, borde_op, marca = "#ffffff", MAR, 0.55, "#0b86c9"
    velo, raya, luz, hondo = ("#5fc4f5", 0.24), (MAR, 0.20), 0.85, 0.06
    sombra_, fuerza = MAR, 0.62
    radio, radio_lista, radio_tarjeta, radio_dock = 7, 4, 13, 16
    signo_color, signo_opacidad = "#2a0508", 0.62
    sombra_menu = ((3.6, 0.40, 3), (1.2, 0.26, 0.8))
    # En la barra, el vidrio de noche.
    tonos_plasma = dict(neutro=("#5fa3da", "#14436f"), acento=("#c4f0ff", "#4fb9ee"), marca="#8fe3ff", velo=("#bfe8ff", 0.16), raya=("#021326", 0.45), luz=0.16, borde="#021326", borde_op=0.78, fuerza=1.0, signo_color="#021326",
                        sombra_menu=((3.4, 0.50, 2), (1.2, 0.35, 0)))
    secciones_apps = {"Window": {"interior.element": "ventana-cristal", "interior.x.patternsize": 160, "interior.y.patternsize": 160},
                      "TabFrame": {"interior.element": "panel-cristal", "interior.x.patternsize": 160, "interior.y.patternsize": 160},
                      "Menu": {"interior.element": "menu-cristal", "interior.x.patternsize": 160, "interior.y.patternsize": 160}}

    # ── Gotas ───────────────────────────────────────────────────────────────
    def cuerpo(self, tono, apretado=False):
        """El color de una gota, de arriba a abajo: claro, se corta a la mitad y abajo vuelve la luz."""
        a, b = tono
        if apretado:
            return [(0, mezcla(b, MAR, 0.22)), (0.48, mezcla(a, b, 0.75)), (0.50, mezcla(b, MAR, 0.10)), (1, mezcla(a, b, 0.55))]
        return [(0, mezcla(a, BLANCO, 0.45)), (0.48, mezcla(a, b, 0.34)), (0.50, mezcla(a, b, 0.80 if tono is self.neutro else 1.0)), (0.82, mezcla(a, b, 0.62)), (1, mezcla(a, BLANCO, 0.12))]

    def tecla(self, tono, r=None, sube=1, labio=None, apretado=False, aclara=0.0):
        r = self.radio if r is None else r
        a, b = (mezcla(t, BLANCO, aclara) for t in tono)
        tono = (a, b) if aclara else tono
        borde = [(0, mezcla(b, MAR, 0.42)), (1, mezcla(b, MAR, 0.74))]
        capas = [Capa((0, 1, 0, 0), r, (self.sombra_, 0.26)), Capa((0, 0, 0, 1), r, borde), Capa((1, 1, 1, 2), r - 1, self.cuerpo(tono, apretado))]
        if apretado:
            return [*capas, Capa((1, 1, 1, 2), r - 1, [("1px", MAR, 0.34), ("6px", MAR, 0.0)])]
        return [*capas, Capa((1, 1, 1, 2), r - 1, [("-8px", AGUA, 0.0), ("-2px", AGUA, 0.42)]), corona((1, 1, 1, 2), r - 1, 1, [(0, BLANCO, 0.95), (0.5, BLANCO, 0.55), (1, BLANCO, 0.70)])]

    def hueco(self, r=5, fondo=None, foco=None):
        """Un pozo en el vidrio: canto oscuro arriba y luz abajo."""
        fondo = fondo or (MAR, self.hondo)
        capas = [Capa((0, 1, 0, 0), r, (BLANCO, self.luz)), Capa((0, 0, 0, 1), r, foco or [(0, MAR, 0.62), (1, MAR, 0.30)]), Capa((1, 1, 1, 2), r - 1, fondo), Capa((1, 1, 1, 2), r - 1, [("1px", MAR, 0.22), ("5px", MAR, 0.0)])]
        return [*capas, corona((1, 1, 1, 2), r - 1, 2, (AGUA, 0.45))] if foco else capas

    def elegido(self, tono=None, r=None):
        """Una lámina de vidrio celeste sobre la fila."""
        r = self.radio_lista if r is None else r
        if self.c_plasma["texto"] == self.c["texto"]:
            a, b = "#4fb4ea", "#0f5f9c"
        else:
            a, b = ("#c9ecff", "#7cc9f4") if tono in (None, self.acento) else ("#b0dff9", "#66b8ea")
        return [Capa(0, r, (mezcla(b, MAR, 0.45), 0.85)), Capa(1, r - 1, [(0, a), (0.48, mezcla(a, b, 0.45)), (0.50, mezcla(a, b, 0.85)), (1, mezcla(a, b, 0.55))]), corona(1, r - 1, 1, [(0, BLANCO, 0.75), (1, BLANCO, 0.30)])]

    def aro(self, r, orilla=0):
        return [Capa(orilla, r, (self.marca, 0.95), grueso=1.6)]

    @staticmethod
    def gota(k, r, tono, op=1.0, apretada=False, i=None, y=0.0):
        """Una gota redonda: oscura arriba, con la luz juntándose abajo, y la ventana reflejada."""
        a, b = tono
        i, j = ident("g"), ident("g")
        if apretada:
            a, b = mezcla(a, MAR, 0.14), mezcla(b, MAR, 0.22)
        return (f'<g opacity="{op}"><radialGradient id="{i}" cx=".5" cy="1.02" r="1.05"><stop offset="0" stop-color="{mezcla(a, BLANCO, .55)}"/><stop offset=".38" stop-color="{a}"/><stop offset=".78" stop-color="{b}"/><stop offset="1" stop-color="{mezcla(b, MAR, .35)}"/></radialGradient>'
                f'<linearGradient id="{j}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset="1" stop-color="#fff" stop-opacity=".12"/></linearGradient>'
                f'<ellipse cx="{k}" cy="{k + y + r * .22}" rx="{r * .98}" ry="{r * .94}" fill="{MAR}" fill-opacity=".30"/><circle cx="{k}" cy="{k + y}" r="{r}" fill="{mezcla(b, MAR, .55)}"/><circle cx="{k}" cy="{k + y}" r="{r - .8}" fill="url(#{i})"/>'
                f'<ellipse cx="{k}" cy="{k + y - r * .42}" rx="{r * .62}" ry="{r * .40}" fill="url(#{j})" fill-opacity="{.45 if apretada else 1}"/></g>')

    def pomo(self, lado=20, estado="normal"):
        k = lado / 2
        tono = {"focused": ("#c4f0ff", "#4db4ee"), "pressed": ("#8fd8fb", "#2a93d4"), "disabled": ("#e4eef6", "#b4c8d8")}.get(estado, ("#f4fbff", "#8fc6ec"))
        return self.gota(k, k * .84, tono, .7 if estado == "disabled" else 1)

    def bola(self, tono, s=16, lado=22, apagada=False, apretada=False, signo=""):
        if apagada:
            tono = (mezcla(tono[0], "#dbe9f5", .55), mezcla(tono[1], "#9dbbd4", .62))
        return self.gota(lado / 2, s / 2, tono, 1, apretada) + signo

    def redonda(self, tono, apretada=False):
        return self.gota(20, 18, tono, 1, apretada, y=.4)

    def tono_boton(self, que):
        return {"close": self.rojo, "maximize": self.verde, "restore": self.verde, "minimize": self.ambar}.get(que, ("#ffffff", "#8fbfe4"))

    # ── Tubos con agua ──────────────────────────────────────────────────────
    def tubo(self, eje, r=3.4):
        """Un tubo de vidrio vacío: sombra de un lado, luz del otro."""
        p = [(0, MAR, .30), (.35, MAR, .10), (.62, BLANCO, .10), (.86, BLANCO, .75), (1, BLANCO, .30)]
        return [Capa(0, r, (BLANCO, .30)), Capa(0, r, {"dir": "x", "p": p} if eje == "x" else p), corona(0, r, .9, (MAR, .42))]

    def surco(self):
        x = {"dir": "x", "p": [("2px", MAR, 0.26), ("5px", MAR, 0.05), ("-4px", MAR, 0.02), ("-2px", BLANCO, 0.55)]}
        return [Capa((2, 0, 2, 0), 4.5, (BLANCO, 0.28)), Capa((2, 0, 2, 0), 4.5, x), corona((2, 0, 2, 0), 4.5, 0.8, (MAR, 0.22))]

    def rodillo(self, claro=0.0, orilla=2):
        o = orilla
        a, b = (mezcla(t, BLANCO if claro >= 0 else MAR, abs(claro)) for t in ("#d4f1ff", "#4aaee6"))
        return [Capa((o, 0, o, 0), 4.5, (mezcla(b, MAR, 0.55), 0.92)), Capa((o + 1, 1, o + 1, 1), 3.5, {"dir": "x", "p": [(0.15, mezcla(a, BLANCO, 0.4)), (0.48, a), (0.52, b), (0.86, mezcla(a, b, 0.35))]}), corona((o + 1, 1, o + 1, 1), 3.5, 0.8, (BLANCO, 0.55))]

    def lleno(self, tono):
        """El agua en el tubo."""
        a, b = tono
        return [Capa((1, 1, 1, 2), (5, 5, 4, 4), [(0, mezcla(a, BLANCO, 0.35)), (0.46, mezcla(a, b, 0.30)), (0.50, b), (1, mezcla(a, b, 0.35))]), Capa((1, 1, 1, 2), (5, 5, 4, 4), [("1px", BLANCO, 0.75), ("3px", BLANCO, 0.0)])]

    def casilla(self, redondo, marca="", claro=False):
        """Una burbuja: vacía, o con su gota de color."""
        lleno = marca in ("checked", "lleno")
        i, j = ident("c"), ident("c")
        a, b = ("#a6e4ff", "#1b8bd6") if lleno else ("#ffffff", "#c9e2f5")
        if claro:
            a, b = mezcla(a, BLANCO, .2), mezcla(b, "#7fd0fa", .35)
        forma = (lambda q, mas: f'<circle cx="9" cy="8.8" r="{8.2 - q}" {mas}/>') if redondo else (lambda q, mas: f'<rect x="{.8 + q}" y="{.6 + q}" width="{16.4 - 2 * q}" height="{16.4 - 2 * q}" rx="{4.6 - q}" {mas}/>')
        d = (f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{mezcla(a, b, .55)}"/><stop offset=".5" stop-color="{mezcla(a, b, .8 if lleno else .5)}"/><stop offset="1" stop-color="{a}"/></linearGradient>'
             f'<linearGradient id="{j}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".92"/><stop offset="1" stop-color="#fff" stop-opacity=".18"/></linearGradient>')
        d += f'<g transform="translate(0 .8)">{forma(0, f"""fill="{MAR}" fill-opacity=".22" """)}</g>' + forma(0, f'fill="{mezcla(b, MAR, .55)}"') + forma(1, f'fill="url(#{i})"')
        d += (f'<ellipse cx="9" cy="5.4" rx="5.4" ry="3.2" fill="url(#{j})"/>' if redondo else f'<path d="M2.6 7.6V5.2A3 3 0 0 1 5.6 2.2H12.4A3 3 0 0 1 15.4 5.2V7.6C11.6 8.8 6.4 8.8 2.6 7.6Z" fill="url(#{j})"/>')
        return d + self.palomita(redondo, "checked" if marca == "lleno" else marca)

    def palomita(self, redondo, marca, tinta="#052440", bajo=BLANCO):
        if marca == "checked" and redondo:
            return f'<circle cx="9" cy="9.3" r="3.1" fill="{bajo}" fill-opacity=".7"/><circle cx="9" cy="8.8" r="3" fill="{tinta}"/>'
        if marca == "tristate":
            return f'<rect x="4.8" y="8" width="8.4" height="2.2" rx="1.1" fill="{bajo}" fill-opacity=".8"/><rect x="4.8" y="7.4" width="8.4" height="2.2" rx="1.1" fill="{tinta}"/>'
        return super().palomita(redondo, marca, tinta, bajo)

    # ── Reflejos ────────────────────────────────────────────────────────────
    def reflejo(self, p):
        i, j = ident("r"), ident("r")
        g = lambda k, a, b, eje='x1="0" y1="0" x2="0" y2="1"': f'<linearGradient id="{k}" {eje}><stop offset="0" stop-color="#fff" stop-opacity="{a}"/><stop offset="1" stop-color="#fff" stop-opacity="{b}"/></linearGradient>'
        if self.que_ == "barra":
            # El brillo partido a la mitad, de punta a punta.
            return g(i, .46, .16) + f'<rect width="200" height="58" fill="url(#{i})"/>' + g(j, .02, .16) + f'<rect y="58" width="200" height="62" fill="url(#{j})"/>'
        if self.que_ in ("tarjeta", "tarjeta_widget"):
            return (g(i, .26, .05) + g(j, .13, .02) + f'<path d="M0 0H200V20C150 27 96 38 62 58C36 73 14 82 0 84Z" fill="url(#{i})"/>'
                    f'<path d="M150 0H176L104 120H70Z" fill="url(#{j})"/><path d="M184 0H192L122 120H113Z" fill="url(#{j})"/>')
        return ""

    # ── Marcos de ventana ───────────────────────────────────────────────────
    marco_ = dict(lados=7, abajo=7, titulo=37, sombra=(44, 28, 44, 58), radio=10, boton=22, entre=3, orilla=10, titulo_max=33)

    def capas_marco(self, activa, p, dentro, R):
        a, T = p[1], dentro[1] - p[1]
        f = 1 if activa else .72
        cuerpo = [(f"{a + 1}px", "#ffffff", .92 * f), (f"{a + T * .47:.1f}px", "#dcefff", .76 * f), (f"{a + T * .50:.1f}px", "#a3d3f6" if activa else "#c3dcef", .74 * f), (f"{a + T}px", "#c4e5fb" if activa else "#d5e6f3", .80 * f), (1, "#b0dbf8" if activa else "#cfe1ef", .74 * f)]
        r1 = max(R - 1, 0)
        return [Capa(suma(p, 1), r1, cuerpo), corona(p, R, 1, (MAR, .72 if activa else .46)), corona(suma(p, 1), r1, 1, [(0, BLANCO, .95), (.4, BLANCO, .70), (1, BLANCO, .60)]),
                corona(suma(p, 2), max(R - 2, 0), 1.6, (AGUA, .26 if activa else .10)), corona(suma(dentro, -2), 0, 1, (BLANCO, .75 * f)), corona(suma(dentro, -1), 0, 1, (MAR, .52 * f))]

    # ── Lo que cambia en las apps ───────────────────────────────────────────
    def pieza_apps(self, h, que):
        if que == "herramienta":
            h.marco("tbutton-normal", self.tecla(self.neutro, r=5), 40, 28, 6, centro="")
            h.marco("tbutton-focused", [Capa(0, 5, ("#5fb8ea", .55), grueso=1), Capa(1, 4, [(0, BLANCO, .80), (.48, "#d9f1ff", .55), (.50, "#9bd9fb", .50), (1, "#d4f2ff", .70)]), corona(1, 4, 1, (BLANCO, .7))], 40, 28, 6, centro="")
            for e, op in (("pressed", .34), ("toggled", .22)):
                h.marco(f"tbutton-{e}", self.hueco(5, [(0, "#5fb8ea", op + .12), (1, "#bfe8ff", op)]), 40, 28, 6, centro="")
            h.marco("tbutton-focus", self.aro(5), 40, 28, 6, centro="")
        elif que == "deslizador":
            h.marco("slider-normal", self.tubo("x"), 7, 40, 3.4, centro="")
            h.marco("slider-toggled", [Capa(0, 3.4, ("#0b5a94", .92)), Capa(.8, 2.7, {"dir": "x", "p": [(0, "#dff7ff"), (.45, "#7fd2f8"), (.55, "#2f9fe0"), (1, "#7fd8fb")]})], 7, 40, 3.4, centro="")
            h.suelta("slider-tick-normal", 5, 1, f'<rect width="5" height="1" fill="{MAR}" fill-opacity=".5"/>')
            for e in ("normal", "focused", "pressed", "disabled"):
                h.suelta(f"slidercursor-{e}", 20, 20, self.pomo(20, e))
        elif que == "avance":
            h.marco("progress-normal", self.tubo("y", 6), 40, 14, 6, centro="")
            for e, tono in (("normal", ("#a6ecff", "#1f9be4")), ("focused", ("#a6ecff", "#1f9be4")), ("disabled", ("#dfeaf3", "#a9bfd1"))):
                h.marco(f"progress-pattern-{e}", self.lleno(tono), 40, 14, 6, centro="")
        elif que == "barra":
            h.marco("toolbar-normal", [Capa(0, 0, [(0, BLANCO, .55), (.48, BLANCO, .20), (.50, "#8fcaf2", .22), (1, "#cfeaff", .34)]), Capa(0, 0, [("-2px", MAR, 0.0), ("-1.95px", MAR, .22), ("-1px", MAR, .22), ("-0.95px", BLANCO, .8), (1, BLANCO, .8)])], 40, 40, (0, 0, 0, 2), centro="")
            h.suelta("toolbar-separator", 5, 24, f'<rect x="1.5" y="3" width="1" height="18" fill="{MAR}" fill-opacity=".22"/><rect x="2.5" y="3" width="1" height="18" fill="#fff" fill-opacity=".8"/>')
            h.suelta("toolbar-handle", 8, 24, "".join(self.punto(4, y) for y in (6, 12, 18)))
        else:
            super().pieza_apps(h, que)

    @staticmethod
    def punto(x, y):
        return f'<circle cx="{x}" cy="{y + .5}" r="1.6" fill="{MAR}" fill-opacity=".35"/><circle cx="{x}" cy="{y}" r="1.4" fill="#e9f7ff"/>'

    def carrete(self):
        """Lo que gira mientras algo carga: gotas en ronda."""
        return "".join(self.chispa(24 + 17 * math.cos(math.radians(45 * k)), 24 + 17 * math.sin(math.radians(45 * k)), 2.4 + 2.0 * (1 - k / 7), 1 - k / 9) for k in range(8))

    def chispa(self, x, y, r, op):
        i = ident("s")
        return (f'<radialGradient id="{i}" cx=".5" cy="1" r="1"><stop offset="0" stop-color="#e4f9ff"/><stop offset=".5" stop-color="#7fd4f9"/><stop offset="1" stop-color="#1b7fc4"/></radialGradient>'
                f'<g opacity="{op:.2f}"><circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="url(#{i})"/><ellipse cx="{x:.2f}" cy="{y - r * .4:.2f}" rx="{r * .55:.2f}" ry="{r * .34:.2f}" fill="#fff" fill-opacity=".85"/></g>')


__all__ = ["NEGRO", "Cristal"]
