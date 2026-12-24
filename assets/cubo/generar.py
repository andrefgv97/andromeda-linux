#!/usr/bin/env python3
"""Andromeda Linux — imágenes de las caras del Cubo.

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
import subprocess
import sys
import tempfile
from pathlib import Path

import cairocffi as cairo
import cv2
import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
CARAS = RAIZ / "system_files/usr/share/andromeda/caras"
LETRAS = RAIZ / "system_files/usr/share/fonts/andromeda"
azar = np.random.default_rng(20261224)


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
    """Dos sombras en una: la que toca la hoja y la que cae más lejos. El centro no importa: la tapa la hoja."""
    n, m = 192, 64
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    dentro = np.zeros((n, n), np.float32)
    dentro[m:n - m, m:n - m] = 1
    s = 0.34 * cv2.GaussianBlur(np.roll(dentro, (3, 2), (0, 1)), (0, 0), 3.2) + 0.60 * cv2.GaussianBlur(np.roll(dentro, (16, 11), (0, 1)), (0, 0), 14)
    a = np.zeros((n, n, 4), np.float32)
    a[..., :3] = (0.055, 0.022, 0.008)
    a[..., 3] = np.clip(s, 0, 1)
    guardar(a, CARAS / "papel/imagenes/sombra.webp", 95)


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


TODO = {"mesa": mesa, "papel": papel, "sombra": sombra, "aros": aros, "cafe": cafe, "taza": taza, "audifonos": audifonos, "lapiz": lapiz, "dado": dado, "red": red, "sonidos": sonidos}

if __name__ == "__main__":
    for cual in sys.argv[1:] or TODO:
        TODO[cual]()
