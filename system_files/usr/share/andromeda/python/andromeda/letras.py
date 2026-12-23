"""Las letras de tus canciones, en tu equipo: encontrarlas, leerlas y ordenarlas en un repertorio.

Lo usan el widget «Letra» y el Modo Escenario. Una letra es un archivo en Música/Letras (o
Music/Lyrics), o junto a la canción, con el nombre de la canción:

  .lrc                  con la hora de cada verso: [01:23.45]
  .cho .pro .chordpro   con los acordes entre corchetes, encima de la sílaba: [Am]Noche [G]clara
  .txt                  texto simple; también puede traer acordes entre corchetes

El repertorio es otro archivo de texto en la misma carpeta (Repertorio.txt o Setlist.txt), con
una canción por renglón: se puede escribir a mano. Nada se busca en internet.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import itertools
import re
import unicodedata
from pathlib import Path

from . import comun
from .comun import t

CON_ACORDES = (".cho", ".pro", ".chordpro", ".crd")
EXTENSIONES = (".lrc", *CON_ACORDES, ".txt")
REPERTORIOS = ("Repertorio.txt", "Setlist.txt")

HORA = re.compile(r"\[(\d+):(\d+(?:[.:]\d+)?)\]")
CORCHETES = re.compile(r"\[([^\[\]]*)\]")
# Un acorde: la nota (en inglés o en español) y lo que le sigue: m, 7, maj7, sus4, dim, add9, /G…
ACORDE = re.compile(r"^(?:N\.?C\.?|(?:Do|Re|Mi|Fa|Sol|La|Si|[A-G])[#b♯♭]?(?:maj|min|dim|aug|sus|add|mM|m|M|°|º|ø|\+|-|[0-9]|[#b♯♭](?=[0-9])|\([^)]*\))*(?:/(?:Do|Re|Mi|Fa|Sol|La|Si|[A-G])[#b♯♭]?)?)$")
SECCIONES = {"soc": ("Coro", "Chorus"), "start_of_chorus": ("Coro", "Chorus"), "chorus": ("Coro", "Chorus"),
             "sov": ("Estrofa", "Verse"), "start_of_verse": ("Estrofa", "Verse"),
             "sob": ("Puente", "Bridge"), "start_of_bridge": ("Puente", "Bridge")}


# ── Carpetas y nombres ───────────────────────────────────────────────────────
def carpetas():
    """Música/Letras (o Music/Lyrics en inglés); se miran las dos si existen."""
    musica = comun.carpeta_usuario("MUSIC", "Música", "Music")
    propia = t("Letras", "Lyrics")
    return [musica / propia, *(musica / otra for otra in ("Letras", "Lyrics") if otra != propia)]


def normal(texto):
    """«Canción Única!» → «cancion unica»."""
    sin_acentos = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", sin_acentos.lower()).strip()


def archivos():
    """Todas las letras guardadas, sin contar el repertorio."""
    salida = []
    for carpeta in carpetas():
        if carpeta.is_dir():
            salida += sorted(p for p in carpeta.rglob("*") if p.suffix.lower() in EXTENSIONES and p.is_file()
                             and p.name not in REPERTORIOS and not p.name.startswith("."))
    return salida


def buscar(titulo, artista="", sonando=None, todas=None):
    """Los archivos que pueden ser la letra de esa canción, del más seguro al menos."""
    if sonando:
        for ext in EXTENSIONES:
            yield Path(sonando).with_suffix(ext)
    todas = archivos() if todas is None else todas
    cual, quien = normal(titulo), normal(artista)
    for buscado in ([f"{quien} {cual}", f"{cual} {quien}", cual] if quien else [cual]):
        for archivo in todas:
            if normal(archivo.stem) == buscado:
                yield archivo


# ── Leer una letra ───────────────────────────────────────────────────────────
def con_acordes(linea):
    """«[Am]Noche [G]clara» → ("Noche clara", [[0, "Am"], [6, "G"]]). Lo que no es un acorde se queda como está."""
    texto, acordes, desde = "", [], 0
    for m in CORCHETES.finditer(linea):
        dentro = m.group(1).strip()
        if not ACORDE.match(dentro):
            continue
        texto += linea[desde:m.start()]
        acordes.append([len(texto), dentro])
        desde = m.end()
    return texto + linea[desde:], acordes


def renglon(texto, momento=-1, **mas):
    limpio, acordes = con_acordes(texto)
    r = {"t": momento, "x": limpio.rstrip()}
    if acordes:
        r["a"] = acordes
    return {**r, **mas}


def leer(archivo):
    """{"sincronizada", "titulo", "artista", "lineas": [{"t": segundos o −1, "x": texto, "a": acordes, "s": sección}]}"""
    archivo = Path(archivo)
    texto = archivo.read_bytes().decode("utf-8", errors="replace").lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    datos = {"sincronizada": False, "titulo": "", "artista": "", "lineas": []}
    desfase, con_hora, simples = 0.0, [], []
    for linea in texto.split("\n"):
        suelta = linea.strip()
        # Las etiquetas del .lrc: [ti:…], [ar:…], [offset:…].
        m = re.match(r"^\[([a-z]+):(.*)\]$", suelta, re.IGNORECASE)
        if m and not HORA.match(suelta):
            clave, valor = m.group(1).lower(), m.group(2).strip()
            if clave == "offset" and re.match(r"^[+-]?\d+$", valor):
                desfase = int(valor) / 1000
            elif clave in ("ti", "ar"):
                datos["titulo" if clave == "ti" else "artista"] = valor
            continue
        # Las instrucciones de ChordPro: {title: …}, {comment: …}, {start_of_chorus}.
        m = re.match(r"^\{\s*([a-z_]+)\s*(?::\s*(.*?))?\s*\}$", suelta, re.IGNORECASE)
        if m:
            clave, valor = m.group(1).lower(), (m.group(2) or "").strip()
            if clave in ("title", "t"):
                datos["titulo"] = valor
            elif clave in ("artist", "subtitle", "st"):
                datos["artista"] = datos["artista"] or valor
            elif clave in SECCIONES:
                simples.append({"t": -1, "x": valor or t(*SECCIONES[clave]), "s": True})
            elif clave in ("comment", "c", "ci", "cb", "comment_italic", "comment_box"):
                simples.append({"t": -1, "x": valor, "s": True})
            continue
        if suelta.startswith("#") and archivo.suffix.lower() in CON_ACORDES:
            continue
        horas = HORA.findall(linea)
        if horas:
            verso = HORA.sub("", linea).strip()
            for minutos, segundos in horas:
                momento = int(minutos) * 60 + float(segundos.replace(":", "."))
                con_hora.append(renglon(verso, round(max(0.0, momento - desfase), 2)))
            continue
        # Un renglón que solo dice [Coro] (y no es un acorde) es el nombre de una parte.
        m = re.match(r"^\[([^\[\]]+)\]$", suelta)
        if m and not ACORDE.match(m.group(1).strip()):
            simples.append({"t": -1, "x": m.group(1).strip(), "s": True})
        else:
            simples.append(renglon(linea))
    if con_hora:
        datos["sincronizada"] = True
        datos["lineas"] = sorted(con_hora, key=lambda v: v["t"])
        return datos
    # Sin renglones vacíos al principio ni al final.
    while simples and not simples[0]["x"].strip() and not simples[0].get("a"):
        simples.pop(0)
    while simples and not simples[-1]["x"].strip() and not simples[-1].get("a"):
        simples.pop()
    datos["lineas"] = simples
    return datos


# ── Repertorio ───────────────────────────────────────────────────────────────
def titulo_de(archivo):
    """El de «Artista - Canción.lrc» es «Canción», salvo que adentro diga otra cosa."""
    nombre = archivo.stem
    if " - " not in nombre:
        return nombre
    try:
        with archivo.open(encoding="utf-8-sig", errors="replace") as texto:
            for linea in itertools.islice(texto, 20):
                m = re.match(r"^\s*[\[{]\s*(?:ti|title|t)\s*:\s*(.+?)\s*[\]}]\s*$", linea, re.IGNORECASE)
                if m:
                    return m.group(1)
    except OSError:
        pass
    return nombre.split(" - ")[-1].strip() or nombre


def biblioteca():
    """Las canciones que tienen letra, una vez cada una: [{"titulo", "archivo"}], en orden alfabético."""
    vistas = {}
    orden = {e: i for i, e in enumerate(EXTENSIONES)}
    for archivo in sorted(archivos(), key=lambda p: orden[p.suffix.lower()]):
        titulo = titulo_de(archivo)
        otra = vistas.get(normal(titulo))
        if otra and normal(Path(otra["archivo"]).stem) != normal(archivo.stem):
            titulo = archivo.stem                # dos canciones distintas que se llaman igual
        vistas.setdefault(normal(titulo), {"titulo": titulo, "archivo": str(archivo)})
    return [vistas[k] for k in sorted(vistas)]


def ruta_repertorio():
    """El que ya exista, o donde se va a guardar."""
    for carpeta in carpetas():
        for nombre in REPERTORIOS:
            if (carpeta / nombre).is_file():
                return carpeta / nombre
    return carpetas()[0] / t(*REPERTORIOS)


def repertorio():
    """Las canciones en el orden en que se van a tocar. Sin repertorio, todas las que tienen letra."""
    canciones = biblioteca()
    try:
        renglones = ruta_repertorio().read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return canciones
    por_nombre = {normal(Path(c["archivo"]).stem): c for c in canciones} | {normal(c["titulo"]): c for c in canciones}
    salida = []
    for linea in renglones:
        titulo = re.sub(r"^\s*(?:\d+\s*[.)-]|[-*•])\s*", "", linea).strip()      # «1. Canción», «- Canción»
        if titulo and not titulo.startswith("#"):
            esta = por_nombre.get(normal(titulo))
            salida.append({"titulo": titulo, "archivo": esta["archivo"] if esta else ""})
    return salida


def guardar_repertorio(titulos):
    """Lo escribe conservando los comentarios del principio, si los hay."""
    ruta = ruta_repertorio()
    cabeza = []
    try:
        for linea in ruta.read_text(encoding="utf-8", errors="replace").splitlines():
            if not linea.startswith("#"):
                break
            cabeza.append(linea)
    except OSError:
        cabeza = [t("# El repertorio del Modo Escenario: una canción por renglón, en el orden en que la tocas.",
                    "# The Stage Mode setlist: one song per line, in the order you play them.")]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(f".{ruta.name}.nuevo")
    temporal.write_text("\n".join([*cabeza, *(" ".join(str(x).split()) for x in titulos if str(x).strip())]) + "\n", encoding="utf-8")
    temporal.replace(ruta)
    return repertorio()
