#!/usr/bin/env python3
"""Las imágenes de la pantalla de arranque (Plymouth): el disco-galaxia girando con el brazo
levantado. La aguja la baja después la pantalla de carga de Plasma: es la misma escena.

    python3 assets/arranque/generar.py

El disco da una vuelta en 1.8 segundos, 33⅓ revoluciones por minuto, como un LP. Plymouth pasa 30
cuadros por segundo, así que la vuelta son 54; la galaxia tiene dos brazos iguales y basta con
media vuelta: 27 cuadros. Los puntos del borde del plato son los del estroboscopio de un
tocadiscos: a la velocidad justa se ven quietos.

Necesita numpy, opencv, pillow y cairosvg.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: Apache-2.0
"""

import io
from pathlib import Path

import cairosvg
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
SPLASH = REPO / "system_files/usr/share/plasma/look-and-feel/org.andromeda.cosmico.desktop/contents/splash/images"
LETRAS = REPO / "system_files/usr/share/fonts/andromeda"
TEMA = REPO / "system_files/usr/share/plymouth/themes/andromeda"

CUADROS = 27
FINO = 3                          # se dibuja al triple y se reduce
RADIO = 160 * FINO                # el disco mide 320 px en pantalla
ANCHO, ALTO = 540 * FINO, 372 * FINO
CX, CY = ANCHO / 2, ALTO / 2


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def sobre(abajo, arriba):
    """Pone una capa sobre otra (RGBA en flotantes, color multiplicado por su opacidad)."""
    return arriba + abajo * (1 - arriba[..., 3:4])


def leer(ruta, lado):
    imagen = np.asarray(Image.open(ruta).convert("RGBA"), np.float32) / 255
    imagen[..., :3] *= imagen[..., 3:4]
    return cv2.resize(imagen, (lado, lado), interpolation=cv2.INTER_AREA)


def en_lienzo(imagen, cx=CX, cy=CY):
    alto, ancho = imagen.shape[:2]
    mover = np.float32([[1, 0, cx - (ancho - 1) / 2], [0, 1, cy - (alto - 1) / 2]])
    return cv2.warpAffine(imagen, mover, (ANCHO, ALTO), flags=cv2.INTER_LINEAR)


def capa(color, alfa):
    alfa = np.clip(alfa, 0, 1).astype(np.float32)[..., None]
    return np.concatenate([np.float32(color) / 255 * alfa, alfa], axis=-1)


def polares():
    y, x = np.mgrid[0:ALTO, 0:ANCHO].astype(np.float32)
    dx, dy = (x - CX) / RADIO, (y - CY) / RADIO
    return np.hypot(dx, dy), np.arctan2(dy, dx)


def plato(r, angulo):
    """El plato que asoma bajo el disco: metal cepillado, bisel y los puntos del estroboscopio."""
    borde = suave(1.082, 1.074, r) * suave(0.97, 0.985, r)
    # El metal cepillado en círculos brilla en dos cuñas opuestas.
    brillo = np.abs(np.cos((angulo + 2.2))) ** 6 * 0.62 + np.abs(np.cos(angulo + 0.75)) ** 22 * 0.3
    azar = np.random.default_rng(3).normal(0, 1, 4096).astype(np.float32)
    cepillado = azar[(np.clip(r, 0, 1.2) * 3400).astype(int) % 4096] * 0.02
    luz = 0.16 + brillo * 0.5 + cepillado
    luz += np.exp(-((r - 1.071) / 0.0035) ** 2) * 0.35 - np.exp(-((r - 1.006) / 0.008) ** 2) * 0.22
    color = np.stack([luz * 0.86, luz * 0.82, luz * 1.06], -1) + np.float32([10, 9, 26]) / 255
    metal = np.concatenate([np.clip(color, 0, 1) * borde[..., None], borde[..., None]], -1).astype(np.float32)
    # 162 puntos: cada cuadro avanza exactamente tres, por eso no se mueven.
    paso = 2 * np.pi / 162
    lejos = np.hypot((np.mod(angulo + paso / 2, paso) - paso / 2) * 1.04, r - 1.04)
    puntos = suave(0.0125, 0.0085, lejos)
    # La lámpara del estroboscopio, abajo a la izquierda, los enciende al pasar.
    lampara = np.exp(-((np.mod(angulo - 2.42 + np.pi, 2 * np.pi) - np.pi) / 0.42) ** 2)
    encendido = np.float32([255, 170, 214]) / 255 * lampara[..., None] + np.float32([172, 166, 214]) / 255 * (1 - lampara[..., None])
    alfa = (puntos * (0.34 + 0.66 * lampara))[..., None]
    metal = sobre(metal, np.concatenate([encendido * alfa, alfa], -1).astype(np.float32))
    resplandor = lampara * np.exp(-((r - 1.04) / 0.05) ** 2) * 0.30
    return sobre(metal, capa((255, 120, 190), resplandor))


def galaxia():
    """La del disco, con sus dos brazos exactamente iguales para que media vuelta sea el ciclo.

    Va reflejada: un disco gira en el sentido de las manecillas, y así los brazos quedan atrás,
    como en una galaxia de verdad."""
    lado = int(RADIO * 2 * 0.98)
    una = leer(SPLASH / "disco.png", lado)[:, ::-1]
    return en_lienzo(np.maximum(una, una[::-1, ::-1]))


def girada(imagen, grados):
    """Un cuadro del giro, con el barrido que tendría en una foto: varias posiciones promediadas."""
    suma = np.zeros_like(imagen)
    pasos = 7
    for i in range(pasos):
        giro = cv2.getRotationMatrix2D((CX, CY), grados + (i / (pasos - 1) - 0.5) * (360 / 54) * 0.6, 1)
        suma += cv2.warpAffine(imagen, giro, (ANCHO, ALTO), flags=cv2.INTER_LINEAR)
    return suma / pasos


def brazo(grados=-26):
    """El brazo de la pantalla de carga, en la misma posición en que ella lo encuentra: levantado."""
    escala = RADIO * 0.00428
    dibujo = (SPLASH / "brazo.svg").read_bytes()
    pagina = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{ANCHO}" height="{ALTO}">
      <g transform="translate({CX + RADIO * 1.12} {CY - RADIO * 0.92}) rotate({grados}) scale({escala}) translate(-248 -60)">{dibujo.decode()}</g></svg>'''
    imagen = np.asarray(Image.open(io.BytesIO(cairosvg.svg2png(pagina.encode()))).convert("RGBA"), np.float32) / 255
    imagen[..., :3] *= imagen[..., 3:4]
    sombra = cv2.GaussianBlur(imagen[..., 3], (0, 0), 7 * FINO)
    sombra = cv2.warpAffine(sombra, np.float32([[1, 0, 5 * FINO], [0, 1, 9 * FINO]]), (ANCHO, ALTO))
    return capa((3, 2, 12), sombra * 0.55), imagen


def reducir(imagen):
    chica = cv2.resize(imagen, (ANCHO // FINO, ALTO // FINO), interpolation=cv2.INTER_AREA)
    alfa = np.clip(chica[..., 3:4], 0, 1)
    color = np.where(alfa > 0, chica[..., :3] / np.maximum(alfa, 1e-6), 0)
    return Image.fromarray((np.concatenate([np.clip(color, 0, 1), alfa], -1) * 255 + 0.5).astype(np.uint8), "RGBA")


def disco():
    r, angulo = polares()
    # El mismo plato, para la pantalla de carga de Plasma (el doble de fino, con su lámpara).
    solo = plato(r, angulo)
    corte = int(RADIO * 1.12)
    centro = solo[int(CY) - corte:int(CY) + corte, int(CX) - corte:int(CX) + corte]
    alfa = np.clip(centro[..., 3:4], 0, 1)
    color = np.where(alfa > 0, centro[..., :3] / np.maximum(alfa, 1e-6), 0)
    Image.fromarray((np.concatenate([np.clip(color, 0, 1), alfa], -1) * 255 + 0.5).astype(np.uint8), "RGBA").save(SPLASH / "plato.png", compress_level=9)
    halo = capa((124, 92, 246), 0.34 * np.exp(-((np.clip(r - 1.0, 0, None)) / 0.085) ** 2) * suave(1.155, 1.085, r))
    fondo = sobre(halo, plato(r, angulo))
    fondo = sobre(fondo, capa((4, 3, 14), suave(1.012, 0.99, r) * 0.9))            # el canto del disco, en sombra
    fondo = sobre(fondo, en_lienzo(leer(SPLASH / "vinilo.png", int(RADIO * 2))))
    luz = galaxia()
    # El eje del plato, que atraviesa el disco y no gira a la vista.
    eje = capa((14, 12, 34), suave(0.036, 0.030, r) * 0.85)
    eje = sobre(eje, capa((206, 200, 240), suave(0.024, 0.018, r)))
    eje = sobre(eje, capa((255, 255, 255), np.exp(-(np.hypot(r * np.cos(angulo) + 0.006, r * np.sin(angulo) + 0.007) / 0.006) ** 2)))
    sombra, metal = brazo()
    for i in range(CUADROS):
        # En el sentido de las manecillas, como cualquier disco.
        cuadro = sobre(fondo, girada(luz, -(i + 1) * 360 / 54))
        for encima in (eje, sombra * suave(1.1, 1.06, r)[..., None], metal):
            cuadro = sobre(cuadro, encima)
        reducir(cuadro).save(TEMA / f"throbber-{i + 1:04d}.png", compress_level=9)


def estrellas(ancho_total=1920, alto_total=1200):
    """Un cielo que se repite sin costura, del tamaño de una pantalla para que casi nunca se repita."""
    azar = np.random.default_rng(31)
    cielo = np.zeros((alto_total, ancho_total, 4), np.float32)
    colores = np.float32([[230, 228, 255], [196, 181, 253], [165, 220, 255], [255, 214, 236]]) / 255
    for _ in range(620):
        x, y = azar.uniform(0, ancho_total), azar.uniform(0, alto_total)
        brillo = 0.12 + 0.75 * azar.uniform() ** 5
        ancho = 0.55 + brillo * 0.65
        ys, xs = np.mgrid[-5:6, -5:6].astype(np.float32)
        punto = np.exp(-((xs - x % 1) ** 2 + (ys - y % 1) ** 2) / (2 * ancho**2)) * brillo
        filas, columnas = (int(y) + np.arange(-5, 6)) % alto_total, (int(x) + np.arange(-5, 6)) % ancho_total
        zona = cielo[np.ix_(filas, columnas)]
        cielo[np.ix_(filas, columnas)] = sobre(zona, np.concatenate([colores[azar.integers(4)] * punto[..., None], punto[..., None]], -1))
    alfa = np.clip(cielo[..., 3:4], 0, 1)
    color = np.where(alfa > 0, cielo[..., :3] / np.maximum(alfa, 1e-6), 0)
    Image.fromarray((np.concatenate([np.clip(color, 0, 1), alfa], -1) * 255 + 0.5).astype(np.uint8), "RGBA").save(TEMA / "background-tile.png", compress_level=9)


def rotulo(alto=38):
    """«Andromeda Linux», igual que en la pantalla de carga."""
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
    chico = lienzo.convert("RGBa").resize((round(lienzo.width / 4), round(lienzo.height / 4)), Image.LANCZOS).convert("RGBA")
    chico.save(TEMA / "watermark.png", compress_level=9)


def svg(nombre, ancho, alto, dibujo):
    pagina = f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}" viewBox="0 0 {ancho} {alto}">{dibujo}</svg>'
    imagen = Image.open(io.BytesIO(cairosvg.svg2png(pagina.encode(), output_width=ancho * 4, output_height=alto * 4))).convert("RGBa")
    imagen.resize((ancho, alto), Image.LANCZOS).convert("RGBA").save(TEMA / nombre, compress_level=9)


def contrasena():
    """Para los discos cifrados: el candado, el campo de vidrio y una estrella por cada letra."""
    svg("lock.png", 36, 34, '''
      <defs><linearGradient id="m" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F4F2FF"/><stop offset=".5" stop-color="#BDB8E6"/><stop offset="1" stop-color="#6F6AA6"/></linearGradient>
      <linearGradient id="c" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8B7CF0"/><stop offset="1" stop-color="#3B2F86"/></linearGradient></defs>
      <path d="M10 16 V11 a8 8 0 0 1 16 0 V16" fill="none" stroke="url(#m)" stroke-width="3.4" stroke-linecap="round"/>
      <rect x="5.5" y="14.5" width="25" height="18" rx="4.5" fill="url(#c)" stroke="#B9AEF7" stroke-width="1"/>
      <path d="M8 17.2 h20" stroke="#FFFFFF" stroke-opacity=".35" stroke-width="1"/>
      <circle cx="18" cy="22" r="2.7" fill="#14122E"/><path d="M18 22 v5.4" stroke="#14122E" stroke-width="2.4" stroke-linecap="round"/>''')
    svg("entry.png", 306, 34, '''
      <defs><linearGradient id="v" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0A0920" stop-opacity=".92"/><stop offset="1" stop-color="#1C1942" stop-opacity=".92"/></linearGradient>
      <linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4A4390"/><stop offset="1" stop-color="#9A8CF5"/></linearGradient></defs>
      <rect x="1" y="1" width="304" height="32" rx="10" fill="url(#v)" stroke="url(#b)" stroke-width="1.4"/>
      <path d="M12 31 h282" stroke="#FFFFFF" stroke-opacity=".10" stroke-width="1"/>''')
    svg("bullet.png", 12, 12, '''
      <path d="M6 0 C6.5 4 8 5.5 12 6 C8 6.5 6.5 8 6 12 C5.5 8 4 6.5 0 6 C4 5.5 5.5 4 6 0 Z" fill="#E4DEFF"/><circle cx="6" cy="6" r="1.5" fill="#FFFFFF"/>''')


if __name__ == "__main__":
    TEMA.mkdir(parents=True, exist_ok=True)
    disco()
    estrellas()
    rotulo()
    contrasena()
    print(sum(f.stat().st_size for f in TEMA.glob("*.png") if not f.is_symlink()) / 1e6, "MB")
