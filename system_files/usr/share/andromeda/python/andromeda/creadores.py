"""Herramientas 3D en la cuenta del usuario. Buscar un editor nunca lo ejecuta.
SPDX-License-Identifier: GPL-2.0-or-later
"""
import contextlib
import os
from pathlib import Path
import shutil
import subprocess

from . import comun, descarga_3d, traspaso
from .comun import t

PROGRAMAS = {
    "prisma": (("andromeda-prisma", "Andromeda-Prisma", "AndromedaPrisma", "Andromeda Prisma"), "org.andromeda.Prisma"),
    "engine": (("andromeda-engine", "Andromeda-Engine", "AndromedaEngine", "Andromeda Engine"), "org.andromeda.Engine"),
    "godot": (("godot", "godot4"), "org.godotengine.Godot"),
    "blender": (("blender",), "org.blender.Blender"),
}
PROPIAS = ("prisma", "engine")
PLUGIN = "andromeda_creacion"
ARCHIVOS = ("plugin.gd", "plugin.cfg")


def _config():
    return comun.carpeta_config() / "creadores.json"


def enlaces():
    d = comun.leer_json(_config())
    if not isinstance(d, dict):
        return {}
    return {k: v for k, v in d.items() if k in PROPIAS and isinstance(v, str)
            and v.startswith("/") and not any(x in v for x in ("\x00", "\n", "\r"))}


def _ejecutable(ruta):
    return ruta.is_file() and os.access(ruta, os.X_OK)


def vincular(nombre, archivo):
    if nombre not in PROPIAS:
        raise ValueError(t("Elige Prisma o Engine", "Choose Prisma or Engine"))
    with comun.json_a_solas(_config(), enlaces) as d:
        if archivo is None:
            d.pop(nombre, None)
            return
        ruta = Path(archivo).expanduser().resolve(strict=True)
        if not _ejecutable(ruta) or ruta.suffix.lower() == ".desktop" or any(x in str(ruta) for x in "\r\n"):
            raise ValueError(t("Elige un ejecutable local de confianza", "Choose a trusted local executable"))
        d[nombre] = str(ruta)


def buscar(nombre):
    if nombre not in PROGRAMAS:
        return [], ""
    if nombre in PROPIAS and (ruta := enlaces().get(nombre)):
        return ([ruta], "vinculado") if _ejecutable(Path(ruta)) else ([], "perdido")
    binarios, app = PROGRAMAS[nombre]
    for exe in binarios:
        if ruta := shutil.which(exe):
            return [ruta], "nativo"
    flatpak = shutil.which("flatpak")
    if flatpak and any((raiz / "flatpak/app" / app / "current/active").is_dir()
                       for raiz in (Path("/var/lib"), comun.carpeta_datos().parent)):
        return [flatpak, "run", app], "flatpak"
    if nombre in PROPIAS:
        if _ejecutable(exe := descarga_3d.ejecutable(nombre)):
            return [str(exe)], "plantilla" if nombre == "prisma" else "godot"
    return [], ""


def localizar(nombre):
    return buscar(nombre)[0]


def estado():
    datos = {}
    for nombre in PROGRAMAS:
        orden, tipo = buscar(nombre)
        datos[nombre] = bool(orden)
        datos["tipo_" + nombre] = tipo
        if nombre in PROPIAS:
            datos["instalable_" + nombre] = descarga_3d.disponible(nombre)
    return datos


def elegir(accion, nombre=""):
    titulo, filtro = {
        "vincular": (t("Ejecutable de confianza", "Trusted executable") + " · " + nombre.title(), "*"),
        "proyecto": (t("Proyecto de Engine o Godot", "Engine or Godot project"), "project.godot"),
        "enviar": (t("Enviar modelo a tu proyecto", "Send model to your project"), "*.blend *.glb"),
    }[accion]
    try:
        r = subprocess.run(["kdialog", "--title", titulo, "--getopenfilename", str(comun.casa()), filtro],
                           stdin=subprocess.DEVNULL, text=True, capture_output=True, timeout=300)
    except subprocess.TimeoutExpired as e:
        raise ValueError(t("Se agotó el tiempo de selección", "File selection timed out")) from e
    return "" if r.returncode else r.stdout.rstrip("\n")


def complemento_engine():
    """Instalación explícita en un proyecto. Godot pide activación en Ajustes del proyecto."""
    with traspaso._proyecto(None) as (raiz, fd), contextlib.ExitStack() as pila:
        with contextlib.suppress(FileExistsError):
            os.mkdir("addons", dir_fd=fd)
        addons = os.open("addons", traspaso.DIRECTORIO, dir_fd=fd)
        pila.callback(os.close, addons)
        try:
            os.mkdir(PLUGIN, dir_fd=addons)
        except FileExistsError as e:
            raise ValueError(t("Ya existe addons/andromeda_creacion. Revisa sus archivos.",
                               "addons/andromeda_creacion already exists. Check its files.")) from e
        destino = os.open(PLUGIN, traspaso.DIRECTORIO, dir_fd=addons)
        pila.callback(os.close, destino)
        escritos = []
        try:
            for archivo in ARCHIVOS:
                datos = (descarga_3d.DATOS / "engine" / archivo).read_bytes()
                with os.fdopen(os.open(archivo, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644, dir_fd=destino), "wb") as f:
                    escritos.append(archivo)
                    f.write(datos)
        except OSError:
            for archivo in escritos:
                os.unlink(archivo, dir_fd=destino)
            os.rmdir(PLUGIN, dir_fd=addons)
            raise
    return {"archivo": str(raiz / "addons" / PLUGIN),
            "mensaje": t("Actívalo en Proyecto → Ajustes del proyecto → Plugins.",
                         "Enable it in Project → Project Settings → Plugins.")}
