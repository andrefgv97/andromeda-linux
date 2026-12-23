"""Lo que cubre a Sudo, como función del lugar en su cuerpo (posición de fábrica):
de qué color es la pluma, cuánto mide, hacia dónde se peina y dónde brilla una estrella.
Lo usan las plumas de los retratos y la textura de la página, así los dos se ven iguales."""
import os

import numpy as np
from scipy.spatial import cKDTree

from forma import CACHE, MEDALLA, OJO_R, OJO, abertura, cuello, lado, marco_ojo, rumbo_ojo
from taller import ORIGINAL, normal, srgb, suave01


# --- Ruido suave en 3D ---------------------------------------------------------------

def _azar(i, j, k, semilla):
    h = (i.astype(np.uint32) * 374761393 + j.astype(np.uint32) * 668265263 + k.astype(np.uint32) * 2147483647 + np.uint32(semilla * 144665 + 7))
    h = (h ^ (h >> 13)) * np.uint32(1274126177)
    return ((h ^ (h >> 16)) & 0xFFFF).astype(np.float32) / 65535


def ruido(p, escala, semilla=0):
    q = np.asarray(p, np.float32) * escala + 1000; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
                r = r + w * _azar(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c, semilla)
    return r


def nube(p, escala, semilla=0, capas=4):
    r, a, s = 0, .5, 0
    for k in range(capas):
        r = r + a * ruido(p, escala * 2 ** k, semilla + k); s += a; a *= .5
    return r / s


# --- Dónde es blanco: sale de la textura del modelo original ------------------------------

def _muestras_originales():
    """Puntos de la piel original con 1 donde es blanca y -1 donde es azul (sin collar ni puños)."""
    f = CACHE + "/blanco.npz"
    if os.path.exists(f):
        d = np.load(f); return d["p"], d["e"]
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    img = np.asarray(Image.open(ORIGINAL.replace(".obj", "_basecolor.jpg")).resize((4096, 4096), Image.LANCZOS)).astype(np.float32) / 255
    vs, vt, cv, ct = [], [], [], []
    for l in open(ORIGINAL):
        if l.startswith("v "):
            vs.append([float(x) for x in l.split()[1:4]])
        elif l.startswith("vt "):
            vt.append([float(x) for x in l.split()[1:3]])
        elif l.startswith("f "):
            q = [x.split("/") for x in l.split()[1:]]
            for k in range(1, len(q) - 1):
                cv.append([int(q[0][0]) - 1, int(q[k][0]) - 1, int(q[k + 1][0]) - 1]); ct.append([int(q[0][1]) - 1, int(q[k][1]) - 1, int(q[k + 1][1]) - 1])
    vs, vt, cv, ct = map(np.array, (vs, vt, cv, ct)); vs = np.stack([vs[:, 0], -vs[:, 2], vs[:, 1]], 1)  # OBJ: Y arriba → Z arriba
    a, b, c = (vs[cv[:, k]] for k in range(3)); ar = np.linalg.norm(np.cross(b - a, c - a), axis=1); rng = np.random.default_rng(3); n = 500000
    t = rng.choice(len(cv), n, p=ar / ar.sum()); r, s = np.sqrt(rng.random(n)), rng.random(n); w = np.stack([1 - r, r * (1 - s), r * s], 1)
    p = (vs[cv[t]] * w[..., None]).sum(1); u = (vt[ct[t]] * w[..., None]).sum(1)
    col = img[np.clip(((1 - u[:, 1]) * 4096).astype(int), 0, 4095), np.clip((u[:, 0] * 4096).astype(int), 0, 4095)]
    luz = col @ [.3, .59, .11]; blanco = (luz > .62) & (col[:, 2] > .6); azul = (col[:, 2] > col[:, 0] * 1.5) & (luz < .32) & (col[:, 2] > .2)
    ang = np.arctan2(p[:, 0], -p[:, 1]); estrella = azul * 0
    fuera = (abs(p[:, 2] - cuello(ang)) < .034) & (np.hypot(p[:, 0], p[:, 1]) < .225)      # correa
    fuera |= (abs(abs(p[:, 0]) - .325) < .042)                                               # puños
    fuera |= np.linalg.norm(p - [0, -.19, .478], axis=1) < .062                              # medallón
    fuera |= (p[:, 1] < -.15) & ((p[:, 0] / .076) ** 2 + ((p[:, 2] - .642) / .062) ** 2 < 1)  # pico
    fuera |= p[:, 2] < .10
    for s_ in (1, -1):
        an, bb, rr = rumbo_ojo(p, s_); fuera |= (rr < 1.35) & (an < abertura(bb) + np.radians(9))
    ok = (blanco | azul) & ~fuera
    p, e = p[ok].astype(np.float32), np.where(blanco[ok], 1., -1.).astype(np.float32)
    # Las estrellas del original son puntos claros sueltos entre lo azul: no cuentan como blanco.
    q = p.copy(); q[:, 0] = -abs(q[:, 0]); _, i = cKDTree(q).query(q, k=40, workers=-1); m = e[i].mean(1)
    e = np.where(m > .1, 1., np.where(m < -.1, -1., e)).astype(np.float32); p = q
    os.makedirs(CACHE, exist_ok=True); np.savez_compressed(f, p=p, e=e); return p, e


class Campos:
    def __init__(self, piel):
        """piel: (vértices, normales) del cuerpo, para poner las estrellas sobre él."""
        p, e = _muestras_originales(); self.t, self.e = cKDTree(p), e
        self._estrellas(*piel)

    # Mancha blanca: 1 adentro, 0 afuera, con la orilla suave.
    def _campo(self, p):
        q = np.asarray(p, np.float32).copy(); q[:, 0] = -abs(q[:, 0])
        d, i = self.t.query(q, k=90, workers=-1); w = np.exp(-(d / np.maximum(d[:, -1:], .010)) ** 2 * 2.5)
        return (self.e[i] * w).sum(1) / w.sum(1)

    def blanco(self, p, orilla=.30):
        return suave01(-orilla, orilla, self._campo(p))

    # ---- Color de la pluma ----
    def color(self, p, n, tinte_cresta=None):
        p = np.asarray(p, np.float32); x, y, z = p.T; b = self.blanco(p)[:, None]
        for s in (1, -1):  # junto al ojo todo es blanco
            a, bb, r = rumbo_ojo(p, s); b = np.maximum(b, (suave01(15, 7, np.degrees(a - abertura(bb))) * (r < 1.45) * (r > .3))[:, None])
        hondo, medio, alto = srgb("#130f4a"), srgb("#231c88"), srgb("#3d36bd")
        k = suave01(.12, .95, z)[:, None]; azul = (hondo * (1 - k) + medio * k); k = suave01(.62, .95, z)[:, None] * .55; azul = azul * (1 - k) + alto * k
        nb = nube(p + [3, 1, 2], 5.5, 1); nv = nube(p + [9, 4, 7], 8, 5)
        # La vía láctea: una franja que baja en diagonal por los costados y la espalda.
        franja = np.exp(-(((z - .36) * .86 - x * .50 * np.sign(y + .02) + (nb - .5) * .22) / .125) ** 2) * suave01(-.12, .06, y)
        azul = azul + (srgb("#7a3fe0") * .42 * (franja * suave01(.40, .72, nb))[:, None]) + (srgb("#1fb6d8") * .30 * (franja * suave01(.52, .80, nv))[:, None])
        azul = azul + srgb("#5b2fc4") * .10 * suave01(.5, .8, nv)[:, None]
        g, gc = self.galaxia(p, n); azul = azul * (1 - .75 * np.minimum(g, 1))[:, None] + gc
        # Lo blanco: marfil en la cara, lavanda hacia abajo.
        cara = suave01(.50, .58, z)[:, None]; k = suave01(.10, .46, z)[:, None]
        panza = srgb("#a99be6") * (1 - k) + srgb("#e6dffc") * k; k = suave01(.56, .70, z)[:, None]; rostro = srgb("#e3dcfb") * (1 - k) + srgb("#fbf8ff") * k
        claro = panza * (1 - cara) + rostro * cara
        for s in (1, -1):  # el rubor
            d = np.linalg.norm((p - lado([.150, -.150, .612], s)) / [.034, .060, .026], axis=1)
            q = (.62 * np.exp(-d ** 2 * 1.1))[:, None]; claro = claro * (1 - q) + srgb("#ff8fa6") * q
        c = azul * (1 - b) + claro * b
        # Debajo de las aletas, lavanda (como en tu modelo).
        cr = suave01(.885, .905, z)[:, None]
        if tinte_cresta is not None:
            q = np.clip((z - .885) / .07, 0, 1)[:, None]; c = c * (1 - cr) + (srgb(tinte_cresta[0]) * (1 - q) + srgb(tinte_cresta[1]) * q) * cr
        return np.clip(c, 0, 1)

    def galaxia(self, p, n):
        """La galaxia de Andrómeda en la espalda: brillo y color que suma."""
        x, y, z = np.asarray(p).T; a, b = x - .0, z - .335; t = np.radians(-27); u, v = a * np.cos(t) + b * np.sin(t), -a * np.sin(t) + b * np.cos(t)
        v = v / .46; r = np.hypot(u, v) / .150; th = np.arctan2(v, u); at = suave01(.08, .17, y) * suave01(.15, .5, np.asarray(n)[:, 1])
        br = .5 + .5 * np.cos(2 * th - 6.2 * np.log(r + .16) + .6); gr = nube(p, 34, 11, 3)
        disco = np.exp(-(r ** 2) * 1.05) * (.30 + .85 * br ** 1.6) * (.55 + .9 * gr); nuc = np.exp(-(r / .20) ** 2)
        g = np.clip(disco + nuc, 0, 1.4) * at
        c = srgb("#ffe9f2") * (nuc * 1.0)[:, None] + (srgb("#9b63ff") * (np.exp(-(r / .75) ** 2))[:, None] + srgb("#27c4ee") * (1 - np.exp(-(r / .75) ** 2))[:, None]) * (disco * .95)[:, None]
        return g, c * at[:, None]

    # ---- Estrellas ----
    def _estrellas(self, v, n):
        rng = np.random.default_rng(29); az = self.blanco(v) < .04
        x, y, z = v.T; libre = az & (z > .13) & (z < .87) & (abs(x) < .46)
        ang = np.arctan2(x, -y); libre &= ~((abs(z - cuello(ang)) < .035) & (np.hypot(x, y) < .23)) & (abs(abs(x) - .325) > .035)
        for s in (1, -1):
            a, bb, r = rumbo_ojo(v, s); libre &= ~((r < 1.5) & (np.degrees(a - abertura(bb)) < 14))
        i = np.where(libre)[0]; i = rng.permutation(i); q = v[i]
        def separa(cand, d, m, otros=()):
            sel = []
            for c in cand:
                if all(np.linalg.norm(q[c] - q[o]) > d for o in sel) and all(np.linalg.norm(q[c] - o) > d for o in otros):
                    sel.append(c)
                if len(sel) >= m:
                    break
            return sel
        # La grande de la frente es la firma de Sudo: en el mismo lugar que en tu modelo.
        d = (v[:, 0] - .050) ** 2 + (v[:, 2] - .826) ** 2 + np.where(v[:, 1] > 0, 9, 0); f = d.argmin()
        grandes = separa(range(len(q)), .080, 30, [v[f]]); r = rng.uniform(.0085, .0135, len(grandes))
        P = np.concatenate([[v[f]], q[grandes]]); N = np.concatenate([[n[f]], n[i][grandes]]); R = np.r_[.0225, r]
        ex = separa(range(len(q) - 1, -1, -1), .0125, 1400); self.puntos = q[ex]; self.brillo = rng.uniform(.35, 1, len(ex)) ** 1.8; self.talla = .0011 + .0012 * rng.random(len(ex)) ** 3
        arr = normal(np.array([0, 0, 1.]) - N * N[:, 2:3]); g = np.r_[0, rng.uniform(-.25, .25, len(grandes))]; la = np.cross(arr, N)
        self.gr = dict(p=P, n=N, r=R, u=la * np.cos(g)[:, None] + arr * np.sin(g)[:, None], v=arr * np.cos(g)[:, None] - la * np.sin(g)[:, None])
        self.tp, self.tg = cKDTree(self.puntos), cKDTree(P)

    def polvo(self, p):
        """El polvo de estrellas: puntitos sueltos (la punta de unas pocas plumas)."""
        d, i = self.tp.query(np.asarray(p, np.float32), k=1, workers=-1); return self.brillo[i] * np.exp(-(d / self.talla[i]) ** 2)

    def estrellas(self, p):
        """Las estrellas de cuatro puntas: 0 es noche, 1 es estrella."""
        p = np.asarray(p, np.float32); s = np.zeros(len(p)); G = self.gr; d, i = self.tg.query(p, k=2, workers=-1)
        for k in range(2):
            j = i[:, k]; w = p - G["p"][j]; a, b = abs((w * G["u"][j]).sum(1)) / G["r"][j], abs((w * G["v"][j]).sum(1)) / G["r"][j]
            astro = 1 - (np.sqrt(np.minimum(a, 4)) + np.sqrt(np.minimum(b, 4))); cerca = abs((w * G["n"][j]).sum(1)) < .03
            s = np.maximum(s, np.where(cerca, np.clip(suave01(-.07, .10, astro) + .45 * np.exp(-(np.hypot(a, b) / .30) ** 2), 0, 1), 0))
        return s

    # ---- Largo y peinado ----
    def largo(self, p):
        x, y, z = np.asarray(p, np.float32).T; l = np.full(len(x), .0150)
        l = l * (1 - .20 * suave01(.52, .62, z)); b = self.blanco(p); l = l * (1 - .22 * b * suave01(.55, .60, z))
        al = suave01(.205, .275, abs(x)) * (z > .4); l = l * (1 - al * .52) * (1 - .45 * al * suave01(.36, .49, abs(x)))
        l = np.where(z > .895, np.maximum(l, .0135), l)
        ang = np.arctan2(x, -y); d = z - cuello(ang); en = (np.hypot(x, y) < .235) & (abs(x) < .21); l = l * np.where(en, .14 + .86 * np.where(d > 0, suave01(.017, .058, d), suave01(.014, .036, -d)), 1)
        l = l * (.22 + .78 * suave01(.016, .034, abs(abs(x) - .3225) + 9 * (z < .4)))                # puños
        l = l * (.20 + .80 * suave01(.036, .062, np.linalg.norm(p - MEDALLA, axis=1)))               # medallón
        q = np.hypot(x / .066, (z - .645) / .056) + 9 * (y > -.12); l = l * (.12 + .88 * suave01(.86, 1.55, q))  # pico
        for s in (1, -1):
            a, bb, r = rumbo_ojo(p, s); w = np.degrees(a - abertura(bb)); m = (r < 1.6) & (w < 22); l = l * np.where(m, .13 + .87 * suave01(1, 20, w), 1)
            l = np.where((r < 1.25) & (w < 1.8), 0, l)
        l = np.where((q < .80), 0, l)                                                                  # debajo del pico
        return l

    def peina(self, p, n):
        """Dirección en la piel hacia la que se acuesta la pluma."""
        p = np.asarray(p, float); x, y, z = p.T; g = np.stack([.18 * x, .10 * y, np.full(len(x), -1.)], 1)
        cara = np.array([0, -.250, .655]); r = p - cara; r = r / np.linalg.norm(r, axis=1, keepdims=True); k = suave01(.545, .63, z)[:, None]; g = g * (1 - k) + (r + [0, .12, -.10]) * k
        al = (suave01(.185, .24, abs(x)) * (z > .40) * (z < .60))[:, None]; g = g * (1 - al) + np.stack([np.sign(x), .10 + 0 * x, -.22 + 0 * x], 1) * al
        cr = (z > .892)[:, None]; g = np.where(cr, np.stack([.9 * x, (y + .05) * .8, np.full(len(x), .12)], 1), g)
        co = suave01(.225, .26, y)[:, None] * (z < .2)[:, None]; g = g * (1 - co) + np.array([0, .9, -.35]) * co
        for s in (1, -1):  # alrededor del ojo, como rayos de sol
            a, bb, q = rumbo_ojo(p, s); w = np.degrees(a - abertura(bb)); m = (np.exp(-np.maximum(w, 0) / 11) * (q < 1.6) * (w < 40) * .85)[:, None]
            d = p - (lado(OJO, s) + marco_ojo(s)[1] * OJO_R); d = d / np.linalg.norm(d, axis=1, keepdims=True); g = g * (1 - m) + d * m * 1.3
        g = g - n * (g * n).sum(1, keepdims=True); return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
