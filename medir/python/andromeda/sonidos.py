"""Los sonidos de los ocho temas de Andromeda, hechos con síntesis, en cualquier tonalidad.

Cada tema está escrito en un tono mayor (CASA). Para afinarlo a una canción, cada nota se
traslada por el camino más corto y, si la canción está en menor, sus terceras, sextas y
séptimas bajan medio tono: el aviso suena como parte de la música. Los golpes, soplidos y
retumbos no son notas y se quedan como están.

Con esto se hicieron los sonidos de fábrica (assets/tema/sonidos.py) y con esto los vuelve a
hacer el Sistema afinado, en la carpeta personal. Escribe temas de sonido freedesktop:
<tema>/index.theme y <tema>/stereo/<evento>.oga. Solo usa numpy y libsndfile.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import ctypes
import math
import os
from pathlib import Path

import numpy as np

SR = 48000
# La, Do, Do, Do, Fa, La, Re y Sol
CASA = {"cosmico": 9, "cristal": 0, "metal": 0, "papel": 0, "lino": 5, "consola": 9, "mercury": 2, "mercuryclaro": 7}


# ── Afinar ───────────────────────────────────────────────────────────────────
def _nota(f):
    """(nota MIDI más cercana, a cuántas centésimas queda)."""
    n = 69 + 12 * math.log2(f / 440.0)
    return round(n), 100 * (n - round(n))


class Afinador:
    """Traslada las notas de un tema a otra tonalidad. Sin destino, las deja como están."""

    def __init__(self, casa=0, destino=None):
        self.casa, self.destino = casa, destino
        self.pasos = 0 if destino is None else (destino.nota - casa + 6) % 12 - 6          # de −6 a +5
        self.fino = 1.0 if destino is None else 2 ** (destino.centesimas / 1200)

    def __call__(self, f):
        if self.destino is None:
            return f
        nota, sobra = _nota(f)
        if abs(sobra) > 12:              # el metal no da una nota clara: se mueve entero, con todo y timbre
            return f * 2 ** (self.pasos / 12) * self.fino
        if self.destino.menor:
            nota += {4: -1, 9: -1, 11: -1}.get((nota - self.casa) % 12, 0)
        return 440.0 * 2 ** ((nota + self.pasos - 69) / 12) * self.fino

    def es_golpe(self, f, hasta):
        """Un tono que cae de una frecuencia cualquiera a otra es un golpe, no una nota."""
        return hasta is not None and (abs(_nota(f)[1]) > 12 or abs(_nota(hasta)[1]) > 12)


# ── Síntesis ─────────────────────────────────────────────────────────────────
def env(n, dur, vol, ataque):
    t = np.arange(n) / SR
    e = np.zeros(n)
    a = max(ataque, 0.001)
    m1 = t < a
    e[m1] = 0.0001 * (vol / 0.0001) ** (t[m1] / a)
    m2 = (t >= a) & (t < dur)
    e[m2] = vol * (0.0001 / vol) ** ((t[m2] - a) / max(dur - a, 1e-4))
    return e


def biquad(tipo, f, q):
    w = 2 * np.pi * min(f, SR * 0.45) / SR
    al = np.sin(w) / (2 * q)
    c = np.cos(w)
    if tipo == "lowpass":
        b = [(1 - c) / 2, 1 - c, (1 - c) / 2]
    elif tipo == "highpass":
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
    else:                                # pasabanda, con ganancia de pico de 0 dB
        b = [al, 0, -al]
    a = [1 + al, -2 * c, 1 - al]
    return np.array(b) / a[0], np.array(a) / a[0]


def filtrar(x, tipo, f0, q=0.7, f1=None, n_rampa=None):
    if f1 is None:
        # Fijo: se multiplica en frecuencia, con aire al final para lo que el filtro sigue sonando.
        b, a = biquad(tipo, f0, q)
        largo = 1 << math.ceil(math.log2(len(x) + 8192))
        z = np.exp(-2j * np.pi * np.fft.rfftfreq(largo))
        h = (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)
        return np.fft.irfft(np.fft.rfft(x, largo) * h, largo)[:len(x)]
    # Barrido: muestra por muestra, cambiando el filtro cada bloque.
    salida, z1, z2, bloque = np.empty_like(x), 0.0, 0.0, 64
    for i in range(0, len(x), bloque):
        f = f0 * (f1 / f0) ** min(1.0, i / max(n_rampa, 1))
        (b0, b1, b2), (_, a1, a2) = (v.tolist() for v in biquad(tipo, f, q))
        trozo = x[i:i + bloque].tolist()
        for k, v in enumerate(trozo):
            o = b0 * v + z1
            z1 = b1 * v - a1 * o + z2
            z2 = b2 * v - a2 * o
            trozo[k] = o
        salida[i:i + bloque] = trozo
    return salida


def onda(tipo, fase):
    if tipo == "sine":
        return np.sin(fase)
    # Formas con armónicos limitados, para que no suenen ásperas.
    salida = np.zeros_like(fase)
    for h in range(1, 40):
        if tipo in ("square", "triangle") and h % 2 == 0:
            continue
        if tipo == "square":
            amp = 4 / (np.pi * h)
        elif tipo == "triangle":
            amp = 8 / (np.pi ** 2 * h * h) * (-1) ** ((h - 1) // 2)
        else:
            amp = 2 / (np.pi * h) * (-1) ** (h + 1)
        salida += amp * np.sin(h * fase)
    return salida


class Mezcla:
    def __init__(self, dur, afinar=None):
        self.n = int(SR * (dur + 0.25))
        self.l, self.r = np.zeros(self.n), np.zeros(self.n)
        self.afinar = afinar or Afinador()
        self.azar = np.random.default_rng(440)

    def poner(self, x, n0, pan=0.0):
        n1 = min(self.n, n0 + len(x))
        x = x[:n1 - n0]
        self.l[n0:n1] += x * np.sqrt(1 - pan)
        self.r[n0:n1] += x * np.sqrt(1 + pan)

    def tono(self, f, t, dur, tipo="sine", vol=0.2, ataque=0.005, hasta=None, **mas):
        if not self.afinar.es_golpe(f, hasta):
            f, hasta = self.afinar(f), hasta and self.afinar(hasta)
        self._tono(f, t, dur, tipo, vol, ataque, hasta, **mas)

    def _tono(self, f, t, dur, tipo="sine", vol=0.2, ataque=0.005, hasta=None, rampa=None, detune=0,
              vibrato=None, filtro=None, corte=2000, q=0.7, corte_hasta=None, pan=0.0):
        n = int(SR * (dur + 0.05))
        tt = np.arange(n) / SR
        corrida = 2 ** (detune / 1200)
        f *= corrida
        if hasta:
            rp = rampa or dur
            frec = np.where(tt < rp, f * (hasta * corrida / f) ** (tt / rp), hasta * corrida)
        else:
            frec = np.full(n, f)
        if vibrato:
            frec = frec + vibrato[1] * (1 / vibrato[1]) ** (np.minimum(tt, dur) / dur) * np.sin(2 * np.pi * vibrato[0] * tt)
        x = onda(tipo, 2 * np.pi * np.cumsum(frec) / SR)
        if filtro:
            x = filtrar(x, filtro, corte, q, corte_hasta, int(SR * dur * 0.75) if corte_hasta else None)
        self.poner(x * env(n, dur, vol, ataque), int(SR * t), pan)

    def ruido(self, t, dur, filtro="bandpass", corte=2000, q=1.0, hasta=None, vol=0.2, ataque=0.003, pan=0.0):
        n = int(SR * (dur + 0.02))
        x = filtrar(self.azar.uniform(-1, 1, n), filtro, corte, q, hasta, n if hasta else None)
        self.poner(x * env(n, dur, vol, ataque), int(SR * t), pan)

    def campana(self, f, t, dur, vol=0.14, parciales=(1, 2.76, 5.4), pan=0.0):
        f = self.afinar(f)
        for i, p in enumerate(parciales):
            self._tono(f * p, t, dur / (1 + i * 0.8), vol=vol / (1 + i * 1.6), ataque=0.002, pan=pan)

    def madera(self, f, t, vol=0.22, pan=0.0):
        f = self.afinar(f)
        self._tono(f, t, 0.45, vol=vol, ataque=0.002, pan=pan)
        self._tono(f * 3.93, t, 0.08, vol=vol * 0.35, ataque=0.001, pan=pan)

    def cuenco(self, f, t, dur, vol=0.12, pan=0.0):
        """Un cuenco de metal: dos voces casi iguales que laten entre sí, y arriba el canto del borde."""
        f = self.afinar(f)
        for i, (p, fuerza) in enumerate(((1, 1), (2.71, .42), (5.18, .15))):
            for corre, lado in ((-3.5, -.35), (3.5, .35)):
                self._tono(f * p, t, dur / (1 + i * .9), vol=vol * fuerza * .55, ataque=.006, detune=corre, pan=max(-1, min(1, pan + lado)))

    def cuerda(self, f, t, dur=1.2, vol=0.13, pan=0.0):
        """Una cuerda de arpa: el tirón, y la nota que se va volviendo redonda."""
        f = self.afinar(f)
        self._tono(f, t, dur, "triangle", vol, .003, pan=pan)
        self._tono(f * 2, t, dur * .45, vol=vol * .34, ataque=.002, pan=pan)
        self._tono(f * 3, t, dur * .22, vol=vol * .16, ataque=.002, pan=pan)

    def final(self):
        st = np.stack([self.l, self.r], axis=1)
        st = np.tanh(st * 1.6) / 1.6     # compresión suave
        st = st / (np.max(np.abs(st)) or 1) * 0.6
        # Sin el silencio del final, y con un desvanecimiento corto para que no haga clic.
        suena = np.where(np.max(np.abs(st), axis=1) > 1e-3)[0]
        st = st[:min(suena[-1] + int(SR * 0.05) if len(suena) else len(st), len(st))]
        cola = min(len(st), int(SR * 0.02))
        st[-cola:] *= np.linspace(1, 0, cola)[:, None]
        return st


# ── Recetas ──────────────────────────────────────────────────────────────────
def receta(tema, evento, tono=None):
    """El sonido de un evento, en estéreo (de −1 a 1). tono: un Tono de afinado.py, o None (como viene de fábrica)."""
    m = Mezcla(3.2, Afinador(CASA[tema], tono))
    T, R = m.tono, m.ruido
    if tema == "cosmico":
        if evento == "encender":
            for i, f in enumerate([220, 329.63, 554.37, 880]):
                T(f, i * 0.12, 2.6, "triangle" if i < 2 else "sine", 0.08, 0.5, detune=-6, pan=-0.3 + i * 0.2)
                T(f, i * 0.12, 2.6, "sine", 0.05, 0.5, detune=7, pan=0.3 - i * 0.2)
            R(0, 1.6, corte=300, hasta=3000, q=1.2, vol=0.05, ataque=0.6)
        elif evento == "apagar":
            for i, f in enumerate([880, 554.37, 329.63, 220]):
                T(f, i * 0.1, 1.5, "triangle" if i > 1 else "sine", 0.07, 0.08, detune=-5)
            R(0, 1.0, corte=2500, hasta=300, q=1.2, vol=0.04, ataque=0.2)
        elif evento == "notificacion":
            m.campana(987.77, 0, 1.1, 0.12, pan=-0.15); m.campana(1318.51, 0.14, 1.4, 0.12, pan=0.15)
        elif evento == "aviso":
            m.campana(1174.66, 0, 0.9, 0.11); T(587.33, 0.02, 0.5, "triangle", 0.08, 0.01)
        elif evento == "error":
            T(293.66, 0, 0.28, "triangle", 0.16, filtro="lowpass", corte=900)
            T(220, 0.16, 0.4, "triangle", 0.16, filtro="lowpass", corte=700)
        elif evento in ("volumen", "campana"):
            T(1760, 0, 0.07, vol=0.12); R(0, 0.02, "highpass", 4000, vol=0.05)
        elif evento == "conectar":
            m.campana(1318.51, 0, 0.6, 0.1); m.campana(1975.53, 0.09, 0.8, 0.1)
        elif evento == "desconectar":
            m.campana(1975.53, 0, 0.6, 0.1); m.campana(1318.51, 0.09, 0.8, 0.1)
    elif tema == "cristal":
        if evento == "encender":
            for i, f in enumerate([1046.5, 1318.51, 1567.98, 2093]):
                m.campana(f, i * 0.09, 1.3, 0.1, (1, 2.76, 5.4, 8.9), pan=-0.4 + i * 0.27)
            R(0.3, 0.9, "highpass", 7000, vol=0.02, ataque=0.3)
        elif evento == "apagar":
            for i, f in enumerate([2093, 1567.98, 1318.51, 1046.5]):
                m.campana(f, i * 0.09, 1.1, 0.09, (1, 2.76, 5.4), pan=0.4 - i * 0.27)
        elif evento == "notificacion":
            m.campana(1567.98, 0, 1.5, 0.14, (1, 2.76, 5.4, 8.9))
        elif evento == "aviso":
            m.campana(1396.91, 0, 0.9, 0.11, (1, 2.76, 5.4))
        elif evento == "error":
            for d in (0, 0.18):
                m.campana(1318.51, d, 0.5, 0.09); m.campana(1396.91, d, 0.5, 0.09)
        elif evento in ("volumen", "campana"):
            m.campana(2637, 0, 0.25, 0.08, (1, 2.76))
        elif evento == "conectar":
            m.campana(1567.98, 0, 0.5, 0.1, (1, 2.76)); m.campana(2093, 0.08, 0.7, 0.1, (1, 2.76))
        elif evento == "desconectar":
            m.campana(2093, 0, 0.5, 0.1, (1, 2.76)); m.campana(1567.98, 0.08, 0.7, 0.1, (1, 2.76))
    elif tema == "metal":
        if evento == "encender":
            R(0, 0.12, corte=3200, q=6, vol=0.18)
            T(1180, 0, 0.5, vol=0.06); T(2950, 0, 0.35, vol=0.04)
            T(320, 0.12, 0.7, vol=0.1, vibrato=(28, 60))
            T(110, 0.5, 0.35, vol=0.2, hasta=60, rampa=0.3)
        elif evento == "apagar":
            T(320, 0, 0.6, vol=0.1, vibrato=(22, 50))
            R(0.35, 0.1, corte=2600, q=5, vol=0.15); T(90, 0.38, 0.3, vol=0.18, hasta=55, rampa=0.25)
        elif evento == "notificacion":
            R(0, 0.025, "highpass", 2500, vol=0.16); R(0.06, 0.025, "highpass", 2500, vol=0.14)
            T(2093, 0.08, 0.5, vol=0.06); T(5023, 0.08, 0.3, vol=0.025)
        elif evento == "aviso":
            R(0, 0.03, "highpass", 2200, vol=0.15); T(1760, 0.02, 0.45, vol=0.06)
        elif evento == "error":
            T(180, 0, 0.6, vol=0.16, vibrato=(16, 55)); R(0, 0.05, corte=1800, q=4, vol=0.1)
        elif evento in ("volumen", "campana"):
            R(0, 0.018, "highpass", 3500, vol=0.18); T(3100, 0, 0.06, vol=0.04)
        elif evento == "conectar":
            R(0, 0.02, "highpass", 3000, vol=0.15); T(1567.98, 0.02, 0.3, vol=0.05); T(2349.32, 0.1, 0.35, vol=0.05)
        elif evento == "desconectar":
            R(0, 0.02, "highpass", 3000, vol=0.15); T(2349.32, 0.02, 0.3, vol=0.05); T(1567.98, 0.1, 0.35, vol=0.05)
    elif tema == "papel":
        if evento == "encender":
            R(0, 0.35, corte=2600, q=0.8, vol=0.09, ataque=0.05)
            T(120, 0.32, 0.25, vol=0.26, hasta=55, rampa=0.18); R(0.32, 0.12, "lowpass", 500, vol=0.14)
            for i, f in enumerate([523.25, 659.25, 783.99]):
                m.madera(f, 0.6 + i * 0.07, 0.16, pan=-0.3 + i * 0.3)
        elif evento == "apagar":
            for i, f in enumerate([783.99, 659.25, 523.25]):
                m.madera(f, i * 0.08, 0.15, pan=0.3 - i * 0.3)
            R(0.3, 0.3, corte=2200, q=0.8, vol=0.07, ataque=0.05)
        elif evento == "notificacion":
            m.madera(783.99, 0); m.madera(1046.5, 0.13)
        elif evento == "aviso":
            m.madera(698.46, 0, 0.2)
        elif evento == "error":
            for d in (0, 0.16):
                T(160, d, 0.16, vol=0.24, hasta=120, rampa=0.1); R(d, 0.06, "lowpass", 900, vol=0.12)
        elif evento in ("volumen", "campana"):
            R(0, 0.012, corte=5200, q=2, vol=0.14)
        elif evento == "conectar":
            m.madera(659.25, 0, 0.17); m.madera(987.77, 0.09, 0.17)
        elif evento == "desconectar":
            m.madera(987.77, 0, 0.17); m.madera(659.25, 0.09, 0.17)
    elif tema == "lino":
        if evento == "encender":
            R(0, 0.1, "lowpass", 250, vol=0.12)
            for i, f in enumerate([174.61, 220, 261.63, 329.63]):
                T(f, 0, 2.0, "triangle", 0.07, 0.25, pan=-0.3 + i * 0.2)
            T(349.23, 0.2, 1.6, "sawtooth", 0.025, 0.4, filtro="lowpass", corte=1200)
        elif evento == "apagar":
            for i, f in enumerate([329.63, 261.63, 220, 174.61]):
                T(f, i * 0.09, 1.3, "triangle", 0.07, 0.03)
            R(0.4, 0.12, "lowpass", 250, vol=0.1)
        elif evento == "notificacion":
            T(2000, 0, 0.03, "square", 0.05, filtro="highpass", corte=1500)
            T(523.25, 0.03, 0.6, "triangle", 0.14, 0.01); T(698.46, 0.17, 0.8, "triangle", 0.14, 0.01)
        elif evento == "aviso":
            T(2000, 0, 0.03, "square", 0.05, filtro="highpass", corte=1500); T(622.25, 0.03, 0.7, "triangle", 0.13, 0.01)
        elif evento == "error":
            R(0, 0.2, "lowpass", 220, vol=0.2); T(100, 0, 0.25, vol=0.18, hasta=70, rampa=0.2)
        elif evento in ("volumen", "campana"):
            R(0, 0.03, "lowpass", 1200, vol=0.12); T(880, 0, 0.05, "triangle", 0.05)
        elif evento == "conectar":
            T(440, 0, 0.4, "triangle", 0.12, 0.01); T(659.25, 0.1, 0.5, "triangle", 0.12, 0.01)
        elif evento == "desconectar":
            T(659.25, 0, 0.4, "triangle", 0.12, 0.01); T(440, 0.1, 0.5, "triangle", 0.12, 0.01)
    elif tema == "consola":
        if evento == "encender":
            for f in (110, 164.81, 220):
                T(f, 0, 1.6, "sawtooth", 0.05, 0.05, detune=-8, filtro="lowpass", corte=200, corte_hasta=5000, q=6, pan=-0.4)
                T(f, 0, 1.6, "sawtooth", 0.05, 0.05, detune=8, filtro="lowpass", corte=200, corte_hasta=5000, q=6, pan=0.4)
            T(55, 0, 1.5, vol=0.12, ataque=0.3)
            for i, f in enumerate([440, 554.37, 659.25, 880]):
                T(f, 1.0 + i * 0.07, 0.12, "square", 0.05, filtro="lowpass", corte=4000, pan=-0.3 + i * 0.2)
        elif evento == "apagar":
            for f in (220, 164.81, 110):
                T(f, 0, 1.0, "sawtooth", 0.05, 0.02, filtro="lowpass", corte=4000, corte_hasta=150, q=6)
            T(55, 0, 0.9, vol=0.1, ataque=0.05)
        elif evento == "notificacion":
            for i, f in enumerate([659.25, 830.61, 987.77]):
                T(f, i * 0.06, 0.12, "square", 0.06, filtro="lowpass", corte=4500, pan=-0.2 + i * 0.2)
            T(1318.51, 0.18, 0.3, vol=0.06)
        elif evento == "aviso":
            T(880, 0, 0.1, "square", 0.06, filtro="lowpass", corte=4000); T(880, 0.14, 0.1, "square", 0.06, filtro="lowpass", corte=4000)
        elif evento == "error":
            T(220, 0, 0.35, "square", 0.07, hasta=146.83, rampa=0.3, filtro="lowpass", corte=1400)
            T(110, 0, 0.35, "sawtooth", 0.05, hasta=73.42, rampa=0.3, filtro="lowpass", corte=900)
        elif evento in ("volumen", "campana"):
            T(1500, 0, 0.04, "square", 0.05, filtro="lowpass", corte=5000)
        elif evento == "conectar":
            T(659.25, 0, 0.1, "square", 0.06, filtro="lowpass", corte=4500); T(987.77, 0.08, 0.14, "square", 0.06, filtro="lowpass", corte=4500)
        elif evento == "desconectar":
            T(987.77, 0, 0.1, "square", 0.06, filtro="lowpass", corte=4500); T(659.25, 0.08, 0.14, "square", 0.06, filtro="lowpass", corte=4500)
    elif tema == "mercury":                          # un cuenco que canta y gotas de azogue
        gota = lambda t, vol=.10, pan=0.0: T(905, t, .10, vol=vol, ataque=.004, hasta=1810, rampa=.055, pan=pan)
        if evento == "encender":
            gota(0, .10)
            m.cuenco(146.83, .10, 3.0, .15)
            for i, f in enumerate([440, 587.33, 739.99, 880]):
                m.cuenco(f, .34 + i * .15, 1.9, .060, pan=-.3 + i * .2)
        elif evento == "apagar":
            for i, f in enumerate([880, 739.99, 587.33, 440]):
                m.cuenco(f, i * .11, 1.2, .060, pan=.3 - i * .2)
            m.cuenco(146.83, .36, 1.7, .13)
        elif evento == "notificacion":
            gota(0)
            m.cuenco(880, .05, 1.1, .10, pan=-.1)
            m.cuenco(1174.66, .19, 1.5, .10, pan=.1)
        elif evento == "aviso":
            m.cuenco(739.99, 0, 1.2, .12)
            T(293.66, .01, .6, "triangle", .06, .01)
        elif evento == "error":
            T(146.83, 0, .34, "triangle", .17, filtro="lowpass", corte=720)
            T(138.59, .17, .5, "triangle", .17, filtro="lowpass", corte=640)
        elif evento in ("volumen", "campana"):
            gota(0, .11)
        elif evento == "conectar":
            m.cuenco(880, 0, .6, .10)
            m.cuenco(1318.51, .09, .9, .10)
        elif evento == "desconectar":
            m.cuenco(1318.51, 0, .6, .10)
            m.cuenco(880, .09, .9, .10)
    elif tema == "mercuryclaro":                     # un arpa y campanillas de oro
        oro = (1, 2.01, 3.02, 4.17)
        if evento == "encender":
            for i, f in enumerate([196, 293.66, 392, 493.88, 587.33, 783.99, 987.77]):
                m.cuerda(f, i * .085, 1.9, .10, pan=-.45 + i * .15)
            m.campana(1567.98, .68, 1.7, .07, oro)
        elif evento == "apagar":
            for i, f in enumerate([987.77, 783.99, 587.33, 493.88, 392, 293.66, 196]):
                m.cuerda(f, i * .075, 1.4, .10, pan=.45 - i * .15)
        elif evento == "notificacion":
            m.cuerda(587.33, 0, 1.0, .12, pan=-.15)
            m.cuerda(783.99, .10, 1.2, .12, pan=.05)
            m.campana(1567.98, .20, 1.3, .075, oro, pan=.2)
        elif evento == "aviso":
            m.cuerda(493.88, 0, 1.1, .13)
            m.cuerda(739.99, .02, 1.0, .09)
        elif evento == "error":
            m.cuerda(196, 0, .7, .17)
            m.cuerda(185, .16, .9, .17)
        elif evento in ("volumen", "campana"):
            m.campana(1567.98, 0, .22, .08, oro[:2])
        elif evento == "conectar":
            m.cuerda(587.33, 0, .7, .12)
            m.cuerda(880, .09, .9, .12)
        elif evento == "desconectar":
            m.cuerda(880, 0, .7, .12)
            m.cuerda(587.33, .09, .9, .12)
    return m.final()


TEMAS = {
    "cosmico": ("Andromeda cósmico", "Andromeda Cosmic", "Pads y campanas de vidrio", "Pads and glass bells"),
    "cristal": ("Andromeda: Cristal brillante", "Andromeda: Glossy Glass", "Campanas de cristal", "Crystal bells"),
    "metal": ("Andromeda: Metal y tela", "Andromeda: Metal and Cloth", "Aluminio y resortes", "Aluminum and springs"),
    "papel": ("Andromeda: Cuero y papel", "Andromeda: Leather and Paper", "Papel, un sello y madera", "Paper, a stamp and wood"),
    "lino": ("Andromeda: Cuero y lino", "Andromeda: Leather and Linen", "Latón, tela y cuero", "Brass, cloth and leather"),
    "consola": ("Andromeda: Consola luminosa", "Andromeda: Glowing Console", "Sintetizador y barridos", "Synth and sweeps"),
    "mercury": ("Andromeda: Mercury oscuro", "Andromeda: Mercury Dark", "Un cuenco y gotas de azogue", "A singing bowl and drops of quicksilver"),
    "mercuryclaro": ("Andromeda: Mercury claro", "Andromeda: Mercury Light", "Arpa y campanillas de oro", "Harp and little golden bells"),
}
# Evento de la receta → nombres del estándar freedesktop que lo usan
EVENTOS = {
    "encender": ["desktop-login", "service-login"],
    "apagar": ["desktop-logout", "service-logout"],
    "notificacion": ["message-new-instant", "message-new-email", "dialog-information", "message", "window-attention"],
    "aviso": ["dialog-warning", "battery-low", "power-unplug"],
    "error": ["dialog-error", "battery-caution", "suspend-error"],
    "volumen": ["audio-volume-change"],
    "campana": ["bell", "bell-window-system"],
    "conectar": ["device-added", "power-plug"],
    "desconectar": ["device-removed"],
}


# ── Escribir ─────────────────────────────────────────────────────────────────
class _Informe(ctypes.Structure):
    _fields_ = [("frames", ctypes.c_int64), ("samplerate", ctypes.c_int), ("channels", ctypes.c_int),
                ("format", ctypes.c_int), ("sections", ctypes.c_int), ("seekable", ctypes.c_int)]


_OGG_VORBIS, _ESCRIBIR, _CALIDAD = 0x200000 | 0x0060, 0x20, 0x1300


def guardar_oga(audio, ruta, titulo=""):
    """Escribe un .oga (Ogg Vorbis) de un solo movimiento: quien lo lea ve el viejo o el nuevo."""
    lib = ctypes.CDLL("libsndfile.so.1")
    lib.sf_open.restype = ctypes.c_void_p
    lib.sf_open.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.POINTER(_Informe)]
    lib.sf_writef_float.restype = ctypes.c_int64
    lib.sf_writef_float.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64]
    lib.sf_command.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    lib.sf_set_string.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p]
    lib.sf_close.argtypes = [ctypes.c_void_p]
    datos = np.ascontiguousarray(audio, np.float32)
    ruta = Path(ruta)
    temporal = ruta.with_name(f".{ruta.name}.{os.getpid()}")
    archivo = lib.sf_open(os.fsencode(temporal), _ESCRIBIR, ctypes.byref(_Informe(0, SR, datos.shape[1], _OGG_VORBIS, 0, 0)))
    if not archivo:
        raise OSError(f"libsndfile no pudo escribir {temporal}")
    calidad = ctypes.c_double(0.5)
    lib.sf_command(archivo, _CALIDAD, ctypes.byref(calidad), ctypes.sizeof(calidad))
    for clave, valor in ((1, titulo), (4, "Andromeda Linux")):
        lib.sf_set_string(archivo, clave, valor.encode())
    # De a poco: entregarlo todo junto desborda al codificador.
    escrito = 0
    for i in range(0, len(datos), 4096):
        trozo = datos[i:i + 4096]
        escrito += lib.sf_writef_float(archivo, trozo.ctypes.data, len(trozo))
    if lib.sf_close(archivo) or escrito != len(datos):
        temporal.unlink(missing_ok=True)
        raise OSError(f"no se pudo escribir completo {ruta}")
    os.replace(temporal, ruta)


def indice(tema):
    """El index.theme de un tema."""
    es, en, desc_es, desc_en = TEMAS[tema]
    return (f"[Sound Theme]\nName={en}\nName[es]={es}\nComment={desc_en}, by Andromeda Linux\nComment[es]={desc_es}, de Andromeda Linux\n"
            "Inherits=ocean,freedesktop\nDirectories=stereo\n\n[stereo]\nOutputProfile=stereo\n")


def escribir_tema(tema, destino, tono=None, avisar=None):
    """Hace los sonidos de un tema en destino/andromeda-TEMA. avisar(evento) se llama al terminar cada uno."""
    carpeta = Path(destino) / f"andromeda-{tema}" / "stereo"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta.parent / "index.theme").write_text(indice(tema), encoding="utf-8")
    # Primero los que más se oyen: el de los avisos queda listo en un instante.
    for evento in sorted(EVENTOS, key=lambda e: e in ("encender", "apagar")):
        nombres = EVENTOS[evento]
        guardar_oga(receta(tema, evento, tono), carpeta / f"{nombres[0]}.oga", f"{TEMAS[tema][0]}: {nombres[0]}")
        for otro in nombres[1:]:
            enlace = carpeta / f"{otro}.oga"
            if not enlace.is_symlink():
                enlace.unlink(missing_ok=True)
                enlace.symlink_to(f"{nombres[0]}.oga")
        if avisar:
            avisar(evento)
