#!/usr/bin/env python3
"""Íconos de Ecos, Cabinas, Cuarentena, el Modo Estudio, ¿Por qué no suena? y el Sistema afinado.

Como el emblema y los demás: solo degradados, elipses y trazos (sin filtros ni clipPath),
para que el renderizador SVG de Qt los dibuje igual que un navegador.

Uso:  python3 assets/ventanas/generar-iconos.py
"""

import math
import random
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "system_files/usr/share/icons/hicolor/scalable/apps"

DEFS = """<radialGradient id="fondo" cx="50%" cy="42%" r="62%"><stop offset="0" stop-color="#2A1F63"/><stop offset="0.55" stop-color="#1B1440"/><stop offset="1" stop-color="#0B0B1E"/></radialGradient>
    <linearGradient id="linea" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#22D3EE"/><stop offset="0.55" stop-color="#8B5CF6"/><stop offset="1" stop-color="#F472B6"/></linearGradient>
    <linearGradient id="metal" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3B3560"/><stop offset="0.22" stop-color="#A9A3C9"/><stop offset="0.4" stop-color="#FDF4FF"/><stop offset="0.6" stop-color="#A9A3C9"/><stop offset="1" stop-color="#3B3560"/></linearGradient>
    <linearGradient id="metalv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#A9A3C9"/><stop offset="0.25" stop-color="#FDF4FF"/><stop offset="0.6" stop-color="#8A83B0"/><stop offset="1" stop-color="#2B2650"/></linearGradient>
    <radialGradient id="cian"><stop offset="0" stop-color="#E8FCFF"/><stop offset="0.35" stop-color="#22D3EE"/><stop offset="1" stop-color="#22D3EE" stop-opacity="0"/></radialGradient>
    <radialGradient id="rosa"><stop offset="0" stop-color="#FFF0F8"/><stop offset="0.35" stop-color="#F472B6"/><stop offset="1" stop-color="#F472B6" stop-opacity="0"/></radialGradient>"""


def n(x):
    return f"{x:.2f}".rstrip("0").rstrip(".")


def estrellas(semilla, cuantas, libre):
    azar, salida = random.Random(semilla), []
    while len(salida) < cuantas:
        r, a = 226 * math.sqrt(azar.random()), azar.uniform(0, 2 * math.pi)
        x, y = 256 + r * math.cos(a), 256 + r * math.sin(a)
        if libre(x, y):
            salida.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{azar.choice([0.9, 1.1, 1.4, 1.9])}" fill="{azar.choice(["#FDF4FF", "#FDF4FF", "#22D3EE", "#F472B6"])}" opacity="{n(azar.uniform(0.35, 0.95))}"/>')
    return "".join(salida)


def icono(nombre, dentro, defs="", libre=lambda x, y: True, semilla=1):
    (OUT / f"{nombre}.svg").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    {DEFS}
    {defs}
  </defs>
  <circle cx="256" cy="256" r="244" fill="url(#fondo)"/>
  <circle cx="256" cy="256" r="241" fill="none" stroke="url(#linea)" stroke-width="6" opacity="0.8"/>
  {estrellas(semilla, 46, libre)}
  {dentro}
</svg>
""", encoding="utf-8")
    print(f"{nombre}.svg")


def ecos():
    """El disco de las fechas: cada aro es una copia, y el brazo está sobre una de ellas."""
    aros = "".join(f'<circle cx="236" cy="272" r="{r}" fill="none" stroke="{c}" stroke-width="{g}" opacity="{o}"/>' for r, c, g, o in
                   ((168, "#8B5CF6", 5, 0.95), (146, "#8B5CF6", 3, 0.55), (126, "#22D3EE", 7, 1), (106, "#8B5CF6", 3, 0.5), (90, "#F472B6", 3, 0.5)))
    surcos = "".join(f'<circle cx="236" cy="272" r="{r}" fill="none" stroke="#FDF4FF" stroke-width="1" opacity="0.07"/>' for r in range(74, 178, 5))
    icono("andromeda-ecos", f"""<circle cx="236" cy="272" r="180" fill="url(#vinilo)"/>{surcos}
  <path d="M236 272 L112 142 A180 180 0 0 1 168 105 Z" fill="#FDF4FF" opacity="0.10"/><path d="M236 272 L360 402 A180 180 0 0 1 304 439 Z" fill="#FDF4FF" opacity="0.06"/>
  {aros}<circle cx="236" cy="272" r="62" fill="url(#etiqueta)"/><circle cx="236" cy="272" r="55" fill="none" stroke="#22D3EE" stroke-width="2" opacity="0.7"/>
  <ellipse cx="236" cy="272" rx="40" ry="15" fill="none" stroke="#FDF4FF" stroke-width="4" opacity="0.85" transform="rotate(-24 236 272)"/><circle cx="236" cy="272" r="9" fill="#0B0B1E"/>
  <path d="M404 112 L404 250 Q404 300 346 330" fill="none" stroke="#14102E" stroke-width="24" stroke-linecap="round"/><path d="M404 112 L404 250 Q404 300 346 330" fill="none" stroke="#A9A3C9" stroke-width="16" stroke-linecap="round"/>
  <path d="M400 112 L400 248 Q400 296 345 325" fill="none" stroke="#FDF4FF" stroke-width="5" stroke-linecap="round"/><circle cx="404" cy="118" r="36" fill="url(#perno)"/><circle cx="404" cy="118" r="13" fill="#2B2650"/>
  <circle cx="338" cy="336" r="30" fill="url(#cian)"/>""",
          """<radialGradient id="vinilo" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#1B1640"/><stop offset="0.9" stop-color="#100C28"/><stop offset="0.97" stop-color="#5A4F95"/><stop offset="1" stop-color="#1B1640"/></radialGradient>
    <radialGradient id="etiqueta" cx="40%" cy="35%" r="80%"><stop offset="0" stop-color="#8B5CF6"/><stop offset="1" stop-color="#3B1F8F"/></radialGradient>
    <radialGradient id="perno" cx="36%" cy="30%" r="80%"><stop offset="0" stop-color="#FFFFFF"/><stop offset="0.5" stop-color="#9A93C2"/><stop offset="1" stop-color="#2A254E"/></radialGradient>""",
          lambda x, y: math.hypot(x - 236, y - 272) > 186, 4)


def cabinas():
    """La ventana de la cabina, con los cursores de tres agentes trabajando a la vez."""
    def cursor(x, y, color, tamano):
        return (f'<g transform="translate({x} {y}) scale({tamano})"><path d="M0 0 L0 62 L15 48 L25 72 L37 67 L27 44 L48 43 Z" fill="#0B0B1E" opacity="0.45" transform="translate(5 7)"/>'
                f'<path d="M0 0 L0 62 L15 48 L25 72 L37 67 L27 44 L48 43 Z" fill="{color}" stroke="#FDF4FF" stroke-width="4" stroke-linejoin="round"/></g>')
    icono("andromeda-cabinas", f"""<rect x="92" y="126" width="328" height="248" rx="20" fill="#05040F" opacity="0.5" transform="translate(6 12)"/><rect x="92" y="126" width="328" height="248" rx="20" fill="url(#nogal)"/>
  <path d="M112 128 H400 Q418 130 418 148" fill="none" stroke="#F2C4A8" stroke-width="4" opacity="0.55" stroke-linecap="round"/><rect x="118" y="152" width="276" height="196" rx="8" fill="none" stroke="#C9A57E" stroke-width="5"/>
  <rect x="122" y="156" width="268" height="188" rx="5" fill="url(#sala)"/><path d="M122 250 L218 156 H270 L122 300 Z" fill="#FDF4FF" opacity="0.09"/><path d="M122 322 L294 156 H312 L122 339 Z" fill="#FDF4FF" opacity="0.06"/>
  {cursor(168, 186, "#8B5CF6", 1.15)}{cursor(262, 232, "#22D3EE", 1)}{cursor(326, 178, "#F472B6", 0.86)}
  <rect x="196" y="84" width="120" height="34" rx="9" fill="url(#metalv)"/><rect x="202" y="90" width="108" height="22" rx="5" fill="#F472B6"/><rect x="202" y="90" width="108" height="9" rx="4" fill="#FFF0F8" opacity="0.55"/><circle cx="256" cy="101" r="74" fill="url(#rosa)" opacity="0.22"/>
  <rect x="112" y="392" width="288" height="26" rx="8" fill="url(#metalv)" opacity="0.9"/><circle cx="160" cy="405" r="7" fill="#22D3EE"/><circle cx="192" cy="405" r="7" fill="#8B5CF6"/><circle cx="224" cy="405" r="7" fill="#F472B6"/><path d="M262 405 H378" stroke="#1B1440" stroke-width="5" stroke-linecap="round"/><circle cx="330" cy="405" r="9" fill="#FDF4FF"/>""",
          """<linearGradient id="nogal" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#A4604A"/><stop offset="0.2" stop-color="#7A4034"/><stop offset="1" stop-color="#3F1F22"/></linearGradient>
    <linearGradient id="sala" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#15103A"/><stop offset="1" stop-color="#31246F"/></linearGradient>""",
          lambda x, y: not (84 < x < 428 and 80 < y < 424), 9)


def cuarentena():
    """La cápsula de contención, con algo con púas flotando adentro."""
    puas = "".join(f'<path d="M256 262 L{n(256 + 66 * math.cos(a))} {n(262 + 66 * math.sin(a))}" stroke="#F472B6" stroke-width="9" stroke-linecap="round"/><circle cx="{n(256 + 68 * math.cos(a))}" cy="{n(262 + 68 * math.sin(a))}" r="9" fill="#FDF4FF"/>'
                   for a in (math.pi * 2 * k / 9 + 0.2 for k in range(9)))
    icono("andromeda-cuarentena", f"""<ellipse cx="256" cy="436" rx="132" ry="16" fill="#05040F" opacity="0.6"/><path d="M152 132 V392 A104 22 0 0 0 360 392 V132 Z" fill="url(#vidrio)"/><circle cx="256" cy="262" r="112" fill="url(#rosa)" opacity="0.35"/>
  {puas}<circle cx="256" cy="262" r="42" fill="url(#bicho)"/><circle cx="242" cy="246" r="11" fill="#FFFFFF" opacity="0.75"/>
  <path d="M152 140 V392" stroke="#FDF4FF" stroke-width="4" opacity="0.5"/><path d="M360 140 V392" stroke="#22D3EE" stroke-width="4" opacity="0.5"/><path d="M178 170 Q172 270 178 356" fill="none" stroke="#FDF4FF" stroke-width="11" stroke-linecap="round" opacity="0.5"/><path d="M336 180 Q340 220 336 262" fill="none" stroke="#FDF4FF" stroke-width="6" stroke-linecap="round" opacity="0.3"/>
  <path d="M140 108 V140 A116 24 0 0 0 372 140 V108 Z" fill="url(#metal)"/><ellipse cx="256" cy="108" rx="116" ry="24" fill="url(#metalv)"/><ellipse cx="256" cy="108" rx="78" ry="14" fill="#19143A"/>
  <path d="M140 386 V418 A116 24 0 0 0 372 418 V386 A116 24 0 0 1 140 386 Z" fill="url(#metal)"/><path d="M140 386 A116 24 0 0 0 372 386" fill="none" stroke="#FFFFFF" stroke-width="3" opacity="0.6"/>""",
          """<linearGradient id="vidrio" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1B1645" stop-opacity="0.9"/><stop offset="0.5" stop-color="#43308F" stop-opacity="0.75"/><stop offset="1" stop-color="#123050" stop-opacity="0.9"/></linearGradient>
    <radialGradient id="bicho" cx="38%" cy="32%" r="80%"><stop offset="0" stop-color="#FFC2E2"/><stop offset="0.45" stop-color="#F472B6"/><stop offset="1" stop-color="#7C1D5C"/></radialGradient>""",
          lambda x, y: not (130 < x < 382 and 80 < y < 452), 12)


def estudio():
    """Un bulbo encendido: al prender el Modo Estudio, el equipo se calienta para grabar."""
    vidrio = "M176 356 V186 C176 134 212 112 240 104 C248 100 246 84 256 76 C266 84 264 100 272 104 C300 112 336 134 336 186 V356 Z"
    varillas = "".join(f'<rect x="{x}" y="196" width="7" height="140" fill="#0B0713" opacity="0.6"/><rect x="{x + 7}" y="196" width="2.5" height="140" fill="#FFD9A0" opacity="0.5"/>' for x in (212, 230, 275, 293))
    icono("andromeda-estudio", f"""<circle cx="256" cy="270" r="196" fill="url(#aura)"/><ellipse cx="256" cy="440" rx="116" ry="14" fill="#05040F" opacity="0.6"/>
  <path d="{vidrio}" fill="#150D24" opacity="0.82"/><path d="{vidrio}" fill="url(#brasa)"/>
  <rect x="204" y="190" width="104" height="152" rx="8" fill="url(#placa)"/>{varillas}<rect x="243" y="200" width="26" height="132" rx="11" fill="#FF8A2A"/><rect x="249" y="204" width="14" height="124" rx="7" fill="#FFF4D8"/>
  <ellipse cx="256" cy="188" rx="62" ry="11" fill="#E9E2F5"/><ellipse cx="256" cy="186" rx="50" ry="7" fill="#8A83B0"/><ellipse cx="256" cy="344" rx="62" ry="11" fill="#FFC27A"/><path d="M228 176 V150 M284 176 V150 M256 150 V128" stroke="#C9C4DC" stroke-width="6" stroke-linecap="round"/>
  <path d="M178 172 C182 134 214 114 240 106 C248 102 246 86 256 78 C266 86 264 102 272 106 C298 114 330 134 334 172 C300 152 212 152 178 172 Z" fill="url(#plata)"/>
  <path d="{vidrio}" fill="none" stroke="#FDF4FF" stroke-width="4" opacity="0.6"/><path d="M192 196 V340" stroke="#FFFFFF" stroke-width="13" stroke-linecap="round" opacity="0.42"/><path d="M323 200 V330" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" opacity="0.35"/>
  <rect x="164" y="350" width="184" height="28" rx="9" fill="url(#metal)"/><path d="M172 378 H340 L332 424 Q330 432 320 432 H192 Q182 432 180 424 Z" fill="url(#baquelita)"/><path d="M174 384 H338" stroke="#FFFFFF" stroke-width="3" opacity="0.3"/>""",
          """<radialGradient id="aura"><stop offset="0" stop-color="#FF9A3C" stop-opacity="0.75"/><stop offset="0.5" stop-color="#FF6A1F" stop-opacity="0.26"/><stop offset="1" stop-color="#FF4A10" stop-opacity="0"/></radialGradient>
    <radialGradient id="brasa" cx="50%" cy="58%" r="62%"><stop offset="0" stop-color="#FFA24A" stop-opacity="0.85"/><stop offset="0.6" stop-color="#FF7A1E" stop-opacity="0.35"/><stop offset="1" stop-color="#8B5CF6" stop-opacity="0.12"/></radialGradient>
    <linearGradient id="placa" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8A7480"/><stop offset="0.5" stop-color="#5A4448"/><stop offset="1" stop-color="#2A1C28"/></linearGradient>
    <linearGradient id="plata" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFFFFF"/><stop offset="0.45" stop-color="#A9A3C9"/><stop offset="1" stop-color="#4A4372"/></linearGradient>
    <linearGradient id="baquelita" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5A4C7C"/><stop offset="0.4" stop-color="#2E2450"/><stop offset="1" stop-color="#120D26"/></linearGradient>""",
          lambda x, y: math.hypot(x - 256, y - 270) > 150 and not (158 < x < 354 and y > 60), 7)


def suena():
    """El cable hace la pregunta: un signo de interrogación con luz adentro, y la clavija a punto de entrar."""
    signo = "M160 208 C160 132 206 92 260 92 C324 92 356 136 356 182 C356 244 262 238 262 300"
    aros = "".join(f'<rect x="236" y="{y}" width="52" height="3" fill="#14102E" opacity="0.5"/>' for y in range(318, 346, 7))
    icono("andromeda-suena", f"""<circle cx="262" cy="190" r="190" fill="url(#aura)"/>
  <path d="{signo}" fill="none" stroke="#05040F" stroke-width="54" stroke-linecap="round" opacity="0.55" transform="translate(5 9)"/>
  <path d="{signo}" fill="none" stroke="#0D0A1C" stroke-width="48" stroke-linecap="round"/><path d="{signo}" fill="none" stroke="#2F2752" stroke-width="40" stroke-linecap="round"/>
  <path d="{signo}" fill="none" stroke="#8F80D8" stroke-width="5" stroke-linecap="round" opacity="0.5" transform="translate(-9 -9)"/>
  <path d="{signo}" fill="none" stroke="url(#luz)" stroke-width="20" stroke-linecap="round"/><path d="{signo}" fill="none" stroke="#F6FFFF" stroke-width="7" stroke-linecap="round" opacity="0.88"/>
  <circle cx="204" cy="108" r="26" fill="url(#cian)"/><circle cx="350" cy="152" r="22" fill="url(#rosa)"/>
  <rect x="246" y="284" width="32" height="26" rx="6" fill="#1B1638"/><rect x="236" y="304" width="52" height="66" rx="8" fill="url(#metal)"/>{aros}<rect x="236" y="350" width="52" height="9" fill="#22D3EE" opacity="0.9"/>
  <rect x="254" y="370" width="16" height="30" fill="url(#oro)"/><rect x="254" y="386" width="16" height="4" fill="#1B1638"/><path d="M254 392 h16 l-3 9 3 6 c-1 9 -4 13 -8 16 c-4 -3 -7 -7 -8 -16 l3 -6 z" fill="url(#oro)"/>
  <ellipse cx="262" cy="452" rx="64" ry="22" fill="url(#cian)" opacity="0.7"/><ellipse cx="262" cy="452" rx="38" ry="13" fill="url(#metalv)"/><ellipse cx="262" cy="451" rx="20" ry="6.500" fill="#07060F"/>""",
          """<radialGradient id="aura"><stop offset="0" stop-color="#8B5CF6" stop-opacity="0.40"/><stop offset="1" stop-color="#8B5CF6" stop-opacity="0"/></radialGradient>
    <linearGradient id="luz" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#22D3EE"/><stop offset="0.5" stop-color="#7DD3FC"/><stop offset="1" stop-color="#C084FC"/></linearGradient>
    <linearGradient id="oro" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7A531A"/><stop offset="0.3" stop-color="#FFF0BF"/><stop offset="0.55" stop-color="#D4A548"/><stop offset="1" stop-color="#6B4714"/></linearGradient>""",
          libre=lambda x, y: math.hypot(x - 262, y - 180) > 128 and abs(x - 262) > 52, semilla=23)


def afinado():
    """Un diapasón de latón que vibra delante de la rueda de tonalidades."""
    cx, cy = 256, 318
    rayas = "".join(f'<path d="M{n(cx + 108 * math.sin(a))} {n(cy - 108 * math.cos(a))}L{n(cx + 158 * math.sin(a))} {n(cy - 158 * math.cos(a))}" stroke="#4A3B86" stroke-width="3" opacity="0.65"/>'
                    for a in (math.radians(15 + 30 * k) for k in range(12)))
    casillas = "".join(f'<path d="M{n(cx + 133 * math.sin(a - 0.2))} {n(cy - 133 * math.cos(a - 0.2))}A133 133 0 0 1 {n(cx + 133 * math.sin(a + 0.2))} {n(cy - 133 * math.cos(a + 0.2))}" fill="none" stroke="{t}" stroke-width="30" opacity="0.5"/>'
                       for a, t in ((math.radians(30 * k), ("#8B6CF0", "#6C7FE0", "#4C9BC8", "#2FA3AE", "#3FA0A8", "#6A8FB4", "#A57FA8", "#D06A94", "#E0608C", "#D868A0", "#B86CC0", "#9A6CDC")[k]) for k in range(12)))
    horquilla = "M206 96 V214 C206 252 226 268 256 268 C286 268 306 252 306 214 V96"
    ondas = "".join(f'<path d="M{x} {112 - q} C{x + s * (16 + q)} {132 - q / 2} {x + s * (16 + q)} {176 + q / 2} {x} {196 + q}" fill="none" stroke="{t}" stroke-width="9" stroke-linecap="round" opacity="{o}"/>'
                    for s, x0 in ((1, 336), (-1, 176)) for x, q, t, o in ((x0, 0, "#7DEBFA", 0.95), (x0 + s * 28, 14, "#A78BFA", 0.8), (x0 + s * 56, 28, "#F472B6", 0.55)))
    icono("andromeda-afinado", f"""<circle cx="{cx + 4}" cy="{cy + 9}" r="162" fill="#05040F" opacity="0.45"/><circle cx="{cx}" cy="{cy}" r="160" fill="url(#papel)"/>{casillas}{rayas}<circle cx="{cx}" cy="{cy}" r="158" fill="none" stroke="#FFFBEF" stroke-width="2.500" opacity="0.7"/>
  <circle cx="{cx + 2}" cy="{cy + 5}" r="109" fill="#05040F" opacity="0.4"/><circle cx="{cx}" cy="{cy}" r="107" fill="url(#violeta)"/><circle cx="{cx}" cy="{cy}" r="105" fill="none" stroke="#B9A2F6" stroke-width="2" opacity="0.6"/><circle cx="{cx}" cy="{cy}" r="66" fill="none" stroke="#E8C98A" stroke-width="2.500" opacity="0.55"/>
  {ondas}
  <path d="{horquilla}" fill="none" stroke="#05040F" stroke-width="42" stroke-linecap="round" opacity="0.5" transform="translate(6 10)"/><path d="M256 262 V408" stroke="#05040F" stroke-width="32" stroke-linecap="round" opacity="0.5" transform="translate(6 10)"/>
  <path d="M256 262 V408" stroke="#5A3C10" stroke-width="32" stroke-linecap="round"/><path d="M256 262 V408" stroke="#D4A548" stroke-width="25" stroke-linecap="round"/><path d="M250 276 V406" stroke="#FFF3CC" stroke-width="7" stroke-linecap="round" opacity="0.85"/><path d="M264 276 V406" stroke="#7A531A" stroke-width="6" stroke-linecap="round" opacity="0.6"/>
  <path d="{horquilla}" fill="none" stroke="#5A3C10" stroke-width="40" stroke-linecap="round"/><path d="{horquilla}" fill="none" stroke="#D4A548" stroke-width="33" stroke-linecap="round"/>
  <path d="{horquilla}" fill="none" stroke="#7A531A" stroke-width="7" stroke-linecap="round" opacity="0.6" transform="translate(9 5)"/><path d="{horquilla}" fill="none" stroke="#FFF3CC" stroke-width="9" stroke-linecap="round" opacity="0.9" transform="translate(-7 -4)"/>
  <circle cx="256" cy="418" r="24" fill="#5A3C10"/><circle cx="256" cy="418" r="21" fill="url(#bola)"/>""",
          """<linearGradient id="papel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFF8E6"/><stop offset="1" stop-color="#CDBF9E"/></linearGradient>
    <linearGradient id="violeta" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5A44A8"/><stop offset="1" stop-color="#281B56"/></linearGradient>
    <radialGradient id="bola" cx="38%" cy="32%" r="75%"><stop offset="0" stop-color="#FFF8DC"/><stop offset="0.4" stop-color="#D4A548"/><stop offset="1" stop-color="#5A3C10"/></radialGradient>""",
          libre=lambda x, y: math.hypot(x - 256, y - 318) > 172 and not (110 < x < 402 and 60 < y < 240), semilla=31)


if __name__ == "__main__":
    ecos()
    cabinas()
    cuarentena()
    estudio()
    suena()
    afinado()
