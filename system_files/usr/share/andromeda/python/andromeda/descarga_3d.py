"""Instalación opcional y local. Nunca descarga al consultar el estado.

SPDX-License-Identifier: GPL-2.0-or-later
"""
import fcntl
import hashlib
import os
from pathlib import Path
import platform
import shutil
import tarfile
import tempfile
import urllib.request
import zipfile

from . import comun
from .comun import t

DATOS = Path(__file__).resolve().parents[2] / "creadores"
REVISION = "a646242af1c71fb967f552f565baccad6b95fc18"
BLENDER = "blender-5.3.1-linux-x64"
GODOT = "Godot_v4.8-stable_linux."
VERSION = {"prisma": "5.3.1-" + REVISION[:12], "engine": "godot-4.8"}
# Sumas publicadas en native/blender-5.3.1.sha256 y en los assets oficiales de godotengine/godot.
SUMAS = {
    "blender": "32949925325bb85ee4273ea4c05841aa7abad81c5549c1543409f6824bc182fe",
    "x86_64": "df6cc1aa1dab73ae61bfe9607a4cbcd8e9d8312f1c2792bc7234c2c3bb3b8893",
    "arm64": "0d9b5588338eec74d190e0b48f2c5667a67dbfc6571be2ef1372a1363fdda8eb",
}


def raiz(nombre):
    return comun.carpeta_datos() / "creadores" / nombre / VERSION[nombre]


def ejecutable(nombre):
    return raiz(nombre) / ("blender" if nombre == "prisma" else "godot")


def disponible(nombre):
    return platform.machine() in (("x86_64",) if nombre == "prisma" else ("x86_64", "aarch64", "arm64"))


def descargar(url, archivo, limite, suma):
    h = hashlib.sha256()
    n = 0
    try:
        with urllib.request.urlopen(url, timeout=45) as respuesta, archivo.open("xb") as salida:
            if not respuesta.geturl().startswith("https://"):
                raise ValueError(t("Descarga sin HTTPS", "Download without HTTPS"))
            while bloque := respuesta.read(1024 * 1024):
                n += len(bloque)
                if n > limite:
                    raise ValueError(t("Descarga demasiado grande", "Download too large"))
                h.update(bloque)
                salida.write(bloque)
    except OSError as e:
        raise ValueError(t("No se completó la descarga. Revisa la conexión y el espacio libre.",
                           "Download failed. Check your connection and free space.")) from e
    if suma and h.hexdigest() != suma:
        raise ValueError(t("La descarga no coincide con la suma SHA-256", "Download SHA-256 mismatch"))


def _plantilla(archivo, carpeta):
    # Los ZIP de GitHub se pueden volver a empaquetar. Solo se copian las rutas y bytes del manifiesto local.
    ficheros = comun.leer_json(DATOS / "prisma/archivos.json")
    if not ficheros or not isinstance(ficheros, dict):
        raise ValueError(t("Falta el manifiesto de Prisma", "Missing Prisma manifest"))
    with zipfile.ZipFile(archivo) as z:
        for ruta, suma in ficheros.items():
            entrada = z.getinfo(f"andromeda-prisma-{REVISION}/{ruta}")
            if entrada.file_size > 2**20:
                raise ValueError(ruta)
            datos = z.read(entrada)
            if hashlib.sha256(datos).hexdigest() != suma:
                raise ValueError(t("Archivo de Prisma sin verificar", "Unverified Prisma file"))
            destino = carpeta / ruta.removeprefix("scripts/startup/bl_app_templates_system/")
            destino.parent.mkdir(parents=True, exist_ok=True)
            with destino.open("xb") as f:
                f.write(datos)


def _prisma(tmp):
    paquete = tmp / "blender.tar.xz"
    descargar(f"https://download.blender.org/release/Blender5.3/{BLENDER}.tar.xz",
              paquete, 450 * 2**20, SUMAS["blender"])
    archivo = tmp / "prisma.zip"
    descargar("https://codeload.github.com/andrefgv97/andromeda-prisma/zip/" + REVISION, archivo, 4 * 2**20, None)
    carpeta = tmp / BLENDER
    with tarfile.open(paquete, "r:xz") as tar:
        tar.extractall(tmp, filter="data")
    _plantilla(archivo, carpeta / "prisma")
    return carpeta


def _engine(tmp):
    arch = "x86_64" if platform.machine() == "x86_64" else "arm64"
    nombre = GODOT + arch
    paquete = tmp / "godot.zip"
    descargar(f"https://github.com/godotengine/godot/releases/download/4.8-stable/{nombre}.zip",
              paquete, 95 * 2**20, SUMAS[arch])
    carpeta = tmp / "engine"
    carpeta.mkdir()
    with zipfile.ZipFile(paquete) as z, z.open(nombre) as fuente, (carpeta / "godot").open("xb") as salida:
        shutil.copyfileobj(fuente, salida)
    (carpeta / "godot").chmod(0o755)
    return carpeta


def instalar(nombre):
    if nombre not in VERSION or not disponible(nombre):
        raise ValueError(t("Usa Vincular con una compilación para tu arquitectura.",
                           "Link a build for your architecture."))
    carpeta = raiz(nombre)
    carpeta.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (carpeta.parent / "instalar.lock").open("a") as bloqueo:
        try:
            fcntl.flock(bloqueo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as e:
            raise ValueError(t("Ya hay una instalación en curso", "Installation in progress")) from e
        if carpeta.exists() or carpeta.is_symlink():
            if not carpeta.is_symlink() and ejecutable(nombre).is_file() and os.access(ejecutable(nombre), os.X_OK):
                return
            raise ValueError(t("La carpeta de destino está ocupada", "Destination already in use"))
        if shutil.disk_usage(carpeta.parent).free < (2400 if nombre == "prisma" else 340) * 2**20:
            raise ValueError(t("Falta espacio libre en tu carpeta personal", "Insufficient space in your home folder"))
        with tempfile.TemporaryDirectory(dir=carpeta.parent, prefix=".instalar-") as tmp:
            try:
                lista = (_prisma if nombre == "prisma" else _engine)(Path(tmp))
                exe = lista / ejecutable(nombre).name
                if not exe.is_file() or not os.access(exe, os.X_OK):
                    raise ValueError(t("Falta el ejecutable", "Executable missing"))
                lista.rename(carpeta)
            except (KeyError, tarfile.TarError, zipfile.BadZipFile, EOFError) as e:
                raise ValueError(t("Paquete de instalación incompleto", "Incomplete installation package")) from e
