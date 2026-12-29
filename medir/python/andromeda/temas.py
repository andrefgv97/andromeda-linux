"""Los temas de Andromeda: cuáles hay, cuál está puesto y todo lo que cambia con cada uno.

Un tema es un tema global de Plasma (Ajustes → Colores y temas → Tema global) y lo que esos temas no
saben cambiar: el estilo de las apps, el fondo con su lámpara o su galaxia, la terminal, los
sonidos, el grueso de los marcos y el alto del dock. De lo primero se encarga Plasma; de lo demás,
seguir(), que corre sola cada vez que alguien elige un tema, desde donde sea
(andromeda-tema.path vigila lo que Plasma anota).

Lo que la persona haya puesto a su gusto no se toca: su foto de fondo, un dock de otro tamaño o un
perfil de terminal propio se quedan como están.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import contextlib
import fcntl
import functools
import json
import os
import re
import subprocess
from pathlib import Path

from . import comun, fondos
from .comun import t

CARPETA = Path(os.environ.get("ANDROMEDA_TEMAS", "/usr/share/andromeda/temas"))
DE_FABRICA = "cosmico"
# Los fondos que son de Andromeda: solo esos se cambian solos.
FONDO_NUESTRO = re.compile(r"^org\.andromeda\.")
FOTO_NUESTRA = re.compile(r"/wallpapers/Andromeda[A-Za-z]*(/|$)")


def config():
    return Path(os.environ.get("XDG_CONFIG_HOME") or comun.casa() / ".config")


# ── Los temas ────────────────────────────────────────────────────────────────
def lista():
    """Todos, el de fábrica primero."""
    try:
        return list(_leidos(CARPETA, CARPETA.stat().st_mtime_ns))
    except OSError:
        return []


@functools.lru_cache(maxsize=2)
def _leidos(carpeta, _cuando):
    """Vienen con el sistema: se leen una vez, y otra solo si la carpeta cambió. No los modifiques."""
    temas = [comun.leer_json(f) for f in carpeta.glob("*.json")]
    return tuple(sorted((x for x in temas if x), key=lambda x: (x["id"] != DE_FABRICA, x.get("orden", 50), x["id"])))


def buscar(nombre):
    """El tema que se pidió por su nombre, en español o inglés, aunque venga a medias."""
    limpio = _llano(nombre)
    todos = lista()
    for tema in todos:
        if limpio in (tema["id"], *(_llano(x) for x in (*tema["corto"].values(), *tema["nombre"].values(), tema["global"]))):
            return tema
    for tema in todos:
        if limpio and any(p.startswith(limpio) for n in tema["nombre"].values() for p in _llano(n).split()):
            return tema
    return None


def _llano(texto):
    cambios = str.maketrans("áéíóúüñ", "aeiouun")
    return re.sub(r"\s+", " ", str(texto).lower().translate(cambios).replace("andromeda ", "")).strip()


def paquete():
    """El tema global que Plasma tiene puesto, sea de quien sea."""
    try:
        suyo = (config() / "kdedefaults" / "package").read_text(encoding="utf-8").strip()
    except OSError:
        suyo = ""
    return suyo or _leer("kdeglobals", "KDE", "LookAndFeelPackage")


def puesto():
    """El id del tema global que Plasma tiene puesto si es de Andromeda; None si es de alguien más."""
    suyo = paquete()
    return next((tema["id"] for tema in lista() if tema["global"] == suyo), None)


# ── Los archivos de ajustes de Plasma ────────────────────────────────────────
def _corre(*orden, espera=20):
    try:
        return subprocess.run([str(o) for o in orden], capture_output=True, text=True, timeout=espera, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return None


def _grupos(grupo):
    return [x for g in ([grupo] if isinstance(grupo, str) else grupo) for x in ("--group", g)]


def _leer(archivo, grupo, clave):
    r = _corre("kreadconfig6", "--file", archivo, *_grupos(grupo), "--key", clave)
    return r.stdout.strip() if r and r.returncode == 0 else ""


def _escribir(archivo, grupo, clave, valor, avisa=True):
    """Pone un valor en los ajustes de la persona, o lo quita (None) para que mande el de fábrica."""
    if valor is None:
        return quitar(archivo, grupo, clave, avisa)
    orden = ["kwriteconfig6", "--file", archivo, *_grupos(grupo), "--key", clave]
    if avisa:
        orden.append("--notify")
    orden += ["--type", "bool", "true" if valor else "false"] if isinstance(valor, bool) else ["--", str(valor)]
    return _corre(*orden)


def quitar(archivo, grupo, clave, avisa=True, solo_borrados=False):
    """Quita un ajuste de la persona para que vuelva a mandar el de fábrica.

    «kwriteconfig6 --delete» no sirve para esto: si el ajuste tiene un valor de fábrica, lo anota como
    borrado («clave[$d]») y la app se queda sin el de la persona y sin el de fábrica. Con
    `solo_borrados` se quita nada más esa anotación.
    """
    ruta = config() / archivo                       # con una ruta completa, es esa ruta
    grupos = [grupo] if isinstance(grupo, str) else list(grupo)
    cabecera = "".join(f"[{g}]" for g in grupos)
    renglon = re.compile(rf"{re.escape(clave)}" + (r"\[\$d\]$" if solo_borrados else r"(\[\$\w+\])*\s*(=|$)"))
    try:
        lineas = ruta.read_text(encoding="utf-8").splitlines(keepends=True)
    except OSError:
        return False
    quedan, dentro = [], False
    for linea in lineas:
        if linea.startswith("["):
            dentro = linea.strip() == cabecera
        elif dentro and renglon.match(linea.strip()):
            continue
        quedan.append(linea)
    if len(quedan) == len(lineas):
        return False
    nuevo = ruta.with_name(f".{ruta.name}.andromeda")
    try:
        nuevo.write_text("".join(quedan), encoding="utf-8")
        nuevo.chmod(ruta.stat().st_mode & 0o777)
        nuevo.replace(ruta)
    except OSError:
        return False
    if avisa:
        # El mismo aviso que manda KConfig: {grupo: [clave]}, con las letras de la clave una por una.
        letras = clave.encode()
        _corre("busctl", "--user", "--no-pager", "emit", f"/{ruta.name}", "org.kde.kconfig.notify", "ConfigChanged", "a{saay}",
               "1", "\x1d".join(grupos), "1", str(len(letras)), *(str(x) for x in letras))
    return True


def sanar():
    """Las cuentas que venían de Bazzite se quedaron con la letra de KDE: al darles el tema por primera
    vez, sus ajustes viejos se quitaron con «--delete» y quedaron anotados como borrados."""
    for grupo, claves in (("General", ("font", "menuFont", "toolBarFont", "smallestReadableFont", "AccentColor")), ("WM", ("activeFont",)), ("Sounds", ("Theme",))):
        for clave in claves:
            quitar("kdeglobals", grupo, clave, solo_borrados=True)


def estrenar():
    """El cósmico se dibujaba con las piezas de KDE hasta que tuvo las suyas, de cristal. Quien lo tenga
    tal como salió de fábrica las estrena; si cambió los íconos, los marcos o los colores, no se toca."""
    def es(archivo, grupo, clave, *valores):
        return _leer(archivo, grupo, clave).lower() in valores
    if puesto() != DE_FABRICA or not (
            es("kdeglobals", "KDE", "widgetStyle", "breeze", "") and es("kdeglobals", "General", "ColorScheme", "andromedacosmico") and es("kdeglobals", "Icons", "Theme", "breeze-dark")
            and es("plasmarc", "Theme", "name", "default", "") and es("kwinrc", "org.kde.kdecoration2", "theme", "breeze", "")):
        return False
    return poner(buscar(DE_FABRICA))


# ── Cambiar de tema ──────────────────────────────────────────────────────────
motivo = []                     # lo que dijo Plasma si no pudo


def poner(tema, fondo=None):
    """Pone un tema completo. `fondo`: True cambia el fondo aunque sea una foto propia; False no lo toca."""
    with _turno():
        r = _corre("plasma-apply-lookandfeel", "--apply", tema["global"], espera=60)
        if not r or r.returncode != 0:
            dice = [x.strip() for x in (f"{r.stdout}\n{r.stderr}" if r else "").splitlines() if x.strip()]
            motivo.append(dice[-1] if dice else f"plasma-apply-lookandfeel: {r.returncode if r else '?'}")
            return False
        return _seguir(True, fondo)


def poner_fondo(ident):
    """Pone ese fondo aquí, en la pantalla de bloqueo si lleva uno nuestro, y el tema puesto se acuerda de él."""
    if not fondos.poner(ident):
        return False
    tema = next((x for x in lista() if x["id"] == puesto()), None)
    if tema:
        fondos.elegir(tema["id"], ident)
        _bloqueo(tema)
    return True


def seguir():
    """Pone al día lo que Plasma no cambia por su cuenta. Si ya está al día, no hace nada."""
    with _turno():
        return _seguir(False, None)


@contextlib.contextmanager
def _turno():
    """Un cambio a la vez: cuando poner() cambia el tema, Plasma lo anota y despierta también a seguir()."""
    carpeta = comun.carpeta_estado()
    carpeta.mkdir(parents=True, exist_ok=True)
    with open(carpeta / "tema.turno", "w", encoding="utf-8") as archivo:
        fcntl.flock(archivo, fcntl.LOCK_EX)
        yield


def _seguir(forzar, fondo):
    ident = puesto()
    marca = comun.carpeta_estado() / "tema-puesto.json"
    antes = comun.leer_json(marca, {})
    if not forzar and antes.get("id", DE_FABRICA) == (ident or "otro"):
        return True
    tema = next((x for x in lista() if x["id"] == ident), None)
    if not tema and antes.get("id", "otro") == "otro":
        # Usa un tema ajeno y nunca tuvo uno nuestro: aquí no hay nada que deshacer.
        comun.escribir_json(marca, {"id": "otro"})
        return True
    _apps(tema)
    _marcos(tema)
    _sonidos(tema)
    _terminal(tema)
    if tema:
        _escritorio(tema, fondo, antes.get("id", ""))
        _bloqueo(tema)
    comun.escribir_json(marca, {"id": ident or "otro"})
    return True


def _apps(tema):
    """El estilo de los botones, las listas y los menús de las apps (Kvantum)."""
    if not tema or not tema.get("kvantum"):
        return
    ruta = config() / "Kvantum" / "kvantum.kvconfig"
    texto = ""
    try:
        texto = ruta.read_text(encoding="utf-8")
    except OSError:
        pass
    nuevo = f"theme={tema['kvantum']}"
    if re.search(r"(?m)^theme=.*$", texto):
        texto = re.sub(r"(?m)^theme=.*$", nuevo, texto)
    elif "[General]" in texto:
        texto = texto.replace("[General]", f"[General]\n{nuevo}", 1)
    else:
        texto = f"[General]\n{nuevo}\n" + texto
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")
    # Las apps abiertas solo se vuelven a vestir si el estilo cambia de nombre. Kvantum responde a
    # dos: con cambiar del uno al otro, todas estrenan el tema al momento.
    actual = _leer("kdeglobals", "KDE", "widgetStyle").lower()
    _escribir("kdeglobals", "KDE", "widgetStyle", "kvantum-dark" if actual == "kvantum" else "kvantum")
    _corre("busctl", "--user", "--no-pager", "emit", "/KGlobalSettings", "org.kde.KGlobalSettings", "notifyChange", "ii", "2", "0")


def _marcos(tema):
    """El grueso del marco de las ventanas: el que pide el tema, o el de siempre."""
    borde = tema["marco"].get("BorderSize") if tema and tema.get("marco") else None
    grupo = "org.kde.kdecoration2"
    if borde:
        _escribir("kwinrc", grupo, "BorderSizeAuto", False)
        _escribir("kwinrc", grupo, "BorderSize", borde)
    else:
        for clave in ("BorderSizeAuto", "BorderSize"):
            _escribir("kwinrc", grupo, clave, None)
        # Plasma guarda aparte lo que pidió el último tema, y un tema ajeno puede no decir nada del borde.
        if not tema:
            quitar("kdedefaults/kwinrc", grupo, "BorderSize", avisa=False)
    _corre("busctl", "--user", "--no-pager", "call", "org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure")


def _sonidos(tema):
    actual = _leer("kdeglobals", "Sounds", "Theme")
    nuestros = {x["sonidos"] for x in lista()} | {""}
    if actual not in nuestros:
        return                                  # eligió otros sonidos: son suyos
    quiere = tema["sonidos"] if tema else None
    if quiere == "andromeda-cosmico":
        quiere = None                           # es el de fábrica
    _escribir("kdeglobals", "Sounds", "Theme", quiere)


def _terminal(tema):
    """El perfil de Konsole, también en las ventanas abiertas."""
    nuestros = {f"{x['terminal']}.profile" for x in lista() if x.get("terminal")} | {""}
    actual = _leer("konsolerc", "Desktop Entry", "DefaultProfile")
    if actual not in nuestros:
        return
    perfil = tema.get("terminal") if tema else None
    # El de fábrica no se anota: así, al volver a él no queda rastro.
    propio = perfil and tema["id"] != DE_FABRICA
    _escribir("konsolerc", "Desktop Entry", "DefaultProfile", f"{perfil}.profile" if propio else None)
    if not perfil:
        return
    r = _corre("busctl", "--user", "--no-pager", "--json=short", "call", "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListNames")
    try:
        nombres = json.loads(r.stdout)["data"][0]
    except (AttributeError, ValueError, KeyError, IndexError):
        return
    for bus in (n for n in nombres if n.startswith("org.kde.konsole")):
        arbol = _corre("busctl", "--user", "--no-pager", "--list", "tree", bus)
        for sesion in re.findall(r"^/Sessions/\d+$", arbol.stdout if arbol else "", re.MULTILINE):
            _corre("busctl", "--user", "--no-pager", "call", bus, sesion, "org.kde.konsole.Session", "setProfile", "s", nombre_perfil(perfil))


def nombre_perfil(archivo):
    """AndromedaLino → «Andromeda Lino», como se llama adentro."""
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", archivo)


def fondo_de(tema):
    """{plugin, ajustes} del fondo que lleva ese tema: el que le eligieron, o el suyo."""
    este = fondos.elegido(tema["id"])
    return fondos.ajustes(este["id"]) if este else {k: tema["fondo"][k] for k in ("plugin", "ajustes")}


GUION = """
var tema = %s, forzar = %s, tocar = %s, antes = "";
var nuestro = /^org\\.andromeda\\./, foto = /\\/wallpapers\\/Andromeda[A-Za-z]*(\\/|$)/;
// Solo el escritorio donde estás: las caras propias del Cubo son otras Actividades, cada una con su fondo.
var d = desktopsForActivity(currentActivity());
if (!d.length) d = desktops();
for (var i = 0; tocar && i < d.length; ++i) {
    var p = d[i].wallpaperPlugin, suya = false;
    if (!nuestro.test(p)) {
        d[i].currentConfigGroup = ["Wallpaper", p, "General"];
        var imagen = String(d[i].readConfig("Image", ""));
        suya = p !== "org.kde.image" || (imagen !== "" && !foto.test(imagen));
    }
    if (suya && !forzar) continue;
    if (p === tema.fondo.plugin) {
        d[i].currentConfigGroup = ["Wallpaper", p, "General"];
        antes = antes || String(d[i].readConfig("Escena", ""));
        if (tema.mismo) continue;
    }
    d[i].wallpaperPlugin = tema.fondo.plugin;
    d[i].currentConfigGroup = ["Wallpaper", tema.fondo.plugin, "General"];
    for (var k in tema.fondo.ajustes) d[i].writeConfig(k, tema.fondo.ajustes[k]);
    d[i].reloadConfig();
}
var b = panels();
for (var j = 0; j < b.length; ++j) {
    // El dock es el nuestro si flota abajo y mide lo que mide en alguno de los temas, o lo que le
    // dio el diseño de Andromeda cósmico (3.4 unidades de Plasma, que salen del tamaño de la letra).
    if (b[j].location !== "bottom" || !b[j].floating) continue;
    var medida = false;
    for (var u = 13; u <= 26; ++u) medida = medida || b[j].height === 2 * Math.round(u * 3.4 / 2);
    for (var m = 0; m < tema.docks.length; ++m) medida = medida || b[j].height === alto(tema.docks[m]);
    if (medida) b[j].height = alto(tema.dock);
}
// En puntos; crece si la letra del sistema es más grande que la de fábrica.
function alto(n) { return 2 * Math.round(n * Math.max(1, gridUnit / 18) / 2); }
print(antes);
"""


def _escritorio(tema, fondo, antes=""):
    """El fondo y el alto del dock, si siguen siendo los nuestros. El tema que se va se acuerda del fondo que
    tenía, aunque lo hayan elegido en los ajustes de Plasma."""
    mismo = antes == tema["id"]
    datos = {"fondo": fondo_de(tema), "mismo": mismo, "dock": tema["dock"], "docks": sorted({x["dock"] for x in lista()})}
    tenia = fondos.plasma(GUION % (json.dumps(datos), json.dumps(fondo is True), json.dumps(fondo is not False)))
    if tenia and fondos.hay(tenia.strip()):
        fondos.elegir(antes, tenia.strip())


def _bloqueo(tema):
    """La pantalla de bloqueo lleva el mismo fondo vivo que el escritorio, si no eligieron otro."""
    foto = ["Greeter", "Wallpaper", "org.kde.image", "General"]
    plugin, imagen = _leer("kscreenlockerrc", "Greeter", "WallpaperPlugin"), _leer("kscreenlockerrc", foto, "Image")
    if plugin and plugin != "org.kde.image" and not FONDO_NUESTRO.search(plugin) or imagen and not FOTO_NUESTRA.search(imagen):
        return
    fondo = fondo_de(tema)
    de_fabrica = tema["id"] == DE_FABRICA and fondo == {k: tema["fondo"][k] for k in ("plugin", "ajustes")}
    _escribir("kscreenlockerrc", "Greeter", "WallpaperPlugin", None if de_fabrica else fondo["plugin"], avisa=False)
    for clave, valor in fondo["ajustes"].items():
        _escribir("kscreenlockerrc", ["Greeter", "Wallpaper", fondo["plugin"], "General"], clave, valor, avisa=False)
    _escribir("kscreenlockerrc", foto, "Image", None, avisa=False)          # la fija que ponían las primeras versiones


# ── En palabras ──────────────────────────────────────────────────────────────
def nombre(tema):
    return tema["nombre"][t("es", "en")]


def resumen():
    """Lo que necesitan Despegue y el comando: los temas y cuál está puesto."""
    actual = puesto()
    return {"puesto": actual, "temas": [
        {k: x.get(k) for k in ("id", "corto", "nombre", "descripcion", "global", "letras", "fondo")}
        | {"puesto": x["id"] == actual, "fondos": [{"id": f["id"], "nombre": f["nombre"], "vista": fondos.foto(f["id"])} for f in fondos.del_tema(x["id"])]} for x in lista()]}
