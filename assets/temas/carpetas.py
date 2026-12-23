#!/usr/bin/env python3
"""Las carpetas de cada tema, de su material: cuero cosido con herrajes de latón, manila, vidrio…

  python3 carpetas.py TEMA CARPETA_DE_ICONOS

Hace un tema de íconos completo (Andromeda-Lino…) que hereda todo lo demás del de Plasma. Los
dibujos de adentro (la nota, la flecha, la montaña…) también son de aquí.
"""

import math
import sys
from pathlib import Path

import cairocffi as cairo
import materiales as m
from objetos import BLANCO, NEGRO, Lienzo, m_mezcla

TAMANOS = (32, 48, 64, 96, 128, 256)


# ── Los dibujos: trazos en un cuadro de 24 × 24, con el centro en (0, 0) ─────
def _trazo(c, g, *puntos, cierra=False):
    c.new_path()
    for i, p in enumerate(puntos):
        (c.move_to if i == 0 else c.line_to)(*p) if len(p) == 2 else c.curve_to(*p)
    if cierra:
        c.close_path()
    c.set_line_width(g)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.stroke()


def _lleno(c, *puntos):
    c.new_path()
    for i, p in enumerate(puntos):
        (c.move_to if i == 0 else c.line_to)(*p) if len(p) == 2 else c.curve_to(*p)
    c.close_path()
    c.fill()


def _bola(c, x, y, r, ry=None, giro=0):
    c.save()
    c.translate(x, y)
    c.rotate(math.radians(giro))
    c.scale(1, (ry or r) / r)
    c.new_path()
    c.arc(0, 0, r, 0, 7)
    c.restore()
    c.fill()


def _aro(c, x, y, r, g):
    c.new_path()
    c.arc(x, y, r, 0, 2 * math.pi)
    c.set_line_width(g)
    c.stroke()


def _caja(c, x, y, w, h, r, g=0):
    c.new_path()
    for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        c.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
    c.close_path()
    if g:
        c.set_line_width(g)
        c.stroke()
    else:
        c.fill()


def nota(c):
    _bola(c, -5.4, 6.6, 3.7, 2.9, -18)
    _bola(c, 5.6, 4.6, 3.7, 2.9, -18)
    _lleno(c, (-3.6, -6.4), (9.2, -9.4), (9.2, -4.6), (-3.6, -1.6))
    _trazo(c, 1.9, (-2.7, -5.4), (-2.7, 6))
    _trazo(c, 1.9, (8.3, -8), (8.3, 4))


def flecha(c):
    _trazo(c, 2.6, (0, -9.5), (0, 3.4))
    _trazo(c, 2.6, (-5.4, -1.6), (0, 3.8), (5.4, -1.6))
    _trazo(c, 2.6, (-8.6, 5.4), (-8.6, 9), (8.6, 9), (8.6, 5.4))


def montana(c):
    _caja(c, -10, -8, 20, 16, 2, 1.9)
    _bola(c, 4.6, -3, 2.1)
    _lleno(c, (-8.6, 6.4), (-3.4, -2.4), (.6, 3.2), (2.8, .6), (7.6, 6.4))


def pelicula(c):
    _caja(c, -10, -7.6, 20, 15.2, 2, 1.9)
    _lleno(c, (-3, -4.2), (5, 0), (-3, 4.2))


def hoja(c):
    _trazo(c, 1.9, (-6.8, -9.6), (2.6, -9.6), (7, -5.2), (7, 9.6), (-6.8, 9.6), cierra=True)
    for y, x in ((-3.2, 3.4), (.6, 4), (4.4, 1.6)):
        _trazo(c, 1.7, (-3.6, y), (x, y))


def monitor(c):
    _caja(c, -10, -8.4, 20, 13, 1.8, 1.9)
    _trazo(c, 1.9, (0, 5), (0, 8.4))
    _trazo(c, 1.9, (-5, 8.8), (5, 8.8))


def casa(c):
    _trazo(c, 2.3, (-9.6, .4), (0, -8.8), (9.6, .4))
    _trazo(c, 2.3, (-6.8, -1), (-6.8, 8.6), (6.8, 8.6), (6.8, -1))
    _lleno(c, (-2.2, 9), (-2.2, 2.8), (2.2, 2.8), (2.2, 9))


def compartir(c):
    for a, b in (((-6, 0), (5.6, -6)), ((-6, 0), (5.6, 6))):
        _trazo(c, 1.9, a, b)
    _bola(c, -6.4, 0, 3.4)
    _bola(c, 6, -6.2, 3.1)
    _bola(c, 6, 6.2, 3.1)


def plantilla(c):
    _caja(c, -9.4, -9.4, 18.8, 18.8, 2, 1.9)
    _trazo(c, 1.9, (-9.4, -3.4), (9.4, -3.4))
    _trazo(c, 1.9, (-2.6, -3.4), (-2.6, 9.4))


def control(c):
    c.new_path()
    c.move_to(-5.2, -5.6)
    c.curve_to(-9.6, -5.6, -11.6, 4.6, -10.4, 7.2)
    c.curve_to(-9.2, 9.4, -6.4, 6.6, -4.2, 3.8)
    c.line_to(4.2, 3.8)
    c.curve_to(6.4, 6.6, 9.2, 9.4, 10.4, 7.2)
    c.curve_to(11.6, 4.6, 9.6, -5.6, 5.2, -5.6)
    c.close_path()
    c.set_line_width(1.9)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.stroke()
    _trazo(c, 1.7, (-7, -.8), (-2.6, -.8))
    _trazo(c, 1.7, (-4.8, -3), (-4.8, 1.4))
    _bola(c, 5.8, -2.2, 1.35)
    _bola(c, 3.4, .6, 1.35)


def estrella(c):
    _lleno(c, *[(10.4 * (1 if i % 2 == 0 else .43) * math.sin(math.pi * i / 5), -10.4 * (1 if i % 2 == 0 else .43) * math.cos(math.pi * i / 5) + .8) for i in range(10)])


def nube(c):
    for x, y, r in ((-5.6, 2.6, 4.4), (-1, -2.2, 5.6), (5.8, 2, 4.8)):
        _bola(c, x, y, r)
    _caja(c, -6, 1, 12.4, 6, 2)


def mundo(c):
    _aro(c, 0, 0, 9.4, 1.8)
    c.save()
    c.scale(.45, 1)
    c.new_path()
    c.arc(0, 0, 9.4, 0, 2 * math.pi)
    c.restore()
    c.set_line_width(1.6)
    c.stroke()
    _trazo(c, 1.6, (-9.2, 0), (9.2, 0))


def candado(c):
    _caja(c, -7.2, -1.4, 14.4, 10.6, 2)
    c.new_path()
    c.move_to(-4.4, -1.4)
    c.line_to(-4.4, -4.6)
    c.arc(0, -4.6, 4.4, math.pi, 0)
    c.line_to(4.4, -1.4)
    c.set_line_width(2.2)
    c.stroke()


def rama(c):
    _trazo(c, 2, (-5, -6), (-5, 6))
    _trazo(c, 2, (5.4, -4), (5.4, -1.4), (5.4, 2.6, -5, .6, -5, 5))
    for x, y in ((-5, -7.4), (-5, 7.4), (5.4, -6)):
        _bola(c, x, y, 2.9)


def codigo(c):
    _trazo(c, 2.3, (-5, -5.6), (-10, 0), (-5, 5.6))
    _trazo(c, 2.3, (5, -5.6), (10, 0), (5, 5.6))
    _trazo(c, 2.1, (1.9, -7.6), (-1.9, 7.6))


def reloj(c):
    _aro(c, 0, 0, 9.2, 2)
    _trazo(c, 2, (0, -5.4), (0, 0), (4, 2.6))


def raiz(c):
    for a, b in (((-3.4, -8.6), (-5.6, 8.6)), ((5.6, -8.6), (3.4, 8.6)), ((-8.4, -3.2), (8.8, -3.2)), ((-8.8, 3.2), (8.4, 3.2))):
        _trazo(c, 2.2, a, b)


def libro(c):
    _trazo(c, 1.9, (0, -6.4), (-3, -9, -7, -8.8, -10, -7.6), (-10, 7), (-7, 5.8, -3, 5.8, 0, 8.2), (3, 5.8, 7, 5.8, 10, 7), (10, -7.6), (7, -8.8, 3, -9, 0, -6.4), cierra=True)
    _trazo(c, 1.7, (0, -6), (0, 7.6))


def correo(c):
    _caja(c, -10, -7, 20, 14, 1.8, 1.9)
    _trazo(c, 1.9, (-9, -5.6), (0, 1.8), (9, -5.6))


def persona(c):
    _bola(c, 0, -4.6, 4.2)
    c.new_path()
    c.move_to(-8.4, 9)
    c.curve_to(-8.4, -1, 8.4, -1, 8.4, 9)
    c.close_path()
    c.fill()


def paquete(c):
    _trazo(c, 1.9, (0, -9.6), (8.6, -5), (8.6, 5), (0, 9.6), (-8.6, 5), (-8.6, -5), cierra=True)
    _trazo(c, 1.7, (-8.2, -4.8), (0, -.4), (8.2, -4.8))
    _trazo(c, 1.7, (0, -.2), (0, 9.2))


def bocina(c):
    _lleno(c, (-9, -3.4), (-5, -3.4), (.4, -8.4), (.4, 8.4), (-5, 3.4), (-9, 3.4))
    for r in (4.4, 8.4):
        c.new_path()
        c.arc(1.4, 0, r, -.85, .85)
        c.set_line_width(1.9)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.stroke()


def cinta(c):
    _lleno(c, (-5.6, -9.6), (5.6, -9.6), (5.6, 9.6), (0, 5), (-5.6, 9.6))


def pincel(c):
    _trazo(c, 2.6, (8.8, -8.8), (-1, 1.4))
    _lleno(c, (-1.8, -.8), (1.4, 2.4), (1.4, 6.6, -3.8, 9.6, -9.2, 8.4), (-6.4, 6.6, -6.8, .4, -1.8, -.8))


# nombre del ícono: (dibujo, otros nombres que llevan el mismo)
CARPETAS = {
    "folder": (None, "stock_folder inode-directory folder_html-vacia"),
    "folder-music": (nota, "library-music"),
    "folder-sound": (bocina, "folder-podcast"),
    "folder-download": (flecha, "folder-downloads"),
    "folder-pictures": (montana, "folder-image folder-images folder-picture folder-image-people"),
    "folder-videos": (pelicula, "folder-video"),
    "folder-documents": (hoja, "folder-text folder-txt folder-notes folder-log folder-table folder-presentation folder-language folder-sign"),
    "user-desktop": (monitor, "desktop folder-desktop folder-windows folder-mac"),
    "user-home": (casa, "folder-home"),
    "folder-publicshare": (compartir, "folder-public folder-network network-workgroup"),
    "folder-templates": (plantilla, "folder-design folder-chart folder-calculate"),
    "folder-games": (control, "folder-godot"),
    "folder-favorites": (estrella, "favorites folder-important"),
    "folder-bookmark": (cinta, ""),
    "folder-cloud": (nube, "folder-dropbox folder-gdrive folder-onedrive folder-owncloud"),
    "folder-remote": (mundo, "folder-html folder_html"),
    "folder-locked": (candado, "folder-encrypted certificate-server"),
    "folder-git": (rama, ""),
    "folder-development": (codigo, "folder-script folder-build folder-java folder-database folder-activities"),
    "folder-recent": (reloj, "folder-temp"),
    "folder-root": (raiz, ""),
    "folder-book": (libro, "folder-library folder-comic"),
    "folder-mail": (correo, ""),
    "folder-print": (persona, ""),
    "folder-extension": (paquete, "folder-tar folder-rpm folder-deb folder-flatpak folder-snap folder-appimage folder-docker folder-android"),
    "folder-paint": (pincel, "folder-drawing folder-blender"),
}
CARPETAS["folder"] = (None, "stock_folder inode-directory folder-unlocked folder-decrypted folder-crash")
COLORES = {"black": "#2b2b2f", "blue": "#2f5f9e", "brown": "#5a3825", "cyan": "#1f7f8c", "green": "#3f7a3a", "grey": "#6a6c72", "magenta": "#9a3a72", "orange": "#b5622a", "red": "#9c3226", "violet": "#5b3f96", "yellow": "#c09a3a"}


class Carpetas:
    """Las de un tema: cambia el material, la costura y el herraje."""
    id, nombre, color = "", "", "#6a4128"
    metal = ("#fdf0cc", "#d6b06a", "#7a5724")

    def material(self, color):
        """La textura del frente, de color `color` (un arreglo de 0 a 1), y cuántos pixeles mide un punto de ícono de 64."""
        raise NotImplementedError

    def __init__(self):
        self.guardadas = {}

    def tela(self, h, color, x, y, giro=0):
        if color not in self.guardadas:
            self.guardadas[color] = self.material(color)
        a, d = self.guardadas[color]
        return h.textura(a, x, y, d, giro)

    def forma_atras(self, h):
        """La tapa de atrás, con su lengüeta."""
        c = h.c
        c.new_path()
        c.move_to(4.5, 15)
        c.curve_to(4.5, 11.5, 5.5, 10, 9, 10)
        c.line_to(21.5, 10)
        c.curve_to(25.5, 10, 25.5, 14.5, 29.5, 14.5)
        c.line_to(55, 14.5)
        c.curve_to(58.6, 14.5, 59.5, 15.5, 59.5, 19)
        c.line_to(59.5, 50)
        c.line_to(4.5, 50)
        c.close_path()

    def forma_frente(self, h, q=0):
        h.caja(3.5 + q, 20.5 + q, 57 - 2 * q, 34.5 - 2 * q, max(4.6 - q, .5))

    def dibuja(self, tam, dibujo=None, color=None):
        color = color or self.color
        h = Lienzo(64, 64, tam / 64)
        chico = tam < 48
        def silueta(t):
            self.forma_atras(t)
            t.llena(NEGRO)
            self.forma_frente(t)
            t.llena(NEGRO)
        h.sombra(silueta, 1.5, .5, 0, 1.7)
        self.atras(h, color, chico)
        h.sombra(lambda t: (self.forma_frente(t), t.llena(NEGRO)), 1.2, .55, 0, -1.1) if not chico else None
        self.frente(h, color, chico)
        if dibujo:
            self.herraje(h, dibujo, chico)
        else:
            self.sola(h, chico)
        return h

    def sola(self, h, chico):
        """Lo que lleva la carpeta sin dibujo."""

    def atras(self, h, color, chico):
        self.forma_atras(h)
        h.llena(self.tela(h, m_mezcla(color, NEGRO, .22), 4, 9), True)
        h.llena(h.lineal(0, 10, 0, 24, (0, BLANCO, .24), (.12, BLANCO, .05), (1, NEGRO, .42)), True)
        h.traza(h.color(m_mezcla(color, NEGRO, .72), .9), .8 if not chico else 1)

    def frente(self, h, color, chico):
        self.forma_frente(h)
        h.llena(self.tela(h, color, 3, 20), True)
        h.llena(h.lineal(0, 20, 0, 55, (0, BLANCO, .17), (.4, BLANCO, .03), (1, NEGRO, .24)), True)
        h.traza(h.color(m_mezcla(color, NEGRO, .72), .95), .8 if not chico else 1.1)
        h.c.save()                                   # luz en el canto de arriba
        self.forma_frente(h, .7)
        h.c.clip()
        h.linea(6, 21.6, 58, 21.6, h.color("#ffe9cf", .5), .8 if not chico else 1.2)
        h.c.restore()

    def herraje(self, h, dibujo, chico):
        """El dibujo, en metal: sombra, canto y cara."""
        k = 1.18 if not chico else 1.34
        o = self.metal[2]
        for dx, dy, p in ((0, 1.1, h.color(NEGRO, .55)), (0, .45, h.color(o)), (0, 0, None)):
            h.c.save()
            h.c.translate(32 + dx, 38 + dy)
            h.c.scale(k, k)
            h.c.set_source(p or self._paradas(h))
            dibujo(h.c)
            h.c.restore()

    def _paradas(self, h):
        a, b, _ = self.metal
        return h.lineal(0, -10, 0, 10, (0, a), (.5, b), (.52, m_mezcla(b, NEGRO, .10)), (1, m_mezcla(a, b, .5)))

    def todo(self, carpeta):
        d = Path(carpeta) / f"Andromeda-{self.nombre}"
        for t in TAMANOS:
            (d / "places" / str(t)).mkdir(parents=True, exist_ok=True)
            hojas = {}
            for n, (dibujo, _) in CARPETAS.items():
                hojas[n] = self.dibuja(t, dibujo)
            for n, color in COLORES.items():
                hojas[f"folder-{n}"] = self.dibuja(t, None, self.color_de(color))
            for n, h in hojas.items():
                guarda(d / "places" / str(t) / f"{n}.png", h)
            for n, (_, otros) in CARPETAS.items():
                for o in otros.split():
                    e = d / "places" / str(t) / f"{o}.png"
                    if not e.is_symlink():
                        e.symlink_to(f"{n}.png")
        for a, b in ((16, 16), (22, 22), (24, 24), (32, 64), (48, 96), (64, 128), (128, 256)):
            e = d / "places" / f"{a}@2x"
            if not e.is_symlink():
                e.symlink_to(str(b))
        self.indice(d)

    def color_de(self, color):
        return color

    def indice(self, d):
        # En chico (la barra de lugares, los menús) se leen mejor las de línea de Breeze: el paso 75 de
        # la compilación pone aquí enlaces a ellas.
        dirs = [f"places/{t}" for t in (16, 22, 24, *TAMANOS)] + [f"places/{a}@2x" for a in (16, 22, 24, 32, 48, 64, 128)]
        t = ["[Icon Theme]", f"Name=Andromeda {self.nombre}", f"Comment=Folders of the {self.nombre} theme; everything else comes from Breeze", "Inherits=" + self.hereda, "Example=folder", "FollowsColorScheme=true",
             "DisplayDepth=32", "Directories=" + ",".join(dirs), ""]
        for q in dirs:
            s, e = q.split("/")[1].split("@")[0], 2 if "@" in q else 1
            t += [f"[{q}]", f"Size={s}", *([f"Scale={e}"] if e > 1 else []), "Context=Places", "Type=Scalable" if s == "256" else "Type=Fixed", *(["MinSize=200", "MaxSize=512"] if s == "256" else []), ""]
        (d / "index.theme").write_text("\n".join(t))
    hereda = "breeze-dark,breeze,hicolor"


def guarda(ruta, h):
    """PNG con paleta de 256 colores (y su transparencia): pesa un tercio y no se nota."""
    from PIL import Image
    a = m.ocho(h.arreglo())
    im = Image.fromarray(a, "RGBA")
    if max(im.size) > 32:
        im = im.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
    im.save(ruta, compress_level=9)


class Lino(Carpetas):
    id, nombre, color = "lino", "Lino", "#94603a"

    def __init__(self):
        super().__init__()
        self.piel = m.cuero(512, 9.0, 7, grieta=1.0, arruga=.5)

    def material(self, color):
        return m.tinte(m.rgb(color), self.piel, .85, .25), 3.4

    def color_de(self, color):
        return m_mezcla(color, "#94603a", .16)

    def sola(self, h, chico):
        """Un broche de latón."""
        a, b, o = self.metal
        x, y, r = 32, 30, 3.1 if not chico else 3.8
        h.circulo(x, y + .9, r + .3)
        h.llena(h.color(NEGRO, .5))
        h.circulo(x, y, r)
        h.llena(h.radial(x, y, r, (0, a), (.55, b), (1, o), fx=x - r * .3, fy=y - r * .4), True)
        h.traza(h.color(o, .9), .5)
        if not chico:
            h.circulo(x, y, r * .55)
            h.traza(h.color(o, .55), .5)

    def frente(self, h, color, chico):
        super().frente(h, color, chico)
        if chico:
            return
        # La costura, puntada por puntada.
        c = h.c
        for dy, p, g in ((.35, h.color(NEGRO, .5), 1.15), (0, h.color("#e8cfa2", .92), .95)):
            c.save()
            c.translate(0, dy)
            self.forma_frente(h, 3)
            c.set_dash([2.6, 1.75], 0)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_line_width(g)
            c.set_source(p)
            c.stroke()
            c.restore()


class Metal(Carpetas):
    """Un estuche de tela grafito con filo de aluminio, como los de los aparatos de gira."""
    id, nombre, color = "metal", "Metal", "#59616a"
    metal = ("#ffffff", "#c3c9cf", "#23272c")
    hereda = "breeze,breeze-dark,hicolor"

    def __init__(self):
        super().__init__()
        self.lona = m.tela(300, 5, 9, 1.0)

    def material(self, color):
        return m.tinte(m.rgb(color), self.lona, .85), 3.0

    def color_de(self, color):
        return m_mezcla(color, "#59616a", .12)

    def filo(self, h, traza, g):
        """El perfil de aluminio que protege la orilla."""
        traza(h)
        h.traza(h.color("#1b1f24", .95), g + 1.1)
        traza(h)
        h.traza(h.lineal(0, 9, 0, 56, (0, "#ffffff"), (.35, "#c9ced4"), (.6, "#8f969f"), (.8, "#dfe3e6"), (1, "#9aa1a9")), g)

    def atras(self, h, color, chico):
        self.forma_atras(h)
        h.llena(self.tela(h, m_mezcla(color, NEGRO, .34), 4, 9), True)
        h.llena(h.lineal(0, 10, 0, 24, (0, BLANCO, .10), (1, NEGRO, .40)))
        h.c.save()
        h.c.rectangle(0, 0, 64, 30)
        h.c.clip()
        self.filo(h, self.forma_atras, 1.7 if not chico else 1.9)
        h.c.restore()

    def frente(self, h, color, chico):
        self.forma_frente(h)
        h.llena(self.tela(h, color, 3, 20), True)
        h.llena(h.lineal(0, 20, 0, 55, (0, BLANCO, .14), (.4, BLANCO, .02), (1, NEGRO, .26)))
        self.filo(h, lambda t: self.forma_frente(t, 1.1), 2.0 if not chico else 2.3)
        if chico:
            return
        for x in (8.2, 55.8):                    # un remache en cada esquina
            for y in (25.2, 50.4):
                h.circulo(x, y, 1.15)
                h.llena(h.radial(x, y, 1.3, (0, "#ffffff"), (.6, "#aab0b7"), (1, "#3a4047"), fx=x - .4, fy=y - .4))

    def sola(self, h, chico):
        """Una etiqueta naranja, de las que se escriben con plumón."""
        w, al = (20, 7.4) if not chico else (24, 9)
        h.caja(32 - w / 2, 34.6, w, al, 1.4)
        h.llena(h.color("#1b1f24", .55))
        h.caja(32 - w / 2, 34, w, al, 1.4)
        h.llena(h.lineal(0, 34, 0, 34 + al, (0, "#ffb35c"), (1, "#ee7a14")))
        if not chico:
            for y, q in ((36.6, 13), (38.9, 9)):
                h.linea(32 - q / 2, y, 32 + q / 2, y, h.color("#4a1f00", .55), .8)


TEMAS = {"lino": Lino, "metal": Metal}

if __name__ == "__main__":
    TEMAS[sys.argv[1]]().todo(sys.argv[2])
