#!/usr/bin/env python3
"""Andromeda Linux — imágenes de los widgets (módulo QML org.andromeda.estilo).

Todo se dibuja aquí, sin fotos ajenas, en tamaño normal y doble (@2x, pantallas
de alta densidad):

  tarjeta.png   la tarjeta de cristal violeta con bisel, en nueve partes (BorderImage):
                anillo translúcido de radio 22, tarjeta interior de radio 16 con grano
                y un filo de luz arriba
  sombra.png    su sombra, solo por fuera de la tarjeta, también en nueve partes
  vidrio.png    el reflejo del vidrio que va encima de la aguja

El metrónomo, el vinilo, el botón de grabar, el cielo y los medidores salen de
assets/temas/objetos.py, que los hace del material de cada tema.

    python3 assets/widgets/generar.py <carpeta de salida>
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SS = 4  # sobremuestreo para bordes suaves
semilla = np.random.default_rng(20261208)


def lienzo(w, h):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))


def reducir(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


def mascara_redondeada(w, h, r, caja=None):
    """Máscara L de un rectángulo redondeado (en coordenadas ya sobremuestreadas)."""
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle(caja or (0, 0, w - 1, h - 1), radius=r, fill=255)
    return m


def grano(w, h, fuerza):
    """Ruido de luminancia centrado en 0, de -fuerza a +fuerza."""
    return semilla.normal(0.0, fuerza / 2.5, (h, w)).clip(-fuerza, fuerza)


def tarjeta(escala):
    lado = 192 * escala
    w = h = lado * SS
    im = lienzo(lado, lado)
    # Anillo exterior: 5 % de blanco con un filo de 10 %.
    exterior = mascara_redondeada(w, h, 22 * escala * SS)
    capa = Image.new("RGBA", (w, h), (255, 255, 255, 13))
    im.paste(capa, (0, 0), exterior)
    borde = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(borde)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=22 * escala * SS, outline=255, width=escala * SS)
    im.paste(Image.new("RGBA", (w, h), (232, 230, 255, 30)), (0, 0), borde)
    # Tarjeta interior: violeta noche con grano. El centro de la imagen se repite en
    # mosaico, así que aquí el color es parejo (un degradado haría franjas donde se
    # repite); la luz de arriba la pone Tarjeta.qml, estirada a la altura real.
    m = 6 * escala * SS
    interior = mascara_redondeada(w, h, 16 * escala * SS, (m, m, w - 1 - m, h - 1 - m))
    color = np.empty((h, w, 3), float)
    color[:] = np.array([28, 26, 68], float)
    color += grano(w // SS, h // SS, 7).repeat(SS, 0).repeat(SS, 1)[..., None]
    alfa = np.full((h, w), 214, float)
    rgba = np.dstack([color.clip(0, 255), alfa]).astype(np.uint8)
    im.paste(Image.fromarray(rgba, "RGBA"), (0, 0), interior)
    # Filo de luz arriba, que se apaga hacia los lados.
    luz = Image.new("L", (w, h), 0)
    ImageDraw.Draw(luz).rounded_rectangle((m, m, w - 1 - m, h - 1 - m), radius=16 * escala * SS,
                                          outline=255, width=escala * SS)
    caida = np.clip(1.0 - (np.arange(h) - m) / (40 * escala * SS), 0, 1)[:, None]
    luz = Image.fromarray((np.asarray(luz, float) * caida * 0.16).astype(np.uint8), "L")
    im.paste(Image.new("RGBA", (w, h), (255, 255, 255, 255)), (0, 0), luz)
    return reducir(im, lado, lado)


def sombra(escala):
    lado = 192 * escala
    margen = 48 * escala
    im = Image.new("L", (lado, lado), 0)
    caja = (margen, margen + 12 * escala, lado - margen, lado - margen + 12 * escala)
    ImageDraw.Draw(im).rounded_rectangle(caja, radius=22 * escala, fill=150)
    im = im.filter(ImageFilter.GaussianBlur(18 * escala))
    # Por dentro de la tarjeta no hay sombra: se vería a través del cristal.
    hueco = Image.new("L", (lado, lado), 0)
    ImageDraw.Draw(hueco).rounded_rectangle((margen, margen, lado - margen, lado - margen),
                                            radius=22 * escala, fill=255)
    alfa = np.asarray(im, float) * (1 - np.asarray(hueco, float) / 255)
    rgba = np.zeros((lado, lado, 4), np.uint8)
    rgba[..., 0:3] = (4, 3, 16)
    rgba[..., 3] = alfa.clip(0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def vidrio(escala):
    w, h = 92 * escala, 52 * escala
    W, H = w * SS, h * SS
    xx = np.linspace(0, 1, W)[None, :]
    yy = np.linspace(0, 1, H)[:, None]
    # Un reflejo diagonal suave en la mitad de arriba.
    banda = np.clip(1 - np.abs((xx * 0.8 + yy) - 0.45) / 0.18, 0, 1) * (yy < 0.7)
    alfa = (banda * 46).astype(np.uint8)
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., 0:3] = 255
    rgba[..., 3] = alfa
    im = Image.fromarray(rgba, "RGBA")
    mascara = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, W - 1, H - 1), radius=8 * escala * SS, fill=255)
    salida = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    salida.paste(im, (0, 0), mascara)
    return reducir(salida, w, h)


def main():
    salida = Path(sys.argv[1] if len(sys.argv) > 1 else "salida")
    salida.mkdir(parents=True, exist_ok=True)
    for nombre, hacer in (("tarjeta", tarjeta), ("sombra", sombra), ("vidrio", vidrio)):
        for escala, sufijo in ((1, ""), (2, "@2x")):
            hacer(escala).save(salida / f"{nombre}{sufijo}.png", optimize=True)
    print("listo:", ", ".join(sorted(p.name for p in salida.glob("*.png"))))


if __name__ == "__main__":
    main()
