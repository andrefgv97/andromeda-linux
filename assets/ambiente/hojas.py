#!/usr/bin/env python3
"""De las fotos de Blender a las piezas del widget: el caracol, la luz de cada cámara, la tapa de la cajita cuadro por
cuadro, los cuatro iconitos de la barra y el retrato de la bienvenida.

    hojas.py FOTOS [WIDGET]          las de fotos.sh, en system_files/…/org.andromeda.ambiente/contents

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
WIDGET = RAIZ / "system_files/usr/share/plasma/plasmoids/org.andromeda.ambiente/contents"
CALIDAD = 88


def lee(ruta):
    """La luz de regreso: alto × ancho × (r, g, b premultiplicados, opacidad)."""
    a = cv2.imread(str(ruta), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    x = np.minimum(a[..., [2, 1, 0]], 0.9995) ** 2.2
    return np.concatenate([x / (1 - x), a[..., 3:]], -1)


def revela(luz):
    """De luz a color de pantalla, con hombro en cada color: lo que brilla mucho pasa de naranja a amarillo y a blanco."""
    codo = 0.55
    x = np.where(luz > codo, codo + (1 - codo) * (1 - np.exp(-(luz - codo) / (1 - codo) * 0.8)), luz)
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-7) ** (1 / 2.4) - 0.055)


def separa(foto):
    """Color sin premultiplicar y opacidad. Donde no hay nada se riega el color vecino, para que la orilla no se ensucie."""
    luz, al = foto[..., :3], np.clip(foto[..., 3], 0, 1)
    # Lo que es pura sombra (negro y a medias) se suaviza: cae sobre tarjetas de todos colores.
    pura = np.exp(-luz.max(-1) / np.maximum(al, 1e-3) / 0.004)
    al = al * (1 - 0.42 * pura)
    recto = luz / np.maximum(al, 1e-3)[..., None]
    peso = al.astype(np.float32)
    gordo = cv2.GaussianBlur(luz * peso[..., None], (0, 0), 3) / np.maximum(cv2.GaussianBlur(peso * peso, (0, 0), 3), 1e-5)[..., None]
    k = np.clip(al * 8, 0, 1)[..., None]
    return revela(recto * k + np.clip(gordo, 0, 4) * (1 - k)), al


def desvanece(al, borde):
    """La sombra se acaba antes de la orilla de la foto: así no se ve el recorte."""
    h, w = al.shape
    x = np.minimum(np.arange(w), np.arange(w)[::-1]) / borde
    y = np.minimum(np.arange(h), np.arange(h)[::-1]) / borde
    f = np.clip(np.minimum(x[None, :], y[:, None]), 0, 1)
    f = f * f * (3 - 2 * f)
    return np.where(al > 0.92, al, al * f)                  # lo sólido se queda


def guarda(ruta, color, al, calidad=CALIDAD):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    a = np.concatenate([np.clip(color, 0, 1), np.clip(al, 0, 1)[..., None]], -1)
    Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA").save(ruta, "WEBP", quality=calidad, alpha_quality=95, method=6)
    return ruta.stat().st_size


def mascara(forma, contorno, escala, crece):
    m = np.zeros((forma[0] * 4, forma[1] * 4), np.uint8)
    p = (np.array(contorno) * escala * 4).round().astype(np.int32)
    cv2.fillPoly(m, [p], 255)
    if crece:
        k = round(crece * escala * 4)
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1)))
    return cv2.GaussianBlur(cv2.resize(m, (forma[1], forma[0]), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), 0.35 * escala)


def caracol(fotos, destino):
    d = json.loads((fotos / "caracol.json").read_text())
    e = d["escala"]
    apagado, prendido = lee(fotos / "caracol.png"), lee(fotos / "caracol-luz.png")
    color, al = separa(apagado)
    pesa = guarda(destino / "images/caracol.webp", color, desvanece(al, 26 * e))
    luz, alfa = separa(prendido)
    forma = al.shape
    piezas = []
    for i, contorno in enumerate([d["sala"], *d["camaras"]]):
        m = mascara(forma, contorno, e, 1.1 if i else 1.3) * np.clip(alfa * 1.02, 0, 1)
        ys, xs = np.where(m > 0.004)
        # Recortes en puntos enteros de pantalla, para que caigan en su lugar a cualquier escala.
        x0, y0 = int(xs.min() // e), int(ys.min() // e)
        x1, y1 = int(-(-(xs.max() + 1) // e)), int(-(-(ys.max() + 1) // e))
        r = np.s_[round(y0 * e):round(y1 * e), round(x0 * e):round(x1 * e)]
        pesa += guarda(destino / f"images/luz/{i:02d}.webp", luz[r], m[r])
        piezas.append([x0, y0, x1 - x0, y1 - y0])
    # El resplandor: la luz que se riega alrededor.
    todo = np.zeros(forma, np.float32)
    for contorno in [d["sala"], *d["camaras"]]:
        todo = np.maximum(todo, mascara(forma, contorno, e, 0) * np.clip(alfa, 0, 1))
    halo = cv2.GaussianBlur(todo, (0, 0), 17 * e) * 0.62 + cv2.GaussianBlur(todo, (0, 0), 6 * e) * 0.30
    halo = desvanece(np.minimum(halo, 0.9), 34 * e)
    chico = cv2.resize(halo, (forma[1] // 4, forma[0] // 4), interpolation=cv2.INTER_AREA)
    pesa += guarda(destino / "images/resplandor.webp", np.ones((*chico.shape, 3)) * [1.0, 0.72, 0.38], chico, 80)
    centros = [np.array(c).mean(0).round(1).tolist() for c in d["camaras"]]
    # Dónde se toca la boca: lo que de verdad se ve de la sala.
    boca = (mascara(forma, d["sala"], e, 0) * np.clip(alfa, 0, 1) > 0.5).astype(np.uint8)
    orilla = max(cv2.findContours(boca, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
    d["boca"] = (cv2.approxPolyDP(orilla, 1.5 * e, True)[:, 0] / e).round(1).tolist()
    return d, piezas, centros, pesa


def cajita(fotos, destino):
    d = json.loads((fotos / "cajita.json").read_text())
    pesa = 0
    for i in range(len(d["abre"])):
        color, al = separa(lee(fotos / f"cajita-{i:02d}.png"))
        pesa += guarda(destino / f"images/cajita/{i:02d}.webp", color, desvanece(al, 22 * d["escala"]))
    return d, pesa


def barra(fotos, destino):
    """Los de la barra, centrados en un cuadro. Hay barras de cuero, de aluminio y de marfil, y se tienen que leer en
    todas: una sombra pegada a la orilla los despega de las claras y la cajita lleva cantos de latón para las oscuras."""
    lado, pesa = 96, 0
    for sale, dos in (("caracol", ("caracol", "caracol-luz")), ("cajita", ("cajita-00", "cajita-14"))):
        for estado, nombre in zip(("no", "si"), dos, strict=True):
            f = lee(fotos / "chico" / f"{nombre}.png")
            ys, xs = np.where(f[..., 3] > 0.05)
            f = f[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            h, w = f.shape[:2]
            # Los dos estados de la cajita, al mismo tamaño: la caja no brinca al abrirse.
            k = (lado - 10) / (max(h, w) if sale == "caracol" else 214)
            f = cv2.resize(f, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)
            lienzo = np.zeros((lado, lado, 4), np.float32)
            y = (lado - f.shape[0]) // 2 if sale == "caracol" else lado - 5 - f.shape[0]
            x = (lado - f.shape[1]) // 2
            lienzo[y:y + f.shape[0], x:x + f.shape[1]] = f
            color, al = separa(lienzo)
            if sale == "cajita":
                cuerpo = cv2.erode((al > 0.6).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), iterations=4).astype(np.float32)
                canto = np.clip(al - cv2.GaussianBlur(cuerpo, (0, 0), 0.9), 0, 1) * (al > 0.35) * np.linspace(1, 0.75, lado, dtype=np.float32)[:, None]
                color = color + (np.array([1.0, 0.89, 0.64], np.float32) - color) * canto[..., None]
            gordo = cv2.dilate(np.roll(al, 1, 0), np.ones((3, 3), np.uint8), iterations=2)
            sombra = desvanece(np.clip(cv2.GaussianBlur(gordo, (0, 0), 1.6) * 0.85, 0, 1), 4)
            total = al + sombra * (1 - al)
            color = color * (al / np.maximum(total, 1e-4))[..., None]
            pesa += guarda(destino / f"images/barra-{sale}-{estado}.webp", color, total, 92)
    return pesa


def vista(fotos, destino):
    """El retrato para la bienvenida: los dos en una repisa, de noche y encendidos."""
    ancho, alto, suelo = 1040, 420, 352
    y = np.linspace(0, 1, alto, dtype=np.float32)[:, None]
    x = np.linspace(0, 1, ancho, dtype=np.float32)[None, :]
    noche = np.array([0x12, 0x0E, 0x2E], np.float32) / 255
    alba = np.array([0x3A, 0x2A, 0x86], np.float32) / 255
    cerca = np.exp(-(((x - 0.5) / 0.52) ** 2 + ((y - 0.62) / 0.62) ** 2))[..., None]
    escena = noche + (alba - noche) * cerca * 0.9
    # La repisa: la tabla vista un poco desde arriba, su canto con luz y la sombra de abajo.
    fondo, frente = suelo - 40, suelo + 12
    tabla = np.linspace(0, 1, frente - fondo, dtype=np.float32)[:, None, None]
    escena[fondo:frente] = escena[fondo:frente] * (0.72 + 0.5 * tabla) + 0.012 + 0.03 * tabla
    escena[fondo - 26:fondo] *= np.linspace(1, 0.74, 26, dtype=np.float32)[:, None, None]
    escena[frente:] = escena[frente:] * np.linspace(0.5, 0.36, alto - frente, dtype=np.float32)[:, None, None]
    escena[frente:frente + 16] = escena[frente:frente + 16] * np.linspace(3.1, 2.0, 16, dtype=np.float32)[:, None, None] + 0.02
    escena[frente:frente + 2] += 0.15

    def pon(foto, centro, mide, brilla=0.0):
        nonlocal escena
        color, al = separa(foto)
        al = desvanece(al, 90)
        ys, xs = np.where(al > 0.92)
        k = mide / (ys.max() + 1 - ys.min())
        m = np.float32([[k, 0, centro - k * (xs.min() + xs.max()) / 2], [0, k, suelo - k * (ys.max() + 1)]])
        chico = min(1.0, k * 1.4)                           # borroso antes de achicar: sin dientes
        if chico < 1:
            color, al = cv2.GaussianBlur(color, (0, 0), 0.45 / k), cv2.GaussianBlur(al, (0, 0), 0.45 / k)
        c = cv2.warpAffine(color.astype(np.float32), m, (ancho, alto), flags=cv2.INTER_LINEAR)
        a = cv2.warpAffine(al.astype(np.float32), m, (ancho, alto), flags=cv2.INTER_LINEAR)[..., None]
        if brilla:
            halo = cv2.GaussianBlur(a[..., 0], (0, 0), 46)[..., None]
            escena = escena + halo * np.array([1.0, 0.62, 0.30], np.float32) * brilla
        escena = escena * (1 - a) + c * a

    pon(lee(fotos / "caracol-luz.png"), 318, 268, 0.42)
    ultimo = len(json.loads((fotos / "cajita.json").read_text())["abre"]) - 1
    pon(lee(fotos / f"cajita-{ultimo:02d}.png"), 706, 316, 0.12)
    grano = np.random.default_rng(7).normal(0, 0.006, (alto, ancho, 1)).astype(np.float32)
    foto = (np.clip(escena + grano, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(foto, "RGB").save(destino / "images/vista.jpg", quality=90, subsampling=0, optimize=True)
    return (destino / "images/vista.jpg").stat().st_size


def main():
    fotos = Path(sys.argv[1])
    destino = Path(sys.argv[2]) if len(sys.argv) > 2 else WIDGET
    c, piezas, centros, p1 = caracol(fotos, destino)
    k, p2 = cajita(fotos, destino)
    p3 = barra(fotos, destino)
    p4 = vista(fotos, destino)
    datos = {"caracol": {"ancho": c["ancho"], "alto": c["alto"], "piezas": piezas, "centros": centros, "boca": c["boca"]},
             "cajita": {q: k[q] for q in ("ancho", "alto", "origen", "largo", "atras", "arriba", "mira")} | {"cuadros": len(k["abre"])}}
    (destino / "ui/medidas.js").write_text(
        "// Dónde va cada pieza, en puntos de pantalla. Lo escribe assets/ambiente/hojas.py: no se edita a mano.\n"
        "// SPDX-FileCopyrightText: 2026 Andromeda Linux\n// SPDX-License-Identifier: GPL-2.0-or-later\n.pragma library\n"
        + "".join(f"\nvar {n} = {json.dumps(v)};\n" for n, v in datos.items()), encoding="utf-8")
    print(f"caracol {p1 // 1024} KB · cajita {p2 // 1024} KB · barra {p3 // 1024} KB · vista {p4 // 1024} KB")


main()
