#!/usr/bin/env python3
"""Hace el ambiente y la música de todos los temas: camas, sucesos, notas y partituras.

    generar.py DESTINO [TEMA…]        a DESTINO/{camas,sucesos,notas/TEMA}/*.oga y DESTINO/TEMA.json

Todo sale de cuentas y dados con semilla: ni un solo sonido grabado o prestado. Cada nota se toca una vez, con el
cuarto de su tema puesto, y se guarda en Ogg Vorbis (leerlo cuesta la cuarta parte que Opus, y aquí suenan hasta
veinte cosas a la vez); el sistema solo tiene que mezclarlas (andromeda/ambiente.py). Al final se escucha un rato de
cada tema con quien lo va a tocar de verdad y se ajusta el volumen, para que todos suenen igual de fuerte.

Necesita numpy, scipy, numba y ffmpeg. En dos procesadores tarda unos minutos.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import functools
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(AQUI), str(RAIZ / "system_files/usr/share/andromeda/python")]

import ambientes  # noqa: E402
import instrumentos  # noqa: E402
from andromeda import ambiente as quien  # noqa: E402
from materia import SR, amansa, cuarto, db, doma, en_linea, sonoridad  # noqa: E402
from partituras import MANO, PEDAL, PIEZAS  # noqa: E402

NORMAL = -30.0                                    # LUFS: lo normal de una cama, un suceso o una nota
FUERTE = {"ambiente": -26.0, "musica": -22.0}     # con su volumen al tope
# Hasta dónde puede sobresalir un golpecito de su cama, en dB: (de cualquier tono, de los agudos). Un tic o una mota de
# polvo sobresalen más que una gota, porque de eso se tratan.
CRESTAS = {"relojes": (17, 14), "aguja": (17, 15), "chimenea": (15, 11), "espacio": (15, 4), "lluvia": (13, 8), "alambique": (15, 9), "grillos": (17, 15)}
SUCESOS = {
    "silbador": ambientes.silbador, "pulsar": ambientes.pulsar, "relevador": ambientes.relevador, "gota_verde": ambientes.gota_verde,
    "movil": ambientes.movil, "trueno": ambientes.trueno, "cuerda_de_reloj": ambientes.cuerda_de_reloj, "hoja": ambientes.hoja, "pluma": ambientes.pluma,
    "vidrio": lambda s: ambientes.vidrios(s, 1 + s % 3), "gota": ambientes.gota,
    **{p: (lambda s, p=p: ambientes.pajaros(p, s)) for p in ("zorzal", "cenzontle", "gorrion", "huilota")},
}


# ── Guardar ──────────────────────────────────────────────────────────────────
def guarda(x, ruta, calidad):
    """A Ogg Vorbis, con su pico a −3 dB. Contesta lo que hubo que sumarle."""
    x = np.asarray(x, np.float32)
    g = -3 - 20 * np.log10(abs(x).max() + 1e-12)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[1]), "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact",
                    "-c:a", "libvorbis", "-q:a", str(calidad), str(ruta)],
                   input=(x * db(g)).tobytes(), check=True)
    return float(g)


def golpe(x):
    """Qué tan fuerte llega algo suelto, en LUFS: su mejor momento, no su promedio con la cola."""
    m = int(0.4 * SR)
    x = np.asarray(x)
    if len(x) <= m:
        return sonoridad(x)
    suma = np.concatenate([[0], np.cumsum((x.astype(float) ** 2).sum(1))])
    i = int((suma[m:] - suma[:-m]).argmax())
    return sonoridad(x[max(0, i - m // 4): i + m + m // 4])


def recorta(x, piso=-64):
    """Quita la cola que ya no se oye, y la que queda se va caminando."""
    e = np.abs(x).max(1)
    fuertes = np.nonzero(e > e.max() * db(piso))[0]
    n = min(len(x), int(fuertes[-1]) + int(0.05 * SR))
    x = np.array(x[:n], np.float32)
    m = min(n // 4, int(0.6 * SR))
    x[-m:] *= np.cos(np.linspace(0, np.pi / 2, m))[:, None] ** 2
    return x


# ── Camas y sucesos ──────────────────────────────────────────────────────────
def haz_cama(nombre, destino):
    x = amansa(getattr(ambientes, nombre)(), *CRESTAS.get(nombre, (15, 9)))
    vuelta = len(x)
    ruta = Path("camas") / f"{nombre}.oga"
    g = guarda(np.vstack([x, x[:SR]]), destino / ruta, 5)              # con un segundo del principio repetido: ahí se cruza
    return nombre, {"archivo": str(ruta), "vuelta": vuelta, "db": round(NORMAL - sonoridad(x) - g, 2)}


def haz_suceso(nombre, k, destino):
    x = recorta(SUCESOS[nombre](1000 + 37 * k + sum(map(ord, nombre))), -58)
    ruta = Path("sucesos") / f"{nombre}-{k + 1}.oga"
    g = guarda(x, destino / ruta, 4)
    return nombre, [str(ruta), round(NORMAL - golpe(x) - g, 2)]


# ── Notas ────────────────────────────────────────────────────────────────────
@functools.cache
def lugar(*medidas):
    return cuarto(*medidas)


def en_cuarto(x, musica, mojado=1.0):
    seco, m = 1.0, musica["mezcla"] * mojado
    eco = en_linea(x, lugar(*musica["cuarto"]))
    y = m * eco
    y[: len(x)] += seco * x
    return y


def haz_nota(tema, voz, clave, notas, destino):
    """Una nota, o un colchón entero (varias notas largas que entran una tras otra)."""
    musica = PIEZAS[tema]["musica"]
    instrumento, _, mas = musica["voces"][voz]
    suelta = mas.get("suelta")
    mas = {k: v for k, v in mas.items() if k != "suelta"}
    toca = getattr(instrumentos, instrumento)
    if len(notas) == 1:
        x = doma(toca(notas[0], 0.55, **mas))
        if suelta:
            x = x * np.exp(-np.maximum(0, np.arange(len(x)) / SR - suelta) / 0.16)[:, None].astype(np.float32)
    else:
        rng = np.random.default_rng(7 * clave + len(tema))
        entra = np.sort(rng.uniform(0, 1.3, len(notas)))
        rng.shuffle(entra)
        partes = [(int(e * SR), toca(n, 0.5, **mas)) for e, n in zip(entra, notas)]
        x = np.zeros((max(i + len(p) for i, p in partes), 2), np.float32)
        for k, (i, p) in enumerate(partes):
            donde = -0.35 + 0.7 * k / (len(partes) - 1)
            x[i:i + len(p)] += p * np.array([min(1, 1 - donde), min(1, 1 + donde)], np.float32)
    x = recorta(en_cuarto(x, musica, 0.5 if voz == "bajo" else 1.0))
    ruta = Path("notas") / tema / f"{voz if len(notas) > 1 or suelta else instrumento}-{clave}.oga"
    g = guarda(x, destino / ruta, 4)
    return tema, voz, clave, str(ruta), round(NORMAL - golpe(x) - g, 2)


def pedidos(tema):
    """Todo lo que hay que tocar para un tema: {(voz, clave): notas}. Las voces que comparten instrumento comparten notas."""
    musica = PIEZAS[tema]["musica"]
    vistos = {}
    letras = {"bajo": "b", "colchon": "p" if any("p" in a for a in musica["acordes"]) else "c", "arpegio": "a", "acorde": "c", "canta": "m", "eco": "m"}
    for voz, (instrumento, _, mas) in musica["voces"].items():
        for i, acorde in enumerate(musica["acordes"]):
            if "melodia" in musica and voz in ("canta", "eco"):
                notas = [n + (12 if voz == "eco" else 0) for _, n, *_ in compas(musica["melodia"][i])]
            else:
                notas = acorde.get(letras[voz], [])
            if voz == "colchon":
                if notas:                              # dos acordes con el mismo colchón comparten archivo
                    vistos.setdefault((voz, tuple(notas)), (voz, i, list(notas)))
                continue
            for n in ([notas] if isinstance(notas, int) else notas):
                firma = (instrumento, tuple(sorted(mas.items())), n)
                vistos.setdefault(firma, (voz, n, [n]))
    return vistos


def compas(escrito):
    """Un compás de melodía, de [("Bb4", cuántos pulsos dura)] a [(pulso, nota MIDI, fuerza, cuánto dura)]."""
    pulso, salida = 0, []
    for nota, dura in escrito:
        midi = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[nota[0]] - ("b" in nota) + 12 * (int(nota[-1]) + 1)
        salida.append((pulso, midi, 0.78 if pulso == 0 else 0.62, dura))
        pulso += dura
    return salida


def mano(voz, clave, instrumento):
    """Quién toca esa nota y cómo la apaga: [qué nota, quién, a qué distancia apaga, en cuántos segundos, si lleva pedal]."""
    if voz == "colchon":
        return None                                    # a un colchón nadie lo apaga: se va solo, encima del que sigue
    cerca, tarda = MANO[instrumento]
    return [clave, "bajo", 127, tarda, 0] if voz == "bajo" else [clave, instrumento, cerca, tarda, int(instrumento in PEDAL)]


def partitura(tema, camas, sucesos, notas):
    """Lo que lee el sistema: la pieza, ya con sus archivos en vez de sus notas."""
    pieza, musica = PIEZAS[tema], PIEZAS[tema]["musica"]
    archivos, manos, numero = [], [], {}

    def de(voz, clave):
        """[número de archivo, dB] de una nota en esa voz. La de un colchón son varias."""
        instrumento, volumen, mas = musica["voces"][voz]
        firma = (voz, tuple(clave)) if voz == "colchon" else (instrumento, tuple(sorted(mas.items())), clave)
        ruta, g = notas[(tema, firma)]
        if ruta not in numero:
            numero[ruta] = len(archivos)
            archivos.append(ruta)
            manos.append(mano(voz, clave, instrumento))
        return [numero[ruta], round(g + volumen, 2)]

    acordes, con_p = [], any("p" in a for a in musica["acordes"])
    for i, acorde in enumerate(musica["acordes"]):
        a = {k: acorde[k] for k in ("rubato", "matiz") if k in acorde}
        for voz in musica["voces"]:
            if voz == "bajo":
                a[voz] = de(voz, acorde["b"])
            elif voz == "colchon":
                if suyas := acorde.get("p" if con_p else "c"):
                    a[voz] = de(voz, suyas)
            elif "melodia" in musica and voz in ("canta", "eco"):
                a[voz] = [de(voz, n + (12 if voz == "eco" else 0)) for _, n, *_ in compas(musica["melodia"][i])]
            else:
                a[voz] = [de(voz, n) for n in acorde[{"arpegio": "a", "acorde": "c", "canta": "m"}[voz]]]
        if "melodia" in musica:
            a["melodia"] = [[pulso, k, fuerza, dura] for k, (pulso, _, fuerza, dura) in enumerate(compas(musica["melodia"][i]))]
        acordes.append(a)
    suya = {k: musica[k] for k in ("pulso", "compas", "frases", "figuras", "golpes", "canta", "contesta", "descanso") if k in musica}
    suya["vueltas"] = [v if isinstance(v, tuple) else (0, len(acordes), v) for v in musica["vueltas"]]      # [de este acorde, a este, quiénes]
    return {
        "lugar": pieza["lugar"], "nombre": pieza["nombre"], "db_ambiente": 0.0, "db_musica": 0.0,
        "camas": [{**camas[c["cama"]], **{k: c[k] for k in ("salta", "cuando", "con") if k in c}, "db": round(camas[c["cama"]]["db"] + c["db"], 2)} for c in pieza["camas"]],
        "sucesos": [{"archivos": sucesos[x["que"]][: x["cuantos"]], **{k: x[k] for k in ("cada", "db", "cuando") if k in x}} for x in pieza["sucesos"]],
        "musica": {**suya, "acordes": acordes, "archivos": archivos, "manos": manos},
    }


# ── El volumen de cada tema ──────────────────────────────────────────────────
def escucha(tema, destino, cual, segundos, semilla=1, dia=True):
    mezcla = quien.Mezcla(destino, semilla, lambda: dia)
    mezcla.pon(cual, tema)
    mezcla.volumen(cual, 1, 0.01)
    return np.vstack([mezcla.bloque(SR // 10) for _ in range(int(segundos * 10))])


def iguala(tema, destino):
    datos = quien.leer(tema, destino)
    for cual, meta in FUERTE.items():
        x = escucha(tema, destino, cual, 100 if cual == "ambiente" else 480, dia=True)
        datos[f"db_{cual}"] = round(meta - sonoridad(x), 2)
    (destino / f"{tema}.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return tema, datos["db_ambiente"], datos["db_musica"]


def main():
    destino = Path(sys.argv[1]).resolve()
    temas = sys.argv[2:] or list(PIEZAS)
    camas, sucesos, notas, total = {}, {}, {}, {}
    for tema in temas:
        for s in PIEZAS[tema]["sucesos"]:
            total[s["que"]] = max(total.get(s["que"], 0), s["cuantos"])
    with ProcessPoolExecutor(os.cpu_count()) as grupo:
        c = [grupo.submit(haz_cama, n, destino) for n in sorted({c["cama"] for t in temas for c in PIEZAS[t]["camas"]})]
        s = [grupo.submit(haz_suceso, n, k, destino) for n, cuantos in total.items() for k in range(cuantos)]
        n = [(tema, firma, grupo.submit(haz_nota, tema, voz, clave, suyas, destino)) for tema in temas for firma, (voz, clave, suyas) in pedidos(tema).items()]
        for f in c:
            nombre, datos = f.result()
            camas[nombre] = datos
        for f in s:
            nombre, datos = f.result()
            sucesos.setdefault(nombre, []).append(datos)
        for tema, firma, f in n:
            _, _, _, ruta, g = f.result()
            notas[(tema, firma)] = (ruta, g)
        for tema in temas:
            (destino / f"{tema}.json").write_text(json.dumps(partitura(tema, camas, sucesos, notas)), encoding="utf-8")
        for tema, a, m in grupo.map(iguala, temas, [destino] * len(temas)):
            pesa = sum(p.stat().st_size for p in (destino / "notas" / tema).glob("*.oga")) / 1e6
            print(f"{tema:14s} ambiente {a:+6.2f} dB   música {m:+6.2f} dB   {len(pedidos(tema)):3d} notas, {pesa:.1f} MB", flush=True)
    print(f"en total, {sum(p.stat().st_size for p in destino.rglob('*') if p.is_file()) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
