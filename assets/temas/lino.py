"""Lino y cuero: un cuaderno de cuero cosido sobre lino oscuro, botones de gel y placas de latón.

Viene del tema del mismo nombre de andromedaphantom.com; de ahí salen sus colores, sus botones de
gel con el brillo partido a la mitad y su costura.
"""

import cv2
import materiales as m
import numpy as np
from pieles import Piel, ident
from piezas import Capa, Costura


class Lino(Piel):
    id, clave = "lino", "Lino"
    corto = {"es": "lino", "en": "linen"}
    nombre = {"es": "Lino y cuero", "en": "Linen & Leather"}
    descripcion = {"es": "Lino oscuro, cuero cosido y botones de gel", "en": "Dark linen, stitched leather and gel buttons"}
    letras = {"texto": "Noto Sans", "titulos": "Alfa Slab One", "ventana": "Noto Sans"}
    borde_ventana = "VeryLarge"
    iconos = "Andromeda-Lino"
    fondo_vivo = ("org.andromeda.mesa", {"Material": "lino"})
    fondo_fijo = "AndromedaLino"
    sonidos = "andromeda-lino"
    alto_dock = 66
    # La terminal es una pantalla de cristal líquido verde.
    terminal_ = dict(fondo="#0e1a10", texto="#a9e59a", margen=12, colores=["#16241a", "#e58a6c", "#8fd97c", "#d9d27a", "#77c4c9", "#c9a5d6", "#7fe0b4", "#cfe8c6",
                                                                         "#5f8a62", "#ffab8e", "#b6f5a6", "#f4efa0", "#9fe3e6", "#e3c4ee", "#a8f7d3", "#effbe9"])
    c = dict(ventana="#472b1d", ventana2="#40261a", vista="#342014", vista2="#3a2417", cabeza="#50311f", cabeza2="#452a1b", boton="#50311f", boton2="#5a3825", texto="#f2ebe0", texto2="#bcb0a2",
             titulo="#f6efe4", sobre_boton="#f2ebe0", seleccion="#2f6cc4", seleccion2="#4a5f82", sobre_seleccion="#ffffff", globo="#d2b078", globo2="#c29f66", sobre_globo="#2a1a10",
             foco="#6a9be6", activo="#f0d9b0", enlace="#8fb8f4", visitado="#c9a8e8", mal="#f08a78", ojo="#f0c060", bien="#9be08a",
             mal_osc="#8f2417", ojo_osc="#6b4a08", bien_osc="#2c5a1c", activo_osc="#5a3208", enlace_osc="#1d4a8c", visitado_osc="#5a2f7a")

    # Archivos va forrado del lino de la mesa, para que el cuero de las carpetas resalte.
    forro_ = dict(sombra=62, hilo="#dcc39b")

    # Las letras van estampadas: su sombra cae hacia arriba.
    estampa = {"text.shadow": True, "text.shadow.xshift": 0, "text.shadow.yshift": -1, "text.shadow.color": "#000000", "text.shadow.alpha": 120, "text.shadow.depth": 1}
    secciones_apps = {"PanelButtonCommand": estampa, "Tab": estampa, "HeaderSection": estampa, "MenuBar": estampa, "MenuBarItem": estampa, "Toolbar": estampa, "GroupBox": estampa, "ToolbarButton": estampa,
                      "Window": {"interior.element": "ventana-lino", "interior.x.patternsize": 384, "interior.y.patternsize": 384},
                      "TabFrame": {"interior.element": "panel-lino", "interior.x.patternsize": 384, "interior.y.patternsize": 384},
                      "Menu": {"interior.element": "menu-lino", "interior.x.patternsize": 384, "interior.y.patternsize": 384, "frame.patternsize": 44}}

    def __init__(self, salida):
        super().__init__(salida)
        self.piel = m.cuero(768, 9.0, 7, grieta=1.0, arruga=0.45)

    # ── El cuero y su costura ───────────────────────────────────────────────
    def cuero(self, color, lado=384, contraste=0.5):
        """Un mosaico de cuero de ese color, a tamaño natural (los granos miden unos 4 pixeles)."""
        a = m.tinte(m.rgb(color), self.piel, contraste, 0.25)
        return cv2.resize(m.ocho(a), (lado, lado), interpolation=cv2.INTER_AREA)

    def superficies(self, h):
        for que, color in (("ventana", self.c["ventana"]), ("panel", self.panel), ("menu", self.c["ventana"])):
            h.mosaico(f"{que}-{self.id}-normal", self.cuero(color), 384)

    def superficie(self, h, p, color):
        """Cuero que se repite, también bajo las orillas."""
        p = p + "-" if p else ""
        h.mosaico(f"{p}center", self.cuero(color, contraste=0.6), 384)
        h.pista(f"{p}hint-tile-center")
        h.pista(f"{p}hint-compose-over-border")

    def telas(self):
        return m.ocho(m.lino("#44474c")), self.cuero(self.c["cabeza"], 768, 0.72)

    def hilo(self, orilla, radio, lados=None):
        return Costura(orilla=orilla, radio=radio, grueso=1.6 if radio == 5 else 1.8, opacidad=0.8, **({"lados": lados} if lados else {}))

    def placa(self, h):
        """Latón cepillado con un tornillo en cada esquina."""
        r, g = 10, 26
        h.marco("", [Capa(0, r, "#3b2408", grueso=1), Capa(1, r - 1, [("1px", "#fff6dc", 0.85), ("2px", "#fff6dc", 0.30), ("8px", "#fff6dc", 0.0)], "arriba"),
                     Capa(1, r - 1, [("-9px", "#3b2408", 0.0), ("-1px", "#3b2408", 0.42)], "abajo"), Capa(4, r - 4, ("#3b2408", 0.30), grueso=1), Capa((4, 5, 4, 3), r - 4, ("#fff6dc", 0.30), grueso=0.8)],
                2 * g + 40, 2 * g + 40, g, centro=None, extra=self.tornillos(g))
        laton = m.tinte(m.rgb("#c8a769"), m.cepillado(512, 3, 130), 0.62, 0.12)
        h.mosaico("center", m.ocho(laton), 512)
        h.pista("hint-tile-center")
        h.pista("hint-compose-over-border")
        h.marco("mask", [Capa(0, r, "#000000")], 2 * g + 40, 2 * g + 40, g)
        h.margenes("", 14, 14, 14, 14)
        self.sombra_kwin(h, r, 38, self.sombra_tarjeta)

    @staticmethod
    def tornillos(g, d=14):
        """Un tornillo en cada esquina, cada uno apretado a su manera."""
        giros = {"topleft": 24, "topright": -38, "bottomleft": 71, "bottomright": 8}

        def pon(lado, x, y, w, hh):
            if lado not in giros:
                return ""
            cx, cy = x + (d if "left" in lado else w - d), y + (d if "top" in lado else hh - d)
            i = ident("t")
            return (f'<radialGradient id="{i}" cx=".36" cy=".30" r=".85"><stop offset="0" stop-color="#fdf0cc"/><stop offset=".5" stop-color="#c39a58"/><stop offset="1" stop-color="#6b4a20"/></radialGradient>'
                    f'<circle cx="{cx}" cy="{cy + .7}" r="4.9" fill="#fff6dc" fill-opacity=".5"/><circle cx="{cx}" cy="{cy}" r="4.9" fill="#2c1a06"/><circle cx="{cx}" cy="{cy}" r="4.1" fill="url(#{i})"/>'
                    f'<g transform="rotate({giros[lado]} {cx} {cy})"><rect x="{cx - 3.7}" y="{cy - .75}" width="7.4" height="1.5" rx=".5" fill="#2c1a06"/><rect x="{cx - 3.4}" y="{cy + .75}" width="6.8" height=".6" fill="#fff3d0" fill-opacity=".6"/></g>')
        return pon

    def papel_terminal(self):
        """Los puntos de la pantalla, apenas marcados."""
        n = 3
        a = np.tile(m.rgb(self.terminal_["fondo"]), (n * 40, n * 40, 1))
        a[::n], a[:, ::n] = a[::n] * 0.80, a[:, ::n] * 0.80
        return m.ocho(a * (1 + 0.05 * (m.ruido(n * 40, 40, 6, 2) - 0.5))[..., None])

    # ── Marcos de ventana ───────────────────────────────────────────────────
    marco_ = dict(lados=11, abajo=11, titulo=40, sombra=(46, 30, 46, 62), radio=12, boton=22, entre=3, orilla=15, titulo_max=34)

    def marco_ventana(self, h, nombre, activa):
        k = self.marco_
        (l, a, r, b), L, B, T, R = k["sombra"], k["lados"], k["abajo"], k["titulo"], k["radio"]
        costura = Costura(orilla=(l + 5.5, a + 5.5, r + 5.5, b + 5.5), radio=R - 5, puntada=6.5, hueco=4.5, grueso=1.8, opacidad=0.86 if activa else 0.55, hilo="#dcc39b" if activa else "#b9a283")
        cae = [(17, 0.52, 16), (5, 0.34, 4), (1.2, 0.30, 1)] if activa else [(13, 0.36, 11), (4, 0.24, 3), (1.2, 0.22, 1)]
        margen, dentro = self.margen_ventana(), (l + L, a + T, r + L, b + B)
        p = (l, a, r, b)
        mas = lambda q: tuple(v + q for v in p)
        esq, esq1 = R, R - 1
        capas = [Capa(p, esq, "#140a05", grueso=1), Capa(mas(1), esq1, [(f"{a + 1}px", "#ffe1be", 0.40 if activa else 0.22), (f"{a + 2}px", "#ffe1be", 0.17 if activa else 0.09), (f"{a + 22}px", "#ffe1be", 0.0)], "arriba"),
                 Capa(mas(1), esq1, [(f"-{b + 9}px", "#000000", 0.0), (f"-{b + 1}px", "#000000", 0.36)], "abajo"),
                 Capa(tuple(v - 2 for v in dentro), 0, ("#ffe1be", 0.15), grueso=1), Capa(tuple(v - 1 for v in dentro), 0, ("#0c0502", 0.85), grueso=1)]
        h.marco(nombre, capas, None, None, margen, centro=None, costura=costura, extra=self.sombra_ventana(h, cae))
        piel = self.cuero(self.c["cabeza"] if activa else self.c["cabeza2"], contraste=0.72)
        h.mosaico(f"{nombre}-center", piel, 384)
        h.pista(f"{nombre}-hint-tile-center")
        h.pista(f"{nombre}-hint-compose-over-border")
        h.marco(f"mask-{nombre}", [Capa(p, esq, "#000000")], margen[0] + margen[2] + 40, margen[1] + margen[3] + 40, margen)
        maxi = nombre.replace("decoration", "decoration-maximized")
        h.mosaico(f"{maxi}-center", piel, 384)
        h.pista(f"{maxi}-hint-tile-center")

    def boton_ventana(self, que, estado, activa, lado):
        return self.bola(self.tono_boton(que), 15, lado, apagada=estado == "deactivated" or not activa and estado == "inactive", apretada=estado == "pressed", signo=self.signo(que) if estado in ("hover", "pressed") else "")
