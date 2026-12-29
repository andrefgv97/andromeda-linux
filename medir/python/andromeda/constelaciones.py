"""Constelaciones: cada canción guarda su escritorio y vuelve como la dejaste.

Una constelación es una canción. Sus estrellas son las ventanas con que la trabajas: qué app, qué
archivo y en qué lugar de la pantalla. También guarda los cables entre tus programas de audio, la
tonalidad, si estabas en Modo Estudio y la nota que te dejaste para mañana. Los archivos no se
mueven ni se copian: solo se apunta cuáles son.

Aquí están las reglas y lo que se guarda; abrir y cerrar las ventanas lo hace constelacion_servicio.py.

    ~/.local/share/andromeda/constelaciones/orbita.json

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import mimetypes
import os
import re
import shlex
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlparse

from . import comun
from .cabinas import nombre_seguro
from .comun import t

NOMBRE_BUS = "org.andromedalinux.Constelacion"
OBJETO = "/org/andromedalinux/Constelacion"
UNIDAD = "andromeda-constelacion.service"

# Ventanas que no son de ninguna canción: las del escritorio y las nuestras.
AJENAS = re.compile(r"^(plasmashell|org\.kde\.plasma.*|org\.andromeda.*|andromeda-.*|systemsettings|org\.kde\.(systemsettings|spectacle|polkit.*|krunner|kwalletd.*|ksecretd|discover|kded.*)|"
                    r"xdg-desktop-portal.*|ksmserver.*|io\.github\.kolunmi\.Bazaar)$", re.IGNORECASE)
DE_MUSICA = {"Audio", "AudioVideo", "Midi", "Sequencer", "Recorder", "Music", "Mixer", "X-Jack", "AudioEditing", "X-AudioEditing", "X-MIDI"}
SOLO_OYEN = {"Player", "Video", "TV"}                  # un reproductor no es con lo que haces la canción
NOTA_TOPE = 600


class Fallo(Exception):
    """Algo que se le puede explicar a la persona, en los dos idiomas."""

    def __init__(self, es, en, clave="error"):
        super().__init__(t(es, en))
        self.clave = clave


# ── Guardarlas ───────────────────────────────────────────────────────────────
def carpeta():
    return comun.carpeta_datos() / "constelaciones"


def leer(nombre):
    datos = comun.leer_json(carpeta() / f"{nombre}.json") if re.fullmatch(r"[a-z0-9-]+", nombre or "") else None
    if not isinstance(datos, dict) or "titulo" not in datos:
        raise Fallo(f"No hay una constelación «{nombre}».", f"There is no constellation “{nombre}”.", "no-existe")
    return {"nombre": nombre, "carpeta": "", "estrellas": [], "cables": [], "nota": "", "nota_de": 0, "bitacora": [], "tono": "", "estudio": False,
            "segundos": 0, "dias": [], "creada": 0, "ultima": 0, "abierta": False, **datos}


def guardar(c):
    comun.escribir_json(carpeta() / f"{c['nombre']}.json", c)


def todas():
    """De la primera que dibujaste a la última: así cada una conserva su lugar en el atlas."""
    salida = []
    for archivo in carpeta().glob("*.json") if carpeta().is_dir() else []:
        try:
            salida.append(leer(archivo.stem))
        except Fallo:
            continue
    return sorted(salida, key=lambda c: (c["creada"], c["nombre"]))


def ruta_estado():
    return comun.carpeta_sesion() / "constelacion.json"


def abierta():
    """La que está abierta ahora, como la publica el servicio; {} si no hay."""
    datos = comun.leer_json(ruta_estado())
    return datos if isinstance(datos, dict) and datos.get("nombre") else {}


def nueva(titulo, carpeta_="", estrellas=(), **mas):
    titulo = " ".join(str(titulo).split())[:60]
    base = nombre_seguro(titulo) or "cancion"
    if not titulo:
        raise Fallo("¿Cómo se llama la canción?", "What is the song called?", "sin-nombre")
    nombre, n = base, 2
    while (carpeta() / f"{nombre}.json").exists():
        nombre, n = f"{base}-{n}", n + 1
    if carpeta_ and not os.path.isdir(carpeta_):
        raise Fallo(f"No encuentro la carpeta «{carpeta_}».", f"I cannot find the folder “{carpeta_}”.", "sin-carpeta")
    ahora = time.time()
    c = {"nombre": nombre, "titulo": titulo, "carpeta": os.path.abspath(carpeta_) if carpeta_ else "", "creada": ahora, "ultima": ahora,
         "estrellas": [limpia(e) for e in estrellas], "cables": [], "nota": "", "nota_de": 0, "bitacora": [], "tono": "", "estudio": False, "segundos": 0, "dias": [], **mas}
    guardar(c)
    return c


def quitar(nombre):
    """La borra del atlas. Tus archivos no se tocan."""
    leer(nombre)
    (carpeta() / f"{nombre}.json").unlink(missing_ok=True)


def anotar(c, nota):
    """La nota para mañana. La anterior pasa a la bitácora de la canción."""
    nota = str(nota).strip()[:NOTA_TOPE]
    if c["nota"] and nota != c["nota"]:
        c["bitacora"] = [*c["bitacora"], {"cuando": c["nota_de"], "texto": c["nota"]}][-60:]
    if nota != c["nota"]:
        c["nota"], c["nota_de"] = nota, time.time() if nota else 0


def trabajar(c, segundos, ahora=None):
    """Le suma tiempo, y el día de hoy si todavía no estaba."""
    ahora = ahora or time.time()
    c["segundos"] = round(c["segundos"] + max(0, segundos))
    c["ultima"] = ahora
    # Lo que haces de madrugada es de la noche anterior.
    dia = time.strftime("%Y-%m-%d", time.localtime(ahora - 5 * 3600))
    if dia not in c["dias"]:
        c["dias"] = [*c["dias"], dia]


CAMPOS = ("app", "nombre", "icono", "titulo", "archivo", "geo", "max", "entera", "min", "escritorio", "salida", "arriba")


def limpia(estrella):
    """Lo que se guarda de una estrella; lo demás (su número de ventana, su proceso) solo vale hoy."""
    return {k: estrella[k] for k in CAMPOS if k in estrella}


# ── Las apps del menú ────────────────────────────────────────────────────────
class Menu:
    """Las apps instaladas: cómo se llaman, cómo se abren y qué archivos entienden."""

    def __init__(self, carpetas=None):
        if carpetas is None:
            bases = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
            carpetas = [comun.carpeta_datos().parent / "applications", *(Path(b) / "applications" for b in bases.split(":") if b),
                        "/usr/share/applications", "/var/lib/flatpak/exports/share/applications", Path("~/.local/share/flatpak/exports/share/applications").expanduser()]
        self.apps, self.por_clase = {}, {}
        for base in dict.fromkeys(Path(c) for c in carpetas):
            for archivo in sorted(base.rglob("*.desktop")) if base.is_dir() else []:
                ident = str(archivo.relative_to(base)).replace("/", "-").removesuffix(".desktop")
                if ident not in self.apps and (app := self._leer(archivo, ident)):
                    self.apps[ident] = app
                    if app["clase"]:
                        self.por_clase.setdefault(app["clase"].lower(), app)

    @staticmethod
    def _leer(archivo, ident):
        try:
            texto = archivo.read_text(encoding="utf-8", errors="replace").partition("[Desktop Entry]")[2].split("\n[", 1)[0]
        except OSError:
            return None
        dato = dict(re.findall(r"^([A-Za-z][\w-]*(?:\[\w+\])?)\s*=\s*(.*)$", texto, re.MULTILINE))
        if dato.get("Type", "Application") != "Application" or not dato.get("Exec"):
            return None
        nombre = (t(dato.get("Name[es]", ""), "") or dato.get("Name", ident)).strip()
        return {"id": ident, "nombre": nombre.capitalize() if nombre.islower() else nombre, "icono": dato.get("Icon", "").strip(), "orden": dato["Exec"].strip(),
                "clase": dato.get("StartupWMClass", "").strip(), "tipos": [x for x in dato.get("MimeType", "").split(";") if x], "categorias": {x for x in dato.get("Categories", "").split(";") if x},
                "oculta": dato.get("NoDisplay", "").strip().lower() == "true",
                "unica": "true" in (dato.get(k, "").strip().lower() for k in ("SingleMainWindow", "X-GNOME-SingleWindow"))}

    def de(self, ventana):
        """La app de una ventana, o None. En Wayland se presenta por su nombre; las de X11, por su clase, a veces con todo y versión."""
        for clave in dict.fromkeys(str(ventana.get(k) or "") for k in ("app", "clase")):
            corta = clave.lower()
            for buscada in (corta, re.sub(r"[-_.]?[\d.]+$", "", corta)) if corta else ():
                if clave in self.apps:
                    return self.apps[clave]
                if buscada in self.por_clase:
                    return self.por_clase[buscada]
                for ident, app in self.apps.items() if buscada else ():
                    if buscada in (ident.lower(), ident.lower().rsplit(".", 1)[-1]):
                        return app
        return None


def es_de_musica(app):
    return bool(app["categorias"] & DE_MUSICA) and not app["categorias"] & SOLO_OYEN


def tipo_de(ruta):
    """El tipo de un archivo por su nombre («audio/x-wav»), con lo que sabe el sistema."""
    if os.path.isdir(ruta):
        return "inode/directory"
    try:
        from gi.repository import Gio
        return Gio.content_type_get_mime_type(Gio.content_type_guess(str(ruta), None)[0]) or ""
    except ImportError:
        return mimetypes.guess_type(str(ruta))[0] or ""


def lo_abre(app, ruta):
    tipo = tipo_de(ruta)
    return bool(tipo) and (tipo in app["tipos"] or (tipo.startswith("text/") and "text/plain" in app["tipos"]))


# ── Qué archivo tiene abierto una ventana ────────────────────────────────────
def de_su_orden(pid, raiz="/proc"):
    """Los archivos con que se abrió un programa: «kate letra.txt»."""
    try:
        partes = Path(raiz, str(pid), "cmdline").read_bytes().decode("utf-8", "replace").split("\0")[1:]
        desde = os.readlink(Path(raiz, str(pid), "cwd"))
    except OSError:
        return []
    salida = []
    for parte in partes:
        ruta = unquote(urlparse(parte).path) if parte.startswith("file://") else parte
        if ruta and not ruta.startswith("-") and os.path.exists(completa := os.path.normpath(os.path.join(desde, ruta))) and completa != desde:
            salida.append(completa)
    return salida


def recientes(app):
    """Los que abrió hace poco, del último al primero: los apunta cada app en la lista de recientes del escritorio."""
    salida = []
    try:
        raiz = ET.parse(comun.carpeta_datos().parent / "recently-used.xbel").getroot()
    except (OSError, ET.ParseError):
        raiz = ET.Element("nada")
    corto = app["id"].lower().rsplit(".", 1)[-1]
    for marca in raiz.iter("bookmark"):
        url = marca.get("href", "")
        quienes = [str(x.get("name", "")).lower() for x in marca.iter() if x.tag.endswith("}application")]
        if url.startswith("file://") and any(q in (corto, app["id"].lower(), app["nombre"].lower()) for q in quienes):
            salida.append((marca.get("modified", ""), unquote(urlparse(url).path)))
    rutas = [r for _, r in sorted(salida, reverse=True)[:200]]
    if corto.startswith("ardour"):                  # Ardour lleva su propia lista: un renglón con el nombre y otro con la carpeta
        for lista in sorted((comun.carpeta_config().parent).glob("ardour*/recent"), reverse=True):
            try:
                renglones = lista.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            rutas += [f"{carpeta_}/{nombre}.ardour" for nombre, carpeta_ in zip(renglones[::2], renglones[1::2])]
    return [r for r in rutas if os.path.exists(r)]


def archivos_de(carpeta_, tope=4000, hondo=4):
    """Lo que hay en la carpeta de la canción, sin meterse demasiado: carpetas y archivos."""
    if not carpeta_ or not os.path.isdir(carpeta_):
        return []
    salida, raiz = [carpeta_], carpeta_.rstrip("/").count("/")
    for base, carpetas, archivos in os.walk(carpeta_):
        carpetas[:] = sorted(c for c in carpetas if not c.startswith("."))
        if base.count("/") - raiz >= hondo:
            carpetas[:] = []
        salida += [os.path.join(base, x) for x in carpetas + sorted(archivos) if not x.startswith(".")]
        if len(salida) >= tope:
            break
    return salida[:tope]


def _sale(nombre, titulo):
    return bool(nombre) and re.search(rf"(?<![\w.]){re.escape(nombre)}(?![\w])", titulo) is not None


def documento(ventana, app, carpeta_="", orden=(), hace_poco=(), cerca=()):
    """El archivo que tiene abierto una ventana, o "". Se reconoce por su título: «letra.txt — Kate».

    «orden»: con lo que se abrió. «hace_poco»: los recientes de esa app. «cerca»: lo que hay en la carpeta de la canción."""
    candidatos = list(dict.fromkeys(str(x) for x in (*orden, *hace_poco, *cerca)))
    titulo = ventana["titulo"]

    def mejor(rutas):
        dentro = [r for r in rutas if carpeta_ and (r == carpeta_ or r.startswith(carpeta_.rstrip("/") + "/"))]
        return max(dentro or rutas, key=lambda r: (r in orden, os.path.getmtime(r) if os.path.exists(r) else 0))
    completos = [r for r in candidatos if _sale(os.path.basename(r), titulo) and (not os.path.isdir(r) or lo_abre(app, r))]
    if completos:
        return mejor(completos)
    # Muchos programas de música ponen el nombre sin su apellido: «Órbita - Ardour».
    cortos = [r for r in candidatos if len(Path(r).stem) > 2 and _sale(Path(r).stem, titulo) and lo_abre(app, r)]
    if cortos:
        return mejor(cortos)
    abiertos = [r for r in orden if lo_abre(app, r)]
    return abiertos[0] if len(abiertos) == 1 else ""


def estrellas(ventanas, menu, carpeta_="", previas=()):
    """Las ventanas que hay, como estrellas: con su app, su archivo y si parecen de esta canción («suya»)."""
    salida, cerca = [], archivos_de(carpeta_)
    conocidas = {(e["app"], e.get("archivo", "")) for e in previas}
    leidos = {}
    for v in ventanas:
        app = menu.de(v)
        if app is None or AJENAS.match(app["id"]) or AJENAS.match(v.get("clase") or ""):
            continue
        if app["id"] not in leidos:
            leidos[app["id"]] = recientes(app)
        archivo = documento(v, app, carpeta_, de_su_orden(v["pid"]), leidos[app["id"]], cerca)
        en_casa = bool(archivo and carpeta_) and (archivo == carpeta_ or archivo.startswith(carpeta_.rstrip("/") + "/"))
        salida.append({**{k: v[k] for k in ("id", "pid", "titulo", "geo", "max", "entera", "min", "escritorio", "salida", "arriba")},
                       "app": app["id"], "nombre": app["nombre"], "icono": app["icono"], "archivo": archivo,
                       "suya": en_casa or es_de_musica(app) or (app["id"], archivo) in conocidas})
    return salida


PROYECTOS = ("application/x-ardour", "application/x-lmms", "application/x-reaper", "application/x-hydrogen", "application/x-carla", "application/x-qtractor", "audio/")


def carpeta_probable(estrellas_):
    """Dónde vive la canción, si no lo han dicho: la carpeta del proyecto de audio; si no hay, la del
    documento que está más al frente; si no, la carpeta más de adentro que esté abierta."""
    casa = str(comun.casa())
    generales = {casa, *(str(comun.carpeta_usuario(*x)) for x in (("MUSIC", "Música", "Music"), ("DOCUMENTS", "Documentos", "Documents"), ("DOWNLOAD", "Descargas", "Downloads"), ("DESKTOP", "Escritorio", "Desktop")))}
    con = []
    for e in estrellas_:
        if e["archivo"]:
            es_carpeta = os.path.isdir(e["archivo"])
            donde = e["archivo"] if es_carpeta else os.path.dirname(e["archivo"])
            if os.path.realpath(donde).startswith(os.path.realpath(casa) + "/") and donde not in generales:
                con.append((not es_carpeta and tipo_de(e["archivo"]).startswith(PROYECTOS), not es_carpeta, donde.count("/") if es_carpeta else 0, e.get("arriba", 0), donde))
    return max(con)[-1] if con else ""


# ── Reabrirlas ───────────────────────────────────────────────────────────────
# Estas juntan todo en la ventana que ya esté abierta, salvo que se les pida una aparte.
APARTE = {"org.kde.dolphin": ["dolphin", "--new-window"], "org.kde.kate": ["kate", "--new"]}


def orden_para(estrella, menu):
    """Con qué orden se abre otra vez, con su archivo. None si la app ya no está instalada."""
    app = menu.apps.get(estrella["app"])
    if app is None:
        return None
    archivo = estrella.get("archivo") or ""
    if not archivo or not os.path.exists(archivo):
        return ["kstart", "--application", app["id"]]
    if app["id"] in APARTE:
        return ["kstart", "--desktopfile", app["id"], "--", *APARTE[app["id"]], archivo]
    if re.search(r"%[fFuU]", app["orden"]):
        return ["kstart", "--application", app["id"], "--url", Path(archivo).as_uri()]
    # Su entrada del menú no recibe archivos (Ardour, por ejemplo), pero el programa sí.
    return ["kstart", "--desktopfile", app["id"], "--", *(x for x in shlex.split(app["orden"]) if not re.fullmatch(r"%\w", x)), archivo]


def parecida(estrella, ventana, app):
    """Qué tanto le queda una ventana a una estrella: 0, nada; 1, es la misma app; 2, y su título nombra el mismo archivo."""
    if app is None or app["id"] != estrella["app"]:
        return 0
    archivo = estrella.get("archivo") or ""
    if archivo and (_sale(os.path.basename(archivo), ventana["titulo"]) or len(Path(archivo).stem) > 2 and _sale(Path(archivo).stem, ventana["titulo"])):
        return 2
    return 2 if not archivo and ventana["titulo"] == estrella.get("titulo") else 1


def emparejar(estrellas_, ventanas, menu, estricto=False):
    """{número de estrella: ventana}: a cada estrella, su ventana. Primero las que se reconocen por su archivo."""
    parejas, libres = {}, list(ventanas)
    apps = {v["id"]: menu.de(v) for v in ventanas}
    for minimo in ((2,) if estricto else (2, 1)):
        for i, e in enumerate(estrellas_):
            if i in parejas:
                continue
            v = next((v for v in libres if parecida(e, v, apps[v["id"]]) >= minimo), None)
            if v:
                parejas[i] = v
                libres.remove(v)
    return parejas


def lugar(estrella, ventana):
    """Lo que hay que pedirle a KWin para poner esa ventana donde estaba."""
    return {"id": ventana["id"], **{k: estrella[k] for k in ("geo", "max", "entera", "min", "escritorio", "salida")}}


# ── Los cables ───────────────────────────────────────────────────────────────
def _boca(grafo, puerto):
    p = grafo.puertos.get(puerto)
    nodo = grafo.nodos.get(p["nodo"]) if p else None
    return (nodo, f"{nodo.nombre}:{p['nombre']}") if nodo and nodo.nombre and p["nombre"] else (None, "")


def cables(grafo, pids):
    """Los cables que entran o salen de los programas de la canción: [["guitarix:out_0", "ardour:audio_in 1"], …].

    Solo de los que tienen sus propios conectores. A los demás, PipeWire ya les recuerda su salida."""
    salida = []
    for sale, puerto, entra, otro, _ in grafo.enlaces:
        uno, dos = grafo.nodos.get(sale), grafo.nodos.get(entra)
        if not uno or not dos or not any(grafo.de_jack(n) and grafo.pid(n) in pids for n in (uno, dos)):
            continue
        desde, hasta = _boca(grafo, puerto)[1], _boca(grafo, otro)[1]
        if desde and hasta:
            salida.append([desde, hasta])
    return sorted(salida)


def por_conectar(grafo, guardados):
    """Qué falta para que los cables queden como estaban: (poner, quitar, sueltos).

    «poner» y «quitar» son parejas de números de puerto. Se quita un cable solo si ese mismo conector iba a
    otra parte: si guitarix entraba a Ardour, sobra el que el sistema le puso directo a las bocinas."""
    bocas = {}
    for numero in grafo.puertos:
        nodo, nombre = _boca(grafo, numero)
        if nodo:
            bocas.setdefault(nombre, numero)
    hay = {(puerto, otro) for _, puerto, _, otro, _ in grafo.enlaces}
    poner, sueltos, iban = [], [], {}
    for desde, hasta in guardados:
        a, b = bocas.get(desde), bocas.get(hasta)
        if a is not None:
            iban.setdefault(a, set()).add(b)
        if a is None or b is None:
            sueltos.append([desde, hasta])
        elif (a, b) not in hay:
            poner.append((a, b))
    quitar = []
    for a, b in sorted(hay):
        nodo = grafo.nodos.get(grafo.puertos[a]["nodo"]) if a in grafo.puertos else None
        destino = grafo.nodos.get(grafo.puertos[b]["nodo"]) if b in grafo.puertos else None
        # Si alguno de sus cables quedó suelto (la interfaz no está conectada), se deja el del sistema: que al menos se oiga.
        if a in iban and None not in iban[a] and b not in iban[a] and nodo and destino and grafo.de_jack(nodo) and destino.salida:
            quitar.append((a, b))
    return poner, quitar, sueltos
