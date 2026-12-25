"""Los instrumentos de cada tema, nota por nota, hechos con física de cuerdas, vidrio y metal.

Cada función recibe la nota (MIDI) y una fuerza de 0 a 1, y devuelve la nota completa, seca y en estéreo, con su
cola. El cuarto se le pone después (generar.py), para que todo un tema suene en el mismo lugar.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import numpy as np
from numba import njit

from materia import SR, TAU, azar, con_forma, corte, db, en_linea, filtra, lado, nota, pasa, pendiente, suave


def _t(segundos):
    return np.arange(int(segundos * SR)) / SR


def _llega(x, lufs=None):
    """Para que una nota se acabe sin tronar."""
    n = min(len(x) // 6, int(0.25 * SR))
    x[-n:] *= np.cos(np.linspace(0, np.pi / 2, n))[:, None] ** 2
    return x.astype(np.float32)


def _semilla(midi, cual):
    return int(midi) * 101 + sum(map(ord, cual))


def _caja(modos, dura=0.09, semilla=5):
    """Lo que la madera le hace al sonido: sus modos (Hz, segundos que dura, cuánto resuena contra lo directo) y un eco
    difuso cortísimo. Va con mesura: si la caja resuena de más, una nota truena y la de junto no canta."""
    t = _t(dura)
    rng = azar(semilla)
    y = np.zeros((len(t), 2))
    for f, d, v in modos:
        for c in range(2):
            y[:, c] += v * 2 / (d * SR) * np.sin(TAU * f * (1 + 0.004 * rng.standard_normal()) * t + 0.6 * c) * np.exp(-t / d)
    y[0] += 1.0
    y += 0.012 * rng.standard_normal(y.shape) * np.exp(-t / 0.012)[:, None]
    return y / np.sqrt((y ** 2).sum(0).mean())


def _tapa(modos, dura=0.3):
    """El golpecito que da la tapa por su cuenta cuando se suelta una cuerda, sea la nota que sea."""
    t = _t(dura)
    y = np.stack([sum(v * np.sin(TAU * f * t + 0.5 * c) * np.exp(-t / d) for f, d, v in modos) for c in (0, 1)], 1)
    y *= (1 - np.exp(-t / 0.0015))[:, None]
    return y / abs(y).max()


# ── Cuerdas golpeadas y pulsadas ────────────────────────────────────────────────────────────────

def piano(midi, fuerza=0.5, dura=9.0):
    """Un piano vertical con el fieltro puesto entre los martillos y las cuerdas."""
    f0, rng, t = nota(midi), azar(_semilla(midi, "piano")), _t(dura)
    B = 0.00022 * 2 ** ((midi - 60) / 10)                                # qué tan tiesa es la cuerda
    y = np.zeros((len(t), 2))
    sordo = 850 + 1500 * fuerza + 0.55 * f0                              # el fieltro se come lo agudo
    redondo = np.interp(midi, (40, 67), (1.15, 1.7))                     # del centro para arriba manda la nota, no sus armónicos
    for n in range(1, 40):
        f = n * f0 * np.sqrt(1 + B * n * n)
        if f > 9000:
            break
        a = abs(np.sin(n * np.pi / 7.6)) / n ** redondo * np.exp(-(f / sordo) ** 1.15)
        rapido = 7.0 * (f0 / 262) ** -0.45 / (1 + (f / 900) ** 1.05) + 0.12
        for cuerda in range(3 if midi > 48 else 2):
            g = f * 2 ** ((cuerda - 1) * rng.uniform(0.35, 0.95) / 1200)
            # Primero baja aprisa y luego se queda cantando: la cuerda vibra parada y después de lado
            e = 0.72 * np.exp(-t / (0.36 * rapido)) + 0.28 * np.exp(-t / (1.35 * rapido))
            s = a * np.sin(TAU * g * t + rng.random() * TAU) * e
            p = np.clip((midi - 64) / 60 + 0.24 * (cuerda - 1), -0.6, 0.6)
            y += lado(s, p, 1e-9)
    y *= (1 - np.exp(-t / (0.0042 - 0.0022 * fuerza)))[:, None]
    # El martillo y la tecla
    m = _t(0.16)
    toc = pasa(rng.standard_normal((len(m), 2)) * np.exp(-m / 0.018)[:, None], 90, 520) * 0.6 + 0.2 * np.sin(TAU * 118 * m)[:, None] * np.exp(-m / 0.02)[:, None]
    y = y / (abs(y).max() + 1e-9)
    y[: len(m)] += 0.05 * toc / abs(toc).max()
    caja = _caja([(92, 0.05, 0.35), (147, 0.045, 0.35), (208, 0.035, 0.3), (296, 0.03, 0.28), (412, 0.022, 0.22), (655, 0.016, 0.16), (980, 0.01, 0.12)])
    return _llega(en_linea(y, caja)[: len(t)] * (0.35 + 0.65 * fuerza))


@njit(cache=True)
def _cuerda(exc, demora, freno, brillo, n):
    """Karplus-Strong con retardo fino (interpolador de Lagrange de 3er orden) y un filtro de un polo en la vuelta."""
    largo = int(demora) + 8
    b = np.zeros(largo)
    y = np.empty(n)
    ent = int(np.floor(demora)) - 1
    d = demora - ent
    h0 = -(d - 1) * (d - 2) * (d - 3) / 6
    h1 = d * (d - 2) * (d - 3) / 2
    h2 = -d * (d - 1) * (d - 3) / 2
    h3 = d * (d - 1) * (d - 2) / 6
    w, z = 0, 0.0
    for i in range(n):
        x = h0 * b[(w - ent) % largo] + h1 * b[(w - ent - 1) % largo] + h2 * b[(w - ent - 2) % largo] + h3 * b[(w - ent - 3) % largo]
        z = (1 - brillo) * x + brillo * z
        v = freno * z + (exc[i] if i < len(exc) else 0.0)
        b[w] = v
        y[i] = v
        w = (w + 1) % largo
    return y


def pulsada(midi, fuerza, dura, t60, brillo, donde, uña, modos, cual, ancho=0.25, tapa=0.10):
    f0, rng = nota(midi), azar(_semilla(midi, cual))
    n = int(dura * SR)
    P = SR / f0
    # El dedo jala la cuerda: un triángulo suavizado, no un ruido
    m = int(P) + 1
    exc = np.zeros(m + 64)
    u = np.arange(m) / m
    tri = np.where(u < donde, u / donde, (1 - u) / (1 - donde))
    exc[:m] = np.diff(np.concatenate([[0], tri])) * 6 + uña * 0.10 * rng.standard_normal(m)
    exc = pasa(exc, None, 900 + 5200 * fuerza * uña + f0)

    def vibra(golpe, brillo, dura_mas, centesimas):
        f = f0 * 2 ** (centesimas / 1200)
        w0 = TAU * f / SR
        H = (1 - brillo) / (1 - brillo * np.exp(-1j * w0))
        demora = SR / f + np.angle(H) / w0                                # el filtro de la vuelta retrasa un poquito: se descuenta
        return _cuerda(golpe, demora, min(0.99995, 10 ** (-3 * demora / SR / (t60 * dura_mas)) / abs(H)), brillo, n)

    # Una cuerda vibra de lado y de frente: de frente, más callada, casi igual de afinada y por más tiempo
    a = vibra(exc, brillo, 1.0, 0.0)
    b = vibra(exc * 0.6, min(0.9, brillo * 1.12), 1.35, 0.7)
    y = lado(a, -ancho, 1e-9) + lado(b, ancho, 1e-9)
    y = pasa(y, 45, None)
    y = en_linea(y, _caja(modos, 0.12, 7))[:n]
    y /= abs(y).max() + 1e-9
    golpecito = _tapa(modos[:4])
    y[: len(golpecito)] += tapa * golpecito
    return _llega(y * (0.35 + 0.65 * fuerza))


CAJA_GUITARRA = [(99, 0.055, 1.0), (196, 0.05, 1.1), (232, 0.03, 0.7), (376, 0.03, 0.8), (548, 0.02, 0.7), (704, 0.016, 0.6), (1015, 0.011, 0.5), (1530, 0.007, 0.4)]
CAJA_ARPA = [(118, 0.05, 0.9), (205, 0.045, 0.9), (310, 0.035, 0.8), (462, 0.026, 0.7), (690, 0.02, 0.6), (1080, 0.012, 0.5), (1650, 0.008, 0.4)]


def guitarra(midi, fuerza=0.5, dura=6.5):
    """Guitarra de nylon, pulsada con la yema."""
    t60 = 6.2 * (nota(midi) / 165) ** -0.62
    return pulsada(midi, fuerza, dura, t60, 0.36, 0.23, 0.55, CAJA_GUITARRA, "guitarra", 0.25, 0.14)


def arpa(midi, fuerza=0.5, dura=7.5):
    """Arpa, pulsada a media cuerda: redonda y larga."""
    t60 = 8.5 * (nota(midi) / 220) ** -0.6
    return pulsada(midi, fuerza, dura, t60, 0.24, 0.42, 0.25, CAJA_ARPA, "arpa", 0.35)


def salterio(midi, fuerza=0.5, dura=7.0):
    """Salterio: dos cuerdas de metal por nota y un macillo de madera."""
    t60 = 6.5 * (nota(midi) / 260) ** -0.5
    a = pulsada(midi, fuerza, dura, t60, 0.13, 0.13, 0.6, CAJA_ARPA, "salterio-a", 0.5)
    b = pulsada(midi + 0.03, fuerza, dura, t60 * 0.92, 0.15, 0.14, 0.6, CAJA_ARPA, "salterio-b", -0.5)
    return _llega(filtra(a + 0.85 * b, lambda f: 1 / np.sqrt(1 + (f / 3600) ** 2)))


# ── Vidrio y metal ──────────────────────────────────────────────────────────────────────────────

def modal(midi, modos, dura, cual, ataque=0.0008, abre=0.4, golpe=0.0, trema=None):
    f0, rng, t = nota(midi), azar(_semilla(midi, cual)), _t(dura)
    y = np.zeros((len(t), 2))
    for r, v, d in modos:
        f = f0 * r
        if f > 15000:
            continue
        for lugar, cuanto in ((-1, 1.0), (1, 0.42)):                      # dos veces casi iguales: el modo late un poco
            g = f * 2 ** (lugar * rng.uniform(0.3, 1.1) / 1200)
            y += lado(cuanto * v * np.sin(TAU * g * t + rng.random() * TAU) * np.exp(-t / d), lugar * abre * rng.uniform(0.5, 1), 1e-9)
    y *= (1 - np.exp(-t / ataque))[:, None]
    if golpe:
        m = _t(0.03)
        y[: len(m)] += golpe * pasa(rng.standard_normal((len(m), 2)) * np.exp(-m / 0.004)[:, None], 500, 6000)
    if trema:
        y *= np.stack([1 - trema[1] * (0.5 + 0.5 * np.sin(TAU * trema[0] * t + f)) for f in (0, np.pi * 0.6)], 1)
    return y / (abs(y).max() + 1e-9)


def cajita(midi, fuerza=0.5, dura=5.0):
    """Cajita de música: un peine de acero sobre madera."""
    y = modal(midi, [(1, 1, 1.9 * (nota(midi) / 900) ** -0.5), (2.003, 0.05, 0.7), (6.27, 0.22, 0.16), (17.55, 0.08, 0.05), (3.1, 0.03, 0.35)], dura, "cajita", 0.0006, 0.45, 0.10)
    y = en_linea(y, _caja([(310, 0.02, 0.3), (720, 0.015, 0.25), (1430, 0.009, 0.2), (2600, 0.005, 0.12)], 0.05, 11))[: len(y)]
    return _llega(y / abs(y).max() * (0.4 + 0.6 * fuerza))


def celesta(midi, fuerza=0.5, dura=6.0):
    """Celesta: láminas de acero con su caja de madera y un macillo de fieltro."""
    y = modal(midi, [(1, 1, 2.4 * (nota(midi) / 700) ** -0.45), (2.0, 0.10, 1.1), (4.0, 0.16 * (0.4 + fuerza), 0.5), (10.1, 0.05 * fuerza, 0.12)], dura, "celesta", 0.0018, 0.35, 0.03)
    return _llega(y * (0.4 + 0.6 * fuerza))


def vibrafono(midi, fuerza=0.5, dura=8.0):
    """Vibráfono con baqueta blanda y el motor girando despacio."""
    y = modal(midi, [(1, 1, 3.6 * (nota(midi) / 440) ** -0.4), (4.0, 0.20 * (0.3 + fuerza), 0.9), (10.0, 0.05 * fuerza, 0.16)], dura, "vibrafono", 0.0026, 0.3, 0.02, (3.6, 0.42))
    return _llega(y * (0.4 + 0.6 * fuerza))


def campana(midi, fuerza=0.5, dura=11.0):
    """Una campana que no existe: parciales de cuenco con cola larguísima."""
    y = modal(midi, [(0.5, 0.18, 6.5), (1, 1, 4.6), (1.503, 0.16, 3.2), (2.76, 0.30, 1.9), (4.05, 0.10, 1.2), (5.43, 0.13 * fuerza, 0.8), (8.9, 0.05 * fuerza, 0.35)], dura, "campana", 0.004, 0.6, 0.0)
    return _llega(y * (0.4 + 0.6 * fuerza))


def copa(midi, fuerza=0.5, dura=11.0):
    """Armónica de cristal: un dedo mojado en la orilla de una copa."""
    f0, rng, t = nota(midi), azar(_semilla(midi, "copa")), _t(dura)
    e = suave(0, 1.6 + 0.5 * rng.random(), t) * (1 - suave(dura * 0.52, dura * 0.98, t))
    vuelta = 1 + 0.11 * np.sin(TAU * 4.1 * t + rng.random() * 6) * suave(0.6, 2.5, t) + 0.05 * np.sin(TAU * 0.7 * t)      # el dedo da vueltas
    y = np.zeros((len(t), 2))
    for r, v in ((1, 1), (2.0, 0.030), (2.32, 0.055 * fuerza), (3.0, 0.018), (4.25, 0.012)):
        for s in (-1, 1):
            deriva = np.cumsum(1 + 0.00035 * np.sin(TAU * 0.23 * t + s + r)) / SR
            y += lado(v * np.sin(TAU * f0 * r * 2 ** (s * 0.8 / 1200) * deriva + s) * e ** (1 + 0.4 * (r - 1)) * vuelta, 0.45 * s, 1e-9)
    roce = con_forma(len(t), rng, lambda f: np.exp(-0.5 * (np.log2(f / (f0 * 2)) / 0.5) ** 2)) * (e * 0.0055)[:, None]
    y = y / abs(y).max() + roce
    return _llega(y * (0.45 + 0.55 * fuerza))


def cuenco(midi, fuerza=0.5, dura=13.0):
    """Un cuenco de bronce frotado: late despacio entre dos tonos que casi son el mismo."""
    f0, rng, t = nota(midi), azar(_semilla(midi, "cuenco")), _t(dura)
    e = suave(0, 3.2, t) * (1 - suave(dura * 0.5, dura, t))
    y = np.zeros((len(t), 2))
    for r, v, late in ((1, 1, 0.55), (2.71, 0.22, 0.9), (5.12, 0.07, 1.4), (0.5, 0.25, 0.0)):
        for s in (-1, 1):
            y += lado(v * np.sin(TAU * (f0 * r + s * late / 2) * t + rng.random() * 6) * e ** (1 + 0.25 * r), 0.6 * s, 1e-9)
    return _llega(y / abs(y).max() * (0.45 + 0.55 * fuerza))


def rhodes(midi, fuerza=0.5, dura=7.0):
    """Piano eléctrico: una varilla que vibra frente a una pastilla. Lo suave es redondo; lo fuerte, ladra."""
    f0, rng, t = nota(midi), azar(_semilla(midi, "rhodes")), _t(dura)
    d = 2.6 * (f0 / 260) ** -0.4
    varilla = np.sin(TAU * f0 * t) * np.exp(-t / d) + 0.05 * np.sin(TAU * f0 * 6.27 * t) * np.exp(-t / 0.14) * (0.4 + fuerza)
    barra = 0.16 * np.sin(TAU * f0 * 1.0009 * t + 0.4) * np.exp(-t / (d * 1.6))
    x = (varilla + barra) * (0.18 + 0.55 * fuerza) * (1 - np.exp(-t / 0.0016))
    y = 1 / (1 + ((x + 0.42) / 0.62) ** 2)                                 # el campo de la pastilla
    y = np.diff(y, prepend=y[0]) / f0
    y = pasa(y - y.mean(), 40, 2900)
    y = np.tanh(y / abs(y).max() * 1.15)
    m = _t(0.05)
    y[: len(m)] += 0.03 * pasa(rng.standard_normal(len(m)) * np.exp(-m / 0.007), 120, 1500)
    pan = 0.5 + 0.30 * np.sin(TAU * 1.35 * t + midi)                       # el trémolo que pasea de un lado a otro
    return _llega(np.stack([y * np.sqrt(1 - pan), y * np.sqrt(pan)], 1) * (0.4 + 0.6 * fuerza))


# ── Los que sostienen ───────────────────────────────────────────────────────────────────────────

@njit(cache=True)
def _sierras(fases, incs, n):
    """Dientes de sierra sin aristas falsas (polyBLEP)."""
    y = np.empty(n)
    p = fases
    for i in range(n):
        dt = incs[i]
        p += dt
        if p >= 1:
            p -= 1
        v = 2 * p - 1
        if p < dt:
            x = p / dt
            v -= x + x - x * x - 1
        elif p > 1 - dt:
            x = (p - 1) / dt
            v -= x * x + x + x + 1
        y[i] = v
    return y


def _deriva(n, rng, por_segundo):
    """Un paseo suave entre −1 y 1."""
    m = max(4, int(n / SR * por_segundo) + 4)
    x = rng.standard_normal(m)
    u = np.linspace(0, m - 1.001, n)
    i = u.astype(int)
    f = u - i
    f = f * f * (3 - 2 * f)
    return np.tanh(x[i] * (1 - f) + x[np.minimum(i + 1, m - 1)] * f)


def conjunto(midi, fuerza, dura, entra, sale, voces, desafina, vibra, cual, sordina, cuerpo=None, ancho=0.85):
    """Varios que tocan lo mismo, cada uno con su pulso: de ahí sale lo ancho de una sección de cuerdas o un coro."""
    f0, rng, t = nota(midi), azar(_semilla(midi, cual)), _t(dura)
    n = len(t)
    y = np.zeros((n, 2))
    for k in range(voces):
        t0 = rng.uniform(0, 0.22 * entra)
        e = suave(t0, t0 + entra * rng.uniform(0.8, 1.15), t) * (1 - suave(dura - sale * rng.uniform(0.9, 1.05), dura * 0.995, t))
        v = vibra[1] * np.sin(TAU * vibra[0] * rng.uniform(0.9, 1.1) * t + rng.random() * 6) * suave(0.5 * entra, 1.6 * entra, t) * (0.6 + 0.4 * _deriva(n, rng, 0.6))
        c = desafina * rng.standard_normal() + 2.5 * _deriva(n, rng, 0.5) + v
        s = _sierras(rng.random(), f0 * 2 ** (c / 1200) / SR, n)
        s = corte(s, sordina * (0.55 + 0.45 * e) * (1 + 0.12 * _deriva(n, rng, 0.8)) + 0.8 * f0, 0.6)
        y += lado(s * e * rng.uniform(0.8, 1), ancho * (2 * (k + 0.5) / voces - 1) * rng.choice([1, 0.7]), 1e-9)
    if cuerpo is not None:
        y = filtra(y, cuerpo)
    return _llega(pasa(y, f0 * 0.7, None) / (abs(y).max() + 1e-9) * (0.45 + 0.55 * fuerza))


def _lomas(*lomas):
    return lambda f: 0.35 + sum(v * np.exp(-0.5 * (np.log2(f / c) / a) ** 2) for c, a, v in lomas)


def cuerdas(midi, fuerza=0.5, dura=15.0):
    """Una sección de cuerdas con sordina, arco lento."""
    return conjunto(midi, fuerza, dura, 3.2, 5.0, 9, 6.0, (5.3, 11), "cuerdas", 900 + 500 * fuerza, _lomas((290, 0.35, 0.8), (520, 0.3, 0.6), (1150, 0.35, 0.5), (2600, 0.4, 0.25)))


def coro(midi, fuerza=0.5, dura=16.0):
    """Un coro que dice «u» y casi dice «a», muy lejos."""
    u = _lomas((330, 0.22, 2.2), (760, 0.22, 0.9), (2400, 0.2, 0.18), (3300, 0.2, 0.10))
    return conjunto(midi, fuerza, dura, 4.0, 6.0, 10, 9.0, (4.9, 16), "coro", 1500 + 700 * fuerza, u)


def analogico(midi, fuerza=0.5, dura=15.0):
    """Un sintetizador viejo: osciladores que se corren y un filtro que abre despacio."""
    return conjunto(midi, fuerza, dura, 4.5, 6.0, 6, 5.0, (0.35, 4), "analogico", 420 + 420 * fuerza, None, 0.95)


def flautas(midi, fuerza=0.5, dura=12.0):
    """Dos flautas de madera al unísono, con su aire."""
    f0, rng, t = nota(midi), azar(_semilla(midi, "flautas")), _t(dura)
    n = len(t)
    y = np.zeros((n, 2))
    for s in (-1, 1):
        e = suave(0, 1.4 + 0.3 * rng.random(), t) * (1 - suave(dura - 3.4, dura * 0.99, t))
        c = 3 * s + 9 * np.sin(TAU * (4.7 + 0.3 * s) * t + rng.random() * 6) * suave(1.2, 3.5, t) + 3 * _deriva(n, rng, 0.8)
        fase = TAU * np.cumsum(f0 * 2 ** (c / 1200)) / SR
        x = np.sin(fase) + 0.16 * e * np.sin(2 * fase + 0.5) + 0.07 * e * np.sin(3 * fase + 1.2) + 0.015 * np.sin(4 * fase)
        aire = con_forma(n, rng, lambda f: np.exp(-0.5 * (np.log2(f / (f0 * 2.2)) / 0.7) ** 2), 1)[:, 0]
        y += lado(x * e * (1 + 0.05 * np.sin(TAU * 4.7 * t)) + 0.05 * aire * e, 0.4 * s, 1e-9)
    return _llega(y / abs(y).max() * (0.45 + 0.55 * fuerza))


def grave(midi, fuerza=0.5, dura=12.0):
    """Un bajo que más bien se siente."""
    f0, t = nota(midi), _t(dura)
    e = suave(0, 1.8, t) * (1 - suave(dura * 0.45, dura, t))
    x = np.sin(TAU * f0 * t) + 0.22 * np.sin(TAU * 2 * f0 * t + 0.3) + 0.06 * np.sin(TAU * 3 * f0 * t)
    x = x * e * (1 + 0.08 * np.sin(TAU * 0.21 * t))
    return _llega(lado(x, 0.0) / abs(x).max() * (0.5 + 0.5 * fuerza))


def titilan(midi, fuerza=0.5, dura=8.0):
    """Notas de sintetizador que se repiten cada vez más lejos."""
    f0, t = nota(midi), _t(dura)
    n = len(t)
    m = int(0.9 * SR)
    u = np.arange(m) / SR
    x = sum(_sierras(p, np.full(m, f0 * 2 ** (c / 1200) / SR), m) for p, c in ((0.1, -4), (0.6, 4)))
    x = corte(x, 260 + (900 + 1400 * fuerza) * np.exp(-u / 0.16) + 0.5 * f0, 1.4) * np.exp(-u / 0.26) * (1 - np.exp(-u / 0.004))
    y = np.zeros((n, 2))
    for k in range(9):
        i = int(k * 0.62 * SR)
        if i + m > n:
            break
        y[i:i + m] += lado(pasa(x, None, 3800 * 0.72 ** k), 0.7 * (-1) ** k, 1e-9) * 0.60 ** k
    return _llega(y / abs(y).max() * (0.4 + 0.6 * fuerza))
