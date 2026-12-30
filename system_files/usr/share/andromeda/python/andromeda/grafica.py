"""Cuánta memoria puede tomar la gráfica que vive dentro del procesador (AMD), y cómo cambiarlo.

Esa gráfica no trae memoria propia: usa la del equipo. El núcleo le deja tomar hasta la mitad, y con un modelo de IA grande
se queda corta: lo que no entra lo hace el procesador, más despacio. El tope no aparta nada, solo dice hasta dónde puede
llegar; lo que la gráfica no use sigue siendo memoria del equipo.

  de qué depende   de ttm.pages_limit. amdgpu lo lee una sola vez, al arrancar, y con eso fija su tope: por eso cambiarlo
                   pide reiniciar (amdgpu_ttm.c y ttm_tt.c de Linux 7.3). amdgpu.gttsize hacía lo mismo y está en desuso.
  cuánto           toda la memoria menos una reserva para lo demás: 6 GB, o un octavo en los equipos grandes
  dónde queda      en los argumentos de arranque de este equipo (rpm-ostree kargs): sobrevive a las actualizaciones y se
                   quita igual de fácil
  a quién          solo a las gráficas integradas de AMD. NVIDIA, las tarjetas sueltas, ARM y las máquinas virtuales no
                   pasan por aquí

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import re
import subprocess
from pathlib import Path

from . import comun, ia
from .comun import t

GIB = 1 << 30
PARAMETRO = "ttm.pages_limit"
PAGINA = os.sysconf("SC_PAGE_SIZE")
RESERVA = 6 * GIB                # el escritorio, un navegador y un estudio abiertos, con algo de aire


def _leer(ruta):
    try:
        return Path(ruta).read_text(errors="replace").strip()
    except OSError:
        return ""


# ── Las cuentas ──────────────────────────────────────────────────────────────
def reserva(total):
    return max(RESERVA, total // 8)


def propuesta(total):
    """Hasta dónde conviene dejarla llegar, en GB cerrados. 0 si la mitad de fábrica ya es lo mejor para este equipo."""
    gigas = int((total - reserva(total)) // GIB)
    return gigas if gigas * GIB > total // 2 + GIB // 2 else 0


def mayor(total):
    """Lo más que se acepta si alguien lo pide a mano: siempre quedan 4 GB para el equipo."""
    return int((total - 4 * GIB) // GIB)


def paginas(gigas):
    return int(gigas * GIB // PAGINA)


# ── Cómo está ────────────────────────────────────────────────────────────────
def integrada():
    """La carpeta de la gráfica integrada de AMD en /sys, o None."""
    return next((a for a in ia.tarjetas() if ia.comparte(a)), None)


def _sello():
    """Cambia en cada arranque: dice si lo que se pidió ya se aplicó o sigue esperando el reinicio."""
    return _leer("/proc/sys/kernel/random/boot_id")


def _pedido():
    dato = comun.leer_json(ia.ruta_config())
    dato = dato.get("grafica") if isinstance(dato, dict) else None
    return dato if isinstance(dato, dict) and dato.get("arranque") == _sello() and isinstance(dato.get("gigas"), int) else None


def estado():
    """{"aplica"} y, si aplica: la memoria del equipo, la que el BIOS le aparta a la gráfica, su tope, el que conviene y lo
    que espera al reinicio (0 es volver a lo de fábrica)."""
    aparato = integrada()
    if aparato is None:
        return {"aplica": False}
    total = ia.memoria()["total"]
    tope = int(_leer(aparato / "mem_info_gtt_total") or 0)
    pedido = _pedido()
    return {"aplica": True, "total": total, "aparte": int(_leer(aparato / "mem_info_vram_total") or 0), "tope": tope, "conviene": propuesta(total),
            "cambiado": f"{PARAMETRO}=" in _leer("/proc/cmdline"), "pendiente": pedido["gigas"] if pedido else None,
            "bios": (aparato / "uma/carveout_options").exists()}


# ── Cambiarlo ────────────────────────────────────────────────────────────────
def _argumentos(*orden, espera=30):
    """rpm-ostree kargs: sin nada más, los del próximo arranque. Para cambiarlos, él mismo pide la contraseña."""
    return subprocess.run(["rpm-ostree", "kargs", *orden], capture_output=True, text=True, timeout=espera)


def cambiar(gigas):
    """Deja el tope en esos GB desde el próximo arranque; con 0, como viene de fábrica. Contesta el estado, con «error» y
    «texto» si no se pudo."""
    e = estado()
    if not e["aplica"]:
        return {**e, "error": "no-aplica", "texto": t("La gráfica de este equipo no comparte memoria con el procesador como las integradas de AMD: aquí no hay nada que cambiar.",
                                                      "This computer's graphics do not share memory with the processor the way AMD's integrated ones do: there is nothing to change.")}
    if gigas and not 1 <= gigas <= mayor(e["total"]):
        return {**e, "error": "cuanto", "texto": t(f"En este equipo puede ser de 1 a {mayor(e['total'])} GB: lo demás se queda para el sistema.", f"On this computer it can be 1 to {mayor(e['total'])} GB: the rest stays with the system.")}
    try:
        hay = [x for x in _argumentos().stdout.split() if x.startswith(f"{PARAMETRO}=")]
        quiere = f"{PARAMETRO}={paginas(gigas)}" if gigas else None
        if hay != ([quiere] if quiere else []):
            hecho = _argumentos(*(f"--delete-if-present={x}" for x in hay), *([f"--append={quiere}"] if quiere else []), espera=900)
            if hecho.returncode != 0:
                return {**e, **_por_que(hecho.stderr)}
    except (OSError, subprocess.TimeoutExpired) as error:
        return {**e, "error": "rpm-ostree", "texto": t("No se pudo cambiar cómo arranca el equipo.", "Could not change how the computer starts."), "detalle": str(error)[-200:]}
    dato = comun.leer_json(ia.ruta_config())
    comun.escribir_json(ia.ruta_config(), {**(dato if isinstance(dato, dict) else {}), "grafica": {"gigas": gigas, "arranque": _sello()}})
    nuevo = estado()
    # Si se pidió justo lo que ya está puesto, no hay nada que esperar.
    if (gigas and abs(nuevo["tope"] - gigas * GIB) < GIB // 4) or (not gigas and not nuevo["cambiado"]):
        nuevo["pendiente"] = None
        comun.escribir_json(ia.ruta_config(), {k: v for k, v in (comun.leer_json(ia.ruta_config()) or {}).items() if k != "grafica"})
    return nuevo


def _por_que(dicho):
    if re.search(r"(?i)not ?authorized|authentication|dismissed", dicho):
        return {"error": "permiso", "texto": t("No se cambió nada: hacía falta tu contraseña.", "Nothing changed: it needed your password.")}
    if re.search(r"(?i)transaction in progress|busy", dicho):
        return {"error": "ocupado", "texto": t("Hay una actualización en camino. Inténtalo cuando termine.", "An update is on its way. Try again when it finishes.")}
    return {"error": "rpm-ostree", "texto": t("No se pudo cambiar cómo arranca el equipo.", "Could not change how the computer starts."), "detalle": dicho.strip()[-200:]}
