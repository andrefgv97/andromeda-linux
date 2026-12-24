"""Los cerrojos del Cubo, del lado de quien los pide.

  internet, cámara y memorias USB
               los echa el sistema (andromeda-cerrojos.service), que es el único que puede. Aquí vive la
               conexión con él: mientras dure, lo cerrado sigue cerrado, y al cortarse se abre. También
               si este programa se cae
  micrófono    se callan todos en PipeWire, igual que si los callaras en la barra: ahí se ve, y los
               programas oyen silencio. En el disco queda a cuáles se callaron: si el equipo se apaga
               de golpe, la próxima vez que inicies sesión recuperan la voz

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import functools
import gettext
import json
import os
import queue
import select
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

from gi.repository import GLib

from . import comun, suena

VENTANILLA = "/run/andromeda-cerrojos/ventanilla"
MARCA_PHANTOM = "/run/andromeda-phantom/activo"
PAISES = "/usr/share/iso-codes/json/iso_3166-1.json"
RONDA = 5                                 # segundos entre vuelta y vuelta, para ver que lo cerrado siga cerrado


# ── El micrófono ─────────────────────────────────────────────────────────────
def ruta_marca():
    """A qué micrófonos se les quitó la voz."""
    return comun.carpeta_estado() / "microfono.json"


def microfonos():
    try:
        hecho = subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=10)
        return suena.Grafo(json.loads(hecho.stdout)).entradas()
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []


def callar(nodo, si):
    try:
        return subprocess.run(["wpctl", "set-mute", str(nodo.id), "1" if si else "0"], capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def callados():
    datos = comun.leer_json(ruta_marca())
    return [n for n in datos if isinstance(n, str)] if isinstance(datos, list) else []


def callar_todos():
    """Calla los que tengan voz. A los que ya callaste tú no se les toca, ni al cerrar ni al abrir."""
    suyos = callados()
    # Si le regresaste la voz a uno a mano, manda la persona: no se vuelve a callar.
    nuevos = [n for n in microfonos() if not n.mudo and n.nombre not in suyos]
    if nuevos:
        # Primero se anota: si algo falla a la mitad, se sabe a quién devolvérsela.
        comun.escribir_json(ruta_marca(), [*suyos, *(n.nombre for n in nuevos)])
        for nodo in nuevos:
            callar(nodo, True)


def devolver_voz(paciencia=0):
    """A los que se callaron desde aquí. Los que no estén conectados se quedan anotados para la próxima."""
    limite = time.monotonic() + paciencia
    while pendientes := callados():
        ahora = {n.nombre: n for n in microfonos()}
        quedan = [nombre for nombre in pendientes if nombre not in ahora or not callar(ahora[nombre], False)]
        if quedan:
            comun.escribir_json(ruta_marca(), quedan)
        else:
            ruta_marca().unlink(missing_ok=True)
        if not quedan or time.monotonic() >= limite:
            return
        time.sleep(1)                     # al iniciar sesión, PipeWire tarda en encontrarlos


class Microfono:
    """Mientras esté cerrado, también se callan los que se conecten."""

    def __init__(self, al_cambiar):
        self.al_cambiar = al_cambiar
        self.cerrado = False
        self.mira, self.vigia, self.pronto = None, 0, 0

    def poner(self, cerrado):
        if cerrado and not self.cerrado:
            callar_todos()
            self.vigilar()
        elif self.cerrado and not cerrado:
            self.dejar()
            devolver_voz()
        self.cerrado = cerrado

    @staticmethod
    def esta_cerrado():
        """Como está de verdad. Sin ningún micrófono, nadie puede oír."""
        return all(n.mudo for n in microfonos())

    def vigilar(self):
        try:
            self.mira = subprocess.Popen(["pw-dump", "--monitor"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            return
        self.vigia = GLib.io_add_watch(self.mira.stdout.fileno(), GLib.IO_IN | GLib.IO_HUP, self.algo_paso)

    def algo_paso(self, fd, condicion):
        if condicion & GLib.IO_IN and os.read(fd, 1 << 20):
            if not self.pronto:
                self.pronto = GLib.timeout_add(400, self.repasar)
            return True
        self.vigia = 0                    # PipeWire se reinició: al rato se le vuelve a preguntar
        GLib.timeout_add_seconds(3, lambda: self.cerrado and (self.dejar(), self.vigilar(), self.repasar()) and False)
        return False

    def repasar(self):
        self.pronto = 0
        if self.cerrado:
            callar_todos()
            self.al_cambiar()
        return False

    def dejar(self):
        for fuente in (self.vigia, self.pronto):
            if fuente:
                GLib.source_remove(fuente)
        self.vigia = self.pronto = 0
        if self.mira:
            self.mira.kill()
            self.mira.wait()
            self.mira.stdout.close()
            self.mira = None


# ── Lo que maneja el sistema ─────────────────────────────────────────────────
class Guardia(threading.Thread):
    """Va en su propio hilo: cerrar algo puede tardar un momento, y la ventana no debe esperarlo."""

    def __init__(self):
        super().__init__(daemon=True)
        self.cola = queue.SimpleQueue()
        self.enchufe = self.lector = None
        self.cerrar, self.al_cerrar = "cerrar", None      # lo último que se pidió: si la conexión se cae, se repite
        self.start()

    def pedir(self, orden, al_contestar):
        """Contesta en el hilo del servicio: al_contestar(lo que dijo)."""
        self.cola.put((orden, al_contestar))

    def terminar(self):
        self.cola.put(None)

    def run(self):
        while True:
            try:
                pedido = self.cola.get(timeout=RONDA if self.enchufe else None)
            except queue.Empty:
                # Aquí solo se oye algo cuando se pregunta. Si hay algo que oír es que colgaron.
                if select.select([self.enchufe], [], [], 0)[0]:
                    self.colgar()
                    self.contestar(self.cerrar, self.al_cerrar)
                continue
            if not pedido:
                return self.colgar()
            if pedido[0].startswith("cerrar"):
                self.cerrar, self.al_cerrar = pedido
            self.contestar(*pedido)

    def contestar(self, orden, al_contestar):
        dice = self.decir(orden)
        GLib.idle_add(lambda: al_contestar(dice) and False)

    def colgar(self):
        for cosa in (self.lector, self.enchufe):
            if cosa:
                cosa.close()
        self.enchufe = self.lector = None

    def decir(self, orden):
        for ultimo in (False, True):
            try:
                if not self.enchufe:
                    self.enchufe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    self.enchufe.settimeout(20)
                    self.enchufe.connect(os.environ.get("ANDROMEDA_CERROJOS", VENTANILLA))
                    self.lector = self.enchufe.makefile("r", encoding="utf-8")
                    if orden != self.cerrar and self.cerrar != "cerrar":
                        self.platicar(self.cerrar)
                return self.platicar(orden)
            except (OSError, ValueError) as error:
                self.colgar()
                if ultimo:
                    print(f"cerrojos: {error}", file=sys.stderr, flush=True)
                    return {"error": str(error)}

    def platicar(self, orden):
        self.enchufe.sendall(f"{orden}\n".encode())
        renglon = self.lector.readline()
        if not renglon:
            raise OSError("colgó")
        dice = json.loads(renglon)
        return dice if isinstance(dice, dict) else {}


# ── El camino ────────────────────────────────────────────────────────────────
def phantom_activo():
    return os.path.exists(os.environ.get("ANDROMEDA_PHANTOM_FLAG", MARCA_PHANTOM))


CORTOS = {"RU": ("Rusia", "Russia")}


@functools.cache
def _paises():
    datos = comun.leer_json(Path(os.environ.get("ANDROMEDA_PAISES", PAISES)))
    return {p["alpha_2"]: p.get("common_name") or p["name"] for p in datos.get("3166-1", [])} if isinstance(datos, dict) else {}


def pais(codigo):
    """«Países Bajos», «Rumania». Los nombres son los del sistema (iso-codes), que ya vienen traducidos."""
    if codigo in CORTOS:
        return comun.t(*CORTOS[codigo])
    nombre = _paises().get(codigo, "")
    if comun.t("es", "en") == "es" and nombre:
        nombre = gettext.translation("iso_3166-1", languages=["es"], fallback=True).gettext(nombre)
    return nombre.split(",")[0].split(" (")[0] or codigo or comun.t("Quién sabe", "Who knows")


def contar(dice):
    """Lo que contestó el sistema sobre Tor, con los países por su nombre: el de entrada, uno de en medio y el de salida."""
    paises = [p for p in dice.get("paises") or [] if isinstance(p, str)]
    if len(paises) > 3:
        paises = [paises[0], paises[1], paises[-1]]
    return {"activo": phantom_activo(), "tor": dice.get("tor") is True, "avance": int(dice.get("avance") or 0), "paises": [pais(p) for p in paises]}
