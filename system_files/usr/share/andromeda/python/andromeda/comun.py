"""Idioma, colores, carpetas, fechas y avisos: lo común a los programas de Andromeda.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import contextlib
import copy
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


# ── Idioma ───────────────────────────────────────────────────────────────────
def _idioma():
    for variable in ("LC_ALL", "LC_MESSAGES", "LANG"):
        if os.environ.get(variable):
            return os.environ[variable]
    return ""


ES = _idioma().startswith("es")


def t(es, en):
    """El texto en el idioma del sistema: español, o inglés en cualquier otro."""
    return es if ES else en


# ── Terminal ─────────────────────────────────────────────────────────────────
class Color:
    """Los colores del comando andromeda; vacíos si la salida no es una terminal."""

    _si = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
    # En una terminal clara (Konsole lo dice en COLORFGBG: «letra;fondo»), los mismos colores en tinta.
    _clara = os.environ.get("COLORFGBG", "").endswith(";15")
    negrita = "\033[1m" if _si else ""
    tenue = "\033[2m" if _si else ""
    fin = "\033[0m" if _si else ""
    violeta = ("\033[38;2;90;53;200m" if _clara else "\033[38;2;139;92;246m") if _si else ""
    cian = ("\033[38;2;11;107;124m" if _clara else "\033[38;2;34;211;238m") if _si else ""
    rosa = ("\033[38;2;168;42;114m" if _clara else "\033[38;2;244;114;182m") if _si else ""
    verde = "\033[32m" if _si else ""
    amarillo = "\033[33m" if _si else ""
    rojo = "\033[31m" if _si else ""


def titulo(texto, detalle=""):
    print(f"\n  {Color.violeta}{Color.negrita}✦ {texto}{Color.fin}" + (f"  {Color.tenue}{detalle}{Color.fin}" if detalle else ""))


def fila(nombre, valor):
    print(f"  {Color.cian}{nombre:<15}{Color.fin} {valor}")


def salir(es, en, codigo=1):
    """Termina con un mensaje de error."""
    print(f"{Color.rojo}{t(es, en)}{Color.fin}", file=sys.stderr)
    sys.exit(codigo)


def preguntar(es, en):
    """Sí o no en la terminal; sin terminal cuenta como no."""
    if not sys.stdin.isatty():
        return False
    try:
        respuesta = input(f"{t(es, en)} {t('[s/N]', '[y/N]')} ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return respuesta in ("s", "si", "sí", "y", "yes")


# ── Carpetas ─────────────────────────────────────────────────────────────────
def casa():
    return Path.home()


def _xdg(variable, *omision):
    valor = os.environ.get(variable)
    return Path(valor) if valor and valor.startswith("/") else casa().joinpath(*omision)


def carpeta_config():
    """~/.config/andromeda"""
    return _xdg("XDG_CONFIG_HOME", ".config") / "andromeda"


def carpeta_datos():
    """~/.local/share/andromeda"""
    return _xdg("XDG_DATA_HOME", ".local", "share") / "andromeda"


def carpeta_estado():
    """~/.local/state/andromeda"""
    return _xdg("XDG_STATE_HOME", ".local", "state") / "andromeda"


def carpeta_cache():
    """~/.cache/andromeda: lo que se puede borrar sin perder nada."""
    return _xdg("XDG_CACHE_HOME", ".cache") / "andromeda"


def carpeta_sesion():
    """$XDG_RUNTIME_DIR/andromeda: en memoria, se borra al cerrar sesión."""
    ruta = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}") / "andromeda"
    ruta.mkdir(mode=0o700, parents=True, exist_ok=True)
    return ruta


def carpeta_usuario(clave, es, en):
    """Una carpeta de XDG del usuario, p. ej. carpeta_usuario("MUSIC", "Música", "Music")."""
    archivo = _xdg("XDG_CONFIG_HOME", ".config") / "user-dirs.dirs"
    try:
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            m = re.match(rf'\s*XDG_{clave}_DIR="(.*)"\s*$', linea)
            if m:
                valor = Path(m.group(1).replace("$HOME", str(casa())))
                if valor != casa():
                    return valor
    except OSError:
        pass
    for nombre in (es, en):
        if (casa() / nombre).is_dir():
            return casa() / nombre
    return casa() / t(es, en)


# ── Archivos JSON ────────────────────────────────────────────────────────────
def leer_json(ruta, omision=None):
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return omision


def escribir_json(ruta, datos, modo=0o600):
    """Escribe de una sola vez: quien lo lea ve el archivo viejo o el nuevo, nunca medio."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fd, temporal = tempfile.mkstemp(prefix=f".{ruta.name}.", dir=ruta.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=1)
            f.write("\n")
        os.chmod(temporal, modo)
        os.replace(temporal, ruta)
    except BaseException:
        Path(temporal).unlink(missing_ok=True)
        raise


@contextlib.contextmanager
def json_a_solas(ruta, leer):
    """Un archivo que cambian varios programas: lo que da «leer», sin que nadie más lo toque mientras tanto. Al salir se
    guarda, si cambió."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta.with_suffix(".lock"), "w") as candado:
        fcntl.flock(candado, fcntl.LOCK_EX)
        datos = leer()
        antes = copy.deepcopy(datos)
        yield datos
        if datos != antes:
            escribir_json(ruta, datos)


# ── Fechas y tamaños ─────────────────────────────────────────────────────────
_MESES_ES = "ene feb mar abr may jun jul ago sep oct nov dic".split()
_MESES_EN = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def fecha(segundos, con_hora=True, separador=":"):
    """«14 dic 2026, 18:30» (o «14 Dec 2026, 18:30»), en la hora del equipo."""
    f = time.localtime(segundos)
    mes = (_MESES_ES if ES else _MESES_EN)[f.tm_mon - 1]
    dia = f"{f.tm_mday} {mes} {f.tm_year}"
    return f"{dia}, {f.tm_hour:02d}{separador}{f.tm_min:02d}" if con_hora else dia


def hace(segundos):
    """«hace 5 minutos» desde un momento dado."""
    d = max(0, int(time.time() - segundos))
    if d < 60:
        return t("hace un momento", "just now")
    for tope, divisor, es1, esn, en1, enn in (
            (3600, 60, "minuto", "minutos", "minute", "minutes"),
            (86400, 3600, "hora", "horas", "hour", "hours"),
            (86400 * 60, 86400, "día", "días", "day", "days"),
            (1 << 62, 86400 * 30, "mes", "meses", "month", "months")):
        if d < tope:
            n = d // divisor
            return t(f"hace {n} {es1 if n == 1 else esn}", f"{n} {en1 if n == 1 else enn} ago")


def tamano(octetos):
    """«1.4 GB»: múltiplos de 1000, como los anuncian los discos."""
    valor = float(octetos)
    for unidad in ("B", "kB", "MB", "GB", "TB"):
        if valor < 1000 or unidad == "TB":
            return f"{valor:.0f} {unidad}" if unidad in ("B", "kB") else f"{valor:.1f} {unidad}"
        valor /= 1000


def cuantos(n, uno, varios):
    """«1 cambio», «3 cambios»: el número con su palabra."""
    return f"{n:,} {uno if n == 1 else varios}"


def minutos(segundos):
    """«4:07»"""
    s = max(0, int(segundos))
    return f"{s // 60}:{s % 60:02d}"


def en_un_renglon(texto, largo):
    """Lo que escribió otro (un agente, por ejemplo), para enseñarlo: en un renglón y sin letras invisibles, que en la
    terminal mueven el cursor o voltean lo que se lee."""
    return re.sub(r"\s+", " ", re.sub(r"[\x00-\x08\x0e-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]", "", str(texto))).strip()[:largo]


# ── Avisos del escritorio ────────────────────────────────────────────────────
def avisar(resumen, cuerpo="", icono="andromeda-logo", app="Andromeda", urgente=False, reemplaza=None):
    """Una notificación de Plasma. Devuelve su número (para reemplazarla) o None."""
    if not shutil.which("notify-send"):
        return None
    orden = ["notify-send", "--print-id", f"--app-name={app}", f"--icon={icono}"]
    if urgente:
        orden.append("--urgency=critical")
    if reemplaza:
        orden.append(f"--replace-id={reemplaza}")
    try:
        hecho = subprocess.run([*orden, "--", resumen, cuerpo], capture_output=True, text=True, timeout=10)
        return int(hecho.stdout.strip()) if hecho.returncode == 0 and hecho.stdout.strip() else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
