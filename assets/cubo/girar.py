#!/usr/bin/env python3
"""Andromeda Linux — lo que lleva el Cubo cuando gira: sus marcos, la nebulosa y la galaxia.

El Cubo se dibuja en vivo (sombras/cubo/cubo.frag). De aquí salen las superficies que ese dibujo alumbra:

  marcos        nueve molduras, una por renglón: cristal, nogal, maple, ébano, cuero, latón, aluminio, esmalte y
                obsidiana. De lado a lado, lo largo de una moldura; de arriba abajo, del vidrio a la orilla
  marcos-r      su relieve: rojo y verde, hacia dónde mira; azul, qué tan áspera es (y, arriba de la mitad, metal)
  nebulosa      rojo, la nube; verde, los velos; azul, el polvo. Se repite sin costura
  placa         la de latón, donde va grabado el nombre de una cara
  galaxia       vista desde arriba: rojo, las estrellas; verde, el resplandor de los brazos; azul, su color
  lienzo        una cara sin estrenar: tela cruda, una mano de yeso y un más al carbón
  repisa        donde se escogen los cubos: una tabla de nogal con su canto de media caña, vista un poco desde arriba

    python3 assets/cubo/girar.py [cuáles…]     requiere lo mismo que generar.py
"""

import sys

import cairocffi as cairo
import cv2
import numpy as np
from generar import EBANO, MADERA, MAPLE, RAIZ, azar, escalon, mezcla, periodico, ruido, tablon

CUBO = RAIZ / "system_files/usr/share/kwin/effects/andromeda_cubo/contents/ui/imagenes"
LARGO, ANCHO, ORILLA = 1024, 128, 8               # cada moldura, y lo que se repite a los lados para que no se mezcle con la vecina
y, x = np.mgrid[0:ANCHO, 0:LARGO].astype(np.float32)
r = (y + 0.5) / ANCHO                             # 0, junto al vidrio; 1, en la orilla


def guardar(a, nombre, calidad=92):
    CUBO.mkdir(parents=True, exist_ok=True)
    ruta = CUBO / f"{nombre}.webp"
    cv2.imwrite(str(ruta), (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, calidad])
    print(ruta.name, f"{a.shape[1]}×{a.shape[0]}", ruta.stat().st_size // 1024, "kB")


def lomo(centro, medio, suave=2.0):
    """Una franja a lo largo: 1 adentro, 0 afuera. En pixeles."""
    return escalon(medio + suave / 2, medio - suave / 2, np.abs(y - centro))


def dibuja(pinta, fino=4):
    """Lo que dibuje cairo, blanco sobre negro, de 0 a 1."""
    s = cairo.ImageSurface(cairo.FORMAT_A8, LARGO * fino, ANCHO * fino)
    c = cairo.Context(s)
    c.scale(fino, fino)
    c.set_source_rgba(1, 1, 1, 1)
    pinta(c)
    a = np.frombuffer(s.get_data(), np.uint8).reshape(ANCHO * fino, -1)[:, :LARGO * fino]
    return cv2.resize(a, (LARGO, ANCHO), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


# Cada una regresa: su color (0 a 1), su alto en pixeles, qué tan áspera es y cuánto tiene de metal.
def cristal():
    """Vidrio violeta con una nebulosa adentro y las dos orillas biseladas."""
    nube = escalon(0.30, 0.86, ruido(ANCHO, LARGO, (70, 120), 4) * 0.7 + ruido(ANCHO, LARGO, (170, 420), 2) * 0.4)
    velo = escalon(0.45, 0.80, ruido(ANCHO, LARGO, (46, 210), 3))
    c = mezcla([(0, (0.045, 0.018, 0.150)), (0.45, (0.150, 0.060, 0.480)), (0.75, (0.330, 0.200, 0.900)), (1, (0.720, 0.620, 1.0))], nube)
    c = c * (1 - 0.45 * velo[..., None]) + np.array([0.05, 0.36, 0.72], np.float32) * (0.45 * velo * (0.4 + nube))[..., None]
    chispa = np.zeros((ANCHO, LARGO), np.float32)
    for _ in range(230):
        cv2.circle(chispa, (int(azar.integers(0, LARGO)), int(azar.integers(0, ANCHO))), 0, float(azar.uniform(0.2, 1.0)), -1)
    c += (cv2.GaussianBlur(chispa, (0, 0), 0.7) * 2.6)[..., None] * np.array([0.9, 0.94, 1.0], np.float32)
    alto = 30 * np.clip(r / 0.24, 0, 1) - 34 * np.clip((r - 0.72) / 0.28, 0, 1)
    return c, alto, np.full_like(r, 0.05), np.zeros_like(r)


def madera(paleta, aspero, veta=1.0):
    a = tablon(ANCHO * 2, LARGO * 2)
    a = cv2.resize(a, (LARGO, ANCHO), interpolation=cv2.INTER_AREA)
    return mezcla(paleta, np.clip(0.5 + (a - 0.5) * veta, 0, 1)), a, np.full_like(r, aspero)


def filete(c, alto, rug, metal, centro, medio, color, aspero, es_metal):
    """Una línea embutida: otro material, al ras, con su rendija a cada lado."""
    f, junta = lomo(centro, medio, 1.6), lomo(centro, medio + 1.6, 1.6) - lomo(centro, medio, 1.6)
    c = c * (1 - f[..., None]) + np.asarray(color, np.float32) * f[..., None] * (0.90 + 0.2 * ruido(ANCHO, LARGO, (2, 60)))[..., None]
    c *= 1 - 0.75 * junta[..., None]
    return c, alto - 1.4 * junta + 0.5 * f, rug * (1 - f) + aspero * f, np.maximum(metal, f * es_metal)


def nogal():
    """Media caña de nogal, con un filete de latón."""
    c, veta, rug = madera(MADERA, 0.34)
    alto = 40 * escalon(-0.05, 0.62, r) + 7 * lomo(108, 9, 16) + 1.4 * veta
    return filete(c, alto, rug, np.zeros_like(r), 84, 2.6, (0.86, 0.62, 0.24), 0.26, 1)


def maple():
    """Maple rizado: la fibra sube y baja, y por eso cambia de brillo al moverse. Con un filete de ébano."""
    c, veta, rug = madera(MAPLE, 0.30, 0.55)
    rizo = np.sin(x / 11.5 + 5 * ruido(ANCHO, LARGO, (90, 110), 2) + 0.9 * np.sin(y / 34)) * escalon(0.25, 0.7, ruido(ANCHO, LARGO, (160, 260)))
    c = c * (1 + 0.13 * rizo[..., None])
    alto = 40 * escalon(-0.05, 0.62, r) + 7 * lomo(108, 9, 16) + 1.5 * rizo + 0.8 * veta
    return filete(c, alto, rug, np.zeros_like(r), 84, 2.6, (0.045, 0.032, 0.030), 0.22, 0)


def ebano():
    """Ébano con puntos de concha nácar, como el diapasón de una guitarra."""
    c, veta, rug = madera(EBANO, 0.24)
    alto = 30 * escalon(-0.05, 0.40, r) - 12 * escalon(0.72, 1.02, r) + 1.0 * veta
    punto = dibuja(lambda k: [(k.arc(LARGO * t, 70, 9.5, 0, 2 * np.pi), k.fill()) for t in (0.14, 0.32, 0.485, 0.515 + 0.0, 0.68, 0.86)])
    irisa = ruido(ANCHO, LARGO, (12, 16), 3)
    nacar = mezcla([(0, (0.52, 0.70, 0.72)), (0.4, (0.90, 0.92, 0.88)), (0.6, (0.96, 0.82, 0.90)), (1, (0.66, 0.78, 0.96))], np.clip((irisa - 0.3) * 2.2, 0, 1))
    c = c * (1 - punto[..., None]) + nacar * punto[..., None]
    return c, alto + 2.4 * (irisa - 0.5) * punto, rug * (1 - 0.5 * punto), np.zeros_like(r)


def cuero():
    """Cuero acolchado, con dos costuras de hilo encerado."""
    grano = np.tile(periodico(256, lambda fx, fy: np.exp(-((np.hypot(fx, fy) - 0.085) / 0.035) ** 2)), (1, 4))[:ANCHO]
    fino = np.tile(periodico(256, lambda fx, fy: np.exp(-((np.hypot(fx, fy) - 0.20) / 0.07) ** 2)), (1, 4))[:ANCHO]
    surco = np.clip(0.5 + 0.42 * np.tanh(1.5 * grano) + 0.07 * fino, 0, 1)
    c = mezcla([(0, (0.110, 0.042, 0.020)), (0.55, (0.330, 0.150, 0.072)), (1, (0.470, 0.235, 0.120))], np.clip(0.18 + 0.46 * surco + 0.36 * (ruido(ANCHO, LARGO, (120, 300), 3) - 0.3), 0, 1))
    alto = 34 * np.sqrt(np.clip(1 - np.abs(2 * r - 1) ** 2.6, 0, 1)) + 1.7 * surco
    rug = 0.62 - 0.16 * surco
    for centro in (24, 104):
        def puntadas(k, centro=centro):
            k.set_line_cap(cairo.LINE_CAP_ROUND)
            k.set_line_width(4.0)
            for i in range(47):
                a = (i + 0.5) / 47 * LARGO
                k.move_to(a - 6.6, centro + 1.4)
                k.line_to(a + 6.6, centro - 1.4)
                k.stroke()
        hilo = dibuja(puntadas)
        zanja = np.exp(-((y - centro) / 5.5) ** 2)
        c = c * (1 - 0.34 * zanja[..., None]) * (1 - hilo[..., None]) + np.array([0.80, 0.68, 0.46], np.float32) * (hilo * (0.80 + 0.24 * np.sin((x + y * 1.6) * 1.5)))[..., None]
        alto = alto - 4.5 * zanja + 3.0 * cv2.GaussianBlur(hilo, (0, 0), 1.2)
        rug = rug * (1 - hilo) + 0.7 * hilo
    return c, alto, rug, np.zeros_like(r)


def laton():
    """Latón cepillado con estrellas y ondas a buril; lo hondo se queda oscuro."""
    raya = sum(k * (ruido(ANCHO, LARGO, (alto, largo)) - 0.5) for k, alto, largo in ((0.6, 1.0, 160), (0.5, 1.8, 420), (0.3, 5, 700)))

    def buril(k):
        k.set_line_width(2.1)
        k.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(17):
            cx, cy = (i + 0.5) / 17 * LARGO, 64
            grande = i % 2 == 0
            puntas = 8 if grande else 4
            for j in range(puntas * 2 + 1):
                a, radio = np.pi * j / puntas, (17 if j % 2 == 0 else 5.6) if grande else (9 if j % 2 == 0 else 2.6)
                (k.line_to if j else k.move_to)(cx + radio * np.sin(a), cy - radio * np.cos(a))
            k.close_path()
            k.fill()
        for lado in (-1, 1):
            k.move_to(0, 64 + lado * 27)
            for i in range(257):
                k.line_to(i * 4, 64 + lado * (27 + 4.2 * np.cos(i * 4 / LARGO * 2 * np.pi * 17)))
            k.stroke()
    hondo = dibuja(buril)
    c = np.array([0.905, 0.640, 0.235], np.float32) * (1 + 0.16 * raya[..., None])
    c = c * (1 - 0.78 * hondo[..., None]) + np.array([0.10, 0.055, 0.02], np.float32) * (0.78 * hondo)[..., None]
    c *= (0.86 + 0.26 * ruido(ANCHO, LARGO, (90, 220), 3))[..., None]
    alto = 12 * escalon(0, 0.10, r) + 9 * lomo(17, 7, 9) + 9 * lomo(111, 7, 9) - 10 * escalon(0.95, 1.02, r) - 2.6 * hondo + 0.9 * raya
    return c, alto, 0.27 + 0.10 * np.abs(raya) + 0.3 * hondo, 1 - 0.6 * hondo


def aluminio():
    """Aluminio cepillado, con un canal al centro y los cantos pulidos."""
    raya = sum(k * (ruido(ANCHO, LARGO, (alto, largo)) - 0.5) for k, alto, largo in ((0.8, 1.0, 220), (0.5, 1.7, 500), (0.25, 6, 800)))
    canto = np.maximum(lomo(7, 6, 3), lomo(121, 6, 3))
    canal = lomo(64, 11, 3)
    c = np.array([0.800, 0.825, 0.865], np.float32) * (1 + 0.13 * raya * (1 - canto))[..., None]
    c *= (1 - 0.42 * canal)[..., None]
    alto = 14 * escalon(0, 0.10, r) - 14 * escalon(0.90, 1.0, r) - 6 * canal + 0.9 * raya * (1 - canto)
    return c, alto, 0.33 - 0.24 * canto + 0.05 * raya, np.ones_like(r)


def esmalte():
    """El esmalte martillado de la torre, con una raya crema pintada a mano y tornillos."""
    bola = np.tile(periodico(256, lambda fx, fy: np.exp(-((np.hypot(fx, fy) - 0.052) / 0.018) ** 2)), (1, 4))[:ANCHO]
    golpe = np.tanh(0.9 * bola + 0.55)
    c = np.array([0.200, 0.455, 0.345], np.float32) * (0.80 + 0.16 * golpe + 0.24 * (ruido(ANCHO, LARGO, (100, 260), 3) - 0.4))[..., None]
    pulso = 2.2 * (ruido(ANCHO, LARGO, (400, 150), 2) - 0.5)
    raya = escalon(3.6, 2.2, np.abs(y - 26 - pulso)) * (0.86 + 0.14 * escalon(0.2, 0.5, ruido(ANCHO, LARGO, (3, 14))))
    c = c * (1 - raya[..., None]) + np.array([0.86, 0.80, 0.62], np.float32) * raya[..., None]
    alto = 26 * np.sqrt(np.clip(1 - np.abs(2 * r - 1) ** 3, 0, 1)) + 3.2 * golpe
    rug, metal = np.full_like(r, 0.24), np.zeros_like(r)
    for t in (0.17, 0.83):
        d = np.hypot(x - t * LARGO, y - 78)
        cabeza, rendija = escalon(9.4, 8.4, d), escalon(1.7, 0.9, np.abs((x - t * LARGO) * 0.42 + (y - 78) * 0.9)) * escalon(8.4, 7.4, d)
        c = c * (1 - 0.6 * escalon(12.5, 9, d))[..., None] * (1 - cabeza[..., None]) + np.array([0.70, 0.71, 0.70], np.float32) * (cabeza * (1 - 0.8 * rendija))[..., None]
        alto = alto * (1 - cabeza) + (24 + 5 * np.sqrt(np.clip(1 - (d / 10) ** 2, 0, 1)) - 3 * rendija) * cabeza
        rug, metal = rug * (1 - cabeza) + 0.3 * cabeza, np.maximum(metal, cabeza)
    return c, alto, rug, metal


def obsidiana():
    """Vidrio de volcán, tallado a golpes: cada lasca es una concha, con sus ondas y su filo."""
    alto, sello = np.full((ANCHO, LARGO), 40, np.float32), np.zeros((ANCHO, LARGO), np.float32)
    for i in range(210):
        lado = azar.integers(0, 2)
        cx, cy = azar.uniform(-20, LARGO + 20), (azar.uniform(-14, 30) if lado else azar.uniform(ANCHO - 30, ANCHO + 14)) if i < 170 else azar.uniform(20, 108)
        radio, hondo = azar.uniform(18, 46), azar.uniform(5, 13)
        d = np.hypot((x - cx) / azar.uniform(0.9, 1.5), y - cy) / radio
        lasca = 40 - hondo * (1 - d ** 2) - 0.32 * np.sin(d * radio * 0.95) * (1 - d)
        nueva = (d < 1) & (lasca < alto)
        alto, sello = np.where(nueva, lasca, alto), np.where(nueva, azar.random(), sello)
    franja = ruido(ANCHO, LARGO, (9, 500), 2) * 0.6 + ruido(ANCHO, LARGO, (40, 260), 2) * 0.4
    c = mezcla([(0, (0.012, 0.010, 0.022)), (0.6, (0.030, 0.022, 0.058)), (1, (0.100, 0.060, 0.190))], np.clip(0.35 + 0.5 * sello + 0.9 * (franja - 0.5), 0, 1))
    c += (np.array([0.20, 0.13, 0.03], np.float32) * escalon(0.60, 0.80, franja)[..., None])                 # el brillo dorado de la buena
    return c, alto, np.full_like(r, 0.06), np.zeros_like(r)


def marcos():
    colores, relieves = [], []
    for hacer in (cristal, nogal, maple, ebano, cuero, laton, aluminio, esmalte, obsidiana):
        c, alto, rug, metal = hacer()
        alto = cv2.GaussianBlur(alto.astype(np.float32), (0, 0), 0.7)
        dy, dx = np.gradient(alto)
        largo = np.sqrt(dx ** 2 + dy ** 2 + 1)
        brillo = np.where(metal > 0.5, 0.52 + 0.48 * np.clip(rug, 0, 1), 0.48 * np.clip(rug, 0, 1))
        relieve = np.dstack([0.5 - 0.5 * dx / largo, 0.5 - 0.5 * dy / largo, brillo]).astype(np.float32)
        colores.append(np.pad(np.clip(c, 0, 1), ((ORILLA, ORILLA), (0, 0), (0, 0)), "edge"))
        relieves.append(np.pad(relieve, ((ORILLA, ORILLA), (0, 0), (0, 0)), "edge"))
    guardar(np.concatenate(colores), "marcos", 90)
    guardar(np.concatenate(relieves), "marcos-r", 92)


def nebulosa():
    n = 1024
    def nubes(k, bajo):
        return periodico(n, lambda fx, fy: (np.hypot(fx, fy) > 0.0005) / (bajo + np.hypot(fx, fy)) ** k)
    # Se tuerce sobre sí misma: así las nubes se estiran en velos.
    gx, gy = nubes(2.4, 0.002), nubes(2.4, 0.002)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    def tuerce(a, cuanto):
        return cv2.remap(np.tile(a, (3, 3)), xx + n + cuanto * gx, yy + n + cuanto * gy, cv2.INTER_LINEAR)
    masa = tuerce(nubes(2.5, 0.0035), 30)
    velo = tuerce(nubes(2.7, 0.005), 24)
    polvo = tuerce(nubes(2.0, 0.006), 16)
    guardar(np.dstack([0.42 + 0.21 * masa, escalon(0.2, 2.4, velo), 0.45 + 0.20 * polvo]), "nebulosa", 90)


def galaxia():
    n = 2048
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    px, py = (xx + 0.5) / n * 2 - 1, (yy + 0.5) / n * 2 - 1
    radio, ang = np.hypot(px, py), np.arctan2(py, px)
    def brazo(rad, a, veces=2, vuelta=3.1):
        return np.cos(veces * (a - vuelta * np.log(np.maximum(rad, 0.02))))
    nube = ruido(n, n, 260, 5)
    luz = np.exp(-radio * 2.9) * (0.35 + 0.95 * escalon(-0.35, 1.0, brazo(radio, ang) + 1.5 * (nube - 0.5))) * escalon(1.0, 0.82, radio)
    franja = escalon(0.55, 1.0, brazo(radio, ang + 0.30) + 1.1 * (nube - 0.5))                                   # el polvo va por dentro de cada brazo
    luz *= 1 - 0.55 * franja
    estrellas = np.zeros((n, n), np.float32)
    cuantas = 15000
    rad = np.clip(azar.gamma(2.2, 0.19, cuantas), 0.10, 0.985)
    a = azar.integers(0, 2, cuantas) * np.pi + 3.1 * np.log(rad) + azar.normal(0, 0.34, cuantas) * (0.7 + 0.8 * rad)
    suelta = azar.random(cuantas) < 0.24
    a[suelta] = azar.uniform(0, 2 * np.pi, suelta.sum())
    brillo = 0.16 + 0.84 * azar.random(cuantas) ** 5
    for k in range(cuantas):
        cx, cy = (rad[k] * np.cos(a[k]) * 0.5 + 0.5) * n, (rad[k] * np.sin(a[k]) * 0.5 + 0.5) * n
        cv2.circle(estrellas, (int(cx * 16), int(cy * 16)), int(16 * (0.75 + 1.15 * brillo[k] ** 2)), float(brillo[k]), -1, cv2.LINE_AA, 4)
    estrellas = np.clip(cv2.GaussianBlur(estrellas, (0, 0), 0.75) * 1.5, 0, 1)
    color = np.clip(0.5 + 0.9 * (ruido(n, n, 300, 3) - 0.5) + 0.35 * (radio - 0.5) + 0.5 * (ruido(n, n, 26, 2) - 0.5), 0, 1)
    guardar(np.dstack([estrellas, np.clip(luz * 1.7, 0, 1), color]), "galaxia", 88)


def placa():
    """La placa de latón donde va grabado el nombre, con sus dos tornillos."""
    h, w, aire = 176, 1000, 14
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    def caja(cx, cy, mx, my, radio):
        qx, qy = np.abs(xx - cx) - mx + radio, np.abs(yy - cy) - my + radio
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - radio
    cx, cy = w / 2 - 0.5, h / 2 - 3.5
    d = caja(cx, cy, w / 2 - aire, h / 2 - aire, 16)
    # Las esquinas van mordidas, como las placas de los cuadros.
    for lx in (-1, 1):
        for ly in (-1, 1):
            d = np.maximum(d, 25 - np.hypot(xx - cx - lx * (w / 2 - aire), yy - cy - ly * (h / 2 - aire)))
    raya = sum(k * (ruido(h, w, (alto, largo)) - 0.5) for k, alto, largo in ((0.7, 1.0, 190), (0.5, 1.8, 480), (0.3, 6, 700)))
    alto = 9 * np.clip(-d / 9, 0, 1) ** 0.7 - 2.6 * np.exp(-((d + 17) / 1.7) ** 2) + 0.55 * raya
    claro = np.array([0.930, 0.690, 0.300], np.float32) * (1 + 0.15 * raya)[..., None] * (0.84 + 0.30 * ruido(h, w, (120, 330), 3))[..., None]
    claro *= (1 - 0.45 * np.exp(-((d + 17) / 2.2) ** 2))[..., None]
    for lado in (-1, 1):
        t = np.hypot(xx - cx - lado * (w / 2 - aire - 44), yy - cy)
        cabeza = escalon(13.5, 12.3, t)
        rendija = escalon(2.4, 1.3, np.abs((xx - cx - lado * (w / 2 - aire - 44)) * (0.5 if lado < 0 else -0.8) + (yy - cy) * 0.75)) * escalon(12, 10.6, t)
        claro = claro * (1 - 0.55 * escalon(18, 12.5, t) * (1 - cabeza))[..., None]
        alto = alto * (1 - cabeza) + (12 + 6 * np.sqrt(np.clip(1 - (t / 14) ** 2, 0, 1)) - 4 * rendija) * cabeza
        claro *= (1 - 0.62 * rendija)[..., None]
    dy, dx = np.gradient(cv2.GaussianBlur(alto, (0, 0), 0.8))
    n = np.dstack([-dx, -dy, np.ones_like(dx)])
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    luz = np.array([-0.46, -0.62, 0.63], np.float32)
    parejo = np.clip((n * luz).sum(-1), 0, 1)
    brillo = np.clip((n * (luz + [0, 0, 1]) / np.linalg.norm(luz + [0, 0, 1])).sum(-1), 0, 1) ** 26
    c = claro * (0.30 + 0.86 * parejo)[..., None] + np.array([1.0, 0.90, 0.66], np.float32) * (0.30 * brillo)[..., None]
    c = c * (0.90 + 0.22 * np.exp(-(((xx - w * 0.26 + (yy - cy) * 0.7) / 120) ** 2)))[..., None]
    dentro = escalon(0.7, -0.7, d)
    sombra = 0.62 * cv2.GaussianBlur(np.roll(np.roll(dentro, 5, 0), 2, 1), (0, 0), 4.5) * (1 - dentro)
    a = np.dstack([np.clip(c, 0, 1) * dentro[..., None], np.maximum(dentro, sombra)]).astype(np.float32)
    CUBO.mkdir(parents=True, exist_ok=True)
    # Sin premultiplicar, como lo quiere WebP.
    rgb = np.where(dentro[..., None] > 0.001, np.clip(c, 0, 1) * (dentro / np.maximum(a[..., 3], 1e-4))[..., None], 0)
    x8 = (np.dstack([rgb[..., ::-1], a[..., 3]]) * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(str(CUBO / "placa.webp"), x8, [cv2.IMWRITE_WEBP_QUALITY, 92])
    print("placa.webp", f"{w}×{h}", (CUBO / "placa.webp").stat().st_size // 1024, "kB")


def lienzo():
    """La tela que espera: trama cruda, el yeso a brochazos que no llegó a las orillas y un «+» al carbón."""
    h, w = 720, 1280
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # Hilos que se cruzan: arriba uno, abajo el otro. Ninguno es parejo.
    paso = 4.6
    gx, gy = xx / paso + 0.5 * (ruido(h, w, (240, 9), 2) - 0.5), yy / paso + 0.5 * (ruido(h, w, (9, 240), 2) - 0.5)
    cruza = (np.floor(gx) + np.floor(gy)) % 2
    fx, fy = np.abs(gx % 1 - 0.5) * 2, np.abs(gy % 1 - 0.5) * 2
    urdimbre, trama = np.sqrt(np.clip(1 - fx ** 2, 0, 1)) * (0.62 + 0.38 * (1 - fy)), np.sqrt(np.clip(1 - fy ** 2, 0, 1)) * (0.62 + 0.38 * (1 - fx))
    alto = np.where(cruza > 0.5, urdimbre, trama) * (0.78 + 0.44 * np.where(cruza > 0.5, ruido(h, w, (150, 6), 2), ruido(h, w, (6, 150), 2)))
    tela = np.array([0.470, 0.400, 0.315], np.float32) * (0.34 + 0.86 * alto)[..., None] * (0.86 + 0.28 * ruido(h, w, (190, 260), 3))[..., None]
    # El yeso: brochazos a lo ancho, más ralos hacia las orillas, que se quedan en lo alto de los hilos.
    borde = np.minimum(np.minimum(xx, w - xx) / 250, np.minimum(yy, h - yy) / 150) + 0.75 * (ruido(h, w, (30, 330), 3) - 0.5)
    cubre = escalon(0.30, 0.95, borde) * (0.62 + 0.38 * escalon(0.25, 0.75, ruido(h, w, (5, 420), 2)))
    cubre = np.clip(cubre * (0.55 + 0.75 * alto), 0, 1) * 0.80
    cerdas = 0.90 + 0.16 * ruido(h, w, (2.2, 300), 2)
    c = tela * (1 - cubre[..., None]) + np.array([0.640, 0.605, 0.560], np.float32) * (cerdas * (0.72 + 0.32 * alto))[..., None] * cubre[..., None]
    # Al carbón: dos trazos de una pasada, que solo pintan lo alto del hilo.
    def trazo(x0, y0, x1, y1, medio):
        dx, dy = x1 - x0, y1 - y0
        k = np.clip(((xx - x0) * dx + (yy - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        lejos = np.hypot(xx - x0 - k * dx - 3 * np.sin(k * 5) * (dy != 0), yy - y0 - k * dy - 4 * np.sin(k * 4 + 1) * (dx > dy))
        fuerza = 0.72 + 0.28 * np.cos(k * 3 - 0.6)
        return escalon(medio * 1.15, medio * 0.45, lejos + 5 * (ruido(h, w, (7, 9), 2) - 0.5)) * fuerza
    carbon = np.maximum(trazo(w / 2 - 78, h / 2 + 5, w / 2 + 82, h / 2 - 4, 9.5), trazo(w / 2 + 3, h / 2 - 80, w / 2 - 3, h / 2 + 83, 9.0))
    carbon = np.clip(carbon * (0.25 + 1.25 * alto) * (0.75 + 0.5 * ruido(h, w, (3, 3))), 0, 0.93)
    difuso = 0.13 * cv2.GaussianBlur(carbon, (0, 0), 9)
    c = c * (1 - np.maximum(carbon, difuso))[..., None] + np.array([0.050, 0.046, 0.054], np.float32) * carbon[..., None]
    guardar(np.clip(c, 0, 1), "lienzo", 84)


def repisa():
    """La tabla vista a veinte grados, su canto con filete de latón y la sombra que echa abajo."""
    w, arriba, canto, abajo = 2400, 168, 74, 78
    h = arriba + canto + abajo
    tapa = tablon(620, w)
    tapa = cv2.resize(mezcla(MADERA, np.clip(tapa, 0, 1)), (w, arriba), interpolation=cv2.INTER_AREA)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    c, a = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)
    # Barniz: la luz del paraguas, larga y suave, y más brillo hacia el fondo, que se ve más de canto.
    lejos = np.linspace(1, 0, arriba, dtype=np.float32)[:, None]
    luz = 0.46 + 0.42 * np.exp(-((xx[:arriba] - w * 0.30) / 620) ** 2) * (0.5 + 0.5 * lejos)
    c[:arriba] = tapa * luz[..., None] + np.array([0.62, 0.52, 0.86], np.float32) * (0.10 * lejos ** 2 + 0.050 * np.exp(-((xx[:arriba] - w * 0.31 - yy[:arriba] * 1.4) / 300) ** 2))[..., None]
    c[:arriba] *= (0.55 + 0.45 * escalon(0, 26, yy[:arriba]))[..., None]
    # El canto: media caña, con el filete embutido.
    frente = tablon(260, w)
    frente = cv2.resize(mezcla(MADERA, np.clip(frente, 0, 1)), (w, canto), interpolation=cv2.INTER_AREA)
    t = (yy[arriba:arriba + canto] - arriba + 0.5) / canto
    nz = np.sin(np.clip(t, 0, 1) * np.pi * 0.90 + 0.16)
    perfil = 0.20 + 0.72 * nz ** 1.3 * (1 - 0.55 * t) + 0.85 * np.exp(-((t - 0.16) / 0.055) ** 2) * (0.30 + 0.7 * np.exp(-((xx[arriba:arriba + canto] - w * 0.30) / 700) ** 2))
    c[arriba:arriba + canto] = frente * perfil[..., None]
    laton = np.exp(-((t - 0.60) / 0.050) ** 2)
    rendija = np.exp(-((np.abs(t - 0.60) - 0.075) / 0.018) ** 2)
    raya = ruido(canto, w, (1.2, 240), 2)
    dorado = np.array([0.93, 0.68, 0.30], np.float32) * (0.34 + 0.50 * raya + 0.55 * np.exp(-((xx[arriba:arriba + canto] - w * 0.28) / 460) ** 2))[..., None]
    c[arriba:arriba + canto] = c[arriba:arriba + canto] * (1 - 0.7 * rendija)[..., None] * (1 - np.clip(laton * 1.6, 0, 1))[..., None] + dorado * np.clip(laton * 1.6, 0, 1)[..., None]
    c[arriba:arriba + canto] *= (1 - 0.75 * escalon(0.90, 1.02, t))[..., None]
    a[:arriba + canto] = 1
    # Las puntas, apenas redondeadas.
    a[:arriba + canto] *= escalon(0, 5, np.minimum(xx[:arriba + canto], w - 1 - xx[:arriba + canto]))
    a[arriba + canto:] = 0.62 * np.exp(-((yy[arriba + canto:] - arriba - canto) / 26)) * escalon(0, 60, np.minimum(xx[arriba + canto:], w - 1 - xx[arriba + canto:]))
    x8 = (np.dstack([np.clip(c, 0, 1)[..., ::-1], np.clip(a, 0, 1)]) * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(str(CUBO / "repisa.webp"), x8, [cv2.IMWRITE_WEBP_QUALITY, 88])
    print("repisa.webp", f"{w}×{h}", (CUBO / "repisa.webp").stat().st_size // 1024, "kB")


TODO = {"marcos": marcos, "nebulosa": nebulosa, "galaxia": galaxia, "placa": placa, "lienzo": lienzo, "repisa": repisa}

if __name__ == "__main__":
    for cual in sys.argv[1:] or TODO:
        TODO[cual]()
