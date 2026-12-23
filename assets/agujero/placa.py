"""El tablero de Agujero Negro: una rebanada de meteorito de hierro, pulida y grabada con ácido.

Al enfriarse durante millones de años dentro de un asteroide, el hierro y el níquel crecen en
láminas cruzadas (figuras de Widmanstätten): no hay dos iguales y no se dan en la Tierra. Cada
familia de láminas brilla con la luz en un ángulo distinto; por eso, además de la foto, se
guarda a qué familia pertenece cada punto y placa.frag las enciende al mover la luz.

    placa.webp   la rebanada, con su costra negra de haber cruzado la atmósfera
    caras.webp   rojo, verde y azul: las tres familias
    hueco.webp   un hueco fresado en la placa, con obsidiana adentro: ahí van los textos. Se
                 estira por partes: 24 puntos de orilla y un centro que se repite sin costura
    chapa.webp   una chapita de acero satinado, para grabarle letras que se lean

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import sys
from pathlib import Path

import cv2
import numpy as np

from cielo import nube, suave

ANCHO, ALTO = 744, 1728                        # 465 × 1080 puntos, a 1.6
ANGULOS = np.radians([14.0, 71.0, 131.0])


def pendiente(alto):
    """Cuánto sube la superficie hacia la derecha y hacia abajo."""
    alto = alto.astype(np.float32)
    return cv2.Sobel(alto, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(alto, cv2.CV_32F, 0, 1, ksize=3) / 8


def laminas(azar):
    """Láminas largas y angostas, de la más grande a la más chica; la que llega después se detiene donde ya hay otra."""
    quien = np.zeros((ALTO, ANCHO), np.int32)
    familia = np.full((ALTO, ANCHO), 3, np.uint8)
    tamanos = sorted(((azar.lognormal(5.3, 0.55), azar.uniform(9, 25)) for _ in range(2300)), key=lambda t: -t[0] * t[1])
    # Las familias se agrupan: hay zonas donde manda una.
    mapas = [cv2.resize(nube(108, 48, 5, 3, azar, octavas=2), (ANCHO, ALTO), interpolation=cv2.INTER_CUBIC) for _ in range(3)]
    n = 0
    for largo, grueso in tamanos:
        x, y = azar.uniform(-40, ANCHO + 40), azar.uniform(-40, ALTO + 40)
        ix, iy = int(np.clip(x, 0, ANCHO - 1)), int(np.clip(y, 0, ALTO - 1))
        if quien[iy, ix]:
            continue
        k = int(np.argmax([m[iy, ix] + azar.uniform(0, 0.75) for m in mapas]))
        a = ANGULOS[k] + azar.normal(0, 0.012)
        c, s = np.cos(a), np.sin(a)
        t = np.linspace(-1, 1, 15)
        filo = (1 - np.abs(t) ** 5) * grueso / 2
        arriba = filo * (1 + azar.normal(0, 0.10, 15))
        abajo = -filo * (1 + azar.normal(0, 0.10, 15))
        px = np.concatenate([t * largo / 2, t[::-1] * largo / 2])
        py = np.concatenate([arriba, abajo[::-1]])
        puntos = np.stack([x + px * c - py * s, y + px * s + py * c], axis=1)
        x0, y0 = np.floor(puntos.min(0)).astype(int) - 1
        x1, y1 = np.ceil(puntos.max(0)).astype(int) + 2
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, ANCHO), min(y1, ALTO)
        if x1 <= x0 or y1 <= y0:
            continue
        mascara = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.fillPoly(mascara, [np.round((puntos - (x0, y0)) * 16).astype(np.int32)], 1, shift=4)
        n += 1
        libre = (mascara > 0) & (quien[y0:y1, x0:x1] == 0)
        quien[y0:y1, x0:x1][libre] = n
        familia[y0:y1, x0:x1][libre] = k
    return quien, familia, n


def rayado(angulo, azar, fino=0.9, largo=46):
    """Rayitas en una sola dirección: ruido arrastrado."""
    r = azar.random((ALTO, ANCHO), np.float32)
    nucleo = np.zeros((largo, largo), np.float32)
    c = (largo - 1) / 2
    cv2.line(nucleo, tuple(int(round((c - np.cos(angulo) * c) * 16)) if e == 0 else int(round((c - np.sin(angulo) * c) * 16)) for e in (0, 1)),
             tuple(int(round((c + np.cos(angulo) * c) * 16)) if e == 0 else int(round((c + np.sin(angulo) * c) * 16)) for e in (0, 1)), 1.0, 1, cv2.LINE_AA, 4)
    r = cv2.filter2D(r, -1, nucleo / nucleo.sum(), borderType=cv2.BORDER_REFLECT)
    r = cv2.GaussianBlur(r, (0, 0), fino)
    return (r - r.mean()) / r.std()


def hacer():
    azar = np.random.default_rng(1836)         # el año de Gibeon
    quien, familia, n = laminas(azar)
    tono = azar.normal(0, 1, n + 1).astype(np.float32)[quien]
    lisa = quien > 0
    y, x = np.mgrid[0:ALTO, 0:ANCHO].astype(np.float32)

    # Relieve: el ácido come la lámina y deja en alto el filo de níquel que la rodea.
    orilla = np.zeros((ALTO, ANCHO), np.uint8)
    orilla[:, 1:] |= (quien[:, 1:] != quien[:, :-1]).astype(np.uint8)
    orilla[1:, :] |= (quien[1:, :] != quien[:-1, :]).astype(np.uint8)
    filo = cv2.GaussianBlur(orilla.astype(np.float32), (0, 0), 0.75)
    filo /= filo.max()
    ancho_filo = cv2.GaussianBlur(orilla.astype(np.float32), (0, 0), 2.4)
    menudo = nube(ALTO, ANCHO, 220, 96, azar, octavas=2)
    rayas = np.zeros((ALTO, ANCHO), np.float32)
    for k, a in enumerate(ANGULOS):
        r = rayado(a + np.radians(37), azar)
        rayas = np.where(familia == k, r, rayas)
    alto = 1.5 * filo + 0.10 * menudo + 0.035 * rayas * lisa + (1 - lisa) * 0.55 * menudo
    alto += 9.0 * nube(ALTO, ANCHO, 7, 3, azar, octavas=2)     # el pulido no es perfecto: ondula apenas
    gx, gy = pendiente(alto)
    luz = np.clip(0.5 - 0.62 * gx - 0.80 * gy, 0, 1.3)

    base = 0.42 + 0.050 * tono * lisa + 0.030 * rayas * lisa + 0.13 * filo
    base = np.where(lisa, base, 0.30 + 0.16 * menudo) + 0.10 * filo - 0.05 * ancho_filo
    base = base * (0.45 + 1.10 * luz)
    # Reflejo ancho del cuarto, de lado a lado.
    base *= 0.90 + 0.22 * np.exp(-(((x * 0.86 + y * 0.42) - 560) / 270) ** 2) + 0.12 * np.exp(-(((x * 0.86 + y * 0.42) - 1130) / 190) ** 2)
    gris = np.clip(base, 0.03, 1.25)
    # Hierro: apenas frío; el níquel, apenas cálido. Aquí y allá, un dejo de óxido viejo.
    rgb = gris[..., None] * np.array([0.945, 0.945, 1.0], np.float32)
    rgb += (filo * 0.055)[..., None] * np.array([1.0, 0.90, 0.72], np.float32)
    oxido = suave(0.70, 0.98, nube(ALTO, ANCHO, 9, 4, azar, octavas=5)) * (0.35 + 0.65 * menudo)
    rgb = rgb * (1 - 0.42 * oxido[..., None]) + (oxido * 0.42)[..., None] * gris[..., None] * np.array([0.92, 0.56, 0.36], np.float32)

    # La orilla izquierda: rota, irregular, y con la costra de cuando cruzó la atmósfera.
    yy = np.arange(ALTO, dtype=np.float32)
    def vaiven(celdas, semilla):
        r = np.random.default_rng(semilla)
        return cv2.resize(r.random((celdas, 1), np.float32) - 0.5, (1, ALTO), interpolation=cv2.INTER_CUBIC)[:, 0]
    corte = 26 + 26 * vaiven(9, 5) + 17 * vaiven(26, 6) + 7 * vaiven(80, 7)
    d = x - corte[:, None]                       # cuánto falta para la orilla
    d = d * (1 / np.sqrt(1 + np.gradient(corte)[:, None] ** 2))
    tapa = np.clip(d + 0.5, 0, 1)
    hoyos = nube(ALTO, ANCHO, 120, 52, azar, octavas=3)
    limite = 20 + 9 * (nube(ALTO, ANCHO, 60, 26, azar, octavas=3) - 0.5)
    costra = suave(3.5, -3.5, d - limite)
    # La costra se redondea hacia atrás: su luz sale de esa curva y de sus burbujas.
    perfil = np.sqrt(np.clip(1 - (1 - np.clip(d / limite, 0, 1)) ** 2, 0, 1)) * 15 + 3.2 * hoyos
    cx, cy = pendiente(perfil)
    largo = np.sqrt(cx**2 + cy**2 + 1)
    difusa = np.clip((-0.55 * -cx - 0.62 * cy + 0.56) / largo, 0, 1)
    espejo = np.clip((-0.42 * -cx - 0.48 * cy + 0.77) / largo, 0, 1) ** 26
    negra = (0.030 + 0.115 * difusa * (0.5 + hoyos))[..., None] * np.array([1.0, 0.90, 0.86], np.float32) + (espejo * 0.16)[..., None]
    # Y un bisel brillante donde empieza lo pulido.
    bisel = np.exp(-((d - limite - 4.5) / 1.5) ** 2) * 0.42
    sombra = 1 - 0.55 * np.exp(-np.clip(d - limite, 0, None) / 10)
    rgb = rgb * sombra[..., None] + bisel[..., None]
    rgb = rgb * (1 - costra[..., None]) + negra * costra[..., None]

    caras = np.dstack([(familia == k) * np.clip(0.62 + 0.20 * tono, 0.1, 1.0) for k in range(3)]).astype(np.float32)
    caras *= (1 - costra)[..., None]
    caras = cv2.GaussianBlur(caras, (0, 0), 0.7)
    return np.clip(rgb, 0, 1), tapa, caras


def hueco():
    """Vidrio volcánico al fondo de un corte: la pared de arriba da sombra y la de abajo recoge luz."""
    azar = np.random.default_rng(9)
    lado, orilla = 352, 48                       # al doble
    centro = lado - 2 * orilla
    yy, xx = np.mgrid[0:lado, 0:lado].astype(np.float32)
    # Vetas de flujo, periódicas en el centro para que se repitan.
    def onda(fx, fy, fase):
        return np.sin(2 * np.pi * (fx * xx + fy * yy) / centro + fase)
    torcido = 0.9 * onda(1, 2, 0.4) + 0.6 * onda(2, -1, 1.9) + 0.35 * onda(3, 4, 4.0)
    vetas = 0.5 + 0.5 * np.sin(2 * np.pi * (3 * yy + 1 * xx) / centro + 1.5 * torcido)
    finas = 0.5 + 0.5 * np.sin(2 * np.pi * (11 * yy + 4 * xx) / centro + 2.6 * torcido)
    brillo = 0.60 * vetas**3 + 0.40 * finas**2
    base = np.array([0.036, 0.030, 0.062], np.float32) + brillo[..., None] * np.array([0.030, 0.026, 0.050], np.float32)
    base += (azar.random((lado, lado), np.float32)[..., None] - 0.5) * 0.010
    # La forma: esquinas redondas y las paredes del corte.
    r = 26.0
    q = np.stack([np.abs(xx + 0.5 - lado / 2), np.abs(yy + 0.5 - lado / 2)], -1) - (lado / 2 - 3) + r
    d = -(np.hypot(*np.moveaxis(np.maximum(q, 0), -1, 0)) + np.minimum(q.max(-1), 0) - r)      # hacia adentro
    tapa = np.clip(d + 0.5, 0, 1)
    gy, gx = np.gradient(cv2.GaussianBlur(d.astype(np.float32), (0, 0), 1.5))
    pared = np.exp(-((d - 2.2) / 1.9) ** 2)
    mira = np.clip(0.80 * -gy + 0.35 * -gx, -1, 1)          # 1 donde la pared ve hacia la luz: abajo y a la derecha
    color = base * (0.42 + 0.58 * suave(0, 26, d + 10 * (yy / lado)))[..., None]
    color += (pared * np.clip(mira, 0, 1) * 0.62)[..., None] * np.array([0.92, 0.92, 1.0], np.float32)
    color *= (1 - 0.75 * pared * np.clip(-mira, 0, 1))[..., None]
    alfa = tapa * np.where(d < 5, 1.0, 0.93)
    # Un filo de luz por fuera, abajo: el borde pulido del corte.
    fuera = np.exp(-((d + 1.0) / 1.1) ** 2) * np.clip(mira, 0, 1) * 0.55
    alfa_f = np.clip(fuera * (1 - tapa) + alfa, 0, 1)
    color = np.where((tapa < 1)[..., None], color * tapa[..., None] + (1 - tapa)[..., None] * 0.95, color)
    return np.clip(color, 0, 1), alfa_f


def chapa():
    """Acero cepillado a lo largo, con el canto redondeado y su sombra: 14 puntos de orilla por lado."""
    azar = np.random.default_rng(4)
    ancho, alto, margen = 320, 96, 8             # al doble; la sombra cabe en el margen
    yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    r = 17.0
    q = np.stack([np.abs(xx + 0.5 - ancho / 2) - (ancho / 2 - margen) + r, np.abs(yy + 0.5 - alto / 2) - (alto / 2 - margen) + r], -1)
    d = -(np.hypot(*np.moveaxis(np.maximum(q, 0), -1, 0)) + np.minimum(q.max(-1), 0) - r)
    tapa = np.clip(d + 0.5, 0, 1)
    rayas = cv2.GaussianBlur(azar.random((alto, ancho), np.float32), (0, 0), sigmaX=34, sigmaY=0.55, borderType=cv2.BORDER_REFLECT)
    rayas = (rayas - rayas.mean()) / rayas.std()
    t = np.clip((yy - margen) / (alto - 2 * margen), 0, 1)
    gris = 0.70 - 0.13 * t + 0.10 * np.exp(-((t - 0.26) / 0.17) ** 2) + 0.030 * rayas
    # El canto: un cuarto de círculo de 5 puntos.
    alto_c = np.sqrt(np.clip(1 - (1 - np.clip(d / 6, 0, 1)) ** 2, 0, 1)) * 6
    gx, gy = pendiente(cv2.GaussianBlur(alto_c.astype(np.float32), (0, 0), 0.8))
    gris = np.clip(gris + 0.36 * np.clip(gy * 0.85 + gx * 0.35, -1, 1), 0.10, 1.0)
    rgb = gris[..., None] * np.array([0.96, 0.955, 1.0], np.float32)
    sombra = cv2.GaussianBlur(np.roll(tapa, 4, axis=0).astype(np.float32), (0, 0), 2.6) * 0.62
    alfa = tapa + sombra * (1 - tapa)
    return np.clip(rgb * (tapa / np.maximum(alfa, 1e-4))[..., None], 0, 1), np.clip(alfa, 0, 1)


if __name__ == "__main__":
    destino = Path(sys.argv[1])
    rgb, tapa, caras = hacer()
    img = np.dstack([rgb[..., ::-1], tapa])
    cv2.imwrite(str(destino / "placa.webp"), np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 86])
    cv2.imwrite(str(destino / "caras.webp"), np.clip(caras[..., ::-1] * 255, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 60])
    for n, (color, alfa) in (("hueco", hueco()), ("chapa", chapa())):
        cv2.imwrite(str(destino / f"{n}.webp"), np.clip(np.dstack([color[..., ::-1], alfa]) * 255 + 0.5, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 94])
    for n in ("placa", "caras", "hueco", "chapa"):
        print(f"{n}.webp  {(destino / f'{n}.webp').stat().st_size / 1e3:.0f} kB")
