"""El sonido de la intro de Despegue, hecho con síntesis (sin grabaciones ajenas).

Unos cinco segundos: un soplo de aire que sube (el cohete que arranca) sobre un
retumbo grave, y al despegar un acorde de La mayor con novena que se abre como un
amanecer, con destellos de campana que titilan de un lado a otro, como estrellas.

    python3 sonido.py <archivo.oga>
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 48000
DURACION = 5.2
rng = np.random.default_rng(2026)
t = np.arange(int(SR * DURACION)) / SR


def envolvente(inicio, ataque, sostener, caida):
    e = np.zeros_like(t)
    a = (t >= inicio) & (t < inicio + ataque)
    e[a] = ((t[a] - inicio) / ataque) ** 2
    s = (t >= inicio + ataque) & (t < inicio + ataque + sostener)
    e[s] = 1.0
    d = t >= inicio + ataque + sostener
    e[d] = np.exp(-(t[d] - inicio - ataque - sostener) / caida)
    return e


def soplo():
    """Ruido que se abre de grave a agudo: un filtro pasabajos que sube por bloques."""
    ruido = rng.normal(0, 1, len(t))
    salida = np.zeros_like(ruido)
    bloque = 512
    zi = None
    for i in range(0, len(ruido), bloque):
        avance = min(1.0, (i / SR) / 2.2)
        corte = 250 * (24 ** avance)  # de 250 Hz a 6 kHz
        sos = butter(2, corte, btype="low", fs=SR, output="sos")
        if zi is None or zi.shape[0] != sos.shape[0]:
            zi = np.zeros((sos.shape[0], 2))
        trozo, zi = sosfilt(sos, ruido[i:i + bloque], zi=zi)
        salida[i:i + bloque] = trozo
    return salida * envolvente(0.0, 1.9, 0.25, 0.7) * 0.32


def retumbo():
    f = 46 + 8 * np.clip(t / 2.0, 0, 1)
    fase = 2 * np.pi * np.cumsum(f) / SR
    onda = np.tanh(1.8 * np.sin(fase))
    return onda * envolvente(0.1, 1.6, 0.4, 0.9) * 0.28


def acorde():
    """La mayor con novena (La3 Mi4 La4 Do♯5 Si5), con un leve vibrato y desafinación."""
    notas = (220.0, 329.63, 440.0, 554.37, 987.77)
    pesos = (0.9, 0.7, 0.6, 0.55, 0.35)
    mezcla = np.zeros_like(t)
    for f, w in zip(notas, pesos):
        for desv in (-0.0025, 0.0025):
            vibrato = 1 + 0.002 * np.sin(2 * np.pi * 5.2 * t + rng.uniform(0, 6))
            fase = 2 * np.pi * np.cumsum(f * (1 + desv) * vibrato) / SR
            # Suave: fundamental más un poco de segundo y tercer armónico.
            mezcla += w * (np.sin(fase) + 0.25 * np.sin(2 * fase) + 0.08 * np.sin(3 * fase))
    sos = butter(2, 3200, btype="low", fs=SR, output="sos")
    return sosfilt(sos, mezcla) * envolvente(1.75, 0.55, 0.9, 1.4) * 0.11


def destellos():
    """Campanitas (FM) en notas de la pentatónica de La, repartidas entre izquierda y derecha."""
    izquierda = np.zeros_like(t)
    derecha = np.zeros_like(t)
    escala = (1760.0, 1975.5, 2217.5, 2637.0, 2960.0, 3520.0)
    for _ in range(11):
        inicio = rng.uniform(1.9, 4.2)
        f = rng.choice(escala)
        n = (t >= inicio)
        tt = t[n] - inicio
        moduladora = np.sin(2 * np.pi * f * 3.5 * tt) * 2.2 * np.exp(-tt * 9)
        campana = np.sin(2 * np.pi * f * tt + moduladora) * np.exp(-tt * 3.2) * rng.uniform(0.04, 0.08)
        pan = rng.uniform(0.15, 0.85)
        izquierda[n] += campana * (1 - pan)
        derecha[n] += campana * pan
    return izquierda, derecha


def main():
    destino = Path(sys.argv[1] if len(sys.argv) > 1 else "despegue.oga")
    centro = soplo() + retumbo() + acorde()
    iz, de = destellos()
    # Un poco de espacio: eco corto y distinto en cada lado.
    estereo = np.stack([centro + iz, centro + de], axis=1)
    for canal, retraso, cuanto in ((0, 0.083, 0.22), (1, 0.121, 0.22)):
        n = int(retraso * SR)
        eco = np.zeros(len(t))
        eco[n:] = estereo[:-n, canal] * cuanto
        estereo[:, canal] += eco
    # Sin chasquido al principio ni al final.
    estereo[: int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))[:, None]
    estereo[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))[:, None]
    estereo /= np.abs(estereo).max() / 0.7
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "despegue.wav"
        wavfile.write(wav, SR, (estereo * 32767).astype(np.int16))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-c:a", "libvorbis", "-q:a", "5",
                        str(destino)], check=True)
    print("listo:", destino)


if __name__ == "__main__":
    main()
