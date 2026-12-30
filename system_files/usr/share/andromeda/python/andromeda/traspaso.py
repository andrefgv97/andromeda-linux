"""Intercambio de recursos con Engine o Godot. El proyecto nunca se ejecuta aquí.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import contextlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import struct
import subprocess
import tempfile
import unicodedata

from . import comun
from .comun import t

CARPETA = Path(__file__).resolve().parents[2] / "creadores/traspaso"
COMPLEMENTO = CARPETA / "andromeda_traspaso.py"
DIRECTORIO = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
LECTURA = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW


def _config():
    return comun.carpeta_config() / "traspaso.json"


def _elegido():
    d = comun.leer_json(_config(), {})
    p = d.get("proyecto") if isinstance(d, dict) else None
    return p if isinstance(p, str) and p.startswith("/") else ""


@contextlib.contextmanager
def _proyecto(proyecto):
    ruta = _elegido() if proyecto is None else proyecto
    error = t("Elige la carpeta de un proyecto de Engine o Godot", "Choose an Engine or Godot project folder")
    if not ruta:
        raise ValueError(error)
    raiz = Path(ruta).expanduser().absolute()
    if raiz.name == "project.godot":
        raiz = raiz.parent
    if raiz.is_symlink():
        raise ValueError(error)
    raiz = raiz.resolve(strict=True)
    with contextlib.ExitStack() as pila:
        directorio = os.open(raiz, DIRECTORIO)
        pila.callback(os.close, directorio)
        with os.fdopen(os.open("project.godot", LECTURA, dir_fd=directorio), "rb") as f:
            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
                raise ValueError(error)
            texto = f.read(65536).decode("utf-8-sig", errors="replace")
            if not re.search(r"(?m)^\s*(?:config_version\s*=\s*\d+|\[application\])\s*$", texto):
                raise ValueError(error)
        yield raiz, directorio


def configurar(proyecto):
    """Conserva el destino anterior si la nueva carpeta no es un proyecto."""
    with _proyecto(proyecto) as (raiz, _):
        comun.escribir_json(_config(), {"proyecto": str(raiz)})
    return estado()


def _enlace():
    return comun.carpeta_datos() / "traspaso" / COMPLEMENTO.name


def _instalado():
    enlace = _enlace()
    with contextlib.suppress(OSError):
        return not enlace.parent.is_symlink() and enlace.readlink() == COMPLEMENTO and COMPLEMENTO.is_file()
    return False


def estado():
    ruta = _elegido()
    valido = False
    if ruta:
        with contextlib.suppress(OSError, RuntimeError, ValueError):
            with _proyecto(ruta):
                valido = True
    return {"proyecto": ruta, "valido": valido, "complemento": _instalado(),
            "ruta_complemento": str(_enlace())}


def instalar():
    """La elección es por usuario. El código que se ejecuta siempre es el del sistema."""
    enlace = _enlace()
    if not _instalado():
        if not COMPLEMENTO.is_file() or enlace.parent.is_symlink():
            raise ValueError(t("No se pudo instalar el complemento", "Could not install the add-on"))
        enlace.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
        enlace.symlink_to(COMPLEMENTO)
    return estado()


def desactivar():
    if _instalado():
        _enlace().unlink()
    return estado()


def argumentos(nombre):
    if nombre in ("prisma", "blender") and _instalado():
        return ["--python", str(COMPLEMENTO)]
    return []


def _nombre(archivo):
    # Conserva espacios, acentos y números. Evita archivos ocultos y caracteres reservados.
    nombre = unicodedata.normalize("NFC", archivo.stem)
    nombre = re.sub(r'[^\w. -]', "_", nombre)[:60].strip(" .") or "Escena"
    extension = archivo.suffix.lower()
    if not re.fullmatch(r"\.[a-z0-9]{1,8}", extension):
        raise ValueError(t("Extensión no válida", "Invalid file extension"))
    return nombre, extension


def publicar(archivo, carpeta, proyecto=None, validar=None):
    """Publica solo la copia que se validó. Los archivos existentes, incluso enlaces, se conservan."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", carpeta):
        raise ValueError(t("Carpeta de destino no válida", "Invalid destination folder"))
    origen = Path(archivo).expanduser()
    nombre, ext = _nombre(origen)
    with _proyecto(proyecto) as (raiz, fd), contextlib.ExitStack() as pila:
        entrada = pila.enter_context(os.fdopen(os.open(origen, LECTURA), "rb"))
        if not stat.S_ISREG(os.fstat(entrada.fileno()).st_mode):
            raise ValueError(t("El origen debe ser un archivo normal", "Source must be a regular file"))
        with contextlib.suppress(FileExistsError):
            os.mkdir(carpeta, mode=0o755, dir_fd=fd)
        destino = os.open(carpeta, DIRECTORIO, dir_fd=fd)
        pila.callback(os.close, destino)
        nombre_tmp = ".andromeda-" + secrets.token_hex(12) + ".tmp"
        tmp = os.open(nombre_tmp, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600, dir_fd=destino)
        pila.callback(os.unlink, nombre_tmp, dir_fd=destino)
        with os.fdopen(tmp, "w+b") as copia:
            shutil.copyfileobj(entrada, copia, 1024 * 1024)
            copia.seek(0)
            metadatos = validar(copia) if validar else {}
            os.fsync(copia.fileno())
        for i in range(1, 10001):
            final = (nombre if i == 1 else f"{nombre}-{i}") + ext
            try:
                os.link(nombre_tmp, final, src_dir_fd=destino, dst_dir_fd=destino, follow_symlinks=False)
            except FileExistsError:
                continue
            return {**(metadatos or {}), "proyecto": str(raiz), "archivo": str(raiz / carpeta / final),
                    "recurso": f"res://{carpeta}/{final}"}
        raise ValueError(t("Demasiadas copias con este nombre", "Too many copies with this name"))


def _glb(f):
    """Comprueba la envoltura glTF 2 y que los recursos no apunten fuera del GLB."""
    error = t("Selecciona un GLB 2.0 válido con los recursos incluidos",
              "Select a valid GLB 2.0 with embedded resources")
    tamano = os.fstat(f.fileno()).st_size
    if tamano < 20:
        raise ValueError(error)
    marca, version, declarado, largo, tipo = struct.unpack("<4sIII4s", f.read(20))
    if (marca != b"glTF" or version != 2 or declarado != tamano or tipo != b"JSON"
            or largo % 4 or largo > min(64 * 1024**2, tamano - 20)):
        raise ValueError(error)
    try:
        d = json.loads(f.read(largo).decode("utf-8"))
    except (ValueError, RecursionError) as e:
        raise ValueError(error) from e
    if not isinstance(d, dict) or not isinstance(d.get("asset"), dict) or d["asset"].get("version") != "2.0":
        raise ValueError(error)
    for clave in ("meshes", "materials", "animations", "images", "buffers"):
        valores = d.get(clave, [])
        if not isinstance(valores, list) or not all(isinstance(x, dict) for x in valores):
            raise ValueError(error)
    for recurso in d.get("images", []) + d.get("buffers", []):
        if "uri" in recurso and not str(recurso["uri"]).startswith("data:"):
            raise ValueError(error)
    interno = [b for b in d.get("buffers", []) if "uri" not in b]
    if interno or f.tell() < tamano:
        if len(interno) != 1 or f.tell() + 8 > tamano:
            raise ValueError(error)
        largo_bin, tipo = struct.unpack("<I4s", f.read(8))
        usado = interno[0].get("byteLength")
        if (tipo != b"BIN\0" or largo_bin % 4 or f.tell() + largo_bin != tamano
                or type(usado) is not int or usado <= 0 or not 0 <= largo_bin - usado <= 3):
            raise ValueError(error)
    return {"mallas": len(d.get("meshes", [])), "materiales": len(d.get("materials", [])),
            "animaciones": len(d.get("animations", []))}


def _convertir(origen, salida):
    from . import creadores
    for editor in ("prisma", "blender"):
        orden = creadores.localizar(editor)
        if orden and Path(orden[0]).name != "flatpak":
            break
    else:
        raise ValueError(t("Instala Prisma o Blender nativo o exporta un GLB desde el editor",
                           "Install native Prisma or Blender, or export a GLB from the editor"))
    # Proceso independiente, sin preferencias, complementos del usuario ni scripts del proyecto.
    entorno = {k: v for k, v in os.environ.items() if not k.startswith(("BLENDER_USER_", "PYTHON", "XDG_"))}
    entorno.update(HOME=str(salida.parent), PYTHONNOUSERSITE="1")
    try:
        resultado = subprocess.run([*orden, "--background", "--factory-startup", "--disable-autoexec",
                                    "--offline-mode", "-noaudio", "--python-exit-code", "17",
                                    "--python", str(CARPETA / "exportar.py"), "--", str(origen), str(salida)],
                                   env=entorno, cwd=salida.parent, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
    except subprocess.TimeoutExpired as e:
        raise ValueError(t("La exportación tardó más de diez minutos", "Export took longer than ten minutes")) from e
    if resultado.returncode or not salida.is_file():
        raise ValueError(t("No se pudo convertir la escena a GLB", "Could not convert the scene to GLB"))


def enviar(archivo, proyecto=None):
    origen = Path(archivo).expanduser().absolute()
    if origen.suffix.lower() == ".glb":
        return publicar(origen, "Prisma", proyecto, _glb)
    if origen.suffix.lower() != ".blend" or origen.is_symlink() or not origen.is_file():
        raise ValueError(t("Elige un archivo .blend o .glb", "Choose a .blend or .glb file"))
    with _proyecto(proyecto) as (raiz, fd), tempfile.TemporaryDirectory(prefix="andromeda-glb-") as tmp:
        salida = Path(tmp) / (_nombre(origen)[0] + ".glb")
        _convertir(origen, salida)
        if not os.path.samestat(os.fstat(fd), raiz.stat(follow_symlinks=False)):
            raise ValueError(t("El proyecto cambió durante la exportación", "Project changed during export"))
        return publicar(salida, "Prisma", raiz, _glb)
