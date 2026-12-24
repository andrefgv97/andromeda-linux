#!/usr/bin/env python3
"""Las fotos del sistema sobre una mesa de luz: cinco tiras de diapositiva y una lupa encima del Cubo.

    python3 assets/fotos/mesa.py "Andromeda Linux 0.3" "24 dic 2026"

Junta las quince fotos de esta carpeta (salen de la prueba en la máquina virtual) en mesa-de-luz.jpg, la imagen de
las notas de cada versión. Necesita numpy, OpenCV, Pillow y cairocffi. Tarda unos segundos.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: Apache-2.0
"""

import math
import sys
from pathlib import Path

import cairocffi as cairo
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
LETRAS = AQUI.parent.parent / "system_files/usr/share"
W, H, ARRIBA, ENTRE = 2400, 3300, 236, 22
FA, FB = 680, 383                         # el cuadro
PASO, SEP, ORILLA = 88, 24, 96            # las perforaciones, lo que hay entre cuadros, y la orilla de la película
LARGO, ALTO = 3 * (FA + SEP) + SEP + 40, FB + 2 * ORILLA
TIRAS = (("escritorio", "lino", "cristal"), ("metal", "cuero", "consola"), ("repisa", "cubo", "constelaciones"),
         ("estudio", "papel", "juegos"), ("phantom", "cabinas", "suena"))
GIROS, CORRIDAS = (-.35, .42, 0, -.3, .38), (0, -26, 12, 22, -14)
CX, CY, R, ARO, AUMENTO = 1262, ARRIBA + 2 * (ALTO + ENTRE) + ALTO // 2 - 6, 430, 66, 1.62    # la lupa
AMBAR, HUESO, TINTA = (66, 176, 255), (230, 228, 225), (60, 28, 34)                            # en BGR
azar = np.random.default_rng(33)


def letra(nombre, px):
    return ImageFont.truetype(next(LETRAS.rglob(nombre)), px)


def grano(alto, ancho, grueso, fuerza):
    n = azar.normal(0, 1, (alto // grueso + 2, ancho // grueso + 2)).astype(np.float32)
    return cv2.resize(n, (ancho, alto), interpolation=cv2.INTER_CUBIC) * fuerza


def borroso(que, cuanto):
    return cv2.GaussianBlur(que, (0, 0), cuanto)


def recorte(superficie, alto, ancho):
    return np.frombuffer(bytes(superficie.get_data()), np.uint8).reshape(alto, superficie.get_stride())[:, :ancho].astype(np.float32) / 255


# ── La mesa: vidrio opalino con la luz atrás, un poco más viva al centro, y su polvo ──
def mesa():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    lejos = np.sqrt(((x - W * .5) / (W * .72)) ** 2 + ((y - H * .47) / (H * .66)) ** 2)
    luz = 252 - 34 * np.clip(lejos, 0, 1.4) ** 2.4
    vidrio = np.dstack([luz * c for c in (.985, .992, 1.0)]) + (grano(H, W, 90, 1.3) + grano(H, W, 3, .9) + grano(H, W, 1, .8))[..., None]
    polvo = np.zeros((H, W), np.float32)
    for _ in range(70):
        cv2.circle(polvo, (int(azar.integers(W)), int(azar.integers(H))), int(azar.integers(1, 3)), float(azar.uniform(.15, .5)), -1, cv2.LINE_AA)
    for _ in range(9):                    # pelusas
        rumbo, p = azar.uniform(0, 6.28), np.array([azar.uniform(0, W), azar.uniform(0, H)])
        puntos = [p.copy()]
        for _ in range(26):
            rumbo += azar.normal(0, .28)
            p = p + 7 * np.array([math.cos(rumbo), math.sin(rumbo)])
            puntos.append(p.copy())
        cv2.polylines(polvo, [np.int32(puntos)], False, .28, 1, cv2.LINE_AA)
    return np.clip(vidrio * (1 - .55 * borroso(polvo, .7)[..., None]), 0, 255)


# ── La película ──
def tira(n, e):
    """El color y la opacidad de una tira, `e` veces más grande."""
    largo, alto = LARGO * e, ALTO * e
    lienzo = cairo.ImageSurface(cairo.FORMAT_A8, largo, alto)
    c = cairo.Context(lienzo)
    c.scale(e, e)
    c.rectangle(0, 0, LARGO, ALTO)
    c.fill()
    c.set_operator(cairo.OPERATOR_CLEAR)
    corre, a, b, r = 26 + (n * 31) % 40, 40, 44, 9
    for i in range(-1, LARGO // PASO + 2):
        for y in (30, ALTO - 30 - b):
            x = corre + i * PASO
            c.new_sub_path()
            for px, py, desde in ((x + a - r, y + r, -.5), (x + a - r, y + b - r, 0), (x + r, y + b - r, .5), (x + r, y + r, 1)):
                c.arc(px, py, r, desde * math.pi, (desde + .5) * math.pi)
            c.close_path()
            c.fill()
    opaco = recorte(lienzo, alto, largo)

    base = np.full((alto, largo, 3), (15, 13, 16), np.float32) + (grano(alto, largo, 40 * e, 1.2) + grano(alto, largo, e, 1.1))[..., None]
    base += np.linspace(6.3, 0, alto)[:, None, None]
    impreso = Image.new("RGB", (largo, alto))
    d, chica = ImageDraw.Draw(impreso), letra("B612-Bold.ttf", 19 * e)
    for k, foto in enumerate(TIRAS[n]):
        x0, num = SEP + 20 + k * (FA + SEP), n * 3 + k + 1
        f = cv2.resize(cv2.imread(str(AQUI / f"{foto}.jpg")), (FA * e, FB * e), interpolation=cv2.INTER_AREA).astype(np.float32)
        f = 255 * np.power(f / 255, .86)  # la luz la atraviesa: se ve más viva
        orilla = np.zeros((FB * e, FA * e), np.float32)
        cv2.rectangle(orilla, (5 * e, 5 * e), ((FA - 6) * e, (FB - 6) * e), 1, -1)
        orilla = borroso(orilla, 1.6 * e)[..., None]
        zona = base[ORILLA * e:(ORILLA + FB) * e, x0 * e:(x0 + FA) * e]
        zona[:] = zona * (1 - orilla) + (f + grano(FB * e, FA * e, e, 2.2)[..., None]) * orilla
        for x, y, dice in ((14, 4, f"› {num}"), (FA // 2 - 30, 4, "ANDROMEDA  45"), (14, ALTO - 25, f"› {num}"), (FA // 2 + 40, ALTO - 25, f"{num}A")):
            d.text(((x0 + x) * e, y * e), dice, font=chica, fill=AMBAR[::-1])
    t = np.asarray(impreso).astype(np.float32)[..., ::-1]
    base += t * .92 + borroso(t, 5 * e) * .5
    huecos = 1 - opaco                    # la luz de la mesa se derrama un poco alrededor de cada perforación
    base += ((borroso(huecos, 5 * e) * 60 + borroso(huecos, 16 * e) * 34) * opaco)[..., None] * np.array([.92, .97, 1.0], np.float32)
    canto = borroso(np.pad(np.ones((alto - 4, largo - 4), np.float32), 2), 1.2 * e)
    return np.clip(base, 0, 255), opaco * canto


def encima(hoja, color, opaco, sombra):
    hoja = hoja * (1 - np.clip(sombra, 0, .85) * (1 - opaco))[..., None]
    return hoja * (1 - opaco[..., None]) + np.clip(color, 0, 255) * opaco[..., None]


def con_tiras(hoja, cuales, e=1, desde=(0, 0)):
    """Pone las tiras sobre un pedazo de la mesa, `e` veces más grande y que empieza en `desde`."""
    alto, ancho = hoja.shape[:2]
    for n in cuales:
        color, opaco = tira(n, e)
        m = cv2.getRotationMatrix2D((LARGO * e / 2, ALTO * e / 2), GIROS[n], 1)
        m[0, 2] += (W / 2 + CORRIDAS[n] - desde[0] - LARGO / 2) * e
        m[1, 2] += (ARRIBA + n * (ALTO + ENTRE) - desde[1]) * e
        color = cv2.warpAffine(color, m, (ancho, alto), flags=cv2.INTER_CUBIC)
        opaco = np.clip(cv2.warpAffine(opaco, m, (ancho, alto)), 0, 1)
        hoja = encima(hoja, color, opaco, borroso(np.roll(opaco, 7 * e, axis=0), 9 * e) * .34 + borroso(opaco, 3 * e) * .22)
    return hoja


# ── La etiqueta: cinta de papel, escrita con plumón ──
def cinta(hoja, texto, giro, x, y, w, h, px):
    lienzo = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
    c = cairo.Context(lienzo)
    c.move_to(6, 3)
    for i in range(16):                   # arrancada a mano: los dos lados salen dentados
        c.line_to(w - 8 + (4 if i % 2 else -3) + azar.uniform(-2, 2), 3 + i * (h - 6) / 15)
    for i in range(15, -1, -1):
        c.line_to(6 + (4 if i % 2 else -3) + azar.uniform(-2, 2), 3 + i * (h - 6) / 15)
    c.close_path()
    c.fill()
    fibra = cv2.resize(azar.normal(0, 4, (h, max(2, w // 60))).astype(np.float32), (w, h))
    color = np.full((h, w, 3), (164, 211, 232), np.float32) + (grano(h, w, 2, 3.2) + fibra)[..., None]
    escrito = Image.new("L", (w, h))
    ImageDraw.Draw(escrito).text((w / 2, h / 2 + 2), texto, font=letra("PermanentMarker-Regular.ttf", px), fill=255, anchor="mm")
    t = np.asarray(escrito).astype(np.float32)[..., None] / 255 * (.9 + grano(h, w, 3, .05)[..., None])
    color = color * (1 - t) + np.array(TINTA, np.float32) * t
    m = cv2.getRotationMatrix2D((w / 2, h / 2), giro, 1)
    m[0, 2] += x - w / 2
    m[1, 2] += y - h / 2
    opaco = np.clip(cv2.warpAffine(recorte(lienzo, h, w), m, (W, H)), 0, 1) * .97
    return encima(hoja, cv2.warpAffine(color, m, (W, H), flags=cv2.INTER_CUBIC), opaco, borroso(np.roll(opaco, 5, axis=0), 6) * .3)


# ── La lupa, sobre el Cubo ──
def lupa(hoja):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = x - CX, y - CY
    d = np.sqrt(dx * dx + dy * dy)
    fuera, dentro = np.clip(R + ARO - d + .5, 0, 1), np.clip(R - d + .5, 0, 1)
    sombra = borroso(np.roll(fuera, (44, 22), axis=(0, 1)), 34) * .5 + borroso(np.roll(fuera, 8, axis=0), 7) * .4

    # Lo que se ve por el vidrio se dibuja aparte, al doble, para que de veras se vea más.
    e, lado, ox, oy = 2, 900, CX - 34 - 450, CY - 450
    cerca = con_tiras(np.full((lado * e, lado * e, 3), (247, 249, 251), np.float32), (1, 2, 3), e, (ox, oy))
    q = np.clip(d / R, 0, 1)
    dobla = (1 / AUMENTO) * (1 + .20 * q ** 2 + .34 * q ** 6)         # el vidrio dobla más en la orilla
    vidrio = np.empty((H, W, 3), np.float32)
    for canal, abre in enumerate((1.006, 1.0, .994)):                  # y separa un poquito los colores
        vidrio[..., canal] = cv2.remap(cerca[..., canal].astype(np.float32), (450 + dx * dobla * abre) * e, (450 + dy * dobla * abre) * e, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    vidrio *= (1 - .5 * q ** 9)[..., None]

    def disco(cx, cy, r, suave):
        return borroso(np.clip(r - np.sqrt((x - cx) ** 2 + (y - cy) ** 2) + .5, 0, 1).astype(np.float32), suave)

    brillo = borroso((np.clip(disco(CX, CY, R - 20, 5) - disco(CX + 46, CY + 60, R - 8, 12), 0, 1) * (dy < 40)).astype(np.float32), 6)
    vidrio += (255 - vidrio) * (brillo * .30)[..., None]
    abajo = np.clip(disco(CX, CY, R - 14, 4) - disco(CX - 26, CY - 36, R - 4, 9), 0, 1)
    vidrio += (255 - vidrio) * (abajo * .16)[..., None] * np.array([1, .95, .85], np.float32)

    # El aro: aluminio anodizado, torneado en círculos y con el canto moleteado.
    t, giro = np.clip((d - R) / ARO, 0, 1), np.arctan2(dy, dx)
    de_frente = (dx * -.55 + dy * -.83) / np.maximum(d, 1)
    cara = (t > .2) & (t < .70)
    reflejo = np.abs(np.cos(giro - math.radians(-124)))
    gris = 34 + np.where(cara, reflejo ** 26 * 120 + reflejo ** 5 * 26 + np.abs(np.cos(giro - math.radians(-20))) ** 60 * 26, 0)
    gris += np.where(t <= .2, 26 + 150 * np.clip(-de_frente, 0, 1) ** 1.5 + 22 * np.clip(de_frente, 0, 1), 0)
    gris += np.where(t >= .70, (.5 + .5 * np.sin(giro * 232)) ** 2 * (24 + 120 * np.clip(de_frente, 0, 1) ** 1.2) * (1 - .55 * (t - .70) / .30) - 14, 0)
    for corte in (.2, .70):
        gris -= 26 * np.exp(-((t - corte) / .012) ** 2)
    gris += 34 * np.exp(-((t - .235) / .012) ** 2) * np.clip(de_frente + .3, 0, 1)
    torno = cv2.GaussianBlur(azar.normal(0, 1, (1, 700)).astype(np.float32), (0, 0), 1)[0]
    gris += np.where(cara, torno[np.clip((t * 699).astype(int), 0, 699)] * 9, 0)

    hoja = hoja * (1 - np.clip(sombra, 0, .8) * (1 - fuera))[..., None]
    hoja = hoja * (1 - dentro[..., None]) + np.clip(vidrio, 0, 255) * dentro[..., None]
    metal = (fuera * (1 - dentro))[..., None]
    hoja = hoja * (1 - metal) + np.clip(np.dstack([gris * 1.05, gris, gris * .98]), 0, 255) * metal
    hoja = grabado(hoja, "SUDO ÓPTICA", 23, -90)
    return grabado(hoja, "8×   ƒ/33⅓", 21, 90)


def grabado(hoja, texto, px, donde):
    """Letra por letra, a lo largo del aro. Abajo van de cabeza, para leerse de pie."""
    fuente, radio, lado = letra("B612-Bold.ttf", px), R + ARO * .45, 1 if donde < 0 else -1
    anchos = [fuente.getlength(c) + 5 for c in texto]
    va, capa = -sum(anchos) / 2, Image.new("L", (W, H))
    for c, ancho in zip(texto, anchos):
        a = math.radians(donde) + (va + ancho / 2) / radio * lado
        va += ancho
        sola = Image.new("L", (90, 90))
        ImageDraw.Draw(sola).text((45, 45), c, font=fuente, fill=255, anchor="mm")
        sola = sola.rotate(-math.degrees(a) - 90 * lado, resample=Image.Resampling.BICUBIC)
        capa.paste(255, (round(CX + radio * math.cos(a) - 45), round(CY + radio * math.sin(a) - 45)), sola)
    m = np.asarray(capa).astype(np.float32)[..., None] / 255 * .88
    return hoja * (1 - m) + np.array(HUESO, np.float32) * m


def main():
    titulo, fecha = (sys.argv[1:] + ["Andromeda Linux", ""])[:2] if len(sys.argv) > 1 else ("Andromeda Linux", "")
    hoja = con_tiras(mesa(), range(len(TIRAS)))
    hoja = cinta(hoja, titulo, -.9, 660, 122, 1010, 122, 74)
    if fecha:
        hoja = cinta(hoja, fecha, 1.1, 1960, 124, 520, 96, 54)
    hoja = lupa(hoja) + grano(H, W, 1, 1.1)[..., None]
    hoja = cv2.resize(np.clip(hoja, 0, 255).astype(np.uint8), (1800, 2475), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(AQUI / "mesa-de-luz.jpg"), hoja, [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == "__main__":
    main()
