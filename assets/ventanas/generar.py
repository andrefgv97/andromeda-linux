#!/usr/bin/env python3
"""Andromeda Linux — imágenes de las ventanas Ecos, Cabinas y Cuarentena.

Tres objetos, uno por ventana, todos dibujados aquí:

  Ecos         un disco de vinilo cuyos surcos son las fechas de tus copias, con su brazo
  Cabinas      la sala de control de un estudio: espuma, marco de nogal, vidrio y consola
  Cuarentena   una cápsula de contención, el expediente en papel y los sellos de tinta

Las formas con volumen se dibujan en SVG (rsvg-convert) o con numpy, y encima llevan su
material: grano, veta, fibra o rayas de cepillado. Todo va al doble de tamaño.

    python3 assets/ventanas/generar.py          requiere numpy, pillow y rsvg-convert
"""

import io
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parents[2]
PLASMOIDES = REPO / "system_files/usr/share/plasma/plasmoids"
LETRAS = REPO / "system_files/usr/share/fonts/andromeda"
azar = np.random.default_rng(20261215)


# ── Herramientas ─────────────────────────────────────────────────────────────
def svg(ancho, alto, cuerpo, defs=""):
    """Un SVG de ancho × alto → arreglo RGBA en flotantes de 0 a 1."""
    texto = f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}" viewBox="0 0 {ancho} {alto}"><defs>{defs}</defs>{cuerpo}</svg>'
    png = subprocess.run(["rsvg-convert", "-w", str(ancho), "-h", str(alto)], input=texto.encode(), capture_output=True, check=True).stdout
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"), np.float32) / 255


def ruido(alto, ancho, celda, octavas=3):
    """Ruido suave en varias escalas, de 0 a 1, que además se puede repetir en mosaico."""
    total, peso = np.zeros((alto, ancho), np.float32), 0.0
    for o in range(octavas):
        ch, cw = (max(1, int(c / 2 ** o)) for c in (celda if isinstance(celda, tuple) else (celda, celda)))
        n, m = max(1, round(alto / ch)), max(1, round(ancho / cw))
        base = azar.random((n, m), np.float32)
        base = np.pad(base, ((2, 2), (2, 2)), mode="wrap")
        grande = np.asarray(Image.fromarray(base).resize((round(ancho * (m + 4) / m), round(alto * (n + 4) / n)), Image.BICUBIC), np.float32)
        y, x = round(2 * alto / n), round(2 * ancho / m)
        total += grande[y:y + alto, x:x + ancho] * 0.5 ** o
        peso += 0.5 ** o
    total /= peso
    return (total - total.min()) / max(1e-6, total.max() - total.min())


def grano(alto, ancho, fuerza):
    return azar.normal(0, fuerza, (alto, ancho)).astype(np.float32)


def guardar(a, carpeta, nombre, colores=None, paleta=False):
    destino = PLASMOIDES / f"org.andromeda.{carpeta}/contents/images"
    destino.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    if colores:                                       # texturas opacas: con paleta pesan la cuarta parte
        im = im.convert("RGB").quantize(colores, dither=Image.Dither.FLOYDSTEINBERG)
    if paleta == "fina":                              # la misma idea, sin perder los tonos tenues
        import imagequant
        im = imagequant.quantize_pil_image(im, dithering_level=1.0, max_colors=256, min_quality=0, max_quality=100)
    elif paleta:                                      # con grano encima, 256 colores no se notan
        im = im.quantize(256, method=Image.Quantize.FASTOCTREE)
    im.save(destino / f"{nombre}.png")
    print(f"{carpeta}/{nombre}.png", im.size, (destino / f"{nombre}.png").stat().st_size // 1024, "kB")
    return im


def polar(lado):
    y, x = np.mgrid[0:lado, 0:lado].astype(np.float32)
    x, y = (x - (lado - 1) / 2) / (lado / 2), (y - (lado - 1) / 2) / (lado / 2)
    return np.hypot(x, y), np.arctan2(y, x)


def escalon(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ── Ecos ─────────────────────────────────────────────────────────────────────
def disco():
    """El vinilo: surcos finos agrupados en pistas, polvo, borde y una etiqueta de papel."""
    lado = 1200
    r, _ = polar(lado)
    px = 2 / lado
    # El sonido grabado: la profundidad de los surcos cambia de una vuelta a otra.
    vueltas = azar.random(900).astype(np.float32)
    fino = np.interp(r.ravel(), np.linspace(0, 1, 900), vueltas).reshape(r.shape)
    volumen = np.interp(r.ravel(), np.linspace(0, 1, 60), np.convolve(azar.random(62), np.ones(3) / 3, "valid")).reshape(r.shape)
    surcos = (0.5 + 0.5 * np.sin(r * lado / 2 * 2 * math.pi / 3.4)) * 0.5 + fino * 0.5
    luz = 0.052 + 0.05 * surcos * (0.45 + volumen)
    for pista in (0.47, 0.585, 0.70, 0.83):           # los silencios entre canciones
        luz = np.where(np.abs(r - pista) < 0.006, 0.035, luz)
    luz = np.where((r < 0.40) & (r > 0.33), 0.045 + 0.02 * fino, luz)
    luz += grano(lado, lado, 0.004)
    color = np.stack([luz * 0.98, luz * 0.86, luz * 1.62], -1)
    # Borde: un labio redondeado que atrapa la luz.
    labio = np.exp(-((r - 0.985) / 0.006) ** 2)
    color += labio[..., None] * np.array([0.22, 0.19, 0.34])
    # Etiqueta de papel violeta con fibra, un aro impreso y el centro hundido.
    fibra = ruido(lado, lado, (5, 22), 3) * 0.5 + ruido(lado, lado, (22, 5), 3) * 0.5
    papel = np.stack([0.17 + 0.10 * fibra, 0.12 + 0.07 * fibra, 0.36 + 0.16 * fibra], -1)
    papel *= (1.12 - 0.5 * r / 0.33)[..., None]
    aro = np.exp(-((r - 0.305) / 0.0022) ** 2) + 0.7 * np.exp(-((r - 0.292) / 0.0012) ** 2)
    papel += aro[..., None] * np.array([0.10, 0.62, 0.72]) * 0.6
    dentro = 1 - escalon(0.33 - px, 0.33 + px, r)
    color = color * (1 - dentro[..., None]) + papel * dentro[..., None]
    color *= (1 - 0.55 * np.exp(-((r - 0.335) / 0.008) ** 2))[..., None]
    alfa = 1 - escalon(0.995 - px, 0.995 + px, r)
    guardar(np.dstack([color, alfa]), "ecos", "disco")


def disco_luz():
    """Los reflejos del vinilo, aparte: el disco gira y la luz se queda donde está la lámpara."""
    lado = 1200
    r, a = polar(lado)
    vueltas = azar.random(900).astype(np.float32)
    fino = np.interp(r.ravel(), np.linspace(0, 1, 900), vueltas).reshape(r.shape)
    moño = np.zeros_like(r)
    for angulo, ancho, fuerza in ((-2.25, 0.30, 0.62), (0.89, 0.22, 0.30), (-1.2, 0.10, 0.12)):
        d = np.angle(np.exp(1j * (a - angulo)))
        moño += fuerza * np.exp(-(d / ancho) ** 2)
    moño *= (0.55 + 0.45 * fino) * escalon(0.335, 0.40, r) * (1 - escalon(0.965, 0.99, r)) * (0.6 + 0.4 * r)
    # Los bordes del reflejo se abren en colores, como en un disco de verdad.
    d = np.angle(np.exp(1j * (a + 2.25)))
    color = np.stack([0.86 + 0.14 * np.tanh(d * 3), 0.86 - 0.10 * np.abs(np.tanh(d * 2)), np.ones_like(r)], -1)
    guardar(np.dstack([color, np.clip(moño * 0.62, 0, 1)]), "ecos", "disco-luz")


def metal(id_, claro="#F4F1FF", medio="#A9A3C9", oscuro="#3B3560", x1=0, y1=0, x2=1, y2=0):
    """Un degradado de cilindro de metal: filo, sombra, brillo y rebote."""
    return (f'<linearGradient id="{id_}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{oscuro}"/><stop offset=".22" stop-color="{medio}"/>'
            f'<stop offset=".38" stop-color="{claro}"/><stop offset=".55" stop-color="{medio}"/><stop offset=".85" stop-color="{oscuro}"/><stop offset="1" stop-color="{medio}"/></linearGradient>')


def brazo():
    """El brazo del tocadiscos. El eje queda en (150, 190); la aguja, en (96, 862)."""
    w, h = 300, 920
    tubo = "M150 190 L150 560 C150 640 128 690 108 760"
    defs = metal("cil") + metal("peso", "#EDE9FF", "#8E87B5", "#2B2650") + metal("cabeza", "#FFFFFF", "#B7B0D8", "#4A4372") + """
      <radialGradient id="base" cx=".38" cy=".3" r=".8"><stop offset="0" stop-color="#D9D4F2"/><stop offset=".45" stop-color="#7C75A6"/><stop offset="1" stop-color="#241F48"/></radialGradient>
      <radialGradient id="eje" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".5" stop-color="#9A93C2"/><stop offset="1" stop-color="#2A254E"/></radialGradient>
      <radialGradient id="chispa"><stop offset="0" stop-color="#E8FCFF"/><stop offset=".3" stop-color="#22D3EE"/><stop offset="1" stop-color="#22D3EE" stop-opacity="0"/></radialGradient>
      <filter id="s" x="-40%" y="-20%" width="180%" height="140%"><feGaussianBlur stdDeviation="9"/></filter>"""
    cuerpo = f"""
      <g filter="url(#s)" opacity=".55" transform="translate(16 20)"><circle cx="150" cy="190" r="74" fill="#05040F"/><path d="{tubo}" stroke="#05040F" stroke-width="20" fill="none"/>
        <rect x="112" y="24" width="76" height="96" rx="14" fill="#05040F"/><path d="M92 742 l48 12 -22 96 -46 -12z" fill="#05040F"/></g>
      <circle cx="150" cy="190" r="74" fill="url(#base)"/><circle cx="150" cy="190" r="73" fill="none" stroke="#FFFFFF" stroke-opacity=".35" stroke-width="1.5"/>
      <circle cx="150" cy="190" r="56" fill="none" stroke="#14102E" stroke-opacity=".55" stroke-width="3"/><circle cx="150" cy="190" r="54" fill="none" stroke="#FFFFFF" stroke-opacity=".28" stroke-width="1.2"/>
      <rect x="141" y="96" width="18" height="100" fill="url(#cil)"/>
      <rect x="112" y="24" width="76" height="96" rx="13" fill="url(#peso)"/>
      {"".join(f'<rect x="112" y="{y}" width="76" height="1.6" fill="#14102E" opacity=".5"/><rect x="112" y="{y + 1.6}" width="76" height="1" fill="#fff" opacity=".3"/>' for y in range(36, 112, 8))}
      <path d="{tubo}" stroke="#1B1638" stroke-width="20" fill="none"/><path d="{tubo}" stroke="#7F78A8" stroke-width="17" fill="none"/>
      <path d="{tubo}" stroke="#BDB7DC" stroke-width="10" fill="none" transform="translate(-1.5 0)"/><path d="{tubo}" stroke="#FFFFFF" stroke-width="4" fill="none" transform="translate(-3 0)" opacity=".9"/>
      <circle cx="150" cy="190" r="26" fill="url(#eje)"/><circle cx="150" cy="190" r="25" fill="none" stroke="#14102E" stroke-opacity=".5"/><circle cx="150" cy="190" r="7" fill="#1B1638"/><path d="M146 186 l8 8" stroke="#8E87B5" stroke-width="2"/>
      <g transform="rotate(14 108 760)"><rect x="97" y="742" width="22" height="26" rx="4" fill="url(#peso)"/>
        <path d="M86 766 h44 l-5 74 q-1 10 -11 10 h-12 q-10 0 -11 -10z" fill="url(#cabeza)"/><path d="M86 766 h44 l-.6 8 h-42.800z" fill="#fff" opacity=".35"/>
        <path d="M130 786 q26 4 34 20" stroke="#8E87B5" stroke-width="6" fill="none" stroke-linecap="round"/><path d="M130 785 q26 4 34 20" stroke="#fff" stroke-opacity=".6" stroke-width="1.6" fill="none" stroke-linecap="round"/>
        <rect x="96" y="806" width="24" height="34" rx="3" fill="#1A1538"/><rect x="98" y="808" width="20" height="3" fill="#8B5CF6"/><circle cx="108" cy="858" r="16" fill="url(#chispa)"/><path d="M105 840 h6 l-3 16z" fill="#E8FCFF"/></g>"""
    a = svg(w, h, cuerpo, defs)
    cepillo = grano(h, w, 0.035) * (a[..., 3] > 0.9)
    a[..., :3] += cepillo[..., None]
    guardar(a, "ecos", "brazo")


# ── Cabinas ──────────────────────────────────────────────────────────────────
def espuma():
    """Espuma acústica: cuadros de cuñas, uno acostado y uno parado, con poro."""
    lado, cuadro, cuna = 384, 192, 32
    y, x = np.mgrid[0:lado, 0:lado]
    acostado = ((x // cuadro) + (y // cuadro)) % 2 == 0
    fase = np.where(acostado, y, x) % cuna / cuna
    subida = np.where(fase < 0.5, fase * 2, 2 - fase * 2)
    # Las caras que miran hacia arriba o a la izquierda reciben la lámpara.
    luz = np.where(fase < 0.5, 0.64, 0.30) * (0.35 + 0.65 * subida)
    poro = ruido(lado, lado, 5, 2)
    luz = luz * (0.72 + 0.5 * poro) + grano(lado, lado, 0.022)
    junta = np.minimum(np.minimum(x % cuadro, cuadro - 1 - x % cuadro), np.minimum(y % cuadro, cuadro - 1 - y % cuadro))
    luz *= 0.45 + 0.55 * np.clip(junta / 4, 0, 1)
    guardar(np.stack([0.02 + luz * 0.26, 0.015 + luz * 0.20, 0.05 + luz * 0.47], -1), "cabinas", "espuma", 96)


def veta(alto, ancho):
    """Nogal: anillos estirados a lo largo, poro oscuro y lustre."""
    y, x = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    onda = ruido(alto, ancho, (34, 420), 3) * 26 + ruido(alto, ancho, (10, 160), 2) * 5
    anillos = 0.5 + 0.5 * np.sin((y + onda * 2.2) * 0.42)
    poro = (ruido(alto, ancho, (2, 46), 1) > 0.74) * 0.5
    tono = 0.35 + 0.42 * anillos + 0.2 * ruido(alto, ancho, (6, 300), 2) - 0.22 * poro
    return np.stack([0.10 + 0.34 * tono, 0.05 + 0.19 * tono, 0.06 + 0.13 * tono], -1)


def marco():
    """El marco de la ventana de la cabina, en nueve partes (borde de 72): nogal en inglete, bisel de latón oscuro y empaque."""
    lado, madera, borde = 480, 52, 72
    y, x = np.mgrid[0:lado, 0:lado].astype(np.float32)
    d = np.minimum(np.minimum(x, lado - 1 - x), np.minimum(y, lado - 1 - y))
    horizontal = np.minimum(y, lado - 1 - y) <= np.minimum(x, lado - 1 - x)
    v = veta(lado, lado)
    color = np.where(horizontal[..., None], v, veta(lado, lado).transpose(1, 0, 2))
    # Perfil del marco: un cuarto bocel. Arriba y a la izquierda brilla; abajo y a la derecha se apaga.
    perfil = np.clip(d / madera, 0, 1)
    arriba, izquierda = (y < lado / 2) & horizontal, (x < lado / 2) & ~horizontal
    lado_claro = np.where(arriba, 1.0, np.where(izquierda, 0.55, np.where(horizontal, -0.9, -0.5)))
    inclina = np.cos(perfil * math.pi)
    color *= (1 + 0.55 * inclina * lado_claro)[..., None]
    color += (np.exp(-((perfil - 0.2) / 0.07) ** 2) * np.where(arriba, 0.20, np.where(izquierda, 0.11, 0.03)))[..., None]
    ingl = np.abs(np.minimum(x, lado - 1 - x) - np.minimum(y, lado - 1 - y))
    color *= (1 - 0.45 * np.exp(-(ingl / 1.3) ** 2) * (d < madera))[..., None]
    laton = (d >= madera) & (d < madera + 9)
    t = (d - madera) / 9
    brillo = 0.34 + 0.5 * np.exp(-((t - 0.35) / 0.2) ** 2) * np.where(arriba | izquierda, 1.0, 0.45) + grano(lado, lado, 0.03)
    color = np.where(laton[..., None], np.stack([brillo * 0.86, brillo * 0.70, brillo * 0.62], -1), color)
    goma = (d >= madera + 9) & (d < borde)
    color = np.where(goma[..., None], (0.035 + 0.03 * ruido(lado, lado, 3, 1))[..., None] * np.array([1, 0.9, 1.4]), color)
    # Por dentro, la sombra que el marco echa sobre el vidrio.
    sombra = np.exp(-np.clip(d - borde, 0, None) / 13) * 0.75 * np.where(y < lado / 2, 1, 0.6)
    alfa = np.where(d < borde, 1, sombra)
    color = np.where((d < borde)[..., None], color + grano(lado, lado, 0.012)[..., None], np.array([0.01, 0.005, 0.03]))
    # Esquinas apenas redondeadas.
    esquina = np.hypot(np.clip(16 - np.minimum(x, lado - 1 - x), 0, None), np.clip(16 - np.minimum(y, lado - 1 - y), 0, None))
    alfa = alfa * (1 - escalon(15.2, 16.4, esquina))
    guardar(np.dstack([color, alfa]), "cabinas", "marco")


def vidrio():
    """Los reflejos del vidrio doble de la cabina: dos franjas al sesgo y el filo de abajo."""
    w, h = 960, 600
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (x / w + 0.62 * y / h)
    franja = 0.20 * escalon(0.34, 0.36, u) * (1 - escalon(0.52, 0.60, u)) + 0.11 * escalon(0.66, 0.67, u) * (1 - escalon(0.70, 0.74, u))
    franja *= 1 - 0.75 * y / h
    manchas = 0.02 * ruido(h, w, 180, 3)
    guardar(np.dstack([np.full((h, w), 0.88), np.full((h, w), 0.90), np.ones((h, w)), np.clip(franja + manchas, 0, 1)]), "cabinas", "vidrio")


def consola():
    """La placa de la consola: metal anodizado violeta, cepillado a lo largo (se repite a los lados)."""
    w, h = 1024, 300
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    rayas = ruido(h, w, (1.4, 380), 2) * 0.6 + ruido(h, w, (1, 90), 1) * 0.4
    luz = (0.23 - 0.10 * y) * (0.72 + 0.56 * rayas) + grano(h, w, 0.008)
    a = np.stack([luz * 0.86, luz * 0.78, luz * 1.42], -1)
    a += (np.exp(-((y - 0.012) / 0.008) ** 2) * 0.45)[..., None]            # el canto de arriba
    a *= (1 - 0.5 * np.exp(-((y - 0.035) / 0.012) ** 2))[..., None]
    guardar(np.clip(a, 0, 1), "cabinas", "consola", 128)


def tornillo():
    """Un tornillo de estrella, con la ranura en su propio ángulo."""
    defs = """<radialGradient id="t" cx=".34" cy=".28" r=".85"><stop offset="0" stop-color="#F2EEFF"/><stop offset=".45" stop-color="#8A83B0"/><stop offset="1" stop-color="#211C42"/></radialGradient>"""
    a = svg(48, 48, """<circle cx="25" cy="26.500" r="20" fill="#05040F" opacity=".6"/><circle cx="24" cy="24" r="19" fill="url(#t)"/><circle cx="24" cy="24" r="18.400" fill="none" stroke="#fff" stroke-opacity=".35"/>
      <g transform="rotate(24 24 24)" stroke-linecap="round"><path d="M13 24 h22 M24 13 v22" stroke="#120E28" stroke-width="5"/><path d="M13 26 h22 M26 13 v22" stroke="#fff" stroke-opacity=".28" stroke-width="1.2"/></g>""", defs)
    guardar(a, "cabinas", "tornillo")


def letrero():
    """La caja del letrero luminoso, en nueve partes (borde de 26): lámina oscura y el vidrio esmerilado, que se tiñe en QML."""
    w, h = 320, 120
    defs = metal("l", "#B9B2DA", "#4C4575", "#1A1538", 0, 0, 0, 1)
    caja = svg(w, h, '<rect x="1" y="1" width="318" height="118" rx="16" fill="url(#l)"/><rect x="2" y="2" width="316" height="116" rx="15" fill="none" stroke="#fff" stroke-opacity=".3" stroke-width="1.5"/>'
                     '<rect x="14" y="14" width="292" height="92" rx="8" fill="#080616"/>', defs)
    caja[..., :3] += (grano(h, w, 0.03) * (caja[..., 3] > 0.9))[..., None]
    guardar(caja, "cabinas", "letrero")
    esmerilado = ruido(92, 292, 4, 2)
    y = np.linspace(0, 1, 92)[:, None]
    luz = 0.10 + 0.34 * np.exp(-((y - 0.16) / 0.12) ** 2) + 0.10 * esmerilado + 0.08 * y
    m = np.asarray(Image.fromarray((svg(292, 92, '<rect width="292" height="92" rx="7" fill="#fff"/>')[..., 3] * 255).astype(np.uint8)), np.float32) / 255
    guardar(np.dstack([np.ones((92, 292, 3)), luz * m]), "cabinas", "letrero-vidrio")


def teclas():
    """Las teclas de la consola: un botón cuadrado de plástico, uno redondo de laca y su luz."""
    defs = """<linearGradient id="c" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8C84BE"/><stop offset=".10" stop-color="#5E5692"/><stop offset=".55" stop-color="#433B74"/><stop offset="1" stop-color="#2B2554"/></linearGradient>
      <linearGradient id="h" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0A0819"/><stop offset="1" stop-color="#3A3366"/></linearGradient>
      <radialGradient id="r" cx=".4" cy=".28" r=".8"><stop offset="0" stop-color="#FFD3DF"/><stop offset=".3" stop-color="#FF5C86"/><stop offset=".75" stop-color="#B3123F"/><stop offset="1" stop-color="#5E0722"/></radialGradient>
      <linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#EDE9FF"/><stop offset=".4" stop-color="#8A83B0"/><stop offset="1" stop-color="#241F48"/></linearGradient>
      <filter id="s" x="-30%" y="-30%" width="160%" height="170%"><feGaussianBlur stdDeviation="5"/></filter><filter id="g" x="-40%" y="-200%" width="180%" height="500%"><feGaussianBlur stdDeviation="7"/></filter>"""
    a = svg(176, 124, """<rect x="4" y="4" width="168" height="114" rx="20" fill="url(#h)"/><rect x="12" y="16" width="152" height="98" rx="14" fill="#05040F" opacity=".7" filter="url(#s)"/>
      <rect x="12" y="10" width="152" height="96" rx="14" fill="url(#c)"/><rect x="13" y="11" width="150" height="94" rx="13" fill="none" stroke="#fff" stroke-opacity=".28" stroke-width="1.6"/><rect x="18" y="13" width="140" height="20" rx="9" fill="#fff" opacity=".10"/>""", defs)
    a[..., :3] += (grano(124, 176, 0.022) * (a[..., 3] > 0.97))[..., None]
    guardar(a, "cabinas", "tecla")
    luz = svg(176, 124, '<rect x="58" y="88" width="60" height="8" rx="4" fill="#fff" filter="url(#g)"/><rect x="58" y="88" width="60" height="8" rx="4" fill="#fff"/>', defs)
    guardar(luz, "cabinas", "tecla-luz")
    b = svg(200, 200, """<circle cx="100" cy="106" r="90" fill="#05040F" opacity=".55" filter="url(#s)"/><circle cx="100" cy="100" r="90" fill="url(#a)"/><circle cx="100" cy="100" r="76" fill="#0A0819"/>
      <circle cx="100" cy="98" r="70" fill="url(#r)"/><ellipse cx="92" cy="62" rx="44" ry="23" fill="#fff" opacity=".42"/><circle cx="100" cy="98" r="69" fill="none" stroke="#FFB7CB" stroke-opacity=".5" stroke-width="1.6"/>""", defs)
    b[..., :3] += (grano(200, 200, 0.016) * (b[..., 3] > 0.97))[..., None]
    guardar(b, "cabinas", "boton-rojo")


# ── Cuarentena ───────────────────────────────────────────────────────────────
def capsula():
    """La cápsula de contención, en dos capas: lo de atrás y el vidrio de enfrente; lo que
    está adentro flota entre las dos. El vidrio va de y=128 a y=772."""
    w, h = 560, 900
    defs = metal("tapa", "#F6F3FF", "#9D96C4", "#2A2550") + metal("aro", "#D8D2F2", "#6E679A", "#1C173A") + """
      <linearGradient id="fondo" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0B0920" stop-opacity=".92"/><stop offset=".18" stop-color="#1B1645" stop-opacity=".78"/><stop offset=".5" stop-color="#2A2166" stop-opacity=".62"/>
        <stop offset=".82" stop-color="#1B1645" stop-opacity=".78"/><stop offset="1" stop-color="#0B0920" stop-opacity=".92"/></linearGradient>
      <linearGradient id="filoi" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity=".5"/><stop offset=".35" stop-color="#C9C2FF" stop-opacity=".16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
      <linearGradient id="filod" x1="1" y1="0" x2="0" y2="0"><stop offset="0" stop-color="#fff" stop-opacity=".32"/><stop offset=".4" stop-color="#22D3EE" stop-opacity=".14"/><stop offset="1" stop-color="#22D3EE" stop-opacity="0"/></linearGradient>
      <linearGradient id="reflejo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".62"/><stop offset=".55" stop-color="#fff" stop-opacity=".22"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
      <radialGradient id="rem" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fff"/><stop offset=".5" stop-color="#9992BE"/><stop offset="1" stop-color="#1F1A3E"/></radialGradient>
      <filter id="b"><feGaussianBlur stdDeviation="3"/></filter><filter id="s" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="14"/></filter>"""
    atras = svg(w, h, """
      <ellipse cx="280" cy="868" rx="236" ry="24" fill="#03020A" opacity=".75" filter="url(#s)"/>
      <path d="M72 128 V772 A208 40 0 0 0 488 772 V128 A208 40 0 0 0 72 128z" fill="url(#fondo)"/>
      <ellipse cx="280" cy="772" rx="206" ry="38" fill="#0A0820" opacity=".7"/><ellipse cx="280" cy="772" rx="206" ry="38" fill="none" stroke="#A78BFA" stroke-opacity=".4" stroke-width="2"/>
      <ellipse cx="280" cy="764" rx="150" ry="24" fill="none" stroke="#22D3EE" stroke-opacity=".35" stroke-width="3"/>""", defs)
    guardar(atras, "cuarentena", "capsula-atras")

    def tapa(y, arriba):
        k = -1 if arriba else 1
        pernos = "".join(f'<circle cx="{280 + 190 * math.sin(a)}" cy="{y + k * 40 + 30 * math.cos(a) * (1 if not arriba else 1)}" r="8" fill="url(#rem)"/>' for a in (-1.1, -0.66, -0.22, 0.22, 0.66, 1.1))
        yb = y - 72 if arriba else y
        return f"""<path d="M56 {yb} v72 A224 42 0 0 0 504 {yb + 72} v-72 A224 42 0 0 1 56 {yb}z" fill="url(#tapa)"/>
          {f'<ellipse cx="280" cy="{yb}" rx="224" ry="42" fill="url(#aro)"/><ellipse cx="280" cy="{yb - 1}" rx="222" ry="40" fill="none" stroke="#fff" stroke-opacity=".4" stroke-width="2"/><ellipse cx="280" cy="{yb}" rx="150" ry="27" fill="#19143A"/><ellipse cx="280" cy="{yb + 2}" rx="148" ry="26" fill="none" stroke="#fff" stroke-opacity=".22" stroke-width="2"/>' if arriba else ''}
          {'' if arriba else f'<path d="M56 {yb} A224 42 0 0 0 504 {yb}" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="3"/><path d="M56 {yb - 5} A224 42 0 0 0 504 {yb - 5}" fill="none" stroke="#0B0920" stroke-opacity=".5" stroke-width="6"/>'}
          <path d="M56 {yb + 60} A224 42 0 0 0 504 {yb + 60}" fill="none" stroke="#120E2C" stroke-opacity=".6" stroke-width="3"/><path d="M56 {yb + 63} A224 42 0 0 0 504 {yb + 63}" fill="none" stroke="#fff" stroke-opacity=".3" stroke-width="1.500"/>{pernos}"""
    frente = svg(w, h, f"""
      <path d="M72 128 V772 A208 40 0 0 0 280 812 V168 A208 40 0 0 1 72 128z" fill="url(#filoi)" opacity=".5"/>
      <rect x="74" y="150" width="60" height="640" fill="url(#filoi)"/><rect x="440" y="150" width="46" height="640" fill="url(#filod)"/>
      <path d="M118 196 q-10 260 0 470 q16 6 30 2 q-10 -230 2 -466 q-14 -8 -32 -6z" fill="url(#reflejo)" filter="url(#b)"/><path d="M428 220 q6 120 0 210 q10 2 14 0 q8 -110 0 -208z" fill="#fff" opacity=".2" filter="url(#b)"/>
      <ellipse cx="280" cy="772" rx="206" ry="38" fill="none" stroke="#fff" stroke-opacity=".12" stroke-width="2"/>
      {tapa(130, True)}{tapa(776, False)}""", defs)
    solido = frente[..., 3] > 0.97
    frente[..., :3] += (grano(h, w, 0.028) * solido)[..., None]
    guardar(frente, "cuarentena", "capsula-frente")


def papel():
    """La hoja del expediente: papel crema con fibra, un doblez, manchas de tiempo y orilla gastada."""
    w, h = 1000, 1240
    fibra = ruido(h, w, (3, 26), 2) * 0.5 + ruido(h, w, (26, 3), 2) * 0.5
    manchas = ruido(h, w, 320, 4)
    luz = 0.905 + 0.05 * (fibra - 0.5) - 0.05 * np.clip(manchas - 0.55, 0, 1) + grano(h, w, 0.010)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    for pos, eje in ((h * 0.335, y), (h * 0.668, y)):                       # dobleces de carta
        d = eje - pos - 3 * np.sin(x / 90)
        luz += 0.035 * np.exp(-((d + 2.4) / 2.2) ** 2) - 0.06 * np.exp(-((d - 1.6) / 2.4) ** 2) - 0.018 * np.exp(-np.abs(d) / 34)
    orilla = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    luz -= 0.10 * np.exp(-orilla / 26) * (0.6 + 0.8 * manchas)
    color = np.stack([luz * 1.0, luz * 0.955, luz * 0.845], -1)
    mordida = orilla - 3.2 * ruido(h, w, 14, 3) - 1.2
    guardar(np.dstack([color, np.clip(mordida * 0.8, 0, 1)]), "cuarentena", "papel", paleta=True)


def broche():
    """La pinza que sostiene la hoja."""
    defs = metal("p", "#F2EEFF", "#8A83B0", "#2A2550", 0, 0, 0, 1) + '<filter id="s" x="-30%" y="-40%" width="160%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>'
    a = svg(300, 150, """<path d="M34 64 h232 l10 52 q0 8 -8 8 h-236 q-8 0 -8 -8z" fill="#05040F" opacity=".5" filter="url(#s)" transform="translate(4 10)"/>
      <path d="M108 62 C108 -6 192 -6 192 62" fill="none" stroke="#1C173A" stroke-width="15"/><path d="M108 62 C108 -6 192 -6 192 62" fill="none" stroke="#9D96C4" stroke-width="11"/><path d="M106 60 C107 -5 190 -7 190 56" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width="3"/>
      <path d="M34 54 h232 l10 54 q0 8 -8 8 h-236 q-8 0 -8 -8z" fill="url(#p)"/><path d="M34 54 h232 l1.500 8 h-235z" fill="#fff" opacity=".45"/><path d="M27 100 h246" stroke="#14102E" stroke-opacity=".5" stroke-width="2"/><path d="M27 102.500 h246" stroke="#fff" stroke-opacity=".3" stroke-width="1.500"/>
      <circle cx="58" cy="82" r="7" fill="#1C173A"/><circle cx="242" cy="82" r="7" fill="#1C173A"/>""", defs)
    a[..., :3] += (grano(150, 300, 0.03) * (a[..., 3] > 0.97))[..., None]
    guardar(a, "cuarentena", "broche")


def sellos():
    """Los sellos de tinta: goma mal entintada, con huecos y un borde más cargado."""
    for clave, es, en, tinta in (("peligroso", "PELIGROSO", "DANGEROUS", (0.72, 0.05, 0.13)), ("sospechoso", "SOSPECHOSO", "SUSPICIOUS", (0.74, 0.36, 0.02)),
                                 ("nada-raro", "NADA RARO", "NOTHING ODD", (0.05, 0.36, 0.52)), ("sin-probar", "SIN PROBAR", "NOT TESTED", (0.30, 0.28, 0.42))):
        for idioma, texto in (("es", es), ("en", en)):
            letra = ImageFont.truetype(str(LETRAS / "Syncopate-Bold.ttf"), 74)
            caja = letra.getbbox(texto)
            w, h = caja[2] - caja[0] + 130, 190
            m = Image.new("L", (w * 2, h * 2), 0)
            d = ImageDraw.Draw(m)
            d.rounded_rectangle((14, 14, w * 2 - 14, h * 2 - 14), 34, outline=255, width=15)
            d.rounded_rectangle((40, 40, w * 2 - 40, h * 2 - 40), 20, outline=255, width=5)
            d.text((w, h), texto, font=ImageFont.truetype(str(LETRAS / "Syncopate-Bold.ttf"), 148), fill=255, anchor="mm")
            m = m.resize((w, h), Image.LANCZOS)
            forma = np.asarray(m, np.float32) / 255
            suave = np.asarray(m.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
            carga = 0.80 + 0.5 * np.clip(forma - suave, 0, 1)                  # la tinta se junta en los bordes
            hueco = ruido(h, w, 7, 3)
            zonas = ruido(h, w, (90, 170), 2)
            falta = escalon(0.60, 0.80, hueco * 0.62 + zonas * 0.52)
            alfa = forma * carga * (1 - 0.92 * falta) * (0.86 + 0.14 * ruido(h, w, 2, 1))
            guardar(np.dstack([np.full((h, w), tinta[0]), np.full((h, w), tinta[1]), np.full((h, w), tinta[2]), alfa]), "cuarentena", f"sello-{clave}-{idioma}")


def franjas():
    """Las franjas de advertencia de la base: pintura gastada sobre lámina (se repite)."""
    w, h = 256, 64
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    banda = ((x + y) % 64) < 32
    gasto = ruido(h, w, 9, 3)
    ambar, noche = np.array([0.93, 0.62, 0.12]), np.array([0.07, 0.055, 0.15])
    color = np.where(banda[..., None], ambar, noche) * (0.70 + 0.35 * ruido(h, w, 26, 2))[..., None]
    color = np.where((gasto > 0.80)[..., None], np.array([0.30, 0.27, 0.42]), color)
    color *= (1.12 - 0.35 * np.abs(y / h - 0.35) * 2)[..., None]
    guardar(color + grano(h, w, 0.02)[..., None], "cuarentena", "franjas", 64)


# ── El fader de cada cabina ──────────────────────────────────────────────────
def canal():
    """La tira de un canal de consola, en nueve partes (borde de 30): metal cepillado a lo alto, con su ranura."""
    w, h = 136, 400
    x = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    rayas = ruido(h, w, (380, 1.4), 2) * 0.6 + ruido(h, w, (90, 1), 1) * 0.4
    luz = (0.215 + 0.05 * np.exp(-((x - 0.22) / 0.20) ** 2) - 0.05 * x) * (0.76 + 0.48 * rayas) + grano(h, w, 0.007)
    a = np.stack([luz * 0.86, luz * 0.78, luz * 1.42], -1)
    forma = svg(w, h, f'<rect x="3" y="3" width="{w - 6}" height="{h - 6}" rx="13" fill="#fff"/>')[..., 3]
    filo = svg(w, h, f'<rect x="4.500" y="4.500" width="{w - 9}" height="{h - 9}" rx="12" fill="none" stroke="url(#f)" stroke-width="2.200"/>',
               '<linearGradient id="f" x1="0" y1="0" x2="0.15" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".62"/><stop offset=".25" stop-color="#C9BEFF" stop-opacity=".20"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></linearGradient>')
    a = a * (1 - filo[..., 3:]) + filo[..., :3] * filo[..., 3:]
    guardar(np.dstack([np.clip(a, 0, 1), forma]), "cabinas", "canal")
    # La ranura: un hueco con fondo negro, el filo de arriba en sombra y el de abajo con luz.
    r = svg(36, 200, '<rect x="6" y="4" width="24" height="192" rx="12" fill="#fff" opacity=".22"/><rect x="6" y="2" width="24" height="192" rx="12" fill="#120E28"/><rect x="10" y="7" width="16" height="184" rx="8" fill="#020107"/><rect x="16.500" y="12" width="3" height="174" rx="1.500" fill="#4A4370"/>')
    guardar(r, "cabinas", "ranura")


def fader():
    """La perilla del fader: plástico negro con el hueco para el dedo al centro, estrías y su raya blanca."""
    w, h = 116, 76
    a = np.zeros((h, w, 4), np.float32)
    forma = svg(w, h, '<rect x="8" y="6" width="100" height="58" rx="9" fill="#fff"/>')[..., 3]
    y = ((np.arange(h, dtype=np.float32) - 6) / 58)[:, None]
    x = (np.arange(w, dtype=np.float32) / w)[None, :]
    # El perfil, de lado: sube, baja al hueco del dedo y vuelve a subir. La luz viene de arriba.
    perfil = np.interp(y, [0, 0.07, 0.16, 0.50, 0.84, 0.93, 1], [0, 0.78, 0.92, 0.42, 0.92, 0.78, 0]).astype(np.float32)
    pendiente = np.gradient(perfil[:, 0])[:, None]
    luz = 0.20 + 2.6 * pendiente + 0.05 * (1 - y)
    luz = np.clip(luz, 0.035, 0.95) * np.ones((1, w), np.float32)
    estrias = 0.5 + 0.5 * np.cos(y * 58 * 2 * math.pi / 4.2)
    lados = escalon(0.60, 0.74, np.abs(x - 0.5) * 2) * (np.abs(y - 0.5) < 0.40)
    luz = luz * (1 - 0.55 * lados * estrias) + 0.10 * lados * (1 - estrias)
    luz *= 0.86 + 0.20 * np.exp(-((x - 0.34) / 0.24) ** 2)
    color = np.dstack([luz * 0.98, luz * 0.94, luz * 1.22]) + grano(h, w, 0.012)[..., None]
    raya = svg(w, h, '<rect x="8" y="33" width="100" height="4.400" fill="#fff"/><rect x="8" y="37.400" width="100" height="1.400" fill="#8F88B8"/>')
    color = color * (1 - raya[..., 3:]) + raya[..., :3] * raya[..., 3:] * (0.90 + 0.10 * (1 - lados[..., None]))
    sombra = svg(w, h, '<rect x="11" y="14" width="96" height="56" rx="12" fill="#000" filter="url(#s)"/>', '<filter id="s" x="-20%" y="-30%" width="140%" height="170%"><feGaussianBlur stdDeviation="4"/></filter>')[..., 3] * 0.75
    alfa = forma + sombra * (1 - forma)
    a[..., :3] = np.clip(color, 0, 1) * (forma / np.maximum(alfa, 1e-4))[..., None]
    a[..., 3] = alfa
    guardar(a, "cabinas", "fader")


def hoja():
    """La hoja de tomas: papel de libro de cuentas, verdoso, con sus dos perforaciones y una mancha de café."""
    w, h = 1000, 760
    fibra = ruido(h, w, (3, 24), 2) * 0.5 + ruido(h, w, (24, 3), 2) * 0.5
    manchas = ruido(h, w, 300, 4)
    luz = 0.925 + 0.045 * (fibra - 0.5) - 0.04 * np.clip(manchas - 0.55, 0, 1) + grano(h, w, 0.009)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    orilla = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    luz -= 0.09 * np.exp(-orilla / 24) * (0.6 + 0.8 * manchas)
    color = np.stack([luz * 0.945, luz * 0.965, luz * 0.855], -1)
    # La taza que alguien dejó encima: un aro que no cierra, más cargado de un lado.
    dx, dy = x - (w - 30), y - h * 0.60
    r, a = np.hypot(dx, dy * 1.03), np.arctan2(dy, dx)
    aro = (np.exp(-((r - 62 - 1.6 * np.sin(3 * a)) / 2.6) ** 2) + 0.35 * np.exp(-((r - 57) / 5) ** 2)) * np.clip(0.55 + 0.6 * np.sin(a * 1.0 + 0.7) + 0.35 * (ruido(h, w, 26, 2) - 0.5), 0, 1)
    color = color * (1 - 0.42 * aro[..., None] * np.array([0.34, 0.66, 1.0], np.float32))
    alfa = np.clip((orilla - 1.6 * ruido(h, w, 12, 3) - 0.8) * 0.8, 0, 1)
    for hx, hy in ((24, 236), (24, 524)):                      # las perforaciones, con su filo
        d = np.hypot(x - hx, y - hy)
        color *= (1 - 0.30 * np.exp(-((d - 10.5) / 1.5) ** 2))[..., None]
        alfa *= np.clip(d - 9, 0, 1)
    guardar(np.dstack([np.clip(color, 0, 1), alfa]), "cabinas", "hoja", paleta="fina")


def continuo():
    """El papel del teletipo, para repetirse a lo alto y a lo ancho (borde de 76 a los lados): rayado de verde cada tres
    renglones, con los hoyos del arrastre y la línea punteada por donde se le arranca la orilla."""
    w, h, borde = 384, 216, 76
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)

    def tejido(celda, octavas):                                # sin costura cuando el centro se repite
        return ruido(h, w - 2 * borde, celda, octavas)[:, (np.arange(w) - borde) % (w - 2 * borde)]
    fibra = tejido((3, 22), 2) * 0.5 + tejido((22, 3), 2) * 0.5
    luz = 0.945 + 0.045 * (fibra - 0.5) + 0.018 * (tejido(72, 3) - 0.5) + grano(h, w, 0.008)
    color = np.stack([luz * 0.995, luz * 0.985, luz * 0.935], -1)
    # La raya: tinta aguada, que no cubre parejo. No llega a las orillas del arrastre.
    raya = np.clip(np.minimum(y - 108, 215 - y) + 1, 0, 1) * np.clip(np.minimum(x - 68, w - 69 - x), 0, 1) * (0.80 + 0.30 * (fibra - 0.5) + 0.16 * (tejido(9, 2) - 0.5))
    color *= 1 - raya[..., None] * np.array([0.165, 0.040, 0.150], np.float32)
    alfa = np.clip(np.minimum(x, w - 1 - x) - 0.8 - 1.2 * ruido(h, w, (5, 400), 2), 0, 1)
    for cx, px in ((29, 57), (w - 30, w - 58)):
        for cy in (54, 162):                                   # un hoyo por raya, con su filo en sombra
            d = np.hypot(x - cx, y - cy)
            color *= (1 - 0.26 * np.exp(-((d - 13) / 1.8) ** 2) * (1.15 + (cy - y) / 26))[..., None]
            alfa *= np.clip(d - 11, 0, 1)
        color *= (1 - 0.34 * np.exp(-((x - px) / 0.9) ** 2) * (y % 9 < 5))[..., None]        # los piquetes
    guardar(np.dstack([np.clip(color, 0, 1), alfa]), "cabinas", "papel-continuo", paleta="fina")


def cinta():
    """Un pedazo de cinta de papel, de la que se usa para rotular la consola: arrugada, translúcida y rota a mano."""
    w, h = 176, 56
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    arrugas = ruido(h, w, (40, 3), 2)
    luz = 0.90 + 0.14 * (arrugas - 0.5) + grano(h, w, 0.012)
    luz -= 0.10 * np.exp(-np.minimum(y - 4, h - 5 - y) / 2.4)
    rotas = 5 + 5 * ruido(h, w, (400, 3), 2)
    alfa = np.clip(np.minimum(x - rotas, w - 1 - rotas[:, ::-1] - x), 0, 1) * np.clip(np.minimum(y - 4, h - 5 - y), 0, 1) * (0.80 + 0.10 * arrugas)
    guardar(np.dstack([np.clip(np.stack([luz, luz * 0.95, luz * 0.80], -1), 0, 1), alfa]), "cabinas", "cinta")


def circulo():
    """El círculo de la toma buena: lápiz de cera rojo, de una sola vuelta y con la punta que se pasa."""
    w, h = 220, 190
    a = np.linspace(-2.35, -2.35 + 2 * math.pi * 1.09, 900, dtype=np.float32)
    avance = (a - a[0]) / (a[-1] - a[0])
    rx, ry = 88 + 9 * avance, 68 + 7 * avance
    px, py = w / 2 + rx * np.cos(a) + 3 * np.sin(2 * a), h / 2 + ry * np.sin(a) + 3 * np.cos(3 * a)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    cerca = np.full((h, w), 1e9, np.float32)
    for qx, qy, f in zip(px, py, avance):
        g = 4.6 * (0.55 + 0.45 * min(1, f * 9)) * (1 - 0.45 * max(0, (f - 0.86) / 0.14))          # entra y sale delgado
        cerca = np.minimum(cerca, np.hypot(x - qx, y - qy) - g)
    cera = np.clip(0.5 - cerca, 0, 1)
    poro = ruido(h, w, 2.2, 2) * 0.6 + ruido(h, w, 9, 2) * 0.4                                  # la cera solo toca lo alto del papel
    alfa = cera * np.clip((poro - 0.30) * 5.5, 0.16, 1) * 0.93
    guardar(np.dstack([np.full((h, w), 0.78, np.float32), np.full((h, w), 0.10, np.float32), np.full((h, w), 0.12, np.float32), alfa]), "cabinas", "circulo")


# ── El letrero que un agente te enseña por el vidrio ─────────────────────────
KRAFT, ROTO = np.array([0.735, 0.575, 0.392], np.float32), np.array([0.835, 0.690, 0.505], np.float32)
CANAL = 15                                                     # lo que mide una onda del cartón


def _kraft(h, w, x):
    """Cartón corrugado: la fibra revuelta del papel, motas y, por debajo, las ondas que apenas se marcan. Se repite a lo alto."""
    fibra = ruido(h, w, (3, 16), 2) * 0.4 + ruido(h, w, (16, 3), 2) * 0.3 + ruido(h, w, 5, 2) * 0.3
    luz = 1 + 0.17 * (fibra - 0.5) + 0.07 * (ruido(h, w, 128, 3) - 0.5) + grano(h, w, 0.012)
    luz += 0.017 * np.cos(2 * math.pi * x / CANAL + 0.7 * ruido(h, w, 128, 2))
    motas = ruido(h, w, 3.2, 1)
    luz -= 0.17 * np.clip((motas - 0.86) / 0.14, 0, 1)
    luz += 0.12 * np.clip((ruido(h, w, (2.4, 9), 1) - 0.88) / 0.12, 0, 1)
    return luz


def _con_sombra(color, forma, baja, difusa, fuerza):
    """La pieza y, detrás, la sombra que echa sobre lo que tapa."""
    de = Image.fromarray((np.clip(forma, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(difusa))
    sombra = np.roll(np.asarray(de, np.float32) / 255, baja, 0) * fuerza
    sombra[:baja] = 0
    alfa = forma + sombra * (1 - forma)
    return np.dstack([np.clip(color, 0, 1) * (forma / np.maximum(alfa, 1e-4))[..., None], alfa])


def carton():
    """El letrero: un pedazo de caja arrancado a mano. A lo ancho mide siempre lo mismo; a lo alto se repite por en medio
    (100 arriba, 256 que se repiten, 100 abajo). Donde se rasgó, se le ven las ondas."""
    m, centro, orilla = 28, 256, 100
    w, h = 1120 + 2 * m, 2 * orilla + centro
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    vuelta = (np.arange(h) - orilla) % centro
    luz = _kraft(centro, w, x[:centro])[vuelta]

    def rasgada(largo, n, fino=0.35):                          # una orilla: por dónde va, y hasta dónde se le fue la hoja de encima
        base = ruido(n, 4, (largo, 4), 3)[:, 0] * (1 - fino) + ruido(n, 4, (7, 4), 2)[:, 0] * fino
        return base
    izq, der = (m + 3 + 9 * rasgada(64, centro)[vuelta] for _ in range(2))
    arr, aba = (m + 3 + 9 * rasgada(80, w) for _ in range(2))
    d = np.minimum(np.minimum(x - izq[:, None], w - 1 - der[:, None] - x), np.minimum(y - arr[None], h - 1 - aba[None] - y))
    mordida = np.clip(ruido(centro, w, 64, 3)[vuelta] * 1.9 - 0.62, 0, 1) * 23 + 5 + 5 * ruido(centro, w, 7, 2)[vuelta]
    falta = np.clip(mordida - d, 0, 1)                         # 1: sin la hoja de encima
    onda = 0.5 + 0.5 * np.cos(2 * math.pi * x / CANAL)
    color = KRAFT * luz[..., None] * (1 - falta[..., None]) + ROTO * ((0.80 + 0.26 * onda) * (1 + 0.6 * (luz - 1)))[..., None] * falta[..., None]
    color *= (1 - 0.30 * np.exp(-np.abs(d - mordida - 1.5) / 2.2) * (d > mordida - 1))[..., None]          # el filito de la hoja, y su sombra
    color *= (1 - 0.16 * np.exp(-np.clip(d, 0, None) / 16))[..., None]
    # Un doblez en la esquina, de cuando era caja. No baja de la orilla de arriba: lo de en medio se repite.
    doblez = ((x - (w - m - 118)) * 0.56 - (y - m)) / math.hypot(0.56, 1)
    color *= (1 + 0.16 * np.exp(-((doblez - 2.2) / 2.0) ** 2) - 0.22 * np.exp(-((doblez + 1.6) / 2.4) ** 2) + 0.045 * np.clip(doblez / 6, 0, 1))[..., None]
    guardar(_con_sombra(color, np.clip(d + 0.5, 0, 1), 9, 9, 0.62), "cabinas", "carton", paleta="fina")


def tirita():
    """Una respuesta para arrancar: cortada con tijeras a los lados y agarrada de arriba por una línea de piquetes. Lo que
    queda arriba de los piquetes todavía es letrero, y tapa su orilla."""
    m, w, h, corte = 16, 192, 174, 56
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    luz = _kraft(h, w, x)
    lados = 1.6 * ruido(h, 4, (30, 4), 2)[:, 0]
    izq, der = x - m - lados[:, None], w - 1 - m - lados[::-1, None] - x
    d = np.minimum(np.minimum(izq, der), h - 21 - 2.2 * ruido(4, w, (4, 40), 2)[0][None] - y)
    # Se enrosca un poco hacia ti: más clara a media altura, y en sombra abajo.
    luz = luz * (1 + 0.10 * np.exp(-((y - corte - 45) / 22) ** 2) - 0.20 * np.clip((y - corte - 57) / 40, 0, 1))
    color = KRAFT * luz[..., None]
    suelta = np.clip(y - corte + 0.5, 0, 1)
    color *= (1 + suelta * (0.20 * np.exp(-np.abs(izq - 1) / 1.3) - 0.26 * np.exp(-np.abs(der - 1) / 1.6)))[..., None]
    rayita = (x % 16 < 10) * np.clip(np.minimum(izq, der), 0, 1)
    color *= (1 - 0.62 * np.exp(-((y - corte) / 1.3) ** 2) * rayita + 0.20 * np.exp(-((y - corte - 3) / 1.4) ** 2) * rayita)[..., None]
    a = _con_sombra(color, np.clip(d + 0.5, 0, 1) * suelta, 6, 6, 0.55)
    raiz = (1 - suelta) * np.clip(np.minimum(x, w - 1 - x) / 14, 0, 1) * np.clip((y - 2) / 12, 0, 1)        # se funde con lo de al lado
    alfa = np.maximum(a[..., 3], raiz)
    a[..., :3] = np.where(raiz[..., None] > 0, np.clip(color, 0, 1), a[..., :3])
    a[..., 3] = alfa
    guardar(a, "cabinas", "tirita", paleta="fina")


def papelito():
    """Donde escribes tú: una tira de papel blanco pegada al cartón, rasgada de un lado."""
    m, w, h = 14, 260, 104
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    fibra = ruido(h, w, (3, 20), 2) * 0.5 + ruido(h, w, (20, 3), 2) * 0.5
    luz = 0.955 + 0.05 * (fibra - 0.5) + 0.03 * (ruido(h, w, 90, 2) - 0.5) + grano(h, w, 0.008)
    rota = 10 * ruido(h, 4, (26, 4), 3)[:, 0]
    d = np.minimum(np.minimum(x - m - 1.2 * ruido(h, 4, (40, 4), 2)[:, 0][:, None], w - 1 - m - rota[:, None] - x), np.minimum(y - m, h - 1 - m - y))
    color = np.stack([luz, luz * 0.988, luz * 0.945], -1)
    color *= (1 - 0.10 * np.exp(-np.clip(w - 1 - m - rota[:, None] - x, 0, None) / 5) - 0.07 * np.exp(-np.clip(d, 0, None) / 7))[..., None]
    guardar(_con_sombra(color, np.clip(d + 0.5, 0, 1), 4, 4, 0.42), "cabinas", "papelito", paleta="fina")


def mano():
    """La mano que se levanta, dibujada con plumón de un solo trazo; a los lados, las rayitas de «¡aquí!»."""
    w, h = 220, 220
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = x + 2.0 * (ruido(h, w, 46, 2) - 0.5) * 2, y + 2.0 * (ruido(h, w, 46, 2) - 0.5) * 2         # el pulso

    def hueso(ax, ay, bx, by, r):
        t_ = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        return np.hypot(x - ax - t_ * (bx - ax), y - ay - t_ * (by - ay)) - r

    def junta(a, b, k):
        f = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
        return b * (1 - f) + a * f - k * f * (1 - f)
    palma = np.hypot(np.maximum(np.abs(x - 110) - 20, 0), np.maximum(np.abs(y - 138) - 14, 0)) - 24
    figura = palma
    for dedo in ((84, 118, 72, 60, 11.5), (102, 112, 98, 42, 12), (120, 112, 125, 48, 11.8), (137, 120, 151, 72, 10.3), (84, 152, 50, 116, 11.5)):
        figura = junta(figura, hueso(*dedo), 5.5)
    figura = junta(figura, np.maximum(np.abs(x - 110) - 25, np.abs(y - 190) - 40), 9)
    trazo = np.abs(figura) - 3.9 - 1.1 * (ruido(h, w, 38, 2) - 0.5) * 2
    trazo = np.where(y > 204, 99, trazo)                       # la muñeca queda abierta
    for ax, ay, bx, by in ((40, 62, 26, 48), (30, 84, 12, 79), (178, 50, 191, 35), (188, 73, 206, 67)):
        trazo = np.minimum(trazo, hueso(ax, ay, bx, by, 3.6))
    tinta = np.clip(0.6 - trazo + 0.9 * (ruido(h, w, 5, 2) - 0.5), 0, 1)
    alfa = tinta * (0.86 + 0.14 * ruido(h, w, (3, 26), 2))
    guardar(np.dstack([np.full((h, w), 0.085, np.float32), np.full((h, w), 0.070, np.float32), np.full((h, w), 0.075, np.float32), alfa]), "cabinas", "mano")


if __name__ == "__main__":
    todas = {f.__name__: f for f in (disco, disco_luz, brazo, espuma, marco, vidrio, consola, tornillo, letrero, teclas, capsula, papel, broche, sellos, franjas, canal, fader, hoja, continuo, cinta, circulo,
                                     carton, tirita, papelito, mano)}
    for cual in sys.argv[1:] or todas:
        todas[cual]()
