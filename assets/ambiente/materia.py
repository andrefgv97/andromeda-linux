"""La materia del sonido: ruidos, filtros, cuartos y volumen. Con esto se hacen los ambientes y los instrumentos.

Todo lo que dura una vuelta se hace en redondo: el final de la vuelta sigue en su principio sin costura, porque el
ruido, los ecos y los golpes se calculan sobre un círculo de muestras y no sobre una línea.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import numpy as np
from numba import njit
from scipy.fft import next_fast_len
from scipy.ndimage import convolve1d, maximum_filter1d, uniform_filter1d
from scipy.signal import butter, sosfilt

SR = 48000
TAU = 2 * np.pi


def azar(semilla):
    return np.random.default_rng(semilla)


def nota(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def db(x):
    return 10 ** (x / 20)


def suave(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


# ── En redondo ──────────────────────────────────────────────────────────────────────────────────

def frecuencias(n):
    return np.fft.rfftfreq(n, 1 / SR)


def con_forma(n, rng, forma, canales=2):
    """Ruido en redondo con el espectro que diga forma(f) (en amplitud). Sale con volumen eficaz 1."""
    f = frecuencias(n)
    g = np.nan_to_num(np.asarray(forma(np.maximum(f, 1e-6)), float))
    g[0] = 0
    x = np.empty((n, canales), np.float32)
    for c in range(canales):
        e = (rng.standard_normal(len(f)) + 1j * rng.standard_normal(len(f))) * g
        y = np.fft.irfft(e, n)
        x[:, c] = y / (y.std() + 1e-12)
    return x


def pendiente(db_por_octava, bajo=20.0, alto=20000.0, orden=2):
    """Una pendiente (−3 es ruido rosa, −6 café) entre dos frecuencias."""
    def forma(f):
        g = (f / 1000.0) ** (db_por_octava / 6.0206)
        return g / np.sqrt(1 + (bajo / f) ** (2 * orden)) / np.sqrt(1 + (f / alto) ** (2 * orden))
    return forma


def banda(centro, octavas):
    """Una loma redonda alrededor de una frecuencia."""
    return lambda f: np.exp(-0.5 * (np.log2(f / centro) / octavas) ** 2)


def suma(*formas):
    """formas: pares (volumen en dB, forma)."""
    return lambda f: np.sqrt(sum((db(v) * g(f)) ** 2 for v, g in formas))


def lento(n, rng, por_segundo, canales=1, piso=0.0):
    """Algo que va y viene despacio, en redondo, entre piso y 1."""
    x = con_forma(n, rng, lambda f: 1 / (1 + (f / por_segundo) ** 4), canales)
    x = 0.5 + 0.5 * np.tanh(x * 0.9)
    return (piso + (1 - piso) * x).astype(np.float32)


def filtra(x, forma):
    """Pasa x por una ecualización fija, en redondo y sin moverle el tiempo."""
    n = len(x)
    g = np.nan_to_num(np.asarray(forma(np.maximum(frecuencias(n), 1e-6)), float))[:, None]
    return np.fft.irfft(np.fft.rfft(x, axis=0) * g, n, axis=0).astype(np.float32)


def amansa(x, cresta=15.0, agudos=9.0):
    """Ningún golpecito asusta: lo que pasa de «cresta» dB sobre lo normal (o de «agudos», arriba de 1.5 kHz) baja un
    instante de volumen, sin recortarse. En redondo, como todo lo de aquí."""
    m = int(0.004 * SR)
    ventana = np.hanning(2 * m + 3)[1:-1]
    x = filtra(np.asarray(x, np.float32), lambda f: 1 / np.sqrt(1 + (f / 11000) ** 6))      # un chasquido no es una raya
    alto = filtra(x, lambda f: 1 / (1 + (1500 / f) ** 4))
    partes = [x - alto, alto]
    for _ in range(4):                                   # al bajar los picos baja también lo normal
        techo = np.sqrt(np.mean(np.square(partes[0] + partes[1])))
        for cual, tope in ((1, agudos), (0, cresta)):
            quien = partes[1] if cual else partes[0] + partes[1]
            pico = maximum_filter1d(np.abs(quien).max(1), 2 * m + 1, mode="wrap")
            g = convolve1d(np.minimum(1, techo * db(tope) / np.maximum(pico, 1e-9)), ventana / ventana.sum(), mode="wrap")[:, None].astype(np.float32)
            partes = [partes[0] if cual else partes[0] * g, partes[1] * g]
    return partes[0] + partes[1]


def doma(x, tope=10.0):
    """La espina con que empieza una cuerda pulsada (un milésimo de segundo) se oye como un tronido: aquí baja hasta
    quedar a «tope» dB de lo que canta la nota en su mejor momento."""
    m = int(0.003 * SR)
    ventana = np.hanning(2 * m + 3)[1:-1]
    x = np.asarray(x, np.float32)
    for _ in range(8):                                   # sin la espina, lo normal también baja
        normal = np.sqrt(uniform_filter1d((x ** 2).mean(1), int(0.08 * SR), mode="constant").max())
        pico = maximum_filter1d(np.abs(x).max(1), 2 * m + 1, mode="constant")
        if pico.max() <= normal * db(tope) * 1.01:
            break
        x = x * convolve1d(np.minimum(1, normal * db(tope) / np.maximum(pico, 1e-9)), ventana / ventana.sum(), mode="nearest")[:, None].astype(np.float32)
    return x


def en_redondo(x, ir):
    """x en un cuarto, con la cola dando la vuelta. ir: (m, 2) o (m, 1)."""
    n = len(x)
    y = np.zeros((n, ir.shape[1]))
    for i in range(0, len(ir), n):                       # si el eco dura más que la vuelta, se dobla
        y[: len(ir[i:i + n])] += ir[i:i + n]
    return np.fft.irfft(np.fft.rfft(x, axis=0) * np.fft.rfft(y, axis=0), n, axis=0).astype(np.float32)


def en_linea(x, ir):
    """x en un cuarto, con la cola completa después del final."""
    n = len(x) + len(ir) - 1
    m = 2 ** int(np.ceil(np.log2(n)))
    if x.ndim == 1:
        x = x[:, None]
    return np.fft.irfft(np.fft.rfft(x, m, axis=0) * np.fft.rfft(ir, m, axis=0), m, axis=0)[:n].astype(np.float32)


# ── Filtros que cambian ─────────────────────────────────────────────────────────────────────────

@njit(cache=True, fastmath=True)
def _estado(x, g, k, cual):
    """Filtro de variable de estado (A. Simper): se le puede mover el corte sin que truene."""
    a = b = 0.0
    y = np.empty_like(x)
    for i in range(len(x)):
        gi, ki = g[i], k[i]
        a1 = 1.0 / (1.0 + gi * (gi + ki))
        a2 = gi * a1
        a3 = gi * a2
        v3 = x[i] - b
        v1 = a1 * a + a2 * v3
        v2 = b + a2 * a + a3 * v3
        a = 2 * v1 - a
        b = 2 * v2 - b
        y[i] = v2 if cual == 0 else (v1 if cual == 1 else x[i] - ki * v1 - v2)
    return y


def corte(x, hz, q=0.707, cual="bajas"):
    """Deja pasar las bajas, la banda o las altas. hz y q pueden ser una curva."""
    m = {"bajas": 0, "banda": 1, "altas": 2}[cual]
    n = len(x)
    g = np.tan(np.pi * np.clip(np.broadcast_to(np.asarray(hz, float), n), 5, SR * 0.45) / SR)
    k = 1 / np.broadcast_to(np.asarray(q, float), n)
    x = np.asarray(x, float)
    if x.ndim == 1:
        return _estado(x, np.ascontiguousarray(g), np.ascontiguousarray(k), m)
    return np.stack([_estado(np.ascontiguousarray(x[:, c]), np.ascontiguousarray(g), np.ascontiguousarray(k), m) for c in range(x.shape[1])], 1)


# ── Golpes ──────────────────────────────────────────────────────────────────────────────────────

def golpes(n, rng, por_segundo, volumen=1.0, desparejo=1.0, ancho=1.0, ritmo=None):
    """Golpecitos al azar en redondo: (n, 2) casi todo en cero. desparejo: qué tan distintos son entre sí."""
    x = np.zeros((n, 2), np.float32)
    m = rng.poisson(por_segundo * n / SR)
    if ritmo is None:
        t = rng.integers(0, n, m)
    else:                                                # más seguido cuando ritmo es alto
        c = np.cumsum(np.asarray(ritmo, float).ravel())
        t = np.searchsorted(c, rng.random(m) * c[-1]).clip(0, n - 1)
    v = volumen * np.exp(rng.standard_normal(m) * desparejo) * rng.choice([-1, 1], m)
    p = 0.5 + 0.5 * ancho * (rng.random(m) * 2 - 1)
    np.add.at(x[:, 0], t, v * np.cos(p * np.pi / 2))
    np.add.at(x[:, 1], t, v * np.sin(p * np.pi / 2))
    return x


def chasquidos(n, rng, por_segundo, hz, dura, volumen=1.0, desparejo=1.0, ancho=1.0, ritmo=None, bandas=14):
    """Golpes de madera, lluvia o disco: cada uno con su tono (entre hz) y su duración (entre dura, en ms)."""
    y = np.zeros((n, 2), np.float32)
    m = int(0.25 * SR)
    t = np.arange(m) / SR
    for k in range(bandas):
        u = (k + rng.random()) / bandas
        f = hz[0] * (hz[1] / hz[0]) ** u
        d = dura[1] * (dura[0] / dura[1]) ** u * np.exp(0.35 * rng.standard_normal()) / 1000
        g = np.sin(TAU * f * t + rng.random() * 6) * np.exp(-t / d) * (1 - np.exp(-t * 9000))
        g += 0.35 * rng.standard_normal(m) * np.exp(-t / (d * 0.6))
        y += en_redondo(golpes(n, rng, por_segundo / bandas, volumen, desparejo, ancho, ritmo), (g / np.sqrt((g ** 2).sum()))[:, None])
    return y


# ── Cuartos ─────────────────────────────────────────────────────────────────────────────────────

def cuarto(semilla, dura=2.0, brillo=0.45, grave=1.15, antes=0.018, cerca=0.25, ancho=1.0, sube=0.0):
    """El eco de un lugar: cada octava se apaga a su paso, como en un cuarto de verdad.

    dura: segundos que tarda en callarse a 500 Hz. brillo: cuánto dura el agudo contra eso. grave: cuánto el bajo.
    antes: lo que tarda en llegar el primer eco. cerca: los rebotes sueltos del principio. sube: para que nazca despacio.
    """
    rng = azar(semilla)
    n = next_fast_len(int(SR * (dura * max(1.0, grave) * 1.15 + antes)))
    t = np.arange(n) / SR
    f = frecuencias(n)
    y = np.zeros((n, 2))
    centros = [62.5, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
    for c in range(2):
        e = np.fft.rfft(rng.standard_normal(n))
        for i, fc in enumerate(centros):
            o = np.log2(np.maximum(f, 1) / fc)
            g = np.sqrt(np.clip(1 - np.abs(o), 0, 1))
            if i == 0:
                g = np.where(f < fc, 1, g)
            if i == len(centros) - 1:
                g = np.where(f > fc, 1, g)
            k = np.log2(fc / 500)
            rt = dura * (grave ** (-k / 2) if k < 0 else brillo ** (k / 4))
            y[:, c] += np.fft.irfft(e * g, n) * 10 ** (-3 * t / rt)
    if sube:
        y *= (1 - np.exp(-t / sube))[:, None]
    # Los primeros rebotes, contados
    for _ in range(int(26 * cerca / 0.25) if cerca else 0):
        k = int((0.003 + 0.055 * rng.random() ** 1.3) * SR)
        p = rng.random()
        v = cerca * 9 * rng.choice([-1, 1]) * np.exp(-k / SR / 0.035)
        if k + 40 < n:
            h = np.hanning(9)
            y[k:k + 9, 0] += v * np.cos(p * np.pi / 2) * h
            y[k:k + 9, 1] += v * np.sin(p * np.pi / 2) * h
    medio = y.mean(1, keepdims=True)
    y = medio + (y - medio) * ancho
    y = np.vstack([np.zeros((int(antes * SR), 2)), y])[:n]
    y[-2400:] *= np.linspace(1, 0, 2400)[:, None]
    return (y / np.sqrt((y ** 2).sum(0).mean())).astype(np.float32)


# ── Volumen ─────────────────────────────────────────────────────────────────────────────────────

_K = None


def sonoridad(x):
    """Qué tan fuerte se oye, en LUFS (ITU-R BS.1770, con sus dos compuertas)."""
    global _K
    if _K is None:
        _K = (np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1.0, -1.69065929318241, 0.73248077421585]]),
              np.array([[1.0, -2.0, 1.0, 1.0, -1.99004745483398, 0.99007225036621]]))
    y = sosfilt(_K[1], sosfilt(_K[0], np.asarray(x, float), axis=0), axis=0)
    m, s = int(0.4 * SR), int(0.1 * SR)
    if len(y) < m:
        y = np.vstack([y, np.zeros((m - len(y), y.shape[1]))])
    c = np.vstack([np.zeros((1, y.shape[1])), np.cumsum(y ** 2, 0)])
    i = np.arange(0, len(y) - m + 1, s)
    z = ((c[i + m] - c[i]) / m).sum(1)
    L = -0.691 + 10 * np.log10(z + 1e-12)
    z = z[L > -70]
    if not len(z):
        return -99.0
    z = z[-0.691 + 10 * np.log10(z) > -0.691 + 10 * np.log10(z.mean()) - 10]
    return float(-0.691 + 10 * np.log10(z.mean()))


def a_volumen(x, lufs):
    return (np.asarray(x) * db(lufs - sonoridad(x))).astype(np.float32)


def pasa(x, bajo=None, alto=None, orden=2):
    """Un filtro común, en línea."""
    if bajo:
        x = sosfilt(butter(orden, bajo, "high", fs=SR, output="sos"), x, axis=0)
    if alto:
        x = sosfilt(butter(orden, alto, "low", fs=SR, output="sos"), x, axis=0)
    return x


def lado(mono, donde, separa=0.0):
    """Un sonido de un solo canal puesto en su lugar: −1 a la izquierda, 1 a la derecha."""
    p = (0.5 + 0.5 * donde) * np.pi / 2
    y = np.stack([mono * np.cos(p), mono * np.sin(p)], 1)
    d = int(abs(donde) * 0.0006 * SR) if separa == 0 else int(separa * SR)      # el oído de lejos lo oye un poquito después
    if d and donde:
        c = 0 if donde > 0 else 1
        y[:, c] = np.concatenate([np.zeros(d), y[:-d, c]])
    return y.astype(np.float32)
