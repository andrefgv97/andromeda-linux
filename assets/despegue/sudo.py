# SPDX-FileCopyrightText: 2026 Andromeda Phantom
# SPDX-License-Identifier: CC-BY-NC-4.0
# Sudo es la mascota de Andromeda Linux: su dibujo no es Apache-2.0 (ver MASCOTA.md).

"""Sudo, el pingüino espacial de Andromeda, en SVG (sin fotos ni dibujos ajenos).

Un pingüino azul pequeño, índigo con estrellas, patas rosas de tres dedos con
membrana, pico pizarra y ojos cian con anillo claro. Se viste según el contexto:
piloto (despegue y novedades), superusuario (permisos y privacidad) y DJ (música y
celebraciones). Cada variante usa un prefijo propio en sus id, por si van juntas en
una página. generar.sh los pasa a PNG con rsvg-convert.

    python3 sudo.py <carpeta>      escribe piloto.svg, piloto-saluda.svg,
                                   superusuario.svg, dj.svg y base.svg
    python3 sudo.py --sin-sombra --sin-fuego <carpeta>
                                   igual, sin la sombra del suelo ni las llamas de
                                   la mochila: Despegue las dibuja aparte, para que
                                   la sombra se quede abajo cuando Sudo flota y las
                                   llamas titilen
"""

import sys
from pathlib import Path

CUERPO = ("M130 56C170 56 188 86 188 120C188 142 196 162 199 190C204 238 182 276 130 279"
          "C78 276 56 238 61 190C64 162 72 142 72 120C72 86 90 56 130 56Z")
PANZA = ("M130 126C150 126 166 138 172 160C180 190 182 222 172 248C164 266 148 274 130 275"
         "C112 274 96 266 88 248C78 222 80 190 88 160C94 138 110 126 130 126Z")
ALETA = "M78 144C60 158 46 190 42 222C41 233 50 236 56 227C67 208 79 186 89 166C92 155 86 144 78 144Z"
PATA = ("M93 270C98 266 110 266 115 270L121 284Q123 290 118 290Q112 284 108 291Q104 296 100 291"
        "Q96 284 90 290Q85 290 87 284Z")
PICO = "M119 114C124 109 136 109 141 114C138 123 134 131 130 136C126 131 122 123 119 114Z"


def defs(p):
    return f"""
<defs>
<linearGradient id="{p}Lomo" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#4334A6"/><stop offset=".5" stop-color="#241C66"/><stop offset="1" stop-color="#100C30"/></linearGradient>
<radialGradient id="{p}Panza" cx=".42" cy=".3" r=".8"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".55" stop-color="#F1EEFF"/><stop offset="1" stop-color="#BDB3EC"/></radialGradient>
<radialGradient id="{p}Brillo" cx=".3" cy=".18" r=".6"><stop offset="0" stop-color="#FFFFFF" stop-opacity=".3"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>
<radialGradient id="{p}Sombra" cx=".7" cy=".85" r=".7"><stop offset="0" stop-color="#05030F" stop-opacity=".5"/><stop offset="1" stop-color="#05030F" stop-opacity="0"/></radialGradient>
<linearGradient id="{p}Borde" x1="0" y1="0" x2="1" y2="0"><stop offset=".72" stop-color="#22D3EE" stop-opacity="0"/><stop offset="1" stop-color="#5EEAF7" stop-opacity=".55"/></linearGradient>
<linearGradient id="{p}Pico" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5A5F86"/><stop offset="1" stop-color="#1B1D30"/></linearGradient>
<linearGradient id="{p}Pata" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FBCFE8"/><stop offset=".6" stop-color="#F472B6"/><stop offset="1" stop-color="#DB2777"/></linearGradient>
<linearGradient id="{p}Aleta" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3A2E96"/><stop offset="1" stop-color="#140F3D"/></linearGradient>
<radialGradient id="{p}Iris" cx=".38" cy=".32" r=".75"><stop offset="0" stop-color="#CFFAFE"/><stop offset=".45" stop-color="#22D3EE"/><stop offset="1" stop-color="#5B21B6"/></radialGradient>
<filter id="{p}Grano" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="1.3" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .2 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>
<filter id="{p}Pluma" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".7 .22" numOctaves="2" seed="9"/><feColorMatrix values="0 0 0 0 .36  0 0 0 0 .3  0 0 0 0 .66  0 0 0 .55 -.2"/><feComposite in2="SourceGraphic" operator="in"/></filter>
<filter id="{p}Difuso" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4"/></filter>
<filter id="{p}Suave" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.6"/></filter>
</defs>"""


def estrellas(p):
    puntos = [(96, 72, 1.3), (161, 68, 1.6), (178, 142, 1.1), (69, 172, 1.4), (191, 203, 1.0), (67, 214, 1.3), (183, 98, 1.0), (80, 100, 0.9)]
    s = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#FFFFFF" opacity=".85"/>' for x, y, r in puntos)
    s += '<path d="M146 62l1.1 3.1 3.1 1.1-3.1 1.1-1.1 3.1-1.1-3.1-3.1-1.1 3.1-1.1z" fill="#A5F3FC"/>'
    return s


def ojo(p, cx, cy, parpado=False):
    s = (f'<circle cx="{cx}" cy="{cy}" r="14.5" fill="#E9E4FF" opacity=".95"/>'
         f'<circle cx="{cx}" cy="{cy}" r="11" fill="url(#{p}Iris)"/>'
         f'<circle cx="{cx + 0.5}" cy="{cy + 0.8}" r="6.2" fill="#0B0B1E"/>'
         f'<circle cx="{cx - 3.4}" cy="{cy - 3.6}" r="3.3" fill="#FFFFFF"/>'
         f'<circle cx="{cx + 3.6}" cy="{cy + 3.4}" r="1.4" fill="#FFFFFF" opacity=".85"/>')
    if parpado:
        # Mirada decidida: el párpado baja hacia el pico (inclinado), no parejo.
        hacia = 1 if cx < 130 else -1      # el lado del pico
        alto_pico = cy - 5                 # junto al pico, más bajo
        alto_fuera = cy - 13               # hacia afuera, más alto
        x_in, x_out = cx + 15 * hacia, cx - 15 * hacia
        s += (f'<path d="M{x_out} {alto_fuera}Q{cx} {cy - 15} {x_in} {alto_pico}L{x_in} {cy - 19}L{x_out} {cy - 19}Z" '
              f'fill="#241C66"/><path d="M{x_out} {alto_fuera}Q{cx} {cy - 15} {x_in} {alto_pico}" fill="none" '
              f'stroke="#100C30" stroke-width="1.8" stroke-linecap="round"/>')
    return s


def pinguino(p, aleta_izq="", aleta_der="", ojos_decididos=False, extra_frente="", extra_cara=""):
    """El cuerpo: cola y patas detrás, cuerpo con plumaje, panza, cara y aletas encima."""
    return f"""
<path d="M118 268L130 297L142 268Z" fill="#150F42"/>
<path d="{PATA}" fill="url(#{p}Pata)"/>
<path d="{PATA}" fill="url(#{p}Pata)" transform="translate(52 0)"/>
<g fill="#6B1238" opacity=".75">
<ellipse cx="88.5" cy="290.5" rx="1.6" ry="1.1"/><ellipse cx="104" cy="294.6" rx="1.6" ry="1.1"/><ellipse cx="119.5" cy="290.5" rx="1.6" ry="1.1"/>
<ellipse cx="140.5" cy="290.5" rx="1.6" ry="1.1"/><ellipse cx="156" cy="294.6" rx="1.6" ry="1.1"/><ellipse cx="171.5" cy="290.5" rx="1.6" ry="1.1"/>
</g>
<g fill="none" stroke="#BE185D" stroke-width="1" stroke-linecap="round" opacity=".55">
<path d="M104 276V289M98 278L92 286M110 278L117 286"/><path d="M156 276V289M150 278L144 286M162 278L169 286"/>
</g>
<path d="{CUERPO}" fill="url(#{p}Lomo)"/>
<path d="{CUERPO}" fill="#FFFFFF" filter="url(#{p}Grano)"/>
{estrellas(p)}
<path d="{PANZA}" fill="url(#{p}Panza)"/>
<path d="{PANZA}" fill="#FFFFFF" filter="url(#{p}Pluma)"/>
<path d="{CUERPO}" fill="url(#{p}Brillo)"/>
<path d="{CUERPO}" fill="url(#{p}Sombra)"/>
<path d="{CUERPO}" fill="url(#{p}Borde)"/>
<ellipse cx="96" cy="124" rx="9" ry="5" fill="#F472B6" opacity=".45" filter="url(#{p}Suave)"/>
<ellipse cx="164" cy="124" rx="9" ry="5" fill="#F472B6" opacity=".45" filter="url(#{p}Suave)"/>
{ojo(p, 110, 102, ojos_decididos)}{ojo(p, 150, 102, ojos_decididos)}
<path d="{PICO}" fill="url(#{p}Pico)"/>
<path d="M124 114C127 111.5 133 111.5 136 114" fill="none" stroke="#C7D2FE" stroke-width="1.5" stroke-linecap="round" opacity=".75"/>
<path d="M127 128C129 131 131 131 133 128" fill="none" stroke="#0B0B1E" stroke-width="1.2" stroke-linecap="round" opacity=".6"/>
{extra_cara}
<g>{aleta(p, aleta_izq)}</g>
<g transform="translate(260 0) scale(-1 1)">{aleta(p, aleta_der)}</g>
{extra_frente}
"""


def aleta(p, transformacion):
    return (f'<g transform="{transformacion}"><path d="{ALETA}" fill="url(#{p}Aleta)"/>'
            f'<path d="{ALETA}" fill="#FFFFFF" filter="url(#{p}Grano)" opacity=".7"/>'
            f'<path d="M86 160C76 182 64 206 54 226" fill="none" stroke="#A8A0F0" stroke-width="2.2" '
            f'stroke-linecap="round" opacity=".55"/></g>')


SOMBRA = True
FUEGO = True


def sombra_suelo(p, cy=300, rx=66):
    if not SOMBRA:
        return ""
    return f'<ellipse cx="130" cy="{cy}" rx="{rx}" ry="9" fill="#000000" opacity=".55" filter="url(#{p}Difuso)"/>'


def piloto(aleta_der="rotate(30 78 146)", fuego=True, p="a"):
    cohete = f"""
<g>
<rect x="40" y="150" width="30" height="84" rx="13" fill="url(#{p}Metal)"/>
<rect x="190" y="150" width="30" height="84" rx="13" fill="url(#{p}Metal)"/>
<rect x="40" y="150" width="30" height="84" rx="13" fill="#FFFFFF" filter="url(#{p}Grano)" opacity=".6"/>
<rect x="190" y="150" width="30" height="84" rx="13" fill="#FFFFFF" filter="url(#{p}Grano)" opacity=".6"/>
<path d="M44 170h22M194 170h22M44 206h22M194 206h22" stroke="#2E2770" stroke-width="2" opacity=".6"/>
<path d="M46 234h18l-3 10h-12zM196 234h18l-3 10h-12z" fill="#2E2770"/>
{{llamas}}
</g>"""
    llamas = (f'<g class="llama"><path d="M49 244C49 262 55 276 55 284C55 276 61 262 61 244Z" fill="url(#{p}Fuego)"/></g>'
              f'<g class="llama llama-b"><path d="M199 244C199 262 205 276 205 284C205 276 211 262 211 244Z" fill="url(#{p}Fuego)"/></g>') if fuego and FUEGO else ""
    cohete = cohete.replace("{llamas}", llamas)
    casco = f"""
<circle cx="130" cy="106" r="71" fill="url(#{p}Vidrio)"/>
<circle cx="130" cy="106" r="71" fill="none" stroke="#E8E6FF" stroke-opacity=".75" stroke-width="2"/>
<path d="M82 74A60 60 0 0 1 118 43" fill="none" stroke="#FFFFFF" stroke-opacity=".85" stroke-width="6" stroke-linecap="round"/>
<path d="M176 128A50 50 0 0 1 164 150" fill="none" stroke="#FFFFFF" stroke-opacity=".45" stroke-width="3" stroke-linecap="round"/>
<circle cx="96" cy="56" r="3" fill="#FFFFFF" opacity=".9"/>"""
    collar = f"""
<ellipse cx="130" cy="172" rx="61" ry="13" fill="url(#{p}Metal)"/>
<ellipse cx="130" cy="172" rx="61" ry="13" fill="none" stroke="#1B1650" stroke-width="1.6"/>
<ellipse cx="130" cy="169" rx="55" ry="7" fill="none" stroke="#FFFFFF" stroke-opacity=".55" stroke-width="1.4"/>
<g fill="#2E2770"><circle cx="82" cy="174" r="1.8"/><circle cx="104" cy="181" r="1.8"/><circle cx="156" cy="181" r="1.8"/><circle cx="178" cy="174" r="1.8"/></g>
<path d="M114 183C116 200 126 208 142 212" fill="none" stroke="#22D3EE" stroke-width="2.4" stroke-linecap="round"/>
<circle cx="150" cy="214" r="10" fill="url(#{p}Oro)" stroke="#92400E" stroke-width="1.2"/>
<path d="M146.5 209.5l-1.6 9M152.3 209.5l-1.6 9M144.6 212.3h9.2M144 216.2h9.2" stroke="#78350F" stroke-width="1.5" stroke-linecap="round"/>
<path d="M150 224v24M150 238h6M150 244h4" stroke="url(#{p}Oro)" stroke-width="4" stroke-linecap="round"/>"""
    extra_defs = f"""
<defs>
<linearGradient id="{p}Metal" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8A82D0"/><stop offset=".35" stop-color="#F4F2FF"/><stop offset=".7" stop-color="#B7AFEB"/><stop offset="1" stop-color="#5A51A8"/></linearGradient>
<radialGradient id="{p}Vidrio" cx=".5" cy=".5" r=".5"><stop offset=".72" stop-color="#A5F3FC" stop-opacity=".05"/><stop offset="1" stop-color="#A5F3FC" stop-opacity=".28"/></radialGradient>
<linearGradient id="{p}Fuego" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF7E8"/><stop offset=".35" stop-color="#67E8F9"/><stop offset=".75" stop-color="#8B5CF6"/><stop offset="1" stop-color="#8B5CF6" stop-opacity="0"/></linearGradient>
<linearGradient id="{p}Oro" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FEF3C7"/><stop offset=".5" stop-color="#FBBF24"/><stop offset="1" stop-color="#B45309"/></linearGradient>
</defs>"""
    cuerpo = pinguino(p, aleta_izq="rotate(38 78 146)", aleta_der=aleta_der,
                      extra_frente=collar + casco)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 320" width="260" height="320" role="img" aria-label="Sudo piloto: pingüino con casco de burbuja, mochila cohete y la llave de root">
{defs(p)}{extra_defs}
{sombra_suelo(p, 308, 56)}
<g class="flota">{cohete}{cuerpo}</g>
</svg>"""


def piloto_saluda():
    """El piloto saluda: la aleta derecha bien arriba; la mochila apagada."""
    return piloto(aleta_der="rotate(128 78 146)", fuego=False, p="s")


def base():
    p = "z"
    cuerpo = pinguino(p, aleta_izq="rotate(20 78 146)", aleta_der="rotate(20 78 146)")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 320" width="260" height="320" role="img" aria-label="Sudo, el pingüino espacial">
{defs(p)}
{sombra_suelo(p, 302, 60)}
{cuerpo}
</svg>"""


def superusuario():
    p = "b"
    capa = f"""
<path d="M82 136C62 186 42 246 30 306C80 300 180 300 232 306C220 246 200 186 178 136Z" fill="url(#{p}Capa)"/>
<path d="M82 136C62 186 42 246 30 306C80 300 180 300 232 306C220 246 200 186 178 136Z" fill="#FFFFFF" filter="url(#{p}Grano)" opacity=".5"/>
<path d="M82 136C62 186 42 246 30 306C80 300 180 300 232 306C220 246 200 186 178 136Z" fill="url(#{p}Nebulosa)"/>
<g fill="#FFFFFF"><circle cx="50" cy="270" r="1.4"/><circle cx="72" cy="230" r="1"/><circle cx="210" cy="262" r="1.5"/><circle cx="196" cy="214" r="1.1"/><circle cx="222" cy="292" r="1"/><circle cx="40" cy="296" r="1.2"/></g>
<path d="M60 200C70 240 66 280 62 302M200 200C192 240 196 280 202 302" fill="none" stroke="#0B0820" stroke-width="3" opacity=".35" stroke-linecap="round"/>"""
    broche = f"""
<path d="M86 140Q130 156 174 140" fill="none" stroke="#C4B5FD" stroke-width="3" stroke-linecap="round"/>
<circle cx="130" cy="149" r="11" fill="#0E0B26" stroke="#22D3EE" stroke-width="1.6"/>
<circle cx="130" cy="149" r="8" fill="none" stroke="#E8E6FF" stroke-opacity=".25"/>
<circle cx="130" cy="149" r="5.5" fill="none" stroke="#E8E6FF" stroke-opacity=".2"/>
<circle cx="130" cy="149" r="2.6" fill="#FFF7E8"/>
<circle cx="130" cy="149" r="4.5" fill="#F472B6" opacity=".45" filter="url(#{p}Suave)"/>"""
    escudo = f"""
<path d="M130 184l22 7v18c0 15-10 24-22 29c-12-5-22-14-22-29v-18z" fill="url(#{p}Escudo)" stroke="#E8E6FF" stroke-opacity=".8" stroke-width="1.6"/>
<path d="M130 184l22 7v18c0 15-10 24-22 29c-12-5-22-14-22-29v-18z" fill="#FFFFFF" filter="url(#{p}Grano)" opacity=".5"/>
<path d="M126 197l-3 26M136 197l-3 26M118 205h22M116.5 215h22" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>"""
    extra_defs = f"""
<defs>
<linearGradient id="{p}Capa" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3B1D8F"/><stop offset=".55" stop-color="#1C1150"/><stop offset="1" stop-color="#0B0820"/></linearGradient>
<radialGradient id="{p}Nebulosa" cx=".3" cy=".75" r=".45"><stop offset="0" stop-color="#F472B6" stop-opacity=".45"/><stop offset=".6" stop-color="#8B5CF6" stop-opacity=".15"/><stop offset="1" stop-color="#8B5CF6" stop-opacity="0"/></radialGradient>
<linearGradient id="{p}Escudo" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#67E8F9"/><stop offset=".55" stop-color="#8B5CF6"/><stop offset="1" stop-color="#5B21B6"/></linearGradient>
</defs>"""
    cuerpo = pinguino(p, aleta_izq="rotate(-22 78 146)", aleta_der="rotate(-22 78 146)", ojos_decididos=True,
                      extra_frente=broche + escudo)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 320" width="260" height="320" role="img" aria-label="Sudo superusuario: pingüino con capa de cielo nocturno y el símbolo de root en el pecho">
{defs(p)}{extra_defs}
{sombra_suelo(p, 306, 92)}
<g class="ondea">{capa}</g>
{cuerpo}
</svg>"""


def dj():
    p = "c"
    plumas = []
    for i, (dx, dy, curva) in enumerate(((-30, -26, 8), (-36, -16, 10), (-24, -34, 6), (-40, -6, 12))):
        plumas.append(f'<path d="M100 88q{curva} {dy / 2} {dx} {dy}" fill="none" stroke="url(#{p}Cresta)" stroke-width="{3.4 - i * 0.5}" stroke-linecap="round"/>')
        plumas.append(f'<path d="M160 88q{-curva} {dy / 2} {-dx} {dy}" fill="none" stroke="url(#{p}Cresta)" stroke-width="{3.4 - i * 0.5}" stroke-linecap="round"/>')
    cresta = "".join(plumas)
    audifonos = f"""
<path d="M66 112C66 44 194 44 194 112" fill="none" stroke="url(#{p}Diadema)" stroke-width="9" stroke-linecap="round"/>
<path d="M70 104C72 54 188 54 190 104" fill="none" stroke="#FFFFFF" stroke-opacity=".35" stroke-width="2" stroke-linecap="round"/>
<rect x="52" y="92" width="26" height="42" rx="11" fill="#2A1F6B" stroke="#22D3EE" stroke-width="2"/>
<rect x="182" y="92" width="26" height="42" rx="11" fill="#2A1F6B" stroke="#22D3EE" stroke-width="2"/>
<rect x="58" y="100" width="8" height="26" rx="4" fill="#F472B6" opacity=".85"/>
<rect x="194" y="100" width="8" height="26" rx="4" fill="#F472B6" opacity=".85"/>"""
    disco = f"""
<g transform="translate(212 128)">
<g class="gira">
<circle r="34" fill="#100D2A"/>
<circle r="34" fill="none" stroke="#E8E6FF" stroke-opacity=".25" stroke-width="1"/>
<circle r="28" fill="none" stroke="#E8E6FF" stroke-opacity=".12"/>
<circle r="23" fill="none" stroke="#E8E6FF" stroke-opacity=".12"/>
<circle r="18" fill="none" stroke="#E8E6FF" stroke-opacity=".12"/>
<circle r="13" fill="url(#{p}Galaxia)"/>
<path d="M-24 -9A26 26 0 0 1 -4 -26" fill="none" stroke="#FFFFFF" stroke-opacity=".5" stroke-width="2.5" stroke-linecap="round"/>
<circle r="2" fill="#0B0B1E"/>
</g>
</g>
<g fill="#67E8F9">
<path d="M226 72v-16l10-3v13" fill="none" stroke="#67E8F9" stroke-width="2.4" stroke-linecap="round"/>
<ellipse cx="223" cy="73" rx="4" ry="3"/><ellipse cx="233" cy="68" rx="4" ry="3"/>
</g>
<g fill="#F472B6"><path d="M38 76v-15" stroke="#F472B6" stroke-width="2.4" stroke-linecap="round"/><ellipse cx="35" cy="77" rx="4" ry="3"/><path d="M38 61c4 2 7 5 6 10" fill="none" stroke="#F472B6" stroke-width="2.2" stroke-linecap="round"/></g>"""
    extra_defs = f"""
<defs>
<linearGradient id="{p}Cresta" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FBCFE8"/><stop offset=".5" stop-color="#F472B6"/><stop offset="1" stop-color="#8B5CF6"/></linearGradient>
<linearGradient id="{p}Diadema" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#6D5CE0"/><stop offset=".5" stop-color="#C4B5FD"/><stop offset="1" stop-color="#6D5CE0"/></linearGradient>
<radialGradient id="{p}Galaxia" r=".5"><stop offset="0" stop-color="#FFF7E8"/><stop offset=".3" stop-color="#F9A8D4"/><stop offset=".7" stop-color="#8B5CF6"/><stop offset="1" stop-color="#22D3EE"/></radialGradient>
</defs>"""
    cuerpo = pinguino(p, aleta_izq="rotate(14 78 146)", aleta_der="rotate(118 78 146)",
                      extra_cara=cresta, extra_frente=audifonos + disco)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 320" width="260" height="320" role="img" aria-label="Sudo DJ: pingüino con cresta rosa, audífonos y el disco-galaxia en la aleta">
{defs(p)}{extra_defs}
{sombra_suelo(p, 306, 66)}
{cuerpo}
</svg>"""


if __name__ == "__main__":
    argumentos = sys.argv[1:]
    if "--sin-sombra" in argumentos:
        argumentos.remove("--sin-sombra")
        SOMBRA = False
    if "--sin-fuego" in argumentos:
        argumentos.remove("--sin-fuego")
        FUEGO = False
    salida = Path(argumentos[0] if argumentos else ".")
    salida.mkdir(parents=True, exist_ok=True)
    for nombre, hacer in (("piloto", piloto), ("piloto-saluda", piloto_saluda), ("superusuario", superusuario),
                          ("dj", dj), ("base", base)):
        (salida / f"{nombre}.svg").write_text(hacer(), encoding="utf-8")
    print("listo")
