"""Las poses de Sudo en Despegue: pasa los retratos de assets/sudo3d (retratos.py, «despegue»)
a los PNG que usa la ventana, a tamaño normal y al doble.

    python3 sudo.py <carpeta de los retratos> <carpeta de imágenes de Despegue>

Cada pose lleva además dos cuadros que se ponen encima: `-parpadea` (los ojos cerrados) y
`-habla` (el pico movido). Solo traen lo que cambia; lo demás es transparente.

Los retratos no llevan sombra ni llamas: Despegue las dibuja aparte, para que la sombra se
quede abajo cuando Sudo flota y las llamas titilen.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

POSES = ("piloto", "piloto-saluda", "superusuario", "dj")
GESTOS = ("parpadea", "habla")


def reducir(im, ancho, alto):
    """Con el color premultiplicado, para que las orillas de las plumas no salgan oscuras."""
    a = np.asarray(im, np.float32) / 255
    a = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]])
    b = np.stack([np.asarray(Image.fromarray(a[..., k]).resize((ancho, alto), Image.LANCZOS)) for k in range(4)], -1)
    b[..., :3] = np.where(b[..., 3:] > 1e-3, b[..., :3] / np.maximum(b[..., 3:], 1e-3), 0)
    return Image.fromarray(np.round(np.clip(b, 0, 1) * 255).astype(np.uint8))


def solo_lo_que_cambia(im, gesto, orilla):
    """El gesto con todo transparente, menos donde se nota distinto de la pose."""
    a, b = np.asarray(im, np.int16), np.asarray(gesto, np.int16)
    cambia = Image.fromarray(((np.abs(a - b)[..., :3].max(-1) > 16) * 255).astype(np.uint8))
    # Sin los puntitos sueltos del grano, y con una orilla suave alrededor.
    cambia = cambia.filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.MaxFilter(2 * orilla + 1)).filter(ImageFilter.GaussianBlur(orilla / 2))
    b = np.asarray(gesto).copy()
    b[..., 3] = np.minimum(b[..., 3], np.asarray(cambia))
    b[b[..., 3] == 0] = 0
    return Image.fromarray(b)


def main():
    entra, sale = Path(sys.argv[1]), Path(sys.argv[2])
    for pose in POSES:
        im = Image.open(entra / f"{pose}.png").convert("RGBA")
        if im.size != (520, 640):
            sys.exit(f"{pose}.png mide {im.size}; se esperaba 520 × 640")
        chica = reducir(im, 260, 320)
        im.save(sale / f"sudo-{pose}@2x.png", optimize=True)
        chica.save(sale / f"sudo-{pose}.png", optimize=True)
        for gesto in GESTOS:
            entero = im.copy()
            entero.alpha_composite(Image.open(entra / f"{pose}-{gesto}.png").convert("RGBA"))
            solo_lo_que_cambia(im, entero, 4).save(sale / f"sudo-{pose}-{gesto}@2x.png", optimize=True)
            solo_lo_que_cambia(chica, reducir(entero, 260, 320), 2).save(sale / f"sudo-{pose}-{gesto}.png", optimize=True)
        print(f"sudo-{pose}.png y @2x, con {' y '.join(GESTOS)}")


if __name__ == "__main__":
    main()
