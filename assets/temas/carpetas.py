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
import cv2
import materiales as m
import numpy as np
from objetos import BLANCO, NEGRO, Lienzo, glifo, m_mezcla

# Carpeta de íconos → pixeles. Lo que falta de las de doble densidad son enlaces a las de otro tamaño.
TAMANOS = {"16": 16, "22": 22, "24": 24, "32": 32, "22@2x": 44, "48": 48, "64": 64, "96": 96, "128": 128, "256": 256}
ENLACES = {"16@2x": "32", "24@2x": "48", "32@2x": "64", "48@2x": "96", "64@2x": "128", "128@2x": "256"}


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
    color_cesto = None                               # la papelera, si no es del color de las carpetas
    luz = ((0, BLANCO, .17), (.4, BLANCO, .03), (1, NEGRO, .24))        # la que cae sobre el frente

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
        h.llena(h.lineal(0, 20, 0, 55, *self.luz), True)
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

    # ── La papelera ─────────────────────────────────────────────────────────
    # Un cesto visto un poco desde arriba: la boca y el fondo son dos elipses.
    BOCA, FONDO = (32, 17.5, 19.4, 5.0), (32, 55.4, 13.8, 3.4)

    @staticmethod
    def elipse(h, x, y, rx, ry, de=0, a=360, nuevo=True, alreves=False):
        c = h.c
        if nuevo:
            c.new_path()
        c.save()
        c.translate(x, y)
        c.scale(1, ry / rx)
        (c.arc_negative if alreves else c.arc)(0, 0, rx, math.radians(de), math.radians(a))
        c.restore()

    def forma_cesto(self, h, q=0.0):
        """El frente del cesto: baja por un lado, da la vuelta por el fondo y sube por el otro."""
        (x, y, rx, ry), (x2, y2, rx2, ry2) = self.BOCA, self.FONDO
        self.elipse(h, x, y, rx - q, ry, 180, 0, alreves=True)      # el labio de enfrente
        self.elipse(h, x2, y2 - q, rx2 - q, ry2, 0, 180, nuevo=False)
        h.c.close_path()

    def bola_de_papel(self, h, x, y, r, semilla, claro="#fffdf6", oscuro="#a79a7e"):
        """Una hoja hecha bola: muchas caritas planas, cada una torcida a su manera, y sus dobleces."""
        azar = np.random.default_rng(semilla)
        n = max(round(2.3 * r * h.e), 8)
        yy, xx = (np.mgrid[0:n, 0:n].astype(np.float32) + .5) / n * 2.3 - 1.15
        k = 26                                       # las caras: la zona de cada punto suelto (Voronói)
        px, py = azar.uniform(-1, 1, (2, k)) * .98
        d = np.sort(np.stack([(xx - px[i]) ** 2 + (yy - py[i]) ** 2 for i in range(k)]), 0)
        cual = np.argmin(np.stack([(xx - px[i]) ** 2 + (yy - py[i]) ** 2 for i in range(k)]), 0)
        doblez = np.sqrt(d[1]) - np.sqrt(d[0])       # cerca de cero, justo en el borde entre dos caras
        tuerce = azar.uniform(-.55, .55, (2, k))
        nx, ny = (px * .72 + tuerce[0])[cual], (py * .72 + tuerce[1])[cual]
        luz = .60 - .36 * nx - .52 * ny
        luz = luz + .16 * np.exp(-(doblez / .035) ** 2) * np.sign(azar.uniform(-1, .6, k))[cual]
        a = np.arctan2(yy, xx)
        f1, f2, f3 = azar.uniform(0, 6.28, 3)
        orilla = 1 + .045 * np.sign(np.sin(5 * a + f1)) * np.abs(np.sin(5 * a + f1)) ** .5 + .05 * np.sin(3 * a + f2) + .02 * np.sin(11 * a + f3)
        q = np.hypot(xx, yy)
        luz = np.clip(luz - .30 * np.clip(q - .62, 0, 1) - .12 * yy, 0, 1)[..., None]
        c = m.rgb(oscuro) * (1 - luz) + m.rgb(claro) * luz
        filo = np.clip((q / orilla - .955) * r * h.e * .9, 0, 1)[..., None]
        c = c * (1 - .55 * filo) + m.rgb("#4a3a22") * .55 * filo
        h.pega(np.dstack([np.clip(c, 0, 1), np.clip((orilla - q) * r * h.e + .5, 0, 1)]), x - 1.15 * r, y - 1.15 * r, 2.3 * r, 2.3 * r)

    def basura(self, h):
        """Lo que se asoma cuando no está vacía."""
        for q in ((23.4, 14.6, 7.2, 4), (41.2, 14.2, 7.6, 9), (32.4, 10.4, 8.0, 15)):
            self.bola_de_papel(h, *q)

    def interior(self, h):
        """El hueco oscuro de la boca."""
        self.elipse(h, *self.BOCA)
        h.llena(h.lineal(0, self.BOCA[1] - 5, 0, self.BOCA[1] + 5, (0, m_mezcla(self.color_cesto or self.color, NEGRO, .82)), (1, m_mezcla(self.color_cesto or self.color, NEGRO, .55))))

    def cesto(self, h, chico):
        """El cuerpo del cesto, con el material de las carpetas."""
        a, d = self.material(self.color_cesto or self.color)
        self.forma_cesto(h)
        h.llena(h.textura(a, 12, 14, d * 1.5), True)     # más fino que en las carpetas
        self.volumen(h)
        for y, r, ry in ((self.BOCA[1], self.BOCA[2], self.BOCA[3]), (self.FONDO[1] - 3.4, self.FONDO[2] + .5, self.FONDO[3])):
            self.aro(h, y, r, ry, 2.2 if not chico else 2.8)

    def volumen(self, h):
        """La luz de un cilindro: clara a la izquierda, oscura en las orillas."""
        h.llena(h.lineal(12, 0, 52, 0, (0, NEGRO, .42), (.10, NEGRO, .10), (.28, BLANCO, .24), (.45, BLANCO, .03), (.75, NEGRO, .16), (1, NEGRO, .52)))

    def aro(self, h, y, r, ry, g):
        """Un aro de metal al frente del cesto."""
        a, b, o = self.metal
        for dy, p, q in ((.55, h.color(o, .9), g + .7), (0, h.lineal(32 - r, 0, 32 + r, 0, (0, m_mezcla(b, NEGRO, .35)), (.26, a), (.5, b), (.8, m_mezcla(b, NEGRO, .30)), (1, m_mezcla(b, NEGRO, .55))), g)):
            self.elipse(h, 32, y + dy, r, ry, 180, 0, alreves=True)
            h.c.set_line_width(q)
            h.c.set_line_cap(cairo.LINE_CAP_ROUND)
            h.c.set_source(p)
            h.c.stroke()

    def papelera(self, tam, llena):
        h = Lienzo(64, 64, tam / 64)
        chico = tam < 48

        def silueta(t):
            self.forma_cesto(t)
            t.llena(NEGRO)
        h.sombra(silueta, 1.5, .5, 0, 1.7)
        self.interior(h)
        a, b, o = self.metal                         # la parte de atrás del aro
        self.elipse(h, *self.BOCA, 180, 360)
        h.traza(h.color(o, .9), 2.2 if not chico else 2.8, True)
        h.traza(h.color(m_mezcla(b, NEGRO, .18)), 1.5 if not chico else 2.0)
        if llena:
            self.basura(h)
        self.cesto(h, chico)
        return h

    def todo(self, carpeta):
        d = Path(carpeta) / f"Andromeda-{self.nombre}"
        for sitio, t in TAMANOS.items():
            if (d / "places" / sitio).is_symlink():
                (d / "places" / sitio).unlink()
            (d / "places" / sitio).mkdir(parents=True, exist_ok=True)
            hojas = {"user-trash": self.papelera(t, False), "user-trash-full": self.papelera(t, True)}
            for n, (dibujo, _) in CARPETAS.items():
                hojas[n] = self.dibuja(t, dibujo)
            for n, color in COLORES.items():
                hojas[f"folder-{n}"] = self.dibuja(t, None, self.color_de(color))
            for n, h in hojas.items():
                guarda(d / "places" / sitio / f"{n}.png", h)
            for n, (_, otros) in CARPETAS.items():
                for o in otros.split():
                    e = d / "places" / sitio / f"{o}.png"
                    if not e.is_symlink():
                        e.symlink_to(f"{n}.png")
        for a, b in ENLACES.items():
            e = d / "places" / a
            if not e.is_symlink() or str(e.readlink()) != b:
                e.unlink(missing_ok=True)
                e.symlink_to(b)
        self.indice(d)

    def color_de(self, color):
        return color

    def indice(self, d):
        dirs = [f"places/{t}" for t in (*[t for t in TAMANOS if "@" not in t], *[t for t in TAMANOS if "@" in t], *ENLACES)]
        t = ["[Icon Theme]", f"Name=Andromeda {self.nombre}", f"Comment=Folders of the {self.nombre} theme; everything else comes from Breeze", "Inherits=" + self.hereda, "Example=folder", "FollowsColorScheme=true",
             "DisplayDepth=32", "Directories=" + ",".join(dirs), ""]
        for q in dirs:
            s, e = q.split("/")[1].split("@")[0], 2 if "@" in q else 1
            t += [f"[{q}]", f"Size={s}", *([f"Scale={e}"] if e > 1 else []), "Context=Places", "Type=Scalable" if s == "256" else "Type=Fixed", *(["MinSize=200", "MaxSize=512"] if s == "256" else []), ""]
        (d / "index.theme").write_text("\n".join(t))
    hereda = "breeze-dark,breeze,hicolor"


def guarda(ruta, h):
    """PNG con paleta de 256 colores (y su transparencia): pesa la mitad y no se nota."""
    import imagequant
    from PIL import Image
    a = m.ocho(h.arreglo())
    im = Image.fromarray(a, "RGBA")
    if max(im.size) > 32:
        im = imagequant.quantize_pil_image(im, dithering_level=1.0, max_colors=256, min_quality=0, max_quality=100)
    im.save(ruta, compress_level=9)


class Lino(Carpetas):
    """Del cuero del marco de la ventana. Un punto más oscuro que «cabeza», el color del tema: con la costura y el latón encima, el ojo los ve iguales."""
    id, nombre, color = "lino", "Lino", "#472a1a"
    color_cesto = "#94603a"
    luz = ((0, "#ffc890", .10), (.4, "#ffc890", .01), (1, NEGRO, .26))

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
        if chico:                                    # la costura no cabe: un filo de un pixel, para que no se pierda sobre el cuero
            px = 1 / h.e
            self.forma_frente(h, px)
            h.traza(h.color("#e8cfa2", .34), px)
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

    def interior(self, h):
        self.elipse(h, *self.BOCA)
        h.llena(h.lineal(0, 12, 0, 23, (0, "#0c0f12"), (1, "#3a4047")))

    def cesto(self, h, chico):
        """Lámina perforada, como la rejilla de una bocina."""
        self.forma_cesto(h)
        h.llena(h.color("#23282e"))
        self.forma_cesto(h)
        h.dentro()
        filas = 11 if not chico else 7
        for i in range(filas):
            u = (i + .9) / filas
            y0, rx = self.BOCA[1] + 3 + (self.FONDO[1] - self.BOCA[1] - 1.5) * u, self.BOCA[2] + (self.FONDO[2] - self.BOCA[2]) * u
            for k in range(-7, 8):
                a = (k + (.5 if i % 2 else 0)) * (.205 if not chico else .30)
                if abs(a) > 1.45:
                    continue
                w = 1.25 * math.cos(a) * rx / 17 * (1 if not chico else 1.4)
                self.elipse(h, 32 + rx * math.sin(a), y0 + 3.6 * math.cos(a) - 3, max(w, .2), max(1.25 * (1 if not chico else 1.4), .2))
                h.llena(h.color("#090b0d"))
        h.fuera()
        # Los agujeros quedan oscuros; la lámina, aluminio.
        self.forma_cesto(h)
        self.volumen(h)
        self.aro(h, self.BOCA[1], self.BOCA[2], self.BOCA[3], 2.4 if not chico else 3)
        self.aro(h, self.FONDO[1] - 2.8, self.FONDO[2] + .4, self.FONDO[3], 2.4 if not chico else 3)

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


class Papel(Carpetas):
    """Una carpeta de cartulina manila con sus hojas adentro y el dibujo puesto con sello de goma."""
    id, nombre, color = "papel", "Papel", "#dfb877"
    metal = ("#2c55b8", "#1f47a8", "#16306f")    # la tinta del sello
    hereda = "breeze,breeze-dark,hicolor"
    CUELLO = "#b3261c"

    def __init__(self):
        super().__init__()
        d, _ = m.papel(384, 4, .55)
        motas = np.clip(m.ruido(384, 2.2, 41) - .84, 0, 1) * 1.8 + np.clip(m.ruido(384, 9, 42, celda_y=1.5) - .86, 0, 1) * 1.2
        self.carton = d * (1 - .20 * motas) + .05 * (m.ruido(384, 1.5, 43) - .5)

    def material(self, color):
        return m.tinte(m.rgb(color), (self.carton, 0), 1.1), 3.0

    def color_de(self, color):
        return m_mezcla(color, "#efd9ab", .34)

    def forma_atras(self, h):
        """La tapa de atrás, con su ceja recortada."""
        c = h.c
        c.new_path()
        for i, p in enumerate(((5, 50), (5, 11.5), (6.4, 9.6), (22.5, 9.6), (24.4, 11), (27, 15), (57.4, 15), (59, 16.6), (59, 50))):
            (c.move_to if i == 0 else c.line_to)(*p)
        c.close_path()

    def forma_frente(self, h, q=0):
        h.caja(3.5 + q, 21 + q, 57 - 2 * q, 34 - 2 * q, max(2.2 - q, .4))

    def atras(self, h, color, chico):
        self.forma_atras(h)
        h.llena(self.tela(h, m_mezcla(color, "#7a4e1c", .24), 4, 9), True)
        h.llena(h.lineal(0, 9.6, 0, 26, (0, BLANCO, .30), (.12, BLANCO, .06), (1, "#4a2c0c", .36)), True)
        h.traza(h.color(m_mezcla(color, "#3a220a", .66), .9), .7 if not chico else 1)
        if not chico:                                # la etiqueta de la ceja
            h.caja(8.4, 11.2, 12.6, 3.4, .5)
            h.llena(h.color("#fffdf4"))
            h.linea(9.3, 12.1, 20.1, 12.1, h.color(self.CUELLO, .95), .9)
            h.linea(9.9, 13.6, 17, 13.6, h.color("#5f4c39", .65), .5)
        for x, y, w, giro, c in ((7.6, 17.4, 48, -.7, "#eadfc6"), (8.4, 18.2, 47.6, .5, "#fffcf2")):   # las hojas
            h.c.save()
            h.c.translate(32, 30)
            h.c.rotate(math.radians(giro))
            h.c.translate(-32, -30)
            h.c.rectangle(x, y, w, 20)
            h.llena(h.color(c), True)
            h.traza(h.color("#8c714c", .65), .5)
            h.c.restore()

    def frente(self, h, color, chico):
        self.forma_frente(h)
        h.llena(self.tela(h, color, 3, 20), True)
        h.llena(h.lineal(0, 21, 0, 55, (0, BLANCO, .20), (.35, BLANCO, .04), (1, "#4a2c0c", .20)), True)
        h.traza(h.color(m_mezcla(color, "#3a220a", .66), .95), .7 if not chico else 1.1)
        h.linea(5, 22, 59, 22, h.color("#fff6df", .75), .7 if not chico else 1.1)
        if not chico:                                # los dobleces del lomo
            for y in (50.4, 52.6):
                h.linea(4.4, y, 59.6, y, h.color("#5a3810", .30), .6)
                h.linea(4.4, y + .6, 59.6, y + .6, h.color("#fff6df", .45), .5)

    LATON = ("#fbe7ae", "#c99a3f", "#5a3c12")

    def interior(self, h):
        """Un cesto de alambre de latón: se ve lo de atrás."""
        self.alambres(h, 180, 360, 1.0, .55)

    def alambres(self, h, de, a, g, oscuro=0.0):
        (x, y, rx, ry), (x2, y2, rx2, ry2) = self.BOCA, self.FONDO
        claro, medio, orilla = (m_mezcla(c, "#2a1808", oscuro) for c in self.LATON)
        lados = 11
        laton = h.lineal(12, 0, 52, 0, (0, m_mezcla(medio, NEGRO, .35)), (.28, claro), (.55, medio), (1, m_mezcla(medio, NEGRO, .45)))
        for p, q_ in ((h.color(orilla), g + .9), (laton, g)):
            for k in range(lados + 1):
                q = math.radians(de + (a - de) * k / lados)
                h.linea(x + rx * math.cos(q), y + ry * math.sin(q), x2 + rx2 * math.cos(q), y2 + ry2 * math.sin(q), p, q_)
            for u in (.33, .66):
                self.elipse(h, x, y + (y2 - y) * u, rx + (rx2 - rx) * u, ry + (ry2 - ry) * u, de, a)
                h.traza(p, q_)

    def basura(self, h):
        """Letras que no quedaron: el cesto es de alambre y se ven todas."""
        for q in ((26, 47.6, 7.4, 21), (38, 47.2, 7.6, 22), (31, 38, 8, 23), (24.4, 29, 7.6, 24), (39.8, 30, 8.2, 25), (32, 21.6, 8.2, 26), (23.6, 15.4, 7, 4), (41.4, 14.8, 7.6, 9), (32.6, 10.6, 8.2, 15)):
            self.bola_de_papel(h, *q)

    def cesto(self, h, chico):
        g = 1.05 if not chico else 1.5
        self.elipse(h, *self.FONDO)
        h.traza(h.color(self.LATON[2]), 2.3, True)
        h.traza(h.color(self.LATON[1]), 1.3)
        self.alambres(h, 0, 180, g)
        self.labio(h, 0, 180)

    def labio(self, h, de, a):
        c, medio, orilla = self.LATON
        for g, p in ((3.0, h.color(orilla)), (1.9, h.lineal(12, 0, 52, 0, (0, m_mezcla(medio, NEGRO, .3)), (.28, c), (.55, medio), (1, m_mezcla(medio, NEGRO, .4))))):
            self.elipse(h, *self.BOCA, de, a)
            h.traza(p, g)

    def papelera(self, tam, llena):
        """Sin sombra de cuerpo entero: por entre los alambres pasa la luz."""
        h = Lienzo(64, 64, tam / 64)
        chico = tam < 48
        h.sombra(lambda t: (self.elipse(t, self.FONDO[0], self.FONDO[1] + 1.4, self.FONDO[2] + 1.6, self.FONDO[3]), t.llena(NEGRO)), 1.4, .5)
        self.interior(h)
        self.labio(h, 180, 360)
        if llena:
            self.basura(h)
        self.cesto(h, chico)
        return h

    def herraje(self, h, dibujo, chico):
        """El dibujo, en tinta: no cubre parejo, como todo sello de goma."""
        k = 1.10 if not chico else 1.30
        t = Lienzo(64, 64, h.e)
        t.c.translate(32, 36.4 if not chico else 38)
        t.c.rotate(math.radians(-5 if h.e >= .9 else 0))
        t.c.scale(k, k)
        t.c.set_source(t.color(self.metal[1]))
        dibujo(t.c)
        a = t.arreglo()
        if not chico:
            n = a.shape[0]
            grano = cv2.resize(m.ruido(256, 3.2, 77, 2), (n, n), interpolation=cv2.INTER_AREA if n < 256 else cv2.INTER_LINEAR)
            a[..., 3] *= np.clip(.60 + .95 * grano, .55, .95)
        h.pega(a)

    def sola(self, h, chico):
        """El cierre de hilo rojo, de botón a botón."""
        if chico:
            h.caja(22, 34, 20, 8, .8)
            h.llena(h.color("#fffdf4"))
            h.linea(24.5, 36.4, 39.5, 36.4, h.color(self.CUELLO), 1.4)
            return
        x, y0, y1, r, c = 32, 29.6, 44.2, 4.4, h.c
        for y in (y0, y1):
            h.circulo(x + .2, y + .9, r + .1)
            h.llena(h.color("#3a220a", .45))
            h.circulo(x, y, r)
            h.llena(h.radial(x, y, r, (0, "#d8493a"), (.7, "#b3261c"), (1, "#8a170f"), fx=x - 1.2, fy=y - 1.4))
            h.circulo(x, y, r - .9)
            h.traza(h.color("#6d0e07", .45), .5)

        def hilo(pintura, g, dy=0):
            """El hilo encerado: cruza de un botón al otro, da la vuelta y cuelga la punta."""
            c.save()
            c.translate(0, dy)
            c.new_path()
            c.move_to(x - 2.1, y0 + .2)
            c.curve_to(x - 2.1, y0 + 5.6, x + 2.1, y1 - 5.6, x + 2.1, y1 - .2)
            c.move_to(x + 2.1, y0 + .2)
            c.curve_to(x + 2.1, y0 + 5.6, x - 2.1, y1 - 5.6, x - 2.1, y1 - .2)
            c.new_sub_path()
            c.arc(x, y0, 2.1, math.pi, 2 * math.pi)
            c.new_sub_path()
            c.arc(x, y1 - .1, 2.1, 0, math.pi)
            c.curve_to(x - 1.9, y1 + 3.2, x + 2.6, y1 + 2.4, x + 5.4, y1 + 5.6)
            c.set_line_width(g)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_source(pintura)
            c.stroke()
            c.restore()
        hilo(h.color("#3a1206", .55), 1.15, .55)
        hilo(h.color("#c9a871"), 1.05)
        hilo(h.color("#fff6df"), .6, -.1)
        for y in (y0, y1):
            h.circulo(x, y, 1.05)
            h.llena(h.radial(x, y, 1.1, (0, "#fff3c8"), (.6, "#d0a044"), (1, "#6e4c12"), fx=x - .4, fy=y - .4))


class Cristal(Carpetas):
    """Una carpeta de vidrio: adentro se ven las hojas, y el dibujo va esmerilado en la tapa."""
    id, nombre, color = "cristal", "Cristal", "#2f9fe6"
    metal = ("#ffffff", "#f2fbff", "#06406e")
    hereda = "breeze,breeze-dark,hicolor"
    MAR = "#05335c"

    def material(self, color):
        return np.broadcast_to(m.rgb(color), (8, 8, 3)).copy(), 1.0

    def color_de(self, color):
        return m_mezcla(m_mezcla(color, BLANCO, .22), "#2f9fe6", .22)

    def canto(self, h, traza, g, op=1.0):
        """La línea de afuera y, por dentro, la luz que corre por la arista."""
        traza(h, 0)
        h.traza(h.color(self.MAR, .85 * op), g)
        traza(h, g * .9)
        h.traza(h.lineal(0, 9, 0, 56, (0, BLANCO, .95 * op), (.45, BLANCO, .55 * op), (1, BLANCO, .75 * op)), g * .8)

    def atras(self, h, color, chico):
        self.forma_atras(h)
        h.llena(h.lineal(0, 10, 0, 50, (0, m_mezcla(color, BLANCO, .50), .96), (.35, color, .94), (1, m_mezcla(color, self.MAR, .45), .94)))
        self.canto(h, lambda t, q: self.forma_atras(t), 1.0 if not chico else 1.3, .9)
        if not chico:
            h.caja(9, 11.6, 13, 1.7, .85)                        # el reflejo de la ceja
            h.llena(h.color(BLANCO, .65))
        for x, y, w, c in ((7.6, 16.6, 48.8, "#cfe6f7"), (8.6, 17.8, 46.8, "#ffffff")):      # las hojas
            h.caja(x, y, w, 34, 1)
            h.llena(h.color(c), True)
            h.traza(h.color("#5d8fb5", .55), .5)

    def frente(self, h, color, chico):
        self.forma_frente(h)
        h.llena(h.lineal(0, 20, 0, 55, (0, m_mezcla(color, BLANCO, .55), .74), (.46, m_mezcla(color, BLANCO, .12), .84), (.50, m_mezcla(color, self.MAR, .10), .90), (1, m_mezcla(color, "#7fe4ff", .42), .92)), True)
        h.llena(h.radial(32, 58, 34, (0, "#aef0ff", .75), (.6, "#5fd0fb", .22), (1, "#5fd0fb", 0)))     # la luz que se junta abajo
        self.forma_frente(h)
        h.dentro()
        h.c.new_path()                                           # el reflejo grande, que baja en curva
        h.c.move_to(0, 18)
        h.c.line_to(64, 18)
        h.c.line_to(64, 31)
        h.c.curve_to(46, 38, 20, 34.5, 0, 41)
        h.c.close_path()
        h.llena(h.lineal(0, 20, 0, 40, (0, BLANCO, .72), (1, BLANCO, .12)))
        h.fuera()
        self.canto(h, self.forma_frente, 1.0 if not chico else 1.3)

    def herraje(self, h, dibujo, chico):
        k = 1.14 if not chico else 1.32
        for dx, dy, p in ((0, 1.2, h.color(self.MAR, .50)), (0, .5, h.color(self.MAR, .55)), (0, 0, h.lineal(0, -10, 0, 10, (0, BLANCO), (1, "#dff4ff")))):
            h.c.save()
            h.c.translate(32 + dx, 38.4 + dy)
            h.c.scale(k, k)
            h.c.set_source(p)
            dibujo(h.c)
            h.c.restore()

    # Un frasco: el vidrio deja ver lo que tiene adentro.
    def interior(self, h):
        self.forma_cesto(h)
        h.llena(h.lineal(0, 17, 0, 57, (0, "#bfe9ff", .50), (1, "#1b7fc4", .55)))
        self.elipse(h, *self.BOCA)
        h.llena(h.lineal(0, 12, 0, 23, (0, "#0b4f86", .55), (1, "#7fd0f7", .35)))
        self.elipse(h, *self.FONDO)
        h.llena(h.color("#0b4f86", .45))

    def basura(self, h):
        for q in ((26, 47.6, 7.4, 21), (38, 47.2, 7.6, 22), (31, 38, 8, 23), (24.4, 29, 7.6, 24), (39.8, 30, 8.2, 25), (32, 21.6, 8.2, 26), (23.6, 15.4, 7, 4), (41.4, 14.8, 7.6, 9), (32.6, 10.6, 8.2, 15)):
            self.bola_de_papel(h, *q, claro="#ffffff", oscuro="#7fa6c4")

    def cesto(self, h, chico):
        self.forma_cesto(h)
        h.llena(h.lineal(12, 0, 52, 0, (0, "#0b5fa3", .66), (.12, "#8fd8fb", .34), (.30, BLANCO, .20), (.62, "#7fcdf5", .22), (.88, "#8fd8fb", .30), (1, "#0b5fa3", .62)), True)
        h.llena(h.lineal(0, 34, 0, 58, (0, "#5fd6ff", 0), (1, "#8fecff", .55)))
        for x0, x1, w, op in ((17.6, 21.6, 3.6, .70), (47.4, 44.4, 1.6, .55)):                # los reflejos de la ventana
            h.poligono((x0, 23), (x0 + w, 23.6), (x1 + w * .8, 51), (x1, 50.4), r=1.2)
            h.llena(h.lineal(0, 23, 0, 51, (0, BLANCO, op), (1, BLANCO, op * .25)))
        self.forma_cesto(h)
        h.traza(h.color(self.MAR, .75), .9)
        self.aro(h, self.BOCA[1], self.BOCA[2], self.BOCA[3], 2.2 if not chico else 2.8)

    def aro(self, h, y, r, ry, g):
        for q, p in ((g + 1.0, h.color(self.MAR, .85)), (g, h.lineal(32 - r, 0, 32 + r, 0, (0, "#7fc4ee"), (.25, "#ffffff"), (.55, "#bfe6fb"), (.8, "#f4fcff"), (1, "#6fb8e6")))):
            self.elipse(h, 32, y, r, ry, 180, 0, alreves=True)
            h.c.set_line_width(q)
            h.c.set_line_cap(cairo.LINE_CAP_ROUND)
            h.c.set_source(p)
            h.c.stroke()


class Consola(Carpetas):
    """Una carpeta de vidrio negro con su contorno de neón."""
    id, nombre, color = "consola", "Consola", "#a3e635"

    def color_de(self, color):
        return {"#2b2b2f": "#8a9a86", "#6a6c72": "#c9d6c4"}.get(color, m_mezcla(color, BLANCO, .34))

    def neon(self, h, traza, color, g, brillo=1.0):
        """El tubo: resplandor ancho, resplandor corto, color y un hilo casi blanco."""
        for q, op, c in ((g * 4.6, .13 * brillo, color), (g * 2.6, .26 * brillo, color), (g, 1, color), (g * .42, .80, m_mezcla(color, BLANCO, .82))):
            traza(h)
            h.traza(h.color(c, op), q)

    def panel(self, h, traza, color, y0, y1):
        traza(h)
        h.llena(h.lineal(0, y0, 0, y1, (0, m_mezcla(color, "#030803", .74), .97), (.55, m_mezcla(color, "#030803", .88), .97), (1, m_mezcla(color, "#030803", .80), .97)))

    def atras(self, h, color, chico):
        self.panel(h, self.forma_atras, color, 10, 50)
        self.neon(h, self.forma_atras, m_mezcla(color, "#1c3a0c", .30), 1.1 if not chico else 1.5, .6)

    def frente(self, h, color, chico):
        self.panel(h, self.forma_frente, color, 20, 55)
        if not chico:
            self.forma_frente(h)
            h.dentro()
            for i in range(-1, 9):                       # el panal, apenas
                for j in range(6):
                    x, y = 4 + 8 * i + (4 if j % 2 else 0), 21 + 6.93 * j
                    h.poligono(*[(x + 4.6 * math.sin(math.radians(60 * k)), y + 4.6 * math.cos(math.radians(60 * k))) for k in range(6)])
                    h.traza(h.color(color, .10), .5)
            h.llena(h.radial(32, 60, 36, (0, color, .34), (1, color, 0)))
            h.caja(0, 40, 64, 20)
            h.llena(h.radial(32, 60, 34, (0, color, .30), (1, color, 0)))
            h.fuera()
        self.neon(h, lambda t: self.forma_frente(t, .4), color, 1.35 if not chico else 1.9)

    def herraje(self, h, dibujo, chico):
        """El dibujo, encendido: un resplandor debajo y el trazo claro encima."""
        k = 1.10 if not chico else 1.30
        t = Lienzo(64, 64, h.e)
        t.c.translate(32, 38)
        t.c.scale(k, k)
        t.c.set_source(t.color(BLANCO))
        dibujo(t.c)
        a = t.arreglo()[..., 3]
        luz = np.clip(cv2.GaussianBlur(a, (0, 0), 1.9 * h.e) * 1.05 + cv2.GaussianBlur(a, (0, 0), .8 * h.e) * .35, 0, .9)
        h.pega(np.dstack([np.broadcast_to(m.rgb(self.color), (*a.shape, 3)), luz]))
        h.pega(np.dstack([np.broadcast_to(m.rgb("#eaffc0"), (*a.shape, 3)), a]))

    def sola(self, h, chico):
        """Un anillo encendido, como el botón de una consola."""
        for r, op, g in ((5.6, 1, 1.5), (2.2, 1, 0)) if not chico else ((6.2, 1, 2.2),):
            if g:
                self.neon(h, lambda t, q=r: t.circulo(32, 38, q), self.color, g)
            else:
                h.circulo(32, 38, r + 1.4)
                h.llena(h.color(self.color, .35))
                h.circulo(32, 38, r)
                h.llena(h.color("#eaffc0"))

    def papelera(self, tam, llena):
        """Un cesto dibujado con luz."""
        h = Lienzo(64, 64, tam / 64)
        chico = tam < 48
        g = 1.3 if not chico else 2.0
        (x, y, rx, ry), (x2, y2, rx2, ry2) = self.BOCA, self.FONDO
        h.sombra(lambda t: (self.forma_cesto(t), t.llena(NEGRO)), 1.5, .5, 0, 1.7)
        self.elipse(h, *self.BOCA)
        h.llena(h.color("#050c04", .96))
        self.neon(h, lambda t: self.elipse(t, *self.BOCA, 180, 360), m_mezcla(self.color, "#1c3a0c", .30), g * .9, .5)
        if llena:
            for q in ((23.4, 14.6, 7.2, 4), (41.2, 14.2, 7.6, 9), (32.4, 10.4, 8.0, 15)):
                self.bola_de_papel(h, *q, claro="#f2ffdc", oscuro="#3d5a26")
        self.forma_cesto(h)
        h.llena(h.lineal(12, 0, 52, 0, (0, "#0d1c08", .95), (.3, "#1d3a0f", .93), (.7, "#0d1c08", .95), (1, "#060d04", .97)), True)
        h.llena(h.radial(32, 60, 30, (0, self.color, .34), (1, self.color, 0)))
        if not chico:
            for k in (-2, -1, 0, 1, 2):
                q = math.radians(90 - 27 * k)
                h.linea(x + rx * math.cos(q) * .98, y + ry * math.sin(q) + 4, x2 + rx2 * math.cos(q), y2 + ry2 * math.sin(q) - 3, h.color(self.color, .34), .8)
        self.neon(h, self.forma_cesto, self.color, g)
        self.neon(h, lambda t: self.elipse(t, *self.BOCA, 0, 180), self.color, g * 1.25)
        return h


class Cosmico(Carpetas):
    """Cada carpeta guarda un pedazo de cielo: una nebulosa distinta detrás del vidrio."""
    id, nombre, color = "cosmico", "Cosmico", "#8b5cf6"
    metal = ("#eafcff", "#a392f5", "#0c0826")
    CIAN, ROSA, LILA, HONDO = "#22d3ee", "#f472b6", "#c9bcff", "#0c0826"

    def color_de(self, color):
        return {"#2b2b2f": "#6a63a8", "#6a6c72": "#a7a2d8"}.get(color, m_mezcla(color, "#c9a8ff", .20))

    def cielo(self, semilla):
        """La nebulosa de esa carpeta, con sus estrellas, de 512 × 512 para 64 × 64."""
        if semilla not in self.guardadas:
            from cosmico import nebulosa
            a = nebulosa(512, 1.75, 300 + semilla % 900, .02) * 1.18
            azar = np.random.default_rng(semilla)
            for _ in range(46):                          # estrellas chicas, unas pocas con brillo
                x, y, r, op = azar.integers(12, 500), azar.integers(12, 500), azar.uniform(.9, 2.3), azar.uniform(.35, 1)
                yy, xx = np.mgrid[-10:11, -10:11].astype(np.float32)
                q = np.exp(-(xx * xx + yy * yy) / (2 * r * r))[..., None] * op
                a[y - 10:y + 11, x - 10:x + 11] = a[y - 10:y + 11, x - 10:x + 11] * (1 - q) + m.rgb("#f1ebff") * q
            self.guardadas[semilla] = np.clip(a, 0, 1)
        return self.guardadas[semilla]

    def dibuja(self, tam, dibujo=None, color=None):
        import zlib
        self.cual = zlib.crc32((dibujo.__name__ if dibujo else color or "sola").encode())
        return super().dibuja(tam, dibujo, color)

    def canto(self, h, traza, g, op=1.0):
        """La arista: afuera la noche; adentro, la atmósfera, cian de un lado y rosa del otro."""
        traza(h, 0)
        h.traza(h.color(self.HONDO, .90 * op), g)
        traza(h, g * .9)
        h.traza(h.lineal(3, 0, 61, 0, (0, m_mezcla(self.CIAN, BLANCO, .35), op), (.42, self.LILA, .82 * op), (.62, self.LILA, .82 * op), (1, m_mezcla(self.ROSA, BLANCO, .35), op)), g * .8)

    def atras(self, h, color, chico):
        self.forma_atras(h)
        h.llena(h.lineal(0, 10, 0, 46, (0, m_mezcla(color, BLANCO, .30), 1), (.30, m_mezcla(color, "#3b259c", .42), 1), (1, m_mezcla(color, self.HONDO, .70), 1)))
        self.canto(h, lambda t, q: self.forma_atras(t), 1.0 if not chico else 1.3, .8)
        if not chico:
            h.caja(9, 11.7, 12.5, 1.5, .75)
            h.llena(h.color(BLANCO, .55))

    def frente(self, h, color, chico):
        self.forma_frente(h)
        propio = color == self.color
        if chico:
            h.llena(h.lineal(6, 20, 58, 56, (0, m_mezcla(color, self.CIAN if propio else BLANCO, .30)), (.40, m_mezcla(color, "#4527b4" if propio else self.HONDO, .45)), (1, m_mezcla(color, self.HONDO, .58))), True)
        else:
            a = self.cielo(self.cual)
            if not propio:                               # la misma nube, teñida
                gris = a.max(-1, keepdims=True)
                a = np.clip(m.rgb(color) * (.16 + 1.15 * gris) + np.clip(gris - .72, 0, 1) * 2, 0, 1)
            h.llena(h.textura(a, 0, 6, 8), True)
            h.llena(h.radial(8, 20, 46, (0, "#8ff1ff" if propio else m_mezcla(color, BLANCO, .6), .34), (1, self.CIAN if propio else color, 0)), True)
            h.llena(h.lineal(0, 20, 0, 55, (0, BLANCO, .20), (.42, BLANCO, .03), (.70, self.HONDO, 0), (1, self.HONDO, .42)), True)
            self.forma_frente(h)
            h.dentro()                                   # el reflejo del vidrio, en curva
            h.c.new_path()
            h.c.move_to(0, 18)
            h.c.line_to(64, 18)
            h.c.line_to(64, 27)
            h.c.curve_to(44, 33, 22, 30, 0, 37)
            h.c.close_path()
            h.llena(h.lineal(0, 20, 0, 37, (0, BLANCO, .30), (1, BLANCO, .05)))
            h.fuera()
        self.canto(h, self.forma_frente, 1.0 if not chico else 1.3)

    def lucero(self, h, x, y, r, op=1.0):
        """Una estrella de cuatro puntas con su halo."""
        h.circulo(x, y, r * .95)
        h.llena(h.radial(x, y, r * .95, (0, self.CIAN, .55 * op), (1, self.CIAN, 0)))
        h.poligono(*[(x + (r if k % 2 == 0 else r * .20) * math.sin(math.pi / 4 * k), y - (r if k % 2 == 0 else r * .20) * math.cos(math.pi / 4 * k)) for k in range(8)])
        h.llena(h.color(BLANCO, op))

    def herraje(self, h, dibujo, chico):
        """El dibujo, encendido como una constelación."""
        k = 1.12 if not chico else 1.32
        t = Lienzo(64, 64, h.e)
        t.c.translate(32, 38.2)
        t.c.scale(k, k)
        t.c.set_source(t.color(BLANCO))
        dibujo(t.c)
        a = t.arreglo()[..., 3]
        tinta = lambda c, q: np.dstack([np.broadcast_to(m.rgb(c), (*a.shape, 3)), q])
        h.pega(tinta(self.HONDO, np.clip(cv2.GaussianBlur(a, (0, 0), 1.1 * h.e) * (.95 if not chico else .6), 0, .70)))
        if not chico:
            h.pega(tinta("#7de9fb", np.clip(cv2.GaussianBlur(a, (0, 0), 2.0 * h.e) * .60, 0, .55)))
        h.pega(tinta("#ffffff", a))
        if h.e >= 1.5:
            self.lucero(h, 50.5, 27.2, 3.4, .95)
            self.lucero(h, 13.2, 47.6, 2.2, .75)

    def sola(self, h, chico):
        if chico:
            self.lucero(h, 32, 38, 8.4)
            return
        # Andrómeda: sus estrellas principales, unidas como en el mapa del cielo.
        p = [(15.5, 44.6, 2.5), (25.2, 40.6, 2.9), (34.4, 38.2, 3.9), (46.8, 32.4, 3.2)]
        rama = [(34.4, 38.2, 0), (37.8, 45.2, 2.2), (45.0, 48.4, 2.5)]
        for camino in (p, rama):
            for (x0, y0, _), (x1, y1, _) in zip(camino, camino[1:]):
                h.linea(x0, y0, x1, y1, h.color("#a9eefb", .55), .7)
        for x, y, r in (*p, *rama[1:]):
            self.lucero(h, x, y, r)

    def interior(self, h):
        self.forma_cesto(h)
        h.llena(h.lineal(0, 17, 0, 57, (0, "#2a1d66", .72), (1, "#120c33", .86)))
        self.elipse(h, *self.BOCA)
        h.llena(h.lineal(0, 12, 0, 23, (0, "#07041c", .92), (1, "#3a2793", .70)))

    def basura(self, h):
        for q in ((26, 47.6, 7.4, 21), (38, 47.2, 7.6, 22), (31, 38, 8, 23), (24.4, 29, 7.6, 24), (39.8, 30, 8.2, 25), (32, 21.6, 8.2, 26), (23.6, 15.4, 7, 4), (41.4, 14.8, 7.6, 9), (32.6, 10.6, 8.2, 15)):
            self.bola_de_papel(h, *q, claro="#fbf8ff", oscuro="#5d4fa8")

    def cesto(self, h, chico):
        self.forma_cesto(h)
        h.llena(h.lineal(12, 0, 52, 0, (0, "#1a1048", .84), (.14, "#8f74f4", .46), (.32, "#c9bcff", .24), (.62, "#7a5cf0", .26), (.86, "#a07bff", .36), (1, "#1a1048", .84)), True)
        h.llena(h.radial(20, 30, 30, (0, self.CIAN, .26), (1, self.CIAN, 0)), True)
        h.llena(h.radial(46, 52, 26, (0, self.ROSA, .34), (1, self.ROSA, 0)))
        if not chico:
            for x0, x1, w, op in ((17.8, 21.8, 3.0, .50), (47.2, 44.2, 1.4, .40)):
                h.poligono((x0, 23), (x0 + w, 23.6), (x1 + w * .8, 51), (x1, 50.4), r=1.1)
                h.llena(h.lineal(0, 23, 0, 51, (0, BLANCO, op), (1, BLANCO, op * .15)))
            for x, y, r in ((29, 45, 2.0), (38.5, 34, 2.8), (34, 51, 1.3)):
                self.lucero(h, x, y, r, .85)
        self.forma_cesto(h)
        h.traza(h.lineal(14, 0, 50, 0, (0, self.CIAN, .85), (.5, self.LILA, .60), (1, self.ROSA, .85)), .9 if not chico else 1.3)
        self.aro(h, self.BOCA[1], self.BOCA[2], self.BOCA[3], 2.0 if not chico else 2.6)

    def aro(self, h, y, r, ry, g):
        for q, p in ((g + 1.0, h.color(self.HONDO, .85)), (g, h.lineal(32 - r, 0, 32 + r, 0, (0, "#4fdcf2"), (.28, "#ffffff"), (.55, "#c9bcff"), (.8, "#f6dcff"), (1, "#f48cc4")))):
            self.elipse(h, 32, y, r, ry, 180, 0, alreves=True)
            h.c.set_line_width(q)
            h.c.set_line_cap(cairo.LINE_CAP_ROUND)
            h.c.set_source(p)
            h.c.stroke()


class Fino:
    """El mismo lápiz con la punta más delgada: para los íconos que son puro trazo."""

    def __init__(self, c, punta):
        self._c, self._punta = c, punta

    def __getattr__(self, n):
        return getattr(self._c, n)

    def set_line_width(self, g):
        self._c.set_line_width(g * self._punta)


class Mercury(Carpetas):
    """Un cartapacio de laca de tinta con filo de oro, con sus hojas de pergamino. De chicos, los íconos son
    de puro trazo, como los de la app."""
    id, nombre, color = "mercury", "Mercury", "#24252c"
    metal = ("#fbeec4", "#d9b46a", "#4a330d")
    hereda = "breeze-dark,breeze,hicolor"
    ORO, FILO = "#e0bd74", ("#f7e6b8", "#d9b46a", "#8e6826")
    HOJAS = ("#b9ad94", "#efe7d6")
    TINTA, BRILLO, RUBI, LUMBRE, GRANO = "#0c0d10", .16, "#d5322a", .24, .34
    glifo_ = 1.0                                    # cuánto pesan los trazos del dibujo
    canto_ = (1.7, .9)                              # la línea de afuera: grueso y fuerza

    def __init__(self):
        super().__init__()
        n = 384
        self.humo = .55 * (m.ruido(n, 1.5, 61) - .5) + .45 * (m.ruido(n, 90, 62, 3) - .5)
        self.vivos = {}

    def material(self, color):
        return np.clip(m.rgb(color) * (1 + self.GRANO * self.humo[..., None]) + .020 * self.humo[..., None], 0, 1), 6.0

    OSCURECE, ACLARA = ("#17181c", .42), ("#fff6dc", .34)

    def color_de(self, color):
        """Una carpeta de otro color: de grande, su laca; de chica, el color vivo."""
        laca = m_mezcla(color, *self.OSCURECE)
        self.vivos[laca] = color
        return laca

    # De chicos: solo el trazo.
    def linea_(self, h):
        return h.color(self.ORO)

    def dibuja(self, tam, dibujo=None, color=None):
        if tam >= 48:
            return super().dibuja(tam, dibujo, color)
        h = Lienzo(24, 24, tam / 24)
        punta = {16: .84, 22: .80, 24: .80, 32: .74, 44: .70}.get(tam, .72)
        c = Fino(h.c, punta)
        vivo = self.vivos.get(color, color)
        c.set_source(self.linea_(h) if color is None else h.color(m_mezcla(vivo, *self.ACLARA)))
        if dibujo:
            c.translate(12, 12)
            c.scale(1.02, 1.02)
            dibujo(c)
            return h
        c.new_path()                                # la carpeta, de una sola línea
        for i, q in enumerate(((2.6, 18.2), (2.6, 5.8), (2.6, 4.9, 3.2, 4.4, 4.0, 4.4), (8.6, 4.4), (9.5, 4.4, 9.9, 4.8, 10.4, 5.5), (11.4, 6.9), (19.6, 6.9), (20.8, 6.9, 21.4, 7.5, 21.4, 8.7), (21.4, 18.2), (21.4, 19.3, 20.8, 19.9, 19.7, 19.9), (4.3, 19.9), (3.2, 19.9, 2.6, 19.3, 2.6, 18.2))):
            (c.move_to if i == 0 else c.line_to)(*q) if len(q) == 2 else c.curve_to(*q)
        c.close_path()
        c.set_line_width(2.1)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.stroke_preserve()
        if color is not None:
            linea = c.get_source()
            c.set_source(h.color(vivo, .50))
            c.fill_preserve()
            c.set_source(linea)
        c.new_path()
        c.move_to(2.8, 10.6)
        c.line_to(21.2, 10.6)
        c.set_line_width(1.5)
        c.stroke()
        return h

    # De grandes: el cartapacio.
    def oro(self, h, op=1.0):
        a, b, c = self.FILO
        return h.lineal(4, 8, 58, 58, (0, a, op), (.30, b, op), (.62, c, op), (1, b, op))

    def atras(self, h, color, chico):
        self.forma_atras(h)
        h.llena(self.tela(h, m_mezcla(color, self.TINTA, .40), 4, 9), True)
        h.llena(h.lineal(0, 10, 0, 24, (0, BLANCO, self.BRILLO * .7), (.3, BLANCO, .02), (1, NEGRO, .25)))
        self.forma_atras(h)
        h.traza(h.color(self.TINTA, self.canto_[1]), self.canto_[0] - .2)
        self.forma_atras(h)
        h.traza(self.oro(h, .92), .85)
        for x, y, w, giro, q in ((7.4, 17.0, 49, -.5, self.HOJAS[0]), (8.2, 18.0, 47.6, .35, self.HOJAS[1])):      # las hojas
            h.c.save()
            h.c.translate(32, 30)
            h.c.rotate(math.radians(giro))
            h.c.translate(-32, -30)
            h.caja(x, y, w, 20, .6)
            h.llena(h.lineal(0, y, 0, y + 4, (0, q), (1, m_mezcla(q, "#5a4526", .35))), True)
            h.traza(h.color("#3a2a12", .55), .4)
            h.c.restore()

    def frente(self, h, color, chico):
        self.forma_frente(h)
        h.llena(self.tela(h, color, 3, 20), True)
        h.llena(h.lineal(0, 20, 0, 55, (0, BLANCO, self.BRILLO), (.40, BLANCO, .02), (.62, self.TINTA, 0), (1, self.TINTA, .46 if self.BRILLO < .5 else .10)), True)
        h.llena(h.radial(7, 19, 40, (0, "#e9c680", .30), (.5, "#d9b46a", .10), (1, "#d9b46a", 0)), True)
        h.llena(h.radial(60, 58, 26, (0, self.RUBI, self.LUMBRE), (1, self.RUBI, 0)))
        self.forma_frente(h)
        h.traza(h.color(self.TINTA, self.canto_[1]), self.canto_[0])
        self.forma_frente(h, .15)
        h.traza(self.oro(h), 1.0)
        self.forma_frente(h, 2.5)                    # el segundo filete, como en las pastas de un libro
        h.traza(self.oro(h, .42), .42)

    def herraje(self, h, dibujo, chico):
        """El dibujo, estampado con pan de oro."""
        for dx, dy, p in ((0, .9, h.color(NEGRO, .50)), (0, .35, h.color(self.metal[2])), (0, 0, None)):
            h.c.save()
            h.c.translate(32 + dx, 38.2 + dy)
            h.c.scale(1.02, 1.02)
            h.c.set_source(p or self._paradas(h))
            dibujo(Fino(h.c, .80 * self.glifo_))
            h.c.restore()

    def sola(self, h, chico):
        """El signo de Mercurio."""
        for dy, p in ((.9, h.color(NEGRO, .50)), (.35, h.color(self.metal[2])), (0, h.lineal(0, 27, 0, 49, (0, self.metal[0]), (.5, self.metal[1]), (1, m_mezcla(self.metal[0], self.metal[1], .5))))):
            h.c.save()
            h.c.translate(32, 38.6 + dy)
            h.c.set_source(p)
            glifo(h.c, 10.2, 1.28 * self.glifo_)
            h.c.restore()

    # La papelera es un crisol: con papeles adentro, arde.
    BRASA = "#ff5a3a"

    def papelera(self, tam, llena):
        if tam >= 48:
            return super().papelera(tam, llena)
        h = Lienzo(24, 24, tam / 24)
        c = Fino(h.c, {16: .84, 22: .80, 24: .80, 32: .74, 44: .70}.get(tam, .72))
        c.set_source(self.linea_(h))
        if llena:                                    # con algo adentro, va lleno
            c.new_path()
            for i, q in enumerate(((5.4, 8.2), (18.6, 8.2), (17.5, 19.6), (6.5, 19.6))):
                (c.move_to if i == 0 else c.line_to)(*q)
            c.close_path()
            c.set_source(h.color(self.ORO, .42))
            c.fill()
            c.set_source(self.linea_(h))
        _trazo(c, 2.1, (5.2, 7), (6.2, 18.8), (6.3, 20.1, 7.0, 20.7, 8.2, 20.7), (15.8, 20.7), (17.0, 20.7, 17.7, 20.1, 17.8, 18.8), (18.8, 7))
        _trazo(c, 2.1, (3.4, 6.8), (20.6, 6.8))
        _trazo(c, 2.1, (9.0, 6.4), (9.4, 3.7), (14.6, 3.7), (15.0, 6.4))
        if not llena:
            _trazo(c, 1.7, (10, 10.6), (10.3, 17))
            _trazo(c, 1.7, (14, 10.6), (13.7, 17))
        return h

    def interior(self, h):
        self.elipse(h, *self.BOCA)
        h.llena(h.lineal(0, 12, 0, 23, (0, m_mezcla(self.color, NEGRO, .80)), (1, m_mezcla(self.color, NEGRO, .45))))

    def basura(self, h):
        self.elipse(h, *self.BOCA)
        h.llena(h.radial(32, 17.5, 20, (0, "#ffd08a", .95), (.35, self.BRASA, .85), (1, "#7a120d", .2)))
        for q in ((23.4, 14.6, 7.2, 4), (41.2, 14.2, 7.6, 9), (32.4, 10.4, 8.0, 15)):
            self.bola_de_papel(h, *q, claro="#fffaec", oscuro="#a07a4a")
        h.llena(h.radial(32, 24, 22, (0, self.BRASA, .55), (1, self.BRASA, 0)))

    def cesto(self, h, chico):
        a, d = self.material(self.color)
        self.forma_cesto(h)
        h.llena(h.textura(a, 12, 14, d), True)
        self.volumen(h)
        self.forma_cesto(h)
        h.dentro()
        h.caja(0, 0, 64, 64)
        h.llena(h.radial(46, 60, 26, (0, self.RUBI, self.LUMBRE), (1, self.RUBI, 0)))
        h.fuera()
        self.forma_cesto(h)
        h.traza(self.oro(h, .75), .8)
        h.c.save()
        h.c.translate(32, 38.6)
        h.c.set_source(self._paradas(h))
        glifo(h.c, 8.2, 1.08 * self.glifo_)
        h.c.restore()
        self.aro(h, self.BOCA[1], self.BOCA[2], self.BOCA[3], 2.5)
        self.aro(h, self.FONDO[1] - 2.8, self.FONDO[2] + .4, self.FONDO[3], 1.9)

    def aro(self, h, y, r, ry, g):
        a, b, o = self.FILO[0], self.FILO[1], self.metal[2]
        for dy, p, q in ((.5, h.color(o, .95), g + .8), (0, h.lineal(32 - r, 0, 32 + r, 0, (0, m_mezcla(b, "#3a2608", .45)), (.24, "#fff6da"), (.42, a), (.62, b), (.86, self.FILO[2]), (1, m_mezcla(b, "#3a2608", .55))), g)):
            self.elipse(h, 32, y + dy, r, ry, 180, 0, alreves=True)
            h.c.set_line_width(q)
            h.c.set_line_cap(cairo.LINE_CAP_ROUND)
            h.c.set_source(p)
            h.c.stroke()


class MercuryClaro(Mercury):
    """El mismo cartapacio, de pergamino, con oro viejo."""
    id, nombre, color = "mercuryclaro", "MercuryClaro", "#f5eddb"
    metal = ("#a9802f", "#7f5c13", "#fffdf6")
    hereda = "breeze,breeze-dark,hicolor"
    ORO, FILO = "#7a5810", ("#c79f4d", "#9a7324", "#7a5810")
    HOJAS = ("#e6dcc4", "#fffefb")
    TINTA, BRILLO, LUMBRE, GRANO = "#7a6238", .62, .10, .17
    glifo_, canto_ = 1.12, (1.35, .45)
    OSCURECE, ACLARA = ("#fbf3e0", .50), ("#1a1206", .10)

    def herraje(self, h, dibujo, chico):
        """El dibujo, hundido en el pergamino: la luz le queda abajo."""
        for dy, p in ((.75, h.color("#fffdf6", .95)), (0, None)):
            h.c.save()
            h.c.translate(32, 38.2 + dy)
            h.c.scale(1.02, 1.02)
            h.c.set_source(p or self._paradas(h))
            dibujo(Fino(h.c, .80 * self.glifo_))
            h.c.restore()

    def sola(self, h, chico):
        for dy, p in ((.75, h.color("#fffdf6", .95)), (0, h.lineal(0, 27, 0, 49, (0, self.metal[0]), (1, self.metal[1])))):
            h.c.save()
            h.c.translate(32, 38.6 + dy)
            h.c.set_source(p)
            glifo(h.c, 10.2, 1.28 * self.glifo_)
            h.c.restore()

    def interior(self, h):
        self.elipse(h, *self.BOCA)
        h.llena(h.lineal(0, 12, 0, 23, (0, "#6e5a37"), (1, "#c3b18b")))

    def volumen(self, h):
        h.llena(h.lineal(12, 0, 52, 0, (0, "#6b4f1e", .46), (.10, "#6b4f1e", .16), (.28, BLANCO, .60), (.45, BLANCO, .12), (.75, "#6b4f1e", .16), (1, "#6b4f1e", .50)))


TEMAS = {"lino": Lino, "metal": Metal, "papel": Papel, "cristal": Cristal, "consola": Consola, "cosmico": Cosmico, "mercury": Mercury, "mercuryclaro": MercuryClaro}

if __name__ == "__main__":
    TEMAS[sys.argv[1]]().todo(sys.argv[2])
