"""Las caras propias: los escritorios que la persona arma en sus otros cubos.

Cada una es una Actividad de Plasma, con su fondo, sus widgets y sus ventanas aparte de las demás. Encima
lleva un nombre, una luz y un marco para el Cubo, uno de los temas de Andromeda y lo que cambia al entrar.
Quién la abre y la cierra está en mudanza.py.

    caras.json          {"mia-1": {"nombre", "luz", "marco", "tema", "fondo", "avisos", "internet", "energia",
                                   "recuerda", "actividad", "puesto"}}
    cubo/mia-1.json     sus ventanas, como las guarda Constelaciones (en la carpeta de datos)

El fondo: "" es el del tema; "oido", "lluvia"… uno de la galería (fondos.py); "mirador" y "agujero", los que
no se mueven; y una ruta, una foto suya. «puesto» es el último que se le puso desde el Cubo: si después le
cambian el fondo desde adentro, como en cualquier escritorio, se respeta.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import re
from pathlib import Path

from . import comun, fondos, temas
from .comun import t

CARA = re.compile(r"mia-([1-9]\d{0,3})")
MARCOS = ("cristal", "nogal", "maple", "ebano", "cuero", "laton", "aluminio", "esmalte", "obsidiana")       # en el orden de marcos.webp
LARGO = 18                                # letras de un nombre
CONDICIONES = {"avisos": (True, False), "internet": ("normal", "no"), "energia": ("ahorro", "equilibrada", "toda")}
DE_FABRICA = {"luz": "#8b5cf6", "marco": "cristal", "tema": temas.DE_FABRICA, "fondo": "", "avisos": True, "internet": "normal", "energia": "equilibrada", "recuerda": True,
              "actividad": "", "puesto": ""}
# Los que no se mueven y no son de ningún tema.
OTROS_FONDOS = {
    "mirador": {"nombre": ("El mirador", "The lookout"), "plugin": "org.kde.image", "ajustes": {"Image": "file:///usr/share/wallpapers/AndromedaMirador"}, "fijo": "AndromedaMirador"},
    "agujero": {"nombre": ("El agujero negro", "The black hole"), "plugin": "org.kde.image", "ajustes": {"Image": "file:///usr/share/wallpapers/AndromedaAgujero"}, "fijo": "AndromedaAgujero"},
}


def ruta():
    return comun.carpeta_config() / "caras.json"


def ruta_ventanas(cara):
    return comun.carpeta_datos() / "cubo" / f"{cara}.json"


def es(cara):
    return isinstance(cara, str) and bool(CARA.fullmatch(cara))


def nombre_limpio(texto):
    """Lo que sí se puede leer en la placa; vacío, si no queda nada."""
    return " ".join("".join(c for c in str(texto) if c.isprintable()).split())[:LARGO].strip()


def vale(clave, valor):
    if clave in CONDICIONES:
        return valor in CONDICIONES[clave] and isinstance(valor, type(CONDICIONES[clave][0]))
    if clave == "recuerda":
        return isinstance(valor, bool)
    if not isinstance(valor, str):
        return False
    return {
        "nombre": 0 < len(valor.strip()) <= LARGO and valor.isprintable(),
        "luz": bool(re.fullmatch(r"#[0-9a-f]{6}", valor)),
        "marco": valor in MARCOS,
        "tema": any(x["id"] == valor for x in temas.lista()),
        "fondo": valor == "" or bool(fondo(valor)),
        "actividad": valor == "" or bool(re.fullmatch(r"[0-9a-f-]{36}", valor)),
        "puesto": len(valor) < 4096,
    }.get(clave, False)


def _completa(guardada):
    """Con todo en su sitio: lo que falte o no se entienda va como de fábrica."""
    # Antes de la galería, el fondo de otro tema se anotaba «tema:lino»: hoy es el primero de los suyos.
    suya = {k: de_hoy(v) if k in ("fondo", "puesto") and guardada.get("fondo") else v for k, v in guardada.items()}
    return {"nombre": t("Mi escritorio", "My desktop"), **DE_FABRICA, **{k: v for k, v in suya.items() if vale(k, v)}}


def de_hoy(cual):
    suyos = fondos.del_tema(cual[5:]) if isinstance(cual, str) and cual.startswith("tema:") else []
    return suyos[0]["id"] if suyos else cual


def todas():
    guardado = comun.leer_json(ruta())
    return {k: _completa(v) for k, v in guardado.items() if es(k) and isinstance(v, dict)} if isinstance(guardado, dict) else {}


def leer(cara):
    guardado = comun.leer_json(ruta())
    suya = guardado.get(cara) if isinstance(guardado, dict) and es(cara) else None
    return _completa(suya) if isinstance(suya, dict) else None


def por_actividad(ident):
    return next((c for c, x in todas().items() if ident and x["actividad"] == ident), "")


def guardar(caras):
    comun.escribir_json(ruta(), caras)


def crear(**mas):
    """Una cara nueva. Su número no se vuelve a usar, para que ninguna herede el retrato de otra."""
    caras = todas()
    gastado = max((int(CARA.fullmatch(c)[1]) for c in (*caras, *(p.stem for p in ruta_ventanas("x").parent.glob("mia-*.json")))), default=0)
    cara = f"mia-{gastado + 1}"
    caras[cara] = _completa(mas)
    guardar(caras)
    guardar_ventanas(cara, [])
    return cara


def cambiar(cara, cambios):
    caras = todas()
    if cara in caras:
        for clave, valor in cambios.items():
            if clave == "nombre":
                valor = nombre_limpio(valor)
            elif clave == "luz" and isinstance(valor, str):
                valor = valor.lower()
            if vale(clave, valor):
                caras[cara][clave] = valor
        guardar(caras)
    return caras.get(cara)


def borrar(cara):
    """La quita, con lo que recordaba. Su Actividad la quita quien la abre (mudanza.py)."""
    caras = todas()
    suya = caras.pop(cara, None)
    guardar(caras)
    ruta_ventanas(cara).unlink(missing_ok=True)
    return suya


# ── Sus ventanas ─────────────────────────────────────────────────────────────
GUARDA = ("app", "nombre", "icono", "archivo", "titulo", "geo", "max", "entera", "min", "escritorio", "salida", "arriba")


def ventanas(cara):
    """Las que tenía, de la de más abajo a la de más arriba."""
    datos = comun.leer_json(ruta_ventanas(cara))
    return [v for v in datos if isinstance(v, dict) and isinstance(v.get("app"), str) and isinstance(v.get("geo"), list) and len(v["geo"]) == 4] if isinstance(datos, list) else []


def guardar_ventanas(cara, estrellas):
    comun.escribir_json(ruta_ventanas(cara), [{k: e.get(k) for k in GUARDA} for e in estrellas])


# ── Los fondos ───────────────────────────────────────────────────────────────
def fondo(cual, tema=None):
    """{plugin, ajustes} de un fondo, o None si no existe."""
    if cual == "" and tema:
        cual = f"tema:{tema}"
    if cual.startswith("tema:"):
        suyo = next((x for x in temas.lista() if x["id"] == cual[5:]), None)
        return suyo and temas.fondo_de(suyo)
    if fondos.hay(cual):
        return fondos.ajustes(cual)
    if cual in OTROS_FONDOS:
        return {k: OTROS_FONDOS[cual][k] for k in ("plugin", "ajustes")}
    foto = Path(cual)
    if foto.is_absolute() and foto.is_file() and foto.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif", ".jxl"):
        return {"plugin": "org.kde.image", "ajustes": {"Image": foto.as_uri()}}
    return None


def _imagen(paquete, chica=True):
    """La imagen de un fondo de /usr/share/wallpapers: la muestra, o una del tamaño de una pantalla."""
    carpeta = Path("/usr/share/wallpapers") / paquete / "contents"
    todas_ = sorted((p for p in carpeta.glob("images/*") if p.is_file()), key=lambda p: p.stat().st_size)
    suyas = [*carpeta.glob("screenshot.*"), *todas_] if chica else [*carpeta.glob("images/1920x1080.*"), *todas_]
    return f"file://{suyas[0]}" if suyas and paquete else ""


def foto_fija(cual, tema):
    """Cómo se ve un fondo antes de ponerlo."""
    if fondos.hay(cual):
        return fondos.foto(cual, False)
    if cual in OTROS_FONDOS:
        return _imagen(OTROS_FONDOS[cual]["fijo"], False)
    if cual and not cual.startswith("tema:"):
        return Path(cual).as_uri()
    suyo = fondos.elegido(cual[5:] or tema)
    return fondos.foto(suyo["id"], False) if suyo else ""


def fondos_puestos():
    """{Actividad: la imagen de su fondo}, como Plasma lo tiene anotado. De los animados, su foto fija."""
    try:
        texto = (temas.config() / "plasma-org.kde.plasma.desktop-appletsrc").read_text(encoding="utf-8")
    except OSError:
        return {}
    grupos = {}
    for bloque in re.split(r"^(?=\[)", texto, flags=re.MULTILINE):
        cabeza, _, cuerpo = bloque.partition("\n")
        grupos[tuple(re.findall(r"\[([^\]]*)\]", cabeza))] = dict(x.split("=", 1) for x in cuerpo.splitlines() if "=" in x)
    salida = {}
    for grupo, datos in grupos.items():
        actividad, plugin = datos.get("activityId", ""), datos.get("wallpaperplugin", "")
        if len(grupo) != 2 or grupo[0] != "Containments" or not actividad or datos.get("lastScreen", "0") != "0" and actividad in salida:
            continue
        suyos = grupos.get((*grupo, "Wallpaper", plugin, "General"), {})
        if plugin == "org.kde.image":
            foto = Path(re.sub(r"^file://", "", suyos.get("Image", "")))
            salida[actividad] = _imagen(foto.name, False) if (foto / "contents").is_dir() else f"file://{foto}" if foto.is_file() else ""
        else:
            salida[actividad] = fondos.foto(fondos.equivale(plugin, suyos), False) or _imagen("AndromedaCosmico", False)
    return {a: foto for a, foto in salida.items() if foto}


def para_escoger():
    """Los temas y los fondos que se ofrecen en el taller, con su miniatura."""
    los_temas = [{"id": x["id"], "nombre": temas.nombre(x), "vista": f"file:///usr/share/plasma/look-and-feel/{x['global']}/contents/previews/preview.png",
                  "letra": x.get("letras", {}).get("titulos", "Syncopate")} for x in temas.lista()]
    los_fondos = [{"id": "", "nombre": t("El de su tema", "Its theme's"), "vista": "", "tema": ""}]
    los_fondos += [{"id": x["id"], "nombre": fondos.nombre(x), "vista": fondos.foto(x["id"]), "tema": x["tema"]} for x in fondos.lista()]
    los_fondos += [{"id": k, "nombre": t(*x["nombre"]), "vista": _imagen(x["fijo"]), "tema": ""} for k, x in OTROS_FONDOS.items() if not fondos.hay(k)]
    return los_temas, los_fondos
