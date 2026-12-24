"""La consola del Estudio, la cara 2 del Cubo: qué hay en sus cinco canales y cómo se guarda.

El sonido lo hace /usr/libexec/andromeda-consola (build_files/cubo/consola.c). Aquí están el ritmo,
las ideas guardadas (un WAV y un MIDI en Música/Ideas) y el recuerdo de cómo la dejaste.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import struct
import subprocess
import tempfile
import time
from pathlib import Path

from . import comun
from .comun import t

NOMBRE_BUS = "org.andromedalinux.Consola"
OBJETO = "/org/andromedalinux/Consola"
MOTOR = "/usr/libexec/andromeda-consola"

PISTAS = ("acordes", "platillos", "caja", "bombo", "bajo")
BATERIAS = ("nebulosa", "vinilo", "reactor")
# Los acordes que se pueden poner en cada compás, con sus notas y la del bajo (las de consola.c).
ACORDES = [("Lam", "Am", (57, 64, 69, 72), 33), ("Fa", "F", (53, 60, 65, 69), 29), ("Do", "C", (55, 60, 64, 72), 36), ("Sol", "G", (55, 62, 67, 71), 31),
           ("Rem", "Dm", (57, 62, 65, 74), 38), ("Mim", "Em", (55, 59, 64, 71), 28), ("—", "—", (), 0)]
SALTO = (0, 0, 7, 12)                    # lo que toca el bajo: nada, raíz, quinta y octava
DE_FABRICA = {
    "bpm": 88, "eco": 34, "monitor": 82,
    "vol": [62, 54, 74, 90, 82], "mudo": [0, 0, 0, 0, 0],
    "acordes": [0, 1, 2, 3],
    "platillos": [1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1, 1],
    "caja": [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1],
    "bombo": [1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0],
    "bajo": [1, 0, 0, 1, 0, 0, 2, 0, 0, 0, 1, 0, 3, 0, 0, 0],
    "bateria": "nebulosa",
}
RANGOS = {"bpm": (40, 220), "eco": (0, 100), "monitor": (0, 100)}
LISTAS = {"vol": (5, 100), "mudo": (5, 1), "acordes": (4, 6), "platillos": (16, 1), "caja": (16, 1), "bombo": (16, 1), "bajo": (16, 3)}


def ruta_config():
    return comun.carpeta_config() / "consola.json"


def limpia(datos):
    """Un ritmo válido, pase lo que pase: lo que no se entiende queda como venía."""
    sale = {k: list(v) if isinstance(v, list) else v for k, v in DE_FABRICA.items()}
    datos = datos if isinstance(datos, dict) else {}
    numero = lambda v: isinstance(v, int | float) and not isinstance(v, bool) and v == v and abs(v) < 1e6  # noqa: E731
    for clave, (menos, mas) in RANGOS.items():
        if numero(datos.get(clave)):
            sale[clave] = int(min(mas, max(menos, round(datos[clave]))))
    for clave, (largo, mas) in LISTAS.items():
        valor = datos.get(clave)
        if isinstance(valor, list) and len(valor) == largo and all(numero(v) for v in valor):
            sale[clave] = [int(min(mas, max(0, round(v)))) for v in valor]
    if datos.get("bateria") in BATERIAS:
        sale["bateria"] = datos["bateria"]
    return sale


def leer():
    return limpia(comun.leer_json(ruta_config()))


def guardar(ritmo):
    comun.escribir_json(ruta_config(), limpia(ritmo))


def renglon(r):
    """El ritmo como lo pide el motor (la orden «p»)."""
    numeros = [r["bpm"], r["eco"], r["monitor"], *r["vol"], *r["mudo"], *r["acordes"], *r["platillos"], *r["caja"], *r["bombo"], *r["bajo"], BATERIAS.index(r["bateria"])]
    return "p " + " ".join(map(str, numeros)) + "\n"


# ── MIDI ─────────────────────────────────────────────────────────────────────
NEGRA = 480                              # pulsos por negra
TAMBOR = {"platillos": 42, "caja": 38, "bombo": 36}     # General MIDI


def _largo(n):
    """Un número de largo variable, como los pide el formato."""
    sale = [n & 127]
    while n := n >> 7:
        sale.append(n & 127 | 128)
    return bytes(reversed(sale))


def _pista(nombre, eventos):
    datos, antes = bytearray(b"\x00\xff\x03" + _largo(len(nombre.encode())) + nombre.encode()), 0
    for cuando, mensaje in sorted(eventos, key=lambda e: (e[0], e[1][0] & 0xF0 == 0x90)):     # primero se sueltan, luego se tocan
        datos += _largo(cuando - antes) + bytes(mensaje)
        antes = cuando
    datos += b"\x00\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(datos)) + bytes(datos)


def midi(r, compases=4):
    """El ritmo en un archivo MIDI, una pista por instrumento: se abre en Ardour, LMMS o cualquier DAW."""
    paso, nota = NEGRA // 4, lambda canal, n, fuerza, a, b: [(a, (0x90 | canal, n, fuerza)), (b, (0x80 | canal, n, 0))]
    atraso = {"vinilo": 0.17, "nebulosa": 0.07, "reactor": 0}[r["bateria"]] * paso
    acordes, bajo, tambores = [], [], []
    for c in range(compases):
        _, _, notas, raiz = ACORDES[r["acordes"][c % 4]]
        desde = c * 16 * paso
        for n in notas:
            acordes += nota(0, n, 78, desde, desde + 16 * paso)
        for p in range(16):
            en = desde + p * paso + round(atraso if p % 2 else 0)
            for pista, cual in TAMBOR.items():
                if r[pista][p]:
                    fuerte = {"platillos": 100 if p % 4 == 2 else 68, "caja": 104 if p % 4 == 0 else 52, "bombo": 112}[pista]
                    tambores += nota(9, cual, fuerte, en, en + paso // 2)
            if r["bajo"][p] and raiz:
                n = 1
                while n < 4 and not r["bajo"][(p + n) % 16]:
                    n += 1
                bajo += nota(1, raiz + SALTO[r["bajo"][p]], 96, en, en + round(n * paso * 0.92))
    tempo = b"\x00\xff\x51\x03" + round(60_000_000 / r["bpm"]).to_bytes(3, "big") + b"\x00\xff\x58\x04\x04\x02\x18\x08\x00\xff\x2f\x00"
    pistas = [b"MTrk" + struct.pack(">I", len(tempo)) + tempo, _pista(t("Acordes", "Chords"), [(0, (0xC0, 89)), *acordes]),
              _pista(t("Bajo", "Bass"), [(0, (0xC1, 38)), *bajo]), _pista(t("Batería", "Drums"), tambores)]
    return b"MThd" + struct.pack(">IHHH", 6, 1, len(pistas), NEGRA) + b"".join(pistas)


# ── Guardar una idea ─────────────────────────────────────────────────────────
def carpeta_ideas():
    """La misma donde deja lo suyo el widget Grabadora de ideas."""
    return comun.carpeta_usuario("MUSIC", "Música", "Music") / t("Ideas", "Ideas")


def _acordes(r):
    return " ".join(a[0 if comun.ES else 1] for a in (ACORDES[i] for i in r["acordes"]) if a[2])


def guardar_idea(r, compases=8, motor=None):
    """Un WAV de ocho compases y su MIDI, con el mismo nombre. Contesta dónde quedaron."""
    destino = carpeta_ideas()
    destino.mkdir(parents=True, exist_ok=True)
    base = time.strftime("%Y-%m-%d %H.%M ") + t("Ritmo", "Beat") + f" {r['bpm']}" + (f" {_acordes(r)}" if _acordes(r) else "")
    nombre, n = base, 1
    while any((destino / f"{nombre}{sufijo}").exists() for sufijo in (".wav", ".mid")):
        n += 1
        nombre = f"{base} ({n})"
    with tempfile.TemporaryDirectory(dir=destino, prefix=".ritmo-") as obra:
        hecho = subprocess.run([motor or os.environ.get("ANDROMEDA_CONSOLA") or MOTOR, "--wav", f"{obra}/a.wav", str(compases)], input=renglon(r), text=True, capture_output=True, timeout=60)
        if hecho.returncode != 0:
            raise OSError(hecho.stderr.strip()[-200:] or "?")
        (Path(obra) / "a.mid").write_bytes(midi(r, compases))
        for sufijo in (".wav", ".mid"):
            os.replace(f"{obra}/a{sufijo}", destino / f"{nombre}{sufijo}")
    return {"nombre": nombre, "carpeta": str(destino), "archivos": [str(destino / f"{nombre}.wav"), str(destino / f"{nombre}.mid")]}
