#!/usr/bin/env python3
"""La portada de las notas de la 0.4: los ocho temas como discos, cada uno con su fondo moviéndose en la funda.

    PY assets/fotos/modelos/pared.py CARPETA 2400      la pared, los discos y Sudo, con Blender
    python3 assets/fotos/discos.py CARPETA VIDEOS      discos.jpg y discos.webp, en esta carpeta

VIDEOS es una carpeta con un video de cada fondo, a 1600×900 (FUNDAS dice cuáles y desde qué segundo). Lo que se
mueve se pega sobre la foto con la misma luz que le llega a cada funda; lo demás no cambia de un cuadro a otro, y por eso
la animación pesa poco. Necesita numpy, OpenCV, Pillow y ffmpeg.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: Apache-2.0
"""

import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = Path(__file__).resolve().parent
LETRAS = AQUI.parent.parent / "system_files/usr/share/fonts/andromeda"
LADO, CUADROS, POR_SEGUNDO, FUNDE = 640, 38, 12.5, 6
TRECE = "Los trece fondos nuevos.mp4"
BLANCO = np.float32([0.83, 1.0, 1.24])        # el balance de blancos: las lámparas son muy cálidas
# Cada funda: el video, desde qué segundo, qué cuadrado se recorta (x, y, lado), dónde va el título (en milésimas),
# su letra y sus tamaños, el color, lo que dice y cómo se llama su música.
FUNDAS = {
    "cosmico": (TRECE, 0.35, (542, 0, 900), (62, 66), "Syncopate-Bold.ttf", 74, "Tomorrow-Medium.ttf", "#f4ebff", ("Andromeda", "cósmico"), "Deriva"),
    "lino": (TRECE, 12.40, (430, 0, 900), (62, 40), "AlfaSlabOne-Regular.ttf", 104, "AlfaSlabOne-Regular.ttf", "#fff3dc", ("Lino", "y cuero"), "Siesta"),
    "cristal": (TRECE, 4.40, (560, 0, 900), (62, 46), "InstrumentSerif-Regular.ttf", 138, "InstrumentSans-Variable.ttf", "#ffffff", ("Cristal", "brillante"), "Vidrio"),
    "mercury": (TRECE, 40.40, (404, 0, 752), (62, 772), "MarcellusSC-Regular.ttf", 90, "AlegreyaSansAndromeda-Medium.ttf", "#f0cd86", ("Mercury oscuro",), "Opus nocturno"),
    "papel": (TRECE, 32.40, (560, 0, 900), (520, 236), "YoungSerif-Regular.ttf", 86, "Newsreader-Variable.ttf", "#5a2312", ("Cuero", "y papel"), "Vals de papel"),
    "consola": ("Fondo - Lluvia de codigo.mp4", 6.25, (262, 0, 900), (566, 70), "ChakraPetch-SemiBold.ttf", 84, "RedHatText-Variable.ttf", "#c6ffd2", ("Consola", "luminosa"), "Núcleo"),
    "metal": (TRECE, 20.40, (62, 0, 760), (62, 622), "BricolageGrotesque-Variable.ttf", 118, "HankenGrotesk-Variable.ttf", "#ffffff", ("Metal", "y tela"), "Turno de noche"),
    "mercuryclaro": (TRECE, 48.45, (404, 0, 752), (62, 772), "MarcellusSC-Regular.ttf", 90, "AlegreyaSansAndromeda-Medium.ttf", "#5c3510", ("Mercury claro",), "Rocío"),
}


def a_luz(x):
    x = x.astype(np.float32) / 255
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def a_pantalla(luz):
    x = np.clip(luz, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-7) ** (1 / 2.4) - 0.055)


def letra(nombre, px, peso=None):
    f = ImageFont.truetype(str(LETRAS / nombre), round(px))
    if peso and "Variable" in nombre:
        ejes = f.get_variation_axes()
        f.set_variation_by_axes([peso if a.get("name") in (b"Weight", "Weight") else a["default"] for a in ejes])
    return f


def titulo(cual):
    """Lo impreso en la funda: su color y qué tanto tapa."""
    *_, (x, y), nombre, talla, chica, color, dice, pieza = FUNDAS[cual]
    k = LADO / 1000
    capa = Image.new("L", (LADO, LADO))
    d = ImageDraw.Draw(capa)
    grande, menor = letra(nombre, talla * k, 780), letra(chica, 40 * k, 560)
    paso = talla * k * (1.22 if nombre.startswith("Sync") else 0.98 if nombre.startswith(("Instr", "Bric")) else 1.06)
    for i, linea in enumerate(dice):
        d.text((x * k, y * k + i * paso), linea, font=grande, fill=255)
    d.text((x * k + 2, y * k + len(dice) * paso + talla * k * 0.30), pieza, font=menor, fill=225)
    tapa = np.asarray(capa).astype(np.float32)[..., None] / 255
    tinta = np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    clara = tinta.mean() > 128
    sombra = np.asarray(capa.filter(ImageFilter.GaussianBlur(LADO * 0.018))).astype(np.float32)[..., None] / 255
    halo = np.clip(sombra * 1.9, 0, 1) * (0.62 if clara else 0.55)
    return tinta, tapa, halo, (0.0 if clara else 255.0)


def portada(cual, videos):
    """Los cuadros de una funda, en luz: dan la vuelta sin que se note dónde empiezan."""
    video, desde, (x, y, lado), *_ = FUNDAS[cual]
    orden = ["ffmpeg", "-v", "error", "-ss", str(desde), "-i", str(videos / video), "-vf",
             f"fps={POR_SEGUNDO},crop={lado}:{lado}:{x}:{y},scale={LADO}:{LADO}:flags=lanczos", "-frames:v", str(CUADROS + FUNDE), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    crudo = np.frombuffer(subprocess.run(orden, check=True, capture_output=True).stdout, np.uint8).reshape(-1, LADO, LADO, 3)
    assert len(crudo) == CUADROS + FUNDE, (cual, len(crudo))
    tinta, tapa, halo, fondo = titulo(cual)
    for i in range(CUADROS):
        q = crudo[i].astype(np.float32)
        if i < FUNDE:
            f = (i + 0.5) / FUNDE
            q = q * f + crudo[CUADROS + i].astype(np.float32) * (1 - f)
        q = q * (1 - halo) + fondo * halo
        yield a_luz(q * (1 - tapa) + tinta * tapa)


class Pared:
    def __init__(self, carpeta, ancho):
        p = np.load(carpeta / "pared.npz")
        self.foto, self.luz = p["foto"].astype(np.float32) * BLANCO, p["luz"].astype(np.float32)
        self.luz[..., :3] *= BLANCO
        alto = round(self.foto.shape[0] * ancho / self.foto.shape[1] / 2) * 2
        if ancho != self.foto.shape[1]:
            self.foto, self.luz = (cv2.resize(q, (ancho, alto), interpolation=cv2.INTER_AREA) for q in (self.foto, self.luz))
        self.ancho, self.alto = ancho, alto
        self.fundas = {}
        orillas = np.float32([(0, 0), (LADO, 0), (LADO, LADO), (0, LADO)])
        for cual, donde, promedio in zip(p["cuales"], p["donde"], p["promedio"]):
            q = np.float32(donde) * (ancho, alto)
            x0, y0 = np.maximum(np.floor(q.min(0)).astype(int) - 3, 0)
            x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int) + 3, (ancho, alto))
            zona = np.s_[y0:y1, x0:x1]
            dentro = self.dentro(q - (x0, y0), x1 - x0, y1 - y0)
            luz, tapa = self.luz[zona][..., :3] * 0.96 * dentro, np.clip(self.luz[zona][..., 3:], 0, 1) * dentro
            # Lo que brilla el barniz, a la mitad; y la luz, repartida, como con un filtro degradado en la lente.
            self.foto[zona] -= luz * promedio.astype(np.float32)
            self.foto[zona] *= 1 - 0.5 * tapa
            gris = luz @ np.float32([0.2126, 0.7152, 0.0722])[:, None]
            pareja = 0.92 * np.sqrt(np.maximum(gris, 1e-5) * np.maximum(tapa, 1e-3))
            luz = (luz * 0.6 + gris * 0.4) * np.where(gris > 1e-4, pareja / np.maximum(gris, 1e-4), 0)
            self.fundas[str(cual)] = (zona, cv2.getPerspectiveTransform(orillas, np.float32(q - (x0, y0))), luz)

    @staticmethod
    def dentro(q, ancho, alto):
        """La luz se midió con todas las fundas a la vista: aquí cuenta solo la de esta."""
        m = np.zeros((alto, ancho), np.uint8)
        cv2.fillConvexPoly(m, np.int32(np.round((q - q.mean(0)) * 1.02 + q.mean(0))), 1)
        return m[..., None].astype(np.float32)

    def con(self, portadas):
        x = self.foto.copy()
        for cual, (zona, m, luz) in self.fundas.items():
            alto, ancho = luz.shape[:2]
            p = portadas[cual]
            chica = max(ancho, alto) / LADO
            if chica < 0.7:                     # achicarla antes: si no, brincan los detalles finos
                lado = round(LADO * chica * 1.25)
                p = cv2.resize(p, (lado, lado), interpolation=cv2.INTER_AREA)
                m = m @ np.diag([LADO / lado, LADO / lado, 1.0])
            x[zona] += cv2.warpPerspective(p, m, (ancho, alto), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * luz
        return x


def revela(luz):
    """Derecha en las sombras y los medios; solo lo más vivo se encoge, para que ninguna luz se queme."""
    x = np.maximum(luz, 0) * 0.92
    codo = 0.50
    x = np.where(x < codo, x, codo + (1 - codo) * (1 - np.exp(-(x - codo) / (1 - codo))))
    return a_pantalla(x)


def main():
    carpeta, videos = Path(sys.argv[1]), Path(sys.argv[2])
    destino = Path(sys.argv[3]) if len(sys.argv) > 3 else AQUI
    pelis = {cual: list(portada(cual, videos)) for cual in FUNDAS}
    pared = Pared(carpeta, 2400)
    quieta = revela(pared.con({k: v[14] for k, v in pelis.items()}))
    grano = np.random.default_rng(4).normal(0, 1.3, quieta.shape[:2]).astype(np.float32)[..., None]
    Image.fromarray(np.clip(quieta * 255 + grano + 0.5, 0, 255).astype(np.uint8)).save(destino / "discos.jpg", quality=89, subsampling=0, progressive=True)
    pared = Pared(carpeta, 1760)
    cuadros = [Image.fromarray((revela(pared.con({k: v[i] for k, v in pelis.items()})) * 255 + 0.5).astype(np.uint8)) for i in range(CUADROS)]
    cuadros[0].save(destino / "discos.webp", save_all=True, append_images=cuadros[1:], duration=round(1000 / POR_SEGUNDO), loop=0, quality=74, method=5)
    for f in ("discos.jpg", "discos.webp"):
        print(f, (destino / f).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
