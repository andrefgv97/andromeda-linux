"""El pulso de la música: qué tan fuerte suena cada parte del sonido y cuándo cae un golpe.

Lo usan los visuales del Modo Escenario. Oye la salida del equipo (nunca el micrófono) o la
entrada que elijas, y 47 veces por segundo dice:

  volumen, golpe (el bombo y el bajo que entran), chispa (la tarola y los platillos que entran)
  ocho bandas, de lo más grave a lo más agudo
  y, si se pide, la forma de la onda: 128 puntos de cada lado

Todo se mide contra lo más fuerte de los últimos segundos: los visuales se mueven igual con el
volumen bajo que con el alto. No guarda nada de lo que oye. D-Bus enciende este servicio con la
primera llamada y se apaga solo cuando nadie mira.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import math
import os
import signal
import subprocess
import sys
import threading

import numpy as np

from . import escenario
from .comun import t

NOMBRE_BUS = "org.andromedalinux.Pulso"
OBJETO = "/org/andromedalinux/Pulso"
SALIDA = "salida"                        # lo que suena en el equipo

TASA = 48000
VENTANA = 2048
SALTO = 1024                             # 21 ms
BORDES = (32, 80, 160, 320, 640, 1300, 2800, 6000, 14000)
PUNTOS = 128
RANGO = 34.0                             # decibeles entre apagado y a tope
PISO = -58.0                             # por debajo de esto es silencio, aunque sea lo más fuerte


class Pulso:
    """Se le da audio en estéreo (de −1 a 1) y contesta un cuadro por cada SALTO muestras."""

    def __init__(self):
        self.ventana = np.hanning(VENTANA)
        f = np.fft.rfftfreq(VENTANA, 1 / TASA)
        self.zonas = [np.nonzero((f >= a) & (f < b))[0] for a, b in zip(BORDES, BORDES[1:], strict=False)]
        # La música lleva menos fuerza mientras más agudo: se compensa para que todas las bandas se muevan.
        self.compensa = np.array([3.0 * math.log2(math.sqrt(a * b) / 50) for a, b in zip(BORDES, BORDES[1:], strict=False)])
        self.sobra = np.zeros((0, 2))
        self.bandas = np.zeros(8)
        self.antes = np.full(8, PISO)
        self.tope = PISO + 12            # lo más fuerte de los últimos segundos
        self.flujo = [np.full(43, 0.5), np.full(43, 0.5)]    # cuánto entró de golpe en el último segundo: graves y agudos
        self.golpes = [0.0, 0.0]
        self.descanso = [0, 0]
        self.volumen = 0.0

    def oir(self, audio):
        self.sobra = np.concatenate([self.sobra, audio])
        cuadros = []
        while len(self.sobra) >= VENTANA:
            cuadros.append(self._cuadro(self.sobra[:VENTANA]))
            self.sobra = self.sobra[SALTO:]
        return cuadros

    def _cuadro(self, x):
        espectro = np.abs(np.fft.rfft(x.mean(axis=1) * self.ventana)) / (VENTANA / 4)
        db = np.array([10 * math.log10(float(np.sum(espectro[z] ** 2)) + 1e-12) for z in self.zonas]) + self.compensa
        paso = SALTO / TASA
        self.tope = max(float(db.max()), PISO + 12, self.tope - 2.2 * paso)       # baja 2 dB por segundo
        piso = max(self.tope - RANGO, PISO)
        ahora = np.clip((db - piso) / RANGO, 0, 1)
        self.bandas = np.maximum(ahora, self.bandas * math.exp(-paso / 0.16))
        self.volumen = max(float(np.clip(ahora.mean() * 1.25, 0, 1)), self.volumen * math.exp(-paso / 0.22))
        # Los golpes: lo que subió de repente, comparado con lo que suele subir en esta canción.
        sube = np.maximum(db - np.maximum(self.antes, piso), 0)
        self.antes = db
        for i, (zona, minimo, cae) in enumerate(((slice(0, 2), 3.5, 0.20), (slice(5, 8), 4.0, 0.09))):
            entra = float(sube[zona].mean())
            suele = self.flujo[i]
            self.golpes[i] *= math.exp(-paso / cae)
            self.descanso[i] -= 1
            if entra > minimo and entra > 1.6 * suele.mean() + 0.8 and self.descanso[i] <= 0:
                self.golpes[i], self.descanso[i] = 1.0, 8 if i == 0 else 5
            self.flujo[i] = np.append(suele[1:], entra)
        return {"volumen": self.volumen, "golpe": self.golpes[0], "chispa": self.golpes[1], "bandas": self.bandas.copy(), "onda": self._onda(x)}

    def _onda(self, x):
        """Los dos lados, desde donde la onda cruza el cero subiendo: así el dibujo no tiembla."""
        m = x.mean(axis=1)[:VENTANA - PUNTOS * 8]
        cruces = np.nonzero((m[:-1] < 0) & (m[1:] >= 0))[0]
        desde = int(cruces[0]) if len(cruces) else 0
        trozo = x[desde:desde + PUNTOS * 8].reshape(PUNTOS, 8, 2).mean(axis=1)
        escala = 10 ** (-(self.tope - 12) / 20) * 0.35
        return np.clip(trozo * escala, -1, 1)


def escribir(cuadro, onda=False):
    """El cuadro en letras: dos por número, de 00 a ff. Volumen, golpe, chispa, ocho bandas y la onda."""
    numeros = [cuadro["volumen"], cuadro["golpe"], cuadro["chispa"], *cuadro["bandas"]]
    datos = np.round(np.clip(numeros, 0, 1) * 255).astype(np.uint8).tobytes()
    if onda:
        datos += np.round(cuadro["onda"].ravel() * 127 + 128).astype(np.uint8).tobytes()
    return datos.hex()


def grafo():
    try:
        r = subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=3)
        nodos = json.loads(r.stdout) if r.returncode == 0 else []
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []
    return nodos if isinstance(nodos, list) and all(isinstance(n, dict) for n in nodos) else []


def fuentes(nodos=None):
    """De dónde se puede oír: la salida del equipo y cada entrada conectada."""
    salida = [{"id": SALIDA, "nombre": t("Lo que suena en el equipo", "What the computer plays")}]
    for nodo in grafo() if nodos is None else nodos:
        p = (nodo.get("info") or {}).get("props") or {}
        if p.get("media.class") in ("Audio/Source", "Audio/Source/Virtual") and p.get("node.name"):
            salida.append({"id": p["node.name"], "nombre": p.get("node.description") or p["node.name"]})
    return salida


def oyente(fuente):
    propiedades = {"node.name": "andromeda-pulso", "application.name": "Andromeda", "media.name": t("Visuales", "Visuals"), "application.icon-name": "andromeda-escenario",
                   "node.passive": True, "state.restore-props": False, "state.restore-target": False}
    orden = ["pw-record", "--raw", "--rate", str(TASA), "--channels", "2", "--format", "s16", "--latency", "1024"]
    if fuente == SALIDA:
        # Oír la salida no es usar el micrófono: Plasma no lo anuncia. Con una entrada sí, como debe ser.
        propiedades.update({"stream.capture.sink": True, "stream.monitor": True, "media.class": "Stream/Input/Audio/Internal"})
    else:
        # Si se desenchufa, no dejar que la sesión lo sustituya por otro micrófono.
        propiedades.update({"node.dont-fallback": True, "node.dont-reconnect": True, "node.dont-move": True})
        orden += ["--target", fuente]
    proceso = subprocess.Popen([*orden, "-P", json.dumps(propiedades), "-"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    os.set_blocking(proceso.stdout.fileno(), False)
    return proceso


def servir():
    import dbus
    import dbus.service
    from dbus.mainloop.glib import DBusGMainLoop
    from gi.repository import GLib

    class Servicio(dbus.service.Object):
        def __init__(self, sesion, bucle):
            self.sesion, self.bucle = sesion, bucle
            self.quienes = {}                    # {quien: si quiere la onda}
            self.fuente = SALIDA
            self.nodos = []
            self.consultando = False
            self.ultimo = ""
            self.proceso = self.vigia = None
            self.pulso, self.sobra, self.callado = Pulso(), b"", 0
            super().__init__(dbus.service.BusName(NOMBRE_BUS, sesion, do_not_queue=True), OBJETO)
            GLib.timeout_add_seconds(15, self.revisar)
            GLib.timeout_add(100, self.sin_audio)
            GLib.timeout_add_seconds(4, self.consultar)

        def consultar(self):
            # pw-dump puede tardar si PipeWire se está levantando. Que la espera
            # no detenga los cuadros ni la orden de dejar de oír.
            if self.quienes and not self.consultando:
                self.consultando = True
                def leer():
                    GLib.idle_add(self.recibir, grafo())
                threading.Thread(target=leer, daemon=True).start()
            return True

        def recibir(self, nodos):
            self.consultando = False
            self.nodos = nodos
            if not self.quienes:
                return False
            if self.disponible():
                if self.proceso is None:
                    self.abrir()
            elif self.proceso and nodos:
                # Un fallo aislado de pw-dump no corta un flujo que sigue sano.
                self.cerrar()
            self.publicar()
            return False

        def disponible(self):
            return escenario.audio(self.nodos, self.fuente)["fuente"]

        def estado(self):
            return json.dumps({"fuente": self.fuente, "fuentes": fuentes(self.nodos),
                               "audio": escenario.audio(self.nodos, self.fuente),
                               "oyendo": self.proceso is not None}, ensure_ascii=False)

        def publicar(self):
            valor = self.estado()
            if valor != self.ultimo:
                self.ultimo = valor
                self.Fuentes(valor)

        def abrir(self):
            self.cerrar()
            try:
                self.proceso = oyente(self.fuente)
            except OSError:
                return
            self.pulso, self.sobra = Pulso(), b""
            self.vigia = GLib.io_add_watch(self.proceso.stdout.fileno(), GLib.IO_IN | GLib.IO_HUP, self.llega)

        def cerrar(self):
            if self.vigia:
                GLib.source_remove(self.vigia)
            if self.proceso:
                self.proceso.terminate()
                try:
                    self.proceso.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    self.proceso.kill()
                    self.proceso.wait()
                self.proceso.stdout.close()
            self.proceso = self.vigia = None

        def llega(self, _, que):
            try:
                datos = os.read(self.proceso.stdout.fileno(), 65536)
            except BlockingIOError:
                return True
            except OSError:
                datos = b""
            if not datos:
                self.vigia = None
                self.cerrar()
                self.publicar()
                # El siguiente sondeo reabre solo si sigue conectada la misma fuente.
                return False
            datos = self.sobra + datos
            entero = len(datos) // 4 * 4
            self.sobra = datos[entero:]
            cuadros = self.pulso.oir(np.frombuffer(datos[:entero], "<i2").reshape(-1, 2) / 32768)
            if cuadros:
                self.callado = 0
                self.Cuadro(escribir(cuadros[-1], any(self.quienes.values())))
            return True

        def sin_audio(self):
            """Cuando nada suena, PipeWire deja de mandar audio: los visuales bajan solos."""
            self.callado += 1
            if self.quienes and 2 <= self.callado <= 22:
                self.pulso.bandas *= 0.6
                self.pulso.volumen *= 0.6
                self.Cuadro(escribir({"volumen": self.pulso.volumen, "golpe": 0, "chispa": 0, "bandas": self.pulso.bandas, "onda": np.zeros((PUNTOS, 2))}, any(self.quienes.values())))
            return True

        def revisar(self):
            if not self.quienes:
                self.bucle.quit()
            return True

        @dbus.service.method(NOMBRE_BUS, in_signature="b", out_signature="", sender_keyword="quien")
        def Mirar(self, onda, quien=None):
            """Desde aquí manda cuadros mientras quien llama siga conectado. onda: también la forma de la onda."""
            if quien not in self.quienes:
                def cambio(dueno):
                    if not dueno:
                        self.quienes.pop(quien, None)
                        if not self.quienes:
                            self.cerrar()
                            GLib.timeout_add_seconds(3, self.revisar)
                self.sesion.watch_name_owner(quien, cambio)
            self.quienes[quien] = bool(onda)
            if self.proceso is None:
                self.consultar()

        @dbus.service.method(NOMBRE_BUS, in_signature="", out_signature="", sender_keyword="quien")
        def Dejar(self, quien=None):
            self.quienes.pop(quien, None)
            if not self.quienes:
                self.cerrar()

        @dbus.service.method(NOMBRE_BUS, in_signature="s", out_signature="s")
        def Fuente(self, cual):
            """Conserva la fuente elegida aunque no esté conectada. Sin nombre, solo consulta."""
            if cual and str(cual) != self.fuente:
                self.cerrar()
                self.fuente = str(cual)
                self.consultar()
                self.publicar()
            return self.estado()

        @dbus.service.signal(NOMBRE_BUS, signature="s")
        def Fuentes(self, datos):
            """Solo cuando cambia algo: entradas disponibles y estado de la elegida."""

        @dbus.service.signal(NOMBRE_BUS, signature="s")
        def Cuadro(self, datos):
            """volumen, golpe, chispa y ocho bandas (dos letras cada una); después la onda, si alguien la pidió."""

    DBusGMainLoop(set_as_default=True)
    bucle = GLib.MainLoop()
    try:
        servicio = Servicio(dbus.SessionBus(), bucle)
    except dbus.DBusException as error:
        print(error, file=sys.stderr)            # ya hay uno
        return 1
    for senal in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_HIGH, senal, bucle.quit)
    try:
        bucle.run()
    finally:
        servicio.cerrar()
    return 0
