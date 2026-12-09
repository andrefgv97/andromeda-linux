"""La marca de Andromeda para el instalador (Anaconda, el de Fedora).

Anaconda dibuja a la izquierda una franja (el 15 % del ancho de la ventana) con un
fondo y un logo, y arriba de cada pantalla una barra; los toma de la hoja de estilo
que el perfil de Fedora carga, /usr/share/anaconda/pixmaps/fedora.css. La ISO lleva
un updates.img con esa hoja reemplazada por la de Andromeda y estas imágenes:

    sidebar-bg.png     el cielo y la galaxia del fondo de Andromeda, en vertical
    sidebar-logo.png   el emblema y «ANDROMEDA Linux», cromado como en Despegue
    topbar-bg.png      la barra de arriba: una franja oscura del mismo cielo

    python3 generar.py <carpeta del repo> <destino>
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

NOCHE = (11, 11, 30)


def oscurecer(imagen, arriba, abajo):
    """Un velo de noche que va de `arriba` a `abajo` (opacidad de 0 a 1) a lo alto."""
    ancho, alto = imagen.size
    velo = np.linspace(arriba, abajo, alto)[:, None, None]
    pix = np.asarray(imagen.convert("RGB"), dtype=float)
    pix = pix * (1 - velo) + np.array(NOCHE) * velo
    return Image.fromarray(np.clip(pix, 0, 255).astype(np.uint8), "RGB")


def franja(cielo):
    """Una tajada vertical del fondo, centrada en la galaxia (al 58 % del ancho)."""
    ancho, alto = cielo.size
    w = int(alto * 0.3)
    x = int(ancho * 0.58 - w / 2)
    tajada = cielo.crop((x, 0, x + w, alto)).resize((600, 2000), Image.LANCZOS)
    # Más oscura arriba, donde va el logo, y un poco abajo.
    tajada = oscurecer(tajada, 0.0, 0.0)
    y = np.linspace(0, 1, 2000)
    velo = np.clip(0.55 - y * 1.6, 0, 0.55) + np.clip((y - 0.8) * 1.5, 0, 0.3)
    pix = np.asarray(tajada, dtype=float)
    pix = pix * (1 - velo[:, None, None]) + np.array(NOCHE) * velo[:, None, None]
    # Un filo de luz violeta en el borde derecho, como el canto de un cristal.
    borde = np.clip(1 - (599 - np.arange(600)) / 6, 0, 1)[None, :, None]
    pix = pix * (1 - 0.35 * borde) + np.array((139, 92, 246)) * 0.35 * borde
    return Image.fromarray(np.clip(pix, 0, 255).astype(np.uint8), "RGB")


def barra(cielo):
    """La barra de arriba de cada pantalla: una franja oscura del cielo con grano."""
    ancho, alto = cielo.size
    tira = cielo.crop((0, int(alto * 0.06), ancho, int(alto * 0.06) + int(ancho / 24))).resize((2400, 100), Image.LANCZOS)
    tira = ImageEnhance.Brightness(tira).enhance(0.55)
    pix = np.asarray(tira, dtype=float)
    tinte = np.array((34, 22, 80))
    pix = pix * 0.75 + tinte * 0.25
    # Filo de luz abajo.
    pix[-2:, :, :] = pix[-2:, :, :] * 0.5 + np.array((139, 92, 246)) * 0.5
    return Image.fromarray(np.clip(pix, 0, 255).astype(np.uint8), "RGB")


def logo(repo):
    """El emblema arriba y «ANDROMEDA» con «Linux» debajo, como en la pantalla de carga."""
    letras = repo / "system_files/usr/share/fonts/andromeda"
    ancho, alto = 560, 470
    lienzo = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "emblema.png"
        subprocess.run(["rsvg-convert", "-w", "250", "-h", "250", "-o", str(png),
                        str(repo / "system_files/usr/share/icons/hicolor/scalable/apps/andromeda-logo.svg")], check=True)
        emblema = Image.open(png).convert("RGBA")
    # Un halo suave detrás del emblema.
    halo = Image.new("L", (ancho, alto), 0)
    ImageDraw.Draw(halo).ellipse((ancho / 2 - 150, 10, ancho / 2 + 150, 290), fill=120)
    halo = halo.filter(ImageFilter.GaussianBlur(40))
    capa = Image.new("RGBA", (ancho, alto), (139, 92, 246, 0))
    capa.putalpha(halo)
    lienzo.alpha_composite(capa)
    lienzo.alpha_composite(emblema, ((ancho - 250) // 2, 25))

    marca = ImageFont.truetype(str(letras / "Syncopate-Bold.ttf"), 62)
    linux = ImageFont.truetype(str(letras / "Tomorrow-Light.ttf"), 50)
    texto = "ANDROMEDA"
    espacio = 9
    medir = ImageDraw.Draw(Image.new("L", (1, 1)))
    total = sum(medir.textlength(c, font=marca) for c in texto) + espacio * (len(texto) - 1)
    escala = min(1, (ancho - 20) / total)
    if escala < 1:
        marca = ImageFont.truetype(str(letras / "Syncopate-Bold.ttf"), int(62 * escala))
        espacio = int(espacio * escala)
        total = sum(medir.textlength(c, font=marca) for c in texto) + espacio * (len(texto) - 1)

    mascara = Image.new("L", (ancho, alto), 0)
    d = ImageDraw.Draw(mascara)
    x = (ancho - total) / 2
    base = 360
    for c in texto:
        d.text((x, base), c, font=marca, fill=255, anchor="ls")
        x += medir.textlength(c, font=marca) + espacio
    # Metal: claro arriba, se parte en el horizonte y baja a lila.
    v = (np.arange(alto) - (base - 50)) / 50
    paradas = [(-0.1, (255, 255, 255)), (0.45, (236, 232, 255)), (0.52, (190, 176, 255)),
               (0.58, (220, 212, 255)), (1.0, (167, 139, 250))]
    pos = [p for p, _ in paradas]
    columna = np.stack([np.interp(v, pos, [c[i] for _, c in paradas]) for i in range(3)], axis=1)
    metal = np.repeat(columna[:, None, :], ancho, axis=1)
    metal = metal * (1 + np.random.default_rng(5).normal(0, 0.04, (alto, ancho, 1)))
    capa_marca = Image.fromarray(np.clip(metal, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    capa_marca.putalpha(mascara)
    brillo = mascara.filter(ImageFilter.GaussianBlur(8)).point(lambda a: int(a * 0.5))
    luz = Image.new("RGBA", (ancho, alto), (139, 92, 246, 0))
    luz.putalpha(brillo)
    lienzo.alpha_composite(luz)
    lienzo.alpha_composite(capa_marca)

    d = ImageDraw.Draw(lienzo)
    d.text((ancho / 2, base + 70), "Linux", font=linux, fill=(196, 181, 253, 255), anchor="ms")
    return lienzo


HOJA = """/* Andromeda Linux: la marca del instalador.
 * Sustituye a la hoja de Fedora (fedora.css) que el perfil de Fedora de Anaconda
 * carga como custom_stylesheet. La genera assets/instalador/generar.py.
 */

@define-color andromeda_noche #0B0B1E;
@define-color andromeda_violeta #8B5CF6;
@define-color anaconda_bg_color #120E2E;

/* La franja de la izquierda: el cielo con la galaxia. */
.logo-sidebar {
    background-color: @andromeda_noche;
    background-image: url('/usr/share/anaconda/pixmaps/sidebar-bg.png');
    background-repeat: no-repeat;
    background-position: 50% 50%;
    background-size: cover;
}

/* El logo arriba, a lo ancho de la franja. */
.logo {
    background-image: url('/usr/share/anaconda/pixmaps/sidebar-logo.png');
    background-repeat: no-repeat;
    background-position: 50% 24px;
    background-size: 84% auto;
    background-color: transparent;
}

/* La barra de arriba de cada pantalla, con el botón «Listo». */
AnacondaSpokeWindow #nav-box {
    background-color: @anaconda_bg_color;
    background-image: url('/usr/share/anaconda/pixmaps/topbar-bg.png');
    background-repeat: no-repeat;
    background-position: 0 50%;
    background-size: cover;
    color: white;
}

/* Los botones principales (Continuar, Empezar la instalación…) en violeta. */
button.suggested-action {
    background-image: linear-gradient(to bottom, #A78BFA, #7C3AED);
    border-color: #5B21B6;
    color: white;
    text-shadow: none;
}

button.suggested-action:hover {
    background-image: linear-gradient(to bottom, #B9A2FF, #8B5CF6);
}

button.suggested-action:active {
    background-image: linear-gradient(to bottom, #7C3AED, #6D28D9);
}
"""


def main():
    repo = Path(sys.argv[1]).resolve()
    destino = Path(sys.argv[2])
    destino.mkdir(parents=True, exist_ok=True)
    cielo = Image.open(repo / "system_files/usr/share/wallpapers/AndromedaCosmico/contents/images/3840x2160.jpg").convert("RGB")
    franja(cielo).save(destino / "sidebar-bg.png", optimize=True)
    barra(cielo).save(destino / "topbar-bg.png", optimize=True)
    logo(repo).save(destino / "sidebar-logo.png", optimize=True)
    (destino / "andromeda.css").write_text(HOJA, encoding="utf-8")
    print("listo:", destino)


if __name__ == "__main__":
    main()
