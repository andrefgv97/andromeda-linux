"""«Dos millones de años», un vals de Sudo.

La luz de Andrómeda que ves hoy salió de allá hace unos dos millones y medio de años. Este programa toca la canción: hace cada pista
por separado, y la canción es la suma exacta de todas. Con --midi escribe además las notas.

    python3 cancion.py CARPETA [CARPETA_DE_INSTRUMENTOS]

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import struct
import sys
import wave
from pathlib import Path

sys.path.insert(0, sys.argv[2] if len(sys.argv) > 2 else str(Path(__file__).resolve().parent))

import numpy as np

from instrumentos import CAJA_GUITARRA, _lomas, _llega, cajita, conjunto, guitarra, modal, pulsada
from materia import SR, TAU, azar, con_forma, cuarto, db, en_linea, lado, nota, pasa, suave

TEMPO, COMPASES = 108, 26
PULSO = 60 / TEMPO
azar_mano = azar(1997)

# ── La partitura: acorde de cada compás (bajo, notas) y melodía (nota, pulsos) ──────────────────
A = [(36, [51, 55, 60]), (44, [51, 56, 60]), (39, [55, 58, 63]), (46, [53, 58, 62]), (36, [51, 55, 60]), (44, [51, 56, 60]), (41, [56, 60, 63]), (43, [53, 59, 62])]
B = [(44, [51, 56, 60]), (46, [53, 58, 62]), (48, [51, 55, 60]), (43, [51, 55, 58]), (44, [51, 56, 60]), (41, [53, 56, 60]), (43, [53, 59, 62]), (36, [51, 55, 60])]
FIN = [(44, [51, 56, 60]), (46, [53, 58, 62]), (48, [51, 55, 60]), (39, [55, 58, 63]), (44, [51, 56, 60]), (41, [53, 56, 60]), (43, [53, 59, 62]), (43, [53, 59, 62]), (36, [51, 55, 60]), (36, [51, 55, 60])]
ACORDES = A + B + FIN

IDA = [[(67, 1), (72, 1), (75, 1)], [(74, 2), (72, 1)], [(70, 2), (67, 1)], [(65, 3)], [(67, 1), (72, 1), (75, 1)], [(79, 2), (77, 1)], [(75, 1), (74, 1), (72, 1)], [(74, 3)]]
VUELTA = [[(75, 1.5), (74, .5), (72, 1)], [(74, 2), (77, 1)], [(75, 1.5), (74, .5), (72, 1)], [(67, 2), (70, 1)], [(72, 1), (74, 1), (75, 1)], [(77, 2), (75, 1)], [(74, 1), (71, 1), (74, 1)], [(72, 3)]]
CIERRE = [[(75, 1.5), (74, .5), (72, 1)], [(77, 2), (74, 1)], [(79, 1.5), (77, .5), (75, 1)], [(82, 2), (79, 1)], [(80, 1), (79, 1), (75, 1)], [(77, 2), (75, 1)], [(74, 3)], [(71, 1), (74, 1), (77, 1)], [(72, 3)], []]

# Se va frenando en los últimos compases, como cuerda que se acaba
DURA = [3 * PULSO * (1 + 0.012 * (c % 8 == 7) + max(0, c - 21) * 0.09) for c in range(COMPASES)]
EMPIEZA = np.concatenate([[0.12], 0.12 + np.cumsum(DURA)])
LARGO = int((EMPIEZA[-1] + 1.3) * SR)
NOTAS = {}                                                     # para el MIDI: pista → [(segundo, dura, nota, fuerza)]


def cuando(compas, pulso):
    return EMPIEZA[compas] + pulso * DURA[compas] / 3


def pon(y, x, t):
    i = int(t * SR)
    n = min(len(x), len(y) - i)
    if n > 0:
        y[i:i + n] += x[:n]


def toca(pista, y, instrumento, midi, fuerza, t, pisa, suelta=None, **mas):
    """Una nota con el pulso de una mano: ni en el mismo instante ni con la misma fuerza."""
    fuerza = float(np.clip(fuerza + 0.05 * azar_mano.standard_normal(), 0.05, 1))
    x = np.array(instrumento(midi, fuerza, **mas), dtype=np.float64)
    if suelta is not None:                                     # el dedo se levanta
        k = int((pisa + suelta) * SR)
        if k < len(x):
            m = int(suelta * SR)
            x = x[:k]
            x[-m:] *= (np.cos(np.linspace(0, np.pi / 2, m)) ** 2)[:, None]
    NOTAS.setdefault(pista, []).append((t, pisa, int(midi), fuerza))
    pon(y, x, max(0.0, t + 0.006 * azar_mano.standard_normal()))


# ── Los que no estaban en la orquesta ───────────────────────────────────────────────────────────

def contrabajo(midi, fuerza=0.5, dura=3.2):
    y = pulsada(midi, fuerza, dura, 3.4, 0.62, 0.30, 0.35, [(62, 0.07, 1.1), (110, 0.06, 1.0), (205, 0.03, 0.6), (420, 0.02, 0.4)], "contrabajo", 0.05, 0.22)
    y = np.tanh(1.9 * y) / 1.9                                 # un poco de calor, para que también se oiga en la bocina de un teléfono
    return _llega(pasa(y, 34, 2600))


def electrica(midi, fuerza=0.5, dura=3.0):
    """Una guitarra eléctrica: la cuerda, su pastilla del mástil, un bulbo tibio y el dedo que tiembla."""
    x = pulsada(midi, fuerza, dura, 5.5, 0.20, 0.17, 0.75, [(140, 0.02, 0.2), (320, 0.015, 0.15)], "electrica", 0.0, 0.0).mean(1).astype(np.float64)
    t = np.arange(len(x)) / SR
    d = int(SR / nota(midi) * 0.22)                            # la pastilla oye la cuerda en un solo punto: hay armónicos que no le llegan
    x = x - 0.75 * np.concatenate([np.zeros(d), x[:-d]])
    vaiven = 0.00021 * np.sin(TAU * 5.4 * t) * suave(0.28, 0.75, t)
    x = np.interp(t - 0.0004 - vaiven, t, x)
    x = np.tanh(3.4 * x / (abs(x).max() + 1e-9)) * (1 - np.exp(-t / 0.002))
    x = pasa(pasa(x, 120, None), None, 3600)
    x *= 1 - 0.22 * (0.5 + 0.5 * np.sin(TAU * TEMPO / 60 * 2 * t))
    return _llega(lado(x / abs(x).max(), 0.0) * (0.4 + 0.6 * fuerza))


def coro_corto(midi, fuerza, dura):
    return conjunto(midi, fuerza, dura, 0.7, 1.1, 9, 8.0, (4.9, 14), "coro", 1500 + 700 * fuerza, _lomas((330, 0.22, 2.2), (760, 0.22, 0.9), (2400, 0.2, 0.18), (3300, 0.2, 0.10)))


def madera(hz, fuerza, cual="toc"):
    """Toc: los nudillos en una muñeca de madera."""
    modos = [(1, 1, 0.055), (1.62, 0.7, 0.04), (2.91, 0.5, 0.022), (4.62, 0.35, 0.012), (8.2, 0.2, 0.006)]
    return modal(69 + 12 * np.log2(hz / 440), modos, 0.5, cual, 0.0004, 0.25, 0.25) * (0.3 + 0.7 * fuerza)


def tambor(fuerza):
    t = np.arange(int(0.6 * SR)) / SR
    f = 58 + 46 * np.exp(-t / 0.028)
    x = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / 0.16) + 0.35 * np.sin(TAU * np.cumsum(f * 1.59) / SR) * np.exp(-t / 0.06)
    x += 0.10 * pasa(azar(3).standard_normal(len(t)), 300, 1800) * np.exp(-t / 0.012)
    return _llega(lado(x * (1 - np.exp(-t / 0.0012)), 0.0) * (0.4 + 0.6 * fuerza))


def escobilla(fuerza, dura=0.22, semilla=0):
    n = int(dura * SR)
    u = np.linspace(0, 1, n)
    x = con_forma(n, azar(70 + semilla), lambda f: np.exp(-0.5 * (np.log2(np.maximum(f, 1) / 4200) / 0.9) ** 2))
    x = x / abs(x).max() * (np.minimum(1, u / 0.12) * (1 - u) ** 1.7)[:, None]
    return x * (0.3 + 0.7 * fuerza)


# ── Quién toca qué ──────────────────────────────────────────────────────────────────────────────

def pistas():
    vacia = lambda: np.zeros((LARGO, 2))
    p = {k: vacia() for k in ("Maderas y tambor", "Contrabajo", "Guitarra", "Guitarra eléctrica", "Cajita de música", "Coro")}
    y = p["Cajita de música"]
    for c, frase in enumerate(IDA):
        b = 0
        for m, d in frase:
            toca("Cajita de música", y, cajita, m + 12, .78 if b == 0 else .62, cuando(c, b), d * PULSO, dura=3.4)
            b += d
    for c in range(8, 24):                                     # después contesta, en los huecos
        notas = ACORDES[c][1]
        figura = [(1.5, notas[0] + 24), (2, notas[1] + 24), (2.5, notas[2] + 24)] if c % 2 == 0 else [(1, notas[2] + 24), (2, notas[1] + 24)]
        for b, m in figura:
            toca("Cajita de música", y, cajita, m + (12 if c >= 16 and b == 2.5 else 0), .42, cuando(c, b), .5, dura=2.8)
    for b, m in ((0, 79), (1, 84), (2, 87)):                   # y al final se queda sola, con la primera frase
        toca("Cajita de música", y, cajita, m, .6 - .1 * b, cuando(24, b), .5, dura=3.4)
    toca("Cajita de música", y, cajita, 96, .5, cuando(25, 0.4), 1.5, dura=3.4)

    y = p["Guitarra"]
    for c in range(1, COMPASES):
        bajo, n = ACORDES[c]
        if c < 24:
            for b, m, f in ((0, bajo + 12, .62), (.5, n[0], .36), (1, n[1], .42), (1.5, n[2], .46), (2, n[1], .38), (2.5, n[0], .32)):
                toca("Guitarra", y, guitarra, m, f + (.08 if c >= 16 else 0), cuando(c, b), (3 - b) * PULSO, .25, dura=4.0)
        elif c == 24:
            for k, m in enumerate((48, 55, 60, 63, 67, 74)):   # el último acorde, rasgueado despacio
                toca("Guitarra", y, guitarra, m, .5, cuando(c, .07 * k), 5, dura=6.0)

    y = p["Contrabajo"]
    for c in range(8, 25):
        bajo = ACORDES[c][0]
        bajo = bajo - 12 if bajo >= 43 else bajo
        toca("Contrabajo", y, contrabajo, bajo, .72, cuando(c, 0), (2.7 if c < 24 else 5) * PULSO, .15)
        if c % 4 == 3 and c < 23:                              # camina hacia el siguiente
            sigue = ACORDES[c + 1][0]
            sigue = sigue - 12 if sigue >= 43 else sigue
            toca("Contrabajo", y, contrabajo, sigue + (2 if sigue < bajo else -1), .5, cuando(c, 2), .9 * PULSO, .1)

    y = p["Guitarra eléctrica"]
    for i, frase in enumerate(VUELTA + CIERRE):
        c, b = 8 + i, 0
        for m, d in frase:
            toca("Guitarra eléctrica", y, electrica, m - (0 if i >= 8 else 12), .72 if b == 0 else .58, cuando(c, b), d * PULSO, .12, dura=max(1.6, d * PULSO + .9 if c < 24 else 4.5))
            b += d

    y = p["Coro"]
    for c in range(12, 25):
        n = ACORDES[c][1]
        for m in ([n[0], n[2]] if c < 16 else [n[0], n[1], n[2], n[1] + 12]):
            largo = DURA[c] + 1.0 + (2.0 if c == 24 else 0)
            toca("Coro", y, coro_corto, m + 12 if m < 55 else m, .5 if c < 16 else .72, cuando(c, 0) - .22, DURA[c], dura=largo)

    y = p["Maderas y tambor"]
    golpe = lambda x, t, donde=0.0, v=1.0: pon(y, (lado(x.mean(1), donde) if donde else x) * v, max(0, t + .004 * azar_mano.standard_normal()))
    for b in (1, 1.55):                                        # toc, toc: hay alguien
        golpe(madera(430, .8), cuando(7, b), -.2)
    for c in range(8, 24):
        golpe(tambor(.75), cuando(c, 0))
        for b in (1, 2):
            golpe(escobilla(.55, .24, c * 3 + b), cuando(c, b), .15, .42)
            golpe(madera(520 if b == 1 else 610, .4 + .15 * (c >= 16)), cuando(c, b), .35, .55)
        for b in (0.5, 1.5, 2.5):
            golpe(escobilla(.25, .1, c * 7 + int(b * 2)), cuando(c, b), -.3, .22)
        if c % 4 == 3:                                         # el remate, de la muñeca más grande a la más chica
            for k, hz in enumerate((330, 440, 590, 790)):
                golpe(madera(hz, .6), cuando(c, 1.5 + k * .375), -.6 + .4 * k, .8)
    for b in (1.3, 1.85):                                      # y al irse, igual
        golpe(madera(520, .55), cuando(25, b), .2)
    return p


NIVEL = {"Maderas y tambor": -11.5, "Contrabajo": -12.0, "Guitarra": -10.5, "Guitarra eléctrica": -13.5, "Cajita de música": -11.0, "Coro": -17.0}        # dB de su pico, antes de juntarlas
ECO = {"Maderas y tambor": .16, "Contrabajo": .05, "Guitarra": .22, "Guitarra eléctrica": .30, "Cajita de música": .34, "Coro": .50}
LUGAR = {"Guitarra": -0.28, "Guitarra eléctrica": 0.26, "Cajita de música": 0.10}


def mezcla():
    sala, hechas = cuarto(12, 1.7, .55, 1.0, .014, .22), {}
    crece = [(0, -3.0), (7.4, -2.2), (8, 0), (15.5, .2), (16, 1.3), (23, 1.5), (24, .2), (26, -1)]        # la canción respira: empieza bajito y se abre
    matiz = db(np.interp(np.arange(LARGO) / SR, [EMPIEZA[int(c)] + (c % 1) * 3 * PULSO for c, _ in crece], [v for _, v in crece]))[:, None]
    for k, x in pistas().items():
        if k in LUGAR:                                         # cada quien en su silla
            g = np.array([min(1, 1 - LUGAR[k]), min(1, 1 + LUGAR[k])])
            x = x * g
        x = x / abs(x).max() * db(NIVEL[k])
        x = x * matiz
        eco = en_linea(x, sala)[:LARGO]
        hechas[k] = pasa(x + eco * ECO[k] * db(-3), 28, None)
    fin = np.ones(LARGO)
    fin[-int(.6 * SR):] = np.cos(np.linspace(0, np.pi / 2, int(.6 * SR))) ** 2
    todo = sum(hechas.values())
    g = db(-1.2) / abs(todo * fin[:, None]).max()
    return {k: np.round(v * fin[:, None] * g * 32767).astype(np.int32) for k, v in hechas.items()}


# ── La semilla: así la silbó Sudo ───────────────────────────────────────────────────────────────

def silba(midi, dura, desde=None, fuerza=1.0):
    """Un silbido: casi puro, con aire, que llega a la nota resbalando desde la anterior y tiembla cuando la sostiene."""
    n = int(dura * SR)
    t, rng = np.arange(n) / SR, azar(int(midi * 7 + dura * 100))
    llega = (desde - midi if desde else -1.4) * np.exp(-(t / .035) ** 1.4)
    f = nota(midi) * 2 ** ((llega + .22 * np.sin(TAU * 5.6 * t) * suave(.16, .45, t) + .05 * np.cumsum(rng.standard_normal(n)) / np.sqrt(SR) - .5 * suave(dura - .10, dura, t)) / 12)
    fase = TAU * np.cumsum(f) / SR
    e = suave(0, .045, t) * (1 - suave(dura - .09, dura, t)) * (.86 + .14 * np.sin(np.pi * t / dura))
    aire = pasa(rng.standard_normal(n), nota(midi) * .8, nota(midi) * 1.7)
    return (np.sin(fase) + .05 * np.sin(2 * fase + .6) + .10 * aire / aire.std() * .6) * e * fuerza


def semilla():
    """Grabada con el teléfono, de noche y frente al mar. Silba el principio, duda, y vuelve a empezar."""
    p, largo = .56, int(12.0 * SR)
    y, t, rng = np.zeros(largo), 1.0, azar(9)
    for frase in ([(79, 1), (84, 1), (87, 1), (86, 1.5)], [(79, .9), (84, .9), (87, .9), (86, 1.7), (84, .8), (82, 1.6), (79, .8), (77, 2.4)]):
        antes = None
        for m, d in frase:
            x = silba(m, d * p * .96, antes, .78 + .22 * (d > 1.2))
            i = int(t * SR)
            y[i:i + len(x)] += x[: largo - i]
            t, antes = t + d * p, m
        t += .95
    y = lado(y, 0.0)
    y = y / abs(y).max() * .5
    y = y + .22 * en_linea(y, cuarto(33, .9, .5, .8, .03, .3))[:largo]
    u = np.arange(largo) / SR
    ola = .25 + .75 * np.maximum(0, np.sin(TAU * (u - 1.2) / 5.3)) ** 2.2
    mar = con_forma(largo, rng, lambda f: 1 / (1 + (np.maximum(f, 1) / 420) ** 1.1))
    y += mar / abs(mar).max() * ola[:, None] * db(-15)         # el mar, que va y viene
    for k in (.30, .47):                                       # el dedo que aprieta «grabar»
        i = int(k * SR)
        z = modal(76, [(1, 1, .006), (2.3, .7, .004), (5.1, .4, .002)], .06, "clic", .0002, .1, .5)
        y[i:i + len(z)] += z * .10
    y = pasa(y, 170, 6200).mean(1)
    y = np.tanh(.8 * y / abs(y).max()) / np.tanh(.8)
    e = np.minimum(1, np.minimum(np.arange(largo) / (.05 * SR), np.arange(largo)[::-1] / (.6 * SR)))
    return np.round(y * e * db(-9.5) * 32767).astype(np.int32)[:, None]


# ── A disco ─────────────────────────────────────────────────────────────────────────────────────

def guarda(ruta, x):
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.clip(x, -32768, 32767).astype("<i2").tobytes())


def midi(ruta):
    """Las notas de cada pista en un MIDI normal, para abrirlo en cualquier programa."""
    por_segundo = 480 * TEMPO / 60

    def var(n):
        b = [n & 127]
        while n := n >> 7:
            b.insert(0, 128 | n & 127)
        return bytes(b)

    def pista(eventos):
        antes, s = 0, b""
        for t, e in sorted(eventos, key=lambda x: (x[0], x[1][0] >= 0x90 and x[1][0] < 0xA0)):
            s += var(t - antes) + e
            antes = t
        s += b"\0\xff\x2f\0"
        return b"MTrk" + struct.pack(">I", len(s)) + s

    trozos = [pista([(0, b"\xff\x51\x03" + struct.pack(">I", round(6e7 / TEMPO))[1:]), (0, b"\xff\x58\x04\x03\x02\x18\x08"), (0, b"\xff\x59\x02\xfd\x01")])]
    programas = {"Cajita de música": 10, "Guitarra": 24, "Guitarra eléctrica": 27, "Contrabajo": 32, "Coro": 52}
    for canal, (k, notas) in enumerate(NOTAS.items()):
        nombre = k.encode()
        e = [(0, b"\xff\x03" + var(len(nombre)) + nombre), (0, bytes([0xC0 | canal, programas[k]]))]
        for t, d, m, f in notas:
            a = max(0, round(t * por_segundo))
            e += [(a, bytes([0x90 | canal, m, round(30 + 90 * f)])), (a + max(30, round(d * por_segundo)), bytes([0x80 | canal, m, 0]))]
        trozos.append(pista(e))
    Path(ruta).write_bytes(b"MThd" + struct.pack(">IHHH", 6, 1, len(trozos), 480) + b"".join(trozos))


if __name__ == "__main__":
    donde = Path(sys.argv[1])
    donde.mkdir(parents=True, exist_ok=True)
    hechas = mezcla()
    guarda(donde / "cancion.wav", sum(hechas.values()))
    for k, x in hechas.items():
        guarda(donde / f"{k}.wav", x)
    guarda(donde / "semilla.wav", semilla())
    midi(donde / "Dos millones de años.mid")
