#!/usr/bin/env python3
"""Lo impreso del tocadiscos: la galleta del disco y las fundas que están sobre la mesa.

    vinilo.py CARPETA             galleta.png, funda-1.png y funda-2.png, para modelos/tocadiscos.py
    vinilo.py CARPETA DESTINO     con las fotos ya tomadas, las imágenes que usa el fondo

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

LETRAS = Path(__file__).resolve().parents[2] / "system_files/usr/share/fonts/andromeda"
CREMA, TINTA, OCRE, OXIDO, PINO, HUESO = "#e8dabb", "#3a2114", "#cf9440", "#a9492a", "#2f5a5c", "#f3ead4"
G = 3       # se dibuja al triple y se achica


def letra(nombre, t):
    return ImageFont.truetype(str(LETRAS / nombre), round(t * G))


def escribe(d, x, y, texto, f, color, aire=0.0, ancla="mm"):
    """Texto con las letras separadas a mano."""
    if not aire:
        return d.text((x * G, y * G), texto, font=f, fill=color, anchor=ancla)
    ancho = [f.getlength(c) for c in texto]
    total = sum(ancho) + aire * G * (len(texto) - 1)
    q = x * G - total / 2
    for c, w in zip(texto, ancho):
        d.text((q, y * G), c, font=f, fill=color, anchor="lm")
        q += w + aire * G


def imprime(i, lado, semilla, grano=5.0, gasto=0.5):
    """Tinta sobre cartón: grano, un poco de tinta que no prendió y orillas gastadas."""
    a = cv2.resize(np.asarray(i.convert("RGB")), (lado, lado), interpolation=cv2.INTER_AREA).astype(np.float32)
    g = np.random.default_rng(semilla)
    n = cv2.GaussianBlur(g.standard_normal((lado, lado)).astype(np.float32), (0, 0), 0.8)
    m = cv2.resize(g.standard_normal((lado // 24, lado // 24)).astype(np.float32), (lado, lado), interpolation=cv2.INTER_CUBIC)
    a += (n * grano * 1.6 + m * grano * 0.5)[:, :, None]
    y, x = np.mgrid[0:lado, 0:lado] / (lado - 1) * 2 - 1
    orilla = np.maximum(abs(x), abs(y))
    f = np.clip((orilla - 0.975) / 0.025, 0, 1) * np.clip(0.5 + m * 0.5, 0, 1) * gasto
    a = a * (1 - f[:, :, None]) + np.array([222, 208, 180]) * f[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def galleta(lado=1024):
    n = lado
    i = Image.new("RGB", (n * G, n * G), CREMA)
    d = ImageDraw.Draw(i)
    c = n / 2

    def circulo(r, color, x=c, y=c, **k):
        d.ellipse([(x - r) * G, (y - r) * G, (x + r) * G, (y + r) * G], fill=color, **k)

    # El sol que se asoma, en franjas: es lo que se ve dar la vuelta
    for r, color in ((512, OXIDO), (452, OCRE), (392, HUESO), (346, PINO), (286, CREMA), (240, OCRE), (178, OXIDO)):
        circulo(r, color)
    d.rectangle([0, c * G, n * G, n * G], fill=CREMA)
    d.rectangle([0, (c - 3) * G, n * G, (c + 3) * G], fill=TINTA)
    slab, chica = "AlfaSlabOne-Regular.ttf", "CourierPrime-Bold.ttf"
    escribe(d, c, 672, "ANDROMEDA", letra(slab, 96), TINTA, 3)
    escribe(d, c, 760, "LINO Y CUERO", letra(chica, 50), OXIDO, 7)
    escribe(d, 226, 578, "LADO A", letra(chica, 38), TINTA, 2)
    escribe(d, 772, 578, "33", letra(slab, 50), TINTA, 1)
    escribe(d, 838, 576, "1/3", letra(chica, 34), TINTA, -4)
    escribe(d, c, 836, "ESTÉREO", letra(chica, 36), TINTA, 9)
    escribe(d, c, 892, "ARCANA 001", letra(chica, 30), TINTA, 4)
    d.ellipse([12 * G, 12 * G, (n - 12) * G, (n - 12) * G], outline=TINTA, width=3 * G)
    return imprime(i, lado, 4, 4.0, 0)


def funda_sol(lado=1024):
    n = lado
    i = Image.new("RGB", (n * G, n * G), HUESO)
    d = ImageDraw.Draw(i)
    x, y = 610, 640
    for r, color in ((560, PINO), (478, HUESO), (440, OCRE), (350, OXIDO), (258, HUESO), (222, TINTA)):
        d.ellipse([(x - r) * G, (y - r) * G, (x + r) * G, (y + r) * G], fill=color)
    d.rectangle([0, y * G, n * G, n * G], fill=HUESO)
    for k in range(5):
        a = y + 22 + k * 24
        d.rectangle([(x - 560 + k * 62) * G, a * G, (x + 560 - k * 62) * G, (a + 9 - k) * G], fill=(PINO, OXIDO, OCRE, OXIDO, PINO)[k])
    d.ellipse([140 * G, 92 * G, 214 * G, 166 * G], fill=OXIDO)
    escribe(d, 70, 872, "Andromeda", letra("AlfaSlabOne-Regular.ttf", 128), TINTA, 0, "lm")
    escribe(d, 76, 962, "Lino y cuero", letra("CourierPrime-Bold.ttf", 48), OXIDO, 0, "lm")
    return imprime(i, lado, 11, 5.0, 0.8)


def funda_noche(lado=1024):
    n = lado
    i = Image.new("RGB", (n * G, n * G), "#1f3a40")
    d = ImageDraw.Draw(i)
    x, y = 512, 430
    for k in range(48):
        a = math.tau * k / 48
        r0, r1 = 236, 900
        w = math.tau / 48 * 0.23
        d.polygon([((x + r * math.cos(a + s * w)) * G, (y + r * math.sin(a + s * w)) * G) for r, s in ((r0, -1), (r1, -1), (r1, 1), (r0, 1))], fill=OCRE if k % 2 else "#5f7f7a")
    d.ellipse([(x - 210) * G, (y - 210) * G, (x + 210) * G, (y + 210) * G], fill=HUESO)
    d.ellipse([(x - 120) * G, (y - 228) * G, (x + 256) * G, (y + 148) * G], fill="#1f3a40")
    d.rectangle([0, 824 * G, n * G, n * G], fill=HUESO)
    escribe(d, 512, 902, "MÚSICA LENTA", letra("AlfaSlabOne-Regular.ttf", 92), "#1f3a40", 6)
    escribe(d, 512, 978, "para las noches largas", letra("CourierPrime-Bold.ttf", 40), OXIDO, 2)
    return imprime(i, lado, 23, 5.0, 0.8)


def encoge_luz(luz):
    """La misma de modelos/comun.py: luz sin tope, de 0 a 1."""
    x = np.maximum(luz.astype(np.float32), 0)
    return (x / (1 + x)) ** (1 / 2.2)


def guarda(ruta, x, calidad):
    x = (np.clip(x, 0, 1) * 255).round().astype(np.uint8)
    if x.ndim == 3:
        x = x[:, :, [2, 1, 0, 3][:x.shape[2]]]
    cv2.imwrite(str(ruta), x, [cv2.IMWRITE_WEBP_QUALITY, calidad])
    print(ruta.name, x.shape, ruta.stat().st_size // 1024, "KB")


def junta(carpeta, destino, columnas=9):
    destino.mkdir(parents=True, exist_ok=True)
    x = np.load(carpeta / "crudo.npz")
    guarda(destino / "mesa.webp", encoge_luz(x["foto"]), 90)
    h, w = x["foto"].shape[:2]
    # La luz que llega cambia despacio: con la mitad basta. Lo de encima necesita su orilla.
    llega = x["llega"].astype(np.float32)
    hay = (llega.max(2) > 1e-4).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    lleno, v = llega.copy(), hay
    for _ in range(10):                                                         # un poco más allá de la orilla, para que no se oscurezca
        g = cv2.dilate(v, k)
        s = cv2.blur(lleno * v[:, :, None], (9, 9)) / np.maximum(cv2.blur(v.astype(np.float32), (9, 9)), 1e-4)[:, :, None]
        lleno = np.where((g > v)[:, :, None], s, lleno)
        v = g
    guarda(destino / "llega.webp", encoge_luz(cv2.resize(lleno, (w // 2, h // 2), interpolation=cv2.INTER_AREA)), 88)
    guarda(destino / "encima.webp", x["encima"].astype(np.float32), 101)
    galleta = np.asarray(Image.open(carpeta / "galleta.png").resize((768, 768), Image.LANCZOS), np.float32) / 255
    guarda(destino / "galleta.webp", galleta, 88)
    fotos = [np.load(f).astype(np.float32) for f in sorted(carpeta.glob("figurin-*.npy"))]
    if fotos:
        filas = -(-len(fotos) // columnas)
        n = fotos[0].shape[0]
        hoja = np.zeros((filas * n, columnas * n, 4), np.float32)
        for i, f in enumerate(fotos):
            a = f[:, :, 3:]
            c = np.where(a > 1e-3, encoge_luz(f[:, :, :3] / np.maximum(a, 1e-3)), 0)
            hoja[i // columnas * n:(i // columnas + 1) * n, i % columnas * n:(i % columnas + 1) * n] = np.dstack([c, np.clip(a, 0, 1)])
        guarda(destino / "sudo.webp", hoja, 90)


if __name__ == "__main__":
    salida = Path(sys.argv[1])
    if len(sys.argv) > 2:
        junta(salida, Path(sys.argv[2]))
        sys.exit()
    salida.mkdir(parents=True, exist_ok=True)
    galleta().save(salida / "galleta.png")
    funda_sol().save(salida / "funda-1.png")
    funda_noche().save(salida / "funda-2.png")
