#!/usr/bin/env python3
"""Lo impreso de la grabadora de cinta: los letreros del tablero, las carátulas de los medidores, los números
del contador y la etiqueta de los carretes.

    cinta.py CARPETA                 lo que necesita modelos/grabadora.py
    cinta.py CARPETA DESTINO         con las fotos ya tomadas, las imágenes del fondo

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TAU = 2 * math.pi
RAIZ = Path(__file__).resolve().parents[2]
LETRAS = RAIZ / "system_files/usr/share/fonts/andromeda"
# El tablero mide 0.90 × 0.52 metros; aquí, 7 puntos por milímetro.
TABLERO, PUNTOS = (0.90, 0.52), 6300


def letra(nombre, t, peso=None):
    f = ImageFont.truetype(str(LETRAS / nombre), round(t))
    if peso:
        f.set_variation_by_axes([peso] if "Hanken" in nombre else [peso, 100, 24][:len(f.get_variation_axes())])
    return f


def separada(d, x, y, texto, f, color, aire, ancla="m"):
    """Texto con las letras un poco separadas."""
    w = sum(f.getlength(c) for c in texto) + aire * (len(texto) - 1)
    x -= {"m": w / 2, "l": 0, "r": w}[ancla]
    for c in texto:
        d.text((x, y), c, color, font=f, anchor="lm")
        x += f.getlength(c) + aire


def letreros(oscuros):
    """Lo impreso en el tablero: lo claro, sobre el grafito, o lo oscuro, sobre el aluminio. Alfa: dónde hay tinta."""
    ex, ey = TABLERO
    W, H = PUNTOS, round(PUNTOS * ey / ex)
    k = W / ex
    i = Image.new("LA", (W, H), (0, 0))
    d = ImageDraw.Draw(i)
    def en(x, z):
        return (x + ex / 2) * k, (ey / 2 - z) * k
    chica = letra("HankenGrotesk-Variable.ttf", 0.0046 * k, 650)
    grande = letra("HankenGrotesk-Variable.ttf", 0.0150 * k, 650)
    if oscuros:
        x, y = en(0, 0.1680)
        separada(d, x, y, "andromeda", grande, (22, 255), 0.0004 * k)
        x, y = en(0, 0.1553)
        separada(d, x, y, "MAGNETÓFONO DE DOS PISTAS", letra("HankenGrotesk-Variable.ttf", 0.0048 * k, 650), (30, 255), 0.0011 * k)
        x, y = en(0, 0.1355)
        separada(d, x, y, "HORA", chica, (30, 255), 0.0010 * k)
        return i.convert("RGBA")
    for x0, t in ((-0.2370, "ENTRADA"), (-0.1850, "SALIDA")):
        x, y = en(x0, -0.1560)
        separada(d, x, y, t, chica, (232, 255), 0.0007 * k)
        for q in range(11):                                                      # la escala alrededor de cada perilla
            a = math.radians(225 - 27 * q)
            r0, r1 = 0.0205, 0.0205 + (0.0026 if q % 5 == 0 else 0.0016)
            cx, cy = en(x0, -0.1245)
            d.line([(cx + math.cos(a) * r0 * k, cy - math.sin(a) * r0 * k), (cx + math.cos(a) * r1 * k, cy - math.sin(a) * r1 * k)], (232, 255), round(0.0005 * k))
    for x0, t in ((-0.0980, "IZQUIERDO"), (0.0140, "DERECHO")):
        x, y = en(x0, -0.1655)
        separada(d, x, y, t, chica, (232, 255), 0.0007 * k)
    for x0, t in ((0.1060, "ATRÁS"), (0.1305, "TOCA"), (0.1550, "ADELANTE"), (0.1795, "ALTO"), (0.2040, "GRABA")):
        x, y = en(x0, -0.1560)
        separada(d, x, y, t, letra("HankenGrotesk-Variable.ttf", 0.0036 * k, 650), (232, 255), 0.0003 * k)
    x, y = en(0.2400, -0.1560)
    separada(d, x, y, "AL AIRE", letra("HankenGrotesk-Variable.ttf", 0.0036 * k, 650), (232, 255), 0.0003 * k)
    return i.convert("RGBA")


def sudo_saluda():
    """Su silueta, sacada de la sombra del fondo «Sombra de hojas» (modelos/sombra.py). 1 es él."""
    a = cv2.imread(str(RAIZ / "system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/hojas/sudo.webp"), cv2.IMREAD_GRAYSCALE)
    n = a.shape[1] // 6
    x = a[n:2 * n, n:2 * n].astype(np.float32) / 255
    return x if x[2, 2] < 0.5 else 1 - x


def caratula(sudo=None):
    """La carátula de un medidor: marfil, su arco de −20 a +3 y el rojo a partir de 0."""
    W, H = 1280, 778
    g = np.random.default_rng(3)
    fondo = np.zeros((H, W, 3), np.float32) + np.array([0.945, 0.880, 0.735], np.float32)
    fondo *= 1 + 0.012 * cv2.GaussianBlur(g.standard_normal((H, W)).astype(np.float32), (0, 0), 1.2)[..., None]
    i = Image.fromarray((np.clip(fondo, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(i)
    cx, cy, r = W / 2, H * 1.16, H * 0.86
    negro, rojo = (36, 31, 28), (190, 38, 26)
    marcas = [(-20, 0.0), (-10, 0.245), (-7, 0.375), (-5, 0.480), (-3, 0.600), (-2, 0.670), (-1, 0.745), (0, 0.825), (1, 0.880), (2, 0.940), (3, 1.0)]
    def ang(f):
        return math.radians(-90 - 47 + 94 * f)
    def arco(f0, f1, rr, color, g_):
        p = [(cx + rr * math.cos(ang(f)), cy + rr * math.sin(ang(f))) for f in np.linspace(f0, f1, 80)]
        d.line(p, color, g_, "curve")
    arco(0, 0.825, r, negro, 6)
    p = [(cx + q * math.cos(ang(f)), cy + q * math.sin(ang(f))) for q, fs in ((r + 11, np.linspace(0.825, 1.0, 60)), (r - 11, np.linspace(1.0, 0.825, 60))) for f in fs]
    d.polygon(p, rojo)
    f1, f2 = letra("HankenGrotesk-Variable.ttf", 50, 650), letra("HankenGrotesk-Variable.ttf", 128, 500)
    for v, f in marcas:
        c = rojo if v > 0 else negro
        a = ang(f)
        d.line([(cx + r * math.cos(a), cy + r * math.sin(a)), (cx + (r + 38) * math.cos(a), cy + (r + 38) * math.sin(a))], c, 8)
        if v not in (-2, -1, 1, 2):
            d.text((cx + (r + 76) * math.cos(a), cy + (r + 76) * math.sin(a)), str(abs(v)), c, font=f1, anchor="mm")
    for q in range(6):                                                           # abajo, en por ciento
        f = 0.825 * (q / 5) ** 0.92
        a = ang(f)
        d.line([(cx + (r - 14) * math.cos(a), cy + (r - 14) * math.sin(a)), (cx + (r - 34) * math.cos(a), cy + (r - 34) * math.sin(a))], negro, 5)
        d.text((cx + (r - 62) * math.cos(a), cy + (r - 62) * math.sin(a)), str(q * 20), negro, font=letra("HankenGrotesk-Variable.ttf", 32, 550), anchor="mm")
    d.text((cx, H * 0.62), "VU", negro, font=f2, anchor="mm")
    d.text((cx - (r + 76) * 0.735, cy - (r + 76) * 0.60), "−", negro, font=letra("HankenGrotesk-Variable.ttf", 74, 600), anchor="mm")
    d.text((cx + (r + 76) * 0.735, cy - (r + 76) * 0.60), "+", rojo, font=letra("HankenGrotesk-Variable.ttf", 74, 600), anchor="mm")
    if sudo is not None:                                                         # Sudo, chiquito, saluda desde la esquina
        s = cv2.resize(sudo, (190, 190), interpolation=cv2.INTER_AREA)
        m = Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8))
        i.paste(Image.new("RGB", (190, 190), (54, 47, 78)), (1040, 540), m)
    return i


def tela():
    """La tela de las bocinas: hilos que pasan uno por arriba del otro, cada uno de su gris. (color, relieve)"""
    n, hilos = 1024, 40                                                          # 40 hilos en 5 centímetros; se repite sin costura
    g = np.random.default_rng(11)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) * hilos / n
    cx, cy = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - cx - 0.5, y - cy - 0.5
    arriba = (cx + cy) % 2 == 0                                                  # aquí se ve el hilo que va de pie
    perfil = np.where(arriba, np.sqrt(np.maximum(0, 0.25 - u * u)) * 2, np.sqrt(np.maximum(0, 0.25 - v * v)) * 2)
    lomo = np.where(arriba, np.cos(v * math.pi), np.cos(u * math.pi))            # se hunde al pasar por abajo del otro
    alto = perfil * (0.45 + 0.55 * np.maximum(0, lomo))
    tonos = np.array([[0.36, 0.35, 0.34], [0.27, 0.27, 0.27], [0.47, 0.45, 0.42], [0.20, 0.20, 0.21]], np.float32)
    de_pie, tirado = g.choice(4, (hilos, 3), p=[0.4, 0.3, 0.2, 0.1]), g.choice(4, (hilos, 3), p=[0.4, 0.3, 0.2, 0.1])
    c = np.where(arriba[..., None], tonos[de_pie[cx, cy % 3]], tonos[tirado[cy, cx % 3]])
    # Las fibras de cada hilo, torcidas
    fibra = np.where(arriba, np.sin((u * 5 + v * 2.2) * TAU), np.sin((v * 5 + u * 2.2) * TAU))
    pelusa = cv2.GaussianBlur(np.tile(g.standard_normal((n, n)).astype(np.float32), (1, 1)), (0, 0), 1.0) * 1.6
    c = c * (0.82 + 0.18 * alto + 0.07 * fibra + 0.07 * pelusa)[..., None]
    alto = alto + 0.05 * fibra + 0.03 * pelusa
    return np.clip(c, 0, 1), np.clip(alto / 1.1, 0, 1)


def numeros():
    """Los números del contador, uno debajo del otro: blanco sobre negro, como los de rodillo."""
    w, h = 160, 220
    i = Image.new("L", (w, h * 11), 0)
    d = ImageDraw.Draw(i)
    f = letra("HankenGrotesk-Variable.ttf", 196, 600)
    for n in range(11):
        d.text((w / 2, h * (n + 0.5)), str(n % 10), 255, font=f, anchor="mm")
    return i


def etiqueta():
    """El papel redondo de los carretes; gira con ellos. Alfa: dónde hay papel."""
    n = 1024
    i = Image.new("RGBA", (n * 2, n * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(i)
    c = n
    R = n - 6
    d.ellipse([c - R, c - R, c + R, c + R], (236, 230, 217, 255))
    d.pieslice([c - R, c - R, c + R, c + R], 200, 340, (214, 92, 42, 255))
    d.ellipse([c - R * 0.985, c - R * 0.985, c + R * 0.985, c + R * 0.985], None, (52, 48, 45, 255), 8)
    f = letra("HankenGrotesk-Variable.ttf", 150, 650)
    d.text((c, c - R * 0.76), "andromeda", (247, 241, 230, 255), font=f, anchor="mm")
    f = letra("HankenGrotesk-Variable.ttf", 84, 600)
    d.text((c, c + R * 0.70), "CINTA 1 · METAL", (52, 48, 45, 255), font=f, anchor="mm")
    d.text((c, c + R * 0.83), "9.5 cm/s", (52, 48, 45, 255), font=letra("HankenGrotesk-Variable.ttf", 70, 550), anchor="mm")
    for s in (-1, 1):
        for k in range(4):
            y = c + R * (0.02 + 0.11 * k)
            d.line([(c + s * R * 0.62, y), (c + s * R * 0.90, y)], (150, 142, 130, 255), 5)
    return i.resize((n, n), Image.LANCZOS)


def encoge_luz(luz):
    x = np.maximum(luz.astype(np.float32), 0)
    return (x / (1 + x)) ** (1 / 2.2)


def guarda(ruta, x, calidad):
    x = (np.clip(x, 0, 1) * 255).round().astype(np.uint8)
    if x.ndim == 3:
        x = x[:, :, [2, 1, 0, 3][:x.shape[2]]]
    cv2.imwrite(str(ruta), x, [cv2.IMWRITE_WEBP_QUALITY, calidad])
    print(ruta.name, x.shape, ruta.stat().st_size // 1024, "KB")


# La cámara de modelos/grabadora.py
OJO, MIRA, ABRE = np.array([0.085, -1.0, 0.135]), np.array([0.004, 0.0, 0.001]), math.tan(math.radians(19))


def en_foto(p, ancho):
    a = (MIRA - OJO) / np.linalg.norm(MIRA - OJO)
    u = np.cross(a, [0, 0, 1])
    u /= np.linalg.norm(u)
    d = np.asarray(p) - OJO
    z = d @ a * ABRE
    return [(0.5 + 0.5 * (d @ u) / z) * ancho, (0.5 - 0.5 * (d @ np.cross(u, a)) / z * 16 / 9) * ancho * 9 / 16]


def imprime(foto):
    """Pone lo oscuro sobre el aluminio, en su lugar y con su perspectiva."""
    h, w = foto.shape[:2]
    t = np.asarray(letreros(True).getchannel("A"))
    H, W = t.shape
    x, z = TABLERO[0] / 2, TABLERO[1] / 2
    m = cv2.getPerspectiveTransform(np.float32([[0, 0], [W, 0], [W, H], [0, H]]), np.float32([en_foto(q, w * 3) for q in ((-x, 0, z), (x, 0, z), (x, 0, -z), (-x, 0, -z))]))
    tinta = cv2.resize(cv2.warpPerspective(t, m, (w * 3, h * 3), flags=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return foto * (1 - 0.88 * tinta)[..., None]


def junta(d, destino):
    destino.mkdir(parents=True, exist_ok=True)
    for n in ("tablero", "vacio", "lleno", "focos"):
        x = np.load(d / f"{n}.npy").astype(np.float32)
        if n != "tablero":
            x = cv2.resize(x, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        if n != "focos":
            x = imprime(x)
        guarda(destino / f"{n}.webp", encoge_luz(x), 90)
    cv2.imwrite(str(destino / "numeros.webp"), np.asarray(numeros().resize((80, 1210), Image.LANCZOS)), [cv2.IMWRITE_WEBP_QUALITY, 90])
    e = np.asarray(etiqueta().resize((512, 512), Image.LANCZOS), np.float32) / 255
    guarda(destino / "etiqueta.webp", e, 90)


if __name__ == "__main__":
    salida = Path(sys.argv[1])
    if len(sys.argv) > 2:
        junta(salida, Path(sys.argv[2]))
        sys.exit()
    salida.mkdir(parents=True, exist_ok=True)
    letreros(False).save(salida / "letreros.png")
    caratula(sudo_saluda()).save(salida / "caratula.png")
    etiqueta().save(salida / "etiqueta.png")
    c, h = tela()
    cv2.imwrite(str(salida / "tela.png"), (c[:, :, ::-1] * 255).round().astype(np.uint8))
    cv2.imwrite(str(salida / "tela-alto.png"), (h * 65535).round().astype(np.uint16))
