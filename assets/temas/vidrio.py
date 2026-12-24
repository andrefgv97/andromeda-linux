"""El vidrio de los temas de luz: ventanas que dejan ver, desenfocado, lo que hay detrás.

Un vidrio de estos lleva siempre lo mismo: un tinte que no llega a tapar, un grano fino de
esmerilado, el canto que agarra la luz y un reflejo que cruza la cara. Cristal brillante, Consola
luminosa y Andromeda cósmico cambian el tinte, el canto y el reflejo.

El desenfoque lo hace KWin (su efecto de siempre). Donde no lo hay, como en una máquina virtual sin
aceleración, el tinte es lo bastante sólido para leer sin él.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import materiales as m
import numpy as np
from pieles import BLANCO, NEGRO, Piel, mezcla, recorre
from piezas import Capa, cuatro
from tema import rgb255, sombra_en_piezas


class Vidrio(Piel):
    translucido = True
    opaco = 0.90                        # qué tanto tapan las ventanas de las apps
    opaco_menu = 0.95
    opaco_barra, opaco_dock, opaco_tarjeta, opaco_widget = 0.74, 0.50, 0.90, 0.62
    grano, nube = 0.034, 0.040          # el esmerilado: puntitos y manchas apenas visibles
    c_plasma = {}                       # la barra y sus menús pueden ser de otro vidrio que las ventanas
    tonos_plasma = {}
    ajustes_apps = {"translucent_windows": True, "blurring": True, "popup_blurring": True, "menu_blur_radius": 8, "tooltip_blur_radius": 5,
                    "opaque": "kaffeine,kmplayer,subtitlecomposer,kdenlive,vlc,smplayer,mpv,haruna,dragon,avidemux,digikam,VirtualBox,VirtualBoxVM,QtCreator,ardour,obs,krita,easyeffects"}

    def plasma(self):
        guardado = {k: getattr(self, k) for k in ("c", "esquema", *self.tonos_plasma)}
        if self.c_plasma:
            self.c = self.c | self.c_plasma
            self.esquema = self.esquema_de(self.c)
            self.contrastes(self.c)
        for k, v in self.tonos_plasma.items():
            setattr(self, k, v)
        super().plasma()
        for k, v in guardado.items():
            setattr(self, k, v)

    def __init__(self, salida):
        super().__init__(salida)
        n = 160
        self.esmeril = self.grano * 2 * (m.ruido(n, 1.5, 61) - 0.5) + self.nube * 2 * (m.ruido(n, 52, 62, 2) - 0.5)

    # ── El material ─────────────────────────────────────────────────────────
    def vidrio(self, color, opaco, fuerza=1.0):
        """Un mosaico RGBA de vidrio esmerilado: el grano está en qué tanto tapa, no en el color. Lleva
        pocos niveles para que pese poco: cada app lo lee al abrir."""
        a = np.clip(np.round(np.clip(opaco + self.esmeril * fuerza * min(1, 3 * (1 - opaco) + 0.25), 0, 1) * 85) * 3, 0, 255).astype(np.uint8)
        return np.dstack([np.broadcast_to(m.ocho(m.rgb(color)), (*a.shape, 3)), a])

    def lamina(self, h, nombre, color, opaco, que):
        """Un mosaico de vidrio con ese nombre. `que`: para qué es (ventana, panel, menu, barra, dock…)."""
        h.mosaico(nombre, self.vidrio(color, opaco), self.lado_)

    def superficies(self, h):
        c = self.c
        for que, color, op in (("ventana", c["ventana"], self.opaco), ("panel", self.panel, self.pagina), ("menu", c["ventana"], self.opaco_menu)):
            self.lamina(h, f"{que}-{self.id}-normal", color, op, que)

    que_ = ""
    lado_ = 160                         # lo que mide un mosaico de vidrio

    def pieza_plasma(self, h, que):
        self.que_ = que
        return super().pieza_plasma(h, que)

    def superficie(self, h, p, color):
        """El centro de la barra, del dock o de una tarjeta: esmerilado, y encima su reflejo."""
        op = {"barra": self.opaco_barra if p == "north" else self.opaco_dock, "tarjeta_widget": self.opaco_widget}.get(self.que_, self.opaco_tarjeta)
        q = p + "-" if p else ""
        self.lamina(h, f"{q}center", color, op, "dock" if self.que_ == "barra" and p != "north" else self.que_)
        h.pista(f"{q}hint-tile-center")
        h.pista(f"{q}hint-compose-over-border")
        brillo = self.reflejo(p)
        if brillo:
            x, y = h.lugar(200, 120)
            h.pieza(f"{q}overlay", x, y, 200, 120, f'<g transform="translate({x} {y})">{brillo}</g>')
            h.pista(f"{q}hint-overlay-stretch")

    def reflejo(self, p):
        """Lo que se refleja en la cara del vidrio, en 200 × 120 (se estira al tamaño de la pieza)."""
        return ""

    # ── El canto y las piezas grandes ───────────────────────────────────────
    canto = ("#ffffff", 0.85)           # la luz que corre por el borde del vidrio…
    canto_bajo = 0.35                   # …y cuánta le queda abajo
    fondo_canto = ("#38c6f4", 0.22)     # el color que se junta en el grueso del vidrio
    borde_op = 0.80                     # la línea de afuera (su color es `borde`)
    pagina = 0.42                       # cuánto tapa la hoja de una pestaña

    def orilla(self, r, arriba=0.34):
        """El canto de un vidrio grueso: línea de afuera, luz que baja, y el color que se junta adentro."""
        color, op = self.canto
        return [corona(0, r, 1, (self.borde, self.borde_op)), corona(1, r - 1, 1, [(0, color, op), (0.5, color, (op + self.canto_bajo) / 2.4), (1, color, self.canto_bajo)]),
                corona(2, r - 2, 2, self.fondo_canto), Capa(1, r - 1, [("1px", color, op * 0.30), ("9px", color, 0.0)], "arriba")]

    def barra_arriba(self, h):
        """La barra: un vidrio largo con su brillo partido y una línea de luz abajo."""
        self.tarjeta(h, "north", 0, 10, self.c["cabeza"], orilla=self.capas_barra())

    def capas_barra(self):
        color, op = self.canto
        return [Capa(0, 0, [("-2.05px", *self.fondo_canto[:1], 0.0), ("-2px", self.fondo_canto[0], 0.55), ("-1.02px", self.fondo_canto[0], 0.55), ("-1px", self.borde, 0.9)], "abajo"),
                Capa(0, 0, [("0px", color, op * 0.5), ("1px", color, op * 0.5), ("1.05px", color, 0.0)], "arriba")]

    def menu(self, h):
        """Un menú de las apps: vidrio casi sólido, con su canto."""
        s, r, c = 9, 8, self.c
        cuerpo = (c["ventana"], self.opaco_menu)
        canto = [Capa(q.orilla if not q.ancla else q.orilla, q.radio, q.pintura, q.ancla, q.grueso) for q in self.orilla(r)]
        corridas = [Capa(suma(q.orilla, s), q.radio, recorre_todo(q.pintura, s), q.ancla, q.grueso) for q in canto]
        h.marco("menu-shadow", [Capa(s + 1, r - 1, cuerpo), *corridas], 80, 80, 18, centro=None, extra=self.sombra_fuera(h, s, 18, r))
        h.marco("menu-normal", [Capa(1, 0, cuerpo), corona(0, 0, 1, (self.borde, self.borde_op))], None, None, 9, centro=None)
        for lado, (w, hh) in {"top": (10, s), "bottom": (10, s), "left": (s, 10), "right": (s, 10)}.items():
            h.pista(f"menu-shadow-hint-{lado}", w, hh)
        for e in ("pressed", "toggled", "focused"):
            h.marco(f"menuitem-{e}", self.elegido(), 30, 30, 5, centro="")
        h.suelta("menuitem-separator", 20, 9, f'<rect y="4" width="20" height="1" fill="{self.raya[0]}" fill-opacity="{self.raya[1]}"/><rect y="5" width="20" height="1" fill="{self.filo}" fill-opacity="{self.luz}"/>')
        for e in ("normal", "focused"):
            h.suelta(f"menuitem-tearoff-{e}", 20, 8, f'<rect x="4" y="3" width="12" height="2" rx="1" fill="{self.marca}" fill-opacity=".5"/>')

    def pestanas(self, h):
        """Láminas de vidrio: la abierta sigue en la hoja de abajo."""
        c, r, r1, k = self.c, (7, 7, 0, 0), (6, 6, 0, 0), (self.borde, self.borde_op * 0.8)
        hoja, luz = (self.panel, self.pagina), self.canto[0]
        for e in ("normal", "focused", "pressed", "toggled"):
            if e == "toggled":
                capas = [Capa((1, 2, 1, 0), r1, hoja), corona((0, 1, 0, -2), r, 1, k), Capa((1, 2, 1, 0), r1, [("2px", luz, 0.75), ("3px", luz, 0.50), (1, luz, 0.0)])]
            else:
                op = {"normal": 0.16, "focused": 0.34, "pressed": 0.10}[e]
                capas = [Capa((1, 3, 1, 1), r1, [(0, luz, op), (0.5, luz, op * 0.4), (1, c["cabeza2"], 0.30)]), corona((0, 2, 0, -2), r, 1, (k[0], k[1] * 0.75)), Capa(0, 0, [("-1.02px", k[0], 0.0), ("-1px", *k)])]
            h.marco(f"tab-{e}", capas, 50, 34, (8, 9, 8, 5), centro="")
        h.marco("tab-focus", self.aro((4, 4, 2, 2), (3, 5, 3, 3)), 50, 34, (8, 9, 8, 5), centro="")
        h.marco("tabframe-normal", [Capa(1, (0, 3, 3, 3), hoja), corona(0, (0, 4, 4, 4), 1, k), corona(1, (0, 3, 3, 3), 1, (luz, 0.40))], 40, 40, 5, centro="")

    def sombra_fuera(self, h, orilla, margen, r):
        return self.con_luz(h, sombra_en_piezas(h, orilla, margen, r, self.sombra_menu, self.color_sombra), orilla, margen, r, .5)

    def con_luz(self, h, cae, orilla, margen, r, talla=1.0):
        """La sombra y, si el tema es de neón, su resplandor."""
        if not self.resplandor:
            return cae
        color, luces = self.resplandor
        brilla = sombra_en_piezas(h, orilla, margen, r, [(s * talla, op, 0) for s, op, _ in luces], [int(v) for v in rgb255(color).split(",")])
        return lambda *q: cae(*q) + brilla(*q)

    # ── Marcos de ventana ───────────────────────────────────────────────────
    def capas_marco(self, activa, p, dentro, R):
        """Las capas del marco de una ventana. `p`: dónde empieza; `dentro`: dónde empieza la app."""
        raise NotImplementedError

    def cae_ventana(self, activa):
        return [(18, 0.40, 16), (5, 0.26, 4), (1.2, 0.26, 1)] if activa else [(13, 0.26, 11), (4, 0.18, 3), (1.2, 0.18, 1)]

    def marco_ventana(self, h, nombre, activa):
        k = self.marco_
        (l, a, r, b), L, B, T, R = k["sombra"], k["lados"], k["abajo"], k["titulo"], k["radio"]
        margen, dentro, p = self.margen_ventana(), (l + L, a + T, r + L, b + B), (l, a, r, b)
        medidas = (2 * margen[0] + 60, margen[1] + margen[3] + 60, margen)
        cae = self.sombra_ventana(h, self.cae_ventana(activa))
        h.marco(nombre, self.capas_marco(activa, p, dentro, R), *medidas, centro=None, extra=self.con_luz(h, cae, k["sombra"], margen, R) if activa else cae)
        h.marco(f"mask-{nombre}", [Capa(p, R, NEGRO)], *medidas)
        if activa:
            h.marco("mask", [Capa(p, R, NEGRO)], *medidas)      # con esta se pide el desenfoque
        # Sin pieza de en medio, KSvg cree que el marco no existe: va una vacía, y ahí se ve la app.
        h.suelta(f"{nombre}-center", 4, 4, "")
        maxi = nombre.replace("decoration", "decoration-maximized")
        h.marco(maxi, self.capas_marco(activa, (-3, -3, -3, -3), (0, k["titulo_max"], 0, 0), 0), 60, k["titulo_max"] + 20, (4, k["titulo_max"], 4, 4))

    def boton_ventana(self, que, estado, activa, lado):
        return self.bola(self.tono_boton(que), 16, lado, apagada=estado == "deactivated" or not activa and estado == "inactive", apretada=estado == "pressed", signo=self.signo(que) if estado in ("hover", "pressed") else "")


def corona(orilla, radio, grueso, pintura):
    """Un aro parejo de ese grueso, metido `orilla` pixeles."""
    return Capa(orilla, radio, pintura, grueso=grueso)


def recorre_todo(pintura, q):
    """La misma pintura para una pieza que empieza q pixeles más adentro."""
    return recorre(pintura, q, -q)


def suma(orillas, q):
    return tuple(v + q for v in cuatro(orillas))


__all__ = ["BLANCO", "NEGRO", "Capa", "Vidrio", "corona", "mezcla", "suma"]
