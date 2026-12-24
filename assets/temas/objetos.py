#!/usr/bin/env python3
"""Los objetos de los widgets, hechos con los materiales de cada tema: el metrónomo, el vinilo y su
etiqueta, el botón de grabar, la ventana al cielo y la carátula de los medidores.

  python3 objetos.py TEMA CARPETA
"""

import math
import sys
from pathlib import Path

import cairocffi as cairo
import cv2
import materiales as m
import numpy as np

BLANCO, NEGRO = "#ffffff", "#000000"


class Lienzo:
    """Una hoja transparente de w × h puntos, dibujada a `e` pixeles por punto."""

    def __init__(self, w, h, e):
        self.w, self.h, self.e = w, h, e
        self.s = cairo.ImageSurface(cairo.FORMAT_ARGB32, round(w * e), round(h * e))
        self.c = cairo.Context(self.s)
        self.c.scale(e, e)

    # Pinturas
    @staticmethod
    def color(c, op=1.0):
        return cairo.SolidPattern(*[float(v) for v in m.rgb(c)], op)

    @staticmethod
    def _paradas(p, paradas):
        for x, c, *op in paradas:
            p.add_color_stop_rgba(x, *[float(v) for v in m.rgb(c)], op[0] if op else 1.0)
        return p

    def lineal(self, x0, y0, x1, y1, *paradas):
        return self._paradas(cairo.LinearGradient(x0, y0, x1, y1), paradas)

    def radial(self, x, y, r, *paradas, fx=None, fy=None):
        return self._paradas(cairo.RadialGradient(x if fx is None else fx, y if fy is None else fy, 0, x, y, r), paradas)

    def textura(self, a, x=0, y=0, densidad=1.0, giro=0):
        """Un mosaico (alto × ancho × 3, de 0 a 1) como pintura: `densidad` puntos de textura por punto."""
        q = m.ocho(a)
        q = np.dstack([q[..., ::-1], np.full(q.shape[:2], 255, np.uint8)])
        s = cairo.ImageSurface.create_for_data(bytearray(q.tobytes()), cairo.FORMAT_ARGB32, q.shape[1], q.shape[0])
        p = cairo.SurfacePattern(s)
        p.set_extend(cairo.EXTEND_REPEAT)
        p.set_filter(cairo.FILTER_BEST)
        t = cairo.Matrix()
        t.scale(densidad, densidad)
        t.rotate(giro)
        t.translate(-x, -y)
        p.set_matrix(t)
        return p

    # Formas
    def poligono(self, *puntos, r=0):
        """Un polígono, con las esquinas redondeadas a radio r."""
        c, n = self.c, len(puntos)
        c.new_path()
        for i in range(n):
            a, b, d = puntos[i - 1], puntos[i], puntos[(i + 1) % n]
            if not r:
                c.line_to(*b)
                continue
            def hacia(p, q, k):
                largo = math.hypot(q[0] - p[0], q[1] - p[1])
                k = min(k, largo / 2)
                return p[0] + (q[0] - p[0]) * k / largo, p[1] + (q[1] - p[1]) * k / largo
            e, s = hacia(b, a, r), hacia(b, d, r)
            c.line_to(*e)
            c.curve_to(*[e[j] + (b[j] - e[j]) * .55 for j in (0, 1)], *[s[j] + (b[j] - s[j]) * .55 for j in (0, 1)], *s)
        c.close_path()

    def caja(self, x, y, w, h, r=0):
        c, r = self.c, min(r, w / 2, h / 2)
        c.new_path()
        if not r:
            c.rectangle(x, y, w, h)
            return
        for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
            c.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
        c.close_path()

    def circulo(self, x, y, r):
        self.c.new_path()
        self.c.arc(x, y, r, 0, 2 * math.pi)

    def llena(self, pintura, guarda=False):
        self.c.set_source(pintura if not isinstance(pintura, str) else self.color(pintura))
        self.c.fill_preserve() if guarda else self.c.fill()

    def traza(self, pintura, g=1.0, guarda=False):
        self.c.set_line_width(g)
        self.c.set_line_cap(cairo.LINE_CAP_ROUND)
        self.c.set_source(pintura if not isinstance(pintura, str) else self.color(pintura))
        self.c.stroke_preserve() if guarda else self.c.stroke()

    def linea(self, x0, y0, x1, y1, pintura, g=1.0):
        self.c.new_path()
        self.c.move_to(x0, y0)
        self.c.line_to(x1, y1)
        self.traza(pintura, g)

    def dentro(self):
        """Recorta con el camino actual; se deshace con fuera()."""
        self.c.save()
        self.c.clip()

    def fuera(self):
        self.c.restore()

    # Pixeles
    def arreglo(self):
        self.s.flush()
        a = np.frombuffer(self.s.get_data(), np.uint8).reshape(self.s.get_height(), self.s.get_width(), 4).astype(np.float32) / 255
        al = a[..., 3:]
        return np.dstack([np.where(al > 0, a[..., :3][..., ::-1] / np.maximum(al, 1e-6), 0), al])

    def pega(self, a, x=0, y=0, w=None, h=None):
        """Encima, una imagen de numpy (alto × ancho × 4, de 0 a 1)."""
        al = a[..., 3:]
        q = np.clip(np.dstack([(a[..., :3] * al)[..., ::-1], al]) * 255 + .5, 0, 255).astype(np.uint8)
        s = cairo.ImageSurface.create_for_data(bytearray(q.tobytes()), cairo.FORMAT_ARGB32, q.shape[1], q.shape[0])
        self.c.save()
        self.c.translate(x, y)
        self.c.scale((w or self.w) / q.shape[1], (h or self.h) / q.shape[0])
        self.c.set_source_surface(s)
        self.c.get_source().set_filter(cairo.FILTER_BEST)
        self.c.paint()
        self.c.restore()

    def sombra(self, dibuja, borroso, op=0.5, dx=0, dy=0, color=NEGRO):
        """La sombra de lo que dibuje esa función (en negro), desenfocada, debajo de lo que venga."""
        t = Lienzo(self.w, self.h, self.e)
        dibuja(t)
        a = cv2.GaussianBlur(t.arreglo()[..., 3], (0, 0), borroso * self.e) * op
        q = np.dstack([np.broadcast_to(m.rgb(color), (*a.shape, 3)), a])
        self.pega(q, dx, dy)

    def guarda(self, ruta):
        a = m.ocho(self.arreglo())
        cv2.imwrite(str(ruta), a[..., [2, 1, 0, 3]], [cv2.IMWRITE_PNG_COMPRESSION, 9])


def torneado(e, d, r0, r1, claro, oscuro, vueltas=2, fase=0.6, raya=0.05):
    """Un anillo de metal torneado: refleja en forma de abanico. `d`: diámetro del dibujo, en puntos."""
    n = round(d * e)
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + .5) / e - d / 2
    r, a = np.hypot(x, y), np.arctan2(y, x)
    luz = .5 + .30 * np.cos(vueltas * a + fase) + .20 * np.cos((vueltas + 1) * a - 1.9 + fase)
    perfil = np.clip(np.sin(np.pi * np.clip((r - r0) / max(r1 - r0, 1e-6), 0, 1)), 0, 1) ** .7                   # un poco abombado
    luz = np.clip(luz * .85 + .30 * perfil - .10 + raya * np.sin(r * 9.0), 0, 1)[..., None]
    c = m.rgb(oscuro) * (1 - luz) + m.rgb(claro) * luz
    alfa = np.clip((r1 - r) * e + .5, 0, 1) * np.clip((r - r0) * e + .5, 0, 1)
    return np.dstack([np.clip(c, 0, 1), alfa])


class Objetos:
    """Los de un tema. Cada uno devuelve su lienzo; `e` es 1 o 2 (pantallas de mucha resolución)."""
    tabla = ("#8a4a26", "#2e1308")          # la caja del metrónomo
    metal = ("#f3dfae", "#a07a3e", "#4a3112")
    placa = ("#f6eed8", "#dccfae")          # su escala
    tinta = "#2a1a10"
    tinta_caratula = "#2a1a10"              # la de los medidores
    disco = ("#12100f", "#2c2622")          # el vinilo y su reflejo
    etiqueta = ("#ecd9ae", "#c49a5a", "#5a3412")
    grabar_ = ("#ff9c8a", "#d8402f", "#6e120c")
    noche = ("#070a18", "#1a2140")
    caratula = ("#f7f0da", "#e2d5b0")
    rojo = "#c8321f"

    def caja_metronomo(self):
        """La textura de su caja."""
        return m.tabla(*self.tabla, m.madera(512, 5, 9, 512, onda=.7))

    def metronomo(self, e):
        h = Lienzo(100, 150, e)
        cuerpo = ((38, 7), (62, 7), (88, 136), (12, 136))
        def silueta(t):
            t.poligono(*cuerpo, r=2)
            t.llena(NEGRO)
            t.caja(7, 133, 86, 11, 3)
            t.llena(NEGRO)
        h.sombra(silueta, 3.2, .55, 0, 3)
        for x in (18, 82):                      # patas de latón
            h.c.save()
            h.c.translate(x, 144.2)
            h.c.scale(1, .62)
            h.circulo(0, 0, 4.6)
            h.c.restore()
            h.llena(h.radial(x - 1.4, 143, 6, (0, self.metal[0]), (.6, self.metal[1]), (1, self.metal[2])))
        veta = self.caja_metronomo()
        h.poligono(*cuerpo, r=2)
        h.llena(h.textura(veta, 0, 0, 2.2, math.pi / 2), True)
        h.llena(h.lineal(10, 0, 90, 0, (0, BLANCO, .20), (.32, BLANCO, .10), (.55, NEGRO, 0), (1, NEGRO, .46)), True)
        h.llena(h.lineal(0, 7, 0, 140, (0, BLANCO, .16), (.3, BLANCO, 0), (1, NEGRO, .30)))
        # Canto: luz a la izquierda y arriba, sombra a la derecha.
        h.linea(38.4, 8, 12.8, 134, h.color("#ffe6c4", .55), .8)
        h.linea(38.5, 7.6, 61.5, 7.6, h.color("#ffe6c4", .65), .9)
        h.linea(61.8, 8, 87.4, 134, h.color(NEGRO, .55), .9)
        # La escala: una placa hundida.
        ventana = ((43, 18), (57, 18), (72, 98), (28, 98))
        h.poligono(*[(x + (1.1 if x > 50 else -1.1), y + (1.4 if y > 50 else -1.1)) for x, y in ventana], r=2.4)
        h.llena(h.lineal(0, 16, 0, 100, (0, NEGRO, .75), (.7, NEGRO, .5), (1, "#ffe6c4", .42)))
        h.poligono(*ventana, r=1.6)
        h.llena(h.lineal(0, 18, 0, 98, (0, self.placa[1]), (.35, self.placa[0]), (1, self.placa[0])))
        h.poligono(*ventana, r=1.6)
        h.dentro()
        for i in range(17):
            y, larga = 25 + i * 4.1, i % 4 == 0
            w = (3.4 + (y - 18) * .16) * (1 if larga else .62)
            for s in (-1, 1):
                x = 50 + s * (2.6 + (y - 18) * .012)
                h.linea(x, y, x + s * w, y, h.color(self.tinta, .85 if larga else .5), .75 if larga else .5)
        h.linea(50, 20, 50, 97, h.color(self.tinta, .22), 3.4)
        h.poligono((43, 18), (57, 18), (60, 36), (40, 36))
        h.llena(h.lineal(0, 18, 0, 27, (0, NEGRO, .42), (1, NEGRO, 0)))
        h.poligono((43, 18), (46, 18), (33, 98), (28, 98))
        h.llena(h.lineal(35, 57, 38.5, 57.8, (0, NEGRO, .30), (1, NEGRO, 0)))
        h.fuera()
        # Base con su moldura.
        h.caja(7, 133, 86, 10.5, 2.6)
        h.llena(h.textura(veta, 0, 0, 2.4), True)
        h.llena(h.lineal(0, 133, 0, 143.5, (0, "#ffe6c4", .42), (.14, "#ffe6c4", .10), (.5, NEGRO, .05), (1, NEGRO, .55)))
        h.caja(10, 130.4, 80, 3.2, 1.5)
        h.llena(h.textura(veta, 0, 30, 2.4), True)
        h.llena(h.lineal(0, 130, 0, 134, (0, "#ffe6c4", .5), (.5, NEGRO, .10), (1, NEGRO, .6)))
        self.emblema(h, 50, 115, 8.4)
        return h

    def emblema(self, h, x, y, r):
        """Un medallón con la galaxia grabada."""
        h.circulo(x, y + .8, r + .6)
        h.llena(h.color(NEGRO, .45))
        h.pega(torneado(h.e, 2 * r + 2, 0, r, self.metal[0], self.metal[1], raya=.03), x - r - 1, y - r - 1, 2 * r + 2, 2 * r + 2)
        h.circulo(x, y, r - .4)
        h.traza(h.color(self.metal[2], .85), .8)
        h.circulo(x, y, r * .78)
        h.traza(h.color(self.metal[2], .35), .5)
        self.espiral(h, x, y, r * .62, h.color(self.metal[2], .9))

    @staticmethod
    def espiral(h, x, y, r, pintura):
        """La galaxia, inclinada, en dos brazos y un núcleo."""
        c = h.c
        c.save()
        c.translate(x, y)
        c.rotate(math.radians(-24))
        c.scale(1, .52)
        for s in (0, math.pi):
            c.new_path()
            for i in range(41):
                t = i / 40
                a, q = s + .5 + t * 3.9, r * (.20 + .80 * t)
                c.line_to(q * math.cos(a), q * math.sin(a))
            c.set_line_width(r * .20)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_source(pintura)
            c.stroke()
        c.arc(0, 0, r * .22, 0, 7)
        c.fill()
        c.restore()

    def vinilo(self, e):
        d, n = 110, round(110 * e)
        y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + .5) / e - d / 2
        r, a = np.hypot(x, y) / (d / 2), np.arctan2(y, x)
        surcos = .5 + .5 * np.sin(r * 2 * np.pi * 27)
        pistas = np.ones_like(r)
        for corte in (.52, .67, .83):           # el silencio entre canciones
            pistas -= np.exp(-((r - corte) / .006) ** 2)
        brillo = (np.abs(np.cos(a + .7)) ** 22 + .55 * np.abs(np.cos(a - .55)) ** 40) * np.clip((r - .37) * 12, 0, 1)
        c = m.rgb(self.disco[0]) * (1 + .55 * surcos * pistas)[..., None] + (m.rgb(self.disco[1]) * 2.1 * brillo[..., None]) * (.55 + .45 * surcos)[..., None]
        al = np.clip((1 - r) * d / 2 * e + .5, 0, 1) * np.clip((r - .345) * d / 2 * e + .5, 0, 1)
        h = Lienzo(d, d, e)
        h.pega(np.dstack([np.clip(c, 0, 1), al]))
        h.circulo(55, 55, 54.4)
        h.traza(h.lineal(20, 10, 90, 100, (0, BLANCO, .34), (.5, BLANCO, .06), (1, BLANCO, .16)), .9)
        h.circulo(55, 55, 19.4)
        h.traza(h.color(NEGRO, .7), 1)
        return h

    def etiqueta_(self, e):
        """El centro del disco cuando no hay portada."""
        h = Lienzo(42, 42, e)
        a, b, t = self.etiqueta
        h.circulo(21, 21, 21)
        h.llena(h.radial(21, 21, 21, (0, a), (.7, a), (1, b)))
        h.circulo(21, 21, 18.6)
        h.traza(h.color(t, .55), .7)
        h.circulo(21, 21, 17.2)
        h.traza(h.color(t, .30), .4)
        self.espiral(h, 21, 12.6, 6.2, h.color(t, .92))
        for y, w in ((29.4, 15), (32, 10)):
            h.linea(21 - w / 2, y, 21 + w / 2, y, h.color(t, .5), .8)
        h.circulo(21, 21, 2)
        h.llena(h.color("#0a0807"))
        h.circulo(21, 21, 2.6)
        h.traza(h.color(t, .5), .6)
        return h

    def grabar(self, e):
        d = 72
        h = Lienzo(d, d, e)
        a, b, c = self.grabar_
        k = d / 2
        h.pega(torneado(e, d, k - 6.2, k - .4, self.metal[0], self.metal[1]))
        h.circulo(k, k, k - .8)
        h.traza(h.color(self.metal[2], .8), .9)
        h.circulo(k, k, k - 6)
        h.llena(h.color("#160504"))
        r = k - 7.4
        h.circulo(k, k, r)
        h.llena(h.radial(k, k, r, (0, a), (.42, b), (.86, c), (1, m_mezcla(c, NEGRO, .35)), fx=k - 5, fy=k - 9))
        h.circulo(k, k, r)
        h.dentro()
        h.c.save()                              # reflejo de abajo
        h.c.translate(k, k + r * .66)
        h.c.scale(1, .42)
        h.circulo(0, 0, r * .62)
        h.c.restore()
        h.llena(h.radial(k, k + r * .66, r * .62, (0, a, .55), (1, a, 0)))
        h.c.save()                              # el brillo de gota
        h.c.translate(k, k - r * .42)
        h.c.scale(1, .62)
        h.circulo(0, 0, r * .70)
        h.c.restore()
        h.llena(h.lineal(0, k - r * .9, 0, k + r * .02, (0, BLANCO, .78), (1, BLANCO, .06)))
        h.fuera()
        return h

    def cielo(self, e):
        """Una ventana redonda al cielo."""
        d, k, n = 130, 65, round(130 * e)
        h = Lienzo(d, d, e)
        y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + .5) / e - k
        r = np.hypot(x, y) / 60
        t = np.clip(r, 0, 1)[..., None] ** 2.2
        c = m.rgb(self.noche[0]) * (1 - t) + m.rgb(self.noche[1]) * t + (np.random.default_rng(8).random((n, n, 1)) - .5) * .02
        h.pega(np.dstack([np.clip(c, 0, 1), np.clip((1 - r) * 60 * e + .5, 0, 1)]))
        for q, op in ((2 / 3, .13), (1 / 3, .10)):
            h.circulo(k, k, 60 * q)
            h.traza(h.color("#e8e6ff", op), .9)
        h.circulo(k, k, 58.5)
        h.traza(h.lineal(30, 10, 100, 120, (0, NEGRO, .8), (.6, NEGRO, .25), (1, NEGRO, .05)), 4.4)
        h.pega(torneado(e, d, 59.4, 64.6, self.metal[0], self.metal[1]))
        for q in range(0, 360, 10):
            a = math.radians(q)
            g = q % 90 == 0
            h.linea(k + 60.6 * math.cos(a), k + 60.6 * math.sin(a), k + (63.4 if g else 62.6) * math.cos(a), k + (63.4 if g else 62.6) * math.sin(a), h.color(self.metal[2], .8), 1.1 if g else .6)
        for q in (59.4, 64.5):
            h.circulo(k, k, q)
            h.traza(h.color(self.metal[2], .75), .7)
        return h

    def esfera(self, e):
        """La carátula de un medidor de aguja, en su marco."""
        w, al = 92, 52
        h = Lienzo(w, al, e)
        h.caja(0, 0, w, al, 7)
        h.llena(h.lineal(0, 0, 0, al, (0, self.metal[0]), (.45, self.metal[1]), (.55, self.metal[1]), (1, self.metal[0])), True)
        h.traza(h.color(self.metal[2], .9), .8)
        h.caja(2.4, 2.4, w - 4.8, al - 4.8, 5)
        h.llena(h.color(self.metal[2]))
        h.caja(3, 3, w - 6, al - 6, 4.6)
        h.dentro()
        h.c.set_source(h.lineal(0, 3, 0, al, (0, self.caratula[0]), (1, self.caratula[1])))
        h.c.paint()
        cx, cy, r, t = w / 2, 58, 43, self.tinta_caratula
        arco = lambda a, b, g, p: (h.c.new_path(), h.c.arc(cx, cy, r, math.radians(-90 + a), math.radians(-90 + b)), h.c.set_line_cap(cairo.LINE_CAP_BUTT), h.c.set_line_width(g), h.c.set_source(p), h.c.stroke())
        arco(-43, 43, .9, h.color(t, .8))
        arco(24, 43, 2.6, h.color(self.rojo))
        for i in range(21):
            a, g = math.radians(-43 + 4.3 * i), i % 5 == 0
            r2 = r - (6 if g else 3.2)
            h.c.set_line_cap(cairo.LINE_CAP_BUTT)
            h.linea(cx + r * math.sin(a), cy - r * math.cos(a), cx + r2 * math.sin(a), cy - r2 * math.cos(a), h.color(self.rojo if i >= 16 else t, .95 if g else .6), .9 if g else .6)
        self.espiral(h, cx, 37, 5, h.color(t, .5))
        h.caja(3, 3, w - 6, al - 6, 4.6)
        h.c.set_line_width(5)
        h.c.set_source(h.lineal(0, 3, 0, 24, (0, NEGRO, .30), (1, NEGRO, .04)))
        h.c.stroke()
        h.fuera()
        return h

    def todo(self, carpeta):
        carpeta = Path(carpeta)
        carpeta.mkdir(parents=True, exist_ok=True)
        for nombre in ("metronomo", "vinilo", "etiqueta", "grabar", "cielo", "esfera"):
            for e, fin in ((1, ""), (2, "@2x")):
                (self.etiqueta_ if nombre == "etiqueta" else getattr(self, nombre))(e).guarda(carpeta / f"{nombre}{fin}.png")


def m_mezcla(a, b, t):
    q = m.rgb(a) * (1 - t) + m.rgb(b) * t
    return "#" + "".join(f"{round(float(v) * 255):02x}" for v in q)


class Lino(Objetos):
    """Caoba, latón y laca roja."""


class Metal(Objetos):
    """Anodizado negro, aluminio y plástico naranja."""
    metal = ("#f7f9fa", "#9aa1a9", "#30353b")
    placa = ("#f6f6f2", "#d6d9d8")
    tinta = tinta_caratula = "#14181d"
    disco = ("#101113", "#2b2e33")
    etiqueta = ("#ff9a3c", "#e0640c", "#2a1200")
    grabar_ = ("#ffb8a4", "#ea3d22", "#7d1206")
    noche = ("#0a0e13", "#1b2632")
    caratula = ("#f8f6ee", "#e4e1d4")
    rojo = "#e0480f"

    def caja_metronomo(self):
        return m.tinte(m.rgb("#34393f"), m.cepillado(512, 6, 150), .75)


class Papel(Objetos):
    """Nogal, latón, papel y lacre."""
    tabla = ("#8f5c36", "#2f170a")
    metal = ("#f6e2ac", "#b1853a", "#4d3510")
    placa = ("#fbf4e0", "#e6d6b0")
    tinta = tinta_caratula = "#2a1d12"
    disco = ("#141110", "#2e2722")
    etiqueta = ("#f8efd8", "#dcc596", "#8c1c12")
    noche = ("#0f1f45", "#2b4680")          # una carta celeste, impresa en azul
    caratula = ("#fdf8e8", "#ecdfbf")
    rojo = "#b3261c"

    def grabar(self, e):
        """Un sello de lacre con la galaxia, recién puesto."""
        d = 72
        h = Lienzo(d, d, e)
        k = d / 2
        azar = np.random.default_rng(12)
        fases = azar.uniform(0, 2 * math.pi, 3)

        def gota(t, q, dx=0, dy=0):
            """El contorno: redondo, con los labios que hace la cera al aplastarse."""
            t.c.new_path()
            for i in range(121):
                a = 2 * math.pi * i / 120
                r = q * (1 + .030 * math.sin(3 * a + fases[0]) + .026 * math.sin(5 * a + fases[1]) + .012 * math.sin(8 * a + fases[2]))
                t.c.line_to(k + dx + r * math.cos(a), k + dy + r * math.sin(a))
            t.c.close_path()
        h.sombra(lambda t: (gota(t, k - 5), t.llena(NEGRO)), 1.9, .55, .6, 2.4)
        # El cuerpo, con relieve de verdad: la altura de la cera y la luz que le pega.
        n = round(d * e)
        y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + .5) / e - k
        r, a = np.hypot(x, y), np.arctan2(y, x)
        orilla = (k - 4.6) * (1 + .030 * np.sin(3 * a + fases[0]) + .026 * np.sin(5 * a + fases[1]) + .012 * np.sin(8 * a + fases[2]))
        hundido = 21.4
        alto = 4.4 * np.sqrt(np.clip(1 - np.clip((r - (orilla + hundido) / 2) / ((orilla - hundido) / 2 + 1.2), -1, 1) ** 2, 0, 1)) + .5 * (m.ruido(n, 22 * e, 9, 2) - .5)
        sello = Lienzo(d, d, e)                 # lo que dejó el anillo: la galaxia y dos aros
        self.espiral(sello, k, k, 14.6, sello.color(NEGRO))
        for q, g in ((19.4, 1.3), (17.2, .6)):
            sello.circulo(k, k, q)
            sello.traza(sello.color(NEGRO), g)
        alto = alto + 1.5 * cv2.GaussianBlur(sello.arreglo()[..., 3], (0, 0), .55 * e)
        gx, gy = np.gradient(cv2.GaussianBlur(alto, (0, 0), .5 * e), axis=1) * e, np.gradient(cv2.GaussianBlur(alto, (0, 0), .5 * e), axis=0) * e
        z = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1)
        nx, ny = -gx * z, -gy * z
        difusa = np.clip(-.52 * nx - .62 * ny + .58 * z, 0, 1)
        brillo = np.clip(-.40 * nx - .52 * ny + .755 * z, 0, 1) ** 26
        c = m.rgb("#5c0e08") * (1 - difusa[..., None]) + m.rgb("#e2473a") * difusa[..., None] * 1.12 + .42 * brillo[..., None]
        h.pega(np.dstack([np.clip(c, 0, 1), np.clip((orilla - r) * e + .5, 0, 1)]))
        gota(h, k - 5)
        h.traza(h.color("#3d0703", .55), .7)
        return h


class Cristal(Objetos):
    """Cristal azul, cromo y un disco de acrílico."""
    metal = ("#ffffff", "#9fc3de", "#1c4568")
    placa = ("#ffffff", "#cfe6f7")
    tinta = tinta_caratula = "#0a2540"
    disco = ("#0d5f9f", "#2f8fcc")
    etiqueta = ("#f6fcff", "#b9dff6", "#0b4a80")
    grabar_ = ("#ffb8b4", "#e3202e", "#6b0412")
    noche = ("#03152e", "#0f5a96")
    caratula = ("#ffffff", "#dbeaf6")
    rojo = "#d11f2d"

    def caja_metronomo(self):
        """Vidrio macizo: hondo al centro, con vetas de luz que lo atraviesan."""
        n = 512
        y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
        nube = m.ruido(n, 170, 41, 3)
        vetas = np.clip(m.ruido(n, 260, 44, 1, celda_y=26) - .62, 0, 1) * 1.7
        c = m.rgb("#0c5fa6") * (.70 + .75 * nube[..., None]) + m.rgb("#8fe6ff") * (.26 * vetas[..., None] + .10)
        return np.clip(c, 0, 1)


class Consola(Objetos):
    """Vidrio negro y luz verde."""
    metal = ("#d9ff9a", "#5c8f1a", "#0e1c06")
    placa = ("#12240c", "#070f05")
    tinta = tinta_caratula = "#c9f56a"
    disco = ("#0b120a", "#3c5a1e")
    etiqueta = ("#1c3410", "#0c1808", "#c6f56a")
    grabar_ = ("#ffc2cc", "#f43f5e", "#5a0a1c")
    noche = ("#020602", "#12330f")
    caratula = ("#10200b", "#060d04")
    rojo = "#fb7185"

    def caja_metronomo(self):
        """Vidrio negro con el panal de la casa."""
        from consola import panal
        n = 512
        q = panal(n, 46)[..., None]
        c = m.rgb("#14270d") * (.75 + .5 * m.ruido(n, 180, 9, 3)[..., None])
        return np.clip(c * (1 - .5 * q) + m.rgb("#86c923") * .5 * q, 0, 1)

    def metronomo(self, e):
        """El de siempre, con sus aristas encendidas."""
        h = super().metronomo(e)
        for g, op in ((4.4, .14), (2.4, .28), (1.1, 1)):
            for puntos in (((38, 7), (62, 7), (87.4, 133), (12.6, 133)), ((43, 18), (57, 18), (72, 98), (28, 98))):
                h.poligono(*puntos, r=2)
                h.traza(h.color("#a3e635", op), g)
            h.caja(7.6, 133.4, 84.8, 9.6, 2.6)
            h.traza(h.color("#a3e635", op), g)
        return h


class Cosmico(Objetos):
    """Laca violeta con polvo de estrellas, cromo y vidrio."""
    metal = ("#d8d2f5", "#6e65a4", "#221c46")
    tinta_caratula = "#2a1d3a"
    placa = ("#1b1740", "#0c0a22")
    tinta = "#d9d4ff"
    disco = ("#100e26", "#2b2557")
    etiqueta = ("#7a5fe0", "#35247c", "#eeeaff")
    grabar_ = ("#ffd3ea", "#f05fae", "#8c1149")
    noche = ("#070718", "#1a163c")
    caratula = ("#f6f0dc", "#e2d8b8")
    rojo = "#e11d48"

    def caja_metronomo(self):
        n = 512
        polvo = np.clip(m.ruido(n, 1.7, 31) - .89, 0, 1) * 9
        nube = m.ruido(n, 150, 32, 3)
        c = m.rgb("#3b2c92") * (.80 + .45 * nube[..., None]) + m.rgb("#8a6cf0") * (.10 * nube[..., None])
        return np.clip(c + polvo[..., None] * np.array([.55, .52, .75], np.float32), 0, 1)


def glifo(c, r, g=None):
    """El signo de Mercurio, con su centro en (0, 0): los cuernos, el disco y la cruz. Mide 2 r de alto."""
    k = r / 10
    c.set_line_width(g or 1.9 * k)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.save()
    c.scale(k, k)
    c.new_path()
    c.arc(0, -8.9, 4.2, math.radians(12), math.radians(168))
    c.new_sub_path()
    c.arc(0, -.6, 4.1, 0, 2 * math.pi)
    c.new_sub_path()
    c.move_to(0, 3.5)
    c.line_to(0, 9.4)
    c.move_to(-3.4, 6.5)
    c.line_to(3.4, 6.5)
    c.restore()
    c.stroke()


class Mercury(Objetos):
    """Laca de tinta con filo de oro, y las piezas del sigilo de Alchemia Arcana."""
    metal = ("#f7e6b8", "#a87a30", "#3f2b0b")
    ORO = "#d9b46a"
    placa = ("#191a1f", "#0e0f12")
    tinta = "#ecd59b"
    tinta_caratula = "#1d1710"
    disco = ("#0e0e11", "#2d2a28")
    etiqueta = ("#a3231b", "#6b110c", "#f0dca6")
    noche = ("#0a0b0d", "#1a1d2a")
    caratula = ("#f3ecdc", "#dccfb3")
    rojo = "#c9281f"
    laca, canto = ("#26272e", "#16171b"), .92

    def caja_metronomo(self):
        """Laca: el grano fino de la tinta, y una luz que se junta como en un charco."""
        n = 512
        nube, grano = m.ruido(n, 190, 51, 3)[..., None], m.ruido(n, 1.6, 52)[..., None] - .5
        return np.clip(m.rgb(self.laca[1]) * (1 - nube) + m.rgb(self.laca[0]) * nube + grano * .030, 0, 1)

    def sigilo(self, h, cual, x, y, r):
        """Una pieza del sigilo, tal cual, de radio r."""
        a = cv2.cvtColor(cv2.imread(str(Path(__file__).parent / f"sigilo/{cual}.webp"), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA).astype(np.float32) / 255
        a[..., :3] *= a[..., 3:]
        n = max(4, round(2 * r * h.e))
        a = cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA)
        a[..., :3] /= np.maximum(a[..., 3:], 1e-4)
        h.pega(np.clip(a, 0, 1), x - r, y - r, 2 * r, 2 * r)

    def metronomo(self, e):
        """El de siempre, con las aristas doradas."""
        h = super().metronomo(e)
        oro = h.lineal(20, 0, 80, 140, (0, self.metal[0]), (.35, self.ORO), (.7, self.metal[1]), (1, self.ORO))
        for puntos, r in ((((38.6, 7.6), (61.4, 7.6), (86.6, 130.2), (13.4, 130.2)), 1.6), (((43, 18), (57, 18), (72, 98), (28, 98)), 1.6)):
            h.poligono(*puntos, r=r)
            h.traza(oro, .85)
        h.caja(7.5, 133.5, 85, 9.6, 2.3)
        h.traza(oro, .85)
        return h

    def emblema(self, h, x, y, r):
        """El sigilo, colgado en su caja."""
        r = r * 1.32
        h.circulo(x, y - 1, r * .95)
        h.llena(h.radial(x, y - 1, r * .95, (0, "#0b0c0e" if self.canto > .5 else "#fffdf6", .85), (.8, "#0b0c0e" if self.canto > .5 else "#fffdf6", .6), (1, "#0b0c0e" if self.canto > .5 else "#fffdf6", 0)))
        self.sigilo(h, "frente", x, y - 1, r)

    @staticmethod
    def espiral(h, x, y, r, pintura):
        """Donde los demás llevan la galaxia, este lleva el signo de Mercurio."""
        h.c.save()
        h.c.translate(x, y)
        h.c.set_source(pintura)
        glifo(h.c, r)
        h.c.restore()

    def grabar(self, e):
        """La piedra filosofal, en su engaste."""
        h = Lienzo(72, 72, e)
        h.sombra(lambda t: (t.circulo(36, 36, 33), t.llena(NEGRO)), 1.6, .5, 0, 1.8)
        self.sigilo(h, "piedra", 36, 35.4, 34.6)
        return h


class MercuryClaro(Mercury):
    """Marfil y oro viejo."""
    metal = ("#f7e6b8", "#a87a30", "#4a330d")
    ORO = "#b18a3c"
    placa = ("#fffdf8", "#efe6d2")
    tinta = "#5f430a"
    etiqueta = ("#b8271f", "#7c1610", "#fbeecb")
    noche = ("#10131c", "#2c3450")
    caratula = ("#fffdf6", "#eee4cd")
    laca, canto = ("#fbf6ea", "#e6dbc3"), .4

    def metronomo(self, e):
        """El marfil hace sombras de miel, no grises."""
        h = super().metronomo(e)
        a = h.arreglo()
        luz = a[..., :3].mean(-1, keepdims=True)
        a[..., :3] = np.clip(a[..., :3] * (1 - np.clip(1 - luz, 0, 1) * np.array([-.10, .08, .34], np.float32)), 0, 1)
        tibio = Lienzo(h.w, h.h, h.e)
        tibio.pega(a)
        return tibio


TEMAS = {"lino": Lino, "metal": Metal, "papel": Papel, "cristal": Cristal, "consola": Consola, "cosmico": Cosmico, "mercury": Mercury, "mercuryclaro": MercuryClaro}

if __name__ == "__main__":
    TEMAS[sys.argv[1]]().todo(sys.argv[2])
