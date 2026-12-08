"""Genera las capas del fondo «Andromeda cósmico»: cielo, disco-galaxia, satélites
y estrellas que titilan. Todo con números (sin fotos ni recursos ajenos)."""
import numpy as np
from scipy import ndimage
from PIL import Image

import os
SAL = os.environ.get('SALIDA', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'salida')) + '/'
rng = np.random.default_rng(31)  # M31

def fbm(h, w, octavas=6, base=6, persist=0.55, semilla=0):
    r = np.random.default_rng(semilla)
    total = np.zeros((h, w), np.float32)
    amp, norm = 1.0, 0.0
    for o in range(octavas):
        fh, fw = max(2, int(base * 2**o * h / max(h, w))) + 2, max(2, int(base * 2**o * w / max(h, w))) + 2
        ruido = r.standard_normal((fh, fw)).astype(np.float32)
        capa = ndimage.zoom(ruido, (h / (fh - 1), w / (fw - 1)), order=3)[:h, :w]
        total += amp * capa
        norm += amp
        amp *= persist
    total /= norm
    total = (total - total.min()) / (total.max() - total.min())
    return total

def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def disco(N=2048, R=0.82):
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    cx = cy = (N - 1) / 2
    dx, dy = (x - cx) / (N / 2), (y - cy) / (N / 2)
    r = np.sqrt(dx * dx + dy * dy) / R          # 1 = borde del disco
    th = np.arctan2(dy, dx)
    rr = np.maximum(r, 1e-3)
    # brazos espirales logarítmicos (dos), inclinación ~14°
    b = 1 / np.tan(np.radians(14))
    fase = th - b * np.log(rr / 0.18)
    ruido = fbm(N, N, octavas=6, base=5, semilla=7)
    ruido2 = fbm(N, N, octavas=5, base=12, semilla=11)
    brazo = (0.5 + 0.5 * np.cos(2 * fase + 0.9 * (ruido - 0.5))) ** 3
    polvo = (0.5 + 0.5 * np.cos(2 * (fase + 0.55) + 1.2 * (ruido2 - 0.5))) ** 7
    bulbo = np.exp(-(r / 0.07) ** 0.85) * 0.8 + 0.45 * np.exp(-(r / 0.2) ** 2)
    disco_i = np.exp(-r / 0.46) * suave(1.04, 0.78, r)
    brazo_suave = ndimage.gaussian_filter(brazo, 6)
    intens = disco_i * (0.34 + 0.75 * brazo_suave + 0.55 * brazo * (0.5 + 0.9 * ruido)) * (1 - 0.5 * polvo * suave(0.12, 0.3, r))
    # surcos de vinilo: anillos finos y una etiqueta sutil
    surcos = 1 + 0.11 * np.sin(2 * np.pi * r * 150 + 2.0 * (ruido2 - 0.5)) * suave(0.16, 0.24, r) * suave(1.0, 0.9, r)
    etiqueta = 0.18 * np.exp(-((r - 0.155) / 0.006) ** 2)
    intens = intens * surcos + bulbo * 1.0 + etiqueta * suave(0.4, 0.0, r)
    # cúmulos y regiones rosas a lo largo de los brazos
    estrellas = np.zeros((N, N), np.float32)
    rosas = np.zeros((N, N), np.float32)
    k = 0
    while k < 1700:
        px, py = rng.integers(0, N, 2)
        if r[py, px] > 1.0 or r[py, px] < 0.12:
            continue
        if rng.random() > brazo[py, px] * 0.9 + 0.05:
            continue
        peso = 0.35 + disco_i[py, px] * 1.6
        if rng.random() < 0.18:
            rosas[py, px] += rng.uniform(0.6, 1.4) * peso
        else:
            estrellas[py, px] += rng.uniform(0.4, 1.4) * peso
        k += 1
    estrellas = ndimage.gaussian_filter(estrellas, 1.1) * 9
    rosas = ndimage.gaussian_filter(rosas, 2.6) * 26
    # color por radio: crema → rosa → violeta → azul cian
    crema = np.array([1.0, 0.97, 0.91]); rosa = np.array([0.98, 0.66, 0.84])
    violeta = np.array([0.62, 0.48, 1.0]); cian = np.array([0.42, 0.78, 1.0])
    t1 = suave(0.02, 0.2, r)[..., None]; t2 = suave(0.18, 0.5, r)[..., None]; t3 = suave(0.45, 0.95, r)[..., None]
    col = crema * (1 - t1) + rosa * t1
    col = col * (1 - t2) + violeta * t2
    col = col * (1 - t3) + cian * t3
    col = col * (0.85 + 0.3 * brazo[..., None])   # brazos un poco más blancos
    rgb = col * intens[..., None] + estrellas[..., None] * np.array([0.9, 0.95, 1.0]) + rosas[..., None] * np.array([1.0, 0.45, 0.72])
    rgb = rgb / (1 + 0.45 * rgb)   # comprime las luces: el núcleo conserva detalle
    # brillo suave alrededor (cabe en el margen del lienzo)
    lum = rgb.mean(axis=2)
    halo = ndimage.gaussian_filter(lum, 40) * 0.55
    rgb += halo[..., None] * np.array([0.62, 0.42, 0.95])
    a = np.clip(rgb.max(axis=2) * 1.6, 0, 1)
    color = np.where(a[..., None] > 1e-4, rgb / np.maximum(a[..., None], 1e-4), 0)
    color = np.clip(color, 0, 1)
    img = np.dstack([color, a])
    img = np.clip(img * 255 + rng.uniform(-0.5, 0.5, img.shape), 0, 255).astype(np.uint8)
    return Image.fromarray(img, 'RGBA')

def satelite(N, sigma_x, sigma_y, brillo, tinte):
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    c = (N - 1) / 2
    q = ((x - c) / (N * sigma_x)) ** 2 + ((y - c) / (N * sigma_y)) ** 2
    i = brillo * np.exp(-np.sqrt(q) * 3.2)
    a = np.clip(i, 0, 1)
    img = np.dstack([np.ones_like(a) * tinte[0], np.ones_like(a) * tinte[1], np.ones_like(a) * tinte[2], a])
    return Image.fromarray((img * 255).astype(np.uint8), 'RGBA')

def cielo(W=3840, H=2160, con_estrellas=True):
    base = np.zeros((H, W, 3), np.float32) + np.array([11, 11, 30], np.float32) / 255
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    def mancha(cx, cy, rx, ry):
        return np.exp(-(((x - cx * W) / (rx * W)) ** 2 + ((y - cy * H) / (ry * H)) ** 2))
    n1 = fbm(H // 4, W // 4, octavas=6, base=4, semilla=3); n1 = ndimage.zoom(n1, 4, order=1)
    n2 = fbm(H // 4, W // 4, octavas=6, base=7, semilla=5); n2 = ndimage.zoom(n2, 4, order=1)
    violeta = np.array([139, 92, 246]) / 255; rosa = np.array([244, 114, 182]) / 255
    cian = np.array([34, 211, 238]) / 255; indigo = np.array([70, 50, 170]) / 255
    nub_v = mancha(0.30, 0.24, 0.45, 0.45) * (n1 ** 1.25) * 0.55
    nub_i = mancha(0.15, 0.75, 0.35, 0.35) * (n2 ** 1.4) * 0.30
    nub_r = mancha(0.66, 0.56, 0.32, 0.30) * (n2 ** 1.6) * 0.42
    nub_c = mancha(0.88, 0.16, 0.24, 0.26) * (n1 ** 1.8) * 0.26
    rgb = base + nub_v[..., None] * violeta + nub_i[..., None] * indigo + nub_r[..., None] * rosa + nub_c[..., None] * cian
    # polvo oscuro que cruza la nebulosa
    polvo = ndimage.zoom(fbm(H // 8, W // 8, octavas=5, base=10, semilla=9), 8, order=1)
    rgb *= (1 - 0.35 * suave(0.55, 0.85, polvo))[..., None]
    if con_estrellas:
        capa = np.zeros((H, W), np.float32); capa_c = np.zeros((H, W, 3), np.float32)
        for _ in range(2600):
            px, py = rng.integers(0, W), rng.integers(0, H)
            v = rng.uniform(0.15, 1.0) ** 2.2
            tono = [np.array([1, 1, 1]), np.array([0.8, 0.95, 1.0]), np.array([1.0, 0.85, 0.95])][rng.integers(0, 3)]
            capa_c[py, px] += tono * v
        estrellas = ndimage.gaussian_filter(capa_c, (0.9, 0.9, 0)) * 7.5
        grandes = np.zeros((H, W, 3), np.float32)
        for _ in range(70):
            px, py = rng.integers(0, W), rng.integers(0, H)
            grandes[py, px] += np.array([1, 0.95, 1.0]) * rng.uniform(0.5, 1.0)
        brillo = ndimage.gaussian_filter(grandes, (1.4, 1.4, 0)) * 18 + ndimage.gaussian_filter(grandes, (7, 7, 0)) * 60
        rgb += estrellas + brillo
    return rgb

def a_imagen(rgb, ruido=1.3):
    out = np.clip(rgb * 255 + rng.normal(0, ruido, rgb.shape), 0, 255).astype(np.uint8)
    return Image.fromarray(out, 'RGB')

def tile_estrellas(N=1024, n=46, semilla=1):
    r = np.random.default_rng(semilla)
    c = np.zeros((N, N), np.float32)
    for _ in range(n):
        px, py = r.integers(0, N, 2)
        c[py, px] += r.uniform(0.5, 1.0)
    a = np.clip(ndimage.gaussian_filter(c, 1.0) * 10 + ndimage.gaussian_filter(c, 3.5) * 14, 0, 1)
    img = np.dstack([np.ones_like(a), np.ones_like(a) * 0.97, np.ones_like(a), a])
    return Image.fromarray((img * 255).astype(np.uint8), 'RGBA')

if __name__ == '__main__':
    os.makedirs(SAL, exist_ok=True)
    d = disco(); d.save(SAL + 'disco.png', optimize=True)
    satelite(256, 0.08, 0.07, 2.4, (1.0, 0.96, 0.9)).save(SAL + 'm32.png', optimize=True)
    satelite(384, 0.13, 0.08, 1.4, (0.95, 0.9, 1.0)).save(SAL + 'm110.png', optimize=True)
    tile_estrellas(semilla=1).save(SAL + 'estrellas-a.png', optimize=True)
    tile_estrellas(semilla=2).save(SAL + 'estrellas-b.png', optimize=True)
    os.makedirs(SAL, exist_ok=True)
    c = cielo()
    a_imagen(c).save(SAL + 'cielo.jpg', quality=90, subsampling=0, optimize=True)
    print('listo')
