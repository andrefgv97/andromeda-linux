#!/usr/bin/env python3
"""Andromeda Linux — el sonido de prueba de «¿Por qué no suena?».

Tres cuerdas de guitarra limpia, hechas con síntesis (Karplus y Strong): un La a la
izquierda, un Mi a la derecha y un acorde de La en las dos. Con eso se sabe si suena, si los
lados están al revés y si falta uno.

    python3 assets/suena/sonido.py         requiere numpy, scipy y ffmpeg con libvorbis
"""

import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, lfilter

TASA = 48000
SALIDA = Path(__file__).resolve().parents[2] / "system_files/usr/share/andromeda/suena/prueba.oga"
azar = np.random.default_rng(1954)                       # el año de la primera Stratocaster


def cuerda(frecuencia, segundos, fuerza=1.0, pua=0.13, caida=0.9965):
    """Una cuerda de acero: una ráfaga de ruido que da vueltas en un tubo del largo de su nota."""
    n = int(TASA * segundos)
    periodo = TASA / frecuencia - 0.5                    # el promedio de dos muestras retrasa media
    largo = int(periodo)
    resto = periodo - largo
    golpe = np.zeros(n)
    rafaga = azar.uniform(-1, 1, largo)
    b, a = butter(1, min(0.92, 6200 / (TASA / 2)))
    rafaga = lfilter(b, a, rafaga)
    rafaga -= rafaga.mean()
    golpe[:largo] = rafaga
    # Dónde pega la púa: ahí se cancelan algunos armónicos.
    d = max(1, int(largo * pua))
    golpe[d:] -= 0.85 * golpe[:-d].copy()
    # El lazo, con el retraso de fracción repartido entre muestras vecinas para que afine.
    lazo = np.zeros(largo + 3)
    lazo[0] = 1
    promedio = np.array([0.5, 0.5])
    fraccion = np.array([1 - resto, resto])
    lazo[largo:largo + 3] = -(caida ** (220 / frecuencia) ** 0.35) * np.convolve(promedio, fraccion)
    y = lfilter([1.0], lazo, golpe)
    # La pastilla y el amplificador: un poco de medios y nada de filo.
    b, a = butter(2, 4300 / (TASA / 2))
    y = lfilter(b, a, y)
    b, a = butter(1, 90 / (TASA / 2), "high")
    y = lfilter(b, a, y)
    y *= np.minimum(1, np.arange(n) / (0.0015 * TASA))
    return fuerza * y / (np.abs(y).max() + 1e-9)


def main():
    segundos = 5.2
    n = int(TASA * segundos)
    lados = np.zeros((n, 2))

    def poner(sonido, cuando, izquierda, derecha):
        i = int(cuando * TASA)
        parte = sonido[: n - i]
        lados[i:i + len(parte), 0] += izquierda * parte
        lados[i:i + len(parte), 1] += derecha * parte

    poner(cuerda(220.00, 2.6), 0.05, 1.0, 0.0)
    poner(cuerda(329.63, 2.6), 1.05, 0.0, 1.0)
    for i, f in enumerate((110.00, 164.81, 220.00, 277.18, 329.63, 440.00)):
        poner(cuerda(f, 3.1, 0.52 - 0.03 * i), 2.10 + 0.032 * i, 0.78, 0.78)
    # Un cuarto pequeño alrededor, sin mezclar los lados: la prueba tiene que ser clara.
    t = np.arange(int(0.9 * TASA)) / TASA
    for lado in range(2):
        cola = azar.normal(0, 1, len(t)) * np.exp(-t / 0.16)
        b, a = butter(1, 3200 / (TASA / 2))
        cola = lfilter(b, a, cola)
        cola[: int(0.012 * TASA)] = 0
        lados[:, lado] += 0.16 * fftconvolve(lados[:, lado], cola / np.sqrt((cola ** 2).sum()))[:n]
    lados = np.tanh(lados * 1.15)
    lados *= 0.50 / np.abs(lados).max()                  # −6 dB: se oye bien y no asusta
    final = int(0.55 * TASA)
    lados[-final:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, final)))[:, None]
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav") as temporal:
        wavfile.write(temporal.name, TASA, (lados * 32767).astype(np.int16))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", temporal.name, "-c:a", "libvorbis", "-q:a", "5", "-metadata", "title=Prueba de sonido",
                        "-metadata", "artist=Andromeda Linux", "-f", "ogg", str(SALIDA)], check=True)
    print(SALIDA.name, SALIDA.stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main()
