"""Pesos relativos de CPU en Equilibrio y al probar juegos. Solo para scopes privados de aplicaciones del usuario.

systemd --user conserva un cambio en ejecución aunque muera quien lo pidió. Antes de pedirlo
guardamos el peso original y la invocación de la unidad para que ExecStopPost pueda deshacerlo.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import re
from pathlib import Path

from . import comun

SISTEMA = "org.freedesktop.systemd1"
SIN_PESO = (1 << 64) - 1                      # CPUWeight sin configurar, distinto de un 100 explícito
PROC = Path("/proc")
GRUPOS = Path("/sys/fs/cgroup")
APPS = {
    "ia": {"ollama", "llama-server", "llama-cli", "llama-run", "llamafile", "lmstudio", "lm-studio", "LM Studio",
           "andromeda-prisma-agent", "andromeda-engine-agent"},
    "3d": {"blender", "godot", "godot4", "Godot", "FreeCAD", "freecad", "openscad",
           "andromeda-prisma", "Andromeda-Prisma", "AndromedaPrisma", "Andromeda Prisma",
           "andromeda-engine", "Andromeda-Engine", "AndromedaEngine", "Andromeda Engine"},
    "musica": {"ardour", "ardour7", "ardour8", "ardour9", "reaper", "carla", "carla-rack", "guitarix",
               "bitwig-studio", "BitwigStudio", "qtractor", "lmms", "audacity", "musescore", "MuseScore4"},
    "juegos": {"steam", "gamescope", "lutris", "heroic", "supertuxkart", "xonotic", "0ad", "warzone2100"},
}
CLASE = {nombre: clase for clase, apps in APPS.items() for nombre in apps}
TERMINAL = re.compile(r"terminal|konsole|ptyxis|alacritty|kitty|wezterm|ghostty|xterm|yakuake|tilix|tmux|"
                      r"\b(?:sh|bash|dash|zsh|ksh|fish|tcsh|nu|pwsh|screen|foot|st)\b", re.I)


def _app(unidad):
    return (isinstance(unidad, str) and re.fullmatch(r"app-(?:[\w.:-]|\\x[\da-f]{2})+\.scope", unidad, re.ASCII)
            and not TERMINAL.search(unidad))


def _base():
    uid = os.getuid()
    return f"/user.slice/user-{uid}.slice/user@{uid}.service/app.slice"


def _aplicacion(grupo):
    """Clasifica un grupo privado entero y encuentra las pruebas de juego dentro de él."""
    with os.scandir(grupo) as contenido:
        if any(ruta.is_dir() for ruta in contenido):
            return None, {}
    pids = set((grupo / "cgroup.procs").read_text().split())
    clases, procesos = set(), {}
    # Un portátil que la persona vinculó expresamente puede tener un nombre propio.
    vinculo = re.fullmatch(r"app-andromeda-(engine|prisma)-[0-9]+\.scope", grupo.name)
    raices = set()
    for pid in pids:
        ruta = PROC / pid
        estado = dict(linea.split(":", 1) for linea in (ruta / "status").read_text().splitlines() if ":" in linea)
        if estado["Uid"].split() != [str(os.getuid())] * 4:
            return None, {}
        if (ruta / "cgroup").read_text().strip() != f"0::{_base()}/{grupo.name}":
            return None, {}
        exe = (ruta / "exe").readlink()
        nombre = exe.name
        if TERMINAL.search(nombre):
            return None, {}
        padre = estado["PPid"].strip()
        procesos[pid] = (exe, padre, estado.get("NSpid", pid).split()[-1])
        if nombre in {"bwrap", "flatpak", "xdg-dbus-proxy"}:
            continue
        if padre not in pids:
            raices.add(exe)
        if nombre in CLASE:
            clases.add(CLASE[nombre])
        elif re.fullmatch(r"ardour-[0-9]+(?:\.[0-9]+){1,2}", nombre):
            clases.add("musica")
        elif _motor(nombre):
            clases.add("3d")
        elif padre not in pids:
            if not vinculo:
                return None, {}
            clases.add("3d")
    if len(clases) != 1 or len(raices) > 1:
        return None, {}                                  # incluye mezclas agente + editor
    clase = clases.pop()
    juegos = {}
    if clase == "3d" and len(procesos) > 1:
        for pid, (exe, padre, _) in procesos.items():
            if padre not in procesos or procesos[padre][0] != exe:
                continue
            if _motor(exe.name) or (vinculo and vinculo[1] == "engine" and exe in raices):
                if _es_partida(_orden(padre), _orden(pid), procesos[padre][2]):
                    juegos[int(pid)] = inicio(int(pid))
    return clase, juegos


def _motor(nombre):
    return nombre in {"andromeda-engine", "Andromeda-Engine", "AndromedaEngine", "Andromeda Engine", "godot", "godot4", "Godot"} or bool(
        re.fullmatch(r"Godot_v\d+(?:\.\d+){1,2}-stable(?:_mono)?_linux\.(?:x86_64|arm64)", nombre)
        or re.fullmatch(r"(?:godot|andromeda-engine)\.linuxbsd\.editor\.(?:x86_64|arm64)(?:\.mono)?", nombre))


def _orden(pid):
    # Solo las opciones del motor. Ningún argumento del proyecto sale de esta función.
    with (PROC / pid / "cmdline").open("rb") as f:
        args = f.read(16384).split(b"\0")[1:-1]
    return args[:next((i for i, a in enumerate(args) if a in (b"--", b"++")), len(args))]


def _es_partida(editor, hijo, padre):
    """F5/F6 crea otro proceso del motor. No contar el gestor, otras ediciones, scripts o exportaciones."""
    if any(a in hijo for a in (b"--editor", b"-e", b"--project-manager", b"-p", b"--import", b"--script", b"-s",
                               b"--write-movie", b"--check-only")) or any(a.startswith(b"--export") for a in hijo):
        return False
    if b"--editor-pid" in hijo:
        i = hijo.index(b"--editor-pid") + 1
        return i < len(hijo) and hijo[i] == padre.encode() and (b"--path" in hijo or b"--scene" in hijo)
    return (b"--editor" in editor or b"-e" in editor) and b"--remote-debug" in hijo and b"--path" in hijo


def inicio(pid):
    # Campo 22 de /proc/<pid>/stat. El nombre de proceso entre paréntesis puede contener ) y espacios.
    return int((PROC / str(pid) / "stat").read_bytes().rsplit(b")", 1)[-1].split()[19])


def _grupos(solo_motor=False):
    for grupo in (GRUPOS / _base().lstrip("/")).glob("app-*.scope"):
        if solo_motor and not re.search(r"engine|godot", grupo.name, re.I):
            continue                                    # en Edición ni siquiera inspeccionar las otras aplicaciones
        if _app(grupo.name):
            try:
                clase, pruebas = _aplicacion(grupo)
            except (OSError, KeyError, IndexError, ValueError):
                continue                              # se cerró o no podemos identificarla con certeza
            if clase:
                yield grupo.name, clase, pruebas


def partidas():
    return {grupo: pruebas for grupo, _, pruebas in _grupos(solo_motor=True) if pruebas}


def _objetivos(pesos):
    activos = {k: v for k, v in pesos.items() if k in APPS and type(v) is int and 1 <= v <= 10000}
    objetivos = {}
    if activos:
        for grupo, clase, pruebas in _grupos():
            # En Equilibrio se respeta la selección. Sin Juegos, el editor sigue siendo 3D.
            if pruebas and "juegos" in activos:
                clase = "juegos"
            if clase in activos:
                objetivos[grupo] = activos[clase]
    return objetivos


class _Sesion:
    def __init__(self, dbus):
        self.dbus = dbus
        self.bus = dbus.SessionBus()
        objeto = self.bus.get_object(SISTEMA, "/org/freedesktop/systemd1", introspect=False)
        self.gestor = dbus.Interface(objeto, SISTEMA + ".Manager")

    def leer(self, unidad):
        try:
            ruta = self.gestor.GetUnit(unidad, timeout=1)
        except self.dbus.DBusException as error:
            if error.get_dbus_name() == SISTEMA + ".NoSuchUnit":
                return None
            raise
        objeto = self.bus.get_object(SISTEMA, ruta, introspect=False)
        datos = self.dbus.Interface(objeto, "org.freedesktop.DBus.Properties")

        def leer(tipo, clave):
            return datos.Get(SISTEMA + tipo, clave, timeout=1)

        if leer(".Unit", "Id") != unidad or leer(".Unit", "ActiveState") != "active":
            return None
        if leer(".Scope", "ControlGroup") != f"{_base()}/{unidad}":
            return None
        invocacion = bytes(leer(".Unit", "InvocationID")).hex()
        peso = int(leer(".Scope", "CPUWeight"))
        if len(invocacion) != 32 or not int(invocacion, 16) or not (0 <= peso <= 10000 or peso == SIN_PESO):
            return None
        return invocacion, peso

    def poner(self, unidad, valor):
        cambio = self.dbus.Array([("CPUWeight", self.dbus.UInt64(valor, variant_level=1))], signature="(sv)")
        self.gestor.SetUnitProperties(unidad, True, cambio, timeout=1)


def _efectivo(unidad):
    """El valor que está usando el núcleo, si la sesión dispone del controlador de CPU."""
    try:
        return int((GRUPOS / _base().lstrip("/") / unidad / "cpu.weight").read_text())
    except (OSError, ValueError):
        return None


def _registro(datos):
    """Nunca restaurar nombres arbitrarios ni valores parciales de un archivo dañado."""
    if not isinstance(datos, dict):
        return {}
    return {unidad: ficha for unidad, ficha in datos.items()
            if _app(unidad) and isinstance(ficha, dict) and isinstance(ficha.get("id"), str)
            and type(ficha.get("original")) is int and (0 <= ficha["original"] <= 10000 or ficha["original"] == SIN_PESO)
            and type(ficha.get("puesto")) is int and 1 <= ficha["puesto"] <= 10000
            and ("pendiente" not in ficha or type(ficha["pendiente"]) is int
                 and (0 <= ficha["pendiente"] <= 10000 or ficha["pendiente"] == SIN_PESO))}


class Pesos:
    def __init__(self):
        self.manuales = set()

    def aplicar(self, pesos: dict[str, int]) -> int:
        """Cuántas aplicaciones tienen ahora un peso puesto y comprobado por este modo."""
        return self._aplicar(_objetivos(pesos))

    def jugar(self, grupos):
        """Solo en Edición y solo los grupos que aún contienen las mismas partidas."""
        actuales = partidas() if grupos else {}
        return self._aplicar({u: 180 for u, p in grupos.items() if p and actuales.get(u) == p})

    def _aplicar(self, objetivos):
        ajustados = 0
        try:
            import dbus
        except ImportError:
            return 0
        try:
            ruta = comun.carpeta_sesion() / "pesos.json"
            if not objetivos and not comun.leer_json(ruta):
                return 0
            sesion = _Sesion(dbus)
            with comun.json_a_solas(ruta, lambda: _registro(comun.leer_json(ruta))) as registro:
                for unidad in registro.keys() | objetivos.keys():
                    try:
                        ajustados += self._ajustar(sesion, registro, ruta, unidad, objetivos.get(unidad))
                    except dbus.DBusException as error:
                        if error.get_dbus_name() in ("org.freedesktop.DBus.Error.NoReply", "org.freedesktop.DBus.Error.Disconnected"):
                            break                         # no bloquear el escritorio si no hay bus
        except (dbus.DBusException, OSError, ValueError):
            pass
        return ajustados

    def _ajustar(self, sesion, registro, ruta, unidad, objetivo):
        actual = sesion.leer(unidad)
        ficha = registro.get(unidad)
        if not actual or ficha and actual[0] != ficha["id"]:
            registro.pop(unidad, None)                    # otro arranque de la app, aunque se llame igual
            return 0
        identidad, peso = actual
        if (unidad, identidad) in self.manuales:
            return 0
        efectivo = _efectivo(unidad)
        if (ficha and peso not in (ficha["puesto"], ficha.get("pendiente"))
                or efectivo is not None and efectivo != (100 if peso == SIN_PESO else peso)):
            self.manuales.add((unidad, identidad))        # alguien lo ajustó por su cuenta
            registro.pop(unidad, None)
            return 0
        original = ficha["original"] if ficha else peso
        if objetivo is None or objetivo == original:
            if ficha and peso == original:
                del registro[unidad]                      # se interrumpió antes de que cambiara el peso
            elif ficha and sesion.leer(unidad) == actual:
                sesion.poner(unidad, original)
                if sesion.leer(unidad) == (identidad, original):
                    del registro[unidad]
            return 0
        if peso != objetivo:
            # Hasta confirmar el cambio, soltar debe reconocer tanto el peso anterior como el nuevo.
            registro[unidad] = {"id": identidad, "original": original, "puesto": objetivo, "pendiente": peso}
            comun.escribir_json(ruta, registro)
            if sesion.leer(unidad) != actual:
                return 0
            sesion.poner(unidad, objetivo)
            if sesion.leer(unidad) != (identidad, objetivo):
                return 0
        registro[unidad] = {"id": identidad, "original": original, "puesto": objetivo}
        return int(_efectivo(unidad) == objetivo)

    def cerrar(self):
        self.aplicar({})


def restaurar():
    """También desde el ExecStopPost de systemd, tras una salida inesperada."""
    Pesos().cerrar()
