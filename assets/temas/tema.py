#!/usr/bin/env python3
"""Andromeda Linux — un tema completo: colores, ventanas, barra, menús, apps y terminal.

Cada tema (lino.py, cristal.py…) dice de qué material es cada cosa; aquí se arman los archivos:

  colores()    color-schemes/Andromeda*.colors
  plasma()     plasma/desktoptheme/andromeda-*/        barra, dock, menús y avisos
  marcos()     aurorae/themes/Andromeda*/              marcos y botones de las ventanas
  apps()       Kvantum/Andromeda*/                     botones, listas, menús… de las apps
  terminal()   konsole/Andromeda*.{colorscheme,profile}
  editor()     org.kde.syntax-highlighting/themes/andromeda-*.theme
  forro()      andromeda/forros/COLOR/                 el material de la vista de carpetas, si es otro
  global_()    plasma/look-and-feel/org.andromeda.*/   lo que se elige en Ajustes

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import importlib
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np
from piezas import Hoja, cuatro, sombra

ESTADOS = ("normal", "focused", "pressed", "toggled")


def rgb255(c):
    c = c.lstrip("#")
    return ",".join(str(int(c[i:i + 2], 16)) for i in (0, 2, 4))


def mezcla(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


def luminancia(c):
    v = [int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contraste(a, b):
    a, b = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def ini(secciones):
    """{«Grupo»: {clave: valor}} → texto de un archivo de ajustes."""
    return "\n".join(f"[{g}]\n" + "".join(f"{k}={str(v).lower() if isinstance(v, bool) else v}\n" for k, v in c.items()) for g, c in secciones.items())


def sombra_en_piezas(h, orillas, margen, radio, capas, color=(0, 0, 0)):
    """Una función que pone, detrás de cada pieza de un marco, el pedazo de sombra que le toca (o de
    resplandor, si lleva color). La sombra se calcula para algo grande: en medio de cada lado es
    pareja y se puede repetir."""
    (l, a, r, b), (_, _, mr, mb), o = cuatro(orillas), cuatro(margen), int(max(cuatro(orillas)))
    lado = 2 * o + 260
    s = sombra(lado, lado, radio, o, 0, 0, color=color, capas=capas)
    s = s[int(o - a):int(o + lado + b), int(o - l):int(o + lado + r)]
    H, W = s.shape[:2]

    def pon(pieza, x, y, w, hh):
        fx = 0 if "left" in pieza else W - mr if "right" in pieza else (W - w) / 2
        fy = 0 if pieza.startswith("top") else H - mb if pieza.startswith("bottom") else (H - hh) / 2
        p = s[int(fy):int(fy + hh), int(fx):int(fx + w)]
        return h.imagen(p, x, y, w, hh) if p.size and p[..., 3].any() else ""
    return pon


def encima(a, b):
    """Una imagen RGBA sobre otra."""
    x, y = a.astype(np.float32) / 255, b.astype(np.float32) / 255
    al = y[..., 3:] + x[..., 3:] * (1 - y[..., 3:])
    c = (y[..., :3] * y[..., 3:] + x[..., :3] * x[..., 3:] * (1 - y[..., 3:])) / np.maximum(al, 1e-6)
    return np.clip(np.dstack([c, al]) * 255 + .5, 0, 255).astype(np.uint8)


def circulo(cx, cy, r, relleno, mas=""):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" {relleno} {mas}/>'


# El tamaño que dice tener cada archivo del estilo de fábrica de Plasma (breeze, plasma-framework 6).
# Al cambiar de tema, KSvg mide algunas piezas nuevas con la regla del archivo anterior: si los dos
# archivos dicen medir distinto, la barra crece en esa proporción y Plasma guarda ese grueso. Así, los
# nuestros dicen medir lo mismo que los suyos, aunque lo dibujado se salga de la hoja: cada pieza se
# pide por su nombre y no se recorta.
HOJAS = {
    **{x: (157, 64) for x in ("dialogs/background", "widgets/panel-background", "widgets/tooltip")},
    "widgets/background": (148, 148), "widgets/translucentbackground": (121, 56), "widgets/button": (288, 224), "widgets/tasks": (144, 126),
    "widgets/bar_meter_horizontal": (22, 17), "widgets/bar_meter_vertical": (22, 17), "widgets/busywidget": (136, 136), "widgets/checkmarks": (16, 32),
    "widgets/frame": (17, 57), "widgets/line": (3, 1), "widgets/lineedit": (80, 30), "widgets/listitem": (128, 300), "widgets/menubaritem": (126, 42),
    "widgets/pager": (50, 50), "widgets/plasmoidheading": (173, 56), "widgets/radiobutton": (60, 40), "widgets/scrollbar": (48, 48), "widgets/slider": (128, 128),
    "widgets/switch": (51, 59), "widgets/tabbar": (744, 1052), "widgets/viewitem": (257, 161),
}


class Tema:
    id = ""                     # lino
    clave = ""                  # Lino (para los nombres de archivo)
    nombre = {"es": "", "en": ""}
    descripcion = {"es": "", "en": ""}
    oscuro = True
    letras = {}                 # texto, titulos, ventana (nombres de familia)
    iconos = "breeze-dark"
    translucido = False         # ventanas de vidrio, con lo de atrás desenfocado
    borde_ventana = "Normal"    # el grueso que pide su marco; None: el de fábrica
    c = {}                      # colores con nombre

    def __init__(self, salida):
        self.salida = Path(salida)

    @property
    def Nombre(self):
        return "Andromeda" + self.clave

    @property
    def estilo(self):
        return "andromeda-" + self.id

    def escribe(self, ruta, texto):
        r = self.salida / ruta
        r.parent.mkdir(parents=True, exist_ok=True)
        r.write_text(texto, encoding="utf-8")

    def sobre(self, que, fondo):
        """El color con nombre que se lee sobre ese fondo: en los claros, su versión oscura («mal_osc»)."""
        return self.c[que + "_osc"] if luminancia(self.c[fondo]) > 0.3 and que + "_osc" in self.c else self.c[que]

    # ── Colores de las apps ─────────────────────────────────────────────────
    def esquema_de(self, c):
        """Un esquema de color de KDE con esos colores."""
        fondo = {"Complementary": c["ventana"], "Header": c["cabeza"], "Selection": c["seleccion"], "Tooltip": c["globo"], "View": c["vista"], "Window": c["ventana"], "Button": c["boton"]}
        alterno = {"View": c["vista2"], "Button": c["boton2"], "Selection": c["seleccion2"], "Window": c["ventana2"], "Header": c["cabeza2"], "Tooltip": c["globo2"], "Complementary": c["ventana2"]}
        texto = {k: c["texto"] for k in fondo} | {"Selection": c["sobre_seleccion"], "Tooltip": c["sobre_globo"], "Button": c["sobre_boton"]}
        s = {"ColorEffects:Disabled": {"Color": rgb255(c["ventana2"]), "ColorAmount": 0, "ColorEffect": 0, "ContrastAmount": 0.6, "ContrastEffect": 1, "IntensityAmount": 0.05, "IntensityEffect": 2},
             "ColorEffects:Inactive": {"ChangeSelectionColor": True, "Color": rgb255(c["ventana2"]), "ColorAmount": 0.02, "ColorEffect": 0, "ContrastAmount": 0.1, "ContrastEffect": 0, "Enable": False, "IntensityAmount": 0, "IntensityEffect": 0}}
        for g in ("Button", "Complementary", "Header", "Header][Inactive", "Selection", "Tooltip", "View", "Window"):
            b = g.split("]")[0]
            suave = mezcla(texto[b], fondo[b], 0.34)
            claro = luminancia(fondo[b]) > 0.3
            de = lambda k: c[k + "_osc"] if claro and k + "_osc" in c else c[k]
            s[f"Colors:{g}"] = {
                "BackgroundAlternate": rgb255(alterno[b]), "BackgroundNormal": rgb255(fondo[b]), "DecorationFocus": rgb255(c["foco"]), "DecorationHover": rgb255(c.get("roce", c["foco"])),
                "ForegroundActive": rgb255(texto[b] if b == "Selection" else de("activo")), "ForegroundInactive": rgb255(suave),
                "ForegroundLink": rgb255(texto[b] if b == "Selection" else de("enlace")), "ForegroundNegative": rgb255(de("mal")), "ForegroundNeutral": rgb255(de("ojo")),
                "ForegroundNormal": rgb255(texto[b]), "ForegroundPositive": rgb255(de("bien")), "ForegroundVisited": rgb255(texto[b] if b == "Selection" else de("visitado"))}
        s["General"] = {"ColorScheme": self.Nombre, "Name": self.nombre["en"], "Name[es]": self.nombre["es"], "TitlebarIsAccentColored": False, "shadeSortColumn": True}
        s["KDE"] = {"contrast": 4, "frameContrast": 0.2}
        marco, marco2 = c.get("marco", c["cabeza"]), c.get("marco2", c["cabeza2"])
        s["WM"] = {"activeBackground": rgb255(marco), "activeBlend": rgb255(c["texto"]), "activeForeground": rgb255(c["titulo"]),
                   "inactiveBackground": rgb255(marco2), "inactiveBlend": rgb255(c["texto2"]), "inactiveForeground": rgb255(mezcla(c["titulo"], marco2, 0.42) if "marco" in c else c["texto2"])}
        return ini(s)

    def colores(self):
        c = self.c
        self.esquema = self.esquema_de(c)
        self.escribe(f"color-schemes/{self.Nombre}.colors", self.esquema)
        self.contrastes(c)

    def contrastes(self, c):
        for a, b, minimo in (("texto", "ventana", 7), ("texto", "vista", 7), ("texto2", "ventana", 4.5), ("sobre_seleccion", "seleccion", 4.5), ("sobre_boton", "boton", 4.5),
                             ("sobre_globo", "globo", 7), ("titulo", "marco" if "marco" in c else "cabeza", 4.5), ("texto", "cabeza", 4.5)):
            if contraste(c[a], c[b]) < minimo:
                print(f"  ojo: {self.id}: {a} sobre {b} solo tiene {contraste(c[a], c[b]):.2f} de contraste (quiero {minimo})")

    # ── Apps (Kvantum) ──────────────────────────────────────────────────────
    ajustes_apps = {}           # lo que cambia de [%General]

    @property
    def franja(self):
        """Los renglones alternos de una lista: una sombra que deja ver el material de abajo, no un color plano."""
        return "#0000002e" if self.oscuro else "#0000000f"
    secciones_apps = {}         # lo que cambia de cada sección

    def pieza_apps(self, h, que):
        """Dibuja en la hoja `h` una familia de piezas. Cada tema la completa."""

    def apps(self):
        c = self.c
        h = Hoja()
        for que in ("ventana", "boton", "herramienta", "combo", "entrada", "marco", "grupo", "casilla", "punto", "foco", "pestana", "encabezado", "barra", "riel", "deslizador", "avance",
                    "lista", "separador", "menu", "globo", "flechas", "perilla", "ventanita", "agarre"):
            self.pieza_apps(h, que)
        general = {"author": "Andromeda Linux", "comment": self.descripcion["en"], "x11drag": "menubar_and_primary_toolbar", "alt_mnemonic": True, "left_tabs": True, "attach_active_tab": True,
                   "joined_inactive_tabs": False, "scroll_arrows": False, "scroll_width": 13, "scroll_min_extent": 48, "scrollable_menu": True, "composite": True, "menu_shadow_depth": 9, "tooltip_shadow_depth": 6,
                   "translucent_windows": False, "blurring": False, "popup_blurring": False, "splitter_width": 2, "slider_width": 6, "slider_handle_width": 20, "slider_handle_length": 20,
                   "tickless_slider_handle_size": 20, "check_size": 18, "progressbar_thickness": 14, "spread_progressbar": True, "textless_progressbar": False, "menubar_mouse_tracking": True, "toolbar_item_spacing": 2,
                   "inline_spin_indicators": True, "combo_as_lineedit": True, "combo_menu": True, "spread_menuitems": False, "fill_rubberband": False, "animate_states": True, "groupbox_top_label": True,
                   "menu_separator_height": 9, "layout_spacing": 6, "layout_margin": 9, "small_icon_size": 16, "large_icon_size": 32, "button_icon_size": 16, "toolbar_icon_size": 22, "submenu_overlap": 4,
                   "dark_titlebar": self.oscuro, "respect_DE": True, "no_inactiveness": True,
                   "opaque": "kaffeine,kmplayer,subtitlecomposer,kdenlive,vlc,smplayer,avidemux,digikam,VirtualBox,VirtualBoxVM,QtCreator,ardour,obs"} | self.ajustes_apps
        colores = {"window.color": c["ventana"], "base.color": c["vista"], "alt.base.color": self.franja, "button.color": c["boton"], "light.color": mezcla(c["ventana"], "#ffffff", 0.22),
                   "mid.light.color": mezcla(c["ventana"], "#ffffff", 0.12), "dark.color": mezcla(c["ventana"], "#000000", 0.55), "mid.color": mezcla(c["ventana"], "#000000", 0.22), "shadow.color": "#000000",
                   "highlight.color": c["seleccion"], "inactive.highlight.color": c["seleccion2"], "tooltip.base.color": c["globo"], "text.color": c["texto"], "window.text.color": c["texto"],
                   "button.text.color": c["sobre_boton"], "disabled.text.color": mezcla(c["texto"], c["ventana"], 0.52), "tooltip.text.color": c["sobre_globo"], "highlight.text.color": c["sobre_seleccion"],
                   "link.color": self.sobre("enlace", "vista"), "link.visited.color": self.sobre("visitado", "vista"), "progress.indicator.text.color": c["sobre_seleccion"]}
        letra = lambda color: {f"text.{k}.color": color for k in ("normal", "focus", "press", "toggle")}
        barra = c["texto"] if "marco" in c else c["titulo"]          # lo escrito en las barras de herramientas
        base = {
            "Hacks": {"transparent_ktitle_label": True, "transparent_menutitle": True, "transparent_dolphin_view": True, "respect_darkness": True, "kcapacitybar_as_progressbar": True,
                      "force_size_grip": False, "tint_on_mouseover": 0, "no_selection_tint": True, "disabled_icon_opacity": 55, "iconless_pushbutton": False, "transparent_arrow_button": True,
                      "middle_click_scroll": False, "lxqtmainmenu_iconsize": 22, "normal_default_pushbutton": True, "single_top_toolbar": False},
            "PanelButtonCommand": {"frame": True, "frame.element": "button", "frame.top": 7, "frame.bottom": 8, "frame.left": 9, "frame.right": 9, "interior": True, "interior.element": "button", "indicator.size": 11,
                                   "indicator.element": "arrow", "text.margin": True, "text.margin.top": 1, "text.margin.bottom": 1, "text.margin.left": 6, "text.margin.right": 6, "text.iconspacing": 6,
                                   "text.shadow": False, "min_width": "+0.3font", "min_height": "+0.1font", "focusFrame": True} | letra(c["sobre_boton"]),
            "PanelButtonTool": {"inherits": "PanelButtonCommand", "frame.element": "tbutton", "interior.element": "tbutton", "frame.top": 6, "frame.bottom": 6, "frame.left": 6, "frame.right": 6,
                                "text.margin.left": 3, "text.margin.right": 3, "text.margin.top": 0, "text.margin.bottom": 0, "min_width": "+0", "min_height": "+0"},
            "ToolbarButton": {"frame": True, "frame.element": "tbutton", "interior.element": "tbutton", "indicator.element": "arrow"} | letra(barra),
            "Dock": {"frame": False, "interior": False} | letra(c["texto"]),
            "DockTitle": {"inherits": "Dock", "text.bold": True, "text.margin.top": 3, "text.margin.bottom": 3, "text.margin.left": 6, "text.margin.right": 3},
            "IndicatorSpinBox": {"inherits": "LineEdit", "indicator.element": "arrow", "indicator.size": 10},
            "RadioButton": {"inherits": "CheckBox", "interior.element": "radio"},
            "CheckBox": {"frame": False, "interior": True, "interior.element": "checkbox", "text.margin.top": 2, "text.margin.bottom": 2, "text.margin.left": 4, "text.margin.right": 4, "text.margin": True,
                         "focusRectElement": "focus"} | letra(c["texto"]),
            "Focus": {"frame": True, "interior": False, "frame.element": "focus", "frame.top": 2, "frame.bottom": 2, "frame.left": 2, "frame.right": 2, "frame.patternsize": 0},
            "GenericFrame": {"frame": True, "interior": False, "frame.element": "common", "frame.top": 5, "frame.bottom": 5, "frame.left": 5, "frame.right": 5},
            "LineEdit": {"frame": True, "frame.element": "lineedit", "interior": True, "interior.element": "lineedit", "frame.top": 6, "frame.bottom": 6, "frame.left": 7, "frame.right": 7,
                         "text.margin": True, "text.margin.top": 2, "text.margin.bottom": 3, "text.margin.left": 3, "text.margin.right": 3, "indicator.element": "arrow-down", "indicator.size": 11},
            "ToolbarLineEdit": {"frame.element": "lineedit", "interior.element": "lineedit"},
            "DropDownButton": {"inherits": "PanelButtonCommand", "indicator.element": "arrow-down", "indicator.size": 11},
            "IndicatorArrow": {"indicator.element": "arrow", "indicator.size": 11},
            "ToolboxTab": letra(c["texto"]),
            "Tab": {"frame": True, "interior": True, "frame.element": "tab", "interior.element": "tab", "indicator.element": "tab", "indicator.size": 15, "frame.top": 9, "frame.bottom": 5, "frame.left": 8, "frame.right": 8,
                    "text.margin": True, "text.margin.left": 7, "text.margin.right": 7, "text.margin.top": 1, "text.margin.bottom": 1, "text.iconspacing": 6, "focusFrame": True} | letra(c["texto"]),
            "TabFrame": {"frame": True, "interior": True, "frame.element": "tabframe", "interior.element": "tabframe", "frame.top": 5, "frame.bottom": 5, "frame.left": 5, "frame.right": 5},
            "TabBarFrame": {"frame": False, "interior": False},
            "TreeExpander": {"frame": False, "interior": False, "indicator.element": "tree", "indicator.size": 11},
            "HeaderSection": {"frame": True, "interior": True, "frame.element": "header", "interior.element": "header", "indicator.element": "arrow", "indicator.size": 9, "frame.top": 1, "frame.bottom": 2, "frame.left": 1,
                              "frame.right": 1, "text.margin": True, "text.margin.top": 4, "text.margin.bottom": 4, "text.margin.left": 6, "text.margin.right": 6} | letra(c["texto"]),
            "SizeGrip": {"indicator.element": "sizegrip"},
            "Toolbar": {"frame": True, "interior": True, "frame.element": "toolbar", "interior.element": "toolbar", "indicator.element": "toolbar", "indicator.size": 5, "frame.top": 0, "frame.bottom": 2, "frame.left": 0,
                        "frame.right": 0} | letra(barra),
            "Scrollbar": {"indicator.element": "arrow", "indicator.size": 9},
            "ScrollbarGroove": {"frame": True, "interior": True, "frame.element": "groove", "interior.element": "groove", "frame.top": 6, "frame.bottom": 6, "frame.left": 6, "frame.right": 6},
            "ScrollbarSlider": {"frame": True, "interior": True, "frame.element": "scrollbarslider", "interior.element": "scrollbarslider", "frame.top": 6, "frame.bottom": 6, "frame.left": 6, "frame.right": 6,
                                "indicator.element": "grip", "indicator.size": 11},
            "Slider": {"frame": True, "interior": True, "frame.element": "slider", "interior.element": "slider", "frame.top": 3, "frame.bottom": 3, "frame.left": 3, "frame.right": 3},
            "SliderCursor": {"frame": False, "interior": True, "interior.element": "slidercursor"},
            "Progressbar": {"frame": True, "interior": True, "frame.element": "progress", "interior.element": "progress", "frame.top": 6, "frame.bottom": 6, "frame.left": 6, "frame.right": 6, "text.margin": False} | letra(c["texto"]),
            "ProgressbarContents": {"frame": True, "interior": True, "frame.element": "progress-pattern", "interior.element": "progress-pattern", "frame.top": 6, "frame.bottom": 6, "frame.left": 6, "frame.right": 6},
            "ItemView": {"frame": True, "interior": True, "frame.element": "itemview", "interior.element": "itemview", "frame.top": 5, "frame.bottom": 5, "frame.left": 5, "frame.right": 5, "text.margin": True,
                         "text.margin.top": 0, "text.margin.bottom": 0, "text.margin.left": 3, "text.margin.right": 3, "text.iconspacing": 6,
                         "text.normal.color": c["texto"], "text.focus.color": c["texto"], "text.press.color": c["sobre_seleccion"], "text.toggle.color": c["sobre_seleccion"]},
            "Splitter": {"frame": False, "interior": True, "interior.element": "splitter", "indicator.element": "splitter-grip", "indicator.size": 26},
            "Menu": {"frame": True, "interior": True, "frame.element": "menu", "interior.element": "menu", "frame.top": 9, "frame.bottom": 9, "frame.left": 9, "frame.right": 9} | letra(c["texto"]),
            "MenuItem": {"frame": True, "interior": True, "frame.element": "menuitem", "interior.element": "menuitem", "indicator.element": "menuitem", "indicator.size": 11, "frame.top": 5, "frame.bottom": 5, "frame.left": 5,
                         "frame.right": 5, "text.margin": True, "text.margin.top": 1, "text.margin.bottom": 1, "text.margin.left": 4, "text.margin.right": 4, "text.iconspacing": 8, "min_height": "2font",
                         "text.normal.color": c["texto"], "text.focus.color": c["sobre_seleccion"], "text.press.color": c["sobre_seleccion"], "text.toggle.color": c["sobre_seleccion"]},
            "MenuBar": {"frame": False, "interior": False, "text.margin": True, "text.margin.top": 3, "text.margin.bottom": 3} | letra(barra),
            "MenuBarItem": {"frame": True, "interior": True, "frame.element": "tbutton", "interior.element": "tbutton", "frame.top": 6, "frame.bottom": 6, "frame.left": 6, "frame.right": 6, "text.margin": True,
                            "text.margin.top": 0, "text.margin.bottom": 0, "text.margin.left": 3, "text.margin.right": 3} | letra(barra),
            "TitleBar": {"frame": False, "interior": True, "interior.element": "titlebar", "indicator.element": "mdi", "indicator.size": 14, "text.margin": True, "text.margin.top": 4, "text.margin.bottom": 4, "text.margin.left": 6,
                         "text.margin.right": 6, "text.bold": True} | letra(barra),
            "ComboBox": {"inherits": "PanelButtonCommand", "frame.element": "combo", "interior.element": "combo", "text.margin.left": 3, "text.margin.right": 3, "indicator.element": "combo-down"},
            "GroupBox": {"frame": True, "interior": True, "frame.element": "group", "interior.element": "group", "frame.top": 6, "frame.bottom": 6, "frame.left": 6, "frame.right": 6, "text.bold": True, "text.margin": False} | letra(c["texto"]),
            "ToolTip": {"frame": True, "interior": True, "frame.element": "tooltip", "interior.element": "tooltip", "frame.top": 6, "frame.bottom": 6, "frame.left": 6, "frame.right": 6} | letra(c["sobre_globo"]),
            "Window": {"interior": True, "interior.element": f"ventana-{self.id}"},
        }
        for seccion, cambios in self.secciones_apps.items():
            base[seccion] = base.get(seccion, {}) | cambios
        orden = {"%General": general, "GeneralColors": colores} | base
        self.escribe(f"Kvantum/{self.Nombre}/{self.Nombre}.kvconfig", ini(orden))
        return h.guarda(self.salida / f"Kvantum/{self.Nombre}/{self.Nombre}.svg")

    # ── Marcos de ventana (Aurorae) ─────────────────────────────────────────
    # Todo en pixeles: alrededor de la ventana, la barra del título, la sombra y el radio de las esquinas.
    marco_ = dict(lados=4, abajo=4, titulo=34, sombra=(40, 28, 40, 54), radio=10, boton=20, entre=4, orilla=8, titulo_max=30)
    botones_ventana = ("close", "minimize", "maximize", "restore", "alldesktops", "keepabove", "keepbelow", "shade", "help")

    def marco_ventana(self, h, nombre, activa):
        """Dibuja el marco completo (con su sombra) y el de la ventana maximizada."""

    def boton_ventana(self, que, estado, activa, lado):
        """El dibujo de un botón de ventana, de lado × lado."""
        return ""

    def marcos(self):
        k, c = self.marco_, self.c
        d = f"aurorae/themes/{self.Nombre}"
        h = Hoja()
        self.marco_ventana(h, "decoration", True)
        self.marco_ventana(h, "decoration-inactive", False)
        h.guarda(self.salida / d / "decoration.svg")
        for que in self.botones_ventana:
            b = Hoja()
            for estado, activa in (("active", True), ("hover", True), ("pressed", True), ("deactivated", True), ("inactive", False), ("hover-inactive", False)):
                b.suelta(f"{estado}-center", k["boton"], k["boton"], self.boton_ventana(que, estado.split("-")[0], activa, k["boton"]))
            b.guarda(self.salida / d / f"{que}.svg")
        l, a, r, b = k["sombra"]
        arriba = (k["titulo"] - k["boton"]) / 2
        maxi = (k["titulo_max"] - k["boton"]) / 2
        self.escribe(f"{d}/{self.Nombre}rc", ini({
            "General": {"ActiveTextColor": rgb255(c["titulo"]), "InactiveTextColor": rgb255(mezcla(c["titulo"], c.get("marco2", c["cabeza2"]), 0.42)), "TitleAlignment": "Center", "TitleVerticalAlignment": "Center",
                        "ButtonGroupHover": True, "Animation": 0, "DecorationPosition": 0},
            "Layout": {"BorderLeft": k["lados"], "BorderRight": k["lados"], "BorderBottom": k["abajo"], "TitleHeight": k["boton"], "TitleEdgeTop": int(arriba + 0.5), "TitleEdgeBottom": int(arriba),
                       "TitleEdgeLeft": k["orilla"], "TitleEdgeRight": k["orilla"], "TitleEdgeTopMaximized": int(maxi + 0.5), "TitleEdgeBottomMaximized": int(maxi), "TitleEdgeLeftMaximized": k["orilla"],
                       "TitleEdgeRightMaximized": k["orilla"], "TitleBorderLeft": 8, "TitleBorderRight": 8, "ButtonWidth": k["boton"], "ButtonHeight": k["boton"], "ButtonSpacing": k["entre"],
                       "ButtonMarginTop": 0, "ExplicitButtonSpacer": 8, "PaddingLeft": l, "PaddingTop": a, "PaddingRight": r, "PaddingBottom": b}}))
        self.escribe(f"{d}/metadata.json", json.dumps({"KPlugin": {"Authors": [{"Name": "Andromeda Linux"}], "Description": self.descripcion["en"], "Description[es]": self.descripcion["es"], "Id": self.Nombre,
                     "License": "Apache-2.0", "Name": self.nombre["en"], "Name[es]": self.nombre["es"], "Version": "1.0"}}, ensure_ascii=False, indent=4) + "\n")

    color_sombra = (0, 0, 0)    # de qué color caen las sombras de ventanas, menús y avisos

    def sombra_ventana(self, h, capas):
        """La sombra de una ventana, lista para ir detrás de cada pieza del marco."""
        k = self.marco_
        return sombra_en_piezas(h, k["sombra"], self.margen_ventana(), k["radio"], capas, self.color_sombra)

    def margen_ventana(self):
        """Las esquinas del marco se meten bajo la ventana: así cabe entera la curva de la sombra."""
        k, m = self.marco_, 44
        l, a, r, b = k["sombra"]
        return l + k["lados"] + m, a + k["titulo"] + 12, r + k["lados"] + m, b + k["abajo"] + m

    # ── Barra, dock, menús y avisos (Plasma) ────────────────────────────────
    ajustes_plasma = {}
    piezas_plasma = {"widgets/panel-background": "barra", "dialogs/background": "tarjeta", "widgets/background": "tarjeta_widget", "widgets/translucentbackground": "tarjeta_widget", "widgets/tooltip": "globo",
                     "widgets/tasks": "fichas", "widgets/viewitem": "elegidos", "widgets/listitem": "renglones", "widgets/button": "teclas", "widgets/lineedit": "entradas", "widgets/plasmoidheading": "cabeceras",
                     "widgets/menubaritem": "menubar", "widgets/switch": "interruptor", "widgets/slider": "corredera", "widgets/scrollbar": "rodillo", "widgets/checkmarks": "marcas", "widgets/radiobutton": "radio",
                     "widgets/bar_meter_horizontal": "medidor", "widgets/bar_meter_vertical": "medidor_v", "widgets/tabbar": "lengueta", "widgets/pager": "escritorios", "widgets/frame": "marcos_p", "widgets/line": "linea",
                     "widgets/busywidget": "carrete", "widgets/andromeda-placa": "placa"}

    def pieza_plasma(self, h, que):
        """Dibuja uno de los archivos del estilo de Plasma. Lo que no se dibuje sale del estilo de fábrica."""
        return False

    def plasma(self):
        d = f"plasma/desktoptheme/{self.estilo}"
        for archivo, que in self.piezas_plasma.items():
            h = Hoja()
            if self.pieza_plasma(h, que) is not False:
                h.guarda(self.salida / d / f"{archivo}.svgz", HOJAS.get(archivo, (100, 100)))
        self.escribe(f"{d}/colors", self.esquema)
        self.escribe(f"{d}/plasmarc", ini({"Wallpaper": {"defaultWallpaperTheme": self.Nombre, "defaultFileSuffix": ".jpg", "defaultWidth": 1920, "defaultHeight": 1080},
                                           "BlurBehindEffect": {"enabled": self.translucido}, "ContrastEffect": {"enabled": False}, "AdaptiveTransparency": {"enabled": False}} | self.ajustes_plasma))
        self.escribe(f"{d}/metadata.json", json.dumps({"KPackageStructure": "Plasma/Theme", "KPlugin": {"Authors": [{"Name": "Andromeda Linux"}], "Category": "", "Description": self.descripcion["en"],
                     "Description[es]": self.descripcion["es"], "Id": self.estilo, "License": "Apache-2.0", "Name": self.nombre["en"], "Name[es]": self.nombre["es"], "Version": "1.0"}, "X-Plasma-API": "5.0"}, ensure_ascii=False, indent=4) + "\n")

    resplandor = None           # (color, capas): la luz que echa alrededor, si es de neón

    def sombra_kwin(self, h, radio, orilla, capas, dentro=34, prefijo="shadow"):
        """La sombra de un menú o de la barra: la dibuja KWin alrededor de la ventana."""
        lado = 2 * (orilla + dentro) + 24
        s = sombra(lado - 2 * orilla, lado - 2 * orilla, radio, orilla, 0, 0, color=self.color_sombra, capas=capas)
        if self.resplandor:
            color, luces = self.resplandor
            s = encima(s, sombra(lado - 2 * orilla, lado - 2 * orilla, radio, orilla, 0, 0, color=[int(v) for v in rgb255(color).split(",")], capas=luces))
        h.rebana(prefijo, s, orilla + dentro)
        h.suelta(f"{prefijo}-center", 4, 4, "")
        h.margenes(prefijo, orilla, orilla, orilla, orilla)

    # ── El forro de Archivos ────────────────────────────────────────────────
    # La vista de carpetas puede llevar otro material que el resto de la ventana. Kvantum no sabe: lo
    # pone nuestro complemento de Dolphin (forro/forro.cpp).
    forro_ = None               # {"sombra": la que echa el marco (0 a 100), "hilo": la costura de la barrita de abajo}

    def telas(self):
        """(el de la vista, el de la barrita de abajo): mosaicos RGB, al doble de tamaño."""

    def forro(self):
        """Lo guarda con el color de sus listas por nombre: así se quita solo si se cambia de colores."""
        if not self.forro_:
            return
        donde = f"andromeda/forros/{self.c['vista'].lstrip('#')}"
        self.escribe(f"{donde}/forro.ini", ini({"Vista": {"Material": "vista.jpg", "Sombra": self.forro_["sombra"]}, "Etiqueta": {"Material": "etiqueta.jpg", "Hilo": self.forro_["hilo"]}}))
        for nombre, a in zip(("vista", "etiqueta"), self.telas(), strict=True):
            cv2.imwrite(str(self.salida / donde / f"{nombre}.jpg"), a[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])

    # ── Terminal (Konsole) ──────────────────────────────────────────────────
    # fondo, texto y los 16 colores: ocho normales y ocho intensos. `papel` dibuja su fondo, en mosaico.
    terminal_ = {}

    def papel_terminal(self):
        """El mosaico que va detrás del texto de la terminal, o None si es liso."""
        return

    def terminal(self):
        k = self.terminal_
        if not k:
            return
        nombre = f"Andromeda{self.clave}"
        tono = lambda c: {"Color": rgb255(c)}
        general = {"Description": self.nombre["en"], "Description[es]": self.nombre["es"], "Opacity": k.get("opacidad", 1), "Blur": k.get("opacidad", 1) < 1, "ColorRandomization": False}
        papel = self.papel_terminal()
        if papel is not None:
            ruta = f"konsole/andromeda-{self.id}.png"
            (self.salida / "konsole").mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(self.salida / ruta), papel[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 9])
            general |= {"Wallpaper": f"/usr/share/{ruta}", "FillStyle": "Tile", "WallpaperOpacity": 1}
        s = {"General": general, "Background": tono(k["fondo"]), "BackgroundIntense": tono(mezcla(k["fondo"], k["texto"], 0.12)), "BackgroundFaint": tono(k["fondo"]),
             "Foreground": tono(k["texto"]), "ForegroundIntense": tono(mezcla(k["texto"], "#ffffff" if self.terminal_oscura else "#000000", 0.35)), "ForegroundFaint": tono(mezcla(k["texto"], k["fondo"], 0.35))}
        for i in range(8):
            s |= {f"Color{i}": tono(k["colores"][i]), f"Color{i}Intense": tono(k["colores"][i + 8]), f"Color{i}Faint": tono(mezcla(k["colores"][i], k["fondo"], 0.35))}
        self.escribe(f"konsole/Andromeda{self.clave}.colorscheme", ini(s))
        self.escribe(f"konsole/{nombre}.profile", ini({"Appearance": {"ColorScheme": f"Andromeda{self.clave}", "TabColor": "invalid"} | ({"Font": f"{k['letra'][0]},{k['letra'][1]},-1,5,400,0,0,0,0,0,0,0,0,0,0,1"} if "letra" in k else {}), "General": {"Name": re.sub(r"(?<=[a-z])(?=[A-Z])", " ", nombre), "Parent": "FALLBACK/", "TerminalMargin": k.get("margen", 10)},
                                                       "Scrolling": {"HighlightScrolledLines": False}, "Terminal Features": {"BlinkingCursorEnabled": True},
                                                       "Cursor Options": {"CursorShape": k.get("cursor", 0)} | ({"UseCustomCursorColor": True, "CustomCursorColor": rgb255(k["cursor_color"]), "CustomCursorTextColor": rgb255(k["fondo"])} if "cursor_color" in k else {})}))
        for i, c in enumerate(k["colores"]):
            if i % 8 and contraste(c, k["fondo"]) < 4.5:
                print(f"  ojo: {self.id}: el color {i} de la terminal solo tiene {contraste(c, k['fondo']):.2f} de contraste")

    @property
    def terminal_oscura(self):
        return luminancia(self.terminal_["fondo"]) < 0.3

    # ── Colores del código (Kate, KWrite) ───────────────────────────────────
    codigo_ = {}                                # lo que cambia de los colores de abajo

    def editor(self):
        """Un tema de resaltado con el mismo fondo que las listas: Kate lo elige solo al ver que coincide."""
        c = self.c | {k: self.sobre(k, "vista") for k in ("activo", "enlace", "visitado", "mal", "ojo", "bien")}
        suave = lambda q, p=0.42: mezcla(q, c["vista"], p)
        k = dict(palabra=c["activo"], funcion=mezcla(c["texto"], c["activo"], 0.35), tipo=c["enlace"], cadena=c["bien"], numero=c["ojo"], comentario=suave(c["texto"]), mal=c["mal"], raro=c["visitado"], signo=suave(c["texto"], 0.18)) | self.codigo_
        q = lambda color, **mas: {"text-color": color, "selected-text-color": c["sobre_seleccion"]} | {a.replace("_", "-"): v for a, v in mas.items()}
        negrita, cursiva = {"bold": True}, {"italic": True}
        estilos = {"Normal": q(c["texto"]), "Keyword": q(k["palabra"], **negrita), "Function": q(k["funcion"]), "Variable": q(mezcla(k["tipo"], c["texto"], 0.4)), "ControlFlow": q(k["palabra"], **negrita), "Operator": q(k["signo"]),
                   "BuiltIn": q(k["raro"]), "Extension": q(k["tipo"], **negrita), "Preprocessor": q(k["raro"]), "Attribute": q(k["tipo"]), "Char": q(k["cadena"]), "SpecialChar": q(k["raro"]), "String": q(k["cadena"]),
                   "VerbatimString": q(k["cadena"]), "SpecialString": q(mezcla(k["cadena"], k["raro"], 0.35)), "Import": q(k["palabra"]), "DataType": q(k["tipo"]), "DecVal": q(k["numero"]), "BaseN": q(k["numero"]), "Float": q(k["numero"]),
                   "Constant": q(k["numero"], **negrita), "Comment": q(k["comentario"], **cursiva), "Documentation": q(mezcla(k["comentario"], k["cadena"], 0.3), **cursiva), "Annotation": q(mezcla(k["comentario"], c["texto"], 0.4)), "CommentVar": q(mezcla(k["comentario"], k["tipo"], 0.4)),
                   "RegionMarker": q(k["tipo"], background_color=mezcla(c["vista"], k["tipo"], 0.18)), "Information": q(k["numero"]), "Warning": q(k["mal"]), "Alert": q(k["mal"], background_color=mezcla(c["vista"], k["mal"], 0.22), **negrita), "Error": q(k["mal"], underline=True), "Others": q(k["cadena"])}
        v = c["vista"]
        orilla = mezcla(v, c["ventana"], 0.55)
        colores = {"BackgroundColor": v, "CodeFolding": mezcla(v, c["seleccion"], 0.35), "BracketMatching": mezcla(v, c["activo"], 0.34), "CurrentLine": mezcla(v, c["texto"], 0.06), "IconBorder": orilla, "IndentationLine": mezcla(v, c["texto"], 0.16),
                   "LineNumbers": suave(c["texto"], 0.52), "CurrentLineNumber": c["texto"], "MarkBookmark": c["enlace"], "MarkBreakpointActive": c["mal"], "MarkBreakpointReached": c["ojo"], "MarkBreakpointDisabled": c["visitado"], "MarkExecution": suave(c["texto"]),
                   "MarkWarning": c["ojo"], "MarkError": c["mal"], "ModifiedLines": c["ojo"], "ReplaceHighlight": mezcla(v, c["bien"], 0.42), "SavedLines": c["bien"], "SearchHighlight": mezcla(v, c["ojo"], 0.45), "TextSelection": c["seleccion"], "Separator": mezcla(v, c["texto"], 0.18),
                   "SpellChecking": c["mal"], "TabMarker": mezcla(v, c["texto"], 0.22), "TemplateBackground": mezcla(v, c["texto"], 0.05), "TemplatePlaceholder": mezcla(v, c["enlace"], 0.25), "TemplateFocusedPlaceholder": mezcla(v, c["enlace"], 0.4), "TemplateReadOnlyPlaceholder": mezcla(v, c["mal"], 0.25), "WordWrapMarker": mezcla(v, c["texto"], 0.12)}
        self.escribe(f"org.kde.syntax-highlighting/themes/andromeda-{self.id}.theme", json.dumps({"_comments": ["Lo escribe assets/temas/tema.py."], "metadata": {"copyright": ["SPDX-FileCopyrightText: 2026 Andromeda Linux"], "license": "SPDX-License-Identifier: Apache-2.0",
                     "name": f"Andromeda {self.nombre['es']}", "revision": 1}, "text-styles": estilos, "editor-colors": colores}, ensure_ascii=False, indent=1) + "\n")

    # ── El tema completo, como sale en Ajustes ──────────────────────────────
    fondo_vivo = ("org.andromeda.vivos", {"Escena": "galaxia"})   # el fondo de escritorio y sus ajustes
    fondo_fijo = "AndromedaCosmico"             # el de la lista de fondos, para el bloqueo
    alto_dock = 62
    sonidos = "andromeda-cosmico"
    tamano_letra = 10
    ficha_propia = False                        # su metadata.json ya está escrito a mano

    def global_(self):
        letra = lambda fam, pt, peso=400: f"{fam},{pt},-1,5,{peso},0,0,0,0,0,0,0,0,0,0,1"
        texto, p = self.letras["texto"], self.tamano_letra
        ident = f"org.andromeda.{self.id}.desktop"
        d = f"plasma/look-and-feel/{ident}"
        if not self.ficha_propia:
            self.escribe(f"{d}/metadata.json", json.dumps({"KPackageStructure": "Plasma/LookAndFeel", "KPlugin": {"Authors": [{"Name": "Andromeda Linux"}], "Category": "", "Description": self.descripcion["en"],
                         "Description[es]": self.descripcion["es"], "Id": ident, "License": "Apache-2.0", "Name": f"Andromeda {self.nombre['en']}", "Name[es]": f"Andromeda {self.nombre['es']}", "Version": "1.0",
                         "Website": "https://github.com/andrefgv97/andromeda-linux"}}, ensure_ascii=False, indent=4) + "\n")
        marco = {"library": "org.kde.kwin.aurorae.v2", "theme": f"__aurorae__svg__{self.Nombre}"}
        borde = {"BorderSize": self.borde_ventana} if self.borde_ventana else {}
        self.escribe(f"{d}/contents/defaults", ini({
            "kdeglobals][KDE": {"widgetStyle": "kvantum"},
            "kdeglobals][General": {"ColorScheme": self.Nombre, "font": letra(texto, p), "menuFont": letra(texto, p), "toolBarFont": letra(texto, p - 1), "smallestReadableFont": letra(texto, p - 2)},
            "kdeglobals][WM": {"activeFont": letra(self.letras["ventana"], p, 600)}, "kdeglobals][Icons": {"Theme": self.iconos}, "plasmarc][Theme": {"name": self.estilo}, "Wallpaper": {"Image": self.fondo_fijo},
            "kcminputrc][Mouse": {"cursorTheme": "breeze_cursors"}, "kwinrc][org.kde.kdecoration2": marco | {"BorderSize": "Normal"} | borde, "ksplashrc][KSplash": {"Theme": "org.andromeda.cosmico.desktop"}}))
        self.escribe(f"andromeda/temas/{self.id}.json", json.dumps({
            "id": self.id, "corto": self.corto, "nombre": self.nombre, "descripcion": self.descripcion, "global": ident, "colores": self.Nombre, "estilo": self.estilo, "kvantum": self.Nombre, "iconos": self.iconos, "marco": marco | borde,
            "sonidos": self.sonidos, "terminal": f"Andromeda{self.clave}" if self.terminal_ else None, "letras": self.letras, "fondo": {"plugin": self.fondo_vivo[0], "ajustes": self.fondo_vivo[1], "fijo": self.fondo_fijo},
            "dock": self.alto_dock}, ensure_ascii=False, indent=2) + "\n")
        muestras(self.id, self.salida)


def muestras(ident, salida):
    """Las muestras que enseñan Ajustes y Despegue: una foto del escritorio de verdad con el tema puesto."""
    foto = Path(__file__).parent / "vistas" / f"{ident}.jpg"
    if not foto.exists():
        print(f"  ojo: falta la foto {foto.name}")
        return
    im = cv2.imread(str(foto))
    v = Path(salida) / f"plasma/look-and-feel/org.andromeda.{ident}.desktop/contents/previews"
    v.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(v / "fullscreenpreview.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 86])
    chica = cv2.resize(im, (600, round(im.shape[0] * 600 / im.shape[1])), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(v / "preview.png"), chica, [cv2.IMWRITE_PNG_COMPRESSION, 9])


TODO = ("colores", "apps", "marcos", "plasma", "terminal", "editor", "forro", "global_")

if __name__ == "__main__":
    # tema.py TEMA CARPETA [parte…]: dibuja el tema de ese archivo; «muestras» hace solo las fotos.
    quien, donde, *partes = sys.argv[1:]
    if partes == ["muestras"]:
        muestras(quien, donde)
    else:
        obra = next(c for c in vars(importlib.import_module(quien)).values() if isinstance(c, type) and getattr(c, "id", "") == quien)(donde)
        for parte in partes or TODO:
            getattr(obra, parte)()
