"""Los ambientes de cada tema: lluvia, chimenea, un arroyo, un taller, un laboratorio… hechos con pura física y azar.

Cada función devuelve una cama en redondo (n, 2) o un suceso suelto con su cola. Ver generar.py.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import numpy as np
from numba import njit

from materia import (SR, TAU, a_volumen, azar, banda, chasquidos, con_forma, corte, cuarto, db, en_linea, en_redondo,
                     filtra, golpes, lado, lento, pasa, pendiente, suave, suma)


def en_su_cuarto(x, ir, n, seco, mojado):
    """Un sonido suelto con su eco, de n muestras justas."""
    y = np.zeros((n, 2), np.float32)
    eco = en_linea(x, ir)[:n]
    y[: len(eco)] += mojado * eco
    y[: min(n, len(x))] += seco * x[:n]
    m = min(n // 8, int(0.3 * SR))
    y[-m:] *= np.cos(np.linspace(0, np.pi / 2, m))[:, None] ** 2
    return y


# ── Agua ────────────────────────────────────────────────────────────────────────────────────────

@njit(cache=True)
def _burbujas(y, t0, radio, fuerza, sube, izq, der):
    """Cada burbuja suena como un vaso chiquito (Minnaert): f = 3/r, y se apaga según su tamaño (van den Doel, 2005)."""
    n = len(y)
    for i in range(len(t0)):
        r = radio[i]
        f = 3.0 / r
        d = 0.13 / r + 0.0072 * r ** -1.5
        s = sube[i] * d
        m = int(min(6.0 / d, 0.6) * 48000)
        for k in range(m):
            t = k / 48000.0
            e = np.exp(-d * t) * (1 - np.exp(-t * 2500))
            v = fuerza[i] * e * np.sin(2 * np.pi * f * (1 + s * t * 0.5) * t)
            j = (t0[i] + k) % n
            y[j, 0] += v * izq[i]
            y[j, 1] += v * der[i]


def burbujas(n, rng, por_segundo, radios=(0.0006, 0.006), potencia=1.6, subida=0.35, ancho=0.9, ritmo=None, centro=0.0):
    y = np.zeros((n, 2))
    m = rng.poisson(por_segundo * n / SR)
    if ritmo is None:
        t0 = rng.integers(0, n, m)
    else:
        c = np.cumsum(np.asarray(ritmo, float).ravel())
        t0 = np.searchsorted(c, rng.random(m) * c[-1]).clip(0, n - 1)
    u, a = rng.random(m), 1 - potencia
    r = (radios[0] ** a + u * (radios[1] ** a - radios[0] ** a)) ** (1 / a)          # muchas chicas, pocas grandes
    fuerza = (r / radios[1]) ** 1.1 * np.exp(0.7 * rng.standard_normal(m))
    sube = np.where(rng.random(m) < 0.4, rng.random(m) * subida, 0.0)
    p = np.clip(0.5 + 0.5 * (centro + ancho * (rng.random(m) * 2 - 1)), 0, 1) * np.pi / 2
    _burbujas(y, t0, r, fuerza, sube, np.cos(p), np.sin(p))
    return y.astype(np.float32)


def arroyo(segundos=64, semilla=11):
    """Un arroyo entre piedras: miles de burbujas y el roce del agua que corre."""
    n, rng = int(segundos * SR), azar(semilla)
    va = lento(n, rng, 0.35, piso=0.45)
    hilo = burbujas(n, rng, 420, (0.0007, 0.0048), 1.9, 0.5, 0.9, va)
    chorro = burbujas(n, rng, 60, (0.0022, 0.0095), 1.5, 0.35, 0.55, lento(n, rng, 0.8, piso=0.1) ** 2, -0.35)
    roce = con_forma(n, rng, suma((0, banda(900, 0.9)), (-7, banda(2600, 0.8)), (-3, banda(330, 0.6)))) * lento(n, rng, 2.2, 2, 0.5)
    y = a_volumen(hilo, -30) + a_volumen(chorro, -33) + a_volumen(roce, -39)
    y = filtra(y, lambda f: 1 / np.sqrt(1 + (f / 7500) ** 3) / np.sqrt(1 + (140 / f) ** 4))
    return y + 0.30 * en_redondo(y, cuarto(12, 1.1, 0.35, 1.0, 0.012, 0.3))


def lluvia(segundos=60, semilla=21, fuerte=0.0):
    """Lluvia en la ventana, desde adentro: el rumor de afuera y las gotas que pegan en el vidrio."""
    n, rng = int(segundos * SR), azar(semilla)
    racha = lento(n, rng, 0.12, piso=0.55)
    rumor = con_forma(n, rng, suma((0, banda(620, 1.5)), (-9, banda(3200, 1.0)), (-6, banda(210, 0.8)))) * racha
    techo = chasquidos(n, rng, 260 + 380 * fuerte, (700, 6200), (1.2, 5.5), 1, 0.6, 1.0, racha, 18)
    vidrio = chasquidos(n, rng, 16 + 22 * fuerte, (950, 3400), (5, 16), 1, 0.5, 0.8, racha, 10)
    repisa = burbujas(n, rng, 2.4 + 2 * fuerte, (0.0014, 0.0042), 1.2, 1.2, 0.7)
    y = a_volumen(rumor, -34 + 3 * fuerte) + a_volumen(techo, -36 + 2 * fuerte) + a_volumen(vidrio, -40 + fuerte) + a_volumen(repisa, -45)
    y = filtra(y, lambda f: 1 / np.sqrt(1 + (f / (5200 + 1500 * fuerte)) ** 2.4) / np.sqrt(1 + (70 / f) ** 4))
    return y + 0.35 * en_redondo(y, cuarto(22, 0.7, 0.3, 1.2, 0.006, 0.4))


def trueno(semilla=31, lejos=0.7):
    """Un trueno que rueda a lo lejos."""
    rng = azar(semilla)
    n = int(13 * SR)
    t = np.arange(n) / SR
    y = np.zeros((n, 2))
    for k in range(9):
        t0, d = 0.25 + (0 if k == 0 else rng.gamma(2.0, 1.15)), 0.35 + rng.random() * 1.5
        e = np.where(t > t0, (1 - np.exp(-(t - t0) / (0.05 + 0.22 * rng.random()))) * np.exp(-(t - t0) / d), 0)
        x = con_forma(n, rng, pendiente(-6, 26, 110 + 260 * (1 - lejos) * rng.random() + 70 * rng.random(), 2))
        y += x * e[:, None] * (0.3 + 0.7 * rng.random()) * (1.6 if k < 2 else 1)
    y *= (1 + 0.35 * con_forma(n, rng, lambda f: 1 / (1 + (f / 7) ** 4)))
    y = en_su_cuarto(y, cuarto(semilla + 1, 3.2, 0.12, 1.5, 0.05, 0.1), int(15 * SR), 0, 1)
    return y * (1 - suave(11, 15, np.arange(len(y)) / SR))[:, None]


# ── Fuego ───────────────────────────────────────────────────────────────────────────────────────

def chimenea(segundos=62, semilla=41, leña=1.0, bajito=False):
    """Una chimenea: el soplo de la llama, la brasa que sisea y la leña que truena en montoncitos."""
    n, rng = int(segundos * SR), azar(semilla)
    llama = con_forma(n, rng, pendiente(-4.5, 115, 760, 2)) * (0.35 + 0.65 * lento(n, rng, 5.0, 2) ** 1.5) * lento(n, rng, 0.4, 1, 0.4)
    siseo = con_forma(n, rng, suma((0, banda(4200, 1.0)), (-3, banda(1700, 0.8)))) * lento(n, rng, 0.7, 2, 0.30) ** 2 * lento(n, rng, 9, 2, 0.6)
    # La leña truena por rachas: un tronido llama a otros
    racha = lento(n, rng, 0.9) ** 3 + 0.05
    menudo = chasquidos(n, rng, 13 * leña, (1300, 7000), (0.6, 3.4), 1, 0.9, 0.7, racha, 16)
    grueso = chasquidos(n, rng, 1.1 * leña, (380, 1700), (3, 14), 1, 0.6, 0.6, racha ** 2, 10)
    y = a_volumen(llama, -33) + a_volumen(siseo, -45) + a_volumen(menudo, -42) + a_volumen(grueso, -44)
    if bajito:
        y = a_volumen(llama, -33) + a_volumen(siseo, -50) + a_volumen(menudo, -52)
    y = np.tanh(y * 3) / 3
    return (y + 0.28 * en_redondo(y, cuarto(42, 0.55, 0.35, 1.3, 0.005, 0.5))).astype(np.float32)


# ── Bichos ──────────────────────────────────────────────────────────────────────────────────────

def grillos(segundos=57, semilla=51, cuantos=5, lejos=0.6):
    """Grillos de noche: cada uno con su tono y su prisa, unos cerca y otros al fondo."""
    n, rng = int(segundos * SR), azar(semilla)
    y = np.zeros((n, 2))
    t = np.arange(int(0.022 * SR)) / SR
    for k in range(cuantos):
        f, pulsos = 4150 + 1000 * rng.random(), rng.integers(3, 5)
        cada = 0.42 + 0.5 * rng.random()
        veces = int(round(segundos / cada))
        x = np.zeros(n)
        canta = lento(n, rng, 0.05)[:, 0]
        for j in range(veces):
            t0 = (j + 0.05 * rng.standard_normal()) * n / veces
            if canta[int(t0) % n] < 0.36:                # de vez en cuando se calla
                continue
            for p in range(pulsos):
                e = np.sin(np.pi * np.minimum(t / t[-1], 1)) ** 1.5
                g = (np.sin(TAU * f * (1 - 0.004 * p) * t + 0.4 * np.sin(TAU * 2 * f * t)) * e) * (0.55 + 0.15 * p)
                i = (int(t0 + p * 0.031 * SR) + np.arange(len(t))) % n
                x[i] += g
        y += lado(x, rng.uniform(-0.95, 0.95)) * db(-14 * rng.random())
    y = a_volumen(y, -40)
    return ((1 - lejos) * y + lejos * en_redondo(y, cuarto(52, 1.4, 0.75, 1.0, 0.03, 0.05))).astype(np.float32)


@njit(cache=True)
def _silba(f, a, soplo, v2, v3):
    """La siringe: un tono con sus dos armónicos y un hilito de aire."""
    y = np.empty(len(f))
    fase = 0.0
    for i in range(len(f)):
        fase += 2 * np.pi * f[i] / 48000.0
        y[i] = a[i] * (np.sin(fase) + v2 * np.sin(2 * fase + 0.4) + v3 * np.sin(3 * fase + 1.1) + soplo[i])
    return y


def silaba(rng, puntos, dura, tiembla=0.0, rapidez=30.0, v2=0.10, v3=0.03, aire=0.02):
    """Una sílaba de pájaro: la frecuencia pasa por los puntos (Hz) y puede temblar."""
    n = int(dura * SR)
    u = np.linspace(0, 1, n)
    f = np.exp(np.interp(u, np.linspace(0, 1, len(puntos)), np.log(puntos)))
    f = np.convolve(np.pad(f, 240, mode="edge"), np.hanning(481) / np.hanning(481).sum(), "valid")[:n]
    f = f * (1 + tiembla * np.sin(TAU * rapidez * u * dura))
    e = np.minimum(1, np.minimum(u * dura / 0.008, (1 - u) * dura / 0.016)) * np.sin(np.pi * np.clip(u, 0.02, 0.98)) ** 0.35
    return _silba(f, e, aire * rng.standard_normal(n), v2, v3)


def junta(silabas, espacio):
    """Sílabas una tras otra. espacio: silencio entre ellas, en segundos."""
    y = []
    for s in silabas:
        y += [s, np.zeros(int(espacio * SR))]
    return np.concatenate(y)


def pajaros(cual, semilla):
    """Un canto suelto: gorrión, cenzontle (repite cada frase), huilota (la paloma que arrulla) o zorzal."""
    rng = azar(semilla)
    k = 2 ** rng.uniform(-0.12, 0.12)
    if cual == "gorrion":
        y = junta([silaba(rng, [k * 5200 * rng.uniform(0.94, 1.06), k * 3900, k * 4300], rng.uniform(0.07, 0.12)) for _ in range(rng.integers(3, 6))], 0.085)
    elif cual == "cenzontle":
        partes = []
        for _ in range(rng.integers(2, 4)):
            tipo, a, b = rng.integers(0, 4), k * rng.uniform(2100, 3400), k * rng.uniform(2300, 4200)
            for _ in range(rng.integers(3, 5)):          # dice cada cosa tres o cuatro veces
                if tipo == 0:
                    s = junta([silaba(rng, [a, b, a * 1.1], 0.13), silaba(rng, [b, a], 0.09)], 0.03)
                elif tipo == 1:
                    s = silaba(rng, [a, a * 1.25, a * 0.92], 0.22, 0.035, 26)
                elif tipo == 2:
                    s = junta([silaba(rng, [b, a, b], 0.075)] * 2, 0.035)
                else:
                    s = silaba(rng, [a * 0.8, a * 0.82], 0.24, 0.0)
                partes += [s, np.zeros(int(0.10 * SR))]
            partes.append(np.zeros(int(0.35 * SR)))
        y = np.concatenate(partes)
    elif cual == "huilota":
        g = 488 * k ** 0.4
        y = np.concatenate([silaba(rng, [g, g * 1.02], 0.34, 0.006, 11, 0.05, 0.01, 0.03), silaba(rng, [g * 1.04, g * 1.36, g * 1.08], 0.42, 0.004, 9, 0.05, 0.01, 0.03), np.zeros(int(0.42 * SR))]
                           + sum(([silaba(rng, [g * 1.03, g], 0.52, 0.004, 9, 0.05, 0.01, 0.03), np.zeros(int(0.38 * SR))] for _ in range(3)), []))
    else:
        grados = [0, 4, 7, 9, 12, 16]
        y = []
        for _ in range(rng.integers(3, 5)):
            f = 1760 * k * 2 ** (rng.choice(grados) / 12)
            y += [silaba(rng, [f * 0.985, f, f * rng.choice([1.0, 1.122, 0.891])], rng.uniform(0.16, 0.34), 0.008, 7, 0.06, 0.02, 0.015), np.zeros(int(rng.uniform(0.05, 0.16) * SR))]
        y = np.concatenate(y)
    y = pasa(y, 300 if cual == "huilota" else 1200, 7000)
    return en_su_cuarto(lado(y, 0.0), cuarto(semilla % 7 + 61, 1.7, 0.6, 0.9, 0.028, 0.12), len(y) + int(2.2 * SR), 0.45, 0.75)


def brisa(segundos=66, semilla=71, hojas=1.0):
    """El viento entre las hojas."""
    n, rng = int(segundos * SR), azar(semilla)
    va = lento(n, rng, 0.10, 2, 0.30) ** 1.25
    aire = con_forma(n, rng, suma((0, banda(260, 1.0)), (-6, banda(700, 0.8)))) * va
    follaje = con_forma(n, rng, suma((0, banda(3300, 0.9)), (-6, banda(6000, 0.6)))) * va ** 1.6 * lento(n, rng, 7, 2, 0.35)
    y = a_volumen(aire, -40) + hojas * a_volumen(follaje, -44)
    return y.astype(np.float32)


# ── Máquinas ────────────────────────────────────────────────────────────────────────────────────

def maquinas(segundos=61, semilla=81):
    """Un cuarto de máquinas encendidas: dos ventiladores que casi van iguales, corriente y vidrio que zumba."""
    n, rng = int(segundos * SR), azar(semilla)
    t = np.arange(n) / SR
    vueltas = lambda f: round(f * segundos) / segundos    # noqa: E731  (cabe un número entero de vueltas en la cama)
    y = np.zeros((n, 2))
    for f, p in ((vueltas(58.0), -0.5), (vueltas(58.37), 0.55)):
        for k, v in ((1, 0), (2, -7), (3, -15), (4, -19), (6, -27)):
            y += lado(np.sin(TAU * f * k * t + rng.random() * 6) * db(v), p)
    y = a_volumen(y, -44)
    soplo = con_forma(n, rng, suma((0, pendiente(-4, 110, 1200)), (-10, banda(1450, 0.25)), (-14, banda(2350, 0.18)))) * lento(n, rng, 0.25, 2, 0.75)
    vidrio = np.zeros((n, 2))
    for f in (659.3, 987.8, 1318.5, 1760.0, 2349.3):
        vidrio += lado(np.sin(TAU * vueltas(f) * t) * lento(n, rng, 0.09)[:, 0] ** 5, rng.uniform(-0.9, 0.9)) * (900 / f)
    y = y + a_volumen(soplo, -36) + a_volumen(vidrio, -55)
    return (y + 0.4 * en_redondo(y, cuarto(82, 1.6, 0.3, 1.2, 0.012, 0.3))).astype(np.float32)


def relevador(semilla):
    """Un relevador, o un disco que busca algo: clics apretados."""
    rng = azar(semilla)
    n = int(1.2 * SR)
    x = np.zeros((n, 2))
    k = 0.02
    for _ in range(rng.integers(3, 14)):
        m = int(0.02 * SR)
        t = np.arange(m) / SR
        g = sum(np.sin(TAU * f * t + rng.random() * 6) * np.exp(-t / d) for f, d in ((rng.uniform(900, 1500), 0.004), (rng.uniform(2400, 3900), 0.002), (320, 0.007)))
        x[int(k * SR):int(k * SR) + m] += lado(g, 0.0) * rng.uniform(0.4, 1.0)
        k += rng.choice([0.034, 0.051, 0.068, 0.19], p=[0.5, 0.25, 0.15, 0.1])
        if k > 0.9:
            break
    return en_su_cuarto(x, cuarto(83, 1.4, 0.35, 1.0, 0.012, 0.35), int(3 * SR), 1, 0.6)


def relojes(segundos=60, semilla=91):
    """Un taller de relojes: tres que no se ponen de acuerdo, cada uno con su tic y su tac."""
    n, rng = int(segundos * SR), azar(semilla)
    y = np.zeros((n, 2))
    for cada, tono, donde, vol in ((1.0, 1.0, -0.45, 0), (0.5, 1.62, 0.5, -9), (0.2, 2.9, 0.15, -19)):
        x = np.zeros(n)
        veces = int(round(segundos / cada))
        modos = [[(f * tono * rng.uniform(0.97, 1.03), d, v * rng.uniform(0.7, 1.2)) for f, d, v in ((640, 0.018, 0.8), (1510, 0.011, 1), (2680, 0.007, 0.7), (4350, 0.004, 0.5), (210, 0.03, 0.5))] for _ in range(2)]
        m = int(0.16 * SR)
        t = np.arange(m) / SR
        for j in range(veces):
            g = np.zeros(m)
            for f, d, v in modos[j % 2]:                 # el tic y el tac no son iguales
                g += v * np.sin(TAU * f * t) * np.exp(-t / d)
            antes = int(0.0085 * SR)                     # el diente que cae y la rueda que frena: dos golpecitos
            g[antes:] += 0.45 * g[: m - antes]
            i = (int(j * cada * SR + rng.normal(0, 0.0007) * SR) + np.arange(m)) % n
            x[i] += g * (1 - np.exp(-t * 6000)) * rng.uniform(0.88, 1.0) * (1.0 if j % 2 else 0.86)
        y += lado(x, donde) * db(vol)
    y = a_volumen(y, -50)
    cinta = con_forma(n, rng, suma((0, pendiente(-3, 90, 2600)), (-6, banda(6200, 0.7)))) * lento(n, rng, 0.6, 2, 0.9)
    y = filtra(y, lambda f: 1 / np.sqrt(1 + (f / 2900) ** 2))
    return (0.7 * y + 1.3 * en_redondo(y, cuarto(92, 1.3, 0.35, 1.1, 0.014, 0.4)) + a_volumen(cinta, -48)).astype(np.float32)


def aguja(segundos=54, semilla=101):
    """La aguja sobre el vinilo: su roce, sus motas de polvo y un rasguño que pasa a cada vuelta."""
    n, rng = int(segundos * SR), azar(semilla)
    vuelta = 60 / 33.333
    y = a_volumen(con_forma(n, rng, suma((0, pendiente(-4, 60, 4200)), (-8, banda(38, 0.4)))) * (0.8 + 0.2 * np.sin(TAU * np.arange(n) / SR / vuelta))[:, None], -48)
    y = y + a_volumen(chasquidos(n, rng, 5.5, (1300, 6800), (0.25, 1.4), 1, 1.0, 0.5, lento(n, rng, 0.3, 1, 0.2), 12), -47)
    raya = np.zeros((n, 2), np.float32)
    for j in range(int(round(segundos / vuelta))):
        i = int(j * vuelta * SR)
        raya[(i + int(rng.normal(0, 30))) % n] = rng.uniform(0.3, 1.0)
    m = np.arange(int(0.02 * SR)) / SR
    y = y + a_volumen(en_redondo(raya, (np.sin(TAU * 2100 * m) * np.exp(-m / 0.0011))[:, None]), -56)
    return y.astype(np.float32)


# ── El laboratorio y el cielo ───────────────────────────────────────────────────────────────────

def alambique(segundos=63, semilla=111):
    """Un matraz que hierve despacio sobre su mechero."""
    n, rng = int(segundos * SR), azar(semilla)
    late = np.maximum(0, np.sin(TAU * np.arange(n) / SR * round(1.35 * segundos) / segundos + 2.2 * np.sin(TAU * np.arange(n) / SR * round(0.11 * segundos) / segundos))) ** 2
    ritmo = (late[:, None] * 0.8 + 0.2) * lento(n, rng, 0.22, 1, 0.06) ** 1.6
    grandes = burbujas(n, rng, 9, (0.0045, 0.0125), 1.3, 0.55, 0.25, ritmo, -0.3)
    chicas = burbujas(n, rng, 34, (0.0014, 0.0050), 1.6, 0.6, 0.45, ritmo + 0.05, -0.25)
    # El vidrio que las rodea les da su propio color
    vaso = filtra(grandes + 0.5 * chicas, suma((0, banda(420, 0.35)), (-4, banda(1150, 0.28)), (-9, banda(2300, 0.3))))
    mechero = con_forma(n, rng, suma((0, pendiente(-4, 130, 900)), (-8, banda(2800, 0.7)))) * (0.75 + 0.25 * lento(n, rng, 6, 2))
    y = a_volumen(vaso, -35) + a_volumen(grandes + chicas, -42) + a_volumen(mechero, -48)
    return (y + 0.55 * en_redondo(y, cuarto(112, 2.1, 0.42, 1.15, 0.014, 0.3))).astype(np.float32)


def vidrios(semilla, cuantas=1, grave=1.0):
    """Un vaso que alguien roza, o una gota que cae en él."""
    rng = azar(semilla)
    n = int(6 * SR)
    t = np.arange(n) / SR
    y = np.zeros((n, 2))
    k = 0.0
    for _ in range(cuantas):
        f = grave * rng.uniform(1150, 2300)
        x = np.zeros(n)
        for r, v, d in ((1, 1, 1.5), (2.32, 0.5, 0.7), (4.25, 0.32, 0.32), (6.63, 0.18, 0.16), (9.38, 0.1, 0.09)):
            x += v * np.sin(TAU * f * r * (1 + 0.0007 * np.sin(TAU * 3 * t)) * t) * np.exp(-t / d)
        x *= 1 - np.exp(-t * 1800)
        i = int(k * SR)
        y[i:] += lado(x, rng.uniform(-0.7, 0.7))[: n - i] * rng.uniform(0.5, 1)
        k += rng.uniform(0.12, 0.5)
    return en_su_cuarto(y, cuarto(113, 3.0, 0.55, 1.0, 0.02, 0.15), n, 0.35, 1)


def espacio(segundos=72, semilla=121):
    """El espacio, como lo oiría una nave: un fondo muy grave que late y un viento que no es de aire."""
    n, rng = int(segundos * SR), azar(semilla)
    t = np.arange(n) / SR
    en = lambda f: round(f * segundos) / segundos          # noqa: E731
    y = np.zeros((n, 2))
    for f, v in ((55.0, 0), (55.31, -2), (82.41, -8), (110.12, -13), (164.9, -21)):
        y += lado(np.sin(TAU * en(f) * t + rng.random() * 6) * (0.45 + 0.55 * lento(n, rng, 0.07)[:, 0]) * db(v), rng.uniform(-0.6, 0.6))
    viento = np.zeros((n, 2))
    for f in (190, 330, 610, 1080, 1900):
        viento += con_forma(n, rng, banda(f, 0.16)) * lento(n, rng, 0.08, 2) ** 3 * (400 / f) ** 0.7
    polvo = chasquidos(n, rng, 2.2, (2400, 9000), (0.4, 2.0), 1, 1.0, 1.0, lento(n, rng, 0.2) ** 2, 10)
    y = a_volumen(y, -45) + a_volumen(viento, -37) + a_volumen(polvo, -56)
    return (y + 0.8 * en_redondo(y, cuarto(122, 5.5, 0.35, 1.2, 0.05, 0.0, 1.2, 0.4))).astype(np.float32)


def silbador(semilla):
    """Un «whistler»: el silbido que baja, el que hacen los rayos al viajar por el campo magnético de la Tierra."""
    rng = azar(semilla)
    dura = rng.uniform(1.8, 3.4)
    n = int(dura * SR)
    t = np.arange(n) / SR
    f = 1 / (1 / 6200 ** 0.5 + t * rng.uniform(0.010, 0.017)) ** 2       # su ley: el tiempo crece con 1/√f
    x = np.sin(TAU * np.cumsum(f) / SR) * np.sin(np.pi * np.clip(t / dura, 0, 1)) ** 0.8
    x = pasa(x + 0.25 * np.concatenate([np.zeros(900), x[:-900]]), 350, 4800)
    y = lado(x, rng.uniform(-0.6, 0.6))
    return en_su_cuarto(y, cuarto(123, 4.8, 0.45, 1.0, 0.06, 0.0, 1.2, 0.25), n + int(4 * SR), 0, 1)


def pulsar(semilla):
    """Un pulsar a lo lejos: unos cuantos latidos parejos que llegan y se van."""
    rng = azar(semilla)
    n = int(9 * SR)
    t = np.arange(n) / SR
    cada, f = rng.uniform(0.42, 0.71), rng.uniform(300, 520)
    x = np.zeros(n)
    m = int(0.09 * SR)
    u = np.arange(m) / SR
    for k in range(int(7 / cada)):
        i = int(k * cada * SR)
        x[i:i + m] += np.sin(TAU * f * u) * np.exp(-u / 0.018) * (1 - np.exp(-u * 900))
    x *= np.sin(np.pi * np.clip(t / 7.2, 0, 1)) ** 2
    return en_su_cuarto(lado(x, rng.uniform(-0.8, 0.8)), cuarto(124, 3.5, 0.4, 1.0, 0.05, 0.0, 1.2, 0.1), n, 0, 1)


def hoja(semilla):
    """Alguien da vuelta a una hoja."""
    rng = azar(semilla)
    dura = rng.uniform(0.5, 0.85)
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    e = np.where(t < dura, np.sin(np.pi * np.clip(t / dura, 0, 1)) ** 0.8 * (0.35 + 0.65 * np.exp(-((t - dura * 0.72) / 0.09) ** 2)), 0)
    x = con_forma(n, rng, suma((0, banda(2600, 0.9)), (-3, banda(6200, 0.6)), (-9, banda(700, 0.6)))) * e[:, None]
    x += 0.8 * chasquidos(n, rng, 260, (1200, 7000), (0.3, 1.6), 1, 1.0, 0.6, (e + 1e-4)[:, None], 10) * (e[:, None] > 0.01) * 0.12
    x *= (1 + 0.5 * np.sin(TAU * 21 * t))[:, None]
    return en_su_cuarto(x, cuarto(132, 0.55, 0.35, 1.2, 0.005, 0.5), n, 1, 0.5)


def pluma(semilla):
    """Una pluma de ave que escribe unas cuantas palabras: cada trazo rasca distinto."""
    rng = azar(semilla)
    n = int(3.6 * SR)
    t = np.arange(n) / SR
    roce = con_forma(n, rng, suma((0, banda(3100, 0.55)), (-5, banda(5200, 0.4)), (-8, banda(1500, 0.5))), 1)[:, 0]
    e, k = np.zeros(n), 0.05
    while k < 2.6:
        d = rng.uniform(0.045, 0.15)
        e += rng.uniform(0.35, 1.0) * np.where((t > k) & (t < k + d), np.sin(np.pi * np.clip((t - k) / d, 0, 1)) ** 0.7, 0)
        k += d + (rng.uniform(0.02, 0.06) if rng.random() < 0.8 else rng.uniform(0.18, 0.4))
    grano = 0.6 + 0.4 * np.sign(np.sin(TAU * np.cumsum(180 + 90 * np.sin(TAU * 7 * t)) / SR))      # la punta brinca sobre la fibra
    x = lado(roce * e * grano, 0.25)
    mesa = filtra(x, banda(420, 0.5))
    x = x + 1.4 * mesa
    return en_su_cuarto(x, cuarto(132, 0.55, 0.35, 1.2, 0.005, 0.5), n, 1, 0.6)


def gota(semilla, honda=1.0):
    """Una gota que cae en agua quieta: el golpecito y la burbuja que atrapa."""
    rng = azar(semilla)
    n = int(3.5 * SR)
    y = np.zeros((n, 2))
    k = 0.01
    for _ in range(rng.integers(1, 4)):
        r = honda * rng.uniform(0.0026, 0.0046)
        i = int(k * SR)
        g = np.zeros((n, 2))
        p = rng.uniform(0.3, 0.7) * np.pi / 2
        _burbujas(g, np.array([i, i + int(0.012 * SR)]), np.array([r * 0.42, r]), np.array([0.25, 1.0]), np.array([0.1, 0.8]), np.cos(p) * np.ones(2), np.sin(p) * np.ones(2))
        y += g * rng.uniform(0.5, 1)
        k += rng.uniform(0.16, 0.55)
    return en_su_cuarto(y, cuarto(113, 3.0, 0.55, 1.0, 0.02, 0.15), n, 0.5, 1)


def gota_verde(semilla):
    """Algo espeso que burbujea en un tubo grande: honda, lenta y con eco de tanque."""
    rng = azar(semilla)
    n = int(4.5 * SR)
    y = np.zeros((n, 2))
    k = 0.02
    for _ in range(rng.integers(2, 6)):
        r = rng.uniform(0.0075, 0.0165)
        p = rng.uniform(0.2, 0.8) * np.pi / 2
        _burbujas(y, np.array([int(k * SR)]), np.array([r]), np.array([rng.uniform(0.5, 1.0)]), np.array([rng.uniform(0.25, 0.8)]), np.array([np.cos(p)]), np.array([np.sin(p)]))
        k += rng.uniform(0.09, 0.42)
    y = filtra(y, lambda f: 1 / np.sqrt(1 + (f / 1100) ** 3))
    return en_su_cuarto(y, cuarto(83, 1.9, 0.3, 1.2, 0.016, 0.3), n, 0.6, 1)


def movil(semilla):
    """Un móvil de vidrio que el aire mueve: tubitos que chocan, primero unos y después otros."""
    rng = azar(semilla)
    n = int(8 * SR)
    t = np.arange(int(2.6 * SR)) / SR
    y = np.zeros((n, 2))
    tubos = [1318.5, 1568.0, 1760.0, 1975.5, 2349.3, 2637.0, 3136.0]                     # mi, sol, la, si, re, mi, sol: cae en la pieza
    k, i0 = 0.05, rng.integers(0, len(tubos))
    for _ in range(rng.integers(4, 11)):
        i0 = int(np.clip(i0 + rng.choice([-2, -1, 1, 2]), 0, len(tubos) - 1))
        f, v = tubos[i0], rng.uniform(0.25, 1.0)
        x = np.zeros(len(t))
        for r, a, d in ((1, 1, 0.95), (2.756, 0.42, 0.34), (5.404, 0.16, 0.13)):
            x += a * np.sin(TAU * f * r * t + rng.random() * 6) * np.exp(-t / d) if f * r < 12000 else 0
        i = int(k * SR)
        m = min(len(t), n - i)
        y[i:i + m] += (lado(x * (1 - np.exp(-t * 2600)), -0.6 + 1.2 * i0 / (len(tubos) - 1)) * v)[:m]
        k += rng.gamma(1.6, 0.17)
        if k > 4.5:
            break
    y = pasa(y, 300, 6500)
    return en_su_cuarto(y, cuarto(64, 2.6, 0.6, 0.9, 0.024, 0.15), n, 0.30, 0.8)


def cuerda_de_reloj(semilla):
    """Alguien le da cuerda a un reloj: el trinquete cuenta los dientes en cada vuelta de la mano."""
    rng = azar(semilla)
    n = int(4.2 * SR)
    m = int(0.05 * SR)
    t = np.arange(m) / SR
    y = np.zeros((n, 2))
    k = 0.05
    for vuelta in range(rng.integers(2, 4)):
        dientes, cada = rng.integers(7, 12), rng.uniform(0.040, 0.055)
        for j in range(dientes):
            g = sum(v * np.sin(TAU * f * rng.uniform(0.985, 1.015) * t) * np.exp(-t / d) for f, v, d in ((1850, 1, 0.004), (3100, 0.7, 0.0026), (5200, 0.35, 0.0016), (430, 0.6, 0.009)))
            i = int(k * SR)
            y[i:i + m] += lado(g, -0.2) * rng.uniform(0.55, 1.0) * (0.6 + 0.4 * np.sin(np.pi * (j + 0.5) / dientes))
            k += cada * (1.25 - 0.4 * np.sin(np.pi * (j + 0.5) / dientes))
        k += rng.uniform(0.28, 0.45)
    y = pasa(y, 120, 5200)
    return en_su_cuarto(y, cuarto(92, 1.0, 0.4, 1.1, 0.01, 0.5), n, 0.6, 0.7)
