#!/usr/bin/env python3
"""Andromeda Linux — imágenes del Modo Estudio: un previo de bulbos montado en rack.

Encender el modo es encender el aparato: sube la palanca, se prende la joya y los bulbos se
van calentando. Tres unidades, una sobre otra:

  arriba    la ventana de los bulbos, el medidor de carga, el contador de cinta (minutos sin
            cortes), la perilla del buffer, la joya y la palanca
  en medio  la entrada de la guitarra, la pantalla fluorescente, las luces de la revisión y el
            botón de la prueba de sonido
  abajo     las teclas para abrir los programas

La luz viene de arriba a la izquierda. El frente es pintura arrugada, como la del equipo de
estudio de verdad; lo que se mueve o se enciende va en su propia imagen. Todo al doble de
tamaño. Los textos los pone QML, porque cambian con el idioma.

    python3 assets/estudio/generar.py          requiere numpy, pillow y rsvg-convert
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "assets/ventanas"))
import generar as taller  # noqa: E402  (las herramientas y los metales de las otras ventanas)
from generar import escalon, grano, ruido, svg  # noqa: E402

taller.azar = np.random.default_rng(20261222)
LETRAS = REPO / "system_files/usr/share/fonts/andromeda"
SUDO = REPO / "system_files/usr/share/plasma/plasmoids/org.andromeda.despegue/contents/images/sudo-dj@2x.png"

E = 2                                                    # todo va al doble
ANCHO, ALTO = 840, 546
UNIDADES = ((0, 286), (292, 184), (482, 64))             # y, alto de cada una


def guardar(a, nombre, **opciones):
    return taller.guardar(a, "estudio", nombre, **opciones)


def desenfocar(a, radio):
    """Desenfoque gaussiano de un canal."""
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radio)), np.float32) / 255


def encima(fondo, capa, x=0, y=0):
    """Pone una capa RGBA (0 a 1) sobre un fondo RGBA, en su lugar."""
    h, w = capa.shape[:2]
    zona = fondo[y:y + h, x:x + w]
    capa = capa[:zona.shape[0], :zona.shape[1]]
    a = capa[..., 3:]
    alfa = a + zona[..., 3:] * (1 - a)
    color = (capa[..., :3] * a + zona[..., :3] * zona[..., 3:] * (1 - a)) / np.maximum(alfa, 1e-6)
    fondo[y:y + h, x:x + w] = np.dstack([color, alfa])
    return fondo


def letra(tamano, peso="SemiBold"):
    return ImageFont.truetype(str(LETRAS / f"Tomorrow-{peso}.ttf"), tamano)


# ── Materiales ───────────────────────────────────────────────────────────────
def pintura(h, w):
    """Pintura arrugada: venas cortas y apretadas que atrapan la luz de un lado."""
    dx, dy = (ruido(h, w, 26, 2) - 0.5) * 15, (ruido(h, w, 26, 2) - 0.5) * 15
    y, x = np.mgrid[0:h, 0:w]
    yy, xx = (y + dy).astype(int) % h, (x + dx).astype(int) % w
    venas = 1 - np.abs(2 * ruido(h, w, 11, 2)[yy, xx] - 1)
    finas = 1 - np.abs(2 * ruido(h, w, 6, 1)[yy, xx] - 1)
    alto = desenfocar(venas ** 1.6 * 0.72 + finas ** 2 * 0.28, 0.9)
    gy, gx = np.gradient(alto)
    luz = -(gx * 0.62 + gy * 0.78)
    tono = 0.112 + 0.018 * (alto - 0.5) + 0.31 * luz + np.clip(luz - 0.050, 0, 1) * 1.15 + grano(h, w, 0.004)
    return np.clip(np.stack([tono * 0.98, tono * 0.88, tono * 1.52], -1), 0, 1)


def metal(nombre, claro, medio, oscuro, x1=0, y1=0, x2=0, y2=1):
    return (f'<linearGradient id="{nombre}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{claro}"/><stop offset=".5" stop-color="{medio}"/>'
            f'<stop offset="1" stop-color="{oscuro}"/></linearGradient>')


CROMO = """<linearGradient id="cromo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".30" stop-color="#C9C4DC"/><stop offset=".48" stop-color="#5A5478"/>
  <stop offset=".56" stop-color="#2B2648"/><stop offset=".72" stop-color="#8D86AE"/><stop offset="1" stop-color="#E4E0F4"/></linearGradient>
  <linearGradient id="cromoh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3A3458"/><stop offset=".20" stop-color="#EDEAFA"/><stop offset=".38" stop-color="#A29BC0"/><stop offset=".60" stop-color="#4A4468"/>
  <stop offset=".78" stop-color="#7C759C"/><stop offset="1" stop-color="#1E1936"/></linearGradient>
  <radialGradient id="tornillo" cx=".34" cy=".28" r=".85"><stop offset="0" stop-color="#F6F3FF"/><stop offset=".45" stop-color="#8F88B2"/><stop offset="1" stop-color="#262046"/></radialGradient>
  <filter id="b2" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2"/></filter><filter id="b5" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter>
  <filter id="b12" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="12"/></filter>"""


def tornillo(x, y, giro):
    return (f'<circle cx="{x + 2}" cy="{y + 5}" r="17" fill="#04030C" opacity=".7" filter="url(#b2)"/><circle cx="{x}" cy="{y}" r="16" fill="url(#tornillo)"/><circle cx="{x}" cy="{y}" r="15.400" fill="none" stroke="#fff" stroke-opacity=".4"/>'
            f'<g transform="rotate({giro} {x} {y})" stroke-linecap="round"><path d="M{x - 9} {y} h18 M{x} {y - 9} v18" stroke="#151030" stroke-width="4.500"/><path d="M{x - 9} {y + 2} h18 M{x + 2} {y - 9} v18" stroke="#fff" stroke-opacity=".28" stroke-width="1"/></g>')


def hueco(x, y, w, h, r, fondo="#07050F"):
    """Un rebaje en la placa: el canto de arriba hace sombra, el de abajo atrapa la luz."""
    return (f'<rect x="{x - 3}" y="{y - 3}" width="{w + 6}" height="{h + 6}" rx="{r + 3}" fill="#04030B" opacity=".85"/><rect x="{x - 3}" y="{y - 1}" width="{w + 6}" height="{h + 7}" rx="{r + 3}" fill="none" stroke="#B9B0EC" stroke-opacity=".28" stroke-width="2"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fondo}"/>')


# ── Los bulbos ───────────────────────────────────────────────────────────────
VENTANA = (58, 58, 240, 188)                             # x, y, ancho, alto (sin doblar)
BULBOS = (126, 354)                                      # centros, dentro de la ventana doblada


def vidrio_de_bulbo(cx):
    """El contorno del bulbo: recto, con hombros redondos y el pezón por donde se selló."""
    return f"M{cx - 58} 322 V122 C{cx - 58} 78 {cx - 34} 60 {cx - 13} 54 C{cx - 8} 52 {cx - 8} 40 {cx} 36 C{cx + 8} 40 {cx + 8} 52 {cx + 13} 54 C{cx + 34} 60 {cx + 58} 78 {cx + 58} 122 V322 Z"


def bulbo(cx):
    costillas = "".join(f'<rect x="{cx + d}" y="138" width="5" height="140" fill="#0A0912" opacity=".55"/><rect x="{cx + d + 5}" y="138" width="2" height="140" fill="#B8B3CC" opacity=".35"/>' for d in (-32, -20, 15, 27))
    patas = "".join(f'<path d="M{cx + d} 288 V318" stroke="#8D86AE" stroke-width="3"/>' for d in (-30, -18, -6, 6, 18, 30))
    return f"""<ellipse cx="{cx + 6}" cy="350" rx="82" ry="14" fill="#000" opacity=".7" filter="url(#b5)"/>
      <rect x="{cx - 66}" y="316" width="132" height="44" rx="7" fill="url(#baquelita)"/><rect x="{cx - 66}" y="318" width="132" height="3" fill="#fff" opacity=".22"/>
      <rect x="{cx - 62}" y="306" width="124" height="18" rx="5" fill="url(#cromo)"/>
      <path d="{vidrio_de_bulbo(cx)}" fill="#0C0A16" opacity=".55"/>{patas}
      <path d="M{cx - 30} 132 V112 M{cx + 30} 132 V112 M{cx} 112 V96" stroke="#7C759C" stroke-width="3"/><ellipse cx="{cx}" cy="93" rx="17" ry="5" fill="none" stroke="#C9C4DC" stroke-width="3"/>
      <ellipse cx="{cx}" cy="134" rx="47" ry="8" fill="#CFC9DE" opacity=".55"/><ellipse cx="{cx}" cy="132" rx="47" ry="8" fill="none" stroke="#fff" stroke-opacity=".5"/>
      <rect x="{cx - 38}" y="136" width="76" height="144" rx="5" fill="url(#anodo)"/>{costillas}<rect x="{cx - 9}" y="146" width="18" height="124" rx="4" fill="#0B0810"/><rect x="{cx - 2}" y="150" width="4" height="116" rx="2" fill="#4A3B36"/>
      <ellipse cx="{cx}" cy="284" rx="47" ry="8" fill="#CFC9DE" opacity=".5"/><ellipse cx="{cx}" cy="282" rx="47" ry="8" fill="none" stroke="#fff" stroke-opacity=".45"/>
      <path d="M{cx - 57} 118 C{cx - 56} 80 {cx - 34} 61 {cx - 13} 55 C{cx - 8} 52 {cx - 8} 41 {cx} 37 C{cx + 8} 41 {cx + 8} 52 {cx + 13} 55 C{cx + 34} 61 {cx + 56} 80 {cx + 57} 118 C{cx + 30} 104 {cx - 30} 104 {cx - 57} 118 Z" fill="url(#plata)" opacity=".92"/>
      <path d="{vidrio_de_bulbo(cx)}" fill="url(#vidriob)"/><path d="{vidrio_de_bulbo(cx)}" fill="none" stroke="#DAD5F2" stroke-opacity=".5" stroke-width="2"/>
      <path d="M{cx - 46} 128 C{cx - 47} 200 {cx - 47} 250 {cx - 44} 300 L{cx - 35} 300 C{cx - 39} 250 {cx - 39} 190 {cx - 36} 128 Z" fill="#fff" opacity=".34" filter="url(#b2)"/><path d="M{cx + 47} 140 C{cx + 49} 200 {cx + 49} 250 {cx + 47} 296" stroke="#fff" stroke-opacity=".35" stroke-width="3" fill="none"/>"""


def interior():
    """Lo que se ve por la ventana con el aparato apagado."""
    w, h = VENTANA[2] * E, VENTANA[3] * E
    defs = CROMO + metal("anodo", "#6B6680", "#3A3648", "#17141F", 0, 0, 1, 0) + metal("plata", "#F5F3FF", "#8A84A6", "#2F2A44", 0, 0, 1, 0) + metal("baquelita", "#3A3148", "#1C1626", "#08060D", 0, 0, 0, 1) + """
      <linearGradient id="vidriob" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity=".26"/><stop offset=".16" stop-color="#fff" stop-opacity=".04"/><stop offset=".8" stop-color="#8B7FC0" stop-opacity=".03"/><stop offset="1" stop-color="#fff" stop-opacity=".18"/></linearGradient>
      <radialGradient id="caja" cx=".5" cy=".62" r=".75"><stop offset="0" stop-color="#231B38"/><stop offset=".6" stop-color="#120D20"/><stop offset="1" stop-color="#06040C"/></radialGradient>"""
    # Al fondo, el transformador y una tira de terminales, en penumbra.
    detras = """<rect width="480" height="376" fill="url(#caja)"/><rect x="196" y="120" width="88" height="170" rx="6" fill="#191329"/><path d="M196 136 h88 M196 152 h88 M196 168 h88 M196 184 h88 M196 200 h88 M196 216 h88 M196 232 h88 M196 248 h88 M196 264 h88" stroke="#2C2444" stroke-width="3"/>
      <rect x="208" y="104" width="64" height="20" rx="4" fill="#2A2140"/><rect y="352" width="480" height="24" fill="#0B0814"/><path d="M0 352 h480" stroke="#4A4070" stroke-opacity=".6" stroke-width="2"/>"""
    a = svg(w, h, detras + "".join(bulbo(cx) for cx in BULBOS), defs)
    a[..., :3] += grano(h, w, 0.012)[..., None]
    return np.clip(a, 0, 1)


def bulbos_luz():
    """La luz de los filamentos: el centro casi blanco, el vidrio teñido y lo que alcanza a pintar alrededor."""
    w, h = VENTANA[2] * E, VENTANA[3] * E
    defs = CROMO + """<radialGradient id="aura"><stop offset="0" stop-color="#FF9A3C" stop-opacity=".62"/><stop offset=".45" stop-color="#FF6A1F" stop-opacity=".24"/><stop offset="1" stop-color="#FF4A10" stop-opacity="0"/></radialGradient>
      <linearGradient id="hilo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF6DE"/><stop offset=".5" stop-color="#FFD08A"/><stop offset="1" stop-color="#FFF1CC"/></linearGradient>"""
    partes = '<rect width="480" height="376" fill="#FF7A28" opacity=".05"/><ellipse cx="240" cy="360" rx="250" ry="42" fill="url(#aura)" opacity=".8"/>'
    for cx in BULBOS:
        partes += f"""<ellipse cx="{cx}" cy="212" rx="150" ry="190" fill="url(#aura)"/><path d="{vidrio_de_bulbo(cx)}" fill="#FF8A35" opacity=".13"/>
          <rect x="{cx - 15}" y="142" width="30" height="132" rx="13" fill="#FF7A1E" opacity=".85" filter="url(#b12)"/><rect x="{cx - 8}" y="146" width="16" height="124" rx="6" fill="#FFA24A" filter="url(#b5)"/><rect x="{cx - 3}" y="149" width="6" height="118" rx="3" fill="url(#hilo)"/>
          <ellipse cx="{cx}" cy="138" rx="30" ry="7" fill="#FFC27A" opacity=".9" filter="url(#b5)"/><ellipse cx="{cx}" cy="279" rx="34" ry="8" fill="#FFB45E" opacity=".95" filter="url(#b5)"/>
          <path d="M{cx - 40} 140 v136 M{cx + 40} 140 v136" stroke="#FFB067" stroke-width="3" opacity=".6" filter="url(#b2)"/><path d="M{cx - 54} 130 C{cx - 56} 200 {cx - 56} 260 {cx - 54} 304" stroke="#FFC68A" stroke-width="4" fill="none" opacity=".55" filter="url(#b2)"/>
          <ellipse cx="{cx}" cy="104" rx="40" ry="16" fill="#FFB56B" opacity=".35" filter="url(#b5)"/><rect x="{cx - 60}" y="306" width="120" height="5" rx="2" fill="#FFD9A8" opacity=".55" filter="url(#b2)"/>"""
    guardar(svg(w, h, partes, defs), "bulbos-luz")


def rejilla():
    """Tres varillas cromadas al frente de los bulbos y el reflejo del vidrio."""
    w, h = VENTANA[2] * E, VENTANA[3] * E
    varillas = "".join(f'<rect y="{y + 9}" width="480" height="10" fill="#000" opacity=".5" filter="url(#b2)"/><rect y="{y}" width="480" height="11" rx="5" fill="url(#cromo)"/>' for y in (90, 184, 278))
    a = svg(w, h, f"""{varillas}<path d="M36 0 H150 L20 376 H0 V104 Z" fill="#fff" opacity=".055"/><path d="M196 0 H228 L98 376 H66 Z" fill="#fff" opacity=".045"/>
      <rect width="480" height="26" fill="url(#techo)"/><rect width="14" height="376" fill="url(#lado)"/>""",
            CROMO + '<linearGradient id="techo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity=".8"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient><linearGradient id="lado" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000" stop-opacity=".6"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>')
    guardar(a, "rejilla")


# ── El medidor ───────────────────────────────────────────────────────────────
MEDIDOR = (326, 58, 210, 120)
PIVOTE = (210, 290)                                      # de donde nace la aguja, por debajo de la carátula
APERTURA = 46                                            # grados a cada lado


def caratula():
    w, h = MEDIDOR[2] * E, MEDIDOR[3] * E
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    fibra = ruido(h, w, (3, 14), 2)
    luz = 0.93 - 0.10 * y / h + 0.035 * (fibra - 0.5) + grano(h, w, 0.010) - 0.10 * ((x / w - 0.5) ** 2 + (y / h - 0.45) ** 2) * 2
    papel = np.stack([luz * 0.985, luz * 0.935, luz * 0.80, np.ones_like(luz)], -1)
    im = Image.fromarray((np.clip(papel, 0, 1) * 255).astype(np.uint8)).resize((w * 2, h * 2), Image.BICUBIC)
    d = ImageDraw.Draw(im)
    cx, cy, r = PIVOTE[0] * 2, PIVOTE[1] * 2, 232 * 2
    tinta, rojo = (45, 32, 28, 255), (196, 30, 58, 255)
    caja = (cx - r, cy - r, cx + r, cy + r)
    corte = -APERTURA + 2 * APERTURA * 0.8
    d.arc(caja, 270 - APERTURA, 270 + corte, fill=tinta, width=5)
    d.arc(caja, 270 + corte, 270 + APERTURA, fill=rojo, width=15)
    for i in range(21):
        ang = math.radians(-APERTURA + 2 * APERTURA * i / 20)
        largo = 34 if i % 4 == 0 else 24 if i % 2 == 0 else 14
        s, c = math.sin(ang), math.cos(ang)
        d.line((cx + r * s, cy - r * c, cx + (r + largo) * s, cy - (r + largo) * c), fill=rojo if i >= 16 else tinta, width=6 if i % 4 == 0 else 3)
        if i % 4 == 0:
            d.text((cx + (r + 60) * s, cy - (r + 60) * c), str(i * 5), font=letra(38), fill=rojo if i >= 16 else tinta, anchor="mm")
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255


def medidor_capas():
    w, h = MEDIDOR[2] * E, MEDIDOR[3] * E
    # La lamparita de adentro: cálida, más fuerte arriba y al centro.
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    foco = np.exp(-(((x / w - 0.5) / 0.52) ** 2 + ((y / h - 0.18) / 0.75) ** 2))
    guardar(np.dstack([np.ones((h, w)), np.full((h, w), 0.76), np.full((h, w), 0.38), foco * 0.36]), "medidor-luz")
    a = svg(w, h, """<path d="M0 0 H250 L96 240 H0 Z" fill="#fff" opacity=".12"/><path d="M286 0 H316 L162 240 H132 Z" fill="#fff" opacity=".08"/><rect width="420" height="34" fill="url(#t)"/><rect width="16" height="240" fill="url(#l)"/>
      <rect y="206" width="420" height="34" fill="url(#p)"/><ellipse cx="210" cy="246" rx="54" ry="26" fill="#14101F"/><ellipse cx="210" cy="243" rx="54" ry="26" fill="none" stroke="#fff" stroke-opacity=".18" stroke-width="2"/>""",
            """<linearGradient id="t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity=".62"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient><linearGradient id="l" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000" stop-opacity=".5"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>
            <linearGradient id="p" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#3A2A18" stop-opacity=".45"/><stop offset="1" stop-color="#3A2A18" stop-opacity="0"/></linearGradient>""")
    guardar(a, "medidor-vidrio")


# ── El contador de cinta ─────────────────────────────────────────────────────
CONTADOR = (326, 198, 210, 48)
RUEDA = (32, 44)                                         # lo que se ve de cada rueda


def ruedas():
    """La tira de cada rueda: del 0 al 9 y otra vez el 0, para que gire sin saltos."""
    w, h = RUEDA[0] * E, RUEDA[1] * E
    for nombre, fondo, numero in (("rueda-minutos", (22, 19, 34), (243, 238, 224)), ("rueda-segundos", (226, 219, 200), (40, 28, 52))):
        im = Image.new("RGBA", (w * 2, h * 2 * 11), (*fondo, 255))
        d = ImageDraw.Draw(im)
        for i in range(11):
            d.text((w, h * 2 * i + h - 2), str(i % 10), font=letra(118, "Medium"), fill=(*numero, 255), anchor="mm")
            d.line((0, h * 2 * i, w * 2, h * 2 * i), fill=tuple(int(c * 0.7) for c in fondo) + (255,), width=3)
        a = np.asarray(im.resize((w, h * 11), Image.LANCZOS), np.float32).copy() / 255
        a[..., :3] *= (0.93 + 0.14 * ruido(h * 11, w, (5, 40), 2))[..., None]
        a[..., :3] += grano(h * 11, w, 0.016)[..., None]
        guardar(a, nombre)
    # La curva de la rueda: sombra arriba y abajo, brillo al centro.
    y = np.linspace(-1, 1, h, dtype=np.float32)[:, None] * np.ones((1, w), np.float32)
    sombra = np.clip(np.abs(y) ** 2.6 * 0.95, 0, 1)
    brillo = np.exp(-((y + 0.30) / 0.20) ** 2) * 0.16
    x = np.abs(np.linspace(-1, 1, w))[None, :]
    sombra = np.clip(sombra + 0.5 * np.clip(x - 0.88, 0, 1) / 0.12, 0, 1)
    alfa = np.clip(sombra + brillo, 0, 1)
    guardar(np.dstack([np.broadcast_to((brillo / np.maximum(alfa, 1e-4))[..., None], (h, w, 3)), alfa]), "rueda-curva")


# ── La perilla ───────────────────────────────────────────────────────────────
PERILLA = (628, 126)


def perilla():
    """Baquelita con la orilla moleteada y una tapa de aluminio torneado. La luz se queda quieta; la raya gira."""
    lado = 128 * E
    y, x = np.mgrid[0:lado, 0:lado].astype(np.float32)
    x, y = x - (lado - 1) / 2, y - (lado - 1) / 2
    r, a = np.hypot(x, y), np.arctan2(y, x)
    R, tapa = 50 * E, 33 * E
    hacia = np.cos(a + math.radians(125))                       # cuánto mira a la luz
    muescas = 0.5 + 0.5 * np.sin(a * 54)
    orilla = escalon(R - 15, R - 11, r)
    faldon = 0.085 + 0.05 * hacia * escalon(tapa, R, r) + orilla * (0.03 + 0.12 * muescas * (0.55 + 0.45 * hacia)) + 0.16 * np.exp(-((r - (R - 13)) / 2.2) ** 2) * np.clip(hacia, 0, 1)
    color = np.stack([faldon * 1.0, faldon * 0.92, faldon * 1.28], -1)
    vueltas = ruido(1, 900, (1, 3), 1)[0]
    torno = np.interp(r.ravel(), np.linspace(0, tapa, 900), vueltas).reshape(r.shape)
    brillo = np.abs(np.cos(a + math.radians(38))) ** 5 + 0.75 * np.abs(np.cos(a + math.radians(128))) ** 9
    aluminio = 0.34 + 0.40 * brillo + 0.10 * (torno - 0.5) + 0.10 * hacia
    aluminio += 0.34 * np.exp(-((r - (tapa - 2.5)) / 1.8) ** 2) * (0.4 + 0.6 * hacia)
    en_tapa = 1 - escalon(tapa - 1, tapa + 1, r)
    color = color * (1 - en_tapa[..., None]) + np.stack([aluminio * 0.92, aluminio * 0.88, aluminio * 1.10], -1) * en_tapa[..., None]
    color *= (1 - 0.6 * np.exp(-((r - tapa - 3) / 3) ** 2) * (1 - en_tapa))[..., None]
    color += grano(lado, lado, 0.010)[..., None]
    alfa = 1 - escalon(R - 1, R + 1, r)
    disco = (np.hypot(x - 7, y - 15) < R).astype(np.float32)
    sombra = desenfocar(disco, 11) * 0.85
    capa = np.dstack([np.full((lado, lado, 3), 0.015), sombra])
    guardar(encima(capa, np.dstack([np.clip(color, 0, 1), alfa])), "perilla")
    c = lado / 2
    marca = svg(lado, lado, f"""<g filter="url(#b2)" opacity=".6"><rect x="{c - 3}" y="{c - R + 6}" width="8" height="{R - tapa - 6}" rx="3" fill="#000"/></g><rect x="{c - 4}" y="{c - R + 3}" width="8" height="{R - tapa - 5}" rx="3" fill="#F6EFDC"/>
      <rect x="{c - 3}" y="{c - tapa + 7}" width="6" height="30" rx="3" fill="#1A1430"/><rect x="{c + 2}" y="{c - tapa + 8}" width="1.500" height="28" fill="#fff" opacity=".55"/>""", CROMO)
    guardar(marca, "perilla-marca")


# ── La joya y la palanca ─────────────────────────────────────────────────────
JOYA = (748, 78)
PALANCA = (748, 178)


def joya():
    """La luz piloto: una amatista tallada en su aro cromado, apagada y encendida."""
    lado = 52 * E
    c, R = lado / 2, 34
    colores = {"joya-apagada": (("#4B3A86", "#2A1D58", "#3A2B70", "#1B1140"), "#6D5BB5", 0.5), "joya-encendida": (("#E9DDFF", "#A67BFF", "#CDB4FF", "#7C3AED"), "#FFFFFF", 1.0)}
    for nombre, (tonos, centro, brillo) in colores.items():
        facetas = ""
        for i in range(12):
            a0, a1, am = (math.radians(30 * i - 90 + d) for d in (0, 30, 15))
            p = lambda ang, rr: f"{c + rr * math.cos(ang):.1f} {c + rr * math.sin(ang):.1f}"  # noqa: E731
            facetas += f'<path d="M{p(a0, R)} A{R} {R} 0 0 1 {p(a1, R)} L{p(am, 19)} Z" fill="{tonos[i % 2]}"/><path d="M{p(a0, R)} L{p(am, 19)} L{p(a0, 11)} L{p(am - math.radians(30), 19)} Z" fill="{tonos[2 + i % 2]}"/>'
        estrella = " ".join(f"{c + (11 if i % 2 == 0 else 6) * math.cos(math.radians(30 * i - 90)):.1f},{c + (11 if i % 2 == 0 else 6) * math.sin(math.radians(30 * i - 90)):.1f}" for i in range(12))
        a = svg(lado, lado, f"""<circle cx="{c + 3}" cy="{c + 6}" r="46" fill="#04030B" opacity=".75" filter="url(#b5)"/><circle cx="{c}" cy="{c}" r="45" fill="url(#cromo)"/><circle cx="{c}" cy="{c}" r="44" fill="none" stroke="#fff" stroke-opacity=".45"/><circle cx="{c}" cy="{c}" r="37" fill="#0A0618"/>
          <circle cx="{c}" cy="{c}" r="{R}" fill="{tonos[1]}"/>{facetas}<polygon points="{estrella}" fill="{centro}" opacity="{brillo}"/><ellipse cx="{c - 9}" cy="{c - 15}" rx="15" ry="8" fill="#fff" opacity="{0.30 + 0.35 * brillo}" transform="rotate(-24 {c - 9} {c - 15})" filter="url(#b2)"/>""", CROMO)
        guardar(a, nombre)
    n = 150 * E
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.hypot(x - (n - 1) / 2, y - (n - 1) / 2) / (n / 2)
    halo = np.clip(1 - r, 0, 1) ** 2.4 * 0.75
    guardar(np.dstack([np.full((n, n), 0.66), np.full((n, n), 0.48), np.ones((n, n)), halo]), "halo")


def palanca():
    """El interruptor de palanca: tuerca, rosca y el bate cromado, abajo (apagado) o arriba."""
    w, h = 72 * E, 116 * E
    cx, cy = w / 2, h / 2
    hexagono = " ".join(f"{cx + 33 * math.cos(math.radians(60 * i + 8)):.1f},{cy + 33 * math.sin(math.radians(60 * i + 8)):.1f}" for i in range(6))
    for nombre, s in (("palanca-abajo", 1), ("palanca-arriba", -1)):
        punta = cy + s * 84
        bate = f"M{cx - 7} {cy} L{cx - 12.5} {punta - s * 10} Q{cx - 14} {punta + s * 7} {cx} {punta + s * 7} Q{cx + 14} {punta + s * 7} {cx + 12.5} {punta - s * 10} L{cx + 7} {cy} Z"
        a = svg(w, h, f"""<circle cx="{cx + 4}" cy="{cy + 8}" r="42" fill="#04030B" opacity=".75" filter="url(#b5)"/><circle cx="{cx}" cy="{cy}" r="40" fill="url(#cromo)"/><circle cx="{cx}" cy="{cy}" r="39.300" fill="none" stroke="#fff" stroke-opacity=".5"/>
          <polygon points="{hexagono}" fill="url(#cromoh)" stroke="#1A1532" stroke-width="1.500"/><circle cx="{cx}" cy="{cy}" r="21" fill="#0A0716"/><circle cx="{cx}" cy="{cy}" r="20" fill="none" stroke="#8D86AE" stroke-width="3"/>
          <path d="{bate}" fill="#000" opacity=".6" filter="url(#b5)" transform="translate(10 {12 if s > 0 else 20})"/><path d="{bate}" fill="url(#cromoh)"/><path d="{bate}" fill="none" stroke="#120D26" stroke-opacity=".6"/>
          <ellipse cx="{cx - 3}" cy="{punta - s * 1}" rx="5" ry="9" fill="#fff" opacity=".85" filter="url(#b2)"/><circle cx="{cx}" cy="{cy}" r="8" fill="#3A3458"/><circle cx="{cx - 2}" cy="{cy - 2}" r="4" fill="#C9C4DC"/>""", CROMO)
        guardar(a, nombre)


# ── La unidad de en medio ────────────────────────────────────────────────────
PANTALLA = (290, 318, 350, 76)
ENTRADA = (96, 356)
PROBAR = (664, 318, 120, 76)


def luces():
    """Los diodos de la revisión: apagado, verde, ámbar y rojo, con su resplandor."""
    n = 28 * E
    c = n / 2
    for nombre, claro, medio, oscuro, resplandor in (("luz-apagada", "#5A5276", "#2B2542", "#120E20", 0), ("luz-verde", "#F0FFF8", "#4FE3A5", "#0D7A50", 1), ("luz-ambar", "#FFF8E0", "#FFB52E", "#A85F00", 1), ("luz-roja", "#FFE9EC", "#FF4D6D", "#8E0B28", 1)):
        a = svg(n, n, f"""<circle cx="{c}" cy="{c}" r="25" fill="{medio}" opacity="{0.55 * resplandor}" filter="url(#b5)"/><circle cx="{c + 1}" cy="{c + 2}" r="13.500" fill="#04030B"/><circle cx="{c}" cy="{c}" r="13" fill="url(#cromo)"/><circle cx="{c}" cy="{c}" r="10" fill="#0A0716"/>
          <circle cx="{c}" cy="{c}" r="9" fill="url(#d)"/><ellipse cx="{c - 2.5}" cy="{c - 4}" rx="4" ry="2.600" fill="#fff" opacity="{0.85 if resplandor else 0.4}"/>""",
                CROMO + f'<radialGradient id="d" cx=".42" cy=".36" r=".75"><stop offset="0" stop-color="{claro}"/><stop offset=".45" stop-color="{medio}"/><stop offset="1" stop-color="{oscuro}"/></radialGradient>')
        guardar(a, nombre)


def boton_probar():
    """Un pulsador ancho de acrílico lechoso, con su foco adentro."""
    w, h = PROBAR[2] * E, PROBAR[3] * E
    for nombre, arriba, medio, abajo, aura in (("probar-apagado", "#B9ADF0", "#6D5FB8", "#3D3280", 0), ("probar-encendido", "#FFFFFF", "#D9C8FF", "#A074FF", 1)):
        a = svg(w, h, f"""<rect x="6" y="6" width="{w - 12}" height="{h - 12}" rx="15" fill="#05040C"/><rect x="6" y="8" width="{w - 12}" height="{h - 12}" rx="15" fill="none" stroke="#B9B0EC" stroke-opacity=".3" stroke-width="2"/>
          <rect x="14" y="16" width="{w - 28}" height="{h - 28}" rx="11" fill="{medio}" opacity="{0.9 * aura}" filter="url(#b5)"/><rect x="16" y="14" width="{w - 32}" height="{h - 32}" rx="10" fill="url(#ac)"/><rect x="17" y="15" width="{w - 34}" height="{h - 34}" rx="9" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1.600"/>
          <rect x="24" y="18" width="{w - 48}" height="26" rx="9" fill="#fff" opacity=".22"/>""",
                CROMO + f'<linearGradient id="ac" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{arriba}"/><stop offset=".45" stop-color="{medio}"/><stop offset="1" stop-color="{abajo}"/></linearGradient>')
        a[..., :3] += ((ruido(h, w, 7, 2) - 0.5) * 0.05 * (a[..., 3] > 0.97))[..., None]
        guardar(a, nombre)


def enchufe():
    """El plug de la guitarra, en ángulo: tapa la entrada y el cable cuelga hacia abajo."""
    w, h = 76 * E, 226 * E
    cx = w / 2
    cable = f"M{cx} 92 C{cx} 190 {cx - 26} 230 {cx - 14} 330 C{cx - 6} 372 {cx + 2} 400 {cx + 2} 460"
    a = svg(w, h, f"""<path d="{cable}" stroke="#000" stroke-width="24" fill="none" opacity=".55" filter="url(#b5)" transform="translate(9 8)"/>
      <path d="{cable}" stroke="#1B1230" stroke-width="21" fill="none"/><path d="{cable}" stroke="#3E2D66" stroke-width="13" fill="none"/>
      <path d="{cable}" stroke="#8C74C8" stroke-width="3.500" fill="none" opacity=".8" transform="translate(-4 0)"/>
      <rect x="{cx - 34}" y="12" width="76" height="92" rx="20" fill="#000" opacity=".6" filter="url(#b5)"/><rect x="{cx - 19}" y="88" width="38" height="34" rx="7" fill="url(#hule)"/><path d="M{cx - 18} 97 h36 M{cx - 18} 105 h36 M{cx - 18} 113 h36" stroke="#05040C" stroke-width="3"/>
      <rect x="{cx - 38}" y="8" width="76" height="84" rx="22" fill="url(#cromo)"/><rect x="{cx - 37}" y="9" width="74" height="82" rx="21" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="1.600"/><circle cx="{cx}" cy="48" r="17" fill="url(#cromoh)"/><circle cx="{cx}" cy="48" r="16.500" fill="none" stroke="#1E1936" stroke-opacity=".6"/>
      <path d="M{cx - 10} 48 h20" stroke="#1A1532" stroke-width="4.500" stroke-linecap="round" transform="rotate(-28 {cx} 48)"/>""", CROMO + metal("hule", "#4A4360", "#1C1828", "#0A0812", 0, 0, 1, 0))
    guardar(a, "enchufe")
    # Lo que sigue del cable, recto, para repetirlo hacia abajo: el último renglón de la imagen.
    franja = np.repeat(a[-6:-5, 20 * E:60 * E], 16, axis=0)
    guardar(franja, "cable")


def cinta():
    """Cinta de papel: crepé, medio transparente en la orilla y rasgada a mano en las puntas."""
    w, h = 150 * E, 30 * E
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    crepe = ruido(h, w, (40, 3), 2)
    luz = 0.86 + 0.09 * (crepe - 0.5) + 0.05 * (ruido(h, w, 60, 2) - 0.5) + grano(h, w, 0.012)
    color = np.stack([luz * 1.0, luz * 0.94, luz * 0.76], -1)
    rasgo = 10 * ruido(h, 1, (5, 1), 2)[:, 0][:, None] + 4 * ruido(h, 1, (2, 1), 1)[:, 0][:, None]
    otro = 9 * ruido(h, 1, (6, 1), 2)[:, 0][:, None] + 4 * ruido(h, 1, (2, 1), 1)[:, 0][:, None]
    alfa = np.clip(x - rasgo, 0, 1) * np.clip(w - 1 - x - otro, 0, 1) * np.clip(np.minimum(y - 5, h - 6 - y), 0, 1) * 0.97
    sombra = desenfocar(np.roll(alfa, 3, 0), 3) * 0.6
    guardar(encima(np.dstack([np.zeros((h, w, 3)), sombra]), np.dstack([np.clip(color, 0, 1), alfa])), "cinta")


def crece(m, radio):
    """Engorda una silueta en redondo, para que las esquinas de la orilla no salgan cuadradas."""
    vecinos = [(dy, dx) for dy in range(-radio, radio + 1) for dx in range(-radio, radio + 1) if dy * dy + dx * dx <= radio * (radio + 0.6)]
    return np.maximum.reduce([np.roll(m, v, (0, 1)) for v in vecinos])


def calcomania():
    """Sudo DJ, en una calcomanía de vinil con su orilla blanca, un poco levantada."""
    sudo = Image.open(SUDO).convert("RGBA").resize((156, 192), Image.LANCZOS)
    lienzo = Image.new("RGBA", (184, 220))
    lienzo.paste(sudo, (14, 14))
    a = np.asarray(lienzo, np.float32) / 255
    orilla = crece(np.clip(a[..., 3] * 3, 0, 1), 6)
    # Que no queden agujeros ni rendijas: entre el disco, el brazo y el cuerpo, o entre las patas.
    cerrada = desenfocar(1 - crece(1 - crece(orilla, 10), 10), 0.7)
    h, w = cerrada.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    vinil = np.dstack([np.stack([np.full((h, w), 0.96), np.full((h, w), 0.95), np.full((h, w), 0.93)], -1), cerrada])
    sombra = np.dstack([np.zeros((h, w, 3)), desenfocar(np.roll(np.roll(cerrada, 5, 0), 3, 1), 3.5) * 0.7])
    total = encima(encima(sombra, vinil), a)
    # El brillo del vinil cruza toda la calcomanía.
    franja = np.exp(-(((x + 0.8 * y - 150) / 26) ** 2)) * 0.20 * cerrada
    total[..., :3] = total[..., :3] * (1 - franja[..., None]) + franja[..., None]
    guardar(total, "calcomania")


def tecla():
    """Una tecla ancha de plástico mate, en nueve partes (borde de 20)."""
    w, h = 120, 84
    a = svg(w, h, """<rect x="2" y="2" width="116" height="80" rx="16" fill="#05040C"/><rect x="2" y="4" width="116" height="79" rx="16" fill="none" stroke="#B9B0EC" stroke-opacity=".28" stroke-width="2"/>
      <rect x="8" y="6" width="104" height="68" rx="12" fill="url(#k)"/><rect x="9" y="7" width="102" height="66" rx="11" fill="none" stroke="#fff" stroke-opacity=".28" stroke-width="1.600"/><rect x="14" y="8" width="92" height="12" rx="6" fill="#fff" opacity=".10"/>""",
            CROMO + metal("k", "#6E64A4", "#4A4180", "#2D2658"))
    a[..., :3] += (grano(h, w, 0.022) * (a[..., 3] > 0.97))[..., None]
    guardar(a, "tecla")


# ── El frente completo ───────────────────────────────────────────────────────
def frente():
    W, H = ANCHO * E, ALTO * E
    total = np.zeros((H, W, 4), np.float32)
    # Cada unidad: su placa de pintura, el canto de arriba con luz, el de abajo en sombra.
    for y0, alto in UNIDADES:
        h = alto * E
        placa = pintura(h, W)
        y = np.arange(h, dtype=np.float32)[:, None, None]
        x = np.arange(W, dtype=np.float32)[None, :, None]
        placa *= 1.22 - 0.40 * y / h                                   # la lámpara está arriba
        placa *= 1.08 - 0.22 * np.abs(x / W - 0.38)
        placa += 0.30 * np.exp(-((y - 1.5) / 1.6) ** 2) * np.array([0.9, 0.85, 1.15])
        placa *= 1 - 0.65 * np.exp(-((h - 1 - y) / 3.0) ** 2)
        m = svg(W, h, f'<rect width="{W}" height="{h}" rx="9" fill="#fff"/>')[..., 3]
        encima(total, np.dstack([np.clip(placa, 0, 1), m]), 0, y0 * E)
    base = total[..., 3].copy()

    x, y, w, h = (v * E for v in VENTANA)
    mx, my, mw, mh = (v * E for v in MEDIDOR)
    cx, cy, cw, ch = (v * E for v in CONTADOR)
    px, py, pw, ph = (v * E for v in PANTALLA)
    jx, jy = (v * E for v in ENTRADA)
    kx, ky = (v * E for v in PERILLA)
    partes = ""
    # Los oídos del rack: ranuras alargadas con su tornillo.
    giros = (12, 71, -33, 48, 95, 20, -58, 33, 7, 80)
    lugares = [(35, 44), (35, 528), (1645, 44), (1645, 528), (35, 584 + 44), (35, 584 + 324), (1645, 584 + 44), (1645, 584 + 324), (35, 964 + 64), (1645, 964 + 64)]
    for (tx, ty), giro in zip(lugares, giros):
        partes += f'<rect x="{tx - 25}" y="{ty - 15}" width="50" height="30" rx="15" fill="#04030B"/><rect x="{tx - 25}" y="{ty - 13}" width="50" height="30" rx="15" fill="none" stroke="#B9B0EC" stroke-opacity=".25" stroke-width="2"/>' + tornillo(tx, ty, giro)
    # La línea serigrafiada bajo el título, gastada.
    serie = 'stroke="#EFE9D8" stroke-opacity=".34" stroke-width="2.400" fill="none"'
    partes += f'<path d="M116 88 H1564" {serie}/>'
    # Ventana de bulbos, medidor, contador y pantalla.
    partes += f'<rect x="{x - 16}" y="{y - 16}" width="{w + 32}" height="{h + 32}" rx="24" fill="url(#cromo)"/><rect x="{x - 15}" y="{y - 15}" width="{w + 30}" height="{h + 30}" rx="23" fill="none" stroke="#fff" stroke-opacity=".5"/>' + hueco(x, y, w, h, 14)
    partes += f'<rect x="{mx - 14}" y="{my - 14}" width="{mw + 28}" height="{mh + 28}" rx="16" fill="url(#negro)"/><rect x="{mx - 13}" y="{my - 13}" width="{mw + 26}" height="{mh + 26}" rx="15" fill="none" stroke="#fff" stroke-opacity=".28" stroke-width="1.600"/>' + hueco(mx, my, mw, mh, 8, "#2A2018")
    partes += f'<rect x="{cx - 14}" y="{cy - 10}" width="{cw + 28}" height="{ch + 20}" rx="12" fill="url(#negro)"/><rect x="{cx - 13}" y="{cy - 9}" width="{cw + 26}" height="{ch + 18}" rx="11" fill="none" stroke="#fff" stroke-opacity=".22" stroke-width="1.600"/>' + hueco(cx, cy, cw, ch, 6)
    partes += f'<rect x="{px - 14}" y="{py - 14}" width="{pw + 28}" height="{ph + 28}" rx="16" fill="url(#negro)"/><rect x="{px - 13}" y="{py - 13}" width="{pw + 26}" height="{ph + 26}" rx="15" fill="none" stroke="#fff" stroke-opacity=".28" stroke-width="1.600"/>' + hueco(px, py, pw, ph, 8, "#03141A")
    # La escala de la perilla: cuatro topes.
    for i in range(4):
        ang = math.radians(-66 + 44 * i)
        s, c = math.sin(ang), math.cos(ang)
        partes += f'<path d="M{kx + 112 * s:.1f} {ky - 112 * c:.1f} L{kx + 126 * s:.1f} {ky - 126 * c:.1f}" stroke="#EFE9D8" stroke-opacity=".85" stroke-width="5" stroke-linecap="round"/>'
    # La entrada: rondana, tuerca y el agujero.
    tuerca = " ".join(f"{jx + 38 * math.cos(math.radians(60 * i + 14)):.1f},{jy + 38 * math.sin(math.radians(60 * i + 14)):.1f}" for i in range(6))
    partes += f'<circle cx="{jx + 4}" cy="{jy + 8}" r="52" fill="#04030B" opacity=".7" filter="url(#b5)"/><circle cx="{jx}" cy="{jy}" r="50" fill="url(#cromo)"/><circle cx="{jx}" cy="{jy}" r="49" fill="none" stroke="#fff" stroke-opacity=".5"/><polygon points="{tuerca}" fill="url(#negro)" stroke="#6E679A" stroke-width="1.500"/><circle cx="{jx}" cy="{jy}" r="22" fill="#020108"/><circle cx="{jx}" cy="{jy}" r="22" fill="none" stroke="#8D86AE" stroke-width="3"/>'
    capa = svg(W, H, partes, CROMO + metal("negro", "#3A3452", "#1D1930", "#0C0916"))
    encima(total, capa)
    encima(total, interior(), x, y)
    encima(total, caratula(), mx, my)
    # Rayitas de fósforo de la pantalla apagada.
    trama = np.zeros((ph, pw, 4), np.float32)
    trama[..., 0:3] = np.array([0.20, 0.75, 0.80])
    trama[::3, :, 3] = 0.055
    trama[..., 3] += 0.05 * np.exp(-((np.arange(ph)[:, None] / ph - 0.16) / 0.16) ** 2)
    encima(total, trama, px, py)
    # Esquinas redondas de la ventana y de la carátula: se vuelve a poner el filo.
    filo = svg(W, H, f'<path d="M{x} {y} h{w} v{h} h-{w}z M{x + 14} {y} a14 14 0 0 0 -14 14 v{h - 28} a14 14 0 0 0 14 14 h{w - 28} a14 14 0 0 0 14 -14 v-{h - 28} a14 14 0 0 0 -14 -14z" fill="#0A0814" fill-rule="evenodd"/>'
                     f'<path d="M{mx} {my} h{mw} v{mh} h-{mw}z M{mx + 8} {my} a8 8 0 0 0 -8 8 v{mh - 16} a8 8 0 0 0 8 8 h{mw - 16} a8 8 0 0 0 8 -8 v-{mh - 16} a8 8 0 0 0 -8 -8z" fill="#171226" fill-rule="evenodd"/>')
    encima(total, filo)
    total[..., 3] = base
    # Un poco de uso: polvo en los rincones de abajo y rayones finos.
    n = ruido(H, W, 220, 3)
    total[..., :3] *= (0.96 + 0.08 * n)[..., None]
    rayas = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(rayas)
    for _ in range(26):
        rx, ry = taller.azar.uniform(0, W), taller.azar.uniform(0, H)
        largo, ang = taller.azar.uniform(20, 90), taller.azar.uniform(-0.5, 0.5)
        d.line((rx, ry, rx + largo * math.cos(ang), ry + largo * math.sin(ang)), fill=int(taller.azar.uniform(18, 60)), width=1)
    total[..., :3] += (np.asarray(rayas, np.float32) / 255 * 0.35)[..., None]
    guardar(np.clip(total, 0, 1), "frente")


def vista():
    """El rack encendido, de cerca, para la bienvenida (Despegue)."""
    def pieza(nombre):
        return np.asarray(Image.open(taller.PLASMOIDES / f"org.andromeda.estudio/contents/images/{nombre}.png").convert("RGBA"), np.float32) / 255
    total = pieza("frente")
    x, y = VENTANA[0] * E, VENTANA[1] * E
    mx, my = MEDIDOR[0] * E, MEDIDOR[1] * E
    encima(total, pieza("bulbos-luz"), x, y)
    encima(total, pieza("rejilla"), x, y)
    encima(total, pieza("medidor-luz"), mx, my)
    ang = math.radians(-APERTURA + 2 * APERTURA * 0.34)
    aguja = svg(MEDIDOR[2] * E, MEDIDOR[3] * E, f'<path d="M{PIVOTE[0]} {PIVOTE[1]} L{PIVOTE[0] + 256 * math.sin(ang):.1f} {PIVOTE[1] - 256 * math.cos(ang):.1f}" stroke="#1B1024" stroke-width="4"/>')
    encima(total, aguja, mx, my)
    encima(total, pieza("medidor-vidrio"), mx, my)
    recorte = total[72:392, 60:1112, :3]
    Image.fromarray((np.clip(recorte, 0, 1) * 255).astype(np.uint8)).save(
        taller.PLASMOIDES / "org.andromeda.estudio/contents/images/vista.jpg", quality=88)
    print("estudio/vista.jpg")


if __name__ == "__main__":
    for hacer in (frente, bulbos_luz, rejilla, medidor_capas, ruedas, perilla, joya, palanca, luces, boton_probar, enchufe, cinta, calcomania, tecla, vista):
        hacer()
