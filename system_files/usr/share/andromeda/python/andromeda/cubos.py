"""El Cubo por fuera: el marco, la luz y el nombre de cada cara, en qué lugar va, y su retrato.

Lo de adentro de cada cara (qué cambia en el equipo al entrar) está en cubo.py. Aquí, lo que se ve
cuando gira. Lo dibuja un efecto de KWin, /usr/share/kwin/effects/andromeda_cubo, que le pregunta
todo a andromeda-cubo.service. Si ese efecto no está, las caras se abren y se cierran igual.

El primero trae las seis caras hechas a mano. Se le pueden sumar otros cinco, que empiezan vacíos: ahí cada
cara es un escritorio de la persona (propias.py). Se escogen en una repisa.

    cubos.json
      cubos       [{"id": "1", "nombre": "", "caras": [seis caras, por su lugar en el dado; "" es una vacía]}]
      vestidos    {cara: {"nombre", "luz", "marco"}}, solo lo que cambiaste
      notas       si suena al girar

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

from pathlib import Path

from . import comun, cubo, propias, temas
from .comun import t
from .propias import MARCOS

EFECTO = "andromeda_cubo"
ATAJO = "AndromedaCubo"
VENTANA = "/usr/libexec/andromeda-cara"
CUBOS = 6                                 # a lo más: treinta y seis caras
IDENTES = ("1", "2", "3", "4", "5", "6")
# La luz y el marco de una cara sin estrenar, según su lugar.
VACIAS = (("#8b5cf6", "maple"), ("#22d3ee", "nogal"), ("#ffc857", "cristal"), ("#f472b6", "aluminio"), ("#3ddc97", "laton"), ("#ff9a3d", "cuero"))

# Así vienen. La letra es la de cada cara; «tam», cuánto se agranda para que todas pesen lo mismo.
VESTIDOS = {
    "escritorio": {"luz": "#8b5cf6", "marco": "cristal", "letra": "Syncopate", "tam": 0.60},
    "consola": {"luz": "#ff9a3d", "marco": "nogal", "letra": "Michroma", "tam": 0.72},
    "torre": {"luz": "#3ddc97", "marco": "esmalte", "letra": "B612", "tam": 1.0},
    "fantasma": {"luz": "#7f7bff", "marco": "obsidiana", "letra": "IM Fell English", "tam": 1.2},
    "papel": {"luz": "#f3dcae", "marco": "cuero", "letra": "Newsreader", "tam": 1.14},
    "juegos": {"luz": "#ff5470", "marco": "laton", "letra": "Bungee", "tam": 0.94},
}
# Cuánto se agranda el nombre de una cara propia, que va con la letra de títulos de su tema.
TAMANOS = {"cosmico": 0.60, "cristal": 1.05, "metal": 0.86, "papel": 1.0, "lino": 0.80, "consola": 0.72, "mercury": 0.92, "mercuryclaro": 0.92}
LEMAS = {
    "escritorio": ("El de siempre: tus ventanas, tus archivos y tus widgets, como los dejaste.", "The usual one: your windows, your files and your widgets, as you left them."),
    "consola": ("Una consola, tu ritmo y nada más que te distraiga.", "A console, your beat and nothing else to distract you."),
    "torre": ("Una estación en órbita: tú encargas y ellos trabajan, cada quien en su cabina.", "A station in orbit: you ask and they work, each one in its own booth."),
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
    suyos = [c for c in guardado["cubos"] if isinstance(c, dict) and isinstance(c.get("caras"), list)] if isinstance(guardado.get("cubos"), list) else []
    # El primero siempre trae las seis hechas a mano, en el orden que quiera.
    if suyos and sorted(map(str, suyos[0]["caras"])) == sorted(cubo.CARAS):
        datos["cubos"][0].update(nombre=propias.nombre_limpio(suyos[0].get("nombre") or ""), caras=list(suyos[0]["caras"]))
    hay, puestas, usados = propias.todas(), set(), {"1"}
    for c in suyos[1:CUBOS]:
        caras = []
        for cara in (*c["caras"], *[""] * 6)[:6]:
            caras.append(cara if isinstance(cara, str) and cara in hay and cara not in puestas else "")
            puestas.add(caras[-1])
        ident = str(c.get("id"))
        if ident in usados or ident not in IDENTES:
            ident = next(x for x in IDENTES if x not in usados)
        usados.add(ident)
        datos["cubos"].append({"id": ident, "nombre": propias.nombre_limpio(c.get("nombre") or ""), "caras": caras})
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
    return clave in ("nombre", "luz", "marco") and isinstance(valor, str) and propias.vale(clave, valor)


def vestir(cara, cambios):
    """Cambia el nombre, la luz o el marco. Con None (o vacío) regresa a como venía. A una propia, también su
    tema, su fondo y si recuerda sus ventanas."""
    if not isinstance(cambios, dict):
        return leer()
    if propias.es(cara):
        propias.cambiar(cara, {k: v for k, v in cambios.items() if k in ("nombre", "luz", "marco", "tema", "fondo", "recuerda")})
        return leer()
    datos = leer()
    if cara not in cubo.CARAS:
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


# ── La repisa ────────────────────────────────────────────────────────────────
def cubo_de(cara, datos=None):
    """En qué cubo está, contando desde 0."""
    return next((i for i, c in enumerate((datos or leer())["cubos"]) if cara and cara in c["caras"]), 0)


def agregar(nombre=""):
    """Un cubo más, vacío. Devuelve su id, o vacío si ya no caben."""
    datos = leer()
    if len(datos["cubos"]) >= CUBOS:
        return ""
    ident = next(x for x in IDENTES if all(c["id"] != x for c in datos["cubos"]))
    datos["cubos"].append({"id": ident, "nombre": propias.nombre_limpio(nombre), "caras": [""] * 6})
    guardar(datos)
    return ident


def bautizar(cual, nombre):
    datos = leer()
    for c in datos["cubos"]:
        if c["id"] == str(cual):
            c["nombre"] = propias.nombre_limpio(nombre)
    guardar(datos)
    return datos


def quitar(cual):
    """Quita un cubo con sus escritorios. El primero no se puede. Devuelve las Actividades que quedan sin dueño."""
    datos = leer()
    suyo = next((c for c in datos["cubos"][1:] if c["id"] == str(cual)), None)
    if not suyo:
        return []
    datos["cubos"].remove(suyo)
    guardar(datos)
    return [a for cara in suyo["caras"] if cara for a in _tirar(cara)]


def estrenar(cual, lugar, **mas):
    """Pone un escritorio nuevo en un lugar vacío, con el tema que tengas puesto. Devuelve su id, o vacío si no se pudo."""
    datos = leer()
    suyo = next((c for c in datos["cubos"][1:] if c["id"] == str(cual)), None)
    if not suyo or not 0 <= lugar < 6 or suyo["caras"][lugar]:
        return ""
    llevan = sum(1 for c in datos["cubos"][1:] for x in c["caras"] if x)
    traje = {"nombre": t("Escritorio %d", "Desktop %d") % (llevan + 2), "luz": VACIAS[lugar][0], "marco": VACIAS[lugar][1], "tema": temas.puesto() or temas.DE_FABRICA}
    cara = propias.crear(**{**traje, **mas})
    suyo["caras"][lugar] = cara
    guardar(datos)
    return cara


def vaciar(cara):
    """Tira un escritorio y deja su lugar vacío. Devuelve su Actividad, para quitarla."""
    datos = leer()
    for c in datos["cubos"][1:]:
        c["caras"] = ["" if x == cara else x for x in c["caras"]]
    guardar(datos)
    return _tirar(cara) if propias.es(cara) else []


def _tirar(cara):
    suya = propias.borrar(cara)
    return [suya["actividad"]] if suya and suya["actividad"] else []


def notas(si):
    datos = leer()
    datos["notas"] = bool(si)
    guardar(datos)
    return datos


# ── Los retratos ─────────────────────────────────────────────────────────────
def retrato(cara):
    """Cómo se veía la última vez que saliste de ella; si no hay, el que trae. El de Phantom siempre es el que trae.
    De los escritorios no se guarda ninguno: el efecto los dibuja con su fondo y sus ventanas."""
    suyo = carpeta_retratos() / f"{cara}.jpg"
    if cara != "fantasma":
        try:
            return f"file://{suyo}?{int(suyo.stat().st_mtime)}"
        except OSError:
            pass
    trae = Path("/usr/share/andromeda/caras") / cara / f"retrato-{t('es', 'en')}.webp"
    return f"file://{trae}"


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


def lema(suya, cara):
    """Lo que hay en un escritorio propio, para reconocerlo."""
    apps = list(dict.fromkeys(v.get("nombre") or v["app"] for v in reversed(propias.ventanas(cara)))) if suya["recuerda"] else []
    if not apps:
        return t("Un escritorio tuyo. Lo que abras aquí, aquí se queda.", "A desktop of your own. What you open here stays here.")
    if len(apps) > 3:
        return t(f"{', '.join(apps[:2])} y {len(apps) - 2} más, donde los dejaste.", f"{', '.join(apps[:2])} and {len(apps) - 2} more, where you left them.")
    juntas = apps[0] if len(apps) == 1 else f"{', '.join(apps[:-1])} {t('y', 'and')} {apps[-1]}"
    return t(f"{juntas}, donde {'lo' if len(apps) == 1 else 'los'} dejaste.", f"{juntas}, where you left {'it' if len(apps) == 1 else 'them'}.")


def mirar(actual="escritorio", principal=""):
    """Todo, para dibujarlo. `principal` es la Actividad del escritorio de siempre, si ahora estás en uno propio."""
    datos, hay, puestos = leer(), propias.todas(), propias.fondos_puestos()
    los_temas, los_fondos = propias.para_escoger() if len(datos["cubos"]) > 1 else ([], [])

    def condiciones(cual):
        ajustes = cubo.ajustes(cual)
        return {k: ajustes[k] for k in ("avisos", "internet", "energia") if k in ajustes}

    def cara(cual, lugar):
        if cual == "":
            luz, marco = VACIAS[lugar]
            return {"id": "", "vacia": True, "nombre": t("Vacía", "Empty"), "original": "", "lema": t("Un lienzo para otro escritorio tuyo: una canción, un cliente, un estado de ánimo.", "A canvas for another desktop of yours: a song, a client, a mood."),
                    "letra": "Syncopate", "tam": 0.60, "luz": luz, "marco": marco, "moldura": MARCOS.index(marco), "retrato": "", "efectos": [], "cambiada": False, "condiciones": {}}
        if cual in hay:
            suya = hay[cual]
            return {"id": cual, "propia": True, "nombre": suya["nombre"], "original": suya["nombre"], "lema": lema(suya, cual), "letra": next((x["letra"] for x in los_temas if x["id"] == suya["tema"]), "Syncopate"),
                    "tam": TAMANOS.get(suya["tema"], 0.8), "luz": suya["luz"], "marco": suya["marco"], "moldura": MARCOS.index(suya["marco"]),
                    # El que Plasma tenga anotado; si apenas se le va a poner otro, ese.
                    "retrato": suya["puesto"] == (suya["fondo"] or f"tema:{suya['tema']}") and puestos.get(suya["actividad"]) or propias.foto_fija(suya["fondo"], suya["tema"]),
                    "efectos": efectos(cual), "cambiada": False, "condiciones": condiciones(cual), **{k: suya[k] for k in ("tema", "fondo", "recuerda", "actividad")},
                    "ventanas": [[*v["geo"], v.get("icono") or "", 1 if v.get("max") == 3 else 0] for v in propias.ventanas(cual) if not v.get("min")] if suya["recuerda"] else []}
        vestido = {**VESTIDOS[cual], **datos["vestidos"].get(cual, {})}
        original = t(*cubo.CARAS[cual])
        return {"id": cual, "nombre": vestido.get("nombre", original), "original": original, "lema": t(*LEMAS[cual]), "letra": vestido["letra"], "tam": vestido["tam"],
                "luz": vestido["luz"], "marco": vestido["marco"], "moldura": MARCOS.index(vestido["marco"]), "efectos": efectos(cual),
                "retrato": retrato(cual) if cual != "escritorio" else puestos.get(principal) or next((f for a, f in puestos.items() if not propias.por_actividad(a)), ""),
                "cambiada": cual in datos["vestidos"], "condiciones": condiciones(cual), **({"actividad": principal, "ventanas": []} if cual == "escritorio" else {})}
    actual = actual if cubo.existe(actual) else "escritorio"
    return {"cara": actual, "cubo": cubo_de(actual, datos), "caben": CUBOS, "notas": datos["notas"], "marcos": list(MARCOS), "temas": los_temas, "fondos": los_fondos,
            "cubos": [{"id": c["id"], "nombre": c["nombre"] or ("Andromeda" if i == 0 else t(f"Cubo {i + 1}", f"Cube {i + 1}")), "suyo": bool(c["nombre"]), "caras": [cara(x, n) for n, x in enumerate(c["caras"])]}
                      for i, c in enumerate(datos["cubos"])]}
