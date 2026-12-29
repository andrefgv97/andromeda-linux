"""Los retoques: lo que la persona le cambió a mano a su tema, para que pasar por otro no se lo borre.

Al poner un tema global, Plasma quita los colores, la letra, los íconos, el cursor y los marcos que se hayan
escogido por separado. Está bien cuando la persona cambia de tema; cuando lo cambia el Cubo, al ir de un
escritorio a otro, lo suyo tiene que seguir ahí al volver. Se guarda al dejar cada tema, en cubo-retoques.json:

    {tema global: {"ajustes": [[archivo, grupo, clave, valor], …], "colores": {grupo: [renglones]}, "fabrica": {archivo: texto}}}

«fabrica» es solo de los temas ajenos: Plasma anota aparte (en kdedefaults) lo que pide cada tema global, y lo que
uno no dice, como la letra en los de KDE, se queda con lo del anterior. Los de Andromeda lo dicen todo.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import re
from pathlib import Path

from . import comun, temas

COLOR = ("ColorScheme", "ColorSchemeHash", "AccentColor", "LastUsedCustomAccentColor", "accentColorFromWallpaper")
CLAVES = (
    ("kdeglobals", "General", COLOR),
    ("kdeglobals", "General", ("font", "fixed", "menuFont", "toolBarFont", "smallestReadableFont")),
    ("kdeglobals", "WM", ("activeFont",)),
    ("kdeglobals", "Icons", ("Theme",)),
    ("kdeglobals", "KDE", ("widgetStyle",)),
    ("kcminputrc", "Mouse", ("cursorTheme",)),
    ("plasmarc", "Theme", ("name",)),
    ("kwinrc", "org.kde.kdecoration2", ("library", "theme", "BorderSize", "BorderSizeAuto")),
    ("ksplashrc", "KSplash", ("Theme", "Engine")),
)
DE_COLORES = re.compile(r"\[(Colors:.+|ColorEffects:.+|WM)\]")
# Los que se comparan con la hoja del tema: los «[Colors:Header][Inactive]» los saca Plasma de otro grupo.
DE_LA_HOJA = re.compile(r"\[Colors:[^\]]+\]")
# Los que Plasma sabe poner con todo y avisarles a las apps abiertas.
HERRAMIENTAS = {
    ("kdeglobals", "Icons", "Theme"): "/usr/libexec/plasma-changeicons",
    ("kcminputrc", "Mouse", "cursorTheme"): "plasma-apply-cursortheme",
    ("plasmarc", "Theme", "name"): "plasma-apply-desktoptheme",
}


def ruta():
    return comun.carpeta_estado() / "cubo-retoques.json"


def _de_andromeda(paquete):
    return next((x for x in temas.lista() if x["global"] == paquete), None)


# ── Leer los ajustes de KDE ──────────────────────────────────────────────────
def _grupos(archivo):
    """{"[Grupo]": [renglones]} de un archivo de ajustes, tal como están escritos."""
    grupos, este = {}, None
    try:
        lineas = Path(archivo).read_text(encoding="utf-8", errors="surrogateescape").splitlines()
    except OSError:
        return grupos
    for linea in lineas:
        if linea.startswith("["):
            este = grupos.setdefault(linea.strip(), [])
        elif este is not None and linea.strip():
            este.append(linea)
    return grupos


def _valores(renglones):
    """{clave: valor}. Las que KDE anotó como borradas («clave[$d]») no cuentan."""
    escapes = {"s": " ", "t": "\t", "n": "\n", "r": "\r"}
    pares = (r.partition("=") for r in renglones or ())
    return {k.strip(): re.sub(r"\\(.)", lambda m: escapes.get(m[1], m[1]), v) for k, igual, v in pares if igual}


def _hoja(esquema):
    """Los colores de un esquema, como vienen en su archivo."""
    datos = Path(comun.carpeta_datos()).parent
    for carpeta in (datos, Path("/usr/share")):
        grupos = _grupos(carpeta / "color-schemes" / f"{esquema}.colors")
        if grupos:
            return grupos
    return {}


# ── Guardar y devolver ───────────────────────────────────────────────────────
def mirar(paquete):
    """Los que hay ahora, con ese tema puesto."""
    casa = temas.config()
    hay = {a: _grupos(casa / a) for a in dict.fromkeys(a for a, _, _ in CLAVES)}
    ajustes = [[a, g, c, v] for a, g, claves in CLAVES for c, v in _valores(hay[a].get(f"[{g}]")).items() if c in claves]
    # Lo que ponemos nosotros con cada tema no es de la persona: el estilo de las apps y el grueso de los marcos.
    borde = ((_de_andromeda(paquete) or {}).get("marco") or {}).get("BorderSize")
    grueso = next((v for _, _, c, v in ajustes if c == "BorderSize"), borde)
    ajustes = [x for x in ajustes if not (x[2] == "widgetStyle" and x[3].startswith("kvantum")) and not (x[2].startswith("BorderSize") and borde and grueso == borde)]
    # De los colores, si no son los de la hoja del tema.
    puestos = {g: r for g, r in hay["kdeglobals"].items() if DE_COLORES.fullmatch(g)}
    hoja = _hoja(_valores(_grupos(casa / "kdedefaults" / "kdeglobals").get("[General]")).get("ColorScheme", ""))
    distintos = any(_valores(puestos.get(g)).get(k) != v for g, r in hoja.items() if DE_LA_HOJA.fullmatch(g) for k, v in _valores(r).items())
    if not distintos and not any(x[2] in COLOR and x[2] != "ColorSchemeHash" for x in ajustes):
        ajustes, puestos = [x for x in ajustes if x[2] not in COLOR], {}
    fabrica = {} if _de_andromeda(paquete) else {f.name: f.read_text(encoding="utf-8", errors="surrogateescape") for f in sorted((casa / "kdedefaults").glob("*")) if f.is_file()}
    return {"ajustes": ajustes, "colores": puestos, "fabrica": fabrica}


def guardar(paquete):
    """Al dejar un tema: apunta sus retoques, u olvida los que ya no tenga."""
    todos = comun.leer_json(ruta(), {})
    todos = todos if isinstance(todos, dict) else {}
    ahora = mirar(paquete)
    if any(ahora.values()):
        todos[paquete] = ahora
    elif not todos.pop(paquete, None):
        return
    comun.escribir_json(ruta(), todos)


def devolver(paquete):
    """Al regresar a un tema, recién puesto: lo que la persona le había cambiado."""
    todos = comun.leer_json(ruta(), {})
    suyos = todos.get(paquete) if isinstance(todos, dict) else None
    if not suyos:
        return False
    for nombre, texto in suyos.get("fabrica", {}).items():
        (temas.config() / "kdedefaults" / Path(nombre).name).write_text(texto, encoding="utf-8", errors="surrogateescape")
    if suyos["colores"]:
        _poner_colores(suyos["colores"])
    for archivo, grupo, clave, valor in suyos["ajustes"]:
        herramienta = HERRAMIENTAS.get((archivo, grupo, clave))
        hecho = herramienta and temas._corre(herramienta, valor)
        if not hecho or hecho.returncode:  # las que no tienen herramienta, y la que la suya no haya podido poner
            temas._escribir(archivo, grupo, clave, valor)
    # Para que lo estrenen las apps abiertas: los colores (0) y el estilo (2); la letra va por su cuenta.
    for que in ("0", "2"):
        temas._corre("busctl", "--user", "--no-pager", "emit", "/KGlobalSettings", "org.kde.KGlobalSettings", "notifyChange", "ii", que, "0")
    temas._corre("busctl", "--user", "--no-pager", "emit", "/KDEPlatformTheme", "org.kde.KDEPlatformTheme", "refreshFonts")
    temas._corre("busctl", "--user", "--no-pager", "call", "org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure")
    return True


def _poner_colores(grupos):
    """Los grupos de colores, tal como estaban, en lugar de los del tema. Lo demás del archivo no se toca."""
    archivo = temas.config() / "kdeglobals"
    try:
        lineas, modo = archivo.read_text(encoding="utf-8", errors="surrogateescape").splitlines(), archivo.stat().st_mode & 0o777
    except OSError:
        lineas, modo = [], 0o600
    quedan, sale = [], False
    for linea in lineas:
        if linea.startswith("["):
            sale = bool(DE_COLORES.fullmatch(linea.strip()))
        if not sale:
            quedan.append(linea)
    for grupo, renglones in grupos.items():
        quedan += ["", grupo, *renglones]
    nuevo = archivo.with_name(".kdeglobals.andromeda")
    nuevo.write_text("\n".join(quedan) + "\n", encoding="utf-8", errors="surrogateescape")
    nuevo.chmod(modo)
    nuevo.replace(archivo)
