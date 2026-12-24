"""Andromeda Linux — cómo se arma un SVG de tema: marcos de nueve piezas, costuras, sombras e imágenes.

Plasma (KSvg), los marcos de ventana (Aurorae) y las apps (Kvantum) leen SVG donde cada pieza va por
su nombre: «top», «topleft», «button-normal-center»… Aquí se describe un marco una sola vez, por
capas, y se corta en sus nueve piezas con medidas exactas.

    h = Hoja()
    h.marco("button-normal", capas, ancho=60, alto=30, margen=6, centro="")
    h.guarda("widgets/button.svgz")

Una capa es un rectángulo redondeado: Capa(orilla, radio, pintura). La pintura es un color
(«#rrggbb» o («#rrggbb», opacidad)) o un degradado de arriba a abajo: [(0, color), (0.5, color)…],
donde la posición es una fracción del alto, o pixeles si va como «12px» («-3px» cuenta desde abajo).
"""

import base64
import gzip
import math
from dataclasses import dataclass, field, replace
from pathlib import Path

import cv2
import numpy as np

LADOS = ("top", "bottom", "left", "right", "topleft", "topright", "bottomleft", "bottomright")


def n(v):
    """Un número corto: 12.50 → 12.5."""
    return f"{v:.3f}".rstrip("0").rstrip(".") if v % 1 else str(int(v))


def cuatro(v):
    """Margen → (izquierda, arriba, derecha, abajo)."""
    return tuple(v) if isinstance(v, (tuple, list)) else (v,) * 4


@dataclass
class Capa:
    orilla: object = 0                 # cuánto se mete desde cada lado
    radio: object = 0                  # de sus esquinas; o (arriba izq, arriba der, abajo der, abajo izq)
    pintura: object = "#000000"
    ancla: str = ""                    # «abajo»: solo se ve en las piezas de abajo, etcétera
    grueso: float = 0                  # si no es 0, solo se pinta un aro de ese grueso
    hasta: float = 0                   # si no es 0, ahí termina hacia abajo (la luz de un título)

    def esquinas(self):
        r = self.radio
        return tuple(r) if isinstance(r, (tuple, list)) else (r,) * 4


@dataclass
class Costura:
    """Puntadas que corren por dentro del borde, a `orilla` pixeles (o izquierda, arriba, derecha, abajo),
    como cosidas a mano."""
    orilla: object = 5
    radio: float = 8
    hilo: str = "#d8bf98"
    opacidad: float = 0.92
    puntada: float = 6.5
    hueco: float = 4.5
    grueso: float = 1.7
    lados: tuple = ("top", "bottom", "left", "right")

    @property
    def paso(self):
        return self.puntada + self.hueco


@dataclass
class Hoja:
    piezas: list = field(default_factory=list)
    defs: list = field(default_factory=list)
    y: float = 0
    ancho: float = 0
    _hechos: dict = field(default_factory=dict)

    # ── Lo básico ───────────────────────────────────────────────────────────
    def _def(self, clave, texto):
        """Una definición (degradado), una sola vez aunque se use en muchos lados."""
        if clave not in self._hechos:
            self._hechos[clave] = f"d{len(self._hechos)}"
            self.defs.append(texto.replace("ID", self._hechos[clave]))
        return f"url(#{self._hechos[clave]})"

    def lugar(self, w, h, aire=4):
        """Un sitio libre en la hoja para dibujar algo de w × h."""
        y = self.y
        self.y += math.ceil(h) + aire
        self.ancho = max(self.ancho, w)
        return 0, y

    def pieza(self, nombre, x, y, w, h, dibujo=""):
        """Una pieza con nombre y medidas exactas (el rectángulo invisible fija su tamaño)."""
        self.piezas.append(f'<g id="{nombre}"><rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" fill="#000" fill-opacity="0"/>{dibujo}</g>')

    def suelta(self, nombre, w, h, dibujo):
        """Una pieza que no es marco: `dibujo` se escribe con su esquina en (0, 0)."""
        x, y = self.lugar(w, h)
        self.pieza(nombre, x, y, w, h, f'<g transform="translate({n(x)} {n(y)})">{dibujo}</g>')

    def pista(self, nombre, w=1, h=1):
        """Una pista para el dibujante («hint-…»): lo que cuenta es su tamaño."""
        x, y = self.lugar(w, h, 1)
        self.piezas.append(f'<rect id="{nombre}" x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" fill="#f0f" fill-opacity="0"/>')

    def margenes(self, prefijo, izq, arriba, der, abajo, tipo="margin"):
        p = f"{prefijo}-" if prefijo else ""
        self.pista(f"{p}hint-left-{tipo}", izq, 1)
        self.pista(f"{p}hint-top-{tipo}", 1, arriba)
        self.pista(f"{p}hint-right-{tipo}", der, 1)
        self.pista(f"{p}hint-bottom-{tipo}", 1, abajo)

    # ── Pinturas ────────────────────────────────────────────────────────────
    def pinta(self, pintura, y0, alto, ancho=0):
        """Los atributos de relleno de una pintura, para un marco que empieza en y0. Un diccionario
        {"dir": "x", "p": […]} es un degradado de izquierda a derecha."""
        eje = "y"
        if isinstance(pintura, dict):
            eje, pintura, alto = pintura["dir"], pintura["p"], ancho
        if isinstance(pintura, str):
            return f'fill="{pintura}"'
        if isinstance(pintura, tuple) and isinstance(pintura[0], str):
            return f'fill="{pintura[0]}" fill-opacity="{n(pintura[1])}"'
        paradas = []
        for donde, color, *op in pintura:
            if isinstance(donde, str):
                px = float(donde[:-2])
                donde = (px if px >= 0 and not donde.startswith("-") else alto + px) / alto
            if isinstance(color, tuple):
                color, op = color[0], [color[1]]
            paradas.append(f'<stop offset="{n(donde)}" stop-color="{color}"' + (f' stop-opacity="{n(op[0])}"' if op else "") + "/>")
        clave = (eje, n(y0), n(alto), tuple(paradas))
        linea = f'x1="0" y1="{n(y0)}" x2="0" y2="{n(y0 + alto)}"' if eje == "y" else f'x1="0" y1="0" x2="{n(alto)}" y2="0"'
        return 'fill="' + self._def(clave, f'<linearGradient id="ID" gradientUnits="userSpaceOnUse" {linea}>{"".join(paradas)}</linearGradient>') + '"'

    # ── El marco de nueve piezas ────────────────────────────────────────────
    def marco(self, nombre, capas, ancho=None, alto=None, margen=8, centro="center", sep="-", costura=None, mosaico=None,
              solo=None, extra=None):
        """Corta un marco en sus nueve piezas. `centro` es el nombre de la de en medio («» en Kvantum:
        usa el nombre a secas). `mosaico`: imagen que se repite en el centro. `extra(lado, x, y, w, h)`
        devuelve dibujo de más para una pieza."""
        ml, mt, mr, mb = cuatro(margen)
        if costura:
            # Los lados se repiten: su largo son puntadas completas.
            ancho = ml + mr + costura.paso * 4
            alto = mt + mb + costura.paso * 4
        ancho = ancho or ml + mr + 24
        alto = alto or mt + mb + 24
        x0, y0 = self.lugar(ancho, alto)
        cw, ch = ancho - ml - mr, alto - mt - mb
        cajas = {"topleft": (0, 0, ml, mt), "top": (ml, 0, cw, mt), "topright": (ml + cw, 0, mr, mt),
                 "left": (0, mt, ml, ch), "right": (ml + cw, mt, mr, ch),
                 "bottomleft": (0, mt + ch, ml, mb), "bottom": (ml, mt + ch, cw, mb), "bottomright": (ml + cw, mt + ch, mr, mb)}
        if centro is not None:
            cajas[centro or ""] = (ml, mt, cw, ch)
        capas = [self._ajusta(nombre, c, (ml, mt, mr, mb)) for c in capas]
        for lado, (x, y, w, h) in cajas.items():
            if w <= 0 or h <= 0 or (solo and lado not in solo):
                continue
            es_centro = lado == (centro or "")
            trazos = []
            for c in capas:
                if c.ancla == "abajo" and not lado.startswith("bottom") or c.ancla == "arriba" and not lado.startswith("top") or c.ancla == "orilla" and es_centro \
                        or c.ancla == "centro" and not es_centro:
                    continue
                d = self._corte(c, lado if not es_centro else "center", x, y, w, h, ancho, alto)
                regla = ""
                if d and c.grueso:
                    por_dentro = Capa(tuple(v + c.grueso for v in cuatro(c.orilla)), tuple(max(r - c.grueso, 0) for r in c.esquinas()), hasta=c.hasta)
                    d += self._corte(por_dentro, lado if not es_centro else "center", x, y, w, h, ancho, alto)
                    regla = 'fill-rule="evenodd" '
                if d:
                    trazos.append(f'<path {regla}d="{d}" transform="translate({n(x0)} {n(y0)})" {self.pinta(c.pintura, 0, alto, ancho)}/>')
            if es_centro and mosaico:
                trazos.append(self.imagen(mosaico, x0 + x, y0 + y, w, h))
            if costura and not es_centro:
                trazos.append(self._cose(costura, lado, x0, y0, x, y, w, h, ancho, alto))
            if extra:
                trazos.append(extra(lado if not es_centro else "center", x0 + x, y0 + y, w, h) or "")
            self.pieza(f"{nombre}{sep}{lado}" if nombre and lado else nombre or lado, x0 + x, y0 + y, w, h, "".join(trazos))

    @staticmethod
    def _corte(c, lado, x, y, w, h, W, H):
        """La parte de una capa que cae en esa pieza, como camino."""
        l, t, r, b = cuatro(c.orilla)
        X0, Y0, X1, Y1 = l, t, W - r, c.hasta or H - b
        tl, tr, br, bl = c.esquinas()
        a0, b0, a1, b1 = max(x, X0), max(y, Y0), min(x + w, X1), min(y + h, Y1)
        if a1 - a0 <= 1e-6 or b1 - b0 <= 1e-6:
            return ""
        if lado == "topleft" and tl:
            return f"M{n(X0)} {n(b1)}V{n(Y0 + tl)}A{n(tl)} {n(tl)} 0 0 1 {n(X0 + tl)} {n(Y0)}H{n(a1)}V{n(b1)}Z"
        if lado == "topright" and tr:
            return f"M{n(a0)} {n(Y0)}H{n(X1 - tr)}A{n(tr)} {n(tr)} 0 0 1 {n(X1)} {n(Y0 + tr)}V{n(b1)}H{n(a0)}Z"
        if lado == "bottomright" and br:
            return f"M{n(X1)} {n(b0)}V{n(Y1 - br)}A{n(br)} {n(br)} 0 0 1 {n(X1 - br)} {n(Y1)}H{n(a0)}V{n(b0)}Z"
        if lado == "bottomleft" and bl:
            return f"M{n(a1)} {n(Y1)}H{n(X0 + bl)}A{n(bl)} {n(bl)} 0 0 1 {n(X0)} {n(Y1 - bl)}V{n(b0)}H{n(a1)}Z"
        return f"M{n(a0)} {n(b0)}H{n(a1)}V{n(b1)}H{n(a0)}Z"

    # ── Costuras ────────────────────────────────────────────────────────────
    def _cose(self, k, lado, x0, y0, x, y, w, h, W, H):
        (ol, ot, od, ob), r, paso = cuatro(k.orilla), k.radio, k.paso
        quiere = {"topleft": ("top", "left"), "topright": ("top", "right"), "bottomleft": ("bottom", "left"), "bottomright": ("bottom", "right")}.get(lado, (lado,))
        if not all(q in k.lados for q in quiere):
            # Una esquina entre un lado con costura y otro sin ella: la puntada sigue derecho.
            quiere = [q for q in quiere if q in k.lados]
            if not quiere or lado in ("top", "bottom", "left", "right"):
                return ""
        puntos = []                                              # cada puntada, como lista de puntos
        if lado in ("top", "bottom"):
            yy = ot if lado == "top" else H - ob
            puntos = [[(x + k.hueco / 2 + i * paso, yy), (x + k.hueco / 2 + i * paso + k.puntada, yy)] for i in range(round(w / paso))]
        elif lado in ("left", "right"):
            xx = ol if lado == "left" else W - od
            puntos = [[(xx, y + k.hueco / 2 + i * paso), (xx, y + k.hueco / 2 + i * paso + k.puntada)] for i in range(round(h / paso))]
        else:
            # Alrededor de la esquina: recta, curva y recta, con las puntadas repartidas parejo.
            izq, arr = "left" in lado, "top" in lado
            ox, oy = (ol if izq else W - od), (ot if arr else H - ob)
            camino, sx, sy = [], (1 if izq else -1), (1 if arr else -1)
            r = min(r, abs((x + w if izq else x) - ox), abs((y + h if arr else y) - oy))      # la curva cabe en su pieza
            if len(quiere) == 1:
                camino = [(x, oy), (x + w, oy)] if quiere[0] in ("top", "bottom") else [(ox, y), (ox, y + h)]
            else:
                camino.append((ox, y + h if arr else y))
                for i in range(13):
                    a = i / 12 * math.pi / 2
                    camino.append((ox + sx * r * (1 - math.cos(a)), oy + sy * r * (1 - math.sin(a))))
                camino.append((x + w if izq else x, oy))
            seg = [math.dist(a, b) for a, b in zip(camino, camino[1:])]
            largo = sum(seg)
            cuantas = max(1, round(largo / paso))
            real = largo / cuantas

            def en(s):
                for i, (a, b, d) in enumerate(zip(camino, camino[1:], seg)):
                    if s <= d or i == len(seg) - 1:
                        t = min(s / d, 1) if d else 0
                        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                    s -= d

            for i in range(cuantas):
                a = (i + 0.5) * real - k.puntada * real / paso / 2
                puntos.append([en(a + k.puntada * real / paso * j / 6) for j in range(7)])
        puntos = [[(px + x0, py + y0) for px, py in p] for p in puntos]
        # La sombra de una puntada pegada a la orilla no se pasa a la pieza de al lado.
        cabe = lambda a, b, g_=k.grueso * 0.71: (min(max(a, x0 + x + g_), x0 + x + w - g_), min(max(b, y0 + y + g_), y0 + y + h - g_))
        linea = lambda p, dx=0, dy=0: "M" + "L".join("{} {}".format(*(n(round(v, 2)) for v in cabe(a + dx, b + dy))) for a, b in p)
        hilo = "".join(linea(p) for p in puntos)
        sombra = "".join(linea(p, 0.3, 1.0) for p in puntos)
        luz = "".join(linea(p, -0.1, -0.42) for p in puntos)
        hoyos = "".join('<circle cx="{}" cy="{}" r="{}"/>'.format(*(n(round(v, 2)) for v in cabe(*q, k.grueso * 0.62)), n(k.grueso * 0.62)) for p in puntos for q in (p[0], p[-1]))
        g = f'fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-width="{n(k.grueso)}"'
        return (f'<g fill="#0c0603" fill-opacity=".55">{hoyos}</g><path d="{sombra}" {g} stroke="#0c0603" stroke-opacity=".5"/>'
                f'<path d="{hilo}" {g} stroke="{k.hilo}" stroke-opacity="{n(k.opacidad)}"/>'
                f'<path d="{luz}" fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-width="{n(k.grueso * 0.36)}" stroke="#fff6e2" stroke-opacity=".55"/>')

    # ── Imágenes ────────────────────────────────────────────────────────────
    def imagen(self, im, x, y, w, h, calidad=82, opacidad=1):
        tapa = f' opacity="{n(opacidad)}"' if opacidad < 1 else ""
        return f'<image x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}"{tapa} preserveAspectRatio="none" xlink:href="{dato(im, calidad)}"/>'

    @staticmethod
    def _ajusta(nombre, c, margen):
        """Una esquina redonda tiene que caber entera en su pieza: si le falta poco, se cierra un poco."""
        (l, a, r, b), (ml, mt, mr, mb) = cuatro(c.orilla), margen
        q = c.esquinas()
        caben = [min(x, y) if x and y else min(x or y, y or x) for x, y in ((ml - l, mt - a), (mr - r, mt - a), (mr - r, mb - b), (ml - l, mb - b))]
        nuevas = tuple(min(v, max(k, 0)) if k else v for v, k in zip(q, caben))
        if any(v - w > 2 for v, w in zip(q, nuevas)):
            raise ValueError(f"{nombre}: una esquina de radio {max(q)} no cabe en su pieza ({c.orilla} en {margen})")
        return c if nuevas == tuple(q) else replace(c, radio=nuevas)

    def mosaico(self, nombre, im, ancho, alto=None, calidad=82, opacidad=1):
        """El centro de un marco cuando es una textura que se repite."""
        alto = alto or ancho
        x, y = self.lugar(ancho, alto)
        self.pieza(nombre, x, y, ancho, alto, self.imagen(im, x, y, ancho, alto, calidad, opacidad))

    def rebana(self, nombre, im, margen, escala=1, sep="-", centro=None):
        """Un marco que ya viene dibujado como imagen RGBA: lo corta en sus piezas."""
        ml, mt, mr, mb = cuatro(margen)
        H, W = im.shape[0] / escala, im.shape[1] / escala
        x0, y0 = self.lugar(W, H)
        cajas = {"topleft": (0, 0, ml, mt), "top": (ml, 0, W - ml - mr, mt), "topright": (W - mr, 0, mr, mt), "left": (0, mt, ml, H - mt - mb), "right": (W - mr, mt, mr, H - mt - mb),
                 "bottomleft": (0, H - mb, ml, mb), "bottom": (ml, H - mb, W - ml - mr, mb), "bottomright": (W - mr, H - mb, mr, mb)}
        if centro is not None:
            cajas[centro] = (ml, mt, W - ml - mr, H - mt - mb)
        for lado, (x, y, w, h) in cajas.items():
            a = [round(v * escala) for v in (y, y + h, x, x + w)]
            self.pieza(f"{nombre}{sep}{lado}" if nombre and lado else nombre or lado, x0 + x, y0 + y, w, h, self.imagen(im[a[0]:a[1], a[2]:a[3]], x0 + x, y0 + y, w, h))

    # ── Guardar ─────────────────────────────────────────────────────────────
    def texto(self, hoja=None):
        """`hoja`: el tamaño que dice tener el archivo, si no es el de lo dibujado (ver HOJAS en tema.py)."""
        w, h = hoja or (n(math.ceil(self.ancho)), n(math.ceil(self.y)))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
                f'<defs>{"".join(self.defs)}</defs>\n' + "\n".join(self.piezas) + "\n</svg>\n")

    def guarda(self, ruta, hoja=None):
        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        t = self.texto(hoja).encode()
        if ruta.suffix == ".svgz":
            with open(ruta, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="", compresslevel=9) as z:
                z.write(t)
        else:
            ruta.write_bytes(t)
        return len(t)


def dato(im, calidad=82):
    """Una imagen como texto dentro del SVG: JPEG si es opaca, PNG si tiene transparencia."""
    im = np.asarray(im)
    if im.dtype != np.uint8:
        im = np.clip(im * 255 + 0.5, 0, 255).astype(np.uint8)
    if im.shape[2] == 4 and im[..., 3].min() == 255:
        im = im[..., :3]
    if im.shape[2] == 3:
        ok, b = cv2.imencode(".jpg", im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, calidad, cv2.IMWRITE_JPEG_OPTIMIZE, 1])
        tipo = "jpeg"
    else:
        ok, b = cv2.imencode(".png", im[..., [2, 1, 0, 3]], [cv2.IMWRITE_PNG_COMPRESSION, 9])
        tipo = "png"
    assert ok
    return f"data:image/{tipo};base64," + base64.b64encode(b.tobytes()).decode()


def sombra(ancho, alto, radio, orilla, difumina, opacidad, baja=0, color=(0, 0, 0), agujero=0.0, capas=None):
    """La sombra de un rectángulo redondeado, por fuera. RGBA de (ancho + 2·orilla) × (alto + 2·orilla).
    `capas`: [(difumina, opacidad, baja), …] para sumar varias. `agujero`: cuánto se mete bajo la pieza."""
    W, H = ancho + 2 * orilla, alto + 2 * orilla
    y, x = np.mgrid[0:H, 0:W].astype(np.float32) + 0.5

    def forma(mete=0.0, cae=0.0):
        qx, qy = np.abs(x - W / 2) - (ancho / 2 - mete - radio), np.abs(y - cae - H / 2) - (alto / 2 - mete - radio)
        d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - radio
        return np.clip(0.5 - d, 0, 1)

    a = np.zeros((H, W), np.float32)
    for s, o, b in capas or [(difumina, opacidad, baja)]:
        a = 1 - (1 - a) * (1 - o * cv2.GaussianBlur(forma(0, b), (0, 0), s))
    # Nada debajo de la pieza: si es translúcida, su propia sombra no la ensucia.
    a *= 1 - forma(agujero)
    r = np.zeros((H, W, 4), np.uint8)
    r[..., :3] = color
    r[..., 3] = np.clip(a * 255 + 0.5, 0, 255)
    return r
