#!/usr/bin/env python3
"""Andromeda Linux — imágenes de las caras del Cubo.

Estudio, la cara 2: una consola con costados de madera.

  panel-…       aluminio cepillado, anodizado negro o esmalte crema
  madera-…      los costados: nogal, maple y ébano
  tecla-…       las teclas de hule, apagada y encendida de cada color, para estirarlas (9 partes)
  vu…, vidrio   el medidor de aguja: carátula, marco y cristal
  boton-…       los botones grandes
  cinta-…       la cinta de papel donde van los nombres de los canales, con plumón
  foco-…        los foquitos de «¿Por qué no suena?»
  calcomania    Sudo, pegado en la consola (sale de su imagen de Despegue)
  perilla, fader, tornillo, palanca    en volumen

Papel, la cara 5: una mesa de madera con la luz de una lámpara, una hoja y lo que hay alrededor.

  mesa          los tablones, con sus vetas, sus nudos y la luz que llega de arriba a la izquierda
  papel-…       el grano de la hoja (blanca, crema y noche); se repite sin costura
  sombra        la sombra de una hoja, para estirarla (9 partes)
  aro-1…3       los aros que deja la taza: uno por cada café que te terminas
  cafe          el café, con su espuma en la orilla y la ventana reflejada
  taza, lapiz, audifonos, dado, clavija, enchufe    en volumen (los dibuja objetos.c)
  sonidos       las teclas de la máquina, su campana y las notas de cuando se acaba el café

    python3 assets/cubo/generar.py [cuáles…]     requiere numpy, opencv, cairocffi y gcc
"""

import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
CARAS = RAIZ / "system_files/usr/share/andromeda/caras"
LETRAS = RAIZ / "system_files/usr/share/fonts/andromeda"
azar = np.random.default_rng(20261224)

# Las letras salen de las que trae Andromeda, no de las que tenga este equipo.
_letras = Path(tempfile.mkdtemp(prefix="letras-")) / "fonts.conf"
_letras.write_text(f'<?xml version="1.0"?><fontconfig><dir>{LETRAS}</dir><cachedir>{_letras.parent}</cachedir></fontconfig>')
os.environ["FONTCONFIG_FILE"] = str(_letras)
import cairocffi as cairo  # noqa: E402  (lee la variable de arriba)


# ── Herramientas ─────────────────────────────────────────────────────────────
def ruido(h, w, celda, octavas=1, azar=azar):
    """Nubes suaves entre 0 y 1; celda es su tamaño en pixeles (alto, ancho)."""
    ch, cw = (celda, celda) if np.isscalar(celda) else celda
    total, peso, suma = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octavas):
        n = azar.random((max(4, math.ceil(h / ch) + 4), max(4, math.ceil(w / cw) + 4)), np.float32)
        total += peso * cv2.resize(n, (round(n.shape[1] * cw), round(n.shape[0] * ch)), interpolation=cv2.INTER_CUBIC)[round(ch):round(ch) + h, round(cw):round(cw) + w]
        suma, peso, ch, cw = suma + peso, peso * 0.5, max(ch / 2, 1), max(cw / 2, 1)
    return np.clip(total / suma, 0, 1)


def periodico(lado, filtro):
    """Ruido que se repite sin costura: blanco, filtrado por frecuencia. Media 0 y desviación 1."""
    fy, fx = np.meshgrid(np.fft.fftfreq(lado), np.fft.rfftfreq(lado), indexing="ij")
    a = np.fft.irfft2(np.fft.rfft2(azar.standard_normal((lado, lado))) * filtro(fx, fy), s=(lado, lado))
    return ((a - a.mean()) / a.std()).astype(np.float32)


def escalon(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def mezcla(paleta, t):
    """Una rampa de colores: [(posición, (r, g, b) de 0 a 1), …]."""
    lugares = [p for p, _ in paleta]
    return np.stack([np.interp(t, lugares, [c[i] for _, c in paleta]) for i in range(3)], -1).astype(np.float32)


def guardar(a, ruta, calidad=90):
    """RGB o RGBA de 0 a 1, en WebP."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    x = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    x = x[..., [2, 1, 0, 3]] if x.shape[-1] == 4 else x[..., ::-1]
    cv2.imwrite(str(ruta), x, [cv2.IMWRITE_WEBP_QUALITY, calidad])
    print(ruta.relative_to(CARAS), f"{x.shape[1]}×{x.shape[0]}", ruta.stat().st_size // 1024, "kB")


def objeto(nombre, ancho, alto, muestras=4):
    """Un objeto de objetos.c, en RGBA de 0 a 1."""
    with tempfile.TemporaryDirectory() as carpeta:
        programa = Path(carpeta) / "objetos"
        subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-o", programa, AQUI / "objetos.c", "-lm"], check=True)
        crudo = subprocess.run([programa, nombre, str(ancho), str(alto), str(muestras)], check=True, capture_output=True).stdout
    return np.frombuffer(crudo, np.uint16).reshape(alto, ancho, 4).astype(np.float32) / 65535


# ── La mesa ──────────────────────────────────────────────────────────────────
MADERA = [(0.0, (0.135, 0.066, 0.030)), (0.30, (0.265, 0.140, 0.064)), (0.58, (0.415, 0.235, 0.110)), (0.80, (0.540, 0.325, 0.160)), (1.0, (0.680, 0.440, 0.235))]


def tablon(h, w):
    """Una tabla cortada a lo largo del tronco: las vetas son las curvas de nivel de los anillos."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    centro = h * azar.uniform(0.15, 0.85)
    # El tronco no es recto: el corazón sube y baja despacio, y los nudos apartan las vetas.
    deriva = (ruido(h, w, (1200, 2100), 2) - 0.5) * h * 0.95 + (ruido(h, w, (260, 900), 2) - 0.5) * h * 0.20
    lejos = y - centro + deriva
    nudo = np.zeros((h, w), np.float32)
    for _ in range(azar.integers(0, 3)):
        nx, ny, r = azar.uniform(0.05, 0.95) * w, azar.uniform(0.2, 0.8) * h, azar.uniform(9, 17)
        aparta = np.exp(-((x - nx) / (r * 11)) ** 2 - ((y - ny) / (r * 3.4)) ** 2)
        lejos += np.tanh((y - ny) / (r * 0.9)) * r * 2.6 * aparta
        d = np.hypot((x - nx) / (r * 2.1), (y - ny) / r) + 0.25 * (ruido(h, w, 40, 2) - 0.5)
        nudo += -0.55 * np.exp(-(d / 0.85) ** 2) - 0.16 * np.exp(-((d - 1.5) / 0.35) ** 2) - 0.10 * np.exp(-(d / 3.2) ** 2)
    # La fibra corre a lo largo: rayas finísimas, de varios anchos.
    fibra = sum(k * (ruido(h, w, (alto, largo)) - 0.5) for k, alto, largo in ((0.30, 1.5, 240), (0.34, 2.6, 520), (0.30, 5.5, 900), (0.30, 13, 1300)))
    anillo = np.sqrt((lejos / h) ** 2 + 0.0035) * 10.5 + (ruido(h, w, (34, 1400), 2) - 0.5) * 0.8 + fibra * 0.55
    f = anillo - np.floor(anillo)
    # Cada anillo empieza claro y oscurece hacia el final; el cambio es rápido, no un corte.
    vena = -0.21 * escalon(0.12, 0.93, f) ** 1.5 * escalon(1.0, 0.90, f)
    fuerza = 0.45 + 1.0 * ruido(h, w, (220, 1100), 2)
    poro = escalon(0.74, 0.92, ruido(h, w, (1.6, 30))) * escalon(0.42, 0.70, ruido(h, w, (30, 260), 2))
    ancha = 0.30 * (ruido(h, w, (120, 1500), 2) - 0.5) + 0.22 * (ruido(h, w, (420, 760), 2) - 0.5)
    return 0.62 + vena * fuerza + 0.62 * fibra - 0.17 * poro + ancha + nudo + azar.uniform(-0.06, 0.05)


def mesa():
    w, h = 2560, 1600
    orillas = [0, round(h * 0.222), round(h * 0.483), round(h * 0.722), h]
    tono = np.zeros((h, w), np.float32)
    junta = np.zeros((h, w), np.float32)
    y = np.arange(h, dtype=np.float32)[:, None]
    for a, b in zip(orillas, orillas[1:]):
        tono[a:b] = tablon(b - a, w)
    borde = (ruido(1, w, (1, 160), 2)[0] - 0.5) * 2.4
    for a in orillas[1:-1]:
        junta += -0.80 * np.exp(-((y - a - borde) / 2.0) ** 2) - 0.16 * np.exp(-np.abs(y - a - borde) / 13) + 0.20 * np.exp(-((y - a - 4.4 - borde) / 1.5) ** 2)
    a = mezcla(MADERA, np.clip(tono, 0, 1))
    # El barniz: la luz resbala a lo largo de la fibra.
    canto = np.gradient(cv2.GaussianBlur(tono, (0, 0), 1.0), axis=0) * 1.3
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lampara = np.exp(-(((xx - w * 0.27) / (w * 0.50)) ** 2 + ((yy - h * 0.04) / (h * 0.72)) ** 2))
    lejos = np.hypot((xx - w * 0.38) / w, (yy - h * 0.32) / h)
    luz = 0.60 + 0.72 * lampara + 0.14 * (ruido(h, w, 700, 1) - 0.5) - 0.40 * escalon(0.36, 0.95, lejos)
    a *= np.clip(luz + canto * (0.4 + lampara) + junta, 0.02, 2)[..., None]
    a += (lampara ** 3 * (0.045 + 0.05 * (ruido(h, w, (2, 520)) - 0.5)))[..., None] * np.array([1.0, 0.80, 0.52], np.float32)
    guardar(a + azar.normal(0, 0.006, (h, w, 1)).astype(np.float32), CARAS / "papel/imagenes/mesa.webp", 86)


def papel():
    """La hoja: fibras prensadas, en sus tres colores."""
    n = 512

    def fibras(angulo, largo, ancho):
        c, s = math.cos(angulo), math.sin(angulo)
        return lambda fx, fy: np.exp(-(((fx * c + fy * s) * largo) ** 2 + ((-fx * s + fy * c) * ancho) ** 2) * 4)
    alto = sum(periodico(n, fibras(an, 30, 5)) for an in (0.35, 0.95, 1.6, 2.4, 2.9)) / 5 + 0.55 * periodico(n, lambda fx, fy: np.exp(-((np.hypot(fx, fy) * 9) ** 2)))
    alto = alto / alto.std()
    luz = (np.roll(alto, 1, 0) - np.roll(alto, -1, 0)) * 0.72 + (np.roll(alto, 1, 1) - np.roll(alto, -1, 1)) * 0.52
    nube = periodico(n, lambda fx, fy: np.exp(-((np.hypot(fx, fy) * 120) ** 2)))
    a = (0.952 + 0.0145 * luz + 0.0065 * nube + 0.004 * azar.standard_normal((n, n)))[..., None].astype(np.float32)
    for nombre, color, fuerza in (("blanca", (1.0, 0.982, 0.936), 1.0), ("crema", (0.985, 0.915, 0.765), 1.15), ("noche", (0.128, 0.130, 0.190), 2.4)):
        guardar((1 + (a / 0.952 - 1) * fuerza) * 0.952 * np.array(color, np.float32), CARAS / f"papel/imagenes/papel-{nombre}.webp", 92)


def sombra():
    guardar(caida(), CARAS / "papel/imagenes/sombra.webp", 95)
    guardar(caida(), ESTUDIO / "sombra.webp", 95)


def caida():
    """Dos sombras en una: la que toca la hoja y la que cae más lejos. El centro no importa: la tapa la hoja."""
    n, m = 192, 64
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    dentro = np.zeros((n, n), np.float32)
    dentro[m:n - m, m:n - m] = 1
    s = 0.34 * cv2.GaussianBlur(np.roll(dentro, (3, 2), (0, 1)), (0, 0), 3.2) + 0.60 * cv2.GaussianBlur(np.roll(dentro, (16, 11), (0, 1)), (0, 0), 14)
    a = np.zeros((n, n, 4), np.float32)
    a[..., :3] = (0.055, 0.022, 0.008)
    a[..., 3] = np.clip(s, 0, 1)
    return a


def aros():
    for cual in (1, 2, 3):
        n = 420
        y, x = np.mgrid[0:n, 0:n].astype(np.float32) - n / 2
        an = np.arctan2(y, x)
        vuelta = sum(azar.uniform(0.3, 1) * np.cos(k * an + azar.uniform(0, 6.28)) / k for k in range(1, 7))
        r = np.hypot(x, y) - 168 - 2.2 * vuelta
        # El líquido se junta en la orilla de afuera; en un tramo la taza no tocó.
        carga = np.clip(0.55 + 0.42 * vuelta / 1.6 + 0.5 * (ruido(n, n, 60, 2) - 0.5), 0.03, 1)
        raya = np.exp(-((r - 1.5) / 2.0) ** 2) * 0.85 + 0.42 * escalon(-15, 1, r) * escalon(4, 1, r) + 0.10 * escalon(-46, -4, r) * escalon(2, -6, r) * ruido(n, n, 30, 3)
        a = np.zeros((n, n, 4), np.float32)
        a[..., :3] = (0.070, 0.026, 0.008)
        a[..., 3] = np.clip(raya * carga * 1.25, 0, 0.92)
        guardar(a, CARAS / f"papel/imagenes/aro-{cual}.webp", 88)


def cafe():
    n = 420
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) - n / 2 + 0.5
    r, an = np.hypot(x, y) / (n / 2 - 2), np.arctan2(y, x)
    a = mezcla([(0, (0.185, 0.085, 0.038)), (0.62, (0.150, 0.066, 0.028)), (0.88, (0.105, 0.042, 0.016)), (1, (0.075, 0.028, 0.010))], r)
    # La espuma se queda pegada a la orilla, en burbujas y girones que dan la vuelta.
    giro = np.stack([r * np.cos(an + r * 2.1), r * np.sin(an + r * 2.1)])
    nubes = cv2.remap(ruido(700, 700, 74, 4), ((giro[0] + 1.2) * 280).astype(np.float32), ((giro[1] + 1.2) * 280).astype(np.float32), cv2.INTER_LINEAR)
    espuma = escalon(0.80, 0.985, r + 0.10 * (nubes - 0.5)) * 0.95 + escalon(0.60, 0.80, nubes) * escalon(0.35, 0.95, r) * 0.42
    burbuja = escalon(0.70, 0.95, ruido(n, n, 5, 1)) * escalon(0.86, 0.96, r)
    a = a + (np.array([0.62, 0.385, 0.195], np.float32) - a) * np.clip(espuma * (0.62 + 0.5 * burbuja), 0, 1)[..., None]
    # La ventana del cuarto, reflejada.
    u, v = x / n * 2, y / n * 2
    cu, cv_ = u * math.cos(0.32) + v * math.sin(0.32) + 0.30, -u * math.sin(0.32) + v * math.cos(0.32) + 0.40
    ventana = escalon(0.215, 0.185, np.abs(cu)) * escalon(0.17, 0.145, np.abs(cv_)) * (1 - 0.85 * escalon(0.022, 0.012, np.abs(cu))) * (1 - 0.85 * escalon(0.022, 0.012, np.abs(cv_)))
    a = a + (np.array([1.0, 0.88, 0.70], np.float32) - a) * (0.42 * cv2.GaussianBlur(ventana.astype(np.float32), (0, 0), 1.6))[..., None]
    sale = np.dstack([a, escalon(1.0, 0.985, r)]).astype(np.float32)
    guardar(sale, CARAS / "papel/imagenes/cafe.webp", 90)


def taza():
    guardar(objeto("taza", 760, 760), CARAS / "papel/imagenes/taza.webp", 92)


def audifonos():
    guardar(objeto("audifonos", 760, 760), CARAS / "papel/imagenes/audifonos.webp", 92)


def dado():
    guardar(objeto("dado5", 300, 300, 5), CARAS / "papel/imagenes/dado.webp", 92)


def red():
    """El cable y su enchufe, a la misma escala: 200 pixeles por unidad."""
    guardar(objeto("clavija", 620, 620), CARAS / "papel/imagenes/clavija.webp", 92)
    guardar(objeto("enchufe", 340, 340), CARAS / "papel/imagenes/enchufe.webp", 92)


def lapiz():
    a = objeto("lapiz", 1200, 200)
    # El letrero, estampado en oro sobre la cara de arriba.
    h, w = a.shape[:2]
    hoja = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
    c = cairo.Context(hoja)
    c.select_font_face("IM FELL English", cairo.FONT_SLANT_ITALIC)
    c.set_font_size(25)
    c.move_to(640, 107)
    c.show_text("Andromeda  2B")
    c.fill()
    paso = hoja.get_stride()
    tinta = np.frombuffer(bytes(hoja.get_data()), np.uint8).reshape(h, paso)[:, :w].astype(np.float32) / 255
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    oro = np.stack([0.93 - 0.16 * np.sin(x / 31), 0.77 - 0.16 * np.sin(x / 31), 0.44 - 0.12 * np.sin(x / 31)], -1).astype(np.float32)
    k = (tinta * (0.80 + 0.35 * (ruido(h, w, 3, 2) - 0.5)))[..., None]
    a[..., :3] += (oro - a[..., :3]) * np.clip(k, 0, 1)
    guardar(a, CARAS / "papel/imagenes/lapiz.webp", 92)


# ── La consola del Estudio ───────────────────────────────────────────────────
ESTUDIO = CARAS / "consola/imagenes"


def paneles():
    w, h = 2400, 1350
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    luz = 1.16 - 0.30 * np.hypot((x - w * 0.24) / w, (y - h * 0.02) / h * 0.8) + 0.05 * (ruido(h, w, 700) - 0.5)
    canto = 1 + 0.35 * np.exp(-y / 2.2) - 0.30 * np.exp(-(h - y) / 3)
    raya = 0.55 * (ruido(h, w, (1.15, 700)) - 0.5) + 0.45 * (ruido(h, w, (1.7, 1900)) - 0.5) + 0.40 * (ruido(h, w, (4.5, 2400)) - 0.5) + 0.22 * (ruido(h, w, (16, 2600)) - 0.5)
    brillo = np.exp(-(((x - w * 0.30) / (w * 0.24)) ** 2)) * (0.6 + 0.8 * ruido(h, w, (3, 1500)))
    aluminio = (0.62 + 0.20 * raya + 0.075 * brillo)[..., None] * np.array([0.985, 1.0, 1.035], np.float32)
    guardar(aluminio * (luz * canto)[..., None], ESTUDIO / "panel-aluminio.webp", 84)
    negro = (0.092 + 0.040 * raya + 0.030 * brillo)[..., None] * np.array([1.0, 0.985, 1.06], np.float32)
    guardar(negro * (luz * canto)[..., None] + azar.normal(0, 0.004, (h, w, 1)).astype(np.float32), ESTUDIO / "panel-negro.webp", 84)
    # Esmalte horneado: piel de naranja, y golpecitos en las orillas donde asoma el metal.
    piel = cv2.GaussianBlur(ruido(h, w, 5, 2), (0, 0), 1.1)
    relieve = np.gradient(piel, axis=0) * 0.30 + np.gradient(piel, axis=1) * 0.23
    orilla = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y))
    golpe = escalon(0.90, 0.93, ruido(h, w, (17, 26), 2) + 0.17 * np.exp(-orilla / 13))
    crema = np.array([0.845, 0.795, 0.670], np.float32) * (1 + relieve + 0.05 * (ruido(h, w, 340, 2) - 0.5))[..., None]
    crema += (np.array([0.46, 0.45, 0.46], np.float32) - crema) * (golpe * escalon(40, 6, orilla))[..., None]
    guardar(crema * (luz * canto)[..., None], ESTUDIO / "panel-crema.webp", 84)


MAPLE = [(0.0, (0.330, 0.190, 0.090)), (0.35, (0.560, 0.365, 0.190)), (0.62, (0.730, 0.525, 0.310)), (0.85, (0.830, 0.640, 0.410)), (1.0, (0.900, 0.735, 0.510))]
EBANO = [(0.0, (0.020, 0.014, 0.012)), (0.45, (0.062, 0.046, 0.040)), (0.75, (0.120, 0.090, 0.076)), (1.0, (0.200, 0.150, 0.125))]


def maderas():
    largo, ancho = 1350, 170
    for nombre, paleta in (("nogal", MADERA), ("maple", MAPLE), ("ebano", EBANO)):
        a = mezcla(paleta, np.clip(cv2.rotate(tablon(ancho, largo), cv2.ROTATE_90_CLOCKWISE), 0, 1))
        x = np.arange(ancho, dtype=np.float32)[None, :]
        y = np.arange(largo, dtype=np.float32)[:, None]
        # Un listón redondeado y barnizado, con la luz arriba a la izquierda.
        forma = 0.74 + 0.42 * np.exp(-((x - 34) / 30) ** 2) - 0.52 * escalon(128, 170, x) - 0.38 * escalon(12, 0, x)
        a = a * (forma * (1.10 - 0.34 * y / largo))[..., None] + (0.17 * np.exp(-((x - 30) / 7) ** 2) * (0.7 + 0.5 * ruido(largo, ancho, (300, 9))) * np.exp(-y / 900))[..., None]
        guardar(a, ESTUDIO / f"madera-{nombre}.webp", 88)


LUCES = {"acordes": (0.48, 0.90, 0.64), "platillos": (0.36, 0.84, 0.94), "caja": (1.0, 0.74, 0.28), "bombo": (1.0, 0.40, 0.26), "bajo": (0.66, 0.53, 1.0)}


def teclas():
    hule(176, 268, "tecla", LUCES)
    hule(640, 268, "acorde", {"acordes": LUCES["acordes"]})


def hule(w, h, clase, luces):
    """Hule translúcido con una luz adentro. Con margen para el resplandor: 24 pixeles por lado."""
    m, r = 24, 17
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    qx, qy = np.abs(x - w / 2) - (w / 2 - m - r), np.abs(y - h / 2) - (h / 2 - m - r)
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r       # < 0 adentro
    dentro = escalon(0.8, -0.8, d)
    alto = 1 - np.clip(1 + d / 15, 0, 1) ** 2.4
    nx, ny = -np.gradient(alto, axis=1) * 9, -np.gradient(alto, axis=0) * 9
    nz = 1 / np.sqrt(nx ** 2 + ny ** 2 + 1)
    sombreado = np.clip((nx * -0.42 + ny * -0.60 + 0.68) * nz, 0, 1)
    filo = np.clip((nx * -0.45 + ny * -0.75 + 0.35) * nz, 0, 1) ** 9
    grano = ruido(h, w, 1.6) - 0.5
    hueco = np.clip(0.62 * np.exp(-np.maximum(d, 0) / 5.5) + 0.20 * np.exp(-np.maximum(np.hypot(np.maximum(qx, 0), np.maximum(qy - 7, 0)) - r, 0) / 8), 0, 0.82) * (1 - dentro)

    def tecla(nombre, color, luz):
        gris = (0.060 + 0.185 * sombreado + 0.024 * grano + 0.42 * filo)[..., None] * np.array([1.0, 0.985, 1.05], np.float32)
        if luz:
            c = np.array(color, np.float32)
            foco = np.exp(-(((x - w / 2) / (w * 0.44)) ** 2 + ((y - h * 0.46) / (h * 0.40)) ** 2))
            prende = (0.44 + 0.62 * foco * luz + 0.16 * sombreado + 0.030 * grano)[..., None] * c
            blanco = (np.clip(foco * luz - 0.52, 0, 1) * 0.95)[..., None]
            cuerpo = prende + (1 - prende) * blanco + filo[..., None] * 0.30
            a = np.zeros((h, w, 4), np.float32)
            halo = np.exp(-np.maximum(d, 0) / 9.5) * 0.62 * luz * (1 - dentro)
            total = np.clip(halo + hueco * 0.5, 0, 1)
            a[..., :3] = cuerpo * dentro[..., None] + (c * (halo / np.maximum(total, 1e-4))[..., None]) * (1 - dentro)[..., None]
            a[..., 3] = np.maximum(dentro, total * escalon(24, 14, d))
        else:
            a = np.dstack([gris * dentro[..., None], np.maximum(dentro, hueco * escalon(24, 14, d))]).astype(np.float32)
        guardar(a, ESTUDIO / f"{clase}-{nombre}.webp", 90)
    tecla("apagada", None, 0)
    for nombre, color in luces.items():
        tecla(nombre, color, 0.92)
    tecla("ahora", (1.0, 0.97, 0.90), 1.25)


def vu():
    """El medidor: carátula iluminada por dentro, su escala y su caja. La aguja la mueve la ventana."""
    w, h = 720, 460
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    foco = np.exp(-(((x - w / 2) / (w * 0.56)) ** 2 + ((y - h * 1.02) / (h * 0.86)) ** 2))
    fibra = ruido(h, w, 2.4, 2) - 0.5
    for nombre, luz in (("vu", 1.0), ("vu-apagado", 0.0)):
        base = np.array([0.97, 0.80, 0.50], np.float32) * (0.62 + 0.50 * foco)[..., None] if luz else np.array([0.66, 0.605, 0.49], np.float32) * (0.72 + 0.20 * foco)[..., None]
        a = base * (1 + 0.035 * fibra)[..., None]
        hoja = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(hoja)
        cx, cy, r = w / 2, h * 1.03, 318

        def angulo(db):
            """Grados desde la vertical, con la ley de un VU: la mitad de la escala son los últimos 6 dB."""
            return math.radians(-46 + 92 * min(1.04, 10 ** (db / 20) / 10 ** (3 / 20)) - 90)
        tinta, rojo = (0.13, 0.085, 0.05), (0.72, 0.12, 0.06)
        c.set_line_width(4)
        c.set_source_rgb(*tinta)
        c.arc(cx, cy, r, math.radians(-46 - 90), angulo(0))
        c.stroke()
        c.set_line_width(15)
        c.set_source_rgb(*rojo)
        c.arc(cx, cy, r + 5.5, angulo(0), angulo(3))
        c.stroke()
        c.select_font_face("Tomorrow", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        for db in (-20, -10, -7, -5, -3, -2, -1, 0, 1, 2, 3):
            an, largo = angulo(db), 40 if db in (-20, -10, -5, 0, 3) else 28
            c.set_source_rgb(*(rojo if db > 0 else tinta))
            c.set_line_width(5 if largo == 40 else 3.4)
            c.move_to(cx + math.cos(an) * r, cy + math.sin(an) * r)
            c.line_to(cx + math.cos(an) * (r + largo), cy + math.sin(an) * (r + largo))
            c.stroke()
            if db not in (-2, 1):
                c.set_font_size(29)
                texto = f"+{db}" if db > 0 else str(abs(db))
                _, _, tw, th, _, _ = c.text_extents(texto)
                c.move_to(cx + math.cos(an) * (r + 62) - tw / 2, cy + math.sin(an) * (r + 62) + th / 2)
                c.show_text(texto)
        c.set_source_rgb(*tinta)
        c.select_font_face("IM FELL English", cairo.FONT_SLANT_ITALIC)
        c.set_font_size(78)
        _, _, tw, _, _, _ = c.text_extents("VU")
        c.move_to(cx - tw / 2 - 4, h * 0.70)
        c.show_text("VU")
        d = np.frombuffer(bytes(hoja.get_data()), np.uint8).reshape(h, hoja.get_stride() // 4, 4)[:, :w].astype(np.float32) / 255
        a = a * (1 - d[..., 3:]) + d[..., [2, 1, 0]]
        # La sombra de la caja sobre la carátula, y la tapa negra donde nace la aguja.
        a *= (1 - 0.62 * np.exp(-y / 17) - 0.34 * np.exp(-x / 13) - 0.20 * np.exp(-(w - x) / 12))[..., None]
        guardar(a.astype(np.float32), ESTUDIO / f"{nombre}.webp", 88)
    # El cristal: un reflejo de la ventana, que cruza en diagonal.
    k = x * 0.80 + y * 0.62
    banda = escalon(96, 120, k) * escalon(300, 276, k) * 0.16 + escalon(330, 342, k) * escalon(384, 372, k) * 0.09
    v = np.zeros((h, w, 4), np.float32)
    v[..., :3] = 1
    v[..., 3] = np.clip(banda * (1 - 0.6 * y / h) + 0.10 * np.exp(-y / 5), 0, 1)
    guardar(v, ESTUDIO / "vidrio.webp", 90)


def botones():
    """Dos botones anchos de baquelita (negro y ámbar), para estirarlos: 20 pixeles de margen."""
    w, h, m, r = 240, 132, 20, 15
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    qx, qy = np.abs(x - w / 2) - (w / 2 - m - r), np.abs(y - h / 2) - (h / 2 - m - r)
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    dentro = escalon(0.8, -0.8, d)
    for nombre, color, hondo in (("negro", (0.105, 0.100, 0.115), 0), ("negro-abajo", (0.075, 0.072, 0.084), 1), ("ambar", (0.93, 0.60, 0.17), 0), ("ambar-abajo", (0.80, 0.49, 0.12), 1)):
        alto = 1 - np.clip(1 + d / (9 if hondo else 13), 0, 1) ** 2.2
        nx, ny = -np.gradient(alto, axis=1) * 8, -np.gradient(alto, axis=0) * 8 - 0.10 * (y - h / 2) / (h / 2)
        nz = 1 / np.sqrt(nx ** 2 + ny ** 2 + 1)
        s = np.clip((nx * -0.40 + ny * -0.66 + 0.66) * nz, 0, 1)
        filo = np.clip((nx * -0.4 + ny * -0.8 + 0.35) * nz, 0, 1) ** 10
        c = np.array(color, np.float32) * (0.38 + 1.02 * s + 0.05 * (ruido(h, w, 2) - 0.5))[..., None] + filo[..., None] * (0.20 if hondo else 0.42)
        cae = np.hypot(np.maximum(qx, 0), np.maximum(np.abs(y - h / 2 - (1 if hondo else 5)) - (h / 2 - m - r), 0)) - r
        sombra_ = np.clip(0.72 * np.exp(-np.maximum(cae, 0) / (3 if hondo else 7)), 0, 1) * escalon(20, 9, d)
        guardar(np.dstack([c * dentro[..., None] + np.array([0.02, 0.012, 0.01], np.float32) * (1 - dentro)[..., None], np.maximum(dentro, sombra_)]).astype(np.float32), ESTUDIO / f"boton-{nombre}.webp", 90)


def marco():
    """La caja del medidor: baquelita con su bisel, el hueco de la carátula y la tapa donde nace la aguja."""
    w, h, m = 840, 580, 60                               # la carátula mide 720×460 y va en 60, 60
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5

    def recuadro(cx, cy, a, b, r):
        qx, qy = np.abs(x - cx) - (a - r), np.abs(y - cy) - (b - r)
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    fuera = recuadro(w / 2, h / 2, w / 2 - 26, h / 2 - 26, 34)
    hueco = recuadro(w / 2, h / 2, w / 2 - m, h / 2 - m, 12)
    tapa = recuadro(w / 2, h - m + 6, 112, 48, 22)
    adentro = np.maximum(hueco, -tapa)                    # lo que se ve de la carátula
    d = np.maximum(fuera, -adentro)
    alto = 1 - np.clip(1 + d / 13, 0, 1) ** 2.2
    nx, ny = -np.gradient(alto, axis=1) * 8, -np.gradient(alto, axis=0) * 8
    nz = 1 / np.sqrt(nx ** 2 + ny ** 2 + 1)
    luz = np.clip((nx * -0.40 + ny * -0.66 + 0.66) * nz, 0, 1)
    filo = np.clip((nx * -0.4 + ny * -0.8 + 0.35) * nz, 0, 1) ** 9
    cuerpo = np.array([0.050, 0.046, 0.054], np.float32) * (0.45 + 1.15 * luz + 0.10 * (ruido(h, w, 2) - 0.5) + 0.25 * (ruido(h, w, 180, 2) - 0.5))[..., None] + (0.34 * filo)[..., None]
    lleno = escalon(0.8, -0.8, d)
    cae = recuadro(w / 2 + 5, h / 2 + 12, w / 2 - 26, h / 2 - 26, 34)
    sombra_ = np.clip(0.80 * np.exp(-np.maximum(cae, 0) / 8), 0, 1) * escalon(26, 12, fuera) * escalon(-1, 1, fuera)
    dentro_ = np.clip(0.55 * np.exp(-np.maximum(-hueco, 0) / 9), 0, 1) * escalon(1, -1, adentro) + np.clip(0.60 * np.exp(-np.maximum(recuadro(w / 2 + 4, h - m + 12, 112, 48, 22), 0) / 7), 0, 1) * escalon(1, -1, adentro)
    a = np.zeros((h, w, 4), np.float32)
    a[..., :3] = cuerpo * lleno[..., None] + np.array([0.03, 0.015, 0.008], np.float32) * (1 - lleno)[..., None]
    a[..., 3] = np.maximum(lleno, np.clip(sombra_ + dentro_, 0, 0.9))
    guardar(a, ESTUDIO / "vu-marco.webp", 92)


def cinta():
    """Cinta de papel, de la que se pega en las consolas: rizada, rota a mano en las puntas."""
    w, h = 420, 104
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    for cual in (1, 2, 3):
        punta = [26 + 9 * (ruido(h, 1, (7, 1), 3)[:, 0] - 0.5) + 5 * (ruido(h, 1, (2.5, 1))[:, 0] - 0.5) for _ in range(2)]
        izq, der = x - punta[0][:, None], (w - x) - punta[1][:, None]
        lado = np.minimum(y - 16 - 0.8 * (ruido(1, w, (1, 60))[0] - 0.5), h - 16 - y)
        d = np.minimum(np.minimum(izq, der), lado)
        rizo = ruido(h, w, (22, 2.6), 2) - 0.5            # las arruguitas van a lo ancho
        relieve = np.gradient(cv2.GaussianBlur(rizo, (0, 0), 0.9), axis=1) * 0.62
        color = np.array([0.955, 0.930, 0.865], np.float32) * (0.965 + relieve + 0.03 * rizo + 0.06 * (ruido(h, w, 90, 2) - 0.5) + 0.05 * np.exp(-d / 3))[..., None]
        a = np.zeros((h, w, 4), np.float32)
        lleno = escalon(-0.7, 0.7, d)
        s = cv2.GaussianBlur(np.roll(lleno, (4, 3), (0, 1)).astype(np.float32), (0, 0), 3.0) * 0.55
        a[..., :3] = color * lleno[..., None] + 0.02 * (1 - lleno)[..., None]
        a[..., 3] = np.maximum(lleno * 0.97, s)
        guardar(a, ESTUDIO / f"cinta-{cual}.webp", 90)


def focos():
    """Un foquito con su aro de metal: apagado, verde y rojo."""
    n = 160
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) - n / 2 + 0.5) / 40       # el aro llega a 1
    r = np.hypot(x, y)
    for nombre, c, luz in (("apagado", (0.20, 0.17, 0.16), 0.0), ("verde", (0.40, 1.0, 0.52), 1.0), ("rojo", (1.0, 0.26, 0.16), 1.0)):
        c = np.array(c, np.float32)
        z = np.sqrt(np.clip(1 - (r / 0.78) ** 2, 0, 1))
        difusa = np.clip((-x * 0.45 - y * 0.62) / 0.78 + 0.62 * z, 0, 1)
        domo = c * (0.30 + 0.75 * difusa + luz * (0.45 + 0.55 * z))[..., None] + (luz * 0.62 * np.exp(-(r / 0.36) ** 2))[..., None]
        domo += (0.85 * np.exp(-(((x + 0.26) / 0.13) ** 2 + ((y + 0.34) / 0.085) ** 2)))[..., None]
        aro = (0.36 + 0.40 * np.clip(-x * 0.5 - y * 0.75, -0.6, 1) + 0.30 * np.exp(-((r - 0.90) / 0.045) ** 2))[..., None] * np.array([0.95, 0.95, 1.0], np.float32)
        a = np.zeros((n, n, 4), np.float32)
        es_domo, es_aro = escalon(0.80, 0.77, r), escalon(1.015, 0.985, r)
        halo = luz * 0.72 * np.exp(-np.maximum(r - 0.85, 0) / 0.30) * escalon(1.98, 1.3, r)
        s = 0.60 * np.exp(-np.maximum(np.hypot(x - 0.10, y - 0.16) - 0.95, 0) / 0.14) * escalon(1.98, 1.5, r)
        total = np.clip(halo + s * (1 - halo), 0, 1)
        a[..., :3] = (domo * es_domo[..., None] + aro * (1 - es_domo)[..., None]) * es_aro[..., None] + c * (halo / np.maximum(total, 1e-4))[..., None] * (1 - es_aro)[..., None]
        a[..., 3] = np.maximum(es_aro, total)
        guardar(a, ESTUDIO / f"foco-{nombre}.webp", 92)


def calcomania():
    """Sudo DJ, recortado con su orilla blanca y pegado con el pulgar."""
    sudo = cv2.imread(str(RAIZ / "system_files/usr/share/plasma/plasmoids/org.andromeda.despegue/contents/images/sudo-dj@2x.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    y0, y1 = np.flatnonzero(sudo[..., 3].max(1) > 0.5)[[0, -1]]
    x0, x1 = np.flatnonzero(sudo[..., 3].max(0) > 0.5)[[0, -1]]
    k = 330 / (y1 - y0)
    fig = cv2.resize(sudo[y0:y1 + 1, x0:x1 + 1], None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    m = 40
    h, w = fig.shape[0] + 2 * m, fig.shape[1] + 2 * m
    alfa = np.zeros((h, w), np.float32)
    alfa[m:-m, m:-m] = fig[..., 3]
    lejos = cv2.distanceTransform((alfa < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    orilla = cv2.GaussianBlur(escalon(15, 12, lejos).astype(np.float32), (0, 0), 1.2)
    orilla = escalon(0.35, 0.65, orilla)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    papel_ = np.array([0.965, 0.955, 0.925], np.float32) * (0.965 + 0.05 * (ruido(h, w, 3, 2) - 0.5) + 0.05 * (ruido(h, w, 120) - 0.5))[..., None]
    cara = papel_
    cara[m:-m, m:-m] = cara[m:-m, m:-m] * (1 - fig[..., 3:]) + fig[..., [2, 1, 0]] * fig[..., 3:]
    # El plástico brilla en una franja, y una burbuja quedó atrapada.
    cara = cara + (0.16 * np.exp(-(((x * 0.86 + y * 0.5) - w * 0.62) / 34) ** 2) + 0.07 * np.exp(-(((x * 0.86 + y * 0.5) - w * 0.86) / 12) ** 2))[..., None] * (1 - cara)
    bx, by = w * 0.60, h * 0.80
    rb = np.hypot((x - bx) / 15, (y - by) / 11)
    cara *= (1 - 0.13 * np.exp(-((rb - 1) / 0.22) ** 2) * np.clip((x - bx + y - by) / 20, 0, 1))[..., None]
    cara = cara + (0.20 * np.exp(-((rb - 0.85) / 0.25) ** 2) * np.clip(-(x - bx + y - by) / 20, 0, 1))[..., None]
    s = 0.60 * cv2.GaussianBlur(np.roll(orilla, (4, 3), (0, 1)), (0, 0), 3.0)
    a = np.zeros((h, w, 4), np.float32)
    a[..., :3] = cara * orilla[..., None] + 0.02 * (1 - orilla)[..., None]
    a[..., 3] = np.maximum(orilla, s)
    guardar(a, ESTUDIO / "calcomania.webp", 92)


def mandos():
    guardar(objeto("perilla", 390, 390), ESTUDIO / "perilla.webp", 92)
    guardar(objeto("fader", 255, 180), ESTUDIO / "fader.webp", 92)
    for cual in range(4):
        guardar(objeto(f"tornillo{cual}", 115, 115, 6), ESTUDIO / f"tornillo-{cual}.webp", 92)
    for cual in ("si", "no"):
        a = objeto(f"palanca{int(cual == 'si')}", 300, 300, 5)
        y, x = np.mgrid[0:300, 0:300].astype(np.float32)
        a[..., 3] *= escalon(0, 34, np.minimum(np.minimum(x, 299 - x), np.minimum(y, 299 - y)))
        guardar(a, ESTUDIO / f"palanca-{cual}.webp", 92)
    guardar(objeto("dado2", 300, 300, 5), ESTUDIO / "dado.webp", 92)


def sonidos():
    """Las teclas de una máquina de escribir, su campana, y las dos notas de cuando se acaba el café."""
    import wave
    tasa = 48000
    carpeta = CARAS / "papel/sonidos"
    carpeta.mkdir(parents=True, exist_ok=True)

    def escribir(nombre, onda, pico):
        onda = onda / np.abs(onda).max() * pico
        with wave.open(str(carpeta / f"{nombre}.wav"), "wb") as f:
            f.setnchannels(1), f.setsampwidth(2), f.setframerate(tasa)
            f.writeframes((onda * 32767).astype("<i2").tobytes())
        print(f"papel/sonidos/{nombre}.wav", len(onda) * 2 // 1024, "kB")

    def resonador(golpe, frecuencia, caida):
        """Un modo que resuena: así suena un pedazo de metal o de madera al golpearlo."""
        t = np.arange(len(golpe)) / tasa
        return np.convolve(golpe, np.exp(-t / caida) * np.sin(2 * np.pi * frecuencia * t))[:len(golpe)]
    for n in range(1, 5):
        largo = int(tasa * 0.085)
        t = np.arange(largo) / tasa
        golpe = azar.standard_normal(largo) * np.exp(-t / 0.0011)
        # el tipo contra el rodillo, la palanca y la mesa que retumba; y al soltar, el regreso
        suena = resonador(golpe, 1750 * azar.uniform(0.9, 1.12), 0.0032) + 0.7 * resonador(golpe, 3300 * azar.uniform(0.9, 1.1), 0.0016) + 1.1 * resonador(golpe, 185 * azar.uniform(0.94, 1.06), 0.011)
        vuelta = int(tasa * azar.uniform(0.038, 0.046))
        suena[vuelta:] += 0.16 * resonador(golpe, 2500, 0.0020)[:largo - vuelta]
        suena[-480:] *= np.linspace(1, 0, 480)
        escribir(f"tecla-{n}", suena, azar.uniform(0.30, 0.36))
    t = np.arange(int(tasa * 1.1)) / tasa
    campana = sum(k * np.exp(-t / c) * np.sin(2 * np.pi * 2093 * m * t) for k, m, c in ((1, 1, 0.34), (0.5, 2.756, 0.15), (0.28, 5.404, 0.07), (0.25, 1.004, 0.36)))
    escribir("campana", campana * np.minimum(1, t / 0.0008), 0.20)
    t = np.arange(int(tasa * 2.6)) / tasa
    fin = sum(np.where(t >= en, np.exp(-(t - en) / 0.75) * (np.sin(2 * np.pi * f * (t - en)) + 0.25 * np.sin(4 * np.pi * f * (t - en)) * np.exp(-(t - en) / 0.2)) * np.minimum(1, np.maximum(t - en, 0) / 0.006), 0) * k for f, en, k in ((659.26, 0.0, 1), (880.0, 0.24, 0.8)))
    fin[-4800:] *= np.linspace(1, 0, 4800)
    escribir("cafe", fin, 0.24)


TODO = {"mesa": mesa, "papel": papel, "sombra": sombra, "aros": aros, "cafe": cafe, "taza": taza, "audifonos": audifonos, "lapiz": lapiz, "dado": dado, "red": red, "sonidos": sonidos,
        "paneles": paneles, "maderas": maderas, "teclas": teclas, "vu": vu, "marco": marco, "botones": botones, "cinta": cinta, "focos": focos,
        "calcomania": calcomania, "mandos": mandos}

if __name__ == "__main__":
    for cual in sys.argv[1:] or TODO:
        TODO[cual]()
