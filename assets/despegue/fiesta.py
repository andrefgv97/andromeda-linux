"""La música de la fiesta escondida de Despegue, hecha con síntesis (sin grabaciones ajenas).

Dieciséis segundos que se repiten: 120 por minuto, en Re menor (Rem9, Sib mayor 7, Fa y Do).
Bombo en cada tiempo, bajo en corcheas, un arpegio que rebota de un oído al otro y un
colchón que se agacha con cada golpe. En la segunda vuelta entra la melodía.

    python3 fiesta.py <archivo.oga>

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
PULSO = 0.5                      # 120 por minuto
COMPAS = 4 * PULSO
VUELTA = 4 * COMPAS              # cuatro compases, uno por acorde
TOTAL = int(SR * 2 * VUELTA)
azar = np.random.default_rng(120)

# Notas MIDI: el bajo de cada compás y las voces del acorde.
ACORDES = [
    (38, (62, 65, 69, 72, 76)),  # Rem9
    (34, (62, 65, 70, 74, 77)),  # Sib mayor 7
    (41, (60, 65, 69, 72, 77)),  # Fa
    (36, (60, 64, 67, 74, 76)),  # Do con novena
]
# La melodía de la segunda vuelta: (tiempo en pulsos, nota, cuánto dura)
MELODIA = [(0, 81, 1.5), (1.5, 79, .5), (2, 77, 1), (3, 76, 1), (4, 74, 1.5), (5.5, 77, .5), (6, 79, 2),
           (8, 81, 1.5), (9.5, 84, .5), (10, 81, 1), (11, 79, 1), (12, 76, 1.5), (13.5, 79, .5), (14, 74, 2)]


def hz(nota):
    return 440 * 2 ** ((nota - 69) / 12)


def filtro(x, corte, tipo="low", orden=2):
    return sosfilt(butter(orden, corte, btype=tipo, fs=SR, output="sos"), x)


def sierra(f, n, desafine=0.0):
    fase = (np.arange(n) * f * (1 + desafine) / SR + azar.random()) % 1
    return 2 * fase - 1


def poner(pista, cuando, sonido):
    i = int(cuando * SR)
    n = min(len(sonido), len(pista) - i)
    if n > 0:
        pista[i:i + n] += sonido[:n]
    if len(sonido) > n > 0:                      # la cola da la vuelta: así el ciclo no se nota
        pista[:len(sonido) - n] += sonido[n:]


def bombo():
    t = np.arange(int(0.34 * SR)) / SR
    f = 44 + 120 * np.exp(-t * 34)
    return np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)) + 0.25 * azar.normal(0, 1, len(t)) * np.exp(-t * 420)


def aplauso():
    t = np.arange(int(0.26 * SR)) / SR
    e = sum(np.exp(-np.clip(t - d, 0, None) * 180) * (t >= d) for d in (0, 0.011, 0.023)) * 0.5 + np.exp(-t * 19)
    return filtro(filtro(azar.normal(0, 1, len(t)), 900, "high"), 7200) * e * 0.42


def platillo(largo):
    t = np.arange(int(largo * SR)) / SR
    return filtro(azar.normal(0, 1, len(t)), 7500, "high") * np.exp(-t * (6 / largo)) * 0.2


def bajo(nota, largo):
    n = int(largo * SR)
    t = np.arange(n) / SR
    x = sierra(hz(nota), n) * 0.55 + sierra(hz(nota), n, 0.004) * 0.45 + np.sin(2 * np.pi * hz(nota) * t) * 0.8
    e = np.minimum(1, t / 0.004) * np.exp(-t * 3.2) * np.clip((largo - t) / 0.02, 0, 1)
    return filtro(x, 620) * e


def pulsado(nota, largo=0.42):
    n = int(largo * SR)
    t = np.arange(n) / SR
    x = sierra(hz(nota), n) + 0.6 * sierra(hz(nota) * 2, n, 0.003)
    brillante = filtro(x, 4200) * np.exp(-t * 26) + filtro(x, 1500) * np.exp(-t * 9)
    return brillante * np.minimum(1, t / 0.003) * np.clip((largo - t) / 0.03, 0, 1)


def voz(nota, largo):
    n = int((largo * PULSO + 0.22) * SR)
    t = np.arange(n) / SR
    vibra = 1 + 0.004 * np.sin(2 * np.pi * 5.4 * t) * np.clip((t - 0.18) / 0.3, 0, 1)
    fase = np.cumsum(hz(nota) * vibra) / SR
    x = np.sin(2 * np.pi * fase) + 0.42 * np.sin(4 * np.pi * fase) + 0.22 * np.sin(6 * np.pi * fase) + 0.1 * np.sin(8 * np.pi * fase)
    e = np.minimum(1, t / 0.018) * np.clip((largo * PULSO + 0.22 - t) / 0.2, 0, 1) * (0.72 + 0.28 * np.exp(-t * 5))
    return x * e


def main():
    golpes, graves, arpegio_i, arpegio_d, colchon_i, colchon_d, canto = (np.zeros(TOTAL) for _ in range(7))
    for vuelta in range(2):
        for compas, (raiz, notas) in enumerate(ACORDES):
            inicio = vuelta * VUELTA + compas * COMPAS
            for pulso in range(4):
                poner(golpes, inicio + pulso * PULSO, bombo())
                poner(golpes, inicio + (pulso + 0.5) * PULSO, platillo(0.16))
                if pulso % 2:
                    poner(golpes, inicio + pulso * PULSO, aplauso())
                for cuarto in range(4):
                    poner(golpes, inicio + (pulso + cuarto / 4) * PULSO, 0.35 * platillo(0.05))
            for corchea in range(8):
                poner(graves, inicio + corchea * PULSO / 2, bajo(raiz + (12 if corchea % 4 == 3 else 0), PULSO / 2 * 0.92))
            orden = (0, 2, 4, 1, 3, 2, 4, 3) if vuelta == 0 else (4, 2, 3, 1, 4, 3, 2, 0)
            for i in range(16):
                nota = notas[orden[i % 8]] + (12 if i >= 8 else 0)
                fuerza = 0.8 + 0.2 * (i % 4 == 0)
                poner(arpegio_i if i % 2 else arpegio_d, inicio + i * PULSO / 4, pulsado(nota) * fuerza)
                poner(arpegio_d if i % 2 else arpegio_i, inicio + i * PULSO / 4, 0.35 * pulsado(nota) * fuerza)
            n = int((COMPAS + 0.3) * SR)
            t = np.arange(n) / SR
            e = np.minimum(1, t / 0.25) * np.clip((COMPAS + 0.3 - t) / 0.3, 0, 1)
            for nota in notas:
                poner(colchon_i, inicio, filtro(sierra(hz(nota), n, -0.004) + sierra(hz(nota), n, 0.002), 1500) * e)
                poner(colchon_d, inicio, filtro(sierra(hz(nota), n, 0.005) + sierra(hz(nota), n, -0.002), 1500) * e)
    for pulso, nota, largo in MELODIA:
        poner(canto, VUELTA + pulso * PULSO, voz(nota, largo))

    # El colchón y el bajo se agachan con el bombo.
    fase = (np.arange(TOTAL) / SR % PULSO) / PULSO
    agacha = 0.22 + 0.78 * np.clip(fase / 0.62, 0, 1) ** 1.4

    # Un cuarto con eco: ruido que se apaga, distinto en cada oído.
    largo_eco = int(1.5 * SR)
    te = np.arange(largo_eco) / SR
    ecos = [filtro(azar.normal(0, 1, largo_eco), 5200) * np.exp(-te * 4.2) for _ in range(2)]
    ecos = [e / np.sqrt(np.sum(e ** 2)) for e in ecos]

    def con_eco(x, e, cuanto):
        mojado = fftconvolve(x, e)
        vuelta = mojado[:TOTAL].copy()
        cola = mojado[TOTAL:]
        vuelta[:len(cola)] += cola
        return x + cuanto * vuelta

    izq = 0.105 * arpegio_i + 0.026 * colchon_i * agacha + 0.115 * canto
    der = 0.105 * arpegio_d + 0.026 * colchon_d * agacha + 0.115 * canto
    izq, der = con_eco(izq, ecos[0], 0.42), con_eco(der, ecos[1], 0.42)
    centro = 0.52 * golpes + 0.34 * graves * (0.35 + 0.65 * agacha)
    mezcla = np.stack((izq + centro, der + centro), axis=1)
    mezcla = np.tanh(1.15 * mezcla / np.percentile(np.abs(mezcla), 99.7) * 0.86)
    mezcla *= 0.84 / np.max(np.abs(mezcla))

    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / "fiesta.wav"
        wavfile.write(wav, SR, (mezcla * 32767).astype(np.int16))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-c:a", "libvorbis", "-q:a", "4",
                        "-metadata", "title=Fiesta en la Estación Andrómeda", "-metadata", "artist=Andromeda Linux", sys.argv[1]], check=True)


if __name__ == "__main__":
    main()
