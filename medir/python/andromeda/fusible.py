"""El fusible: si la memoria se acaba, se funde el modelo y no lo que estabas haciendo.

Cuando ya no queda memoria, el núcleo de Linux cierra el programa que más ocupa. Con un modelo en la gráfica integrada
eso falla: lo que tiene ahí no se le apunta a ningún programa, así que al núcleo le parece chico y cierra otra cosa: el
navegador, el estudio o la toma que se estaba grabando.

Con el modo IA o el Estudio puestos, el fusible:

  marca      cada motor (Ollama, llama.cpp, RamaLama) queda como lo primero que el núcleo puede cerrar
  espera     el núcleo avisa solo cuando los programas se quedan detenidos por falta de memoria; mientras, no gasta nada
  se funde   si de verdad ya no queda, saca el modelo: primero se lo pide a su motor y, si no contesta, lo cierra

Un Ollama que corre como servicio lleva además lo suyo con la perilla en cualquier posición: ver
/usr/lib/systemd/oomd/rules.d/andromeda-fusible.oomrule.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import contextlib
import os
import signal
import subprocess
import threading
import time
from pathlib import Path

from . import ia

PRESION = "/proc/pressure/memory"
# Todos los programas detenidos a la vez durante 0.2 s de cada 2 s. Sin ser administrador, el núcleo solo deja vigilar
# de 2 en 2 segundos.
AVISO = "full 200000 2000000"
PRIMERO = 1000                   # lo más alto que hay: el núcleo lo cierra antes que a cualquier otro
REPASO = 10                      # cada cuántos segundos se marca a los motores que se hayan abierto
PACIENCIA = 2.0                  # lo que se espera a que un motor suelte el modelo por las buenas


# ── Los motores ──────────────────────────────────────────────────────────────
def motores(raiz="/proc"):
    """Los programas que tienen un modelo adentro: [{"pid", "programa"}]. El Ollama que contesta no cuenta, solo el que
    abre para cada modelo: así, al cerrarlo, Ollama sigue abierto."""
    salida = []
    for carpeta in Path(raiz).iterdir():
        if not carpeta.name.isdigit():
            continue
        try:
            programa = (carpeta / "comm").read_text().strip()
            if programa != "ollama" and programa != "llama" and not programa.startswith("llama-"):
                continue
            if programa == "ollama" and (carpeta / "cmdline").read_bytes().split(b"\0")[1:2] != [b"runner"]:
                continue
        except OSError:
            continue
        salida.append({"pid": int(carpeta.name), "programa": programa})
    return sorted(salida, key=lambda m: m["pid"])


def marcar(raiz="/proc"):
    """Que el núcleo los cierre primero si se queda sin memoria. Devuelve cuántos quedaron marcados."""
    marcados = 0
    for m in motores(raiz):
        ruta = Path(raiz, str(m["pid"]), "oom_score_adj")
        try:
            if int(ruta.read_text()) < PRIMERO:
                ruta.write_text(str(PRIMERO))
            marcados += 1
        except (OSError, ValueError):                        # es de otro usuario: un Ollama de sistema ya viene marcado
            continue
    return marcados


# ── ¿De verdad ya no queda? ──────────────────────────────────────────────────
def piso(total):
    """Por debajo de esto ya no hay de dónde: lo que queda es lo que el núcleo aparta para sí mismo."""
    return int(max(384 << 20, total * 0.025))


def agotada(m=None):
    m = m or ia.memoria()
    return m["total"] > 0 and m["libre"] < piso(m["total"])


# ── Fundirse ─────────────────────────────────────────────────────────────────
def _vive(pid):
    return Path("/proc", str(pid)).exists()


def _cerrar(pid, contenedor=""):
    """Por las buenas y, si no se va, a la fuerza. True si ya no está."""
    for senal, espera in ((signal.SIGTERM, PACIENCIA), (signal.SIGKILL, 3.0)):
        try:
            os.kill(pid, senal)
        except ProcessLookupError:
            return True
        except PermissionError:
            if not contenedor:
                return False
            with contextlib.suppress(OSError, subprocess.TimeoutExpired):
                subprocess.run(["podman", "kill", "--signal", senal.name.removeprefix("SIG"), contenedor], capture_output=True, timeout=5)
        hasta = time.monotonic() + espera
        while time.monotonic() < hasta:
            if not _vive(pid):
                return True
            time.sleep(0.05)
    return not _vive(pid)


def fundir(*, basta=lambda: not agotada()):
    """Saca los modelos de la memoria hasta que vuelva a haber. → [{"nombre", "motor", "bytes", "cerrado"}]"""
    puestos = ia.cargados()
    antes, fuera = {m["pid"] for m in motores()}, []
    solto, quedan = ia.soltar(puestos)
    if solto:
        hasta = time.monotonic() + PACIENCIA
        while time.monotonic() < hasta and not basta():
            time.sleep(0.1)
        fuera += [{**m, "cerrado": False} for m in solto]
    if basta() and fuera:
        return fuera
    # No alcanzó, o el motor seguía contestando: se cierra lo que tenga el modelo adentro.
    contenedores = {s["pid"]: s["contenedor"] for s in ia.servidores()}
    for m in motores():
        if m["pid"] not in antes or not _cerrar(m["pid"], contenedores.get(m["pid"], "")):
            continue
        suyo = next((x for x in quedan if x.get("pid") == m["pid"]), None)
        if suyo:
            fuera.append({**suyo, "cerrado": True})
        elif not fuera:
            fuera.append({"nombre": m["programa"], "motor": m["programa"], "bytes": 0, "cerrado": True})
        if basta():
            break
    return fuera


class Fusible:
    """Se cuelga del bucle del servicio que lo use. «al_fundirse» recibe lo que se soltó."""

    def __init__(self, al_fundirse):
        self.al_fundirse = al_fundirse
        self.presion = None
        self.trabajando = False
        self.fuentes = []

    @property
    def puesto(self):
        return self.presion is not None

    def poner(self):
        from gi.repository import GLib
        marcar()
        self.fuentes.append(GLib.timeout_add_seconds(REPASO, lambda: marcar() is not None))
        try:
            self.presion = os.open(PRESION, os.O_RDWR | os.O_NONBLOCK)
            os.write(self.presion, AVISO.encode() + b"\0")
        except OSError:                                      # un núcleo sin esta cuenta: quedan las marcas
            if self.presion is not None:
                os.close(self.presion)
            self.presion = None
            return False
        self.fuentes.append(GLib.unix_fd_add_full(GLib.PRIORITY_HIGH, self.presion, GLib.IOCondition.PRI, self.avisaron))
        return True

    def quitar(self):
        from gi.repository import GLib
        for fuente in self.fuentes:
            GLib.source_remove(fuente)
        self.fuentes.clear()
        if self.presion is not None:
            os.close(self.presion)
            self.presion = None

    def avisaron(self, *_):
        """El núcleo dice que hay programas detenidos. No siempre es falta de memoria: una caja con su propio tope también
        lo provoca, así que antes de fundir nada se mira cuánta queda."""
        if not self.trabajando and agotada() and motores():
            self.trabajando = True
            threading.Thread(target=self._fundir, daemon=True).start()
        return True

    def _fundir(self):
        from gi.repository import GLib
        try:
            fuera = fundir()
        finally:
            self.trabajando = False
        if fuera:
            GLib.idle_add(lambda: self.al_fundirse(fuera) and False)
