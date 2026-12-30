#!/usr/bin/env python3
"""Andromeda Linux — imágenes de los Modos: el tablero de un gran turismo clásico, de noche.

La perilla de modos de un coche se vuelve la de todo el equipo. De izquierda a derecha: el reloj, que cambia de carátula
con el modo; la placa de laca con la perilla y sus testigos, y la guantera de nogal, donde cada modo guarda lo suyo.
Arriba, el cuero cosido del tablero y el parabrisas: el camino es otro en cada modo (caminos.py).

La luz entra por el parabrisas. El metal se dibuja con su relieve y lo que refleja; el resto, con los materiales de los
temas (assets/temas/materiales.py). Lo que se mueve o se enciende va en su propia imagen. Todo al doble de tamaño, y los
textos los pone QML, porque cambian con el idioma.

    python3 assets/modos/generar.py [pieza…]          requiere numpy, scipy, opencv, pillow, imagequant y rsvg-convert

El emblema de la guantera se dibuja con Yellowtail (Astigmatic, Apache 2.0). La miniatura que enseña Despegue (vista.jpg)
no sale de aquí: es una foto del tablero encendido.
"""

import math
import subprocess
import sys
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(REPO / "assets/ventanas"), str(REPO / "assets/temas")]
import generar as taller  # noqa: E402
import materiales as mat  # noqa: E402
from generar import escalon, svg  # noqa: E402

taller.azar = np.random.default_rng(20261229)
LETRAS = REPO / "system_files/usr/share/fonts/andromeda"
SUYAS = taller.PLASMOIDES / "org.andromeda.modos/contents/images"
SUDO = taller.PLASMOIDES / "org.andromeda.despegue/contents/images"

E = 2                                                    # todo va al doble
ANCHO, ALTO = 960, 524
PANEL = 212                                              # donde acaba el cuero y empieza el aluminio
RELOJ = (150, 370, 128)                                  # centro y radio, con su aro
CARA = 110                                               # radio de la carátula
PLACA = (298, 230, 344, 276)                             # x, y, ancho, alto
PERILLA = (470, 356, 58)
FOCOS = 76                                               # a qué distancia de la perilla van los cinco focos
TESTIGOS = (313, 432, 314, 36)
GUANTERA = (664, 230, 272, 276)
VIDRIO = (14, 12, 932, 190)                              # el parabrisas, hasta donde lo tapa el cuero
MODOS = ("normal", "eco", "ia", "juegos", "estudio")
LUZ = {"normal": "#F4EDDA", "eco": "#7CEBA2", "ia": "#B79DFF", "juegos": "#FF6D4D", "estudio": "#FFB957"}


def guardar(a, nombre, **opciones):
    return taller.guardar(a, "modos", nombre, **opciones)


def desenfocar(a, s):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), s)


def encima(fondo, capa, x=0, y=0):
    """Pone una capa RGBA (0 a 1) sobre un fondo RGBA, en su lugar."""
    h, w = capa.shape[:2]
    zona = fondo[y:y + h, x:x + w]
    capa = capa[:zona.shape[0], :zona.shape[1]]
    a = capa[..., 3:]
    alfa = a + zona[..., 3:] * (1 - a)
    color = (capa[..., :3] * a + zona[..., :3] * zona[..., 3:] * (1 - a)) / np.maximum(alfa, 1e-6)
    fondo[y:y + h, x:x + w] = np.dstack([color, alfa])
    return fondo


def malla(w, h, x0=0.0, y0=0.0):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return x + 0.5 + x0, y + 0.5 + y0


def caja(x, y, cx, cy, w, h, r):
    """Distancia a la orilla de una caja de esquinas redondas: negativa por dentro. Con hacia dónde queda la orilla."""
    qx, qy = np.abs(x - cx) - (w / 2 - r), np.abs(y - cy) - (h / 2 - r)
    fuera = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0))
    d = fuera + np.minimum(np.maximum(qx, qy), 0) - r
    esquina = (qx > 0) & (qy > 0)
    nx = np.where(esquina, np.maximum(qx, 0) / np.maximum(fuera, 1e-6), qx > qy) * np.sign(x - cx)
    ny = np.where(esquina, np.maximum(qy, 0) / np.maximum(fuera, 1e-6), qx <= qy) * np.sign(y - cy)
    return d, nx.astype(np.float32), ny.astype(np.float32)


# ── La luz ───────────────────────────────────────────────────────────────────
def entorno(rx, ry, rz):
    """Lo que hay alrededor del tablero, para que el metal tenga qué reflejar: arriba el cielo por el parabrisas, con su
    horizonte; a la izquierda la ventanilla; de frente, la cabina a oscuras; abajo, el rebote de las luces."""
    sube = -ry
    c = np.stack([0.050 + 0.02 * sube, 0.047 + 0.02 * sube, 0.095 + 0.04 * sube], -1)

    def suma(cuanto, color):
        nonlocal c
        c = c + cuanto[..., None] * np.array(color, np.float32)
    suma(np.exp(-((sube - 0.66) / 0.26) ** 2), (0.90, 0.88, 1.06))
    suma(np.exp(-((sube - 0.24) / 0.055) ** 2), (0.60, 0.46, 0.40))
    suma(-0.6 * np.exp(-((sube - 0.10) / 0.07) ** 2), (0.05, 0.05, 0.09))
    suma(np.exp(-((rx + 0.80) / 0.20) ** 2) * np.exp(-((sube - 0.10) / 0.45) ** 2), (0.34, 0.38, 0.54))
    suma(np.exp(-((sube + 0.62) / 0.26) ** 2), (0.15, 0.11, 0.24))
    return np.clip(c, 0, 1.6)


def cromar(nx, ny, nz):
    """Metal pulido con esa inclinación, visto de frente."""
    return entorno(2 * nz * nx, 2 * nz * ny, 2 * nz * nz - 1)


def aro(d, nx, ny, medio):
    """Un aro redondo de cromo: d es la distancia a su centro, medio la mitad de su grueso."""
    t = np.clip(d / medio, -1, 1)
    return cromar(nx * t, ny * t, np.sqrt(np.clip(1 - t * t, 0, 1)))


def relieve_cromado(alto, fuerza=1.0):
    """Cromo con esa forma: `alto` es cuánto sobresale cada punto, en pixeles."""
    gx, gy = cv2.Sobel(alto, cv2.CV_32F, 1, 0, ksize=3) / 8 * fuerza, cv2.Sobel(alto, cv2.CV_32F, 0, 1, ksize=3) / 8 * fuerza
    nz = 1 / np.sqrt(gx * gx + gy * gy + 1)
    return cromar(-gx * nz, -gy * nz, nz)


def grano(h, w, fuerza):
    return taller.azar.normal(0, fuerza, (h, w)).astype(np.float32)


def sombra_de(total, forma, dx, dy, s, fuerza):
    """Oscurece lo de abajo donde cae la sombra de una forma (0 a 1)."""
    corrida = np.zeros_like(forma)
    h, w = forma.shape
    corrida[max(0, dy):h, max(0, dx):w] = forma[:h - max(0, dy), :w - max(0, dx)]
    total[..., :3] *= (1 - fuerza * desenfocar(corrida, s))[..., None]


# ── Los materiales del coche ─────────────────────────────────────────────────
def perlado(w, h, paso=(37, 33), radio=25):
    """Aluminio perlado: medias lunas de pulido, cada vuelta de la muela encima de la anterior."""
    x, y = malla(w, h)
    dx, dy = paso
    azar = np.random.default_rng(29)
    n, m = int(w / dx) + 4, int(h / dy) + 4
    temblor = azar.normal(0, 0.6, (m, n, 2)).astype(np.float32)
    suerte = azar.random((m, n), np.float32)
    im, jm = np.floor((x + radio) / dx).astype(int), np.floor((y + radio) / dy).astype(int)
    r, a, cual = np.full((h, w), 1e3, np.float32), np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    libre = np.ones((h, w), bool)
    for j in range(3):
        for i in range(3):
            ii, jj = np.clip(im - i, 0, n - 1), np.clip(jm - j, 0, m - 1)
            px, py = x - (ii * dx + temblor[jj, ii, 0]), y - (jj * dy + temblor[jj, ii, 1])
            rr = np.hypot(px, py)
            toca = libre & (rr < radio)
            r[toca], a[toca], cual[toca] = rr[toca], np.arctan2(py, px)[toca], suerte[jj, ii][toca]
            libre &= ~toca
    # Las rayas dan la vuelta: la luz se junta en un moño, que gira un poco a lo largo de la placa.
    hacia = -1.15 + 0.55 * (x / w - 0.5) + 0.35 * (y / h - 0.5) + 0.25 * (cual - 0.5)
    luz = 0.42 + 0.62 * np.abs(np.cos(a - hacia)) ** 4 + 0.18 * np.abs(np.cos(a - hacia - 1.5)) ** 8
    rayas = np.random.default_rng(31).random(4096).astype(np.float32)
    luz *= 0.88 + 0.24 * rayas[((r * 2.3 + cual * 900).astype(int)) % 4096]
    luz *= 1 - 0.26 * np.exp(-((radio - r) / 1.2) ** 2)
    luz *= 0.94 + 0.12 * cual
    luz[libre] = 0.4
    return desenfocar(luz, 0.5) + grano(h, w, 0.008)


def cuero(w, h, celda=10.0):
    """El cuero azul medianoche del tablero, plano: su forma se la da la luz después."""
    difusa, especular = mat.cuero(1024, celda, 12, 0.72, 0.45)
    ys, xs = np.arange(h) % 1024, np.arange(w) % 1024
    return difusa[np.ix_(ys, xs)], especular[np.ix_(ys, xs)]


def nogal(w, h, semilla=8):
    """Raíz de nogal con lustre: la veta ondula, se dobla y se junta en nudos."""
    n, m = max(w, 1024), max(h, 640)
    x, y = malla(w, h)
    def r(celda, s, octavas=3):
        return mat.ruido(n, celda, s, octavas, m)[:h, :w] - 0.5
    # El tronco creció torcido: primero se dobla el espacio y luego se le ponen los anillos.
    dx, dy = 150 * r(260, 71) + 46 * r(80, 72), 130 * r(230, 74) + 40 * r(70, 75)
    campo = (y + dy) / h * 5.0 + 0.55 * (x + dx) / w
    for cx, cy, tam, fuerza in ((0.74, 0.30, 0.21, 2.6), (0.17, 0.78, 0.17, -2.0), (0.42, 0.55, 0.12, 1.3), (0.93, 0.86, 0.15, 1.6)):
        lejos = np.hypot(x + dx * 0.8 - w * cx, (y + dy * 0.8 - h * cy) * 1.25) / (w * tam)
        campo += fuerza * np.exp(-lejos ** 1.3)
    anillo = campo * 2.1 + 0.5 * r(38, 76, 2)
    veta = (0.5 + 0.5 * np.cos(2 * np.pi * anillo)) ** 1.9
    fina = (0.5 + 0.5 * np.cos(2 * np.pi * anillo * 4.0)) ** 1.4
    poros = mat.suave(0.66, 0.84, mat.ruido(n, 13, semilla, 1, m, 2.0)[:h, :w])
    v = 0.30 + 0.40 * veta + 0.13 * fina + 0.34 * poros * (0.4 + 0.6 * veta) + 0.55 * r(300, 77)
    return mat.tabla("#A2663C", "#23100A", np.clip(v, 0, 1), 1.0)


# ── El tablero ───────────────────────────────────────────────────────────────
def orilla_del_cuero(x):
    """Dónde empieza el tablero visto desde el asiento: un lomo suave, más alto en medio."""
    return (166 - 12 * np.cos(np.pi * np.clip((x / E - ANCHO / 2) / ANCHO, -0.5, 0.5))) * E


def pinta_cuero(total):
    W, y1 = ANCHO * E, PANEL * E
    x, y = malla(W, y1 + 8)
    arriba = orilla_del_cuero(x)
    v = (y - arriba) / (y1 - arriba)
    difusa, especular = cuero(W, y1 + 8)
    # El lomo mira al cielo; el frente, a quien maneja.
    forma = 0.40 + 0.85 * np.exp(-(np.clip(v, 0, 1) / 0.24) ** 1.4) + 0.42 * np.exp(-((v - 0.34) / 0.22) ** 2) - 0.06 * escalon(0.72, 1.0, v)
    costura = 0.62
    s = (v - costura) * (y1 - arriba)                        # pixeles hasta la costura
    forma *= 1 - 0.66 * np.exp(-(s / 2.2) ** 2) - 0.18 * np.exp(-((s - 7) / 5) ** 2)
    forma += 0.16 * np.exp(-((s + 7) / 4) ** 2)
    labio = (y1 - y) / 12                                    # el borde de abajo se enrolla
    forma *= np.where(labio < 1, 0.32 + 0.68 * np.clip(labio, 0, 1) ** 0.7, 1)
    forma += 0.22 * np.exp(-((y - (y1 - 14)) / 2.8) ** 2)
    base = np.array([0.112, 0.122, 0.262], np.float32)
    brillo = 0.30 * np.exp(-((v - 0.09) / 0.09) ** 2) + 0.10 * np.exp(-((v - 0.36) / 0.13) ** 2)
    color = base * (difusa * forma)[..., None] + (np.maximum(especular, -0.02) * 1.6 * forma + brillo * np.clip(difusa - 0.45, 0, 1) * 0.42)[..., None] * np.array([0.80, 0.80, 1.05], np.float32)
    alfa = escalon(-1.2, 1.2, y - arriba) * (1 - escalon(y1 - 1, y1 + 1, y))
    encima(total, np.dstack([np.clip(color, 0, 1), alfa]))
    puntadas(total, costura)


# De qué color entra la luz por el parabrisas, desde dónde (0 a 1, a lo ancho), qué tan repartida y con cuánta fuerza.
ENTRA = {"normal": ("#8F7BF2", 0.65, 0.34, 0.50), "eco": ("#FFE2A0", 0.48, 0.42, 0.62), "ia": ("#9C6CFF", 0.45, 0.50, 0.58), "juegos": ("#FF5A8C", 0.55, 0.36, 0.62), "estudio": ("#FFA052", 0.50, 0.80, 0.62)}


def lumbre():
    """La luz de afuera en el lomo del cuero, una por modo: se queda en las crestas del grano."""
    W, y0, y1 = ANCHO * E, 148 * E, PANEL * E
    x, y = malla(W, y1 - y0, 0, y0)
    arriba = orilla_del_cuero(x)
    v = (y - arriba) / (y1 - arriba)
    difusa, especular = cuero(W, y1)
    difusa, especular = difusa[y0:], especular[y0:]
    cresta = np.clip(difusa - 0.38, 0, 1) * 1.15 + np.clip(especular, 0, 1) * 2.2
    alto = np.exp(-(np.clip(v, 0, 1) / 0.17) ** 1.5) + 0.34 * np.exp(-((v - 0.35) / 0.12) ** 2)
    for modo, (color, donde, reparte, fuerza) in ENTRA.items():
        lado = 0.28 + 0.72 * np.exp(-((x / W - donde) / reparte) ** 2)
        a = np.clip(alto * cresta * lado * fuerza * 1.55, 0, 0.92) * escalon(-0.6, 1.4, y - arriba)
        k = mat.rgb(color)[None, None] * (1 - 0.25 * a[..., None]) + 0.25 * a[..., None]
        im = Image.fromarray((np.clip(np.dstack([k, a]), 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
        im.save(SUYAS / f"cuero-{modo}.webp", quality=82, alpha_quality=88, method=6)
        print(f"modos/cuero-{modo}.webp", im.size, (SUYAS / f"cuero-{modo}.webp").stat().st_size // 1024, "kB")


def puntadas(total, costura):
    """Dos hileras de hilo violeta a los lados de la costura, con el cuero hundido donde entra la aguja."""
    W, y1 = ANCHO * E, PANEL * E
    h, fino = y1 + 8, 3
    x = np.arange(W, dtype=np.float32) + 0.5
    arriba = orilla_del_cuero(x)
    y = np.arange(h, dtype=np.float32)[:, None] + 0.5
    paso, medio, grueso = 23.0, 8.6, 2.5
    for lado in (-1, 1):
        linea = arriba + costura * (y1 - arriba) + lado * 11
        k = np.round((x - (5 if lado > 0 else 0)) / paso)
        u = x - (5 if lado > 0 else 0) - k * paso                    # a lo largo de su puntada, desde el centro
        v = (y - linea[None, :]) + 0.10 * u[None, :]                 # cada una va un poco inclinada
        # La puntada: un cordón corto que se mete en el cuero por sus dos puntas.
        cae = np.clip((np.abs(u) - (medio - 2.4)) / 2.4, 0, 1)
        ancho = grueso * np.sqrt(np.clip(1 - cae ** 2, 0, 1))[None, :]
        t = v / np.maximum(ancho, 0.2)
        cuerpo = escalon(1.15, 0.85, np.abs(t)) * (ancho > 0.4)
        hoyo = np.exp(-(((np.abs(u) - medio) / 2.2) ** 2)[None, :] - ((v - 0.4) / 3.0) ** 2)
        sombra = np.exp(-((v - 3.2) / 2.2) ** 2) * escalon(medio + 1.5, medio - 1.5, np.abs(u))[None, :]
        total[:h, :, :3] *= (1 - 0.70 * np.clip(hoyo + 0.75 * sombra, 0, 1))[..., None]
        nz = np.sqrt(np.clip(1 - t * t, 0, 1))
        luz = 0.30 + 0.80 * np.clip(0.62 * nz - 0.70 * t, 0, 1)
        luz *= 0.80 + 0.20 * np.sin((u[None, :] * 1.0 + v * 2.2) * 1.25)          # los cabos del hilo
        luz *= (1 - 0.45 * cae)[None, :]
        color = luz[..., None] * np.array([0.70, 0.56, 1.10], np.float32)
        encima(total, np.dstack([np.clip(color, 0, 1), np.clip(cuerpo, 0, 1).astype(np.float32)]))


def parabrisas(total):
    """El marco del vidrio: hule negro, su filo cromado y los limpiadores en reposo. El vidrio queda transparente."""
    W = ANCHO * E
    h = PANEL * E
    x, y = malla(W, h)
    vx, vy, vw, vh = (v * E for v in VIDRIO)
    d, nx, ny = caja(x, y, vx + vw / 2, vy + vh / 2 + 60, vw, vh + 120, 74 * E)
    fuera, _, _ = caja(x, y, W / 2, h / 2 + 100, W, h + 200, 82 * E)
    # Hule: un cordón redondo, casi negro.
    t = np.clip((d - 12) / 13, -1, 1)
    hule = 0.030 + 0.085 * np.clip(-(ny * t) * 0.8 + 0.25 * np.sqrt(np.clip(1 - t * t, 0, 1)), 0, 1) + grano(h, W, 0.004)
    capa = np.dstack([hule * 0.95, hule * 0.95, hule * 1.25, escalon(-1, 1, d) * escalon(1, -1, fuera)])
    encima(total[:h], np.clip(capa, 0, 1))
    m = escalon(1, -1, np.abs(d - 3.5) - 3.5) * escalon(1, -1, fuera)
    encima(total[:h], np.dstack([np.clip(aro(d - 3.5, nx, ny, 3.5), 0, 1), m]))
    # Los limpiadores.
    partes = ""
    for x0, x1 in ((150, 452), (520, 846)):
        ya, yb = orilla_del_cuero(np.float32(x0 * E)) - 4, orilla_del_cuero(np.float32(x1 * E)) - 15
        partes += (f'<path d="M{x0 * E} {ya:.0f} L{x1 * E} {yb:.0f}" stroke="#05050B" stroke-width="8" stroke-linecap="round"/><path d="M{x0 * E} {ya - 2:.0f} L{x1 * E} {yb - 2:.0f}" stroke="#7E7CA0" stroke-opacity=".55" stroke-width="1.6" stroke-linecap="round"/>'
                   f'<path d="M{(x0 + 0.52 * (x1 - x0)) * E:.0f} {ya + 0.52 * (yb - ya) - 3:.0f} L{(x0 + 30) * E} {ya + 22:.0f}" stroke="#0A0A12" stroke-width="7" stroke-linecap="round"/>')
    encima(total[:h], svg(W, h, partes))


def tablero():
    """Todo lo que está quieto. El parabrisas queda transparente: atrás va el camino."""
    W, H = ANCHO * E, ALTO * E
    total = np.zeros((H, W, 4), np.float32)
    x, y = malla(W, H)
    y0 = PANEL * E

    # ── El aluminio ──
    h = H - y0
    luz = perlado(W, h)
    px, py = malla(W, h)
    luz *= (1.12 - 0.40 * py / h) * (1.08 - 0.30 * np.abs(px / W - 0.44))
    luz *= 1 - 0.82 * np.exp(-py / 14) - 0.26 * np.exp(-py / 55)          # bajo el labio del cuero no entra luz
    color = luz[..., None] * np.array([0.66, 0.66, 0.80], np.float32) * 0.86 + np.array([0.012, 0.011, 0.028], np.float32)
    total[y0:, :] = np.dstack([np.clip(color, 0, 1), np.ones((h, W), np.float32)])

    # ── Las sombras de lo que va encima ──
    rx, ry, rr = (v * E for v in RELOJ)
    dr = np.hypot(x - rx, y - ry)
    bx, by, bw, bh = (v * E for v in PLACA)
    db, nbx, nby = caja(x, y, bx + bw / 2, by + bh / 2, bw, bh, 26 * E)
    gx, gy, gw, gh = (v * E for v in GUANTERA)
    dg, ngx, ngy = caja(x, y, gx + gw / 2, gy + gh / 2, gw, gh, 12 * E)
    formas = np.maximum(np.maximum(escalon(1, -1, dr - rr), escalon(1, -1, db)), escalon(1, -1, dg - 5))
    sombra_de(total, formas, 5, 15, 13, 0.78)
    sombra_de(total, formas, 1, 3, 3, 0.55)

    # ── El aro del reloj y su pozo ──
    nx, ny = (x - rx) / np.maximum(dr, 1), (y - ry) / np.maximum(dr, 1)
    medio = 14
    m = escalon(1, -1, np.abs(dr - (rr - medio)) - medio)
    encima(total, np.dstack([np.clip(aro(dr - (rr - medio), nx, ny, medio), 0, 1), m]))
    pozo = escalon(1, -1, dr - (rr - 2 * medio))
    fondo = 0.030 + 0.05 * np.clip(ny, 0, 1) * escalon(rr - 2 * medio - 9, rr - 2 * medio, dr)
    encima(total, np.dstack([np.stack([fondo, fondo * 0.95, fondo * 1.9], -1), pozo]))

    # ── La placa de laca ──
    orilla = 5
    m = escalon(1, -1, db)
    encima(total, np.dstack([np.clip(aro(db + orilla, nbx, nby, orilla), 0, 1), m]))
    m = escalon(1, -1, db + 2 * orilla)
    u, v = (x - bx) / bw, (y - by) / bh
    ola = 0.09 * np.sin(u * 3.0 + 0.5)
    reflejo = 0.085 * escalon(0.30 + ola, 0.02, v) + 0.035 * np.exp(-((v - 0.325 - ola) / 0.014) ** 2)       # el cielo, en la laca
    laca = 0.020 + 0.016 * (1 - v) + reflejo * (0.75 + 0.35 * u) + grano(H, W, 0.0035)
    filo = 0.16 * np.exp(-((db + 2 * orilla + 2.5) / 1.6) ** 2) * np.clip(-nby + 0.25, 0, 1)
    encima(total, np.dstack([np.clip(np.stack([laca * 0.98 + filo, laca * 0.93 + filo * 0.95, laca * 1.62 + filo * 1.25], -1), 0, 1), m]))
    encima(total, corona(W, H))

    # ── La sombra de la perilla sobre la laca ──
    kx, ky, kr = (v * E for v in PERILLA)
    dk = np.hypot(x - kx, y - ky)
    sombra_de(total, escalon(2, -2, dk - kr), 7, 20, 14, 0.85)
    sombra_de(total, escalon(2, -2, dk - kr), 2, 5, 4, 0.7)

    # ── La guantera, por dentro ──
    encima(total, por_dentro(x, y, dg, ngx, ngy, gx, gy, gw, gh))
    tornillos(total)
    parabrisas(total)
    pinta_cuero(total)
    # El canto de abajo: un filo cromado que cierra el tablero, con las esquinas redondas.
    d, nx, ny = caja(x, y, W / 2, H / 2 - 300, W, H + 600, 20 * E)
    m = escalon(1, -1, np.abs(d + 4) - 4) * (y > y0 + 6)
    encima(total, np.dstack([np.clip(aro(d + 4, nx, ny, 4), 0, 1), m.astype(np.float32)]))
    total[..., 3] *= np.where(y > y0, escalon(0.8, -0.8, d), 1)
    # Un poco de uso, para que no parezca recién salido de la agencia.
    total[y0:, :, :3] *= (0.965 + 0.07 * mat.ruido(W, 260, 91, 3, h))[..., None]
    return total


def corona(W, H):
    """El arco grabado de la perilla, los cinco lugares con su foco y la ventanita de los testigos."""
    kx, ky, _ = (v * E for v in PERILLA)
    capa, R = "", FOCOS * E
    for i in range(41):
        if i % 8 == 4:
            continue
        g = math.radians(-100 + 5 * i)
        a, b = R - 3, R + 3
        capa += f'<path d="M{kx + a * math.sin(g):.1f} {ky - a * math.cos(g):.1f} L{kx + b * math.sin(g):.1f} {ky - b * math.cos(g):.1f}" stroke="#D9D2C2" stroke-opacity=".36" stroke-width="2.4" stroke-linecap="round"/>'
    for i in range(5):
        g = math.radians(-80 + 40 * i)
        cx, cy = kx + R * math.sin(g), ky - R * math.cos(g)
        capa += (f'<circle cx="{cx:.1f}" cy="{cy + 1.5:.1f}" r="12" fill="#000" opacity=".9"/><circle cx="{cx:.1f}" cy="{cy:.1f}" r="11" fill="none" stroke="url(#aro)" stroke-width="3"/>'
                 f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="8" fill="url(#foco)"/><ellipse cx="{cx - 2:.1f}" cy="{cy - 3:.1f}" rx="3" ry="2" fill="#fff" opacity=".35"/>')
    tx, ty, tw, th = (v * E for v in TESTIGOS)
    capa += (f'<rect x="{tx - 3}" y="{ty - 4}" width="{tw + 6}" height="{th + 6}" rx="15" fill="#000" opacity=".9"/><rect x="{tx - 3}" y="{ty - 1}" width="{tw + 6}" height="{th + 5}" rx="15" fill="none" stroke="#CFC6F2" stroke-opacity=".26" stroke-width="2"/>'
             f'<rect x="{tx}" y="{ty}" width="{tw}" height="{th}" rx="12" fill="url(#ahumado)"/>')
    return svg(W, H, capa, """<radialGradient id="foco" cx=".42" cy=".36" r=".75"><stop offset="0" stop-color="#6A6480"/><stop offset=".5" stop-color="#2E2942"/><stop offset="1" stop-color="#0D0A18"/></radialGradient>
      <linearGradient id="aro" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#C9C8DA"/><stop offset=".45" stop-color="#4C4A60"/><stop offset="1" stop-color="#8E8CA6"/></linearGradient>
      <linearGradient id="ahumado" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#050409"/><stop offset=".5" stop-color="#0B0914"/><stop offset="1" stop-color="#151026"/></linearGradient>""")


def por_dentro(x, y, d, nx, ny, gx, gy, gw, gh):
    """El hueco forrado de terciopelo, con su foquito arriba."""
    h, w = d.shape
    u, v = (x - gx) / gw, (y - gy) / gh
    pelo = 0.5 * mat.ruido(w, 5, 41, 2, h) + 0.5 * mat.ruido(w, 90, 42, 3, h)
    lampara = np.exp(-(((u - 0.5) / 0.55) ** 2 + ((v + 0.02) / 0.62) ** 2))
    luz = (0.10 + 0.62 * lampara) * (0.72 + 0.5 * pelo)
    pared = np.exp(np.minimum(d + 8, 0) / 26)                              # las paredes, en penumbra
    luz *= 1 - 0.62 * pared * np.clip(0.75 - 0.6 * ny, 0, 1.2)
    color = luz[..., None] * np.array([0.38, 0.25, 0.58], np.float32) + (lampara ** 3)[..., None] * np.array([0.22, 0.13, 0.05], np.float32)
    dentro = np.dstack([np.clip(color, 0, 1), escalon(1, -1, d)])
    marco = np.dstack([np.clip(aro(d + 1, nx, ny, 5), 0, 1), escalon(1, -1, np.abs(d + 1) - 5)])
    return encima(dentro, marco)


def tornillos(total):
    """Cabezas de gota con ranura, en las esquinas del aluminio."""
    for (cx, cy), giro in zip(((22, 232), (22, 500), (284, 232), (284, 500), (653, 240), (653, 496), (947, 240), (947, 496)), (12, 71, -33, 48, 95, 20, -58, 33)):
        n = 36
        x, y = malla(n, n, -n / 2, -n / 2)
        r, R = np.hypot(x, y), 11.0
        nz = np.sqrt(np.clip(1 - (r / (R * 1.35)) ** 2, 0.05, 1))
        c = cromar(x / (R * 1.35), y / (R * 1.35), nz) * 0.92
        g = math.radians(giro)
        a, b = x * math.cos(g) + y * math.sin(g), -x * math.sin(g) + y * math.cos(g)
        ranura = escalon(1.9, 0.9, np.abs(b)) * escalon(R - 1.5, R - 3, np.abs(a))
        c = c * (1 - 0.88 * ranura)[..., None] + (0.35 * np.exp(-((b - 2.1) / 0.7) ** 2) * escalon(R - 1.5, R - 3, np.abs(a)))[..., None]
        zona = total[cy * E - n // 2:cy * E + n // 2, cx * E - n // 2:cx * E + n // 2]
        zona[..., :3] *= (1 - 0.6 * escalon(R + 6, R - 2, np.hypot(x - 1, y - 4)))[..., None]
        encima(zona, np.dstack([np.clip(c, 0, 1), escalon(R + 0.7, R - 0.7, r)]))


# ── La perilla ───────────────────────────────────────────────────────────────
def perilla():
    """Tres imágenes: los dientes, que giran; la tapa con la luz, que no se mueve, y la marca, que gira encima."""
    R = PERILLA[2] * E
    n = 2 * R + 8
    x, y = malla(n, n, -n / 2, -n / 2)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    hacia = -(0.42 * x + 0.90 * y) / np.maximum(r, 1)                  # 1 donde mira a la luz
    tapa = R - 17
    # Los dientes: medias cañas de aluminio, con el fondo en sombra. Al girar deben verse iguales de cualquier lado.
    fase = np.cos(a * 60)
    diente = np.sqrt(np.clip(0.5 + 0.5 * fase, 0, 1))
    luz = 0.10 + 0.72 * diente ** 1.4
    luz *= 1 - 0.55 * escalon(R - 4, R, r)
    luz += grano(n, n, 0.012)
    dientes = np.dstack([luz * 0.90, luz * 0.90, luz * 1.02, escalon(R + 0.4, R - 1.2, r - 1.3 * (diente - 1)) * escalon(tapa - 6, tapa - 4, r)])
    guardar(np.clip(dientes, 0, 1), "perilla-dientes")
    # Encima, lo que no gira: la luz sobre los dientes y la tapa torneada.
    en_dientes = escalon(tapa - 1, tapa + 1, r) * escalon(R + 1, R - 1, r)
    oscuro = np.clip(0.42 - 0.62 * hacia, 0, 0.86) * en_dientes
    claro = np.clip(hacia - 0.35, 0, 1) ** 2 * 0.55 * en_dientes * np.exp(-((r - (R - 7)) / 6) ** 2)
    total = np.dstack([np.zeros((n, n, 3), np.float32), oscuro])
    encima(total, np.dstack([np.full((n, n), 0.95), np.full((n, n), 0.95), np.ones((n, n)), claro]).astype(np.float32))
    # El aro que abraza la tapa y la tapa: laca negra en domo con su reflejo, y al centro el aluminio torneado.
    nx, ny = x / np.maximum(r, 1), y / np.maximum(r, 1)
    m = escalon(1, -1, np.abs(r - (tapa - 5)) - 5)
    encima(total, np.dstack([np.clip(aro(r - (tapa - 5), nx, ny, 5), 0, 1), m]))
    disco = tapa - 10
    vueltas = np.random.default_rng(5).random(1200).astype(np.float32)
    torno = np.interp(r.ravel(), np.linspace(0, disco, 1200), desenfocar(vueltas[None, :], 1.0)[0]).reshape(r.shape)
    luz = 0.36 + 0.46 * np.abs(np.cos(a + math.radians(64))) ** 6 + 0.26 * np.abs(np.cos(a + math.radians(154))) ** 12
    luz = luz * (0.90 + 0.20 * torno) + 0.10 * hacia
    hondo = 0.07 * escalon(disco - 16, disco, r)                      # se hunde un poco hacia la orilla
    luz = luz - hondo + 0.20 * np.exp(-((r - (disco - 3)) / 1.6) ** 2) * np.clip(-hacia, 0, 1)
    encima(total, np.dstack([np.clip(np.stack([luz * 0.92, luz * 0.92, luz * 1.03], -1), 0, 1), escalon(disco + 0.8, disco - 0.8, r)]))
    guardar(np.clip(total, 0, 1), "perilla-tapa")
    # La marca: una raya hundida y pintada, del centro hacia la orilla, y su muesca en los dientes.
    c = n / 2
    marca = svg(n, n, f"""<rect x="{c - 6}" y="{c - R + 1}" width="12" height="17" rx="3" fill="#0B0916"/><rect x="{c - 4}" y="{c - R + 1}" width="8" height="15" rx="2.5" fill="#FFF6E2"/>
      <rect x="{c - 6.5}" y="{c - disco + 9}" width="13" height="46" rx="6.5" fill="#0A0814" opacity=".85"/><rect x="{c - 5.5}" y="{c - disco + 11}" width="13" height="46" rx="6.5" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1.4"/>
      <rect x="{c - 4}" y="{c - disco + 11.500}" width="8" height="41" rx="4" fill="url(#roja)"/>""",
                '<linearGradient id="roja" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF7A55"/><stop offset="1" stop-color="#D8321F"/></linearGradient>')
    guardar(marca, "perilla-marca")


def focos():
    """El foco de cada modo encendido, con su resplandor."""
    n = 56 * E
    x, y = malla(n, n, -n / 2, -n / 2)
    r = np.hypot(x, y)
    for modo in MODOS:
        c = mat.rgb(LUZ[modo])
        halo = 0.80 * np.exp(-(r / 13) ** 2) + 0.42 * np.exp(-(r / 27) ** 1.5)
        halo *= escalon(n / 2, n / 4, r)
        nucleo = escalon(9, 7, r)
        color = c[None, None] * (1 - nucleo[..., None]) + (c * 0.45 + 0.55)[None, None] * nucleo[..., None]
        color = color * (1 - 0.35 * nucleo * np.clip((y + x * 0.3) / 9, 0, 1))[..., None]
        guardar(np.dstack([np.clip(color, 0, 1), np.clip(np.maximum(halo * 0.9, nucleo), 0, 1)]), f"foco-{modo}")


# ── El reloj ─────────────────────────────────────────────────────────────────
ABRE = 135                                               # la aguja va de −135° a 135°
ESCALAS = {                                              # rayas grandes, chicas entre dos grandes y dónde empieza y acaba la zona
    "normal": (5, 9, (0.90, 1.00), "#FF5A45"), "eco": (4, 9, (0.00, 0.42), "#5FE08F"), "ia": (4, 4, (0.00, 0.10), "#FF5A45"),
    "juegos": (5, 9, (0.85, 1.00), "#FF4A33"), "estudio": (5, 9, (0.80, 1.00), "#C8262B")}


def fondo_de_caratula(modo, x, y, r, R):
    """La lámina de atrás, con su material."""
    h, w = r.shape
    a = np.arctan2(y, x)
    surcos = np.interp(r.ravel(), np.linspace(0, R, 900), np.random.default_rng(3).random(900)).reshape(r.shape).astype(np.float32)
    seda = 0.5 * np.abs(np.cos(a + math.radians(58))) ** 5 + 0.3 * np.abs(np.cos(a + math.radians(148))) ** 9       # negro satinado
    if modo == "normal":
        luz = 0.050 + 0.055 * seda + 0.018 * (surcos - 0.5)
        return np.stack([luz * 1.02, luz * 0.98, luz * 1.20], -1)
    if modo == "eco":
        luz = 0.62 + 0.75 * seda + 0.16 * (surcos - 0.5) + 0.25 * np.exp(-((y + 0.45 * R) / (0.5 * R)) ** 2)
        return luz[..., None] * np.array([0.030, 0.110, 0.078], np.float32)
    if modo == "ia":
        nube = mat.ruido(max(w, 256), 120, 14, 4, h)[:, :w]
        luz = 0.55 + 1.1 * mat.suave(0.42, 0.82, nube) + 0.35 * seda
        c = luz[..., None] * np.array([0.082, 0.056, 0.170], np.float32)
        azar = np.random.default_rng(77)
        for _ in range(150):                                             # las estrellas de atrás
            px, py, t = azar.uniform(-R, R), azar.uniform(-R, R), azar.uniform(0.5, 1.25)
            c += (azar.uniform(0.15, 0.7) * np.exp(-((x - px) ** 2 + (y - py) ** 2) / (2 * t * t)))[..., None] * np.array([0.82, 0.80, 1.0], np.float32)
        return c
    if modo == "juegos":
        # Lámina perforada, como el piso de una máquina de juegos: agujeros en panal.
        paso = 15.0
        fila = np.round(y / (paso * 0.866))
        cx = (np.round(x / paso - 0.5 * (fila % 2)) + 0.5 * (fila % 2)) * paso
        d = np.hypot(x - cx, y - fila * paso * 0.866)
        hoyo = escalon(4.9, 3.9, d)
        luz = 0.070 + 0.060 * seda + 0.014 * (surcos - 0.5)
        luz = luz * (1 - 0.82 * hoyo) + 0.10 * np.exp(-((d - 5.0) / 0.9) ** 2) * np.clip((y - fila * paso * 0.866) / 5, 0, 1)
        return np.stack([luz * 1.10, luz * 0.96, luz * 1.02], -1)
    fibra = mat.papel(max(256, w), 4, 0.42)[0][:h, :w]
    luz = 0.90 * fibra * (1.03 - 0.17 * (r / R) ** 2.4) * (1.03 - 0.10 * (y / R))
    return luz[..., None] * np.array([0.955, 0.880, 0.715], np.float32)


DIBUJOS = {   # lo que mide cada uno, en una caja de 24 × 24
    "normal": '<rect x="6.500" y="6.500" width="11" height="11" rx="1.800"/><rect x="9.800" y="9.800" width="4.400" height="4.400" rx=".6"/><path d="M9 3.200v3.300M12 3.200v3.300M15 3.200v3.300M9 17.500v3.300M12 17.500v3.300M15 17.500v3.300M3.200 9h3.300M3.200 12h3.300M3.200 15h3.300M17.500 9h3.300M17.500 12h3.300M17.500 15h3.300"/>',
    "eco": '<path d="M4.500 19.500C5 10 10 4.500 20 4.200C20.300 13.500 15.500 18.800 7.200 17.600"/><path d="M4.500 19.500C7 14.500 10.500 11.500 15 9.500"/>',
    "ia": '<path d="M4.500 20.500V5.500a1.600 1.600 0 0 1 1.600-1.600h6.300a1.600 1.600 0 0 1 1.600 1.600v15M3 20.500h12.500"/><path d="M7 6.800h4.500v4H7z"/><path d="M14 12h1.600a1.500 1.500 0 0 1 1.500 1.500v3.300a1.550 1.550 0 0 0 3.100 0V9.200L17.300 6.300"/>',
    "juegos": '<path d="M7.800 7h8.400c3 0 4.800 2.500 5.200 7.300c.2 2.600-.8 3.900-2.300 3.900c-1.700 0-2.500-1.600-4-3.400H8.900c-1.500 1.800-2.300 3.400-4 3.400c-1.500 0-2.500-1.300-2.300-3.900C3 9.500 4.800 7 7.800 7z"/><path d="M8 9.300v3.600M6.200 11.100h3.600"/><circle cx="15.200" cy="12.200" r=".7"/><circle cx="17.400" cy="10" r=".7"/>',
    "estudio": '<path d="M3 12h1.500M6.800 8.500v7M9.600 5v14M12.400 9v6M15.200 6.500v11M18 9.500v5M20.500 12h.5"/>'}


def caratulas():
    R = CARA * E
    n = 2 * R + 4
    c = n / 2
    x, y = malla(n, n, -c, -c)
    r = np.hypot(x, y)
    for modo in MODOS:
        clara = modo == "estudio"
        base = fondo_de_caratula(modo, x, y, r, R)
        base = base * (1 - (0.30 if clara else 0.55) * np.exp(-((R - r) / 11) ** 2) - (0.16 if clara else 0.30) * np.clip((-y - 0.70 * R) / (0.3 * R), 0, 1) ** 1.5)[..., None]   # la sombra del aro
        base = base + grano(n, n, 0.006 if clara else 0.003)[..., None]
        total = np.dstack([np.clip(base, 0, 1), escalon(R + 0.5, R - 0.7, r)])
        tinta = "#241C2C" if clara else {"eco": "#DDF7E4", "ia": "#E9E2FF"}.get(modo, "#F6EFDC")
        grandes, chicas, zona, color_zona = ESCALAS[modo]
        def p(ang, radio):
            g = math.radians(ang)
            return f"{c + radio * math.sin(g):.2f} {c - radio * math.cos(g):.2f}"
        arco = lambda a0, a1, radio: f'M{p(a0, radio)} A{radio} {radio} 0 {1 if a1 - a0 > 180 else 0} 1 {p(a1, radio)}'  # noqa: E731
        a0, a1 = -ABRE + 2 * ABRE * zona[0], -ABRE + 2 * ABRE * zona[1]
        capa = f'<path d="{arco(a0, a1, R - 17)}" stroke="{color_zona}" stroke-width="9" fill="none" opacity="{1 if not clara else 0.92}"/>'
        capa += f'<path d="{arco(-ABRE, ABRE, R - 11)}" stroke="{tinta}" stroke-opacity=".55" stroke-width="1.6" fill="none"/>'
        total_rayas = grandes * (chicas + 1)
        for i in range(total_rayas + 1):
            g = -ABRE + 2 * ABRE * i / total_rayas
            grande, media = i % (chicas + 1) == 0, chicas == 9 and i % 5 == 0
            largo, grueso = (27, 5.2) if grande else (18, 3) if media else (12, 2)
            capa += f'<path d="M{p(g, R - 11)} L{p(g, R - 11 - largo)}" stroke="{tinta}" stroke-width="{grueso}" stroke-linecap="butt"/>'
        # Con cuatro divisiones hay un número arriba, en medio: ahí el dibujo baja y se achica.
        t, sube = (1.86 * E, 0.525) if grandes == 5 else (1.56 * E, 0.395)
        capa += f'<g transform="translate({c - 12 * t:.2f} {c - sube * R - 12 * t:.2f}) scale({t})" fill="none" stroke="{tinta}" stroke-width="1.350" stroke-linecap="round" stroke-linejoin="round" opacity=".82">{DIBUJOS[modo]}</g>'
        dibujo = svg(n, n, capa)
        if not clara:                                                    # las marcas se iluminan por detrás: un poco de luz alrededor
            halo = np.dstack([dibujo[..., :3], np.zeros((n, n))])
            alfa = desenfocar(dibujo[..., 3], 5)
            halo = np.dstack([desenfocar(dibujo[..., :3] * dibujo[..., 3:], 5) / np.maximum(alfa, 1e-4)[..., None], np.clip(alfa * 0.55, 0, 1)])
            encima(total, np.clip(halo, 0, 1).astype(np.float32))
        encima(total, dibujo)
        guardar(np.clip(total, 0, 1), f"caratula-{modo}")


def aguja():
    """La aguja apunta hacia arriba; su eje queda en (18, 206) de una imagen de 36 × 256."""
    w, h = 18 * E, 128 * E
    cx, cy = w / 2, 103 * E
    forma = f"M{cx - 1.300} {cy - 97 * E} L{cx + 1.300} {cy - 97 * E} L{cx + 4.600} {cy + 6} L{cx + 7} {cy + 40} Q{cx} {cy + 48} {cx - 7} {cy + 40} L{cx - 4.600} {cy + 6} Z"
    guardar(svg(w, h, f"""<path d="{forma}" fill="#F0402B"/><path d="M{cx} {cy - 97 * E} L{cx + 1.300} {cy - 97 * E} L{cx + 4.600} {cy + 6} L{cx + 7} {cy + 40} Q{cx + 4} {cy + 44} {cx} {cy + 44} Z" fill="#A81C14"/>
      <path d="M{cx - .8} {cy - 97 * E + 4} L{cx - 2.600} {cy}" stroke="#FFB09A" stroke-width="1.300" fill="none" opacity=".9"/>"""), "aguja")
    sombra = svg(w + 24, h, f'<g transform="translate(12 0)"><path d="{forma}" fill="#000"/></g>')
    guardar(np.dstack([sombra[..., :3] * 0, desenfocar(sombra[..., 3], 3.2) * 0.62]), "aguja-sombra")
    n = 64 * E                                           # con lugar para que su sombra termine de irse
    x, y = malla(n, n, -n / 2, -n / 2)
    r = np.hypot(x, y)
    R = 13.5 * E
    nx, ny = x / np.maximum(r, 1), y / np.maximum(r, 1)
    sombra = desenfocar(escalon(R + 1, R - 1, np.hypot(x - 3, y - 7)), 5) * 0.75
    total = np.dstack([np.zeros((n, n, 3)), sombra]).astype(np.float32)
    encima(total, np.dstack([np.clip(aro(r - (R - 4), nx, ny, 4), 0, 1), escalon(R + 0.7, R - 0.7, r)]))
    D = R - 7
    nz = np.sqrt(np.clip(1 - (r / (D * 1.08)) ** 2, 0, 1))
    luz = 0.045 + 0.10 * np.clip(-(0.4 * x + 0.9 * y) / D, 0, 1) * (1 - nz) + 0.60 * np.exp(-(((x + 0.30 * D) / (0.22 * D)) ** 2 + ((y + 0.42 * D) / (0.15 * D)) ** 2))
    encima(total, np.dstack([np.clip(np.stack([luz, luz * 0.96, luz * 1.16], -1), 0, 1), escalon(D + 0.7, D - 0.7, r)]))
    guardar(np.clip(total, 0, 1), "aguja-tapa")


def reflejo_redondo(x, y, R, domo, de, abre):
    """Una ventana redonda vista en un vidrio abombado: se dobla sola con la curva. `domo`: el radio del abombado entre el
    del reloj; `de`: hacia dónde queda, como fracción del reloj; `abre`: su tamaño, en grados."""
    nx, ny = x / (R * domo), y / (R * domo)
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 1e-4, 1))
    rx, ry, rz = 2 * nz * nx, 2 * nz * ny, 2 * nz * nz - 1
    ax, ay = de[0] / domo, de[1] / domo
    az = math.sqrt(1 - ax * ax - ay * ay)
    l = np.array([2 * az * ax, 2 * az * ay, 2 * az * az - 1])
    return np.degrees(np.arccos(np.clip(rx * l[0] + ry * l[1] + rz * l[2], -1, 1))) / abre


def vidrio():
    """El vidrio abombado del reloj: la ventanilla redonda de atrás y el brillo del borde."""
    R = 114 * E
    n = 2 * R
    x, y = malla(n, n, -R, -R)
    r = np.hypot(x, y)
    t = reflejo_redondo(x, y, R, 1.05, (-0.43, -0.60), 33)
    ventana = escalon(1.02, 0.98, t) * (0.035 + 0.135 * np.clip((-y - 0.28 * R) / (0.55 * R), 0, 1) ** 1.2)
    ventana += 0.085 * np.exp(-((t - 0.99) / 0.022) ** 2) * np.clip((-y - 0.10 * R) / (0.5 * R), 0, 1)              # su aro
    ventana *= 1 - 0.50 * np.exp(-((t - 0.89) / 0.018) ** 2)
    otra = reflejo_redondo(x, y, R, 1.16, (0.52, 0.60), 9)
    bajo = 0.05 * escalon(1.1, 0.8, otra)
    filo = 0.20 * np.exp(-((R - 5 - r) / 3.2) ** 2) * np.clip(-(0.45 * x + 0.9 * y) / np.maximum(r, 1), 0, 1) ** 2 + 0.09 * np.exp(-((R - 4 - r) / 3) ** 2) * np.clip((0.45 * x + 0.9 * y) / np.maximum(r, 1), 0, 1) ** 2
    alfa = np.clip(ventana + bajo + filo, 0, 1) * escalon(R - 0.5, R - 2, r)
    guardar(np.dstack([np.full((n, n), 0.93), np.full((n, n), 0.94), np.ones((n, n)), alfa]), "reloj-vidrio")


# ── La guantera ──────────────────────────────────────────────────────────────
def puerta():
    """La puerta de nogal barnizado, con su chapa y el emblema cromado."""
    w, h = 262 * E, 266 * E
    x, y = malla(w, h)
    d, nx, ny = caja(x, y, w / 2, h / 2, w, h, 9 * E)
    c = nogal(w, h)
    luz = 1.06 - 0.36 * (y / h) - 0.10 * np.abs(x / w - 0.42)
    c = c * luz[..., None]
    # El barniz: el cielo se refleja arriba, con el filo del parabrisas, y el canto redondeado agarra la luz.
    ola = 0.05 * np.sin(x / w * 2.6 + 0.6)
    barniz = 0.115 * escalon(0.26 + ola, 0.00, y / h) + 0.07 * np.exp(-((y / h - 0.275 - ola) / 0.012) ** 2)
    c = c + barniz[..., None] * np.array([0.92, 0.88, 1.10], np.float32)
    canto = np.clip((d + 9) / 9, 0, 1)
    c = c * (1 - 0.60 * canto ** 2 * np.clip(0.35 + 0.65 * ny, 0, 1))[..., None] + (0.34 * np.exp(-((d + 5) / 2.6) ** 2) * np.clip(-ny * 0.9 - nx * 0.3, 0, 1))[..., None] * np.array([1.0, 0.88, 0.80], np.float32)
    total = np.dstack([np.clip(c, 0, 1), escalon(0.6, -0.8, d)]).astype(np.float32)
    # Un filete de maple, incrustado.
    f = np.abs(d + 19) - 1.6
    m = escalon(0.8, -0.8, f)
    total[..., :3] = total[..., :3] * (1 - 0.75 * m)[..., None] + (np.array([0.80, 0.60, 0.36], np.float32) * luz[..., None] * 0.95 + barniz[..., None] * 0.8) * (0.75 * m)[..., None]
    emblema(total, w)
    chapa(total, w / 2, 27 * E)
    guardar(np.clip(total, 0, 1), "guantera-puerta")


def emblema(total, w):
    """«Andromeda» en letra de cromo, como en la cola de un gran turismo."""
    alto = 50 * E
    lienzo = Image.new("L", (w, 2 * alto), 0)
    letra = ImageFont.truetype(str(AQUI / "Yellowtail-Regular.ttf"), 47 * E)
    dibujo = ImageDraw.Draw(lienzo)
    caja_l = dibujo.textbbox((0, 0), "Andromeda", font=letra)
    dibujo.text(((w - caja_l[2] - caja_l[0]) / 2 - 2, 14 - caja_l[1] + 12), "Andromeda", font=letra, fill=255)
    lienzo = lienzo.rotate(4.0, resample=Image.BICUBIC, center=(w / 2, alto))
    forma = np.clip((desenfocar(np.asarray(lienzo, np.float32) / 255, 1.5) - 0.20) / 0.18, 0, 1)      # un poco más gruesa: es metal fundido
    dentro = cv2.distanceTransform((forma > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    alto_l = desenfocar(np.sqrt(np.clip(1 - (1 - np.clip(dentro / 5.0, 0, 1)) ** 2, 0, 1)) * 5.0, 1.1)
    metal = relieve_cromado(alto_l, 1.0)
    cara = np.clip((dentro - 2.2) / 2.0, 0, 1)                              # la cara de enfrente, plana, da al cielo
    v = np.linspace(0, 1, forma.shape[0], dtype=np.float32)[:, None]
    metal = metal * (1 - 0.72 * cara)[..., None] + ((0.98 - 0.42 * mat.suave(0.30, 0.62, v)) * 0.72 * cara)[..., None] * np.array([0.93, 0.93, 1.02], np.float32) + 0.03
    y0 = 40 * E
    zona = total[y0:y0 + 2 * alto]
    zona[..., :3] *= (1 - 0.72 * desenfocar(np.roll(np.roll(forma, 7, 0), 4, 1), 4.5))[..., None]
    zona[..., :3] *= (1 - 0.55 * desenfocar(np.roll(np.roll(forma, 2, 0), 1, 1), 1.4))[..., None]
    encima(zona, np.dstack([np.clip(metal, 0, 1), forma]).astype(np.float32))


def chapa(total, cx, cy):
    """El botón de la guantera, con su cerradura."""
    n = 40 * E
    x, y = malla(n, n, -n / 2, -n / 2)
    r = np.hypot(x, y)
    nx, ny = x / np.maximum(r, 1), y / np.maximum(r, 1)
    R = 12 * E
    capa = np.dstack([np.zeros((n, n, 3)), desenfocar(escalon(R + 1, R - 1, np.hypot(x - 4, y - 9)), 6) * 0.8]).astype(np.float32)
    encima(capa, np.dstack([np.clip(aro(r - (R - 4), nx, ny, 4), 0, 1), escalon(R + 0.7, R - 0.7, r)]))
    D = R - 8
    a = np.arctan2(y, x)
    luz = 0.40 + 0.44 * np.abs(np.cos(a + math.radians(60))) ** 5 + 0.2 * np.abs(np.cos(a + math.radians(150))) ** 9 - 0.12 * escalon(D - 5, D, r)
    encima(capa, np.dstack([np.clip(np.stack([luz * 0.95, luz * 0.94, luz * 1.04], -1), 0, 1), escalon(D + 0.7, D - 0.7, r)]))
    encima(capa, svg(n, n, f'<circle cx="{n / 2}" cy="{n / 2 - 2}" r="3.600" fill="#0A0712"/><path d="M{n / 2 - 1.800} {n / 2} h3.600 l1.200 7 h-6z" fill="#0A0712"/>'))
    encima(total, np.clip(capa, 0, 1), int(cx - n / 2), int(cy - n / 2))


def placa_de_la_puerta():
    """La lámina de aluminio cepillado donde va escrito el modo, con sus dos remaches."""
    w, h = 226 * E, 86 * E
    x, y = malla(w, h)
    d, nx, ny = caja(x, y, w / 2, h / 2, w - 12, h - 12, 7 * E)
    difusa, especular = mat.cepillado(1024, 3, 150, 256, 0.8)
    difusa, especular = difusa[:h, :w], especular[:h, :w]
    luz = 0.74 * difusa * (1.07 - 0.20 * y / h) + especular * 0.8 + 0.10 * np.exp(-((x / w - 0.30 + 0.25 * y / h) / 0.16) ** 2)
    canto = np.clip((d + 5) / 5, 0, 1)
    luz = luz * (1 - 0.45 * canto * np.clip(ny, 0, 1)) + 0.30 * canto * np.clip(-ny, 0, 1)
    luz -= 0.32 * np.exp(-((d + 11) / 1.1) ** 2) - 0.16 * np.exp(-((d + 9.2) / 1.0) ** 2)            # un filete grabado
    cara = np.dstack([np.clip(np.stack([luz * 0.985, luz * 0.965, luz * 1.01], -1), 0, 1), escalon(0.7, -0.7, d)]).astype(np.float32)
    forma = cara[..., 3]
    total = np.dstack([np.zeros((h, w, 3)), np.clip(desenfocar(np.roll(np.roll(forma, 5, 0), 3, 1), 3.2) * 0.75, 0, 1)]).astype(np.float32)
    encima(total, cara)
    for cx in (25, w - 25):
        xx, yy = x - cx, y - h / 2
        r = np.hypot(xx, yy)
        nz = np.sqrt(np.clip(1 - (r / 9.5) ** 2, 0.05, 1))
        total[..., :3] *= (1 - 0.45 * np.exp(-((np.hypot(xx - 1, yy - 3) - 6) / 3) ** 2))[..., None]
        encima(total, np.dstack([np.clip(cromar(xx / 9.5, yy / 9.5, nz), 0, 1), escalon(7.7, 6.3, r)]).astype(np.float32))
    guardar(np.clip(total, 0, 1), "guantera-placa")


def boton():
    """Una tecla de baquelita marfil en su marco cromado, suelta y oprimida. Se estira de en medio (BorderImage)."""
    w, h = 120 * E, 40 * E
    x, y = malla(w, h)
    for nombre, baja in (("boton", 0), ("boton-hundido", 1)):
        d, nx, ny = caja(x, y, w / 2, h / 2, w - 8, h - 8, 9 * E)
        total = np.zeros((h, w, 4), np.float32)
        encima(total, np.dstack([np.zeros((h, w, 3)), np.clip(desenfocar(np.roll(escalon(1, -1, d), 3, 0), 2.4) * 0.7, 0, 1)]).astype(np.float32))
        encima(total, np.dstack([np.clip(aro(d + 4, nx, ny, 4), 0, 1), escalon(0.7, -0.7, d)]).astype(np.float32))
        encima(total, np.dstack([np.full((h, w, 3), 0.02), escalon(0.7, -0.7, d + 7.5)]).astype(np.float32))
        dx = d + 11 + baja * 1.5
        v = (y - h / 2) / (h / 2 - 15)
        luz = 0.90 - 0.10 * v - 0.13 * np.clip(v, 0, 1) ** 3 + 0.08 * np.exp(-((v + 0.62) / 0.16) ** 2)
        canto = np.clip((dx + 9) / 9, 0, 1) ** 1.6
        luz = luz - 0.34 * canto * np.clip(ny * 0.8 + 0.2, 0, 1) + 0.10 * canto * np.clip(-ny, 0, 1)
        if baja:
            luz = luz * 0.86 - 0.16 * np.exp(-((v + 1.0) / 0.22) ** 2)
        luz = luz * (0.985 + 0.03 * mat.ruido(max(w, 256), 60, 9, 3, h)[:h, :w])
        color = luz[..., None] * np.array([0.965, 0.905, 0.775], np.float32)
        encima(total, np.dstack([np.clip(color, 0, 1), escalon(0.7, -0.7, dx)]).astype(np.float32))
        guardar(np.clip(total, 0, 1), nombre)


def cartilla():
    """El cuadernillo que vive en la guantera: papel crema con su franja violeta y sus grapas."""
    w, h = 252 * E, 250 * E
    x, y = malla(w, h)
    mx, my = 7 * E, 6 * E
    d, nx, ny = caja(x, y, w / 2, h / 2 - 2, w - 2 * mx, h - 2 * my, 3 * E)
    fibra = mat.papel(1024, 4, 0.7)[0][:h, :w]
    luz = 0.93 * fibra * (1.05 - 0.20 * y / h)
    luz *= 1 - 0.10 * np.exp(-((x - mx - 3) / 13) ** 2)                 # se curva hacia el lomo
    color = luz[..., None] * np.array([0.975, 0.935, 0.835], np.float32)
    franja = escalon(-0.7, 0.7, y - my) * escalon(0.7, -0.7, y - my - 30 * E)
    tinta = luz[..., None] * np.array([0.315, 0.215, 0.620], np.float32) * (0.94 + 0.10 * fibra)[..., None]
    color = color * (1 - franja)[..., None] + tinta * franja[..., None]
    forma = escalon(0.7, -0.7, d)
    total = np.dstack([np.zeros((h, w, 3)), np.clip(desenfocar(np.roll(np.roll(forma, 7, 0), 3, 1), 5) * 0.75, 0, 1)]).astype(np.float32)
    # Las hojas de abajo se asoman un poco.
    for k, tono in ((2, 0.70), (1, 0.80)):
        encima(total, np.dstack([np.full((h, w), tono), np.full((h, w), tono * 0.96), np.full((h, w), tono * 0.86), np.roll(np.roll(forma, 2 * k, 0), 2 * k, 1)]).astype(np.float32))
    encima(total, np.dstack([np.clip(color, 0, 1), forma]).astype(np.float32))
    guardar(np.clip(total, 0, 1), "cartilla")


def puerta_abierta():
    """La puerta ya abatida, vista casi de canto: su forro de terciopelo y la chapa."""
    w, h = 262 * E, 22 * E
    x, y = malla(w, h)
    v = y / h
    mete = 5 * E * (1 - v)
    m = escalon(-0.8, 0.8, np.minimum(x - 6 + mete * 0 , w - 6 - x)) * escalon(0.8, -0.8, y - (h - 6))
    pelo = 0.6 + 0.5 * mat.ruido(w, 5, 61, 2, h) + 0.25 * mat.ruido(w, 80, 62, 2, h)
    luz = (0.30 + 0.50 * v) * pelo * (0.75 + 0.5 * np.exp(-((x / w - 0.5) / 0.35) ** 2))
    c = luz[..., None] * np.array([0.36, 0.24, 0.55], np.float32)
    borde = np.exp(-((y - (h - 9)) / 3.2) ** 2)
    c = c * (1 - borde)[..., None] + (np.array([0.62, 0.36, 0.20], np.float32) * (0.75 + 0.35 * np.exp(-((y - (h - 11)) / 1.5) ** 2))[..., None]) * borde[..., None]
    guardar(np.clip(np.dstack([c, m]), 0, 1), "guantera-abierta")


# ── Los testigos ─────────────────────────────────────────────────────────────
SIGNOS = {   # como los del tablero de un coche: trazo parejo, en una caja de 24 × 24
    "energia": '<path d="M13.400 2.800L5.200 13.600h5.600L9.600 21.200L18.800 10h-6z"/>',
    "imagen": '<rect x="2.800" y="4.400" width="18.400" height="12.600" rx="1.800"/><path d="M8.500 20.400h7M12 17v3.400M6 10.700h2l1.600-3l2.600 6l2-4.200l1 1.200H18"/>',
    "pantalla": '<rect x="5" y="10.600" width="14" height="10" rx="1.900"/><path d="M8.200 10.600V7.300a3.900 3.900 0 0 1 7.500-1.500M12 14.300v2.800"/>',
    "dormir": '<path d="M4.200 9h12.600v6.200a4.600 4.600 0 0 1-4.600 4.600H8.800a4.600 4.600 0 0 1-4.600-4.600zM16.800 10.700h1.700a2.300 2.300 0 0 1 0 5.200h-1.800M7.600 6.200c-.9-1.100.9-1.700 0-2.900M10.600 6.200c-.9-1.100.9-1.700 0-2.900M13.600 6.200c-.9-1.100.9-1.700 0-2.900"/>',
    "avisos": '<path d="M6 16.800V11a6 6 0 0 1 9.200-5.100M18 9.700v7.100M4.200 16.800h15.600M10 19.700a2.100 2.100 0 0 0 4 0M3.600 20.400L20.400 3.600"/>',
    "fondo": '<rect x="2.800" y="4.400" width="18.400" height="15.200" rx="1.800"/><path d="M3.200 17l5.300-6l4 4.500l2.700-2.700l5.600 5"/><circle cx="16" cy="8.700" r="1.500"/>',
    "ambiente": '<path d="M8.700 17.600V5.200l10.200-2v12.200"/><ellipse cx="6.300" cy="17.700" rx="2.500" ry="2.100"/><ellipse cx="16.500" cy="15.500" rx="2.500" ry="2.100"/>',
    "actualizar": '<path d="M20 12a8 8 0 1 1-2.500-5.800M20.300 3.200l-.4 4.200l-4.200-.4M12 7.600v4.900l3 1.900"/>',
    "servicios": '<path d="M10.300 3.300h3.400l.6 2.400l1.900.8l2.200-1.200l2.300 2.300l-1.200 2.200l.8 1.900l2.400.6M10.300 3.300l-.6 2.400l-1.900.8l-2.200-1.200l-2.300 2.300l1.200 2.200l-.8 1.900l-2.400.6v0M1.300 12.300v1.400l2.400.6l.8 1.900l-1.200 2.200l2.300 2.300l2.200-1.200l1.900.8l.6 2.400h3.400l.6-2.400l1.900-.8l2.200 1.200l2.300-2.300l-1.200-2.200l.8-1.900l2.400-.6v-1.400M10 10.300v4.900M14 10.300v4.900"/>',
    "fusible": '<rect x="3.600" y="4.200" width="16.800" height="9.800" rx="2.300"/><path d="M6.400 14v5.800h3.200V14M14.400 14v5.800h3.200V14M6.900 9.100h1.700c1.200-3 2.600-3 3.400 0s2.200 3 3.400 0h1.700"/>'}
TINTAS = (("apagado", "#8D87A8", 0.30, 0.0), ("puesto", "#6BF09E", 1.0, 1.0), ("espera", "#FFB43C", 1.0, 1.0), ("tenue", "#C9C3E0", 0.78, 0.25))


def testigos():
    """Una hoja con los diez signos (columnas) en sus cuatro luces (renglones). Cada celda mide 31 × 36."""
    lado, alto = 31 * E, 36 * E
    n = len(SIGNOS)
    hoja = np.zeros((alto * len(TINTAS), lado * n, 4), np.float32)
    k = 0.92 * E
    # Un signo encendido junto a otro apagado: el resplandor se acaba antes de la orilla de su celda, sin cortarse.
    x = np.arange(lado)
    orilla = escalon(0, 5 * E, np.minimum(x, lado - 1 - x).astype(np.float32))[None, :]
    for j, (_, color, alfa, brillo) in enumerate(TINTAS):
        for i, signo in enumerate(SIGNOS.values()):
            a = svg(lado, alto, f'<g transform="translate({lado / 2 - 12 * k} {alto / 2 - 12 * k}) scale({k})" fill="none" stroke="{color}" stroke-width="1.750" stroke-linecap="round" stroke-linejoin="round">{signo}</g>')
            capa = np.zeros((alto, lado, 4), np.float32)
            if brillo:
                aura = desenfocar(a[..., 3], 7) * 1.5 + desenfocar(a[..., 3], 2.5) * 0.35
                capa = np.dstack([np.broadcast_to(mat.rgb(color), (alto, lado, 3)), np.clip(aura * 0.62 * brillo * orilla, 0, 1)]).astype(np.float32)
                a[..., :3] = a[..., :3] * 0.62 + 0.38
            a[..., 3] *= alfa
            encima(capa, a)
            hoja[j * alto:(j + 1) * alto, i * lado:(i + 1) * lado] = capa
    guardar(np.clip(hoja, 0, 1), "testigos")


# ── La figurita del tablero ──────────────────────────────────────────────────
def figurita():
    """Sudo de piloto, sobre su base. Es la misma imagen de Despegue, en chico: aquí nadie lo vuelve a dibujar."""
    alto = 104 * E
    for nombre, sale in (("sudo-piloto@2x.png", "sudo"), ("sudo-piloto-parpadea@2x.png", "sudo-parpadea")):
        im = Image.open(SUDO / nombre).convert("RGBA").crop((86, 60, 442, 604))
        im = im.resize((round(im.width * alto / im.height), alto), Image.LANCZOS)
        im.save(SUYAS / f"{sale}.png", optimize=True)
        print(f"modos/{sale}.png {im.size} {(SUYAS / (sale + '.png')).stat().st_size // 1024} kB")
    w, h = 66 * E, 22 * E
    x, y = malla(w, h, -w / 2, -h / 2)
    total = np.zeros((h, w, 4), np.float32)
    encima(total, np.dstack([np.zeros((h, w, 3)), 0.80 * np.exp(-((x / 58) ** 2 + ((y - 9) / 9) ** 2) ** 2)]).astype(np.float32))
    for cy, rx, ry, tono in ((5, 52, 13, 0), (0, 50, 12, 1)):
        d = np.hypot(x / rx, (y - cy) / ry)
        nx, ny = x / rx, (y - cy) / ry
        if tono == 0:
            c = cromar(np.clip(nx, -0.95, 0.95) * 0.8, np.full_like(nx, 0.25) + 0.5 * np.clip(ny, 0, 1), np.sqrt(np.clip(1 - np.clip(nx * 0.8, -0.95, 0.95) ** 2 - 0.1, 0.05, 1)))
        else:
            luz = 0.13 + 0.16 * np.clip(-ny, 0, 1) + 0.62 * np.exp(-((d - 0.95) / 0.045) ** 2)
            c = np.stack([luz, luz * 0.95, luz * 1.32], -1)
        encima(total, np.dstack([np.clip(c, 0, 1), escalon(1.03, 0.97, d)]).astype(np.float32))
    guardar(np.clip(total, 0, 1), "sudo-base")


# ── En la barra, y su sonido ─────────────────────────────────────────────────
def barra():
    """La perilla chica: su cuerpo, su marca y un resplandor por modo (en Normal, ninguno)."""
    n = 72
    x, y = malla(n, n, -n / 2, -n / 2)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    R, tapa = 30.0, 23.0
    hacia = -(0.42 * x + 0.90 * y) / np.maximum(r, 1)
    total = np.dstack([np.zeros((n, n, 3)), 0.55 * desenfocar(escalon(R + 1, R - 1, np.hypot(x, y - 2)), 1.6)]).astype(np.float32)
    dientes = np.clip(0.5 + 0.5 * np.cos(a * 26), 0, 1)
    luz = (0.16 + 0.42 * dientes) * (0.95 + 0.75 * hacia)
    encima(total, np.dstack([np.clip(np.stack([luz * 0.95, luz * 0.94, luz * 1.08], -1), 0, 1), escalon(R + 0.6, R - 0.6, r)]).astype(np.float32))
    encima(total, np.dstack([np.clip(aro(r - (tapa - 1.5), x / np.maximum(r, 1), y / np.maximum(r, 1), 2.5), 0, 1), escalon(tapa + 1.6, tapa + 0.4, r)]).astype(np.float32))
    disco = tapa - 3
    luz = 0.50 + 0.40 * np.abs(np.cos(a + math.radians(64))) ** 4 + 0.14 * np.abs(np.cos(a + math.radians(154))) ** 8 + 0.08 * hacia
    encima(total, np.dstack([np.clip(np.stack([luz * 0.95, luz * 0.95, luz * 1.03], -1), 0, 1), escalon(disco + 0.7, disco - 0.7, r)]).astype(np.float32))
    guardar(np.clip(total, 0, 1), "barra")
    c = n / 2
    guardar(svg(n, n, f'<rect x="{c - 4.200}" y="{c - 27.500}" width="8.400" height="27" rx="4.200" fill="#17122A"/><rect x="{c - 2.700}" y="{c - 26}" width="5.400" height="23.500" rx="2.700" fill="#FF5A3C"/>'), "barra-marca")
    m = 124
    x, y = malla(m, m, -m / 2, -m / 2)
    r = np.hypot(x, y)
    for modo in MODOS[1:]:
        k = mat.rgb(LUZ[modo])
        arillo = escalon(1.9, 0.9, np.abs(r - 34.5))
        aura = 0.62 * np.exp(-np.abs(r - 34.5) / 7.5) * escalon(m / 2, m / 2.6, r)
        color = k[None, None] * (1 - 0.35 * arillo[..., None]) + 0.35 * arillo[..., None]
        guardar(np.clip(np.dstack([color, np.maximum(aura, arillo)]), 0, 1), f"barra-luz-{modo}")


def clac():
    """El tope de la perilla: una bolita de acero que cae en su hueco. Seco, corto y con un poco de cuerpo."""
    tasa = 48000
    n = int(0.16 * tasa)
    t = np.arange(n) / tasa
    azar = np.random.default_rng(6)
    suena = np.zeros(n)
    for cuando, fuerza, tonos in ((0.004, 0.45, ((3150, 0.0045, 0.8), (5200, 0.0026, 0.6))), (0.023, 1.0, ((168, 0.017, 0.9), (412, 0.012, 0.75), (1480, 0.0065, 0.8), (2730, 0.0048, 0.7), (4650, 0.0028, 0.45)))):
        u = np.maximum(t - cuando, 0)
        vivo = t >= cuando
        for f, cae, cuanto in tonos:
            suena += vivo * fuerza * cuanto * np.sin(2 * np.pi * f * u) * np.exp(-u / cae)
        suena += vivo * fuerza * 0.55 * azar.normal(0, 1, n) * np.exp(-u / 0.0011)
    # Adentro del tablero suena apagado.
    from scipy.signal import butter, lfilter
    b, a = butter(2, 5200 / (tasa / 2))
    suena = lfilter(b, a, suena)
    suena = np.tanh(suena * 1.1)
    suena *= 0.62 / np.abs(suena).max() * np.clip((t[-1] - t) / 0.03, 0, 1)
    destino = SUYAS.parent / "sounds"
    destino.mkdir(parents=True, exist_ok=True)
    crudo = Path("/tmp/clac.wav")
    with wave.open(str(crudo), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(tasa)
        f.writeframes((suena * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", crudo, "-c:a", "libvorbis", "-q:a", "5", "-map_metadata", "-1", destino / "clac.oga"], check=True)
    crudo.unlink()
    print("sounds/clac.oga", (destino / "clac.oga").stat().st_size, "B")


PIEZAS = {"tablero": lambda: guardar(np.clip(tablero(), 0, 1), "tablero"), "lumbre": lumbre, "perilla": perilla, "focos": focos, "caratulas": caratulas, "aguja": aguja, "vidrio": vidrio,
          "puerta": puerta, "placa": placa_de_la_puerta, "boton": boton, "cartilla": cartilla, "abierta": puerta_abierta, "testigos": testigos, "figurita": figurita, "barra": barra, "clac": clac}


def main():
    for nombre in sys.argv[1:] or PIEZAS:
        PIEZAS[nombre]()


if __name__ == "__main__":
    main()
