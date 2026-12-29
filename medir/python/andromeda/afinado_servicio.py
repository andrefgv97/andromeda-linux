"""El servicio del Sistema afinado (andromeda-afinado.service; viene apagado).

Oye lo que ya suena por la salida del equipo, nunca el micrófono, y cuando está seguro de la
tonalidad vuelve a hacer los sonidos del tema en ella. Los deja en la carpeta personal, donde
ganan sobre los de fábrica; al apagar el modo se borran y todo queda como estaba, sin haber
tocado ningún ajuste. Lo que oye no se guarda. Sin música no trabaja.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import configparser
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

from . import afinado, comun, oido, sonidos
from .comun import t

MARCA = "hecho-por-andromeda-afinado"      # dentro de la carpeta: es nuestra y se puede borrar
CADA = 350                                 # milisegundos entre lecturas


def carpeta_sonidos():
    return comun._xdg("XDG_DATA_HOME", ".local", "share") / "sounds"


def tema_de_sonidos():
    """El tema que suena ahora («cosmico», «lino»…), o "" si no es de Andromeda."""
    for ruta in (comun._xdg("XDG_CONFIG_HOME", ".config") / "kdeglobals", Path("/etc/xdg/kdeglobals")):
        lector = configparser.RawConfigParser(strict=False, interpolation=None, delimiters=("=",))
        lector.optionxform = str
        try:
            lector.read_string(ruta.read_text(encoding="utf-8", errors="replace"))
            nombre = lector.get("Sounds", "Theme")
        except (OSError, configparser.Error):
            continue
        corto = nombre.strip().removeprefix("andromeda-")
        return corto if corto in sonidos.TEMAS and nombre.startswith("andromeda-") else ""
    return ""


def fecha_de_ajustes():
    """Cuándo se tocaron por última vez los ajustes donde Plasma anota el tema de sonidos."""
    try:
        return (comun._xdg("XDG_CONFIG_HOME", ".config") / "kdeglobals").stat().st_mtime_ns
    except OSError:
        return 0


def soltar(menos=""):
    """Borra los sonidos afinados; vuelven los de fábrica. menos: un tema que se queda."""
    for tema in sonidos.TEMAS:
        carpeta = carpeta_sonidos() / f"andromeda-{tema}"
        if tema != menos and (carpeta / MARCA).is_file():
            shutil.rmtree(carpeta, ignore_errors=True)
    # Quien toca los avisos se da cuenta de que cambiaron por la fecha de la carpeta de arriba.
    if carpeta_sonidos().is_dir():
        os.utime(carpeta_sonidos())


def afinar(tono, como):
    """Hace los sonidos del tema en esa tonalidad y lo apunta. Contesta el estado, o {"error"}."""
    tema = tema_de_sonidos()
    if not tema:
        return {"error": t("El tema de sonidos que usas no es de Andromeda, así que no sé cómo afinarlo. Elige uno en Preferencias del sistema → Sonidos.",
                           "The sound theme you use is not from Andromeda, so I do not know how to tune it. Choose one in System Settings → Sounds.")}
    carpeta = carpeta_sonidos() / f"andromeda-{tema}"
    if carpeta.is_dir() and not (carpeta / MARCA).is_file():
        return {"error": t(f"Ya tienes sonidos tuyos en {carpeta}, y no los voy a tocar.", f"You already have your own sounds in {carpeta}, and I will not touch them.")}
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / MARCA).write_text(t("Estos sonidos los hizo el Sistema afinado de Andromeda. Se borran al apagarlo.\n",
                                   "These sounds were made by Andromeda’s Tuned System. They are removed when it is turned off.\n"), encoding="utf-8")
    sonidos.escribir_tema(tema, carpeta_sonidos(), tono)
    soltar(menos=tema)
    datos = {"activo": True, "como": como, "nota": tono.nota, "menor": tono.menor, "centesimas": tono.centesimas, "tema": tema, "desde": time.time()}
    comun.escribir_json(afinado.ruta_estado(), datos)
    return datos


def probar():
    """Toca el aviso como quedó."""
    tema = tema_de_sonidos()
    for base in (carpeta_sonidos(), Path("/usr/share/sounds")):
        archivo = base / f"andromeda-{tema}" / "stereo" / "message-new-instant.oga"
        if archivo.is_file():
            try:
                subprocess.Popen(["pw-play", "--media-role", "Notification", str(archivo)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
                return True
            except OSError:
                return False
    return False


def oyente():
    """pw-record sobre la salida del equipo, la que esté puesta. No la mantiene despierta ni usa el micrófono."""
    propiedades = {"node.name": "andromeda-afinado", "application.name": "Andromeda", "media.name": t("Sistema afinado", "Tuned System"),
                   "application.icon-name": "andromeda-afinado", "stream.capture.sink": True, "stream.monitor": True, "node.passive": True,
                   "media.class": "Stream/Input/Audio/Internal",       # oír la salida no es usar el micrófono: Plasma no lo anuncia
                   "state.restore-props": False, "state.restore-target": False}
    proceso = subprocess.Popen(["pw-record", "--raw", "--rate", str(oido.TASA), "--channels", "1", "--format", "s16", "--latency", "250ms",
                                "-P", json.dumps(propiedades), "-"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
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
            guardado = comun.leer_json(afinado.ruta_estado()) or {}
            self.como = "fijo" if guardado.get("como") == "fijo" else "oido"
            self.tono = afinado.tono_actual()
            self.oido = oido.Oido()
            self.decision = oido.Decision(self.tono)
            self.grabador = None
            self.intento = 0.0
            self.sobra = b""
            self.llego = 0.0                     # cuándo llegó el último audio
            self.haciendo = None                 # el hilo que está haciendo los sonidos
            self.pendiente = None
            self.error = ""
            self.quienes = {}
            self.dicho = ""
            self.fecha = fecha_de_ajustes()
            super().__init__(dbus.service.BusName(afinado.NOMBRE_BUS, sesion, do_not_queue=True), afinado.OBJETO)
            # Al iniciar sesión puede haber cambiado el tema de sonidos: se vuelven a hacer si hace falta.
            if self.tono and tema_de_sonidos() != guardado.get("tema"):
                self.aplicar(self.tono)
            GLib.timeout_add(CADA, self.escuchar)
            GLib.timeout_add_seconds(1, self.contar)

        # ── Oír ──
        def escuchar(self):
            if self.como != "oido":
                self.callar()
                return True
            if self.grabador is None or self.grabador.poll() is not None:
                if time.monotonic() - self.intento < 5:
                    return True
                self.intento = time.monotonic()
                try:
                    self.grabador = oyente()
                except OSError:
                    self.grabador = None
                return True
            datos = self.sobra
            try:
                while pedazo := os.read(self.grabador.stdout.fileno(), 65536):
                    datos += pedazo
            except (BlockingIOError, OSError):
                pass
            self.sobra = datos[len(datos) // 2 * 2:]
            # Cuando nada suena, PipeWire duerme la salida y deja de mandar audio: también es una pausa.
            if len(datos) >= 2:
                self.llego = time.monotonic()
            elif time.monotonic() - self.llego > oido.PAUSA:
                self.oido.sobra = self.oido.sobra[:0]
                self.oido.pausa()
            if len(datos) >= 2:
                self.oido.oir(np.frombuffer(datos[:len(datos) // 2 * 2], "<i2").astype(np.float32) / 32768)
                nueva = self.decision.poner(self.oido.puntajes(), self.oido.centesimas, self.oido.sonado) if self.oido.listo else None
                if nueva is not None:
                    self.aplicar(nueva)
            return True

        def callar(self):
            if self.grabador is not None:
                self.grabador.terminate()
                self.grabador.wait()
                self.grabador.stdout.close()
                self.grabador, self.sobra = None, b""
                self.oido.olvidar()

        # ── Afinar ──
        def aplicar(self, tono, avisar=False):
            """En un hilo aparte: son unas décimas de segundo, pero el servicio sigue oyendo."""
            self.tono, self.pendiente = tono, (tono, self.como, avisar)
            if self.haciendo is None:
                self.haciendo = threading.Thread(target=self._hacer, daemon=True)
                self.haciendo.start()

        def _hacer(self):
            os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), 10)
            while self.pendiente:
                (tono, como, avisar), self.pendiente = self.pendiente, None
                try:
                    hecho = afinar(tono, como)
                except OSError as error:
                    hecho = {"error": str(error)}
                self.error = hecho.get("error", "")
                if not self.error:
                    GLib.idle_add(self.Puesta, tono.nombre)
                    if avisar:
                        probar()
            self.haciendo = None

        # ── Contar ──
        def resumen(self):
            d = {"activo": True, "como": self.como, "tono": self.tono.nombre if self.tono else "", "nota": self.tono.nota if self.tono else -1,
                 "menor": bool(self.tono and self.tono.menor), "centesimas": round(self.tono.centesimas) if self.tono else 0,
                 "acordes": afinado.acordes(self.tono) if self.tono else [], "error": self.error, "oyendo": False, "parecido": []}
            if self.como == "oido":
                d["oyendo"] = self.oido.sonado > 0
                if self.oido.sonado >= 1.5:
                    p = self.oido.puntajes()
                    p = np.clip((p - p.min()) / (p.max() - p.min() + 1e-9), 0, 1) ** 3
                    d["parecido"] = [[round(float(v), 2) for v in fila] for fila in p]
            return d

        def contar(self):
            # Con otro tema de Andromeda llegan otros sonidos: se afinan igual que los anteriores.
            fecha = fecha_de_ajustes()
            if fecha != self.fecha:
                self.fecha = fecha
                if self.tono and tema_de_sonidos() not in ("", afinado.estado().get("tema")):
                    self.aplicar(self.tono)
            if self.quienes:
                texto = json.dumps(self.resumen(), ensure_ascii=False)
                if texto != self.dicho:
                    self.dicho = texto
                    self.Cambio(texto)
            return True

        @dbus.service.method(afinado.NOMBRE_BUS, in_signature="", out_signature="s", sender_keyword="quien")
        def Mirar(self, quien=None):
            """El estado de ahora, y desde aquí avisa cada cambio mientras quien llama siga conectado."""
            if quien not in self.quienes:
                def cambio(dueno):
                    if not dueno:
                        self.quienes.pop(quien, None)
                self.quienes[quien] = self.sesion.watch_name_owner(quien, cambio)
            self.dicho = ""
            return json.dumps(self.resumen(), ensure_ascii=False)

        @dbus.service.method(afinado.NOMBRE_BUS, in_signature="s", out_signature="s")
        def Fijar(self, texto):
            """Una tonalidad a mano: «La menor», «Bb»… Contesta su nombre, o vacío si no la entiende."""
            tono = afinado.leer_tono(texto)
            if tono is None:
                return ""
            self.como = "fijo"
            self.aplicar(tono, avisar=True)
            self.contar()
            return tono.nombre

        @dbus.service.method(afinado.NOMBRE_BUS, in_signature="", out_signature="")
        def DeOido(self):
            self.como = "oido"
            self.oido.olvidar()
            self.decision = oido.Decision(self.tono)
            # Mientras no se reconozca otra, el sistema sigue en la que estaba (si había una puesta).
            comun.escribir_json(afinado.ruta_estado(), {**afinado.estado(), "activo": True, "como": "oido"})
            self.contar()

        @dbus.service.method(afinado.NOMBRE_BUS, in_signature="", out_signature="b")
        def Probar(self):
            return probar()

        @dbus.service.signal(afinado.NOMBRE_BUS, signature="s")
        def Cambio(self, estado):
            """Para quien llamó a Mirar: el estado completo, como máximo una vez por segundo."""

        @dbus.service.signal(afinado.NOMBRE_BUS, signature="s")
        def Puesta(self, tonalidad):
            """Para todos: el sistema ya quedó afinado en esta tonalidad."""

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
        servicio.callar()
    return 0
