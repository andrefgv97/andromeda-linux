#!/usr/bin/env python3
"""Arma la pantalla de arranque (Plymouth) y la de bienvenida (Plasma) con las capas del tocadiscos.

    python3 assets/arranque/cara.py CAPAS/cara.png
    MUESTRAS=220 BPY=CARPETA python3.13 -I assets/arranque/tocadiscos.py CAPAS capas 1520
    python3 assets/arranque/armar.py CAPAS

El arranque no puede dibujar en 3D: lleva el mueble como una imagen quieta y el disco en 60 cuadros.
Plymouth reparte los que haya en dos segundos y pone 30 por segundo (THROBBER_DURATION y FRAMES_PER_SECOND
en su ply-throbber.c), así que con 60 no repite ni se salta ninguno, y la vuelta dura dos segundos. Los
1.8 de un LP a 33⅓ solo se pueden en la bienvenida. La luz no gira con el disco: cada cuadro es la cara
girada, por la luz que le llega, más los brillos del vinilo.

La bienvenida lleva las mismas capas sueltas (el mueble, la cara, los brillos, el brazo y su sombra, que
son dos: dormido y sonando) y las mueve con la perspectiva del modelo; sus medidas quedan en medidas.js.

Necesita numpy, opencv y pillow.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: Apache-2.0
"""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[2]
TEMA = RAIZ / "system_files/usr/share/plymouth/themes/andromeda"
BIENVENIDA = RAIZ / "system_files/usr/share/plasma/look-and-feel/org.andromeda.cosmico.desktop/contents/splash"
LETRAS = RAIZ / "system_files/usr/share/fonts/andromeda"

CUADROS = 60
OBTURADOR = 0.40                       # cuánto de cada cuadro se ve moverse el disco, como en una foto
LUZ = 1.5                              # la exposición
PROPIA, HUECO = 0.55, 0.62             # lo mismo que en tocadiscos.py: la luz del emblema y lo oscuro entre canciones
CHICO = 0.9                            # el lienzo del modelo, en puntos de la pantalla de arranque
HALO = 24                              # qué tan lejos llega la luz de atrás, en puntos de la pantalla de arranque
MARGEN = (62, 44)                      # el aire alrededor del mueble, donde se apaga esa luz
DERECHA = 32                           # el plato pesa más que el brazo: el mueble va un poco a la derecha del centro
LADO = 610                             # la cara del disco en la bienvenida: cien puntos por unidad del modelo
AIRE = 4                               # y lo que le sobra a su imagen, de 900, por cada lado
CERCA, MIRA = 1.28, 0.45               # cuánto se acerca la cámara en la bienvenida, y a qué altura de la pantalla
FOTOS = {"sombra": (0.55, 0.0, 1.0, 1.0), "sonando": (0.42, 0.0, 0.90, 0.86)}    # qué parte del lienzo sacó tocadiscos.py


def a_pantalla(luz):
    x = np.clip(luz, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-7) ** (1 / 2.4) - 0.055)


def a_luz(color):
    return np.where(color <= 0.04045, color / 12.92, ((color + 0.055) / 1.055) ** 2.4)


def revela(luz):
    """De luz sin tope a luz de pantalla, todavía lineal: lo muy brillante se satura despacio."""
    return 1 - np.exp(-np.maximum(luz, 0) * LUZ)


def reduce(imagen, ancho, alto):
    return cv2.resize(imagen, (ancho, alto), interpolation=cv2.INTER_AREA)


def sobre(abajo, arriba):
    """Una capa sobre otra (color multiplicado por su opacidad)."""
    return arriba + abajo * (1 - arriba[..., 3:4])


def suelta(imagen):
    """De color multiplicado y lineal a los puntos de un archivo: color aparte y como se ve en pantalla."""
    alfa = np.clip(imagen[..., 3:4], 0, 1)
    color = np.where(alfa > 1e-4, imagen[..., :3] / np.maximum(alfa, 1e-4), 0)
    return (np.concatenate([a_pantalla(color), alfa], -1) * 255 + 0.5).astype(np.uint8)


class Capas:
    def __init__(self, carpeta):
        self.medidas = json.loads((carpeta / "medidas.json").read_text())
        for n in ("mueble", "luz", "sombra", "brazo", "sonando", "tapada"):
            setattr(self, n, np.load(carpeta / f"{n}.npy").astype(np.float32))
        self.alto, self.ancho = self.mueble.shape[:2]
        self.k = self.ancho / self.medidas["lienzo"][0]
        self.centro, self.disco = np.array(self.medidas["centro"]), self.medidas["disco"]
        self.a_lienzo = np.diag([self.k, self.k, 1.0]) @ np.array(self.medidas["cara"])
        # La luz que recibe la cara: con el disco blanco menos con el disco negro.
        self.llega = np.maximum(self.luz[..., :3] - self.mueble[..., :3], 0) * (self.luz[..., 3:4] > 0)
        self.queda = np.maximum(self.tapada[..., :3] - self.sonando[..., :3], 0) * (self.tapada[..., 3:4] > 0)
        fuerza = self.llega.mean(-1)
        self.media = np.median(fuerza[fuerza > fuerza.max() * 0.3])
        self.dentro = np.clip(fuerza / (self.media * 0.55), 0, 1)[..., None]
        ys, xs = np.nonzero(self.dentro[..., 0] > 0.02)
        self.caja = xs.min() - 2, ys.min() - 2, xs.max() + 3, ys.max() + 3
        # La cara, con lo oscuro entre canción y canción, en luz
        cara = a_luz(np.asarray(Image.open(carpeta / "cara.png").convert("RGB"), np.float32) / 255)
        lado = cara.shape[0]
        y, x = (np.mgrid[0:lado, 0:lado].astype(np.float32) + 0.5) / lado * 2 - 1
        r = np.hypot(x, y)
        for c in (0.172, 0.370, 0.495, 0.620, 0.745, 0.870):
            cara *= (1 - HUECO * np.clip((0.0050 - np.abs(r - c)) / 0.0020, 0, 1))[..., None]
        self.cara = cara.astype(np.float32)

    def girada(self, grados, barrido=0.0, pasos=1):
        """La cara vista por la cámara, girada en el sentido de las manecillas."""
        n = round(2 * self.disco * 67 * self.k)
        if getattr(self, "_n", 0) != n:
            self._n, self._chica = n, reduce(self.cara, n, n)
        x0, y0, x1, y1 = self.caja
        a_medida = np.array([[2 * self.disco / n, 0, -self.disco * (1 - 1 / n)], [0, -2 * self.disco / n, self.disco * (1 - 1 / n)], [0, 0, 1]])
        suma = 0
        for i in range(pasos):
            a = -np.radians(grados + (i / max(1, pasos - 1) - 0.5) * barrido)
            gira = np.array([[np.cos(a), -np.sin(a), self.centro[0]], [np.sin(a), np.cos(a), self.centro[1]], [0, 0, 1]])
            # Los puntos de OpenCV se cuentan en su centro: medio punto de corrimiento.
            h = np.array([[1, 0, -x0 - 0.5], [0, 1, -y0 - 0.5], [0, 0, 1]]) @ self.a_lienzo @ gira @ a_medida
            suma = suma + cv2.warpPerspective(self._chica, h, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return suma / pasos

    def con_disco(self, abajo, grados, barrido=0.0, pasos=1):
        """La escena con la cara puesta. Abajo es la escena con el disco negro."""
        x0, y0, x1, y1 = self.caja
        zona = np.s_[y0:y1, x0:x1]
        sale = abajo.copy()
        sale[zona][..., :3] += self.girada(grados, barrido, pasos) * (self.llega[zona] + PROPIA * self.dentro[zona])
        return sale

    def con_brazo(self):
        """El mueble con el brazo dormido, su sombra y su reflejo; el disco, negro."""
        desde = round(self.ancho * 0.56)
        paso = np.clip((np.arange(self.ancho) - desde) / (self.ancho * 0.02), 0, 1)[None, :, None]
        return sobre(self.mueble * (1 - paso) + self.sombra * paso, self.brazo)


def resplandor(imagen, fuerza=0.10, desde=1.1, radio=5.0):
    """Lo que brilla de más se derrama un poco sobre lo de junto, solo dentro del mueble."""
    fuerte = np.maximum(imagen[..., :3] - desde, 0)
    fuerte = np.minimum(fuerte, 6.0)
    derrama = sum(cv2.GaussianBlur(fuerte, (0, 0), radio * r) for r in (1.0, 2.6)) * fuerza
    sale = imagen.copy()
    sale[..., :3] += derrama * imagen[..., 3:4]
    return sale


def halo(alfa, radio, fuerza=0.36):
    """La luz violeta que asoma por detrás y separa el mueble del cielo."""
    a = np.clip(cv2.GaussianBlur(alfa, (0, 0), radio) * fuerza, 0, 1)
    a = np.maximum(a - 0.006, 0)[..., None]
    return np.concatenate([a_luz(np.float32([124, 92, 246]) / 255) * a, a], -1).astype(np.float32)


def rotulo(alto=38):
    """«Andromeda Linux», igual que en la pantalla de bienvenida."""
    grande = alto * 4
    syncopate = ImageFont.truetype(str(LETRAS / "Syncopate-Bold.ttf"), grande)
    tomorrow = ImageFont.truetype(str(LETRAS / "Tomorrow-Light.ttf"), grande)
    lienzo = Image.new("RGBA", (grande * 18, grande * 2), (244, 242, 255, 0))
    dibujo = ImageDraw.Draw(lienzo)
    x, base = grande * 0.2, grande * 1.4
    for letra in "Andromeda":
        dibujo.text((x, base), letra, font=syncopate, fill=(244, 242, 255, 255), anchor="ls")
        x += dibujo.textlength(letra, font=syncopate) + grande * 0.2
    linux = Image.new("RGBA", lienzo.size, (196, 181, 253, 0))
    ImageDraw.Draw(linux).text((x + grande * 0.12, base), "Linux", font=tomorrow, fill=(196, 181, 253, 255), anchor="ls")
    lienzo = Image.alpha_composite(lienzo, linux)
    lienzo = lienzo.crop(lienzo.getchannel("A").getbbox())
    return lienzo.convert("RGBa").resize((round(lienzo.width / 4), round(lienzo.height / 4)), Image.LANCZOS).convert("RGBA")


# ── La pantalla de arranque ──────────────────────────────────────────────────

def paleta(muestras, colores=255):
    """Los 255 colores que mejor cuentan el giro, elegidos como los ve el ojo (Lab)."""
    puntos = np.concatenate([m.reshape(-1, 3) for m in muestras])
    azar = np.random.default_rng(31)
    puntos = puntos[azar.choice(len(puntos), min(len(puntos), 90000), replace=False)]
    lab = cv2.cvtColor(puntos[None].astype(np.float32), cv2.COLOR_RGB2LAB)[0]
    cv2.setRNGSeed(31)
    _, _, centros = cv2.kmeans(lab, colores, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.05), 2, cv2.KMEANS_PP_CENTERS)
    centros = centros[np.argsort(centros[:, 0])]
    return centros.astype(np.float32), np.clip(cv2.cvtColor(centros[None].astype(np.float32), cv2.COLOR_LAB2RGB)[0], 0, 1)


def trama(alto, ancho):
    """Un punteado que no se mueve de lugar, para que entre color y color no se vean escalones."""
    b = np.array([[0]])
    for _ in range(3):
        b = np.block([[4 * b, 4 * b + 2], [4 * b + 3, 4 * b + 1]])
    b = (b + 0.5) / 64 - 0.5
    return np.tile(b, (alto // 8 + 1, ancho // 8 + 1))[:alto, :ancho].astype(np.float32)


def indexa(color, visible, lab, rgb, puntea=2.2):
    """La imagen en 8 bits: el índice 0 es transparente y los demás son la paleta."""
    from scipy.spatial import cKDTree
    q = cv2.cvtColor(color.astype(np.float32), cv2.COLOR_RGB2LAB)
    q[..., 0] += trama(*q.shape[:2]) * puntea
    i = np.zeros(color.shape[:2], np.uint8)
    i[visible] = cKDTree(lab).query(q[visible])[1] + 1
    sale = Image.fromarray(i, "P")
    sale.putpalette([0, 0, 0, *(np.round(rgb * 255).astype(int).ravel().tolist())])
    return sale


class Acomodo:
    """Dónde queda cada cosa en la pantalla de arranque. La bienvenida lo repite: en 1080p coinciden."""

    def __init__(self, c, letras):
        self.ancho, self.alto = round(c.medidas["lienzo"][0] * CHICO), round(c.medidas["lienzo"][1] * CHICO)
        ys, xs = np.nonzero(reduce(c.con_brazo()[..., 3], self.ancho, self.alto) > 0.02)
        izq, arriba, der, abajo = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        # El mueble, un poco a la derecha del centro, y el nombre debajo, justo en el centro.
        self.w = 2 * int(np.ceil(max((der - izq) / 2 + DERECHA, letras.width / 2) + MARGEN[0]))
        self.x0 = round(self.w / 2 - (der - izq) / 2 + DERECHA) - izq
        self.y0 = MARGEN[1] - arriba
        self.fondo = MARGEN[1] + (abajo - arriba) + 26 + letras.height          # hasta donde llega el nombre
        # El tema centra en la pantalla la marca y los cuadros, así que el centro de los dos tiene que ser el
        # mismo punto: a medio camino entre lo alto del disco y el nombre. Abajo, a la marca le sobra aire.
        self.disco = reduce(c.dentro[..., 0], self.ancho, self.alto) > 0.002
        self.ancla = int(self.y0 + np.nonzero(self.disco)[0].min() + self.fondo) // 2
        self.h = 2 * self.ancla


def arranque(c):
    letras = rotulo()
    lugar = Acomodo(c, letras)
    ancho, alto, w, h, x0, y0, fondo, ancla, disco = (getattr(lugar, n) for n in ("ancho", "alto", "w", "h", "x0", "y0", "fondo", "ancla", "disco"))
    base = c.con_brazo()

    def chica(escena):
        escena = resplandor(escena, radio=4.0 * c.k)
        escena[..., :3] = revela(escena[..., :3] / np.maximum(escena[..., 3:4], 1e-4)) * escena[..., 3:4]
        return reduce(escena, ancho, alto)

    quieta = chica(c.con_disco(base, 0))
    marca = np.zeros((h, w, 4), np.float32)
    cabe = min(alto, h - y0)
    marca[max(0, y0):y0 + cabe, max(0, x0):x0 + ancho] = quieta[max(0, -y0):cabe, max(0, -x0):]
    marca = sobre(halo(marca[..., 3], HALO), marca)
    nombre = np.asarray(letras, np.float32) / 255
    nombre = np.concatenate([a_luz(nombre[..., :3]) * nombre[..., 3:4], nombre[..., 3:4]], -1)
    a, b = fondo - letras.height, (w - letras.width) // 2
    marca[a:a + letras.height, b:b + letras.width] = sobre(marca[a:a + letras.height, b:b + letras.width], nombre)
    Image.fromarray(suelta(marca), "RGBA").save(TEMA / "watermark.png", optimize=True)

    # Los cuadros: solo el disco; lo demás es transparente. El centro del cuadro es el ancla del tema.
    filas, columnas = np.nonzero(disco)
    cx, cy = w // 2 - x0, ancla - y0
    medio_w = max(cx - columnas.min(), columnas.max() + 1 - cx)
    medio_h = max(cy - filas.min(), fondo - ancla, filas.max() + 1 - cy)      # hasta el nombre: los avisos salen debajo
    todos = []
    for i in range(CUADROS):
        grados = (i + 1) * 360 / CUADROS
        cuadro = chica(c.con_disco(base, grados, 360 / CUADROS * OBTURADOR, 7))
        todos.append(a_pantalla(cuadro[..., :3]))
        if i % 10 == 9:
            print("cuadro", i + 1, flush=True)
    lab, rgb = paleta([t[disco] for t in todos[::6]])
    for viejo in TEMA.glob("throbber-*.png"):
        viejo.unlink()
    lleno = np.zeros((2 * medio_h, 2 * medio_w, 3), np.float32)
    visible = np.zeros(lleno.shape[:2], bool)
    f0, f1, c0, c1 = filas.min(), filas.max() + 1, columnas.min(), columnas.max() + 1
    lugar = np.s_[f0 - cy + medio_h:f1 - cy + medio_h, c0 - cx + medio_w:c1 - cx + medio_w]
    visible[lugar] = disco[f0:f1, c0:c1]
    for i, t in enumerate(todos):
        lleno[lugar] = t[f0:f1, c0:c1]
        indexa(lleno, visible, lab, rgb).save(TEMA / f"throbber-{i + 1:04d}.png", optimize=True, transparency=0)
    peso = sum(f.stat().st_size for f in TEMA.glob("*.png") if not f.is_symlink()) / 1e6
    print(f"arranque: la marca mide {w} × {h}, los cuadros {2 * medio_w} × {2 * medio_h}; el tema pesa {peso:.1f} MB")


# ── La bienvenida ────────────────────────────────────────────────────────────

def lo_que_cambia(antes, despues):
    """La capa más transparente que convierte una imagen en la otra: la sombra y el reflejo del brazo."""
    a = np.maximum((antes - despues) / np.maximum(antes, 0.01), (despues - antes) / np.maximum(1 - antes, 0.01)).max(-1)
    a = np.clip((cv2.GaussianBlur(np.clip(a, 0, 1), (0, 0), 0.8) - 0.04) / 0.96, 0, 1)[..., None]
    c = np.where(a > 1e-3, (despues - antes * (1 - a)) / np.maximum(a, 1e-3), 0)
    return np.concatenate([np.clip(c, 0, 1), a], -1)


def guarda(nombre, imagen, calidad=90):
    """Un webp con su transparencia. La imagen ya viene como se ve en pantalla, con el color suelto."""
    ruta = BIENVENIDA / "images" / (nombre + ".webp")
    Image.fromarray((np.clip(imagen, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(ruta, quality=calidad, alpha_quality=95, method=6)
    return round(ruta.stat().st_size / 1e3)


def en_pantalla(luz):
    return a_pantalla(revela(luz))


def del_brazo(camara, pivote, z, giro):
    """Lo que gira con el brazo a la altura z, visto por la cámara (3 × 3). Es plano() de perspectiva.js."""
    s, q = np.sin(giro), np.cos(giro)
    return np.stack([camara[:, 0] * q - camara[:, 1] * s, camara[:, 0] * s + camara[:, 1] * q, camara @ [*pivote[:2], z, 1]], 1)


def bienvenida(c):
    letras = rotulo()
    lugar = Acomodo(c, letras)
    k, pesos, piezas = c.k, {}, {}

    def corta(nombre, imagen, x0=0, y0=0, aire=3, calidad=90):
        """La guarda sin lo que le sobra alrededor y apunta dónde va, en puntos del lienzo sencillo."""
        ys, xs = np.nonzero(imagen[..., 3] > 0.004)
        a, b, cc, d = max(0, ys.min() - aire), ys.max() + aire + 1, max(0, xs.min() - aire), xs.max() + aire + 1
        parte = imagen[a:b, cc:d]
        piezas[nombre] = [round(float(q) / k, 3) for q in (cc + x0, b * 0 + a + y0, parte.shape[1], parte.shape[0])]
        pesos[nombre] = guarda(nombre, parte, calidad)

    # El mueble sin brazo, con el disco negro, sobre su resplandor; con aire para que el resplandor se apague
    aire = round(70 / CHICO * k)
    solo = resplandor(c.mueble, radio=4.0 * k)
    solo[..., :3] = revela(solo[..., :3] / np.maximum(solo[..., 3:4], 1e-4)) * solo[..., 3:4]
    solo = cv2.copyMakeBorder(solo, aire, aire, aire, aire, cv2.BORDER_CONSTANT)
    todo = cv2.copyMakeBorder(c.con_brazo()[..., 3], aire, aire, aire, aire, cv2.BORDER_CONSTANT)
    solo = sobre(halo(todo, HALO / CHICO * k), solo)
    corta("mueble", suelta(solo).astype(np.float32) / 255, -aire, -aire, 0, 92)

    # La cara del disco, con la luz de en medio, y encima lo que no gira: los brillos, el eje y su sombra
    x0, y0, x1, y1 = c.caja
    zona = np.s_[y0:y1, x0:x1]
    dentro, llega = c.dentro[zona], c.llega[zona]
    pareja = np.array([np.median(llega[..., i][dentro[..., 0] > 0.99]) for i in range(3)], np.float32) + PROPIA
    lado = 900
    # Con aire alrededor: si la orilla redonda topa con la del cuadro, ahí se ve dentada al girar.
    cara = cv2.copyMakeBorder(reduce(c.cara, lado, lado), AIRE, AIRE, AIRE, AIRE, cv2.BORDER_REPLICATE)
    y, x = (np.mgrid[-AIRE:lado + AIRE, -AIRE:lado + AIRE].astype(np.float32) + 0.5) / lado * 2 - 1
    orilla = np.clip((1 - np.hypot(x, y)) * lado / 2, 0, 1)[..., None]
    pesos["cara"] = guarda("cara", np.concatenate([en_pantalla(cara * pareja), orilla], -1), 90)
    brillo = en_pantalla(c.mueble[zona][..., :3])
    tipica = np.float32([0.10, 0.06, 0.24])
    con = en_pantalla(c.mueble[zona][..., :3] + tipica * (llega + PROPIA * dentro))
    a = 1 - ((con - brillo) / en_pantalla(tipica * pareja)).mean(-1, keepdims=True)
    # Lo que tapa al disco (el eje) va entero: ahí la cara no se ve.
    v, u = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
    suelo = np.stack([u, v, np.ones_like(u)], -1) @ np.linalg.inv(c.a_lienzo).T
    lejos = np.hypot(suelo[..., 0] / suelo[..., 2] - c.centro[0], suelo[..., 1] / suelo[..., 2] - c.centro[1]) / c.disco
    tapa = (1 - dentro) * np.clip((0.20 - lejos) / 0.04, 0, 1)[..., None]
    a = np.clip(np.maximum(a, brillo.max(-1, keepdims=True)), 0, 1) * dentro + tapa
    corta("brillo", np.concatenate([np.clip(brillo * (dentro + tapa) / np.maximum(a, 1e-3), 0, 1), a], -1), x0, y0, 0)

    # El brazo, y aparte su sombra con su reflejo en la laca: dormido, y ya con la aguja en el disco
    brazo = resplandor(c.brazo, radio=4.0 * k)
    corta("brazo", np.concatenate([en_pantalla(brazo[..., :3] / np.maximum(brazo[..., 3:4], 1e-4)), brazo[..., 3:4]], -1), calidad=92)
    m, camara = c.medidas, np.array(c.medidas["camara"])
    puntos = np.diag([k, k, 1.0])
    gira = puntos @ del_brazo(camara, m["pivote"], m["pivote"][2], m["toca"]) @ np.linalg.inv(puntos @ del_brazo(camara, m["pivote"], m["pivote"][2], m["descansa"]))
    puesto = cv2.warpPerspective(c.brazo[..., 3], gira, (c.ancho, c.alto), flags=cv2.INTER_LINEAR)
    disco = np.float32([0.10, 0.06, 0.24])
    antes = c.mueble[..., :3] + disco * (c.llega + PROPIA * c.dentro)
    for nombre, foto, queda, alfa in (("sombra", c.sombra, c.llega, c.brazo[..., 3]), ("sonando", c.sonando, c.queda, puesto)):
        # La foto no abarca todo el lienzo: en las orillas donde se cortó se funde con la de sin brazo.
        izq, arriba, der, abajo = FOTOS[nombre]
        u, v = (np.arange(c.ancho) + 0.5) / c.ancho, (np.arange(c.alto) + 0.5) / c.alto
        cabe = (np.clip((u - izq) / 0.03, 0, 1) * (np.clip((der - u) / 0.03, 0, 1) if der < 1 else 1))[None, :, None]
        cabe = cabe * (np.clip((abajo - v) / 0.03, 0, 1) if abajo < 1 else np.ones(c.alto))[:, None, None]
        despues = foto[..., :3] + disco * (queda + PROPIA * c.dentro)
        cambia = lo_que_cambia(en_pantalla(antes), en_pantalla(antes * (1 - cabe) + despues * cabe))
        # Solo cerca del brazo: lo demás es el grano de la foto
        cerca = np.clip(cv2.GaussianBlur(alfa, (0, 0), 34 * k) * 9, 0, 1)[..., None]
        cambia[..., 3:4] *= c.mueble[..., 3:4] * cerca
        corta(nombre, cambia)

    # El surco que se enciende al pasar la aguja: un aro que empieza en ella y se apaga una vuelta después
    y, x = (np.mgrid[0:lado, 0:lado].astype(np.float32) + 0.5) / lado * 2 - 1
    r, ang = np.hypot(x, y), np.arctan2(y, x)
    lado_, frente = m["aguja"]
    ax = m["pivote"][0] - c.centro[0] - np.sin(m["toca"]) * frente + np.cos(m["toca"]) * lado_
    ay = m["pivote"][1] - c.centro[1] - np.cos(m["toca"]) * frente - np.sin(m["toca"]) * lado_
    radio, empieza = np.hypot(ax, ay) / c.disco, np.arctan2(-ay, ax)
    atras = np.mod(ang - empieza, 2 * np.pi) / (2 * np.pi)
    lejos = np.abs(r - radio)
    luz = np.exp(-(lejos / 0.0035) ** 2) + 0.42 * np.exp(-(lejos / 0.014) ** 2) + 0.13 * np.exp(-(lejos / 0.040) ** 2)
    a = luz * np.clip(1 - atras / 0.92, 0, 1) ** 1.6
    blanco = np.clip(np.exp(-(lejos / 0.0030) ** 2) * (1 - atras) ** 3, 0, 1)[..., None]
    pesos["surco"] = guarda("surco", np.concatenate([np.float32([45, 226, 245]) / 255 * (1 - blanco) + blanco, np.clip(a, 0, 1)[..., None]], -1), 88)

    # Las medidas, para que la bienvenida mueva las capas con la misma cámara
    local = np.array([[2 * c.disco / LADO, 0, c.centro[0] - c.disco], [0, -2 * c.disco / LADO, c.centro[1] + c.disco], [0, 0, 1]])
    d = {"ORIGEN": [(lugar.x0 - lugar.w / 2) / CHICO, (lugar.y0 - lugar.h / 2) / CHICO], "NOMBRE": (lugar.fondo - lugar.h / 2) / CHICO,
         "PIEZAS": piezas, "CARA": np.array(m["cara"]) @ local, "CAMARA": np.array(m["camara"])}

    def lista(q):
        return "[" + ", ".join(f"{float(v):.8g}" for v in np.asarray(q).ravel()) + "]"

    (BIENVENIDA / "medidas.js").write_text(f"""// Hecho por assets/arranque/armar.py: no se edita a mano.
// SPDX-FileCopyrightText: 2026 Andromeda Linux
// SPDX-License-Identifier: GPL-2.0-or-later
.pragma library

// Todo va en puntos del lienzo del modelo; en una pantalla de 1080 de alto, cada uno mide {CHICO}.
var CHICO = {CHICO};
// Cuánto se acerca la cámara, y hacia qué altura de la pantalla (de 0 a 1)
var CERCA = {CERCA}, MIRA = {MIRA};
// Desde el centro de la pantalla: la esquina del lienzo y el renglón del nombre
var ORIGEN = {lista(d["ORIGEN"])}, NOMBRE = {d["NOMBRE"]:.8g};
// Dónde va cada capa: x, y, ancho y alto
var PIEZAS = {{
{chr(10).join(f"    {n}: {lista(q)}," for n, q in piezas.items())}
}};
// La cara del disco, de {LADO} × {LADO}, a su lugar en el lienzo (3 × 3, por renglones), y el aire de su imagen
var LADO = {LADO}, AIRE = {AIRE * LADO / 900:.6g};
var CARA = {lista(d["CARA"])};
// La cámara (3 × 4) y el brazo: su pivote, su ángulo dormido y sonando, y cuánto se levanta
var CAMARA = {lista(d["CAMARA"])};
var PIVOTE = {lista(m["pivote"])};
var DESCANSA = {m["descansa"]}, TOCA = {m["toca"]}, ALZA = {m["alza"]};
// Dónde queda la aguja, desde el pivote (a un lado y al frente), y el disco (su centro y su radio): para las pruebas
var AGUJA = {lista(m["aguja"])}, DISCO = {lista([*c.centro, c.disco])};
""")
    print("bienvenida:", pesos, "KB; suman", sum(pesos.values()))
    return d


def vista(c, d, ancho=1920, alto=1080):
    """La bienvenida ya con la aguja puesta, con las mismas cuentas que Splash.qml: la muestra de Preferencias."""
    m, k = c.medidas, CHICO * alto / 1080
    foto = np.asarray(Image.open(BIENVENIDA / "images/cielo.jpg").convert("RGB").resize((ancho, alto), Image.LANCZOS), np.float32) / 255
    acerca = np.array([[CERCA, 0, ancho / 2 * (1 - CERCA)], [0, CERCA, alto * MIRA * (1 - CERCA)], [0, 0, 1]])
    a_foto = acerca @ np.array([[k, 0, ancho / 2 + d["ORIGEN"][0] * k], [0, k, alto / 2 + d["ORIGEN"][1] * k], [0, 0, 1]])

    def pon(nombre, mueve=np.eye(3)):
        nonlocal foto
        capa = np.asarray(Image.open(BIENVENIDA / "images" / f"{nombre}.webp").convert("RGBA"), np.float32) / 255
        capa[..., :3] *= capa[..., 3:4]
        x, y, w, h = d["PIEZAS"].get(nombre, (0, 0, LADO, LADO))
        if nombre == "cara":
            x, y, w, h = (q * AIRE * LADO / 900 + s for q, s in ((-1, 0), (-1, 0), (2, LADO), (2, LADO)))
        suya = np.array([[w / capa.shape[1], 0, x], [0, h / capa.shape[0], y], [0, 0, 1]])
        capa = cv2.warpPerspective(capa, a_foto @ mueve @ suya, (ancho, alto), flags=cv2.INTER_LINEAR)
        foto = capa[..., :3] + foto * (1 - capa[..., 3:4])

    dormido, puesto = (del_brazo(d["CAMARA"], m["pivote"], m["pivote"][2], m[giro]) for giro in ("descansa", "toca"))
    for nombre, mueve in (("mueble", np.eye(3)), ("cara", d["CARA"]), ("surco", d["CARA"]), ("brillo", np.eye(3)), ("sonando", np.eye(3)),
                          ("brazo", puesto @ np.linalg.inv(dormido))):
        pon(nombre, mueve)
    foto = Image.fromarray((np.clip(foto, 0, 1) * 255 + 0.5).astype(np.uint8)).convert("RGBA")
    nombre, renglon = rotulo(round(38 * CERCA)), alto / 2 + d["NOMBRE"] * k
    foto.alpha_composite(nombre, ((ancho - nombre.width) // 2, round((acerca @ [0, renglon, 1])[1]) - nombre.height))
    letra = ImageFont.truetype(str(LETRAS / "Tomorrow-Regular.ttf"), round(alto * 0.016 * CERCA))
    ImageDraw.Draw(foto).text((ancho / 2, (acerca @ [0, renglon + alto * 0.043, 1])[1]), "Alineando constelaciones…", font=letra, fill=(232, 230, 255), anchor="ms")
    foto = foto.convert("RGB")
    foto.resize((600, 338), Image.LANCZOS).save(BIENVENIDA.parent / "previews/splash.png", optimize=True)
    return foto


if __name__ == "__main__":
    c = Capas(Path(sys.argv[1]))
    que = sys.argv[2:] or ["arranque", "bienvenida"]
    if "arranque" in que:
        arranque(c)
    if "bienvenida" in que:
        vista(c, bienvenida(c))
