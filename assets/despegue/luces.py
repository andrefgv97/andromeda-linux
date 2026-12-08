"""Las luces de Despegue en PNG: la llama de la mochila cohete de Sudo, los brillos
de la constelación, los destellos de estrella y el rótulo «ANDROMEDA Linux» de la
intro, cromado y con grano. Todo se dibuja aquí con degradados y desenfoque, para
que en la app solo se muevan y no haya que calcular sombras ni efectos.

    python3 luces.py <carpeta> <carpeta de letras>
        escribe llama.png, brillo-cian.png, brillo-violeta.png, sombra.png,
        destello.png y rotulo.png, con sus @2x. Las letras son Syncopate Bold y
        Tomorrow Light (las del tema).
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont


def mancha(ancho, alto, colores, forma):
    """Una mancha de luz: forma(x, y) da de 0 (centro) a 1 (borde) y colores son
    (distancia, (r, g, b, a)) ordenados del centro hacia afuera."""
    y, x = np.mgrid[0:alto, 0:ancho].astype(float)
    d = forma((x + 0.5) / ancho, (y + 0.5) / alto)
    pix = np.zeros((alto, ancho, 4))
    pasos = [p for p, _ in colores]
    for canal in range(4):
        valores = [c[canal] for _, c in colores]
        pix[..., canal] = np.interp(d, pasos, valores)
    return Image.fromarray(np.clip(pix, 0, 255).astype(np.uint8), "RGBA")


def llama(escala):
    """Una gota alargada hacia abajo: blanca y cian arriba (la tobera), violeta al final."""
    ancho, alto = 48 * escala, 120 * escala

    def forma(u, v):
        # Redonda arriba (la tobera), más ancha en el primer tercio y afilada abajo.
        mitad = 0.34 * np.clip(1.15 - 1.05 * np.abs(v - 0.2) / 0.8, 0, 1) + 0.03
        lado = np.abs(u - 0.5) / mitad
        arriba = np.clip((0.12 - v) / 0.1, 0, None)
        return np.maximum(np.hypot(lado, arriba), (v - 0.04) / 0.96)

    imagen = mancha(ancho, alto, [
        (0.0, (255, 255, 255, 255)),
        (0.3, (165, 243, 252, 235)),
        (0.6, (34, 211, 238, 150)),
        (0.85, (139, 92, 246, 60)),
        (1.0, (139, 92, 246, 0)),
    ], forma)
    return imagen.filter(ImageFilter.GaussianBlur(2.2 * escala))


def brillo(color, escala):
    lado = 64 * escala
    r, g, b = color

    def forma(u, v):
        return np.hypot(u - 0.5, v - 0.5) / 0.5

    return mancha(lado, lado, [
        (0.0, (r, g, b, 200)),
        (0.25, (r, g, b, 120)),
        (0.6, (r, g, b, 35)),
        (1.0, (r, g, b, 0)),
    ], forma)


def sombra(escala):
    """La sombra de Sudo en el suelo: una elipse oscura y difusa."""
    ancho, alto = 160 * escala, 32 * escala

    def forma(u, v):
        return np.hypot((u - 0.5) / 0.5, (v - 0.5) / 0.5)

    imagen = mancha(ancho, alto, [
        (0.0, (3, 2, 12, 170)),
        (0.5, (3, 2, 12, 110)),
        (1.0, (3, 2, 12, 0)),
    ], forma)
    return imagen.filter(ImageFilter.GaussianBlur(1.5 * escala))


def destello(escala):
    """Una estrella de cuatro puntas, blanca con el corazón cian, sobre su halo."""
    lado = 48 * escala
    grande = lado * 4
    c = grande / 2
    figura = Image.new("L", (grande, grande), 0)
    d = ImageDraw.Draw(figura)
    largo, cintura = grande * 0.48, grande * 0.07
    d.polygon([(c, c - largo), (c + cintura, c - cintura), (c + largo, c), (c + cintura, c + cintura),
               (c, c + largo), (c - cintura, c + cintura), (c - largo, c), (c - cintura, c - cintura)], fill=255)
    figura = figura.resize((lado, lado), Image.LANCZOS)
    halo = mancha(lado, lado, [(0.0, (165, 243, 252, 150)), (0.35, (34, 211, 238, 60)), (1.0, (34, 211, 238, 0))],
                  lambda u, v: np.hypot(u - 0.5, v - 0.5) / 0.5)
    blanco = Image.new("RGBA", (lado, lado), (255, 255, 255, 0))
    blanco.putalpha(figura)
    halo.alpha_composite(blanco)
    return halo


def rotulo(escala, letras):
    """«ANDROMEDA Linux» como en la pantalla de carga, pero cromado: la marca en Syncopate
    Bold, espaciada, con un degradado de metal que se parte en el horizonte, grano fino
    y un halo violeta y cian; «Linux» en Tomorrow Light, lila."""
    tam = 50 * escala
    marca = ImageFont.truetype(str(letras / "Syncopate-Bold.ttf"), tam)
    linux = ImageFont.truetype(str(letras / "Tomorrow-Light.ttf"), tam)
    espacio = 0.2 * tam
    texto = "ANDROMEDA"
    medir = ImageDraw.Draw(Image.new("L", (1, 1)))
    ancho_marca = sum(medir.textlength(ch, font=marca) for ch in texto) + espacio * (len(texto) - 1)
    ancho_linux = medir.textlength(" Linux", font=linux)
    borde = 28 * escala
    ancho = int(ancho_marca + ancho_linux + 2 * borde)
    alto = int(tam * 1.35 + 2 * borde)
    base = borde + tam  # la línea base

    mascara_marca = Image.new("L", (ancho, alto), 0)
    d = ImageDraw.Draw(mascara_marca)
    x = borde
    for ch in texto:
        d.text((x, base), ch, font=marca, fill=255, anchor="ls")
        x += medir.textlength(ch, font=marca) + espacio
    mascara_linux = Image.new("L", (ancho, alto), 0)
    ImageDraw.Draw(mascara_linux).text((x - espacio, base), " Linux", font=linux, fill=255, anchor="ls")

    # Metal: claro arriba, se parte en el horizonte (a media letra) y baja a violeta.
    arriba = base - tam * 0.74
    v = (np.arange(alto) - arriba) / (tam * 0.74)
    paradas = [(-0.1, (255, 255, 255)), (0.42, (236, 232, 255)), (0.5, (183, 168, 255)), (0.56, (214, 206, 255)),
               (1.0, (139, 92, 246)), (1.2, (120, 80, 230))]
    pos = [p for p, _ in paradas]
    columna = np.stack([np.interp(v, pos, [c[i] for _, c in paradas]) for i in range(3)], axis=1)
    metal = np.repeat(columna[:, None, :], ancho, axis=1)
    rng = np.random.default_rng(7)
    metal = metal * (1 + rng.normal(0, 0.045, (alto, ancho, 1)))
    capa_marca = Image.fromarray(np.clip(metal, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    capa_marca.putalpha(mascara_marca)

    lila = np.zeros((alto, ancho, 3))
    lila[...] = (196, 181, 253)
    lila = lila * (1 + rng.normal(0, 0.03, (alto, ancho, 1)))
    capa_linux = Image.fromarray(np.clip(lila, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    capa_linux.putalpha(mascara_linux)

    todo = ImageChops.lighter(mascara_marca, mascara_linux)
    resultado = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    for radio, color, fuerza in ((14, (139, 92, 246), 0.55), (4, (34, 211, 238), 0.35)):
        halo = todo.filter(ImageFilter.GaussianBlur(radio * escala)).point(lambda a, f=fuerza: int(a * f))
        capa = Image.new("RGBA", (ancho, alto), color + (0,))
        capa.putalpha(halo)
        resultado.alpha_composite(capa)
    resultado.alpha_composite(capa_marca)
    resultado.alpha_composite(capa_linux)
    return resultado


def main():
    destino = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    letras = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    destino.mkdir(parents=True, exist_ok=True)
    for escala, sufijo in ((1, ""), (2, "@2x")):
        destello(escala).save(destino / f"destello{sufijo}.png", optimize=True)
        if letras:
            rotulo(escala, letras).save(destino / f"rotulo{sufijo}.png", optimize=True)
        llama(escala).save(destino / f"llama{sufijo}.png", optimize=True)
        brillo((34, 211, 238), escala).save(destino / f"brillo-cian{sufijo}.png", optimize=True)
        brillo((139, 92, 246), escala).save(destino / f"brillo-violeta{sufijo}.png", optimize=True)
        sombra(escala).save(destino / f"sombra{sufijo}.png", optimize=True)
    print("listo:", destino)


if __name__ == "__main__":
    main()
