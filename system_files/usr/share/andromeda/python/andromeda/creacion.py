"""Creación 3D. Respeta la imagen nativa, los respaldos y los procesos de audio.

SPDX-License-Identifier: GPL-2.0-or-later
"""
import contextlib
import fcntl
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

from . import comun, ia, modo, radeon
from .comun import t

PROGRAMAS = {"godot": (("godot", "godot4"), "org.godotengine.Godot"),
             "blender": (("blender",), "org.blender.Blender")}


def localizar(nombre):
    if nombre not in PROGRAMAS:
        return []
    programas, app = PROGRAMAS[nombre]
    for exe in programas:
        if ruta := shutil.which(exe):
            return [ruta]
    flatpak = shutil.which("flatpak")
    if flatpak and any((raiz / "flatpak/app" / app / "current/active").is_dir()
                       for raiz in (Path("/var/lib"), Path(os.environ.get("XDG_DATA_HOME") or comun.casa() / ".local/share"))):
        return [flatpak, "run", app]
    return []


def recursos():
    """La GTT no se suma a la RAM compartida."""
    datos = ia.memoria()
    total, disponible = datos["total"], min(datos["libre"], datos["total"])
    dev, pci = radeon.detectar(radeon.procesador())
    sensores = radeon.sensores(dev) if dev else {}
    gtt, usada = sensores.get("gtt_total"), sensores.get("gtt_usada")
    alerta = bool((total and disponible < ia.reserva(total)) or (gtt and usada and usada >= gtt * .92))
    return {"total": total, "disponible": disponible, "alerta": alerta,
            "gtt_total": gtt, "gtt_usada": usada, "gpu": sensores.get("uso"),
            "temperatura": sensores.get("temperatura"), "compatible": bool(dev), "pci": pci}


def estado():
    return {"modo": modo.actual(), **recursos(), **{n: bool(localizar(n)) for n in PROGRAMAS}}


def vigilar_memoria(datos=None):
    """Un aviso al entrar en presión. Nunca descarga modelos ni mata procesos."""
    datos = datos if datos is not None else recursos()
    ruta = comun.carpeta_sesion() / "3d-memoria.json"
    anterior = comun.leer_json(ruta)
    ahora = time.monotonic()
    if type(anterior) in (int, float) and 0 <= ahora - anterior < 180:
        return
    if datos["alerta"]:
        with contextlib.suppress(OSError):
            comun.escribir_json(ruta, ahora)
            comun.avisar(t("Queda poca memoria", "Memory running low"),
                         t("Guarda tu trabajo antes de cargar más texturas o modelos.",
                           "Save your work before loading more textures or models."), "andromeda-modos")


def entorno():
    return radeon.entorno(recursos(), "3d", os.environ)


def grupo(orden, nombre):
    # Un grupo propio evita subir o bajar la prioridad de toda la terminal.
    if os.environ.get("DBUS_SESSION_BUS_ADDRESS") and (lanzador := shutil.which("systemd-run")):
        return [lanzador, "--user", "--quiet", "--scope", "--collect", "--slice=app.slice",
                f"--unit=app-andromeda-{nombre}-{os.getpid()}.scope", "--", *orden]
    return orden


def abrir(nombre):
    orden = localizar(nombre)
    if not orden:
        raise ValueError(t("Aplicación no instalada o no reconocida", "Application missing or not recognized"))
    if modo.actual() not in ("creacion", "render", "equilibrio"):
        cambio = modo.cambiar("creacion")
        if cambio.get("error"):
            raise ValueError(cambio["texto"])
    subprocess.Popen(grupo(orden, nombre), env=entorno(), start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _ejecutar(orden):
    # Se pasa la lista tal cual, sin intérprete de comandos.
    proceso = subprocess.Popen(orden, env=entorno(), start_new_session=True)
    previas = {}

    def reenviar(numero, _):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proceso.pid, numero)

    try:
        for numero in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            previas[numero] = signal.signal(numero, reenviar)
        codigo = proceso.wait()
        return codigo if codigo >= 0 else 128 - codigo
    finally:
        for numero, anterior in previas.items():
            signal.signal(numero, anterior)


def render(orden):
    """Sigue un trabajo en primer plano. No deduce que cerrar una ventana equivale a terminar."""
    if not orden:
        raise ValueError(t("Falta la orden de render", "Missing render command"))
    with (comun.carpeta_sesion() / "render.lock").open("a") as bloqueo:
        try:
            fcntl.flock(bloqueo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as e:
            raise ValueError(t("Ya se está siguiendo un render", "Already monitoring a render")) from e
        anterior = modo.actual()
        if anterior not in ("normal", "creacion", "render", "equilibrio"):
            raise ValueError(t("Sal del modo actual antes de renderizar", "Leave the current mode before rendering"))
        if aviso := modo.impedimento("render"):
            raise ValueError(aviso["texto"])
        cambiar = anterior in ("normal", "creacion")
        actual = modo.cambiar("render") if cambiar else modo.estado()
        if actual.get("error"):
            raise ValueError(actual["texto"])
        codigo = 1
        try:
            codigo = _ejecutar(grupo(orden, "render") if anterior == "equilibrio" else orden)
            return codigo
        finally:
            # Respetar una decisión posterior de la persona, incluso si volvió a Render.
            final = modo.estado()
            if cambiar and final["modo"] == "render" and final.get("desde") == actual.get("desde"):
                modo.cambiar(anterior)
            if not radeon.protegido():
                comun.avisar(t("Creación 3D", "3D creation"),
                             t("Render terminado", "Render complete") if not codigo else
                             t("El render no terminó correctamente", "Render did not finish successfully"),
                             "andromeda-modos")
