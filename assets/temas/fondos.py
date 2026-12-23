#!/usr/bin/env python3
"""Los fondos de escritorio de los temas: el material de la mesa, en mosaico, y la luz de su lámpara.

  python3 fondos.py TEMA CARPETA_DEL_WALLPAPER CARPETA_DE_FONDOS_FIJOS
"""

import json
import sys
from pathlib import Path

import cv2
import materiales as m
import numpy as np


def lino(n=1000, base="#2c2e33"):
    """El lino de andromedaphantom.com, fibra por fibra: dos ruidos muy alargados que se cruzan, el
    grano de cada punto y la trama. Las medidas son las de su sombreador, en pixeles."""
    urdimbre, trama = m.ruido(n, 1 / .55, 11, celda_y=1 / .035), m.ruido(n, 1 / .035, 23, celda_y=1 / .55)
    alto = (urdimbre + trama) * .5
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    k = 2 * np.pi * round(n * 2.2 / (2 * np.pi)) / n
    fino = np.random.default_rng(5).random((n, n), np.float32) - .5
    v = .9 + (alto - .5) * .35 + fino * .06 + np.sin(x * k) * np.sin(y * k) * .025
    # La página del sitio pasa el color por una curva de película; aquí queda ya hecha.
    c = np.clip(np.array(m.rgb(base), np.float32)[None, None] * v[..., None] * 1.14, 0, 1)
    return np.power(1 - np.exp(-c * 1.15), .92)


def lampara(n=512, minimo=.82, alcance=.32, caida=1.4, largo=3.2):
    """Lo que falta de luz según la distancia al centro de la lámpara (que mide `largo` alturas de pantalla)."""
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + .5) / n * 2 - 1
    d = np.hypot(x, y) * largo
    luz = (minimo + alcance * np.exp(-d * caida)) / (minimo + alcance)
    a = np.zeros((n, n, 4), np.uint8)
    ruido = np.random.default_rng(3).random((n, n)) - .5
    a[..., 3] = np.clip((1 - luz) * 255 + ruido, 0, 255).astype(np.uint8)
    return a


def luz(n=256):
    """El calor de la lámpara: una mancha de luz que se deshace hacia afuera."""
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + .5) / n * 2 - 1
    d = np.clip(np.hypot(x, y), 0, 1)
    a = np.zeros((n, n, 4), np.uint8)
    a[..., :3] = (0x9C, 0xD0, 0xFF)      # #ffd09c, en el orden de OpenCV
    a[..., 3] = np.clip(255 * np.exp(-d * 2.6) * (1 - d ** 3) + np.random.default_rng(4).random((n, n)) - .5, 0, 255)
    return a


def grafito(n=1000):
    """Tela de bocina: hilo grueso color grafito, con uno que otro hilo más claro."""
    difusa, especular = m.tela(n, 5, 9, 1.15)
    y, x = np.mgrid[0:n, 0:n]
    azar = np.random.default_rng(14)
    vivo = np.maximum(np.where(azar.random(n // 5) > .93, .10, 0)[x // 5], np.where(azar.random(n // 5) > .95, .10, 0)[y // 5]).astype(np.float32)
    difusa = difusa + vivo + .10 * (m.ruido(n, 260, 17, 3) - .5)
    return m.tinte(m.rgb("#3b4047"), (difusa, especular * .6), 1.05)


def roble(n=1600):
    """La cubierta de un escritorio: tres tablas de roble, cada una con su veta y su tono."""
    alto = n // 4 * 3
    a, tabla = np.zeros((alto, n, 3), np.float32), alto // 3
    for k, (claro, oscuro, semilla) in enumerate((("#b07c4a", "#5c341a", 5), ("#a87242", "#54301a", 23), ("#b8844f", "#63391d", 41))):
        veta = m.madera(n, semilla, 2.4, tabla, onda=.9, poro=1.0)
        t = m.tabla(claro, oscuro, np.roll(veta, 517 * k, 1), .92)
        t = t * (1 + .10 * (m.ruido(n, 420, semilla + 60, 2, tabla, tabla) - .5))[..., None]
        y = np.arange(tabla)[:, None, None]
        t = t * (1 - .75 * np.exp(-((y - .5) / 1.1) ** 2)) * (1 - .55 * np.exp(-((y - tabla + .5) / 1.6) ** 2)) + .10 * np.exp(-((y - 3) / 1.2) ** 2)      # la junta y su canto
        a[k * tabla:(k + 1) * tabla] = t
    return np.clip(a * .92, 0, 1)


MESAS = {"lino": (lino, dict(minimo=.82, alcance=.32, caida=1.4)), "metal": (grafito, dict(minimo=.66, alcance=.50, caida=1.25)),
         "papel": (roble, dict(minimo=.58, alcance=.60, caida=1.15))}
NOMBRES = {"lino": ("Lino oscuro", "Dark linen"), "metal": ("Tela de bocina", "Speaker cloth"), "papel": ("Escritorio de roble", "Oak desk")}


def fijo(nombre, an, al):
    """La mesa con su lámpara al centro, para el inicio de sesión, el bloqueo y la lista de fondos."""
    hace, foco = MESAS[nombre]
    t = hace()
    n, w = t.shape[:2]
    t = np.tile(t, (al // n + 1, an // w + 1, 1))[:al, :an]
    y, x = np.mgrid[0:al, 0:an].astype(np.float32)
    ux, uy = (x - an / 2) / al, (al / 2 - y) / al
    f = (foco["minimo"] + foco["alcance"] * np.exp(-np.hypot(ux, uy) * foco["caida"])) / (foco["minimo"] + foco["alcance"])
    calor = .02 * np.exp(-np.hypot(ux + .5, uy - .45) * 2)[..., None] * np.array(m.rgb("#f2e6cf"), np.float32)
    return t * f[..., None] + calor


def guarda(ruta, a, calidad=90):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(ruta), cv2.cvtColor(np.clip(a * 255 + .5, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, calidad, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])


if __name__ == "__main__":
    # fondos.py TEMA CARPETA_DEL_FONDO_VIVO CARPETA_DE_FONDOS
    nombre, vivo, quieto = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    if nombre not in MESAS:
        sys.exit()
    hace, foco = MESAS[nombre]
    vivo.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(vivo / "luz.png"), luz())
    guarda(vivo / f"{nombre}.jpg", hace(), 91)
    cv2.imwrite(str(vivo / f"{nombre}-lampara.png"), lampara(**foco))
    d = quieto / f"Andromeda{nombre.capitalize()}" / "contents"
    guarda(d / "images/3840x2160.jpg", fijo(nombre, 3840, 2160), 84 if nombre == "lino" else 72)
    for w, h in ((2560, 1440), (1920, 1080)):
        guarda(d / f"images/{w}x{h}.jpg", fijo(nombre, w, h), 88 if nombre == "lino" else 78)
    guarda(d / "screenshot.jpg", cv2.resize(fijo(nombre, 1280, 720), (640, 360), interpolation=cv2.INTER_AREA), 88)
    es, en = NOMBRES[nombre]
    (d.parent / "metadata.json").write_text(json.dumps({"KPlugin": {"Authors": [{"Name": "Andromeda Linux"}], "Id": f"Andromeda{nombre.capitalize()}", "License": "CC-BY-SA-4.0", "Name": en, "Name[es]": es}}, ensure_ascii=False, indent=4) + "\n")
