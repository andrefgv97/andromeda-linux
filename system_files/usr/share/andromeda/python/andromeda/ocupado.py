"""Saber si conviene no estorbar: ¿alguien está grabando, jugando o sin corriente?

Lo usan Ecos (pausa la copia) y las cabinas (congelan a los agentes mientras grabas).

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import subprocess
from pathlib import Path

# Flujos que escuchan sin que eso sea «estar grabando»: la memoria de «Se me fue» y la
# prueba de sonido del Modo Estudio.
SIN_GRABAR = {"andromeda-semefue", "andromeda-prueba"}


def _graban(nodos):
    """Lo que dicen de sí los nodos de quien graba, o de un estudio (JACK) trabajando."""
    for nodo in nodos:
        info = nodo.get("info") or {}
        p = info.get("props") or {}
        if info.get("state") != "running" or p.get("node.name") in SIN_GRABAR:
            continue
        if str(p.get("stream.monitor", "")).lower() == "true":       # un medidor de volumen
            continue
        if p.get("media.class") == "Stream/Input/Audio" or (p.get("client.api") == "jack" and not p.get("media.class")):
            yield p


def grabando(nodos=None):
    """¿Alguna app está grabando audio, o hay un estudio (JACK) trabajando?"""
    if nodos is None:
        try:
            nodos = json.loads(subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=10).stdout)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return False
    return any(True for _ in _graban(nodos))


def quienes_graban(nodos):
    """Sus programas, por su número. Con el de verdad primero: dentro de un flatpak, el que dice la app es otro."""
    clientes = {o.get("id"): (o.get("info") or {}).get("props") or {} for o in nodos}
    salida = set()
    for p in _graban(nodos):
        suyo = clientes.get(p.get("client.id")) or {}
        de_pulse = "pulse" in str(suyo.get("client.api") or p.get("client.api") or "")       # ese cliente es el traductor
        for dato in (None if de_pulse else suyo.get("pipewire.sec.pid"), p.get("application.process.id"), suyo.get("application.process.id")):
            if str(dato or "").isdigit():
                salida.add(int(dato))
                break
    return salida


def jugando():
    """¿Hay un juego abierto? Steam, gamescope, o algo de Windows con Wine o Proton."""
    for carpeta in Path("/proc").iterdir():
        if not carpeta.name.isdigit():
            continue
        try:
            if (carpeta / "comm").read_text().strip() in ("wineserver", "gamescope", "gamescope-wl"):
                return True
            if b"SteamLaunch" in (carpeta / "cmdline").read_bytes()[:400]:
                return True
        except OSError:
            continue
    return False


def con_poca_bateria(menos_de=30):
    """¿Laptop desconectada y con poca batería? (Las de mandos y ratones no cuentan.)"""
    for fuente in Path("/sys/class/power_supply").glob("*"):
        try:
            if (fuente / "type").read_text().strip() != "Battery" or (fuente / "scope").exists():
                continue
            if (fuente / "status").read_text().strip() == "Discharging" and int((fuente / "capacity").read_text()) < menos_de:
                return True
        except (OSError, ValueError):
            continue
    return False
