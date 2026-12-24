"""El Cubo por fuera: el marco, la luz y el nombre de cada cara, en qué lugar va, y su retrato.

Lo de adentro de cada cara (qué cambia en el equipo al entrar) está en cubo.py. Aquí, lo que se ve
cuando gira. Lo dibuja un efecto de KWin, /usr/share/kwin/effects/andromeda_cubo, que le pregunta
todo a andromeda-cubo.service. Si ese efecto no está, las caras se abren y se cierran igual.

    cubos.json
      cubos       [{"id": "1", "nombre": "", "caras": [seis caras, por su lugar en el dado]}]
      vestidos    {cara: {"nombre", "luz", "marco"}}, solo lo que cambiaste
      notas       si suena al girar

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import re
from pathlib import Path

from . import comun, cubo
from .comun import t

EFECTO = "andromeda_cubo"
ATAJO = "AndromedaCubo"
VENTANA = "/usr/libexec/andromeda-cara"
MARCOS = ("cristal", "nogal", "maple", "ebano", "cuero", "laton", "aluminio", "esmalte", "obsidiana")       # en el orden de marcos.webp
LARGO = 18                                # letras de un nombre

# Así vienen. La letra es la de cada cara; «tam», cuánto se agranda para que todas pesen lo mismo.
VESTIDOS = {
    "escritorio": {"luz": "#8b5cf6", "marco": "cristal", "letra": "Syncopate", "tam": 0.60},
    "consola": {"luz": "#ff9a3d", "marco": "nogal", "letra": "Michroma", "tam": 0.72},
    "torre": {"luz": "#3ddc97", "marco": "esmalte", "letra": "B612", "tam": 1.0},
    "fantasma": {"luz": "#7f7bff", "marco": "obsidiana", "letra": "IM Fell English", "tam": 1.2},
    "papel": {"luz": "#f3dcae", "marco": "cuero", "letra": "Newsreader", "tam": 1.14},
    "juegos": {"luz": "#ff5470", "marco": "laton", "letra": "Bungee", "tam": 0.94},
}
LEMAS = {
    "escritorio": ("El de siempre: tus ventanas, tus archivos y tus widgets, como los dejaste.", "The usual one: your windows, your files and your widgets, as you left them."),
    "consola": ("Una consola, tu ritmo y nada más que te distraiga.", "A console, your beat and nothing else to distract you."),
    "torre": ("La torre de control: tú encargas y ellos trabajan, cada quien en su cabina.", "The control tower: you ask and they work, each one in its own booth."),
    "fantasma": ("A oscuras. Solo se ve lo que tu luz toca, y al salir no queda nada.", "In the dark. Only what your light touches can be seen, and nothing stays behind."),
    "papel": ("Una mesa, una hoja y un café. No hay nada más.", "A desk, a sheet and a coffee. There is nothing else."),
    "juegos": ("Una pared de teles encendidas. Cada canal es un juego.", "A wall of glowing TVs. Every channel is a game."),
}


def ruta_config():
    return comun.carpeta_config() / "cubos.json"


def carpeta_retratos():
    return comun.carpeta_cache() / "cubo"


def _de_fabrica():
    return {"cubos": [{"id": "1", "nombre": "", "caras": list(cubo.CARAS)}], "vestidos": {}, "notas": True}


def leer():
    """Lo guardado, ya revisado: lo que no se entienda se queda como venía."""
    datos, guardado = _de_fabrica(), comun.leer_json(ruta_config())
    if not isinstance(guardado, dict):
        return datos
    cubos = guardado.get("cubos")
    if isinstance(cubos, list) and cubos and all(isinstance(c, dict) and isinstance(c.get("caras"), list) and sorted(map(str, c["caras"])) == sorted(cubo.CARAS) for c in cubos[:1]):
        datos["cubos"] = [{"id": "1", "nombre": str(cubos[0].get("nombre") or "")[:LARGO], "caras": list(cubos[0]["caras"])}]
    for cara, vestido in (guardado.get("vestidos") or {}).items() if isinstance(guardado.get("vestidos"), dict) else ():
        if cara in cubo.CARAS and isinstance(vestido, dict):
            bueno = {k: v for k, v in vestido.items() if vale(k, v)}
            if bueno:
                datos["vestidos"][cara] = bueno
    datos["notas"] = guardado.get("notas") is not False
    return datos


def guardar(datos):
    fabrica = _de_fabrica()
    comun.escribir_json(ruta_config(), {k: v for k, v in datos.items() if v != fabrica[k]})


def vale(clave, valor):
    if not isinstance(valor, str):
        return False
    return {"nombre": 0 < len(valor.strip()) <= LARGO and valor.isprintable(), "luz": bool(re.fullmatch(r"#[0-9a-f]{6}", valor)), "marco": valor in MARCOS}.get(clave, False)


def vestir(cara, cambios):
    """Cambia el nombre, la luz o el marco. Con None (o vacío) regresa a como venía."""
    datos = leer()
    if cara not in cubo.CARAS or not isinstance(cambios, dict):
        return datos
    suyo = dict(datos["vestidos"].get(cara, {}))
    for clave, valor in cambios.items():
        valor = valor.strip() if clave == "nombre" and isinstance(valor, str) else valor.lower() if clave == "luz" and isinstance(valor, str) else valor
        if not valor:
            suyo.pop(clave, None)
        elif vale(clave, valor):
            suyo[clave] = valor
    fabrica = {**VESTIDOS[cara], "nombre": t(*cubo.CARAS[cara])}
    suyo = {k: v for k, v in suyo.items() if v != fabrica[k]}
    datos["vestidos"].pop(cara, None)
    if suyo:
        datos["vestidos"][cara] = suyo
    guardar(datos)
    return datos


def cambiar_lugar(cual, uno, otro):
    """Dos caras del mismo cubo cambian de lugar."""
    datos = leer()
    for c in datos["cubos"]:
        if c["id"] == str(cual) and 0 <= uno < 6 and 0 <= otro < 6:
            c["caras"][uno], c["caras"][otro] = c["caras"][otro], c["caras"][uno]
    guardar(datos)
    return datos


def notas(si):
    datos = leer()
    datos["notas"] = bool(si)
    guardar(datos)
    return datos


# ── Los retratos ─────────────────────────────────────────────────────────────
def retrato(cara):
    """Cómo se veía la última vez que saliste de ella; si no hay, el que trae. El de Phantom siempre es el que trae."""
    suyo = carpeta_retratos() / f"{cara}.jpg"
    if cara != "fantasma":
        try:
            return f"file://{suyo}?{int(suyo.stat().st_mtime)}"
        except OSError:
            pass
    trae = Path("/usr/share/andromeda/caras") / cara / f"retrato-{t('es', 'en')}.webp"
    return f"file://{trae}" if cara != "escritorio" else ""


def donde_retratar(cara):
    """El archivo donde esa cara deja su retrato al salir. Phantom no deja nada."""
    if cara not in cubo.VENTANAS or cara == "fantasma":
        return ""
    carpeta = carpeta_retratos()
    carpeta.mkdir(parents=True, exist_ok=True, mode=0o700)
    return str(carpeta / f"{cara}.jpg")


# ── Lo que necesita la ventana ───────────────────────────────────────────────
def efectos(cara):
    """Lo que cambia al entrar, en pocas palabras: [[qué, cómo], …]."""
    if cara == "escritorio":
        return [["avisos", t("Con avisos", "Notifications on")], ["internet", t("Internet normal", "Internet as usual")], ["energia", t("Energía como siempre", "Power as usual")]]
    a = cubo.ajustes(cara)
    dice = [["avisos" if a["avisos"] else "calla", t("Con avisos", "Notifications on") if a["avisos"] else t("Los avisos te esperan", "Notifications wait")],
            ["internet", t("Internet normal", "Internet as usual")] if a["internet"] == "normal" else ["desconecta", t("Sin internet", "No internet")]]
    if cara == "fantasma":
        cerrados = [c for c in cubo.CERROJOS if c not in a["abiertos"]]
        dice.append(["candado", t(*{0: ("Todo abierto", "Nothing locked"), 1: ("Un cerrojo puesto", "One lock on")}.get(len(cerrados), (f"{len(cerrados)} cerrojos puestos", f"{len(cerrados)} locks on")))])
    else:
        dice.append(["energia", {"ahorro": t("Ahorra energía", "Saves power"), "equilibrada": t("Energía como siempre", "Power as usual"), "toda": t("Todo el rendimiento", "Full performance")}[a["energia"]]])
    return dice


def mirar(actual="escritorio"):
    datos = leer()

    def cara(cual):
        vestido = {**VESTIDOS[cual], **datos["vestidos"].get(cual, {})}
        original = t(*cubo.CARAS[cual])
        ajustes = cubo.ajustes(cual)
        return {"id": cual, "nombre": vestido.get("nombre", original), "original": original, "lema": t(*LEMAS[cual]), "letra": vestido["letra"], "tam": vestido["tam"],
                "luz": vestido["luz"], "marco": vestido["marco"], "moldura": MARCOS.index(vestido["marco"]), "retrato": retrato(cual), "efectos": efectos(cual),
                "cambiada": cual in datos["vestidos"], "condiciones": {k: ajustes[k] for k in ("avisos", "internet", "energia") if k in ajustes}}
    return {"cara": actual if actual in cubo.CARAS else "escritorio", "notas": datos["notas"], "marcos": list(MARCOS),
            "cubos": [{"id": c["id"], "nombre": c["nombre"] or "Andromeda", "caras": [cara(x) for x in c["caras"]]} for c in datos["cubos"]]}
