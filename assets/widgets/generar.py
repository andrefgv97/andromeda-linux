#!/usr/bin/env python3
"""Andromeda Linux — imágenes de los widgets (módulo QML org.andromeda.estilo).

Todo se dibuja aquí, sin fotos ajenas, en tamaño normal y doble (@2x, pantallas
de alta densidad):

  tarjeta.png   la tarjeta de cristal violeta con bisel, en nueve partes (BorderImage):
                anillo translúcido de radio 22, tarjeta interior de radio 16 con grano
                y un filo de luz arriba
  sombra.png    su sombra, solo por fuera de la tarjeta, también en nueve partes
  esfera.png    la carátula de crema de un medidor de aguja, con escala y zona roja
  vidrio.png    el reflejo del vidrio que va encima de la aguja
  metronomo.png la caja del metrónomo (sin péndulo, que se mueve en QML)
  vinilo.png    un disco de vinilo con surcos y el centro libre para la portada
  grabar.png    el botón de la grabadora de ideas: una gota de laca rosa con aro claro
  cielo.png     el disco del cielo (mapa de esta noche): azul noche, círculos de altura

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


def esfera(escala):
    w, h = 92 * escala, 52 * escala
    W, H = w * SS, h * SS
    y = np.linspace(0, 1, H)[:, None]
    crema = np.array([245, 239, 217], float) * (1 - y[..., None]) + np.array([227, 217, 184], float) * y[..., None]
    crema = np.broadcast_to(crema, (H, W, 3)).copy()
    crema += grano(w, h, 9).repeat(SS, 0).repeat(SS, 1)[..., None]
    # Viñeta: los bordes un poco más oscuros, como papel viejo bajo un vidrio.
    xx = np.linspace(-1, 1, W)[None, :]
    yy = np.linspace(-1, 1, H)[:, None]
    crema *= (1 - 0.10 * (xx ** 2 + yy ** 2))[..., None]
    base = Image.fromarray(np.dstack([crema.clip(0, 255), np.full((H, W), 255)]).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(base)
    # Escala: un arco con su centro por debajo de la carátula, donde nace la aguja.
    cx, cy = W / 2, 58 * escala * SS
    r = 44 * escala * SS
    tinta = (60, 40, 20, 150)
    caja = (cx - r, cy - r, cx + r, cy + r)
    d.arc(caja, 270 - 45, 270 + 45, fill=tinta, width=max(1, int(1.2 * escala * SS)))
    rojo = (225, 29, 72, 255)
    d.arc(caja, 270 + 24, 270 + 45, fill=rojo, width=int(3 * escala * SS))
    for i in range(11):
        ang = math.radians(-45 + 9 * i)
        largo = (6 if i % 5 == 0 else 3.5) * escala * SS
        x1 = cx + r * math.sin(ang)
        y1 = cy - r * math.cos(ang)
        x2 = cx + (r - largo) * math.sin(ang)
        y2 = cy - (r - largo) * math.cos(ang)
        d.line((x1, y1, x2, y2), fill=rojo if i >= 8 else tinta, width=max(1, int(1.1 * escala * SS)))
    # Esquinas: redondas arriba (8) y apenas abajo (4).
    mascara = Image.new("L", (W, H), 0)
    dm = ImageDraw.Draw(mascara)
    dm.rounded_rectangle((0, 0, W - 1, H - 1 + 8 * escala * SS), radius=8 * escala * SS, fill=255)
    dm.rectangle((0, H - 4 * escala * SS, W - 1, H - 1), fill=0)
    dm.rounded_rectangle((0, 0, W - 1, H - 1), radius=4 * escala * SS, fill=255)
    dm.rounded_rectangle((0, 0, W - 1, H - 1 - 8 * escala * SS), radius=8 * escala * SS, fill=255)
    salida = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    salida.paste(base, (0, 0), mascara)
    # Sombra interior arriba: la carátula está hundida en la caja.
    sombra_int = np.zeros((H, W, 4), np.uint8)
    caida = np.clip(1 - np.arange(H) / (6 * escala * SS), 0, 1) * 90
    sombra_int[..., 3] = caida[:, None].astype(np.uint8)
    capa = Image.fromarray(sombra_int, "RGBA")
    salida = Image.alpha_composite(salida, Image.composite(capa, Image.new("RGBA", (W, H)), mascara))
    return reducir(salida, w, h)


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


def metronomo(escala):
    w, h = 100 * escala, 150 * escala
    W, H = w * SS, h * SS
    S = escala * SS
    xx = np.linspace(0, 1, W)[None, :]
    # Laca violeta: más clara al centro, como un cuerpo redondeado.
    centro = np.exp(-((xx - 0.5) ** 2) / 0.05)
    oscuro = np.array([42, 33, 104], float)
    claro = np.array([91, 71, 201], float)
    color = oscuro + (claro - oscuro) * centro[..., None]
    color = np.broadcast_to(color, (H, W, 3)).copy()
    color += grano(w, h, 5).repeat(SS, 0).repeat(SS, 1)[..., None]
    cuerpo = Image.fromarray(np.dstack([color.clip(0, 255), np.full((H, W), 255)]).astype(np.uint8), "RGBA")
    forma = Image.new("L", (W, H), 0)
    df = ImageDraw.Draw(forma)
    df.polygon([(38 * S, 8 * S), (62 * S, 8 * S), (88 * S, 142 * S), (12 * S, 142 * S)], fill=255)
    salida = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    salida.paste(cuerpo, (0, 0), forma)
    d = ImageDraw.Draw(salida)
    d.polygon([(38 * S, 8 * S), (62 * S, 8 * S), (88 * S, 142 * S), (12 * S, 142 * S)],
              outline=(232, 230, 255, 70), width=S)
    # Ventana oscura donde se mueve el péndulo.
    d.polygon([(44 * S, 20 * S), (56 * S, 20 * S), (70 * S, 96 * S), (30 * S, 96 * S)], fill=(11, 11, 30, 150))
    # Escala de tempos grabada en la ventana.
    for i in range(9):
        yy0 = (26 + i * 8) * S
        d.line((47 * S, yy0, 53 * S, yy0), fill=(232, 230, 255, 60), width=max(1, S // 2))
    # Base.
    d.rounded_rectangle((12 * S, 132 * S, 88 * S, 142 * S), radius=3 * S, fill=(26, 21, 69, 255))
    # Brillo de laca a la izquierda.
    brillo = Image.new("L", (W, H), 0)
    ImageDraw.Draw(brillo).polygon([(41 * S, 10 * S), (45 * S, 10 * S), (24 * S, 130 * S), (19 * S, 130 * S)], fill=60)
    brillo = brillo.filter(ImageFilter.GaussianBlur(2 * S))
    salida.paste(Image.new("RGBA", (W, H), (255, 255, 255, 255)), (0, 0), brillo)
    return reducir(salida, w, h)


def vinilo(escala):
    lado = 110 * escala
    L = lado * SS
    yy, xx = np.mgrid[0:L, 0:L]
    r = np.hypot(xx - L / 2, yy - L / 2) / (L / 2)
    base = np.array([16, 14, 44], float)
    surcos = 0.5 + 0.5 * np.sin(r * 2 * math.pi * 38)
    color = base + 10 * surcos[..., None]
    # Reflejo en cruz de un vinilo bajo la luz.
    ang = np.arctan2(yy - L / 2, xx - L / 2)
    reflejo = (np.cos(2 * ang) ** 8) * 22 * (r > 0.38)
    color += reflejo[..., None]
    alfa = np.where(r <= 1, 255, 0)
    # Centro libre para la portada (r < 0.36) con un aro.
    alfa = np.where(r < 0.34, 0, alfa)
    rgba = np.dstack([color.clip(0, 255), alfa]).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA")
    d = ImageDraw.Draw(im)
    for radio, tono in ((0.995, (232, 230, 255, 40)), (0.36, (232, 230, 255, 70))):
        rr = radio * L / 2
        d.ellipse((L / 2 - rr, L / 2 - rr, L / 2 + rr, L / 2 + rr), outline=tono, width=SS)
    return reducir(im, lado, lado)


def grabar(escala):
    lado = 72 * escala
    L = lado * SS
    yy, xx = (np.mgrid[0:L, 0:L] + 0.5) / L
    r = np.hypot(xx - 0.5, yy - 0.5) / 0.5
    # Laca rosa iluminada desde arriba a la izquierda: clara, rosa y frambuesa en el borde.
    luz = np.clip(np.hypot(xx - 0.40, yy - 0.33) / 0.66, 0, 1)[..., None]
    claro, medio, oscuro = (np.array(c, float) for c in ((251, 207, 232), (244, 114, 182), (176, 22, 88)))
    color = np.where(luz < 0.42, claro + (medio - claro) * (luz / 0.42),
                     medio + (oscuro - medio) * ((luz - 0.42) / 0.58))
    # Abajo, donde la gota se apoya, un poco más oscuro.
    color *= (1 - 0.22 * np.clip((yy - 0.5) / 0.5, 0, 1) ** 2)[..., None]
    color += grano(lado, lado, 6).repeat(SS, 0).repeat(SS, 1)[..., None]
    alfa = np.where(r <= 1, 255, 0)
    im = Image.fromarray(np.dstack([color.clip(0, 255), alfa]).astype(np.uint8), "RGBA")
    # Brillo de la gota arriba a la izquierda.
    brillo = Image.new("L", (L, L), 0)
    ImageDraw.Draw(brillo).ellipse((0.22 * L, 0.13 * L, 0.56 * L, 0.36 * L), fill=150)
    brillo = brillo.filter(ImageFilter.GaussianBlur(3 * escala * SS))
    im.paste(Image.new("RGBA", (L, L), (255, 255, 255, 255)), (0, 0), brillo)
    # Aro claro de 3 px por fuera, como en el lienzo.
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, L - 1, L - 1), outline=(240, 238, 255, 222), width=3 * escala * SS)
    return reducir(im, lado, lado)


def cielo(escala):
    lado = 130 * escala
    L = lado * SS
    yy, xx = (np.mgrid[0:L, 0:L] + 0.5) / L
    r = np.hypot(xx - 0.5, yy - 0.5) / 0.5
    # Más oscuro en el cenit y con un resplandor violeta tenue hacia el horizonte.
    cenit, horizonte = np.array((7, 7, 24), float), np.array((24, 20, 58), float)
    t = np.clip(r, 0, 1)[..., None] ** 2.2
    color = cenit + (horizonte - cenit) * t
    color += grano(lado, lado, 5).repeat(SS, 0).repeat(SS, 1)[..., None]
    alfa = np.where(r <= 1, 250, 0)
    im = Image.fromarray(np.dstack([color.clip(0, 255), alfa]).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    # Círculos de 30° y 60° de altura, apenas visibles, y el filo del horizonte.
    for frac, tono in ((2 / 3, (232, 230, 255, 26)), (1 / 3, (232, 230, 255, 20)), (0.995, (232, 230, 255, 54))):
        rr = frac * L / 2
        d.ellipse((L / 2 - rr, L / 2 - rr, L / 2 + rr, L / 2 + rr), outline=tono, width=escala * SS)
    return reducir(im, lado, lado)


def main():
    salida = Path(sys.argv[1] if len(sys.argv) > 1 else "salida")
    salida.mkdir(parents=True, exist_ok=True)
    for nombre, hacer in (("tarjeta", tarjeta), ("sombra", sombra), ("esfera", esfera), ("vidrio", vidrio),
                          ("metronomo", metronomo), ("vinilo", vinilo), ("grabar", grabar), ("cielo", cielo)):
        for escala, sufijo in ((1, ""), (2, "@2x")):
            hacer(escala).save(salida / f"{nombre}{sufijo}.png", optimize=True)
    print("listo:", ", ".join(sorted(p.name for p in salida.glob("*.png"))))


if __name__ == "__main__":
    main()
