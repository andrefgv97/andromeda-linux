#!/usr/bin/env python3
"""Íconos de Agujero Negro, Ecos, Cabinas, Cuarentena, el Modo Estudio, ¿Por qué no suena?, el Sistema afinado,
el Modo Escenario, Actualizar ahora, Constelaciones, el ambiente y los Modos.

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


def icono(nombre, dentro, defs="", libre=lambda x, y: True, semilla=1, cuantas=46):
    (OUT / f"{nombre}.svg").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    {DEFS}
    {defs}
  </defs>
  <circle cx="256" cy="256" r="244" fill="url(#fondo)"/>
  <circle cx="256" cy="256" r="241" fill="none" stroke="url(#linea)" stroke-width="6" opacity="0.8"/>
  {estrellas(semilla, cuantas, libre)}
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


def escenario():
    """El telón se abre y dos haces caen sobre un micrófono de los de antes."""
    def cortina(lado):
        x = (lambda v: v) if lado < 0 else (lambda v: 512 - v)
        orilla = f"M{x(20)} 150 C{x(60)} 60 {x(130)} 40 {x(196)} 34 C{x(190)} 150 {x(168)} 270 {x(104)} 330 C{x(120)} 380 {x(128)} 420 {x(128)} 462 C{x(60)} 410 {x(16)} 330 {x(14)} 250 Z"
        pliegues = "".join(f'<path d="M{x(a)} {b} C{x(a - 6)} 170 {x(c_)} 260 {x(d)} 326" fill="none" stroke="{t}" stroke-width="{g}" opacity="{o}" stroke-linecap="round"/>'
                           for a, b, c_, d, t, g, o in ((168, 46, 150, 96, "#5E0B34", 9, 0.7), (150, 52, 130, 88, "#F0689C", 5, 0.55), (128, 62, 106, 78, "#5E0B34", 9, 0.7), (108, 74, 88, 70, "#F0689C", 5, 0.5), (84, 92, 66, 60, "#5E0B34", 8, 0.65), (62, 116, 48, 50, "#F0689C", 4, 0.42)))
        cordon = f'<path d="M{x(40)} 338 Q{x(76)} 350 {x(108)} 328" fill="none" stroke="#7A531A" stroke-width="15" stroke-linecap="round"/><path d="M{x(40)} 337 Q{x(76)} 348 {x(108)} 327" fill="none" stroke="url(#oro)" stroke-width="10" stroke-linecap="round"/>'
        return f'<path d="{orilla}" fill="url(#tela{"i" if lado < 0 else "d"})"/>{pliegues}{cordon}'
    ranuras = "".join(f'<path d="M{216 + q} {y} H{296 - q}" stroke="#1A1530" stroke-width="8" stroke-linecap="round"/><path d="M{216 + q} {y - 3} H{296 - q}" stroke="#FDF4FF" stroke-width="2" stroke-linecap="round" opacity="0.6"/>' for y, q in ((196, 12), (215, 4), (234, 2), (253, 2), (272, 6)))
    icono("andromeda-escenario", f"""<path d="M168 44 L196 40 L340 452 L196 470 Z" fill="url(#hazc)"/><path d="M344 44 L316 40 L172 452 L316 470 Z" fill="url(#hazr)"/>
  <ellipse cx="256" cy="442" rx="118" ry="26" fill="url(#cian)" opacity="0.55"/><ellipse cx="256" cy="442" rx="86" ry="18" fill="#C9B6FF" opacity="0.55"/>
  <rect x="249" y="318" width="14" height="112" fill="url(#metal)"/><path d="M206 436 Q256 408 306 436 L306 442 Q256 456 206 442 Z" fill="url(#metalv)"/>
  <path d="M196 176 C196 128 222 104 256 104 C290 104 316 128 316 176 V262 C316 298 292 322 256 322 C220 322 196 298 196 262 Z" fill="#0A0718" opacity="0.5" transform="translate(6 9)"/>
  <path d="M196 176 C196 128 222 104 256 104 C290 104 316 128 316 176 V262 C316 298 292 322 256 322 C220 322 196 298 196 262 Z" fill="url(#cromo)" stroke="#241D44" stroke-width="3"/>
  <path d="M212 178 C212 140 232 122 256 122 C280 122 300 140 300 178 V260 C300 288 280 304 256 304 C232 304 212 288 212 260 Z" fill="#3A3360"/>{ranuras}
  <path d="M246 118 H266 V308 H246 Z" fill="url(#metal)"/><rect x="228" y="162" width="56" height="20" rx="5" fill="url(#metalv)" stroke="#241D44" stroke-width="2"/>
  <path d="M208 150 C214 128 232 114 252 112" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity="0.8"/>
  {cortina(-1)}{cortina(1)}""",
          """<linearGradient id="hazc" x1="0" y1="0" x2="0.4" y2="1"><stop offset="0" stop-color="#A5F3FC" stop-opacity="0.95"/><stop offset="1" stop-color="#22D3EE" stop-opacity="0.12"/></linearGradient>
    <linearGradient id="hazr" x1="1" y1="0" x2="0.6" y2="1"><stop offset="0" stop-color="#E9D5FF" stop-opacity="0.95"/><stop offset="1" stop-color="#A855F7" stop-opacity="0.12"/></linearGradient>
    <linearGradient id="telai" x1="0" y1="0" x2="1" y2="0.3"><stop offset="0" stop-color="#6D0E3C"/><stop offset="0.55" stop-color="#C41E68"/><stop offset="1" stop-color="#8E1450"/></linearGradient>
    <linearGradient id="telad" x1="1" y1="0" x2="0" y2="0.3"><stop offset="0" stop-color="#560A2F"/><stop offset="0.55" stop-color="#A8195A"/><stop offset="1" stop-color="#7A1046"/></linearGradient>
    <linearGradient id="oro" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#D4A548"/><stop offset="0.45" stop-color="#FFF0BF"/><stop offset="1" stop-color="#B98A35"/></linearGradient>
    <linearGradient id="cromo" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#6A638E"/><stop offset="0.2" stop-color="#F4F0FF"/><stop offset="0.5" stop-color="#B3ACCD"/><stop offset="0.8" stop-color="#5D567F"/><stop offset="1" stop-color="#A9A3C9"/></linearGradient>""",
          libre=lambda x, y: 200 < x < 312 and y < 150 and math.hypot(x - 256, y - 176) > 80, semilla=47)


def actualizar():
    """El botón de esmalte de la barra, con la flecha que da la vuelta."""
    r, a0, a1 = 92, math.radians(24), math.radians(312)
    x0, y0, x1, y1 = 256 + r * math.cos(a0), 256 + r * math.sin(a0), 256 + r * math.cos(a1), 256 + r * math.sin(a1)
    tx, ty, nx, ny = -math.sin(a1), math.cos(a1), math.cos(a1), math.sin(a1)
    punta = f"M{n(x1 + 70 * tx)} {n(y1 + 70 * ty)} L{n(x1 + 56 * nx - 10 * tx)} {n(y1 + 56 * ny - 10 * ty)} L{n(x1 - 56 * nx - 10 * tx)} {n(y1 - 56 * ny - 10 * ty)} Z"
    vuelta = f"M{n(x0)} {n(y0)} A{r} {r} 0 1 1 {n(x1)} {n(y1)}"
    flecha = lambda t: f'<path d="{vuelta}" fill="none" stroke="{t}" stroke-width="38" stroke-linecap="round"/><path d="{punta}" fill="{t}" stroke="{t}" stroke-width="12" stroke-linejoin="round"/>'
    icono("andromeda-actualizar", f"""<circle cx="262" cy="268" r="200" fill="#05040F" opacity="0.5"/><circle cx="256" cy="256" r="200" fill="url(#oro)"/><circle cx="256" cy="256" r="197" fill="none" stroke="#FFF6DA" stroke-width="4" opacity="0.7"/>
  <circle cx="256" cy="256" r="168" fill="#120A24"/><circle cx="256" cy="256" r="158" fill="url(#esmalte)"/><ellipse cx="232" cy="164" rx="98" ry="42" fill="#FFFFFF" opacity="0.26"/><path d="M112 300 A158 158 0 0 0 400 300 A170 170 0 0 1 112 300 Z" fill="#7FF6F2" opacity="0.28"/>
  <g transform="translate(5 9)" opacity="0.6">{flecha("#032B33")}</g>{flecha("#F6FFFF")}""",
          """<linearGradient id="oro" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFF0C2"/><stop offset="0.3" stop-color="#DCA748"/><stop offset="0.62" stop-color="#8F611F"/><stop offset="1" stop-color="#C9943E"/></linearGradient>
    <radialGradient id="esmalte" cx="40%" cy="28%" r="90%"><stop offset="0" stop-color="#63E9EA"/><stop offset="0.45" stop-color="#1398A3"/><stop offset="1" stop-color="#06434E"/></radialGradient>""",
          libre=lambda x, y: math.hypot(x - 256, y - 256) > 214, semilla=61)


def agujero():
    """El disco del agujero, doblado por encima y por debajo de él; una oferta se le acerca."""
    azar = random.Random(5)

    def anillo(rx, ry, dentro_x, dentro_y, mitad=False):
        if mitad:                                # solo lo que pasa por enfrente
            return f"M{-rx} 0 A{rx} {ry} 0 0 0 {rx} 0 L{dentro_x} 0 A{dentro_x} {dentro_y} 0 0 1 {-dentro_x} 0 Z"
        return f"M{-rx} 0 A{rx} {ry} 0 1 0 {rx} 0 A{rx} {ry} 0 1 0 {-rx} 0 Z M{-dentro_x} 0 A{dentro_x} {dentro_y} 0 1 1 {dentro_x} 0 A{dentro_x} {dentro_y} 0 1 1 {-dentro_x} 0 Z"
    # Hebras de gas: óvalos finos, más claros del lado que viene hacia ti.
    hebras = lambda mitad: "".join(f'<path d="M{-rx} 0 A{rx} {n(rx * 0.185)} 0 0 0 {rx} 0{"" if mitad else f" A{rx} {n(rx * 0.185)} 0 0 0 {-rx} 0"}" fill="none" stroke="{azar.choice(["#FFF4F0", "#FFD9C9", "#7C2A86", "#4B1D73"])}" stroke-width="{azar.choice([1.6, 2.2, 3])}" opacity="{n(azar.uniform(0.35, 0.8))}"/>' for rx in range(122, 214, 11))
    arcos = "".join(f'<path d="M{-r} 6 A{r} {r} 0 0 1 {r} 6" fill="none" stroke="{azar.choice(["#FFF4F0", "#FFD9C9", "#7C2A86"])}" stroke-width="{azar.choice([1.6, 2.2])}" opacity="{n(azar.uniform(0.35, 0.8))}"/>' for r in range(108, 146, 7))
    picos = " ".join(f"{n(398 + r * math.cos(a))},{n(148 + r * math.sin(a))}" for r, a in ((46 if i % 2 == 0 else 34, math.pi * i / 12) for i in range(24)))
    icono("andromeda-agujero", f"""<ellipse cx="256" cy="262" rx="226" ry="150" fill="url(#halo)"/>
  <g transform="rotate(-9 256 262) translate(256 262)">
    <path d="{anillo(222, 42, 104, 17)}" fill="url(#gas)" fill-rule="evenodd"/>{hebras(False)}
    <path d="M-150 8 A150 150 0 0 1 150 8 L100 8 A100 100 0 0 0 -100 8 Z" fill="url(#gas)"/>{arcos}
    <path d="M-118 0 A118 118 0 0 0 118 0 L98 0 A98 98 0 0 1 -98 0 Z" fill="url(#gas)" opacity="0.85"/>
    <circle r="97" fill="#000000"/><circle r="97" fill="url(#hondo)"/><circle r="98" fill="none" stroke="#FFF1F7" stroke-width="4.5"/>
    <path d="{anillo(222, 42, 104, 15, True)}" fill="url(#gas)"/>{hebras(True)}
  </g>
  <g transform="rotate(12 398 148)"><polygon points="{picos}" fill="#C40F1C" transform="translate(4 7)" opacity="0.8"/><polygon points="{picos}" fill="url(#oferta)" stroke="#D3131B" stroke-width="6" stroke-linejoin="round"/>
    <path d="M385 162 L411 134" stroke="#C40F1C" stroke-width="7" stroke-linecap="round"/><circle cx="386" cy="138" r="7.500" fill="none" stroke="#C40F1C" stroke-width="6"/><circle cx="410" cy="158" r="7.500" fill="none" stroke="#C40F1C" stroke-width="6"/></g>""",
          """<linearGradient id="gas" x1="0" y1="0" x2="1" y2="0.15"><stop offset="0" stop-color="#FFB59A"/><stop offset="0.22" stop-color="#FFF6F2"/><stop offset="0.42" stop-color="#FFC4B0"/><stop offset="0.66" stop-color="#F0569A"/><stop offset="1" stop-color="#7A2BC4"/></linearGradient>
    <radialGradient id="halo"><stop offset="0" stop-color="#F472B6" stop-opacity="0.75"/><stop offset="0.6" stop-color="#8B5CF6" stop-opacity="0.32"/><stop offset="1" stop-color="#8B5CF6" stop-opacity="0"/></radialGradient>
    <radialGradient id="hondo" cx="50%" cy="92%" r="70%"><stop offset="0" stop-color="#7A2A6A" stop-opacity="0.55"/><stop offset="1" stop-color="#000000" stop-opacity="0"/></radialGradient>
    <radialGradient id="oferta" cx="42%" cy="34%" r="80%"><stop offset="0" stop-color="#FFF27A"/><stop offset="0.55" stop-color="#FFD21C"/><stop offset="1" stop-color="#F7A400"/></radialGradient>""",
          libre=lambda x, y: math.hypot((x - 256) / 232, (y - 262) / 160) > 1 and math.hypot(x - 398, y - 148) > 62, semilla=140)


def constelaciones():
    """El ocular de latón del telescopio y, por la lente, una canción encendida."""
    puntos = ((164, 232, 1.25), (236, 196, 0.8), (300, 262, 1.0), (366, 214, 1.15), (256, 344, 0.9))
    lineas = "".join(f'<path d="M{puntos[a][0]} {puntos[a][1]} L{puntos[b][0]} {puntos[b][1]}" stroke="{c}" stroke-width="{g}" stroke-linecap="round" opacity="{o}"/>'
                     for c, g, o in (("#22D3EE", 15, 0.28), ("#E8FCFF", 5, 0.95)) for a, b in ((0, 1), (1, 2), (2, 3), (2, 4)))

    def estrella(x, y, t):
        rayo = lambda l, a: f"M{n(x)} {n(y - l * t)} L{n(x + a * t)} {n(y - a * t)} L{n(x + l * t)} {n(y)} L{n(x + a * t)} {n(y + a * t)} L{n(x)} {n(y + l * t)} L{n(x - a * t)} {n(y + a * t)} L{n(x - l * t)} {n(y)} L{n(x - a * t)} {n(y - a * t)} Z"  # noqa: E731
        return f'<circle cx="{x}" cy="{y}" r="{n(44 * t)}" fill="url(#cian)" opacity="0.8"/><path d="{rayo(40, 6)}" fill="#FFFFFF"/>'
    moleta = "".join(f'<path d="M{n(256 + 204 * math.cos(a))} {n(256 + 204 * math.sin(a))} L{n(256 + 226 * math.cos(a))} {n(256 + 226 * math.sin(a))}" stroke="#5A3A10" stroke-width="5" opacity="0.6"/>' for a in (math.pi * 2 * k / 64 for k in range(64)))
    icono("andromeda-constelaciones", f"""<circle cx="262" cy="268" r="222" fill="#05040F" opacity="0.45"/>
  <circle cx="256" cy="256" r="228" fill="url(#laton)"/>{moleta}<circle cx="256" cy="256" r="228" fill="none" stroke="#FFF0BF" stroke-width="3" opacity="0.55"/>
  <circle cx="256" cy="256" r="200" fill="url(#banda)"/><circle cx="256" cy="256" r="200" fill="none" stroke="#5A3A10" stroke-width="3" opacity="0.7"/><circle cx="256" cy="256" r="172" fill="#3A2208"/><circle cx="256" cy="256" r="168" fill="none" stroke="#F7E2A0" stroke-width="5"/>
  <circle cx="256" cy="256" r="164" fill="url(#cieloo)"/><circle cx="336" cy="182" r="120" fill="url(#bruma)"/><circle cx="190" cy="330" r="100" fill="url(#bruma)" opacity="0.6"/>
  {"".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#FDF4FF" opacity="{o}"/>' for x, y, r, o in ((206, 142, 2.6, 0.9), (150, 300, 2, 0.8), (330, 340, 2.6, 0.9), (398, 290, 2, 0.7), (282, 128, 2, 0.7), (196, 392, 2, 0.7), (350, 138, 2.2, 0.9), (118, 216, 1.8, 0.7)))}
  {lineas}{"".join(estrella(*q) for q in puntos)}
  <path d="M124 214 A140 140 0 0 1 214 122" fill="none" stroke="#FFFFFF" stroke-width="13" stroke-linecap="round" opacity="0.42"/><path d="M396 318 A152 152 0 0 1 352 374" fill="none" stroke="#FFFFFF" stroke-width="6" stroke-linecap="round" opacity="0.28"/>""",
          """<linearGradient id="laton" x1="0.1" y1="0" x2="0.9" y2="1"><stop offset="0" stop-color="#FFF0BF"/><stop offset="0.3" stop-color="#D4A548"/><stop offset="0.62" stop-color="#8A6426"/><stop offset="0.85" stop-color="#D9B266"/><stop offset="1" stop-color="#6B4714"/></linearGradient>
    <linearGradient id="banda" x1="0.9" y1="0" x2="0.1" y2="1"><stop offset="0" stop-color="#C08F3A"/><stop offset="0.35" stop-color="#F7E2A0"/><stop offset="0.6" stop-color="#B8893F"/><stop offset="1" stop-color="#7A531A"/></linearGradient>
    <radialGradient id="cieloo" cx="50%" cy="45%" r="62%"><stop offset="0" stop-color="#2B2A78"/><stop offset="0.6" stop-color="#121545"/><stop offset="1" stop-color="#04061A"/></radialGradient>
    <radialGradient id="bruma"><stop offset="0" stop-color="#8B5CF6" stop-opacity="0.75"/><stop offset="0.6" stop-color="#4C6FE0" stop-opacity="0.25"/><stop offset="1" stop-color="#4C6FE0" stop-opacity="0"/></radialGradient>""",
          cuantas=0)


def ambiente():
    """Medio nautilo con la luz entrando por la boca: las mismas curvas que el de la vitrina (assets/ambiente/modelos)."""
    crece, boca, sala, paso, camaras = math.log(3) / math.tau, math.radians(28), math.radians(122), math.radians(36), 13
    # Al centro lo que se ve, no el origen de la espiral.
    ex, ey, grande = 212, 212, 230

    def ro(a):
        return grande * math.exp(crece * (a - boca))

    def punto(r, a):
        return f"{n(ex + r * math.cos(a))} {n(ey - r * math.sin(a))}"

    def adentro(a):
        return ro(a - math.tau)

    def tabique(a, pasos=9):
        """De la pared de adentro a la de afuera, hundido hacia el fondo."""
        fila = []
        for i in range(pasos):
            u = 2 * i / (pasos - 1) - 1
            b = a - 0.60 * paso * (1 - u * u) + 0.12 * paso * u
            medio, h = (ro(b) + adentro(b)) / 2, (ro(b) - adentro(b)) / 2
            fila.append((medio + u * h, b))
        return fila

    def pared(f, a, b, pasos=8):
        return [(f(a + (b - a) * i / pasos), a + (b - a) * i / pasos) for i in range(pasos + 1)]

    def contorno(puntos, cierra=True):
        return "M" + " L".join(punto(*q) for q in puntos) + (" Z" if cierra else "")
    celdas = []
    for k in range(camaras):
        frente, fondo = tabique(boca - sala - k * paso), tabique(boca - sala - (k + 1) * paso)
        orilla = frente + pared(ro, frente[-1][1], fondo[-1][1]) + fondo[::-1] + pared(adentro, fondo[0][1], frente[0][1])
        prendida = k < 8
        celdas.append(f'<path d="{contorno(orilla)}" fill="url(#{"luz" if prendida else "sombra"})" opacity="{n(1 - k * 0.028) if prendida else 1}"/>')
    vivo = tabique(boca - sala)
    cuarto = vivo + pared(ro, vivo[-1][1], boca, 24) + pared(adentro, boca, vivo[0][1], 24)
    fuera = contorno(pared(ro, boca - math.tau, boca, 90) + pared(adentro, boca, boca - 0.01, 1))
    tabiques = "".join(f'<path d="{contorno(tabique(boca - sala - k * paso), False)}" fill="none" stroke="#FFF9EE" stroke-width="{n(max(2.2, 7.5 - k * 0.42))}" stroke-linecap="round" stroke-linejoin="round"/>' for k in range(camaras + 1))
    espiral = contorno(pared(ro, boca - sala - camaras * paso - 0.3, boca, 170), False)
    garras = [(ex + ro(a) * math.cos(a), ey - ro(a) * math.sin(a)) for a in (math.radians(-107), math.radians(-66))]
    brazos = "".join(f'<path d="M236 402 Q{n((x + 236) / 2 + (x - 236) * 0.36)} 402 {n(x)} {n(y)}" fill="none" stroke="{t}" stroke-width="{g}" stroke-linecap="round"/>'
                     for t, g in (("#5A3C10", 15), ("#D4A548", 10), ("#FFF3CC", 3)) for x, y in garras)
    icono("andromeda-ambiente", f"""<circle cx="{ex + 40}" cy="{ey + 24}" r="222" fill="url(#aura)"/>
  <ellipse cx="240" cy="440" rx="112" ry="17" fill="#05040F" opacity="0.6"/>
  <path d="M138 412 V424 A98 21 0 0 0 334 424 V412 Z" fill="url(#pie)"/><ellipse cx="236" cy="412" rx="98" ry="21" fill="url(#tapa)"/><ellipse cx="236" cy="411" rx="80" ry="16" fill="none" stroke="#E8BE6A" stroke-width="3"/>
  <path d="M224 398 h24 v12 a12 4 0 0 1 -24 0 Z" fill="url(#oro)"/>
  <path d="{fuera}" fill="#05040F" opacity="0.45" transform="translate(7 11)"/>{brazos}
  <path d="{fuera}" fill="#6A5F78"/><path d="{contorno(cuarto)}" fill="url(#nacar)"/><path d="{contorno(cuarto)}" fill="url(#brilla)"/>{"".join(celdas)}{tabiques}
  <path d="{espiral}" fill="none" stroke="#C9805A" stroke-width="15" stroke-linejoin="round" opacity="0.9"/><path d="{espiral}" fill="none" stroke="#FFFBF2" stroke-width="10" stroke-linejoin="round"/>
  <path d="M{punto(ro(boca), boca)} L{punto(adentro(boca), boca)}" fill="none" stroke="#FFFBF2" stroke-width="6" stroke-linecap="round"/><circle cx="{ex}" cy="{ey}" r="9" fill="#FFFBF2"/>
  {"".join(f'<circle cx="{n(x)}" cy="{n(y)}" r="13" fill="url(#perla)"/>' for x, y in garras)}""",
          f"""<radialGradient id="aura"><stop offset="0" stop-color="#FFC46A" stop-opacity="0.78"/><stop offset="0.55" stop-color="#F472B6" stop-opacity="0.26"/><stop offset="1" stop-color="#8B5CF6" stop-opacity="0"/></radialGradient>
    <radialGradient id="luz" gradientUnits="userSpaceOnUse" cx="{ex}" cy="{ey}" r="{grande}"><stop offset="0" stop-color="#F59A3A"/><stop offset="0.4" stop-color="#FFC25E"/><stop offset="0.72" stop-color="#FFE9A8"/><stop offset="1" stop-color="#F7A54A"/></radialGradient>
    <radialGradient id="sombra" gradientUnits="userSpaceOnUse" cx="{ex}" cy="{ey}" r="86"><stop offset="0" stop-color="#4E4562"/><stop offset="1" stop-color="#83789A"/></radialGradient>
    <linearGradient id="nacar" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E4DDF0"/><stop offset="0.45" stop-color="#FFF6EE"/><stop offset="1" stop-color="#E9C8BE"/></linearGradient>
    <radialGradient id="brilla" gradientUnits="userSpaceOnUse" cx="{ex - 30}" cy="{ey + 118}" r="200"><stop offset="0" stop-color="#FFCB73" stop-opacity="0.95"/><stop offset="1" stop-color="#FFCB73" stop-opacity="0"/></radialGradient>
    <linearGradient id="pie" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3A1D13"/><stop offset="0.35" stop-color="#94512F"/><stop offset="1" stop-color="#2E150E"/></linearGradient>
    <linearGradient id="tapa" x1="0" y1="0" x2="1" y2="0.4"><stop offset="0" stop-color="#C27A4B"/><stop offset="0.5" stop-color="#8A4A2C"/><stop offset="1" stop-color="#5A2D1C"/></linearGradient>
    <linearGradient id="oro" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7A531A"/><stop offset="0.35" stop-color="#FFF0BF"/><stop offset="0.6" stop-color="#D4A548"/><stop offset="1" stop-color="#6B4714"/></linearGradient>
    <radialGradient id="perla" cx="36%" cy="30%" r="80%"><stop offset="0" stop-color="#FFF8DC"/><stop offset="0.45" stop-color="#D4A548"/><stop offset="1" stop-color="#5A3C10"/></radialGradient>""",
          libre=lambda x, y: math.hypot(x - 250, y - 236) > 190 and not (120 < x < 352 and y > 380), semilla=83)


def modos():
    """La perilla de un coche con sus cinco lugares, cada uno con su luz."""
    cx, cy, R = 256, 284, 118
    luces = (("#F4EDDA", "normal"), ("#7CEBA2", "eco"), ("#B79DFF", "ia"), ("#FF6D4D", "juegos"), ("#FFB957", "estudio"))
    focos = defs = ""
    for i, (color, quien) in enumerate(luces):
        g = math.radians(-80 + 40 * i)
        x, y = cx + 166 * math.sin(g), cy - 166 * math.cos(g)
        defs += f'<radialGradient id="{quien}"><stop offset="0" stop-color="#FFFFFF"/><stop offset="0.3" stop-color="{color}"/><stop offset="0.42" stop-color="{color}" stop-opacity="0.5"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>'
        focos += f'<circle cx="{n(x)}" cy="{n(y)}" r="50" fill="url(#{quien})"/><circle cx="{n(x)}" cy="{n(y)}" r="17" fill="{color}"/><circle cx="{n(x - 4)}" cy="{n(y - 5)}" r="6" fill="#FFFFFF" opacity="0.8"/>'
    dientes = ""
    for i in range(36):
        g = math.radians(10 * i)
        # La luz viene de arriba a la izquierda: de ese lado los dientes brillan.
        claro = 0.5 + 0.5 * math.cos(g + math.radians(28))
        dientes += f'<path d="M{n(cx + 98 * math.sin(g))} {n(cy - 98 * math.cos(g))} L{n(cx + (R - 5) * math.sin(g))} {n(cy - (R - 5) * math.cos(g))}" stroke="#EDE8FF" stroke-width="9" stroke-linecap="round" opacity="{n(0.18 + 0.66 * claro)}"/>'
    icono("andromeda-modos", f"""<ellipse cx="{cx}" cy="{cy + 112}" rx="124" ry="26" fill="#04030C" opacity="0.65"/>{focos}
  <circle cx="{cx}" cy="{cy}" r="{R}" fill="#1A1533"/>{dientes}<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="#04030C" stroke-width="3" opacity="0.7"/>
  <circle cx="{cx}" cy="{cy}" r="93" fill="url(#metalv)"/><circle cx="{cx}" cy="{cy}" r="85" fill="url(#cara)"/>
  <path d="M{cx} {cy} L{cx - 62} {cy - 57} A84 84 0 0 1 {cx - 18} {cy - 82} Z" fill="#FFFFFF" opacity="0.42"/><path d="M{cx} {cy} L{cx + 62} {cy + 57} A84 84 0 0 1 {cx + 18} {cy + 82} Z" fill="#FFFFFF" opacity="0.32"/>
  <path d="M{cx} {cy} L{cx + 66} {cy - 52} A84 84 0 0 1 {cx + 82} {cy - 20} Z" fill="#1B1440" opacity="0.20"/><path d="M{cx} {cy} L{cx - 66} {cy + 52} A84 84 0 0 1 {cx - 82} {cy + 20} Z" fill="#1B1440" opacity="0.24"/>
  <circle cx="{cx}" cy="{cy}" r="84" fill="none" stroke="#FFFFFF" stroke-width="2" opacity="0.5"/>
  <rect x="{cx - 14}" y="{cy - 78}" width="28" height="66" rx="14" fill="#130E26"/><rect x="{cx - 9}" y="{cy - 73}" width="18" height="56" rx="9" fill="url(#raya)"/>""",
          defs + """<linearGradient id="cara" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#D6D2E6"/><stop offset="0.5" stop-color="#9791B4"/><stop offset="1" stop-color="#6F688F"/></linearGradient>
    <linearGradient id="raya" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF8A63"/><stop offset="1" stop-color="#E0341F"/></linearGradient>""",
          libre=lambda x, y: math.hypot(x - cx, y - cy) > 205, semilla=29)


if __name__ == "__main__":
    ecos()
    cabinas()
    cuarentena()
    estudio()
    suena()
    afinado()
    escenario()
    actualizar()
    agujero()
    constelaciones()
    ambiente()
    modos()
