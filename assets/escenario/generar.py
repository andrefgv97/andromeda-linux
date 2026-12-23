#!/usr/bin/env python3
"""Andromeda Linux — imágenes del Modo Escenario: la tapa de un estuche de gira.

Adentro de la tapa, forrada de terciopelo, va lo que se revisa antes de salir: el repertorio
escrito con plumón y pegado con cinta, el escenario en miniatura (el telón se abre sobre los
visuales de verdad), los gobos para escoger cuál, las pantallas y el letrero que se enciende
al salir a escena.

La lámpara está arriba a la izquierda. Lo que se enciende va en su propia imagen y los textos
los pone QML. Todo al doble de tamaño. Los visuales son los *.frag (ver generar.sh).

    python3 assets/escenario/generar.py [NOMBRE…]     requiere numpy, opencv, pillow y rsvg-convert
"""

import importlib.util
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "assets/ventanas"))
import generar as taller  # noqa: E402
from generar import escalon, grano, polar, ruido, svg  # noqa: E402

ficha = importlib.util.spec_from_file_location("pedalera", REPO / "assets/suena/generar.py")
pedalera = importlib.util.module_from_spec(ficha)
ficha.loader.exec_module(pedalera)
suave, caja, canto, sombra, tinta, relieve, encima = (getattr(pedalera, n) for n in ("suave", "caja", "canto", "sombra", "tinta", "relieve", "encima"))
CROMO, tornillo = pedalera.CROMO, pedalera.tornillo

azar = taller.azar = np.random.default_rng(20261225)

E = 2
ESTUCHE = (1040, 660)
PAPEL = (364, 566)
BOCA = (556, 328)                        # la maqueta completa; el hueco va 14 adentro
MARGEN = 18 * E


def guardar(a, nombre, grande=False):
    """Las piezas chicas en PNG. Las grandes, llenas de textura, en WebP: pesan la décima parte."""
    if not grande:
        return taller.guardar(np.asarray(a, np.float32), "escenario", nombre)
    destino = taller.PLASMOIDES / "org.andromeda.escenario/contents/images" / f"{nombre}.webp"
    destino.parent.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    im.save(destino, quality=88, alpha_quality=95, method=6)
    print(f"escenario/{nombre}.webp", im.size, destino.stat().st_size // 1024, "kB")
    return im


def terciopelo(h, w, hexa, hondo=0.0):
    """Pelo corto peinado hacia abajo: brilla donde se ve de lado y se marca donde pasó la mano."""
    pelo = ruido(h, w, (9, 2), 2) * 0.6 + ruido(h, w, (3, 3), 2) * 0.4
    mano = ruido(h, w, (150, 90), 3)
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    x = np.linspace(0, 1, w, dtype=np.float32)[None]
    luz = 0.62 + 0.34 * np.exp(-(((x - 0.24) / 0.5) ** 2 + ((y - 0.10) / 0.55) ** 2)) - 0.20 * y
    luz = luz * (0.86 + 0.28 * escalon(0.35, 0.68, mano)) + 0.16 * (pelo - 0.5) + grano(h, w, 0.012) - hondo
    return np.clip(luz, 0, 2)[..., None] * tinta(hexa)


def aluminio(h, w, a_lo_largo):
    veta = ruido(h, w, (1.4, 200) if a_lo_largo else (200, 1.4), 2)
    return 0.62 + 0.24 * (veta - 0.5) + grano(h, w, 0.010)


def estuche():
    w, h = ESTUCHE[0] * E, ESTUCHE[1] * E
    borde = 20 * E
    fuera, dentro = caja(h, w, 0, 0, w, h, 26 * E), caja(h, w, borde, borde, w - 2 * borde, h - 2 * borde, 7 * E)
    fondo = terciopelo(h, w, "#45308C")
    # El forro se hunde: sombra pegada a la orilla, más fuerte del lado de la lámpara.
    cae = np.roll(np.roll(suave(1 - dentro, 11 * E), 6 * E, 0), 4 * E, 1)
    fondo *= (1 - 0.78 * np.clip(cae, 0, 1) ** 1.2)[..., None]

    # El perfil de aluminio: dos caras y el canal de en medio.
    d = cv2.distanceTransform((fuera > 0.5).astype(np.uint8), cv2.DIST_L2, 5) / E
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    acostado = np.minimum(y, h - y) < np.minimum(x, w - x)
    metal = np.where(acostado, aluminio(h, w, True), aluminio(h, w, False))
    perfil = np.where(d < 7, 0.10 + 0.28 * np.sin(np.clip(d / 7, 0, 1) * math.pi), 0) + np.where((d > 8) & (d < 18), 0.06, 0)
    ranura = np.exp(-((d - 7.6) / 0.8) ** 2) + 0.8 * np.exp(-((d - 18.6) / 1.0) ** 2)
    lado = np.where(acostado, np.where(y < h / 2, 0.16, -0.16), np.where(x < w / 2, 0.10, -0.12))
    metal = (metal + perfil + lado) * (1 - 0.72 * np.clip(ranura, 0, 1)) + 0.10 * canto(fuera, 5 * E)
    raya = escalon(0.70, 0.78, ruido(h, w, 60, 3) * 0.6 + ruido(h, w, (2, 40), 2) * 0.4)
    metal = metal * (1 - 0.13 * raya)
    color = np.clip(metal, 0, 1.2)[..., None] * tinta("#C9C5D8")
    todo = fondo * dentro[..., None] + color * (1 - dentro[..., None])
    a = np.dstack([np.clip(todo, 0, 1), fuera]).astype(np.float32)

    piezas = ""
    # Remaches a lo largo del perfil.
    for i in range(1, 11):
        for yy in (13 * E, h - 13 * E):
            piezas += remache(w * i / 11, yy)
    for i in range(1, 7):
        for xx in (13 * E, w - 13 * E):
            piezas += remache(xx, h * i / 7)
    # Las esquinas: placa de acero de tres remaches y la bola.
    for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        ex, ey = sx * w, sy * h
        fx, fy = (1 if sx == 0 else -1), (1 if sy == 0 else -1)
        placa = f"M{ex - 4 * fx} {ey - 4 * fy} H{ex + 128 * fx} L{ex + 116 * fx} {ey + 36 * fy} H{ex + 62 * fx} Q{ex + 38 * fx} {ey + 38 * fy} {ex + 36 * fx} {ey + 62 * fy} V{ey + 116 * fy} L{ex - 4 * fx} {ey + 128 * fy} Z"
        piezas += (f'<path d="{placa}" fill="#05030D" opacity=".55" transform="translate(4 7)" filter="url(#b3)"/><path d="{placa}" fill="url(#placa)" stroke="#fff" stroke-opacity=".45" stroke-width="1.500"/>'
                   f'<circle cx="{ex + 27 * fx + 3}" cy="{ey + 27 * fy + 6}" r="27" fill="#05030D" opacity=".6" filter="url(#b3)"/><circle cx="{ex + 27 * fx}" cy="{ey + 27 * fy}" r="26" fill="url(#bola)"/>'
                   f'<ellipse cx="{ex + 27 * fx - 8}" cy="{ey + 27 * fy - 10}" rx="8" ry="5" fill="#fff" opacity=".85" transform="rotate(-35 {ex + 27 * fx - 8} {ey + 27 * fy - 10})" filter="url(#b1)"/>')
        piezas += remache(ex + 98 * fx, ey + 16 * fy) + remache(ex + 16 * fx, ey + 98 * fy)
    defs = CROMO + """<linearGradient id="placa" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F2EFFA"/><stop offset=".35" stop-color="#A29CBC"/><stop offset=".62" stop-color="#6E6790"/><stop offset="1" stop-color="#B9B3D0"/></linearGradient>
      <radialGradient id="bola" cx=".36" cy=".30" r=".85"><stop offset="0" stop-color="#fff"/><stop offset=".28" stop-color="#C9C4DC"/><stop offset=".62" stop-color="#5A5478"/><stop offset=".86" stop-color="#2A2444"/><stop offset="1" stop-color="#8F88AE"/></radialGradient>
      <radialGradient id="rem" cx=".36" cy=".30" r=".9"><stop offset="0" stop-color="#fff"/><stop offset=".45" stop-color="#A9A3C4"/><stop offset="1" stop-color="#2F2948"/></radialGradient>
      <filter id="b1"><feGaussianBlur stdDeviation="1.400"/></filter><filter id="b3"><feGaussianBlur stdDeviation="3.500"/></filter>"""
    encima(a, svg(w, h, piezas, defs))
    a[..., 3] = np.maximum(a[..., 3] * fuera, 0)
    guardar(a, "estuche", grande=True)


def remache(x, y):
    return (f'<circle cx="{x + 1.500:.1f}" cy="{y + 2.500:.1f}" r="7.500" fill="#05030D" opacity=".55"/><circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="url(#rem)"/>')


def cinta(largo, ancho, hexa="#17141F", tela=1.0):
    """Cinta de escenario: tela mate, con los cortes a mano."""
    h, w = ancho, largo
    hilo = (0.5 + 0.5 * np.sin(np.arange(w) * 1.55))[None] * 0.5 + (0.5 + 0.5 * np.sin(np.arange(h) * 1.75))[:, None] * 0.5
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    luz = 1.0 + tela * (0.20 * (hilo - 0.5) + 0.26 * (ruido(h, w, (30, 60), 3) - 0.5) + 0.22 * np.exp(-((y - 0.2) / 0.22) ** 2)) + grano(h, w, 0.020)
    izq = 5 + 6 * ruido(h, 8, (6, 8), 2)[:, :1] + 2 * ((np.arange(h) // 4) % 2)[:, None]
    der = w - 5 - 6 * ruido(h, 8, (7, 8), 2)[:, :1] - 2 * ((np.arange(h) // 5) % 2)[:, None]
    x = np.arange(w, dtype=np.float32)[None]
    m = np.clip(x - izq, 0, 1) * np.clip(der - x, 0, 1) * np.clip(np.arange(h) - 1, 0, 1)[:, None] * np.clip(h - 2 - np.arange(h), 0, 1)[:, None]
    return np.dstack([np.clip(luz[..., None] * tinta(hexa), 0, 1), m]).astype(np.float32)


def girar(a, grados, lado):
    """Una capa RGBA girada, centrada en un cuadro de ese lado."""
    h, w = a.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), grados, 1)
    m[:, 2] += lado / 2 - np.array([w, h]) / 2
    pre = a.copy()
    pre[..., :3] *= pre[..., 3:]
    g = cv2.warpAffine(pre, m, (lado, lado), flags=cv2.INTER_CUBIC)
    g[..., :3] /= np.maximum(g[..., 3:], 1e-4)
    return np.clip(g, 0, 1)


def papel():
    """La hoja del repertorio: doblada en cuatro, vuelta a abrir y pegada en las esquinas."""
    w, h = PAPEL[0] * E, PAPEL[1] * E
    W, H = w + 2 * MARGEN, h + 2 * MARGEN
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    orilla = 1.6 * (ruido(H, W, 26, 2) - 0.5)
    m = np.clip(np.minimum.reduce([x - MARGEN, W - MARGEN - x, y - MARGEN, H - MARGEN - y]) + orilla + 0.5, 0, 1)
    arruga = suave(ruido(H, W, 150, 4), 2.0) * 9 + suave(ruido(H, W, 46, 3), 1.5) * 1.6
    # Los dos dobleces: cada cuarto de hoja se inclina distinto.
    dx, dy = (x - W * 0.5) / E, (y - H * 0.485) / E
    arruga += 5.0 * np.exp(-np.abs(dx) / 16) - 6.0 * np.exp(-np.abs(dy) / 20)
    luz = 0.930 + np.clip(relieve(arruga, 0.42), -0.17, 0.09) + 0.020 * (ruido(H, W, (2, 9), 2) - 0.5) + grano(H, W, 0.008)
    luz -= 0.10 * np.exp(-(np.minimum(np.abs(dx), np.abs(dy)) / 0.7) ** 2) * (0.5 + 0.5 * ruido(H, W, 30, 2))
    luz -= 0.09 * (y / H) + 0.04 * (x / W)
    color = luz[..., None] * tinta("#FBF6E8")
    # Un aro de café: en algún ensayo alguien dejó la taza encima.
    r = np.hypot(x - W * 0.80, y - H * 0.865) / E
    aro = np.exp(-((r - 34) / 1.6) ** 2) * (0.35 + 0.65 * ruido(H, W, 40, 2)) + 0.35 * np.exp(-((r - 31.5) / 1.0) ** 2)
    color *= (1 - 0.17 * np.clip(aro, 0, 1)[..., None] * np.array([0.55, 0.85, 1.25]))
    a = np.dstack([np.zeros((H, W, 3), np.float32), np.clip(np.roll(np.roll(suave(m, 11), 13, 0), 6, 1) * 0.55 + np.roll(suave(m, 3), 4, 0) * 0.25, 0, 1)])
    encima(a, np.dstack([np.clip(color, 0, 1), m]).astype(np.float32))
    lado = 150
    for cx, cy, g in ((MARGEN + 20, MARGEN + 18, 41), (W - MARGEN - 18, MARGEN + 20, -46), (MARGEN + 18, H - MARGEN - 20, -39), (W - MARGEN - 20, H - MARGEN - 16, 47)):
        t = girar(cinta(136, 44), g, lado)
        x0, y0 = int(cx - lado / 2), int(cy - lado / 2)
        s = np.dstack([np.zeros((lado, lado, 3), np.float32), np.roll(suave(t[..., 3], 2.2), 3, 0) * 0.45])
        for capa in (s, t):
            cy0, cx0 = max(0, -y0), max(0, -x0)
            encima(a, capa[cy0:, cx0:], x0 + cx0, y0 + cy0)
    guardar(a, "papel", grande=True)


def boca():
    """El escenario en miniatura: marco negro con filete de latón, cortinas y guardamalleta."""
    w, h = BOCA[0] * E, BOCA[1] * E
    b = 14 * E
    fuera, hueco = caja(h, w, 0, 0, w, h, 8 * E), caja(h, w, b, b, w - 2 * b, h - 2 * b, 3 * E)
    laca = 0.10 + 0.05 * ruido(h, w, (3, 120), 2) + 0.55 * np.clip(canto(fuera, 5 * E), -0.1, 1) * 0.4 + grano(h, w, 0.006)
    d = cv2.distanceTransform((hueco < 0.5).astype(np.uint8), cv2.DIST_L2, 5) / E
    laton = np.exp(-((d - 3.2) / 1.1) ** 2) * (hueco < 0.5)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    brillo = 0.55 + 0.45 * np.cos((x / w * 1.3 + y / h * 0.9) * 6.28 - 0.6)
    color = laca[..., None] * np.array([1.0, 0.93, 1.25]) * (1 - laton[..., None]) + (0.45 + 0.60 * brillo)[..., None] * tinta("#D9AE55") * laton[..., None]
    a = np.dstack([np.clip(color, 0, 1), fuera * (1 - hueco)]).astype(np.float32)

    # Las cortinas, recogidas a los lados: cada pliegue es una columna de luz.
    alto, ancho = h - 2 * b, w - 2 * b
    yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    for lado in (0, 1):
        u = xx if lado == 0 else ancho - 1 - xx
        # Se angosta hacia la cinta que la recoge, a dos tercios de la altura, y abajo se abre otra vez.
        t = yy / alto
        orilla = (66 - 34 * np.sin(np.clip(t / 0.70, 0, 1) * math.pi / 2) ** 2 + 17 * escalon(0.70, 1.0, t)) * E
        fase = u / np.maximum(orilla, 1) * 5.2 * 2 * math.pi
        pliegue = 0.5 + 0.5 * np.cos(fase + 0.5 * np.sin(t * 5))
        luz = 0.16 + 0.62 * pliegue ** 1.6 + 0.10 * (ruido(alto, ancho, (30, 3), 2) - 0.5)
        luz *= (1.05 - 0.35 * t) * (0.55 + 0.45 * escalon(0, 26 * E, orilla - u + 18 * E))
        m = np.clip((orilla - u) / 1.5, 0, 1)
        tela = np.clip(luz, 0, 1.2)[..., None] * (tinta("#A3195B") if lado == 0 else tinta("#98175A"))
        cordon = np.exp(-((t - 0.70) / 0.012) ** 2) * m
        tela = tela * (1 - cordon[..., None]) + (0.55 + 0.45 * pliegue)[..., None] * tinta("#F0C870") * cordon[..., None]
        s = np.dstack([np.zeros((alto, ancho, 3), np.float32), np.roll(suave(m, 7), 8 if lado == 0 else -8, 1) * 0.6])
        encima(a, s, b, b)
        encima(a, np.dstack([tela, m]).astype(np.float32), b, b)
    # La guardamalleta: ondas con fleco dorado.
    ondas = 7
    fase = xx / ancho * ondas * math.pi
    caida = (25 + 15 * np.abs(np.sin(fase))) * E
    m = np.clip((caida - yy) / 1.5, 0, 1)
    arruga = 0.5 + 0.5 * np.cos(fase * 2 + math.pi) * 0.7 + 0.18 * np.sin(yy / E * 0.55 + 2.2 * np.abs(np.sin(fase)))
    tela = np.clip(0.20 + 0.52 * arruga + 0.08 * (ruido(alto, ancho, (4, 20), 2) - 0.5) - 0.10 * yy / caida, 0, 1.1)[..., None] * tinta("#AF1C62")
    fleco = escalon(6.5 * E, 5.8 * E, caida - yy) * m
    hilos = 0.50 + 0.50 * (0.5 + 0.5 * np.sin(xx * 1.25)) * (0.7 + 0.3 * ruido(alto, ancho, (30, 2), 1))
    tela = tela * (1 - fleco[..., None]) + hilos[..., None] * tinta("#F2CC7A") * fleco[..., None]
    encima(a, np.dstack([np.zeros((alto, ancho, 3), np.float32), np.roll(suave(m, 8), 12, 0) * 0.62]), b, b)
    encima(a, np.dstack([tela, m]).astype(np.float32), b, b)
    grande = np.zeros((h + 2 * MARGEN, w + 2 * MARGEN, 4), np.float32)
    llena = np.pad(fuera, MARGEN)
    grande[..., 3] = np.clip(np.roll(np.roll(suave(llena, 12), 14, 0), 7, 1) * 0.65, 0, 1) * (1 - np.pad(hueco, MARGEN))
    encima(grande, a, MARGEN, MARGEN)
    guardar(grande, "boca", grande=True)


def letrero():
    """La caja de luz: apagada se adivina el acrílico rojo; encendida ilumina lo que tiene cerca."""
    w, h = 248 * E, 76 * E
    W, H = w + 2 * MARGEN, h + 2 * MARGEN
    marco = f"""<rect x="{MARGEN + 5}" y="{MARGEN + 10}" width="{w}" height="{h}" rx="16" fill="#04030C" opacity=".7" filter="url(#b5)"/>
      <rect x="{MARGEN}" y="{MARGEN}" width="{w}" height="{h}" rx="16" fill="url(#lamina)"/><rect x="{MARGEN + 1}" y="{MARGEN + 1}" width="{w - 2}" height="{h - 2}" rx="15" fill="none" stroke="#fff" stroke-opacity=".28" stroke-width="2"/>
      <rect x="{MARGEN + 16}" y="{MARGEN + 16}" width="{w - 32}" height="{h - 32}" rx="8" fill="#05030A"/>"""
    defs = CROMO + '<linearGradient id="lamina" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4A4560"/><stop offset=".12" stop-color="#262236"/><stop offset=".85" stop-color="#15121F"/><stop offset="1" stop-color="#08060E"/></linearGradient>'
    for nombre, prendido in (("letrero", 0), ("letrero-luz", 1)):
        a = svg(W, H, marco, defs)
        ruidoso = 0.10 + 0.05 * ruido(H, W, 5, 2)
        zona = caja(H, W, MARGEN + 18, MARGEN + 18, w - 36, h - 36, 7)
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        tubo = np.exp(-((y - H / 2) / (h * 0.30)) ** 2)
        if prendido:
            luz = 0.52 + 0.62 * tubo + 0.10 * np.cos((x - W / 2) / w * 6)
            color = np.clip(luz[..., None] * np.array([1.0, 0.115, 0.150]) + (tubo ** 3)[..., None] * np.array([0.10, 0.10, 0.08]), 0, 1)
        else:
            color = (0.20 + 0.10 * (1 - y / H) + ruidoso * 0.4)[..., None] * np.array([0.95, 0.10, 0.16])
        encima(a, np.dstack([color, zona]).astype(np.float32))
        vidrio = svg(W, H, f'<path d="M{MARGEN + 20} {MARGEN + 20} H{MARGEN + w - 20} L{MARGEN + w - 74} {MARGEN + 62} H{MARGEN + 20} Z" fill="#fff" opacity="{.10 if prendido else .13}"/>' + tornillo(MARGEN + 9, MARGEN + h / 2, 30) + tornillo(MARGEN + w - 9, MARGEN + h / 2, 75), CROMO)
        encima(a, vidrio)
        if prendido:                     # el resplandor alrededor
            halo = suave(caja(H, W, MARGEN, MARGEN, w, h, 16), 15) * 0.85
            a2 = np.dstack([np.broadcast_to(np.array([1.0, 0.16, 0.20], np.float32), (H, W, 3)), halo * (1 - a[..., 3])])
            a = np.where(a[..., 3:] > 0.6, a, np.dstack([a2[..., :3], np.clip(a2[..., 3] + a[..., 3] * 0.4, 0, 1)]))
        guardar(a, nombre)


def gobos():
    """Los discos de acero que se meten en la lámpara para dar forma a la luz. Uno por visual."""
    lado = 84 * E
    c = lado / 2
    r, ang = polar(lado)
    vuelta = np.interp(r.ravel(), np.linspace(0, 1.5, 600), azar.random(600)).reshape(r.shape)
    abanico = 0.55 + 0.30 * np.cos(2 * (ang + 2.2)) ** 3 + 0.12 * (vuelta - 0.5) + grano(lado, lado, 0.012)
    galaxia = "".join(f'<circle cx="{c + 5.2 * t * math.cos(g + 1.05 * t):.1f}" cy="{c + 5.2 * t * math.sin(g + 1.05 * t):.1f}" r="{5.6 - 0.44 * t:.2f}"/>' for g in (0.4, 0.4 + math.pi) for t in np.linspace(1.0, 10.2, 21)) + f'<circle cx="{c}" cy="{c}" r="7"/>'
    luces = "".join(f'<path d="M{c + dx - 2.4} {c - 44} h4.800 L{c + dx * .15 + ab + 9} {c + 42} H{c + dx * .15 + ab - 9} Z"/>' for dx, ab in ((-34, 30), (-12, -34), (12, 34), (34, -30)))
    surcos = "".join(f'<circle cx="{c}" cy="{c}" r="{q}" fill="none" stroke="#fff" stroke-width="{g}" stroke-dasharray="{2 * math.pi * q / 3 - 9:.1f} 9" transform="rotate({40 * k} {c} {c})"/>' for k, (q, g) in enumerate(((13, 5), (24, 4.4), (34, 3.8), (43.5, 3.2)))) + f'<circle cx="{c}" cy="{c}" r="5"/>'
    for nombre, dibujo in (("galaxia", galaxia), ("luces", luces), ("surcos", surcos)):
        corte = svg(lado, lado, f'<g fill="#fff">{dibujo}</g>')[..., 3] * (1 - escalon(0.62, 0.64, r))
        disco = 1 - escalon(0.775, 0.785, r)
        color = np.clip(abanico + 0.45 * canto(disco * (1 - corte), 4) + 0.10 * np.exp(-((r - 0.70) / 0.012) ** 2) - 0.25 * np.exp(-((r - 0.725) / 0.010) ** 2), 0, 1.1)[..., None] * tinta("#C6C0D8")
        a = sombra(disco.astype(np.float32), 5, 9, 6, 0.65)
        encima(a, np.dstack([np.full((lado, lado, 3), 0.02, np.float32), disco * corte]))
        encima(a, np.dstack([np.clip(color, 0, 1), disco * (1 - corte)]).astype(np.float32))
        encima(a, svg(lado, lado, "".join(tornillo(c + 58 * math.cos(g), c + 58 * math.sin(g), 40 * k) for k, g in enumerate((0.5, 2.6, 4.7))), CROMO))
        guardar(a, f"gobo-{nombre}")
        luz = np.clip(corte + suave(corte, 5) * 0.75 + suave(corte, 14) * 0.6, 0, 1) * (1 - escalon(0.80, 1.0, r))
        centro = corte[..., None] * np.array([1.0, 0.99, 1.0]) + (1 - corte[..., None]) * tinta("#9B7BFF")
        guardar(np.dstack([centro, luz]).astype(np.float32), f"gobo-{nombre}-luz")


def monitor():
    w, h = 116 * E, 92 * E
    a = svg(w, h, f"""<ellipse cx="{w / 2 + 3}" cy="{h - 12}" rx="54" ry="8" fill="#04030C" opacity=".6" filter="url(#b5)"/>
      <path d="M{w / 2 - 12} {h - 44} H{w / 2 + 12} L{w / 2 + 18} {h - 18} H{w / 2 - 18} Z" fill="url(#pie)"/><rect x="{w / 2 - 42}" y="{h - 22}" width="84" height="9" rx="4.500" fill="url(#pie)"/><rect x="{w / 2 - 42}" y="{h - 22}" width="84" height="2" rx="1" fill="#fff" opacity=".35"/>
      <rect x="15" y="13" width="{w - 24}" height="{h - 50}" rx="9" fill="#04030C" opacity=".6" filter="url(#b5)"/><rect x="10" y="6" width="{w - 20}" height="{h - 48}" rx="9" fill="url(#cara)"/><rect x="11" y="7" width="{w - 22}" height="{h - 50}" rx="8" fill="none" stroke="#fff" stroke-opacity=".30" stroke-width="1.500"/>
      <rect x="20" y="16" width="{w - 40}" height="{h - 70}" rx="3" fill="#05030B"/>""",
            CROMO + '<linearGradient id="cara" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#565070"/><stop offset=".1" stop-color="#2B2640"/><stop offset="1" stop-color="#110E1B"/></linearGradient><linearGradient id="pie" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1A1626"/><stop offset=".45" stop-color="#6A6485"/><stop offset="1" stop-color="#14111E"/></linearGradient>')
    guardar(a, "monitor")


def boton():
    """El botón de salir a escena: ancho, de acrílico, con su bisel de metal. Apagado y encendido."""
    w, h = 300 * E, 56 * E
    W, H = w + 2 * MARGEN, h + 2 * MARGEN
    defs = CROMO + '<linearGradient id="bisel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F6F3FF"/><stop offset=".2" stop-color="#9992B4"/><stop offset=".75" stop-color="#4C4668"/><stop offset="1" stop-color="#8F88AE"/></linearGradient>'
    base = f"""<rect x="{MARGEN + 4}" y="{MARGEN + 10}" width="{w}" height="{h}" rx="30" fill="#04030C" opacity=".7" filter="url(#b5)"/><rect x="{MARGEN}" y="{MARGEN}" width="{w}" height="{h}" rx="30" fill="url(#bisel)"/>
      <rect x="{MARGEN + 9}" y="{MARGEN + 9}" width="{w - 18}" height="{h - 18}" rx="22" fill="#07050D"/>"""
    for nombre, prendido in (("boton", 0), ("boton-luz", 1)):
        a = svg(W, H, base, defs)
        zona = caja(H, W, MARGEN + 13, MARGEN + 13, w - 26, h - 26, 18)
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        t = (y - MARGEN) / h
        filo = np.clip(canto(zona, 14), -1, 1)
        if prendido:
            luz = 0.55 + 0.50 * np.exp(-(((x - W / 2) / (w * 0.36)) ** 2 + ((y - H / 2) / (h * 0.36)) ** 2)) + 0.16 * filo
            color = luz[..., None] * np.array([1.05, 0.16, 0.24]) + 0.10 * np.exp(-((t - 0.22) / 0.06) ** 2)[..., None]
        else:
            luz = 0.44 - 0.17 * t + 0.20 * filo + 0.025 * (ruido(H, W, 30, 2) - 0.5)
            color = luz[..., None] * np.array([0.60, 0.40, 1.12]) + (0.13 * np.exp(-((t - 0.22) / 0.055) ** 2) * (np.abs(x - W / 2) < w * 0.45))[..., None]
        encima(a, np.dstack([np.clip(color, 0, 1), zona]).astype(np.float32))
        if prendido:
            halo = suave(caja(H, W, MARGEN, MARGEN, w, h, 30), 13) * 0.75
            a = np.where(a[..., 3:] > 0.6, a, np.dstack([np.broadcast_to(np.array([1.0, 0.20, 0.28], np.float32), (H, W, 3)), np.clip(halo + a[..., 3] * 0.4, 0, 1)]))
        guardar(a, nombre)


def nombre():
    """Un pedazo de cinta blanca, donde se escribe quién toca."""
    a = np.zeros((52 * E, 260 * E, 4), np.float32)
    t = cinta(246 * E, 36 * E, "#ECE7DA", 0.42)
    s = np.dstack([np.zeros((*t.shape[:2], 3), np.float32), t[..., 3]])
    encima(a, s * np.array([1, 1, 1, 0.0], np.float32))
    llena = np.zeros(a.shape[:2], np.float32)
    llena[14:14 + t.shape[0], 14:14 + t.shape[1]] = t[..., 3]
    a = np.dstack([np.zeros((*a.shape[:2], 3), np.float32), np.clip(np.roll(suave(llena, 4), 6, 0) * 0.5, 0, 1)])
    encima(a, t, 14, 14)
    guardar(a, "cinta")


if __name__ == "__main__":
    todas = {f.__name__: f for f in (estuche, papel, boca, letrero, gobos, monitor, boton, nombre)}
    for cual in sys.argv[1:] or todas:
        todas[cual]()
