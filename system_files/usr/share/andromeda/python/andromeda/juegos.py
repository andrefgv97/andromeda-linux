"""Los juegos que hay en el equipo, para la pared de teles del Cubo.

De dónde salen:

  Steam     los instalados (sus appmanifest) y los que se añadieron a mano (shortcuts.vdf), con las
            imágenes que Steam ya bajó. Las que tú le hayas puesto van primero
  Lutris    los de su base de datos, con sus portadas
  el menú   las apps que dicen ser un juego y no vienen de los dos de arriba

Solo se lee lo que ya está en el disco: no se busca nada en internet ni se le pregunta a Steam.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import re
import sqlite3
import struct
import unicodedata
from pathlib import Path

from . import comun, constelaciones

# Dónde vive Steam y con qué app del menú se abre: el del sistema y el de Flatpak.
STEAM = ((".local/share/Steam", "steam"), (".steam/steam", "steam"), (".var/app/com.valvesoftware.Steam/.local/share/Steam", "com.valvesoftware.Steam"))
LUTRIS = ((".local/share/lutris", "net.lutris.Lutris"), (".var/app/net.lutris.Lutris/data/lutris", "net.lutris.Lutris"))
# Lo que Steam instala para que otros juegos corran.
HERRAMIENTAS = re.compile(r"^(Proton\b|Steam Linux Runtime|Steamworks|SteamVR$|Steam Controller|Steam Audio)", re.IGNORECASE)
# Las que no son un juego, sino de donde salen: van al final.
TIENDAS = {"steam", "com.valvesoftware.Steam", "net.lutris.Lutris", "com.heroicgameslauncher.hgl", "org.prismlauncher.PrismLauncher", "com.usebottles.bottles"}
REPETIDAS = {"bazzite-steam-bpm", "andromeda-juegos"}      # otra entrada de Steam, y esta misma pared
# Las imágenes de un juego en la biblioteca de Steam: «heroe» es la panorámica, «logo» su nombre dibujado.
ARTE = {"heroe": ("library_hero", "_hero"), "logo": ("logo", "_logo"), "cabeza": ("header", ""), "cartel": ("library_600x900", "p")}


# ── Los archivos de Valve ────────────────────────────────────────────────────
def vdf(texto):
    """Un .vdf o .acf de texto: «"clave" "valor"» y «"clave" { … }». Las claves, en minúsculas."""
    raiz = actual = {}
    pila, clave = [], None
    for cadena, llave in re.findall(r'"((?:[^"\\]|\\.)*)"|([{}])', texto):
        if llave == "{":
            if clave is None:
                break
            pila.append(actual)
            actual[clave] = actual = {}
            clave = None
        elif llave == "}":
            if not pila:
                break
            actual, clave = pila.pop(), None
        elif clave is None:
            clave = cadena.lower()
        else:
            actual[clave] = re.sub(r"\\(.)", r"\1", cadena)
            clave = None
    return raiz


def vdf_binario(datos):
    """El de shortcuts.vdf: un byte dice qué sigue (0 una sección, 1 un texto, 2 un número, 8 se acabó)."""
    lugar = 0

    def texto():
        nonlocal lugar
        fin = datos.index(b"\0", lugar)
        valor, lugar = datos[lugar:fin].decode("utf-8", "replace"), fin + 1
        return valor

    def seccion(hondo=0):
        nonlocal lugar
        sale = {}
        while lugar < len(datos) and hondo < 12:
            tipo = datos[lugar]
            lugar += 1
            if tipo == 8:
                break
            clave = texto().lower()
            if tipo == 0:
                sale[clave] = seccion(hondo + 1)
            elif tipo == 1:
                sale[clave] = texto()
            elif tipo == 2:
                sale[clave], lugar = struct.unpack_from("<I", datos, lugar)[0], lugar + 4
            else:
                raise ValueError(tipo)
        return sale
    try:
        return seccion()
    except (ValueError, struct.error):
        return {}


def _lee(ruta):
    try:
        return vdf(ruta.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return {}


def _seccion(datos, clave):
    """Lo que hay adentro de esa clave; nada, si el archivo está roto y ahí no hay una sección."""
    adentro = datos.get(clave)
    return adentro if isinstance(adentro, dict) else {}


def _entero(valor):
    return int(valor) if str(valor).isdigit() else 0


# ── Steam ────────────────────────────────────────────────────────────────────
def _arte_steam(raiz, ident):
    """{«heroe»: ruta, …} de un juego. Steam ha cambiado de acomodo: una carpeta por juego, o todo junto."""
    sale = {}
    propias = [c for c in raiz.glob("userdata/*/config/grid") if c.is_dir()]
    for cual, (suya, tuya) in ARTE.items():
        for carpeta in propias:
            for tipo in ("png", "jpg", "jpeg", "webp"):
                if (ruta := carpeta / f"{ident}{tuya}.{tipo}").is_file():
                    sale.setdefault(cual, str(ruta))
        if cual in sale:
            continue
        cache = raiz / "appcache/librarycache"
        candidatas = [*sorted((cache / ident).rglob(f"{suya}.*")), *sorted((cache / ident).rglob(f"library_{suya}.*")), *sorted(cache.glob(f"{ident}_{suya}.*")), *sorted(cache.glob(f"{ident}_library_{suya}.*"))]
        buena = next((c for c in candidatas if c.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and c.is_file()), None)
        if buena:
            sale[cual] = str(buena)
    return sale


def de_steam():
    vistas = set()
    for relativa, app in STEAM:
        raiz = comun.casa() / relativa
        if not (raiz / "steamapps").is_dir() or raiz.resolve() in vistas:
            continue
        vistas.add(raiz.resolve())
        otras = _seccion(_lee(raiz / "steamapps/libraryfolders.vdf"), "libraryfolders")
        bibliotecas = [raiz, *(Path(d["path"]) for d in otras.values() if isinstance(d, dict) and isinstance(d.get("path"), str))]
        for biblioteca in {b.resolve(): b for b in bibliotecas}.values():
            for archivo in sorted((biblioteca / "steamapps").glob("appmanifest_*.acf")):
                estado = _seccion(_lee(archivo), "appstate")
                ident, nombre = str(estado.get("appid", "")), str(estado.get("name", "")).strip()
                if ident.isdigit() and nombre and _entero(estado.get("stateflags")) & 4 and not HERRAMIENTAS.match(nombre):
                    yield {"id": f"steam:{ident}", "nombre": nombre, "app": app, "url": f"steam://rungameid/{ident}", "jugado": _entero(estado.get("lastplayed")), "arte": _arte_steam(raiz, ident)}
        for archivo in raiz.glob("userdata/*/config/shortcuts.vdf"):
            try:
                juegos = _seccion(vdf_binario(archivo.read_bytes()), "shortcuts")
            except OSError:
                continue
            for juego in juegos.values():
                if not isinstance(juego, dict):
                    continue
                nombre, ident = str(juego.get("appname", "")).strip(), juego.get("appid", 0)
                if nombre and isinstance(ident, int) and ident and not juego.get("ishidden"):
                    # Así llama Steam a los que no son suyos.
                    yield {"id": f"steam:{ident}", "nombre": nombre, "app": app, "url": f"steam://rungameid/{ident << 32 | 0x02000000}", "jugado": _entero(juego.get("lastplaytime")), "arte": _arte_steam(raiz, str(ident)), "exe": str(juego.get("exe", ""))}


# ── Lutris ───────────────────────────────────────────────────────────────────
def de_lutris():
    for relativa, app in LUTRIS:
        raiz = comun.casa() / relativa
        base = raiz / "pga.db"
        if not base.is_file():
            continue
        try:
            conexion = sqlite3.connect(f"{base.resolve().as_uri()}?mode=ro", uri=True, timeout=2)
            try:
                columnas = {f[1] for f in conexion.execute("PRAGMA table_info(games)")}
                filas = conexion.execute(f"SELECT id, name, slug, {'lastplayed' if 'lastplayed' in columnas else '0'}, {'runner' if 'runner' in columnas else 'NULL'} FROM games WHERE installed = 1"
                                         + (" AND COALESCE(hidden, 0) = 0" if "hidden" in columnas else "")).fetchall()
            finally:
                conexion.close()
        except sqlite3.Error:
            continue
        for ident, nombre, apodo, jugado, corredor in filas:
            if not nombre or corredor == "steam":        # esos ya salieron
                continue
            arte = {}
            for cual, carpeta in (("cartel", "coverart"), ("cabeza", "banners")):
                ruta = next((r for tipo in ("jpg", "png", "webp") if (r := raiz / carpeta / f"{apodo}.{tipo}").is_file()), None)
                if ruta:
                    arte[cual] = str(ruta)
            yield {"id": f"lutris:{ident}", "nombre": str(nombre).strip(), "app": app, "url": f"lutris:rungameid/{ident}", "jugado": _entero(jugado), "arte": arte, "apodo": str(apodo)}


# ── El menú de apps ──────────────────────────────────────────────────────────
def del_menu(ya, menu=None):
    """Las apps que son juegos. Las que solo abren uno de Steam o de Lutris ya salieron con ellos."""
    urls, apodos = {j["url"] for j in ya}, {j["apodo"] for j in ya if j.get("apodo")}
    for app in (menu or constelaciones.Menu()).apps.values():
        if "Game" not in app["categorias"] or app["oculta"] or app["id"] in REPETIDAS:
            continue
        de = re.search(r"(steam://rungameid/\d+|lutris:rungame(?:id)?/[\w-]+)", app["orden"])
        if de and (de[1] in urls or de[1].rsplit("/", 1)[-1] in apodos):
            continue
        yield {"id": f"app:{app['id']}", "nombre": app["nombre"], "app": app["id"], "url": "", "jugado": 0, "arte": {}, "icono": app["icono"], "tienda": app["id"] in TIENDAS}


# ── Todo junto ───────────────────────────────────────────────────────────────
def lista(ajustes, menu=None):
    """Los juegos en orden: el de la tele grande, los que jugaste hace poco, los demás por su nombre y, al final, las tiendas."""
    juegos = {j["id"]: j for j in (*de_steam(), *de_lutris())}
    juegos |= {j["id"]: j for j in del_menu(juegos.values(), menu)}
    jugados = ajustes.get("jugados") or {}
    for j in juegos.values():
        j["jugado"] = max(j["jugado"], int(jugados.get(j["id"], 0) or 0))
        j.setdefault("tienda", False)
    orden = sorted(juegos.values(), key=lambda j: (j["id"] != ajustes.get("grande"), j["tienda"], -j["jugado"], unicodedata.normalize("NFKD", j["nombre"]).casefold()))
    return [{k: j[k] for k in ("id", "nombre", "jugado", "arte", "tienda")} | {"icono": j.get("icono", "")} for j in orden]


def orden_para(ident, menu=None):
    """Cómo se abre: siempre como lo abriría el menú, con su app."""
    juego = next((j for j in (*de_steam(), *de_lutris()) if j["id"] == ident), None)
    if juego:
        return ["kstart", "--application", juego["app"], "--url", juego["url"]]
    app = (menu or constelaciones.Menu()).apps.get(ident.removeprefix("app:")) if ident.startswith("app:") else None
    return ["kstart", "--application", app["id"]] if app and "Game" in app["categorias"] else None
