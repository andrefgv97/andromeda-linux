"""Andromeda Linux — los materiales de los temas: cuero, lino, papel, madera, aluminio y tela.

Cada uno es un mosaico cuadrado sin costuras, calculado aquí (nada de fotos). Se dibujan con luz:
primero el relieve y luego cómo le pega una lámpara desde arriba a la izquierda.

    relieve → luz(relieve) → tinte(color)
"""

import cv2
import numpy as np
from scipy.spatial import cKDTree


def rgb(hexa):
    hexa = hexa.lstrip("#")
    return np.array([int(hexa[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def malla(n, alto=None):
    alto = alto or n
    y, x = np.mgrid[0:alto, 0:n].astype(np.float32)
    return x + 0.5, y + 0.5


def ruido(n, celda, semilla, octavas=1, alto=None, celda_y=None, caida=0.5):
    """Ruido suave que se repite sin costura. `celda`: tamaño de sus manchas, en pixeles."""
    alto = alto or n
    celda_y = celda_y or celda
    azar = np.random.default_rng(semilla)
    total, peso, suma = np.zeros((alto, n), np.float32), 1.0, 0.0
    for _ in range(octavas):
        cx, cy = max(1, round(n / celda)), max(1, round(alto / celda_y))
        g = azar.random((cy, cx), np.float32)
        g = np.pad(g, 2, mode="wrap")
        fx, fy = n / cx, alto / cy
        x, y = malla(n, alto)
        total += peso * cv2.remap(g, x / fx + 1.5, y / fy + 1.5, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        suma += peso
        peso *= caida
        celda, celda_y = celda / 2, celda_y / 2
        if min(celda, celda_y) < 1.2:
            break
    return total / suma


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def poros(n, celda, semilla, desorden=0.5, estira=1.0):
    """Distancia a la grieta más cercana entre los granos del cuero (F2 − F1), sin costura."""
    azar = np.random.default_rng(semilla)
    cx, cy = round(n / (celda * estira)), round(n / celda * 1.1547)
    cy += cy % 2
    gx, gy = np.meshgrid(np.arange(cx), np.arange(cy))
    p = np.stack([(gx + 0.5 * (gy % 2) + 0.5 + azar.uniform(-desorden, desorden, gx.shape)) * n / cx,
                  (gy + 0.5 + azar.uniform(-desorden, desorden, gx.shape)) * n / cy], -1).reshape(-1, 2) % n
    arbol = cKDTree(p, boxsize=n)
    x, y = malla(n)
    # Los bordes de los granos ondulan un poco: nada en el cuero es recto.
    dx = (ruido(n, celda * 0.8, semilla + 1, 2) - 0.5) * celda * 0.7
    dy = (ruido(n, celda * 0.8, semilla + 2, 2) - 0.5) * celda * 0.7
    d, i = arbol.query(np.stack([(x + dx) % n, (y + dy) % n], -1).reshape(-1, 2) % n, k=2)
    alto = azar.random(len(p), np.float32)[i[:, 0]]
    return (d[:, 1] - d[:, 0]).reshape(n, n).astype(np.float32) / celda, alto.reshape(n, n)


def desenfoca(a, s):
    """Desenfoque que también se repite sin costura."""
    m = int(np.ceil(s * 3)) + 1
    return cv2.GaussianBlur(np.pad(a, m, mode="wrap"), (0, 0), s)[m:-m, m:-m]


def luz(relieve, fuerza=1.0, de=(-0.55, -0.70, 0.62), brillo=0.0, dureza=24):
    """Cuánta luz le llega a cada punto del relieve: 1 es la de una superficie lisa."""
    gx = (np.roll(relieve, -1, 1) - np.roll(relieve, 1, 1)) * 0.5 * fuerza
    gy = (np.roll(relieve, -1, 0) - np.roll(relieve, 1, 0)) * 0.5 * fuerza
    nz = 1 / np.sqrt(gx * gx + gy * gy + 1)
    nx, ny = -gx * nz, -gy * nz
    l = np.array(de, np.float32)
    l /= np.linalg.norm(l)
    difusa = np.maximum(nx * l[0] + ny * l[1] + nz * l[2], 0) / l[2]
    if not brillo:
        return difusa, 0
    m = l + np.array([0, 0, 1], np.float32)
    m /= np.linalg.norm(m)
    especular = np.maximum(nx * m[0] + ny * m[1] + nz * m[2], 0) ** dureza
    return difusa, brillo * (especular - m[2] ** dureza)


# ── Cuero de flor entera: granos apretados, grietas finas y arrugas largas ───
def cuero(n=512, celda=9.0, semilla=7, grieta=1.0, arruga=1.0):
    """(difusa, especular) de un trozo de cuero de n × n."""
    grande, alto = poros(n, celda, semilla)
    chico, _ = poros(n, celda * 0.52, semilla + 11)
    domo = np.sqrt(np.clip(grande / 0.42, 0, 1))
    fino = np.sqrt(np.clip(chico / 0.45, 0, 1))
    vena = ruido(n, celda * 7, semilla + 5, 3)
    vena = 1 - suave(0.0, 0.035, np.abs(vena - 0.5))            # arrugas: donde el ruido cruza su mitad
    relieve = domo * (0.75 + 0.35 * alto) + 0.28 * fino - 0.55 * arruga * desenfoca(vena, 0.9)
    relieve = desenfoca(relieve, 0.55) * celda * 0.16 * grieta + ruido(n, celda * 5, semilla + 3, 2) * celda * 0.35
    difusa, especular = luz(relieve, 1.0, brillo=0.10, dureza=18)
    fondo = 1 - 0.16 * grieta * (1 - domo) ** 1.5 - 0.10 * arruga * desenfoca(vena, 0.8)   # en la grieta entra menos luz
    manchas = 1 + 0.07 * (ruido(n, n / 5, semilla + 8, 3) - 0.5)
    return difusa * fondo * manchas, especular


# ── Metal cepillado: rayas finas de una sola dirección ───────────────────────
def cepillado(n=512, semilla=3, largo=150, alto=None, fuerza=1.0):
    """(difusa, especular) de una lámina cepillada de izquierda a derecha."""
    alto = alto or n
    rayas = sum(p * (ruido(n, l, semilla + k, 1, alto, g) - 0.5) for k, (p, l, g) in enumerate(((0.50, largo, 1.0), (0.32, largo * 0.45, 1.0), (0.26, largo * 2.2, 2.2), (0.12, 26, 1.0))))
    brillo = np.clip(ruido(n, largo * 1.6, semilla + 9, 1, alto, 1.3) - 0.68, 0, 1) * 1.5      # unas cuantas rayas pescan la luz
    banda = 0.05 * (ruido(n, n / 1.5, semilla + 12, 2, alto, alto / 3) - 0.5)
    return 1 + fuerza * (0.34 * rayas + banda), fuerza * 0.16 * brillo


# ── Madera: anillos, fibra y poros a lo largo ────────────────────────────────
def madera(n=1024, semilla=5, anillos=7, alto=None, onda=1.0, poro=1.0):
    """Cuánto se oscurece cada punto (0 a 1) de una tabla con la veta de izquierda a derecha."""
    alto = alto or n
    _, y = malla(n, alto)
    u = y / alto * anillos + onda * 1.5 * ruido(n, n / 1.6, semilla, 2, alto, alto / 3) + 0.22 * ruido(n, n / 5, semilla + 1, 2, alto, alto / 14)
    veta = (0.5 + 0.5 * np.cos(2 * np.pi * u)) ** 2.4
    fibra = 0.6 * ruido(n, 110, semilla + 2, 1, alto, 1.3) + 0.4 * ruido(n, 46, semilla + 3, 1, alto, 1.0)
    puntos = suave(0.70, 0.86, ruido(n, 17, semilla + 4, 1, alto, 1.0)) * (0.35 + 0.65 * veta)
    return np.clip(0.40 * veta + 0.42 * (fibra - 0.18) + 0.42 * poro * puntos, 0, 1)


def tabla(claro, oscuro, veta, contraste=1.0):
    """Le pone sus dos colores a la madera."""
    a, b = rgb(claro)[None, None], rgb(oscuro)[None, None]
    return np.clip(a + (b - a) * np.clip(veta * contraste, 0, 1)[..., None], 0, 1)


# ── Tela: hilos que pasan por arriba y por abajo ─────────────────────────────
def tela(n=480, hilo=4, semilla=2, relieve=1.0):
    """(difusa, especular) de una lona de hilos de `hilo` pixeles."""
    x, y = malla(n)
    ix, iy = np.floor(x / hilo).astype(int), np.floor(y / hilo).astype(int)
    azar = np.random.default_rng(semilla)
    ux, uy = azar.uniform(0.75, 1.15, n // hilo), azar.uniform(0.75, 1.15, n // hilo)
    ax, ay = np.abs(np.sin(np.pi * x / hilo)) ** 0.8, np.abs(np.sin(np.pi * y / hilo)) ** 0.8
    arriba = (ix + iy) % 2 == 0
    h = np.where(arriba, ax * (0.55 + 0.45 * ay) * ux[ix % len(ux)], ay * (0.55 + 0.45 * ax) * uy[iy % len(uy)])
    h = desenfoca(h.astype(np.float32), 0.45) * hilo * 0.34 * relieve
    d, e = luz(h, 1.0, brillo=0.05, dureza=10)
    fibra = 1 + 0.10 * (ruido(n, 1.8, semilla + 1, 1, celda_y=30) + ruido(n, 30, semilla + 2, 1, celda_y=1.8) - 1)
    return d * fibra * (0.90 + 0.10 * np.clip(h / (hilo * 0.3), 0, 1)), e


def lino(color, n=1280, escala=2, semilla=31):
    """RGB (0 a 1) de una tela de lino vista de cerca: fibras largas y desiguales, el tejido de cada hilo
    y sus motas, que son los nudos del lino. Es el de la mesa (fondos.py), con los hilos a la vista."""
    urdimbre, trama = ruido(n, escala / .55, 11, celda_y=escala / .035), ruido(n, escala / .035, 23, celda_y=escala / .55)
    difusa, _ = tela(n, 3 * escala, semilla, 1.0)
    motas = suave(.74, .97, ruido(n, 40 * escala, semilla + 10, 1, celda_y=3 * escala)) + suave(.74, .97, ruido(n, 3 * escala, semilla + 11, 1, celda_y=40 * escala))
    fino = np.random.default_rng(5).random((n, n), np.float32) - .5
    v = 1 + ((urdimbre + trama) * .5 - .5) * .34 + fino * .05
    v = v * (1 + (difusa - difusa.mean()) * .30) * (1 + .08 * motas) * (1 + .07 * (ruido(n, n / 4, semilla + 12, 3) - .5))
    # Los hilos más claros tiran un poco a lo cálido, como el lino sin teñir.
    c = np.array(rgb(color), np.float32)[None, None] * v[..., None]
    return np.clip(c * (1 + np.clip(v - 1, -.3, .5)[..., None] * np.array([.22, .10, -.10], np.float32)), 0, 1)


# ── Papel: fibras revueltas, casi liso ───────────────────────────────────────
def papel(n=512, semilla=4, fuerza=1.0):
    h = 0.9 * ruido(n, 9, semilla, 2) + 0.22 * ruido(n, 2.4, semilla + 1, 1) + 1.2 * ruido(n, 40, semilla + 2, 2)
    d, _ = luz(h * 0.7 * fuerza, 1.0)
    return 1 + (d - d.mean()) * 0.42 + 0.05 * fuerza * (ruido(n, n / 4, semilla + 3, 3) - 0.5), 0


def tinte(color, material, contraste=1.0, calido=0.0):
    """Le pone color a un material; las partes en sombra se van un poco hacia lo cálido."""
    difusa, especular = material
    d = 1 + (difusa - difusa.mean()) * contraste
    c = np.asarray(color, np.float32)[None, None] * d[..., None]
    if calido:
        c = c * (1 + calido * np.clip(1 - d, -0.5, 0.5)[..., None] * np.array([1.0, 0.1, -0.9], np.float32))
    if not np.isscalar(especular):
        c = c + (especular * contraste)[..., None] * np.array([1.0, 0.93, 0.82], np.float32)
    return np.clip(c, 0, 1)


def ocho(a):
    return np.clip(np.asarray(a) * 255 + 0.5, 0, 255).astype(np.uint8)
