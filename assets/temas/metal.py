"""Metal y tela: un aparato de sonido. Placas de aluminio cepillado con sus tornillos, tela de bocina
en el contenido, teclas que se encienden en ámbar, tapas de fader y perillas en las ventanas.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math

import materiales as m
import numpy as np
from pieles import BLANCO, NEGRO, Piel, grad, ident
from piezas import Capa
from tema import mezcla

TINTA = "#14181d"                       # la serigrafía, las ranuras y todas las sombras


class Metal(Piel):
    id, clave = "metal", "Metal"
    corto = {"es": "metal", "en": "metal"}
    nombre = {"es": "Metal y tela", "en": "Metal & Fabric"}
    descripcion = {"es": "Aluminio cepillado, tela de bocina y teclas ámbar", "en": "Brushed aluminium, speaker cloth and amber keys"}
    oscuro = False
    letras = {"texto": "Hanken Grotesk", "titulos": "Bricolage Grotesque", "ventana": "Hanken Grotesk"}
    borde_ventana = "Large"
    iconos = "Andromeda-Metal"
    fondo_vivo = ("org.andromeda.mesa", {"Material": "metal"})
    fondo_fijo = "AndromedaMetal"
    sonidos = "andromeda-metal"
    alto_dock = 66
    # La terminal es una pantalla fluorescente: letras ámbar sobre vidrio ahumado.
    terminal_ = dict(fondo="#17120c", texto="#ffc37a", margen=12, colores=["#2a2118", "#ff8b6a", "#c3d86a", "#ffd257", "#8cc3e8", "#e2a3d0", "#8fdcc4", "#f3e4cf",
                                                                         "#8a7458", "#ffb199", "#dff08f", "#ffe58f", "#b5dcff", "#f5c4e6", "#b6f2de", "#fff6e8"])
    c = dict(ventana="#dcdedf", ventana2="#cfd2d4", vista="#f1f1ef", vista2="#e6e7e6", cabeza="#c6cacf", cabeza2="#bbc0c6", boton="#e6e8eb", boton2="#d3d7db", texto="#1b1e22", texto2="#4c525a",
             titulo="#15171b", sobre_boton="#1b1e22", seleccion="#ffa347", seleccion2="#dcc8b2", sobre_seleccion="#1f1002", globo="#1c1e22", globo2="#2b2e34", sobre_globo="#f6f2ea",
             foco="#d86a0c", activo="#ffb468", enlace="#8cc8ff", visitado="#d3b1ff", mal="#ff9384", ojo="#ffcf70", bien="#a4e296",
             activo_osc="#92440a", enlace_osc="#0b5a99", visitado_osc="#643a9c", mal_osc="#a8231a", ojo_osc="#7d5200", bien_osc="#23652a")

    neutro = ("#fbfcfd", "#cbd0d6")
    acento = ("#ffc069", "#f5861c")
    metal = ("#f7f9fa", "#9aa1a9")
    rojo = ("#ff8a68", "#d23c1e")
    ambar = ("#ffc069", "#f5861c")
    filo, borde, marca = BLANCO, "#4a5057", "#e0720f"
    velo, raya, luz, hondo = (TINTA, 0.075), (TINTA, 0.26), 0.72, 0.09
    sombra_, fuerza = TINTA, 0.62
    radio, radio_lista, radio_tarjeta, radio_dock = 5, 4, 9, 11
    signo_color, signo_opacidad = TINTA, 0.9
    ajustes_apps = {"slider_width": 5}
    serigrafia = {"text.shadow": True, "text.shadow.xshift": 0, "text.shadow.yshift": 1, "text.shadow.color": "#ffffff", "text.shadow.alpha": 170, "text.shadow.depth": 1}
    secciones_apps = {"PanelButtonCommand": serigrafia, "MenuBar": serigrafia, "MenuBarItem": serigrafia, "ToolbarButton": serigrafia, "HeaderSection": serigrafia, "Tab": serigrafia,
                      "Toolbar": serigrafia | {"interior.element": "lamina", "interior.x.patternsize": 512, "interior.y.patternsize": 256},
                      "Window": {"interior.element": "ventana-metal", "interior.x.patternsize": 360, "interior.y.patternsize": 360},
                      "TabFrame": {"interior.element": "panel-metal", "interior.x.patternsize": 360, "interior.y.patternsize": 360},
                      "Menu": {"interior.element": "menu-metal", "interior.x.patternsize": 360, "interior.y.patternsize": 360}}

    def __init__(self, salida):
        super().__init__(salida)
        self.rayas = m.cepillado(512, 3, 150, 256)
        self.lona = m.tela(360, 3, 2, 0.8)

    # ── Aluminio y tela ─────────────────────────────────────────────────────
    def aluminio(self, color, contraste=0.42):
        return m.ocho(m.tinte(m.rgb(color), self.rayas, contraste))

    def tela(self, color, contraste=0.16):
        return m.ocho(m.tinte(m.rgb(color), self.lona, contraste))

    def superficies(self, h):
        for que, color in (("ventana", self.c["ventana"]), ("panel", self.panel), ("menu", mezcla(self.c["ventana"], BLANCO, 0.34))):
            h.mosaico(f"{que}-{self.id}-normal", self.tela(color), 360)
        h.mosaico("lamina-normal", self.aluminio(self.c["cabeza2"]), 512, 256)

    @property
    def panel(self):
        return mezcla(self.c["ventana"], BLANCO, 0.30)

    def superficie(self, h, p, color):
        """La barra y el dock, bien cepillados; donde hay que leer, el aluminio va más claro y más fino."""
        lisa = p == ""
        p = p + "-" if p else ""
        h.mosaico(f"{p}center", self.aluminio(mezcla(color, BLANCO, 0.26) if lisa and not self.dock_ else color, 0.24 if lisa and not self.dock_ else 0.42), 512, 256)
        h.pista(f"{p}hint-tile-center")
        h.pista(f"{p}hint-compose-over-border")

    def orilla(self, r, arriba=0.34):
        """El canto de una placa: línea oscura, luz arriba y a los lados, y el doblez de abajo."""
        return [Capa(0, r, (TINTA, 0.78), grueso=1), Capa(1, r - 1, (BLANCO, 0.55), grueso=1), Capa(1, r - 1, [("1px", BLANCO, 0.85), ("2px", BLANCO, 0.35), ("16px", BLANCO, 0.0)], "arriba"),
                Capa(1, r - 1, [("-12px", TINTA, 0.0), ("-2px", TINTA, 0.10), ("-1.9px", TINTA, 0.24), ("-1px", TINTA, 0.30)], "abajo")]

    @staticmethod
    def tornillos(g, d=12.5, oscuro=False):
        """Un tornillo Allen en cada esquina, cada uno como quedó al apretarlo."""
        giros = {"topleft": 12, "topright": 41, "bottomleft": 27, "bottomright": 3}
        claro, medio, hondo = ("#a9afb6", "#5f666e", "#22262b") if oscuro else ("#ffffff", "#aab0b7", "#6b7178")

        def pon(lado, x, y, w, hh):
            if lado not in giros:
                return ""
            cx, cy, i = x + (d if "left" in lado else w - d), y + (d if "top" in lado else hh - d), ident("t")
            hexagono = " ".join(f"{cx + 2.2 * math.cos(math.radians(giros[lado] + 60 * k)):.2f},{cy + 2.2 * math.sin(math.radians(giros[lado] + 60 * k)):.2f}" for k in range(6))
            return (f'<radialGradient id="{i}" cx=".36" cy=".28" r=".9"><stop offset="0" stop-color="{claro}"/><stop offset=".55" stop-color="{medio}"/><stop offset="1" stop-color="{hondo}"/></radialGradient>'
                    f'<circle cx="{cx}" cy="{cy + .8}" r="4.7" fill="#fff" fill-opacity="{.12 if oscuro else .7}"/><circle cx="{cx}" cy="{cy}" r="4.7" fill="{TINTA}" fill-opacity=".85"/><circle cx="{cx}" cy="{cy}" r="3.9" fill="url(#{i})"/>'
                    f'<polygon points="{hexagono}" fill="{TINTA}" fill-opacity=".88"/>')
        return pon

    # ── Teclas, huecos y luces ──────────────────────────────────────────────
    def tecla(self, tono, r=None, sube=1, labio=None, apretado=False, aclara=0.0):
        """Una tecla maquinada en su ranura. Las que tienen color se encienden por dentro."""
        r = self.radio if r is None else r
        luz = tono not in (self.neutro,)
        a, b = (mezcla(t, BLANCO, aclara * 1.6) for t in tono)
        fuera = [Capa((0, 1, 0, 0), r, (BLANCO, 0.80)), Capa((0, 0, 0, 1), r, mezcla(b, "#2a1000", 0.62) if luz else (TINTA, 0.62))]
        if apretado:
            return [*fuera, Capa((1, 1, 1, 2), r - 1, [(0, mezcla(b, TINTA, 0.16)), (1, mezcla(a, TINTA, 0.05))]), Capa((1, 1, 1, 2), r - 1, [("1px", TINTA, 0.40), ("5px", TINTA, 0.0)])]
        cuerpo = [(0, a), (0.55, mezcla(a, b, 0.55)), (1, b)] if luz else [(0, a), (0.5, mezcla(a, b, 0.42)), (1, b)]
        capas = [*fuera, Capa((1, 1, 1, 2), r - 1, cuerpo)]
        if luz:
            capas.append(Capa((2, 4, 2, 4), r - 2, [(0, "#fff2c8", 0.0), (0.5, "#fff2c8", 0.42), (1, "#fff2c8", 0.0)]))
        return [*capas, Capa((1, 1, 1, 2), r - 1, [("1px", BLANCO, 0.98), ("2px", BLANCO, 0.40), ("3px", BLANCO, 0.0)]), Capa((1, 1, 1, 2), r - 1, [("-4px", TINTA, 0.0), ("-3px", TINTA, 0.10), ("-2px", TINTA, 0.16)])]

    def hueco(self, r=4, fondo=None, foco=None):
        fondo = fondo or (TINTA, self.hondo)
        capas = [Capa((0, 1, 0, 0), r, (BLANCO, 0.78)), Capa((0, 0, 0, 1), r, foco or (TINTA, 0.50)), Capa((1, 1, 1, 2), r - 1, fondo),
                 Capa((1, 1, 1, 2), r - 1, [("1px", TINTA, 0.26), ("3px", TINTA, 0.08), ("6px", TINTA, 0.0)])]
        if foco:
            capas.insert(3, Capa((1, 1, 1, 2), r - 1, (self.acento[1], 0.85)))
            capas.insert(4, Capa((2, 2, 2, 3), r - 2, fondo))
        return capas

    def elegido(self, tono=None, r=None):
        """Encendido desde atrás, como la carátula de un amplificador."""
        tono, r = tono or self.acento, self.radio_lista if r is None else r
        return [Capa(0, r, mezcla(tono[1], "#7a3200", 0.55)), Capa(1, r - 1, [(0, mezcla(tono[0], tono[1], 0.25)), (0.5, mezcla(tono[0], BLANCO, 0.18)), (1, mezcla(tono[0], tono[1], 0.55))]),
                Capa(1, r - 1, [("1px", BLANCO, 0.62), ("2px", BLANCO, 0.0)])]

    def aro(self, r, orilla=0):
        return [Capa(orilla, r, (self.marca, 0.95), grueso=1.6)]

    def tapa(self, lado=20, estado="normal", eje="horizontal"):
        """La tapa de un fader: plástico negro, cóncava, con su raya."""
        k, i = lado / 2, ident("f")
        w, hh = lado * 0.60, lado * 0.94
        luz = {"focused": 0.14, "pressed": -0.10}.get(estado, 0)
        q = lambda c: mezcla(c, BLANCO if luz >= 0 else NEGRO, abs(luz))
        x, y = k - w / 2, k - hh / 2
        raya = "#ffb04f" if estado in ("focused", "pressed") else "#f6f2ea"
        d = (f'<linearGradient id="{i}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{q("#747b84")}"/><stop offset=".10" stop-color="{q("#4a5058")}"/><stop offset=".46" stop-color="{q("#1e2126")}"/>'
             f'<stop offset=".54" stop-color="{q("#1e2126")}"/><stop offset=".90" stop-color="{q("#4d535b")}"/><stop offset="1" stop-color="{q("#8a919a")}"/></linearGradient>'
             f'<rect x="{x - .6}" y="{y + 1.4}" width="{w + 1.2}" height="{hh}" rx="2.4" fill="{TINTA}" fill-opacity=".30"/><rect x="{x}" y="{y}" width="{w}" height="{hh}" rx="2" fill="{TINTA}"/>'
             f'<rect x="{x + .7}" y="{y + .7}" width="{w - 1.4}" height="{hh - 1.4}" rx="1.5" fill="url(#{i})"/><rect x="{x + .7}" y="{y + .7}" width="{w - 1.4}" height="1" rx=".5" fill="#fff" fill-opacity=".38"/>'
             f'<rect x="{k - .8}" y="{y + 1.4}" width="1.6" height="{hh - 2.8}" fill="{raya}"/>')
        g = f'<g opacity="{.5 if estado == "disabled" else 1}"' + (f' transform="rotate(90 {k} {k})"' if eje == "vertical" else "") + f'>{d}</g>'
        return g

    def pomo(self, lado=20, estado="normal", eje="horizontal"):
        return self.tapa(lado, estado, eje)

    def bola(self, tono, s=16, lado=22, apagada=False, apretada=False, signo="", giro=0, punta=TINTA):
        """Una perilla: aluminio torneado que refleja en abanico, y su raya apuntando a su sitio."""
        k, r, i = lado / 2, s / 2, ident("b")
        t = (lambda c: mezcla(c, self.c["cabeza2"], 0.55)) if apagada else (lambda c: mezcla(c, TINTA, 0.14) if apretada else c)
        paradas = "".join(f'<stop offset="{o}" stop-color="{t(c)}"/>' for o, c in ((0, "#ffffff"), (.22, "#a6acb4"), (.40, "#eef0f2"), (.60, "#8f969f"), (.80, "#e6e9ec"), (1, "#9aa1a9")))
        marca = "" if signo else f'<g transform="rotate({giro} {k} {k})"><rect x="{k - .9}" y="{k - r + 1.6}" width="1.8" height="{r * .62}" rx=".9" fill="{t(punta)}"/></g>'
        cara = f'<circle cx="{k}" cy="{k}" r="{r * .72}" fill="{self.acento[0]}"/><circle cx="{k}" cy="{k}" r="{r * .72}" fill="none" stroke="{TINTA}" stroke-opacity=".45" stroke-width=".7"/>' if signo else ""
        return (f'<linearGradient id="{i}" x1="0" y1="0" x2="1" y2="1">{paradas}</linearGradient><circle cx="{k}" cy="{k + 1}" r="{r}" fill="#fff" fill-opacity=".75"/><circle cx="{k}" cy="{k}" r="{r}" fill="{TINTA}" fill-opacity="{.45 if apagada else .82}"/>'
                f'<circle cx="{k}" cy="{k}" r="{r - .9}" fill="url(#{i})"/><circle cx="{k}" cy="{k}" r="{r * .70}" fill="none" stroke="{TINTA}" stroke-opacity=".20" stroke-width=".7"/>{marca}{cara}{signo}')

    GIROS = {"close": (45, "#e0550a"), "maximize": (0, TINTA), "restore": (0, TINTA), "minimize": (-45, TINTA)}

    def redonda(self, tono, apretada=False):
        luz, i, y = tono is not self.neutro, ident("q"), 20.5 if apretada else 19.8
        a, b = tono
        if apretada:
            a, b = mezcla(b, TINTA, 0.14), mezcla(a, TINTA, 0.06)
        brillo = f'<circle cx="20" cy="{y}" r="9" fill="#fff2c8" fill-opacity=".34"/>' if luz and not apretada else ""
        return (grad(i, a, b) + f'<circle cx="20" cy="21" r="19" fill="#fff" fill-opacity=".8"/><circle cx="20" cy="20" r="19" fill="{TINTA}" fill-opacity=".70"/><circle cx="20" cy="{y}" r="17.6" fill="url(#{i})"/>{brillo}'
                f'<path d="M3.6 {y - 3}A17 17 0 0 1 36.4 {y - 3}" fill="none" stroke="#fff" stroke-opacity="{0 if apretada else .9}" stroke-width="1.2"/>')

    def casilla(self, redondo, marca="", claro=False):
        """Un interruptor de presión con su foco: encendido, ámbar."""
        lleno, i = marca in ("checked", "lleno"), ident("c")
        a, b = ("#fff0c4", "#ff9a2e") if lleno else (("#ffffff", "#dfe2e5") if claro else ("#f4f5f6", "#d3d7db"))
        caja = lambda q, mas: (f'<circle cx="9" cy="8.8" r="{8.4 - q}" {mas}/>' if redondo else f'<rect x="{.6 + q}" y="{.4 + q}" width="{16.8 - 2 * q}" height="{16.8 - 2 * q}" rx="{max(3.4 - q, .8)}" {mas}/>')
        d = (f'<radialGradient id="{i}" cx=".5" cy=".42" r=".72"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></radialGradient>'
             + ('<circle cx="9" cy="9.8" r="8.4" fill="#fff" fill-opacity=".8"/>' if redondo else '<rect x=".6" y="1.4" width="16.8" height="16.8" rx="3.4" fill="#fff" fill-opacity=".8"/>')
             + caja(0, f'fill="{"#7a3a06" if lleno else TINTA}" fill-opacity="{1 if lleno else .62}"') + caja(1, f'fill="url(#{i})"') + caja(1.5, f'fill="none" stroke="{"#fff" if lleno else TINTA}" stroke-opacity="{.45 if lleno else .12}"'))
        return d + self.palomita(redondo, marca)

    def palomita(self, redondo, marca, tinta="#2a1400", bajo="#fff3d6"):
        if marca == "tristate":
            return f'<rect x="5" y="7.7" width="8" height="2.2" rx="1.1" fill="{TINTA}"/>'
        return super().palomita(redondo, marca, tinta, bajo)

    # ── Barras y rieles ─────────────────────────────────────────────────────
    def surco(self):
        return [Capa((3, 0, 3, 0), 3, (BLANCO, 0.55)), Capa((3, 0, 4, 0), 3, (TINTA, 0.26)), Capa((3, 0, 4, 0), 3, {"dir": "x", "p": [("3px", TINTA, 0.32), ("6px", TINTA, 0.0)]})]

    def rodillo(self, claro=0.0, orilla=2):
        a, b = (mezcla(t, BLANCO if claro >= 0 else TINTA, abs(claro)) for t in ("#f3f5f6", "#a9b0b8"))
        o = orilla
        return [Capa((o, 0, o, 0), 3, (TINTA, 0.62)), Capa((o + 1, 1, o + 1, 1), 2, {"dir": "x", "p": [(0.1, a), (0.45, mezcla(a, b, 0.45)), (0.9, b)]}),
                Capa((o + 1, 1, o + 1, 1), 2, {"dir": "x", "p": [(f"{o + 2}px", BLANCO, 0.9), (f"{o + 2.2}px", BLANCO, 0.0)]})]

    def lleno(self, tono):
        """El vúmetro: ámbar parejo; los cortes entre luces van en su mosaico."""
        a, b = tono
        return [Capa((1, 1, 1, 2), 2, [(0, mezcla(b, "#5a2600", 0.12)), (0.35, a), (0.6, mezcla(a, BLANCO, 0.25)), (1, b)]), Capa((1, 1, 1, 2), 2, [("1px", BLANCO, 0.45), ("2px", BLANCO, 0.0)])]

    def capas_globo(self, s, r):
        """Cinta de rotuladora: plástico negro, brillante, con letras en relieve."""
        a, b = self.c["globo"], self.c["globo2"]
        return [Capa(s, 2, "#050607"), Capa(s + 1, 1, [(0.1, b), (0.5, a), (0.9, mezcla(a, NEGRO, 0.25))]), Capa(s + 1, 1, [(f"{s + 1}px", BLANCO, 0.42), (f"{s + 2}px", BLANCO, 0.12), (f"{s + 5}px", BLANCO, 0.0)])]

    def perilla(self, h):
        i, j = ident("w"), ident("w")
        marcas = "".join(f'<path d="M{50 + 42 * math.cos(t):.2f} {50 + 42 * math.sin(t):.2f}L{50 + 48 * math.cos(t):.2f} {50 + 48 * math.sin(t):.2f}" stroke="{TINTA}" stroke-width="1.6"/>' for t in (math.radians(q) for q in range(-240, 61, 30)))
        estrias = "".join(f'<path d="M{50 + 32.5 * math.cos(t):.2f} {50 + 32.5 * math.sin(t):.2f}L{50 + 36.5 * math.cos(t):.2f} {50 + 36.5 * math.sin(t):.2f}" stroke="#000" stroke-opacity=".55" stroke-width="1.7"/>' for t in (math.radians(q) for q in range(0, 360, 8)))
        h.suelta("dial", 100, 100, f'<radialGradient id="{i}" cx=".36" cy=".26" r=".9"><stop offset="0" stop-color="#6a717a"/><stop offset=".5" stop-color="#33383e"/><stop offset="1" stop-color="#15181c"/></radialGradient>'
                 f'<linearGradient id="{j}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff"/><stop offset=".25" stop-color="#a6acb4"/><stop offset=".45" stop-color="#eef0f2"/><stop offset=".65" stop-color="#8f969f"/><stop offset="1" stop-color="#e2e5e8"/></linearGradient>'
                 f'<circle cx="50" cy="54" r="37" fill="{TINTA}" fill-opacity=".35"/><circle cx="50" cy="50" r="37" fill="{TINTA}"/><circle cx="50" cy="50" r="36" fill="url(#{i})"/>{estrias}<circle cx="50" cy="50" r="26" fill="{TINTA}"/><circle cx="50" cy="50" r="25" fill="url(#{j})"/>')
        h.suelta("dial-notches", 100, 100, marcas)
        h.suelta("dial-handle", 20, 20, '<rect x="8.6" y="2" width="2.8" height="15" rx="1.4" fill="#e0720f"/>')

    # ── Barra, dock y módulos ───────────────────────────────────────────────
    def ficha(self, tono, r, aclara=0.0, **_):
        """Un hueco de anodizado negro. La app que se está usando se enciende desde abajo."""
        a, b = (mezcla(t, BLANCO, aclara * 0.7) for t in ("#1d2024", "#3c4249"))
        capas = [Capa((0, 1, 0, 0), r, (BLANCO, 0.85)), Capa((0, 0, 0, 1), r, "#0b0d10"), Capa((1, 1, 1, 2), r - 1, [(0, a), (1, b)]), Capa((1, 1, 1, 2), r - 1, [("1px", NEGRO, 0.60), ("7px", NEGRO, 0.0)])]
        if tono is not self.neutro:
            capas.append(Capa((1, 1, 1, 2), r - 1, [(0.35, "#ff9a2e", 0.0), (1, "#ff9a2e", 0.55)]))
        return capas

    def punto_abierta(self, ancho, fuerza, sube):
        """Un led ámbar bajo la app abierta."""
        def pinta(lado, x, y, w, hh):
            if lado != "bottom" or not ancho:
                return ""
            cx, cy, k = x + w / 2, y + hh - sube, max(ancho, 5)
            if fuerza < 0.5:
                return f'<rect x="{cx - k / 2}" y="{cy - 1.5}" width="{k}" height="3" rx="1.5" fill="{TINTA}" fill-opacity=".55"/><rect x="{cx - k / 2}" y="{cy + 1.2}" width="{k}" height=".8" rx=".4" fill="#fff" fill-opacity=".7"/>'
            q = min(4, sube)                         # el resplandor no se sale de su pieza
            return (f'<rect x="{cx - k / 2 - 3}" y="{cy - q}" width="{k + 6}" height="{2 * q}" rx="{q}" fill="#ff8a14" fill-opacity=".26"/><rect x="{cx - k / 2 - .6}" y="{cy - 2.1}" width="{k + 1.2}" height="4.2" rx="2.1" fill="#7a3200"/>'
                    f'<rect x="{cx - k / 2}" y="{cy - 1.5}" width="{k}" height="3" rx="1.5" fill="#ffb648"/><rect x="{cx - k / 2 + .8}" y="{cy - 1.2}" width="{k - 1.6}" height="1.1" rx=".5" fill="#fff4d6"/>')
        return pinta

    def modulo(self, h, color, oscuro=False, r=None):
        """Una placa atornillada: la de los widgets y, en negro, la de los medidores."""
        r, g = r or self.radio_tarjeta, 24
        canto = self.orilla(r) if not oscuro else [Capa(0, r, "#050607", grueso=1), Capa(1, r - 1, (BLANCO, 0.14), grueso=1), Capa(1, r - 1, [("1px", BLANCO, 0.42), ("2px", BLANCO, 0.10), ("14px", BLANCO, 0.0)], "arriba"),
                                                   Capa(1, r - 1, [("-10px", NEGRO, 0.0), ("-1px", NEGRO, 0.45)], "abajo")]
        h.marco("", canto, 2 * g + 40, 2 * g + 40, g, centro=None, extra=self.tornillos(g, oscuro=oscuro))
        h.mosaico("center", m.ocho(m.tinte(m.rgb(color), self.rayas, 0.42 if not oscuro else 0.62)), 512, 256)
        h.pista("hint-tile-center")
        h.pista("hint-compose-over-border")
        h.marco("mask", [Capa(0, r, NEGRO)], 2 * g + 40, 2 * g + 40, g)
        h.margenes("", 13, 13, 13, 13)
        self.sombra_kwin(h, r, 38, self.sombra_tarjeta)

    def placa(self, h):
        self.modulo(h, "#24272c", oscuro=True)

    def interruptor(self, h):
        """Un interruptor corredizo: la ranura negra enseña ámbar cuando está encendido."""
        ranura = lambda tono: [Capa((0, 1, 0, 0), 5, (BLANCO, 0.8)), Capa((0, 0, 0, 1), 5, "#0b0d10"), Capa((1, 1, 1, 2), 4, tono), Capa((1, 1, 1, 2), 4, [("1px", NEGRO, 0.55), ("6px", NEGRO, 0.0)])]
        h.marco("inactive", ranura("#33383f"), 44, 30, 8)
        h.marco("active", ranura([(0, "#f5861c"), (1, "#ffc069")]), 44, 30, 8)
        for nombre, claro in (("handle", 0.0), ("handle-hover", 0.12), ("handle-pressed", -0.10)):
            i, q = ident("i"), lambda c, k=claro: mezcla(c, BLANCO if k >= 0 else TINTA, abs(k))
            h.suelta(nombre, 22, 22, f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{q("#ffffff")}"/><stop offset=".5" stop-color="{q("#d5d9dd")}"/><stop offset="1" stop-color="{q("#a4abb3")}"/></linearGradient>'
                     f'<rect x="2" y="2.6" width="18" height="17.6" rx="3" fill="{NEGRO}" fill-opacity=".45"/><rect x="2" y="1.6" width="18" height="17.6" rx="3" fill="{TINTA}"/><rect x="2.8" y="2.4" width="16.4" height="16" rx="2.4" fill="url(#{i})"/>'
                     + "".join(f'<rect x="{x}" y="5.4" width="1.2" height="10" fill="{TINTA}" fill-opacity=".55"/><rect x="{x + 1.2}" y="5.4" width=".9" height="10" fill="#fff" fill-opacity=".9"/>' for x in (6.6, 10.2, 13.8)))
        h.suelta("handle-focus", 26, 26, f'<rect x="2" y="1.4" width="22" height="21.6" rx="5" fill="none" stroke="{self.marca}" stroke-width="1.7"/>')
        h.suelta("handle-shadow", 22, 22, "")
        h.pista("hint-bar-size", 46, 22)
        h.pista("hint-stretch-borders")

    def carrete(self):
        """Lo que gira mientras algo carga: un anillo de leds, con la luz que va corriendo."""
        t = "".join(f'<circle cx="{24 + 17 * math.cos(math.radians(30 * k)):.2f}" cy="{24 + 17 * math.sin(math.radians(30 * k)):.2f}" r="3.3" fill="#ff9a2e" fill-opacity="{max(.10, 1 - k / 11):.2f}"/>' for k in range(12))
        return f'<circle cx="24" cy="25" r="22.6" fill="#fff" fill-opacity=".6"/><circle cx="24" cy="24" r="22.6" fill="{TINTA}"/><circle cx="24" cy="24" r="21.4" fill="#2b2f35"/>{t}<circle cx="24" cy="24" r="9" fill="{TINTA}"/>'

    def pieza_apps(self, h, que):
        if que == "herramienta":
            h.marco("tbutton-normal", self.tecla(self.neutro, r=4), 40, 28, 6, centro="")
            h.marco("tbutton-focused", [Capa(0, 5, (BLANCO, 0.42)), Capa(0, 5, (TINTA, 0.22), grueso=1)], 40, 28, 6, centro="")
            h.marco("tbutton-pressed", self.hueco(5, (TINTA, 0.16)), 40, 28, 6, centro="")
            h.marco("tbutton-toggled", self.tecla(self.acento, r=4), 40, 28, 6, centro="")
            h.marco("tbutton-focus", self.aro(5), 40, 28, 6, centro="")
        elif que == "avance":
            h.marco("progress-normal", self.hueco(3, "#262a2f"), 40, 14, 5, centro="")
            for e, tono in (("normal", self.acento), ("focused", self.acento), ("disabled", ("#b9bfc6", "#8a919a"))):
                h.marco(f"progress-pattern-{e}", self.lleno(tono), 40, 14, 5, centro="")
        elif que == "deslizador":
            h.marco("slider-normal", [Capa(0, 2.5, (BLANCO, 0.75)), Capa((0, 0, 1, 0), 2.5, "#15181c")], 5, 40, 2.5, centro="")
            h.marco("slider-toggled", [Capa(0, 2.5, "#7a3200"), Capa((1, 1, 1, 1), 1.5, {"dir": "x", "p": [(0, "#ffc069"), (1, "#f5861c")]})], 5, 40, 2.5, centro="")
            h.suelta("slider-tick-normal", 5, 1, f'<rect width="5" height="1" fill="{TINTA}" fill-opacity=".55"/>')
            for e in ("normal", "focused", "pressed", "disabled"):
                h.suelta(f"slidercursor-{e}", 20, 20, self.tapa(20, e))
        else:
            super().pieza_apps(h, que)

    dock_ = False

    def pieza_plasma(self, h, que):
        self.dock_ = que == "barra"
        if que == "tarjeta_widget":
            self.modulo(h, self.c["cabeza2"])
            return None
        if que == "corredera":
            h.marco("groove", [Capa((0, 1, 0, 0), 3, (BLANCO, 0.8)), Capa((0, 0, 0, 1), 3, "#15181c")], 30, 17, (4, 4, 4, 5))
            h.marco("groove-highlight", [Capa((0, 0, 0, 1), 3, "#7a3200"), Capa((1, 1, 1, 2), 2, [(0, "#ffd08a"), (1, "#f5861c")])], 30, 17, (4, 4, 4, 5))
            for eje in ("horizontal", "vertical"):
                h.suelta(f"{eje}-slider-handle", 24, 24, self.tapa(24, "normal", eje))
                h.suelta(f"{eje}-slider-hover", 24, 24, self.tapa(24, "focused", eje))
                w, hh = (18, 26) if eje == "horizontal" else (26, 18)
                h.suelta(f"{eje}-slider-focus", 28, 28, f'<rect x="{14 - w / 2}" y="{14 - hh / 2}" width="{w}" height="{hh}" rx="4" fill="none" stroke="{self.marca}" stroke-width="1.6"/>')
                h.suelta(f"{eje}-slider-shadow", 24, 24, "")
            h.pista("hint-handle-size", 24, 24)
            h.pista("hint-stretch-borders")
            return None
        return super().pieza_plasma(h, que)

    def papel_terminal(self):
        """La rejilla fina de una pantalla fluorescente, detrás de su vidrio ahumado."""
        n = 4
        a = np.tile(m.rgb(self.terminal_["fondo"]), (n * 40, n * 40, 1))
        a[::n] = a[::n] * 1.22
        a[:, ::n] = a[:, ::n] * 1.12
        return m.ocho(a)

    # ── Marcos de ventana ───────────────────────────────────────────────────
    marco_ = dict(lados=5, abajo=6, titulo=36, sombra=(44, 28, 44, 58), radio=10, boton=22, entre=4, orilla=9, titulo_max=32)

    def marco_ventana(self, h, nombre, activa):
        k = self.marco_
        (l, a, r, b), L, B, T, R = k["sombra"], k["lados"], k["abajo"], k["titulo"], k["radio"]
        cae = [(16, 0.42, 15), (5, 0.28, 4), (1.2, 0.26, 1)] if activa else [(12, 0.28, 10), (4, 0.18, 3), (1.2, 0.18, 1)]
        margen, dentro, p = self.margen_ventana(), (l + L, a + T, r + L, b + B), (l, a, r, b)
        mas = lambda q: tuple(v + q for v in p)
        capas = [Capa(p, R, (TINTA, 0.85), grueso=1), Capa(mas(1), R - 1, (BLANCO, 0.70 if activa else 0.45), grueso=1),
                 Capa(mas(1), R - 1, [(f"{a + 1}px", BLANCO, 0.95), (f"{a + 2}px", BLANCO, 0.38), (f"{a + 20}px", BLANCO, 0.0)], "arriba"),
                 Capa(mas(1), R - 1, [(f"-{b + 5}px", TINTA, 0.0), (f"-{b + 1}px", TINTA, 0.22)], "abajo"),
                 Capa(tuple(v - 1 for v in dentro), 0, (TINTA, 0.55), grueso=1)]
        h.marco(nombre, capas, 2 * margen[0] + 60, margen[1] + margen[3] + 60, margen, centro=None, extra=self.sombra_ventana(h, cae))
        chapa = self.aluminio(self.c["cabeza2"] if activa else "#c9cdd1", 0.46 if activa else 0.30)
        for q in (nombre, nombre.replace("decoration", "decoration-maximized")):
            h.mosaico(f"{q}-center", chapa, 512, 256)
            h.pista(f"{q}-hint-tile-center")
        h.pista(f"{nombre}-hint-compose-over-border")
        h.marco(f"mask-{nombre}", [Capa(p, R, NEGRO)], margen[0] + margen[2] + 40, margen[1] + margen[3] + 40, margen)

    def boton_ventana(self, que, estado, activa, lado):
        giro, punta = self.GIROS.get(que, (20, TINTA))
        return self.bola(None, 16, lado, apagada=estado == "deactivated" or not activa and estado == "inactive", apretada=estado == "pressed", giro=giro, punta=punta,
                         signo=self.signo(que) if estado in ("hover", "pressed") else "")
