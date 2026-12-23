"""Sistema afinado: los avisos suenan en la tonalidad de la canción en la que se trabaja.

Aquí están los nombres de las tonalidades y dónde se guarda la que está puesta; es lo que
importan los demás programas (el metrónomo), así que no carga nada pesado. La tonalidad la
reconoce oido.py, los sonidos los hace sonidos.py y quien escucha y los cambia es
afinado_servicio.py.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import re
import unicodedata
from typing import NamedTuple

from . import comun
from .comun import t

NOMBRE_BUS = "org.andromedalinux.Afinado"
OBJETO = "/org/andromedalinux/Afinado"
UNIDAD = "andromeda-afinado.service"

MAYORES_ES = ("Do", "Re♭", "Re", "Mi♭", "Mi", "Fa", "Fa♯", "Sol", "La♭", "La", "Si♭", "Si")
MENORES_ES = ("Do", "Do♯", "Re", "Mi♭", "Mi", "Fa", "Fa♯", "Sol", "Sol♯", "La", "Si♭", "Si")
MAYORES_EN = ("C", "D♭", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B")
MENORES_EN = ("C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "G♯", "A", "B♭", "B")
MAYOR = (0, 2, 4, 5, 7, 9, 11)
MENOR = (0, 2, 3, 5, 7, 8, 10)


class Tono(NamedTuple):
    """Una tonalidad: la nota (0 = Do … 11 = Si), si es menor y qué tan corrida está la afinación."""

    nota: int
    menor: bool = False
    centesimas: float = 0.0

    @property
    def nombre(self):
        """«La menor», «Mi♭ mayor»."""
        return self.en(comun.ES)

    def en(self, espanol):
        nombres = (MENORES_ES if self.menor else MAYORES_ES) if espanol else (MENORES_EN if self.menor else MAYORES_EN)
        return f"{nombres[self.nota]} {('menor' if self.menor else 'mayor') if espanol else ('minor' if self.menor else 'major')}"

    @property
    def clave(self):
        """Corta y sin signos raros, para nombres de archivo: «Am», «Eb»."""
        return (MENORES_EN if self.menor else MAYORES_EN)[self.nota].replace("♯", "s").replace("♭", "b") + ("m" if self.menor else "")

    @property
    def escala(self):
        return [(self.nota + g) % 12 for g in (MENOR if self.menor else MAYOR)]

    @property
    def relativa(self):
        """La otra tonalidad con las mismas notas: Do mayor y La menor."""
        return Tono((self.nota + (3 if self.menor else 9)) % 12, not self.menor, self.centesimas)


LETRAS = {"do": 0, "re": 2, "mi": 4, "fa": 5, "sol": 7, "la": 9, "si": 11, "c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
LEER = re.compile(r"^(do|re|mi|fa|sol|la|si|[a-g])\s*(#|b)?\s*(m|min|minor|menor|maj|major|mayor)?$")


def leer_tono(texto):
    """«La menor», «Am», «fa# menor», «Si bemol mayor», «Bb»… como Tono, o None."""
    limpio = unicodedata.normalize("NFKD", str(texto).strip().replace("♯", "#").replace("♭", "b"))
    limpio = "".join(c for c in limpio if not unicodedata.combining(c))
    menor_de_una = bool(re.match(r"^[A-Ga-g][#b]?m$", limpio))
    limpio = re.sub(r"\s*-?\s*(sostenido|sharp)\b", "#", limpio, flags=re.IGNORECASE)
    limpio = re.sub(r"\s*-?\s*(bemol|flat)\b", "b", limpio, flags=re.IGNORECASE)
    m = LEER.match(limpio.lower())
    if not m:
        return None
    nota = (LETRAS[m.group(1)] + {"#": 1, "b": -1}.get(m.group(2), 0)) % 12
    return Tono(nota, menor_de_una or (m.group(3) or "") in ("m", "min", "minor", "menor"))


# ── Lo elegido ───────────────────────────────────────────────────────────────
def ruta_estado():
    return comun.carpeta_estado() / "afinado.json"


def estado():
    """{"como": "oido"|"fijo", "nota", "menor", "centesimas", "tema", "desde"}; {} si está apagado."""
    datos = comun.leer_json(ruta_estado())
    if not isinstance(datos, dict) or not datos.get("activo"):
        return {}
    return datos


def tono_actual():
    """La tonalidad en la que está afinado el sistema, o None. La usan otros programas (el metrónomo)."""
    d = estado()
    try:
        return Tono(int(d["nota"]) % 12, bool(d["menor"]), float(d.get("centesimas", 0)))
    except (KeyError, TypeError, ValueError):
        return None


LETRAS_ES = ("Do", "Re", "Mi", "Fa", "Sol", "La", "Si")
LETRAS_EN = ("C", "D", "E", "F", "G", "A", "B")


def notas(tono):
    """Las siete notas de la escala con su nombre de verdad: en Re♭ mayor hay un Sol♭, no un Fa♯."""
    tonica = (MENORES_EN if tono.menor else MAYORES_EN)[tono.nota]
    primera = LETRAS_EN.index(tonica[0])
    salida = []
    for grado, nota in enumerate(tono.escala):
        letra = (primera + grado) % 7
        alteracion = (nota - MAYOR[letra] + 6) % 12 - 6
        salida.append((LETRAS_ES if comun.ES else LETRAS_EN)[letra] + {-1: "♭", 0: "", 1: "♯"}[alteracion])
    return salida


def acordes(tono):
    """Los siete acordes de la tonalidad: [(grado, nombre)]."""
    grados = ("i", "ii°", "III", "iv", "v", "VI", "VII") if tono.menor else ("I", "ii", "iii", "IV", "V", "vi", "vii°")
    return [(g, nota + ("°" if "°" in g else "m" if g.islower() else "")) for g, nota in zip(grados, notas(tono), strict=True)]


def explicar(tono):
    """«A −12 centésimas de La 440», o nada si está afinado de lo normal."""
    if abs(tono.centesimas) < 4:
        return ""
    return t(f"{tono.centesimas:+.0f} centésimas de La 440", f"{tono.centesimas:+.0f} cents from A 440")
