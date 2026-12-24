"""Los fondos vivos: cuáles hay, cuál lleva cada tema y cómo se pone uno.

El catálogo es el mismo que lee el escritorio (org.andromeda.vivos/contents/ui/fondos.js): tres por tema. Cada
tema se acuerda del que le elijas; si no le has elegido ninguno, lleva el primero:

    ~/.config/andromeda/fondos.json     {"consola": "oido"}

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import functools
import json
import os
import re
import subprocess
from pathlib import Path

from . import comun

PLUGIN = "org.andromeda.vivos"
CARPETA = Path(os.environ.get("ANDROMEDA_FONDOS", "/usr/share/plasma/wallpapers/org.andromeda.vivos/contents"))
# Los complementos de antes de que hubiera galería, y a qué fondo de hoy equivalen.
DE_ANTES = {
    ("org.andromeda.cosmos", ""): "galaxia", ("org.andromeda.lluvia", ""): "lluvia",
    ("org.andromeda.mesa", "lino"): "lino", ("org.andromeda.mesa", "metal"): "metal", ("org.andromeda.mesa", "papel"): "papel", ("org.andromeda.mesa", ""): "lino",
    ("org.andromeda.capas", "cristal"): "laminas", ("org.andromeda.capas", "consola"): "anillos", ("org.andromeda.capas", ""): "laminas",
    ("org.andromeda.capas", "mercury"): "sigilo", ("org.andromeda.capas", "mercuryclaro"): "sigilo-dia",
}
# Otras maneras de pedirlos en la terminal.
TAMBIEN = {"galaxy": "galaxia", "cosmos": "galaxia", "rain": "lluvia", "codigo": "lluvia", "matrix": "lluvia-verde", "xbox": "oido", "hole": "agujero", "negro": "agujero"}


# ── El catálogo ──────────────────────────────────────────────────────────────
def lista():
    try:
        ruta = CARPETA / "ui" / "fondos.js"
        return list(_leidos(ruta, ruta.stat().st_mtime_ns))
    except (OSError, ValueError):
        return []


@functools.lru_cache(maxsize=2)
def _leidos(ruta, _cuando):
    """Vienen con el sistema: se leen una vez, y otra solo si el archivo cambió. No los modifiques."""
    texto = ruta.read_text(encoding="utf-8")
    return tuple(json.loads(texto[texto.index("["):texto.index("\n];")] + "]"))


def hay(ident):
    return next((x for x in lista() if x["id"] == ident), None)


def del_tema(tema):
    return [x for x in lista() if x["tema"] == tema]


def nombre(fondo):
    return fondo["nombre"][comun.t("es", "en")]


def _llano(texto):
    return re.sub(r"[\s_-]+", " ", str(texto).lower().translate(str.maketrans("áéíóúüñ", "aeiouun"))).strip()


def buscar(texto, tema=""):
    """El que se pidió por su nombre, en español o inglés, aunque venga a medias. Primero, los del tema puesto."""
    pedido = _llano(texto)
    exacto = next((x for x in lista() if _llano(x["id"]) == pedido), None) or hay(TAMBIEN.get(pedido, ""))
    if exacto or not pedido:
        return exacto
    for sirve in (lambda n: n == pedido, lambda n: pedido in n):
        for x in sorted(lista(), key=lambda x: x["tema"] != tema):
            if any(sirve(_llano(n)) for n in x["nombre"].values()):
                return x
    return None


def foto(ident, chica=True):
    """Su imagen: la miniatura, o una del tamaño de una pantalla."""
    este = hay(ident)
    if not este:
        return ""
    if chica:
        ruta = CARPETA / "images" / "chicas" / f"{ident}.jpg"
    elif este["foto"]:
        carpeta = Path("/usr/share/wallpapers") / este["foto"] / "contents/images"
        ruta = next(iter([*carpeta.glob("1920x1080.*"), *sorted(carpeta.glob("*"))]), carpeta / "falta")
    else:
        ruta = CARPETA / "images" / "fijos" / f"{ident}.jpg"
    return ruta.as_uri() if ruta.is_file() else ""


def ajustes(ident):
    """Cómo se le dice a Plasma: {plugin, ajustes}."""
    return {"plugin": PLUGIN, "ajustes": {"Escena": ident}}


def equivale(plugin, suyos):
    """Qué fondo del catálogo es ese, según lo que Plasma tiene anotado; vacío, si no es de los nuestros."""
    if plugin == PLUGIN:
        return suyos.get("Escena") or "galaxia"
    return DE_ANTES.get((plugin, suyos.get("Material", ""))) or DE_ANTES.get((plugin, ""), "")


# ── El de cada tema ──────────────────────────────────────────────────────────
def _ruta():
    return comun.carpeta_config() / "fondos.json"


def elegidos():
    guardado = comun.leer_json(_ruta())
    return {k: v for k, v in guardado.items() if isinstance(v, str) and hay(v)} if isinstance(guardado, dict) else {}


def elegido(tema):
    """El que lleva ese tema: el que la persona le eligió, o el primero de los suyos."""
    suyos = del_tema(tema)
    return hay(elegidos().get(tema, "")) or (suyos[0] if suyos else None)


def elegir(tema, ident):
    """Se acuerda de él para la próxima vez que ese tema esté puesto."""
    if not tema or not hay(ident):
        return
    guardados, suyos = elegidos(), del_tema(tema)
    antes = dict(guardados)
    if suyos and suyos[0]["id"] == ident:
        guardados.pop(tema, None)               # es el de fábrica: no hace falta anotarlo
    else:
        guardados[tema] = ident
    if guardados != antes:
        comun.escribir_json(_ruta(), guardados)


# ── Hablar con el escritorio ─────────────────────────────────────────────────
def plasma(guion):
    """Corre un guion en el escritorio. Devuelve lo que imprimió, o None si no contestó."""
    try:
        r = subprocess.run(["busctl", "--user", "--no-pager", "--json=short", "call", "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell", "evaluateScript", "s", guion],
                           capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL)
        return json.loads(r.stdout)["data"][0] if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, IndexError):
        return None


PONER = """
var d = desktopsForActivity(currentActivity());
if (!d.length) d = desktops();
for (var i = 0; i < d.length; ++i) {
    d[i].wallpaperPlugin = %s;
    d[i].currentConfigGroup = ["Wallpaper", %s, "General"];
    d[i].writeConfig("Escena", %s);
    d[i].reloadConfig();
}
print("listo");
"""


def poner(ident):
    """Lo pone en el escritorio donde estás, en todas sus pantallas."""
    return bool(hay(ident)) and plasma(PONER % tuple(json.dumps(x) for x in (PLUGIN, PLUGIN, ident))) is not None


CUAL = """
var d = desktopsForActivity(currentActivity());
if (!d.length) d = desktops();
var plugin = d.length ? d[0].wallpaperPlugin : "", suyos = {};
if (plugin) {
    d[0].currentConfigGroup = ["Wallpaper", plugin, "General"];
    suyos = { Escena: String(d[0].readConfig("Escena", "")), Material: String(d[0].readConfig("Material", "")) };
}
print(JSON.stringify([plugin, suyos]));
"""


def puesto():
    """El que tiene ahora el escritorio, o vacío si es otra cosa (una foto tuya, un color)."""
    try:
        return equivale(*json.loads(plasma(CUAL)))
    except (TypeError, ValueError):
        return ""


MUDAR = """
var viejos = %s, plugin = %s, d = desktops(), n = 0;
for (var i = 0; i < d.length; ++i) {
    var p = d[i].wallpaperPlugin, van = {};
    if (!viejos[p]) continue;
    d[i].currentConfigGroup = ["Wallpaper", p, "General"];
    var material = String(d[i].readConfig("Material", ""));
    van.Escena = viejos[p][material] || viejos[p][""];
    ["Animacion", "Sigue", "Fugaces", "Noche", "PausarTapado", "PausarConBateria", "PausarSinAceleracion", "PausarEnEstudio"].forEach(function (k) {
        var v = String(d[i].readConfig(k, ""));
        if (v !== "") van[k] = v === "true";
    });
    // La lluvia de antes también se mueve sin tarjeta gráfica: quien la pidió así, se la queda.
    if (p === "org.andromeda.lluvia" && van.PausarSinAceleracion === false) continue;
    d[i].wallpaperPlugin = plugin;
    d[i].currentConfigGroup = ["Wallpaper", plugin, "General"];
    for (var k in van) d[i].writeConfig(k, van[k]);
    d[i].reloadConfig();
    ++n;
}
print(String(n));
"""


def mudar():
    """Los escritorios que tenían un fondo de antes pasan al mismo, ya en la galería. Se ve igual y ahora se puede
    elegir otro. Devuelve cuántos cambió, o None si Plasma no contestó."""
    viejos = {}
    for (plugin, material), ident in DE_ANTES.items():
        viejos.setdefault(plugin, {})[material] = ident
    dijo = plasma(MUDAR % (json.dumps(viejos), json.dumps(PLUGIN)))
    return int(dijo) if dijo and dijo.strip().isdigit() else None
