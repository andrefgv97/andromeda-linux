#!/usr/bin/env python3
"""Andromeda Linux — imágenes de la ventana Constelaciones.

Un atlas del cielo como los que se grababan en el siglo XVIII: papel azul de Prusia impreso con
tinta de oro. Cada canción es una de sus constelaciones. A un lado, el ocular de latón de un
telescopio: por ahí se ve el cielo de verdad, y ahí se encienden las estrellas al abrir una.

  papel       el pliego: fibra, tinta despareja, dobleces gastados y la Vía Láctea a puntos
  astro-*     las estrellas impresas, con sus rayos grabados
  ocular      el aro de latón, moleteado por fuera y con una banda lisa para grabar el nombre
  vidrio      su lente, con reflejos
  cielo       lo que se ve por él
  estrella-*  una estrella encendida, con sus destellos
  nota        el papelito que te dejaste, y su chinche
  placa       los botones, de latón
  sudo        Sudo, grabado en oro como los angelitos de los mapas viejos (sale de su retrato)

    python3 assets/constelaciones/generar.py [cuáles…]     requiere numpy, pillow, imagequant y rsvg-convert
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ventanas"))
import generar as v  # noqa: E402
from generar import escalon, grano, guardar, polar, ruido, svg  # noqa: E402

v.azar = np.random.default_rng(20261224)
DESTINO = v.PLASMOIDES / "org.andromeda.constelaciones/contents/images"
ORO = np.array([0.89, 0.735, 0.44], np.float32)
LUZ = np.array([-0.52, -0.62, 0.59], np.float32)              # la lámpara, arriba a la izquierda


def foto(a, nombre, calidad=88):
    """Los fondos opacos van en JPEG: con tanto grano, un PNG pesaría cinco veces más."""
    DESTINO.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    im.save(DESTINO / f"{nombre}.jpg", quality=calidad, subsampling=0 if calidad > 89 else 2)
    print(f"constelaciones/{nombre}.jpg", im.size, (DESTINO / f"{nombre}.jpg").stat().st_size // 1024, "kB")


def suave(a, radio):
    """Desenfoque de una capa, sin perder sus decimales."""
    h, w = a.shape
    chico = max(1, int(radio // 3))
    base = np.asarray(Image.fromarray(a.astype(np.float32)).resize((max(1, w // chico), max(1, h // chico)), Image.BOX), np.float32)
    n = np.arange(-9, 10, dtype=np.float32)
    k = np.exp(-(n * chico / radio) ** 2 / 2)
    k /= k.sum()
    for eje in (0, 1):
        base = np.apply_along_axis(lambda x: np.convolve(np.pad(x, 9, mode="edge"), k, "valid"), eje, base)
    return np.asarray(Image.fromarray(base.astype(np.float32)).resize((w, h), Image.BICUBIC), np.float32)


# ── El pliego ────────────────────────────────────────────────────────────────
def papel():
    w, h = 1600, 1040
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    fibra = ruido(h, w, (3, 34), 2) * 0.5 + ruido(h, w, (34, 3), 2) * 0.5
    manchas, grandes = ruido(h, w, 190, 4), ruido(h, w, 620, 2)
    luz = 0.80 + 0.17 * (fibra - 0.5) + 0.20 * (manchas - 0.5) + 0.16 * (grandes - 0.5) + grano(h, w, 0.022)
    # Verjura: las rayitas del molde con que se hacía el papel.
    luz += 0.018 * np.sin(y * 2 * math.pi / 5.2) * (0.5 + fibra)
    # La tinta azul no agarró igual en todos lados, y en los dobleces ya se gastó.
    gasto = np.zeros((h, w), np.float32)
    for lejos, largo in ((np.abs(x - w * 0.5 - 2.2 * np.sin(y / 90)), y), (np.abs(y - h * 0.5 - 1.8 * np.sin(x / 120)), x)):
        roto = np.clip(ruido(h, w, 9, 3) * 1.5 - 0.42, 0, 1)
        gasto += np.exp(-(lejos / 1.5) ** 2) * roto * 0.55 + np.exp(-(lejos / 11) ** 2) * 0.10
        luz += 0.06 * np.where(largo == y, x - w * 0.5, y - h * 0.5) / 60 * np.exp(-(lejos / 26) ** 2)      # un lado del doblez mira a la lámpara y el otro no
    orilla = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    luz -= 0.30 * np.exp(-orilla / 70) * (0.5 + manchas)
    gasto += np.exp(-orilla / 5) * np.clip(ruido(h, w, 14, 3) * 1.6 - 0.6, 0, 1) * 0.5
    color = luz[..., None] * np.array([0.088, 0.186, 0.338], np.float32)
    color += (grandes - 0.5)[..., None] * np.array([0.012, 0.0, 0.028], np.float32)
    color = color * (1 - np.clip(gasto, 0, 0.8))[..., None] + np.clip(gasto, 0, 0.8)[..., None] * np.array([0.36, 0.42, 0.52], np.float32)
    # La Vía Láctea, a punta de puntitos: miles, más juntos donde brilla más.
    cuantos = 26000
    a = v.azar.random(cuantos * 3).astype(np.float32) * 1.3 - 0.15
    ancho = (v.azar.normal(0, 1, cuantos * 3) * 0.085).astype(np.float32)
    px, py = a * w, h * (0.90 - 0.78 * a + 0.16 * np.sin(a * 5.2)) + ancho * h * (1 + 0.5 * np.sin(a * 9))
    nube = ruido(h, w, 120, 4)
    bien = (px > 4) & (px < w - 5) & (py > 4) & (py < h - 5)
    px, py = px[bien], py[bien]
    queda = nube[py.astype(int), px.astype(int)] + v.azar.normal(0, 0.14, px.size) > 0.46
    px, py = px[queda][:cuantos], py[queda][:cuantos]
    tinta = np.zeros((h, w), np.float32)
    for dx, dy, f in ((0, 0, 1.0), (1, 0, 0.5), (0, 1, 0.5), (1, 1, 0.22)):
        np.add.at(tinta, (py.astype(int) + dy, px.astype(int) + dx), f * v.azar.uniform(0.25, 0.9, px.size).astype(np.float32))
    tinta = np.clip(tinta, 0, 1)[..., None] * 0.46
    color = color * (1 - tinta) + ORO * tinta
    foto(color, "papel", 87)


def astro():
    """Las estrellas impresas, de más a menos brillante: cada rayo, mitad lleno y mitad rayado."""
    lado = 128
    for nombre, puntas, largo, corto in (("a", 8, 60, 25), ("b", 6, 58, 24), ("c", 5, 56, 24)):
        c, cuerpo = lado / 2, ""
        for k in range(puntas):
            ang = -math.pi / 2 + 2 * math.pi * k / puntas
            alto = largo if nombre != "a" or k % 2 == 0 else largo * 0.70
            punta = (c + alto * math.cos(ang), c + alto * math.sin(ang))
            lados = [(c + corto * math.cos(ang + s * math.pi / puntas), c + corto * math.sin(ang + s * math.pi / puntas)) for s in (-1, 1)]
            cuerpo += f'<path d="M{c} {c} L{lados[0][0]:.1f} {lados[0][1]:.1f} L{punta[0]:.1f} {punta[1]:.1f} Z" fill="#fff"/>'
            cuerpo += f'<path d="M{c} {c} L{lados[1][0]:.1f} {lados[1][1]:.1f} L{punta[0]:.1f} {punta[1]:.1f} Z" fill="#fff" fill-opacity="0.26" stroke="#fff" stroke-width="2.6" stroke-linejoin="round"/>'
        forma = svg(lado, lado, cuerpo)[..., 3]
        alfa = forma * np.clip((ruido(lado, lado, 5, 2) - 0.12) * 4.2, 0.50, 1)            # la tinta no cubre el poro
        guardar(np.dstack([np.broadcast_to(ORO * 1.05, (lado, lado, 3)), alfa]), "constelaciones", f"astro-{nombre}")


# ── El ocular ────────────────────────────────────────────────────────────────
def laton(brillo, extra=0.0):
    """De la luz al color del latón: sombra tostada, medio dorado y brillo casi blanco."""
    paradas = np.array([0, 0.22, 0.48, 0.74, 1.0, 1.35])
    colores = np.array([[0.10, 0.055, 0.022], [0.34, 0.205, 0.075], [0.64, 0.445, 0.185], [0.86, 0.68, 0.36], [0.985, 0.88, 0.63], [1, 0.985, 0.92]])
    b = np.clip(brillo + extra, 0, 1.35)
    return np.stack([np.interp(b, paradas, colores[:, i]) for i in range(3)], -1).astype(np.float32)


def alumbrar(altura, escala, brillo=26, difusa=0.62, especular=0.55, ambiente=0.20):
    gy, gx = np.gradient(altura)
    n = np.stack([-gx * escala, -gy * escala, np.ones_like(altura)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    lam = np.clip(n @ LUZ, 0, 1)
    medio = LUZ + np.array([0, 0, 1], np.float32)
    medio /= np.linalg.norm(medio)
    return ambiente + difusa * lam + especular * np.clip(n @ medio, 0, 1) ** brillo


def ocular():
    lado = 1040
    r, a = polar(lado)
    r = r / 0.955                                             # deja aire para la sombra
    altura = np.zeros_like(r)
    # De afuera hacia adentro: canto moleteado, media caña, banda lisa y labio que cae hacia la lente.
    moleta = 0.5 + 0.5 * np.cos(a * 210 + r * 0)
    canto = np.clip(1 - np.abs(r - 0.965) / 0.035, 0, 1)
    altura += np.sqrt(np.clip(1 - ((r - 0.965) / 0.036) ** 2, 0, 1)) * 13 + canto ** 0.5 * moleta * 5.5
    altura += np.where((r < 0.925) & (r > 0.816), 8 * escalon(0.925, 0.917, r) * escalon(0.816, 0.824, r), 0)
    altura += np.sqrt(np.clip(1 - ((r - 0.801) / 0.014) ** 2, 0, 1)) * 11
    altura += np.where(r <= 0.788, -14 * escalon(0.735, 0.788, -r + 1.523), 0)
    altura = altura.astype(np.float32)
    luz = alumbrar(altura, 0.62)
    # El torneado: rayitas en círculo que abren el brillo en abanico, como en cualquier perilla de metal.
    vueltas = np.interp(r.ravel(), np.linspace(0, 1.05, 1500), v.azar.normal(0, 1, 1500)).reshape(r.shape).astype(np.float32)
    abanico = 0.5 + 0.5 * np.cos(2 * (a - math.atan2(-0.62, -0.52)))
    banda = escalon(0.818, 0.826, r) * (1 - escalon(0.914, 0.922, r))
    luz += banda * (0.30 * abanico ** 5 - 0.10 + vueltas * 0.030 + 0.10 * (0.5 + 0.5 * np.cos(2 * a + 1.9)) ** 9)
    viejo = ruido(lado, lado, 150, 4)
    luz -= 0.14 * (viejo - 0.42) + 0.10 * np.clip(ruido(lado, lado, 26, 3) - 0.62, 0, 1)
    luz += grano(lado, lado, 0.014)
    for donde, ancho, cuanto in ((0.927, 0.006, 0.60), (0.816, 0.005, 0.50), (0.787, 0.006, 0.55)):       # la mugre de las rendijas
        luz *= 1 - cuanto * np.exp(-((r - donde) / ancho) ** 2)
    color = laton(luz)
    color = color * (1 - 0.07 * viejo[..., None]) + 0.07 * viejo[..., None] * np.array([0.30, 0.36, 0.22], np.float32)      # algo de verdín
    # Dos líneas finas grabadas que encierran el nombre.
    for donde in (0.908, 0.832):
        color *= (1 - 0.55 * np.exp(-((r - donde) / 0.0022) ** 2))[..., None]
        color += (0.20 * np.exp(-((r - donde - 0.0040) / 0.0020) ** 2))[..., None]
    px = 2 / lado / 0.955
    alfa = (1 - escalon(0.999 - px, 0.999 + px, r)) * escalon(0.765 - px, 0.765 + px, r)
    # Su sombra sobre el papel.
    y, x = np.mgrid[0:lado, 0:lado].astype(np.float32)
    lejos = np.hypot(x - lado / 2 - 9, y - lado / 2 - 15) / (lado / 2 * 0.955)
    sombra = 0.62 * (1 - escalon(0.965, 1.045, lejos)) * escalon(0.90, 0.99, r)
    total = alfa + sombra * (1 - alfa)
    color = color * (alfa / np.maximum(total, 1e-4))[..., None]
    guardar(np.dstack([color, total]), "constelaciones", "ocular", paleta="fina")


def vidrio():
    """La lente: se oscurece hacia la orilla y le pega la ventana del cuarto en una esquina."""
    lado = 760
    r, a = polar(lado)
    y, x = np.mgrid[-1:1:lado * 1j, -1:1:lado * 1j].astype(np.float32)
    oscuro = 0.86 * escalon(0.74, 1.0, r) ** 1.7
    media = np.clip(1 - np.abs(np.hypot(x + 0.03, y + 0.05) - 0.865) / 0.055, 0, 1) * np.clip(np.cos(a - math.radians(-128)), 0, 1) ** 2.2
    chico = np.clip(1 - np.abs(np.hypot(x, y) - 0.90) / 0.030, 0, 1) * np.clip(np.cos(a - math.radians(44)), 0, 1) ** 9
    reflejo = 0.60 * media ** 1.4 + 0.42 * chico
    velo = 0.10 * np.clip(1 - np.hypot(x + 0.38, y + 0.55) / 0.85, 0, 1) ** 1.6
    claro = np.clip(reflejo + velo, 0, 1)
    alfa = claro + oscuro * (1 - claro)
    tinte = np.stack([0.80 + 0 * r, 0.90 + 0 * r, 1.0 + 0 * r], -1)
    color = tinte * (claro / np.maximum(alfa, 1e-4))[..., None] + np.array([0.012, 0.014, 0.045]) * (1 - claro / np.maximum(alfa, 1e-4))[..., None]
    alfa *= 1 - escalon(0.985, 1.0, r)
    guardar(np.dstack([color, alfa]), "constelaciones", "vidrio", paleta="fina")


# ── El cielo ─────────────────────────────────────────────────────────────────
def punto(capa, cx, cy, radio, fuerza):
    m = int(radio * 4) + 2
    x0, y0 = int(cx) - m, int(cy) - m
    y, x = np.mgrid[y0:y0 + 2 * m + 1, x0:x0 + 2 * m + 1]
    dentro = (x >= 0) & (y >= 0) & (x < capa.shape[1]) & (y < capa.shape[0])
    capa[y[dentro], x[dentro]] += (fuerza * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * radio ** 2)))[dentro]


def cielo():
    lado = 860
    a, b = ruido(lado, lado, 420, 5), ruido(lado, lado, 380, 5)
    y, x = np.mgrid[0:lado, 0:lado].astype(np.float32)
    # El humo se dobla sobre sí mismo: el mismo ruido, leído en un lugar que otro ruido movió.
    ex, ey = (x + 190 * (a - 0.5)).astype(int) % lado, (y + 190 * (b - 0.5)).astype(int) % lado
    humo, hilos = ruido(lado, lado, 300, 6)[ey, ex], ruido(lado, lado, 150, 6)[ex, ey]
    banda = np.exp(-(((x - lado / 2) * 0.55 + (y - lado / 2) * 0.83) / 250) ** 2)
    nube = np.clip((humo - 0.30) * 1.9, 0, 1) * (0.26 + 0.94 * banda)
    polvo = np.clip((hilos - 0.55) * 3.0, 0, 1) * banda
    color = np.array([0.016, 0.020, 0.058], np.float32) + nube[..., None] * (np.array([0.27, 0.17, 0.66]) * (1 - a)[..., None] + np.array([0.045, 0.40, 0.62]) * a[..., None])
    color += (np.clip(nube - 0.42, 0, 1) * np.clip(b - 0.40, 0, 1))[..., None] * np.array([1.05, 0.42, 0.95])
    color *= (1 - 0.62 * polvo)[..., None]
    color += grano(lado, lado, 0.006)[..., None]
    fria, tibia = np.zeros((lado, lado), np.float32), np.zeros((lado, lado), np.float32)
    for _ in range(2600):
        cx, cy = v.azar.random(2) * lado
        if v.azar.random() < 0.40 + 0.75 * banda[int(cy), int(cx)] * (1 - 0.8 * polvo[int(cy), int(cx)]):
            f = 0.10 + 0.85 * v.azar.random() ** 5
            punto(tibia if v.azar.random() < 0.28 else fria, cx, cy, 0.62 + 0.55 * f, f)
    color += fria[..., None] * np.array([0.80, 0.90, 1.0]) + tibia[..., None] * np.array([1.0, 0.84, 0.66])
    # Redondo: así puede girar despacio detrás de la lente sin recortarlo en cada cuadro.
    r, _ = polar(lado)
    guardar(np.dstack([np.clip(color, 0, 1), 1 - escalon(0.990, 1.0, r)]), "constelaciones", "cielo", paleta="fina")


def estrella():
    """Encendida: el núcleo blanco, el halo y cuatro destellos, como sale en una foto de telescopio."""
    lado = 220
    y, x = np.mgrid[-1:1:lado * 1j, -1:1:lado * 1j].astype(np.float32)
    r = np.hypot(x, y)
    fin = np.clip(1 - r, 0, 1)
    nucleo, halo = np.exp(-(r / 0.062) ** 2), 0.62 * np.exp(-(r / 0.15) ** 1.35) + 0.16 * np.exp(-(r / 0.42) ** 2)
    destello = sum(np.exp(-(np.abs(q) / 0.0105) ** 1.2) * np.clip(1 - np.abs(p) / 0.94, 0, 1) ** 2.6 for p, q in ((x, y), (y, x)))
    alfa = np.clip(nucleo + (halo + 0.80 * destello) * fin ** 0.8, 0, 1)
    blanco = np.clip(nucleo * 1.4 + 0.55 * destello * np.exp(-(r / 0.30) ** 2), 0, 1)[..., None]
    for nombre, tinte in (("fria", (0.55, 0.76, 1.0)), ("blanca", (0.86, 0.90, 1.0)), ("tibia", (1.0, 0.78, 0.46))):
        guardar(np.dstack([blanco + (1 - blanco) * np.array(tinte, np.float32), alfa]), "constelaciones", f"estrella-{nombre}")


# ── La nota ──────────────────────────────────────────────────────────────────
def nota():
    w, h = 880, 420
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    fibra = ruido(h, w, (3, 26), 2) * 0.5 + ruido(h, w, (26, 3), 2) * 0.5
    manchas = ruido(h, w, 240, 4)
    luz = 0.945 + 0.055 * (fibra - 0.5) - 0.07 * np.clip(manchas - 0.5, 0, 1) + grano(h, w, 0.009)
    # Alguna vez estuvo doblada en cuatro, en una bolsa.
    for lejos, signo in ((x - w * 0.52, 1), (y - h * 0.49, 1)):
        luz += signo * 0.030 * np.tanh(lejos / 5) * np.exp(-(lejos / 60) ** 2) - 0.045 * np.exp(-(lejos / 1.6) ** 2)
    orilla = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    luz -= 0.10 * np.exp(-orilla / 20) * (0.5 + manchas)
    color = np.stack([luz * 0.985, luz * 0.930, luz * 0.800], -1)
    alfa = np.clip((orilla - 3.4 * ruido(h, w, 16, 4) - 1) * 0.7, 0, 1)
    guardar(np.dstack([np.clip(color, 0, 1), alfa]), "constelaciones", "nota", paleta="fina")


def chinche():
    lado = 112
    r, a = polar(lado)
    y, x = np.mgrid[-1:1:lado * 1j, -1:1:lado * 1j].astype(np.float32)
    x, y = x * 1.45 + 0.10, y * 1.45 + 0.14
    r = np.hypot(x, y)
    altura = np.sqrt(np.clip(1 - (r / 0.98) ** 2, 0, 1)) * 20 + np.clip(1 - r / 0.60, 0, 1) ** 0.5 * 9
    luz = alumbrar(altura, 0.9, 34, 0.60, 0.85, 0.16)
    alfa = 1 - escalon(0.965, 1.0, r)
    sombra = 0.55 * (1 - escalon(0.70, 1.28, np.hypot(x - 0.16, y - 0.26)))
    total = alfa + sombra * (1 - alfa)
    guardar(np.dstack([laton(luz) * (alfa / np.maximum(total, 1e-4))[..., None], total]), "constelaciones", "chinche")


def placa():
    """Un botón: placa de latón cepillado con el filo matado. Se estira por el centro."""
    w, h = 440, 116
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    radio, borde = 20, 7
    dx, dy = np.maximum(np.abs(x - (w - 1) / 2) - (w / 2 - radio), 0), np.maximum(np.abs(y - (h - 1) / 2) - (h / 2 - radio), 0)
    adentro = radio - np.hypot(dx, dy)
    adentro = np.where((dx > 0) & (dy > 0), adentro, np.minimum(np.minimum(x + 1, w - x), np.minimum(y + 1, h - y)))
    altura = np.minimum(adentro, borde) * 1.0
    luz = alumbrar(altura, 0.75, 20, 0.62, 0.42, 0.20)
    plano = escalon(borde - 1, borde + 1, adentro)
    cepillo = np.repeat(v.azar.normal(0, 1, (h, 1)), w, 1) * 0.022 + ruido(h, w, (1, 90), 2) * 0.09 - 0.045
    luz += plano * (cepillo + 0.10 - 0.20 * (y / h) + 0.12 * np.exp(-((x - w * 0.30 + (y - h / 2) * 0.8) / 60) ** 2))
    luz -= 0.10 * (ruido(h, w, 60, 3) - 0.4) * plano
    luz += grano(h, w, 0.012)
    guardar(np.dstack([laton(luz), np.clip(adentro, 0, 1)]), "constelaciones", "placa")


# ── Sudo ─────────────────────────────────────────────────────────────────────
def sudo():
    """Su retrato de siempre, pasado a grabado: líneas que engordan donde hay luz, y su contorno."""
    retrato = Image.open(v.PLASMOIDES / "org.andromeda.despegue/contents/images/sudo-piloto-saluda@2x.png").convert("RGBA")
    retrato = retrato.crop(retrato.getchannel("A").getbbox())
    ancho = 1020                                              # se graba al triple y se reduce
    a = np.asarray(retrato.resize((ancho, round(ancho * retrato.height / retrato.width)), Image.LANCZOS), np.float32) / 255
    lum = np.where(a[..., 3] > 0.02, (a[..., :3] @ np.array([0.30, 0.56, 0.14], np.float32)), 0) * a[..., 3]
    llena = suave(lum, 5)
    llena = np.clip((llena / max(1e-6, np.percentile(llena[a[..., 3] > 0.5], 97))), 0, 1) ** 0.80
    h, w = llena.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    # Las líneas siguen el bulto: se comban donde cambia la luz.
    fase = (y + 0.22 * x + 42 * suave(lum, 26)) * 2 * math.pi / 15.5
    raya = 0.5 + 0.5 * np.cos(fase)
    tinta = 1 / (1 + np.exp(-(llena * 1.24 - 0.14 - raya) * 14))
    gy, gx = np.gradient(suave(lum, 4))
    fx = np.gradient(suave(a[..., 3], 4))
    contorno = np.clip(np.hypot(gx, gy) * 15 - 0.32, 0, 1) + np.clip(np.hypot(*fx) * 22 - 0.30, 0, 1)
    alfa = np.clip(tinta * a[..., 3] + contorno, 0, 1)
    fin = (340, round(340 * h / w))
    alfa = np.asarray(Image.fromarray((alfa * 255).astype(np.uint8)).resize(fin, Image.LANCZOS), np.float32) / 255
    alfa *= np.clip((ruido(fin[1], fin[0], 5, 2) - 0.10) * 4.5, 0.62, 1)
    guardar(np.dstack([np.broadcast_to(ORO, (*alfa.shape, 3)), alfa]), "constelaciones", "sudo")


if __name__ == "__main__":
    todas = {f.__name__: f for f in (papel, astro, ocular, vidrio, cielo, estrella, nota, chinche, placa, sudo)}
    for cual in sys.argv[1:] or todas:
        v.azar = np.random.default_rng([20261224, *cual.encode()])           # cada una sale igual aunque se haga sola
        todas[cual]()
