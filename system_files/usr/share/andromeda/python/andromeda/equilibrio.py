"""Equilibrio entre varias tareas en una sesión de escritorio.

Los pesos son relativos al competir por CPU. No son porcentajes, reservas de
RAM ni particiones de la GPU. Se conserva la mezcla y el búfer de PipeWire.
SPDX-License-Identifier: GPL-2.0-or-later
"""
import contextlib
import json
from pathlib import Path
import subprocess
import time

from . import comun, creacion, modo, ocupado, radeon
from .comun import t

TAREAS = ("ia", "3d", "musica", "juegos")
NOMBRES = {"ia": ("IA", "AI"), "3d": ("3D", "3D"), "musica": ("Música", "Music"), "juegos": ("Juegos", "Games")}
ALIAS = {"ai": "ia", "music": "musica", "música": "musica", "juego": "juegos", "games": "juegos", "audio": "musica"}
PREDETERMINADAS = TAREAS[:3]
MENSAJES = {
    "espera": ("En espera", "Standby", "Se aplicará al activar Equilibrio", "Applies when Balance is active"),
    "midiendo": ("Midiendo", "Measuring", "Esperando la lectura del servicio", "Waiting for the service"),
    "audio": ("Prioridad de audio", "Audio priority", "Grabación o sesión de audio activa", "Recording or audio session active"),
    "cautela": ("Protección de audio", "Audio protection", "PipeWire no respondió", "PipeWire did not respond"),
    "memoria": ("Memoria baja", "Low memory", "Guarda tu trabajo antes de cargar más", "Save before loading more"),
    "sensor": ("Sin temperatura", "No temperature", "Falta la temperatura de la GPU", "Missing GPU temperature"),
    "calor": ("Pausa térmica", "Cooling down", "Se retiró la petición de rendimiento", "Performance request released"),
    "bateria": ("En batería", "On battery", "Se conserva el perfil del sistema", "Keeping the system power profile"),
    "compartido": ("Uso compartido", "Shared workload", "Prioridades según las tareas elegidas", "Weights follow selected tasks"),
    "carga": ("Carga sostenida", "Sustained load", "La CPU o la gráfica tienen trabajo pendiente", "CPU or GPU under load"),
    "escenario": ("En vivo", "On stage", "Escenario tiene prioridad", "Stage mode takes priority"),
}
PESOS = {
    "normal": {"ia": 100, "3d": 125, "musica": 165, "juegos": 125},
    "audio": {"ia": 35, "3d": 65, "musica": 320, "juegos": 55},
    "memoria": {"ia": 45, "3d": 100, "musica": 220, "juegos": 80},
    "carga": {"ia": 115, "3d": 155, "musica": 190, "juegos": 155},
}


def validar(tareas):
    if not isinstance(tareas, (tuple, list)) or not tareas or not all(isinstance(x, str) for x in tareas):
        raise ValueError(t("Elige al menos una tarea", "Choose at least one task"))
    claves = {ALIAS.get(x.lower(), x.lower()) for x in tareas}
    if not claves.issubset(TAREAS):
        raise ValueError(t("Usa ia, 3d, musica o juegos", "Use ai, 3d, music or games"))
    return [k for k in TAREAS if k in claves]


def ajustes():
    return comun.carpeta_config() / "equilibrio.json"


def elegir(tareas):
    comun.escribir_json(ajustes(), {"tareas": validar(tareas)})


def seleccion():
    datos = comun.leer_json(ajustes())
    if isinstance(datos, dict):
        with contextlib.suppress(ValueError):
            return validar(datos.get("tareas"))
    return list(PREDETERMINADAS)


def registro():
    return comun.carpeta_sesion() / "equilibrio.json"


def contadores():
    try:
        with Path("/proc/stat").open() as archivo:
            v = [int(x) for x in archivo.readline().split()[1:9]]
        return sum(v), v[3] + v[4]
    except (OSError, IndexError, ValueError):
        return None


def uso_cpu(antes, ahora):
    if antes and ahora:
        total, libre = ahora[0] - antes[0], ahora[1] - antes[1]
        if 0 <= libre <= total and total:
            return round(100 * (total - libre) / total)
    return None


def audio():
    """No confundir una consulta sin respuesta con una toma."""
    try:
        nodos = json.loads(subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=.6, check=True).stdout)
        if isinstance(nodos, list):
            return ocupado.grabando(nodos)
    except (OSError, AttributeError, ValueError, TypeError, subprocess.SubprocessError):
        pass
    return None


def presentar(d):
    motivo = d.get("decision")
    mensajes = MENSAJES.get(motivo, MENSAJES["midiendo"])
    detalle = t(*mensajes[2:])
    if motivo == "carga" and d.get("energia") in radeon.MOTIVOS:
        detalle = t(*radeon.MOTIVOS[d["energia"]])
    return {**d, "perfil": t(*mensajes[:2]), "motivo": detalle}


def estado():
    tareas, actual = seleccion(), modo.actual()
    dato = comun.leer_json(registro())
    if actual == "equilibrio" and isinstance(dato, dict) and dato.get("tareas") == tareas:
        cuando = dato.get("cuando")
        if type(cuando) in (float, int) and 0 <= time.monotonic() - cuando < 15:
            return presentar({**dato, "modo": actual})
    return presentar({**creacion.recursos(), "modo": actual, "tareas": tareas, "cpu": None, "grabando": False,
                      "decision": "midiendo" if actual == "equilibrio" else "espera",
                      "ajustadas": 0, "pesos": {}, "energia": "normal"})


class Politica:
    """Protecciones inmediatas. Dos muestras de carga y cuatro de reposo evitan oscilaciones."""
    def __init__(self):
        self.alta = self.baja = 0
        self.caliente = self.rendimiento = False
        self.audio = 0

    def paso(self, tareas, d, toma, bateria, protegida):
        temperatura = d["temperatura"]
        if temperatura is not None:
            self.caliente = temperatura >= (75 if self.caliente else 85)
        carga = max(d["cpu"] or 0, d["gpu"] or 0)
        self.audio = 3 if toma is True else max(0, self.audio - 1)
        impedir = (protegida or self.caliente or bateria or d["alerta"] or self.audio
                   or toma is None or (d["compatible"] and temperatura is None))
        if impedir:
            self.alta = self.baja = 0
            self.rendimiento = False
        else:
            self.alta = self.alta + 1 if carga >= 75 else 0
            self.baja = self.baja + 1 if carga <= 40 else 0
            if self.alta >= 2:
                self.rendimiento = True
            if self.baja >= 4:
                self.rendimiento = False

        if protegida:
            return "escenario", {}, False
        if self.audio:
            clave = "audio"
        elif toma is None:
            clave = "cautela"
        elif self.caliente:
            clave = "calor"
        elif d["alerta"]:
            clave = "memoria"
        elif bateria:
            clave = "bateria"
        elif d["compatible"] and temperatura is None:
            clave = "sensor"
        elif self.rendimiento:
            clave = "carga"
        else:
            clave = "compartido"
        tabla = PESOS["audio" if clave in ("audio", "cautela") else clave if clave in PESOS else "normal"]
        return clave, {k: tabla[k] for k in tareas}, self.rendimiento


class Control:
    """Una instancia por activación, exclusivamente desde andromeda-modo.service."""
    def __init__(self):
        from .pesos import Pesos
        self.pesos = Pesos()
        self.perfil = radeon.Perfil(t("Equilibrio", "Balance"), "andromeda-equilibrio")
        self.politica = Politica()
        self.antes = contadores()

    def paso(self):
        ahora = contadores()
        d = creacion.recursos()
        d["cpu"] = uso_cpu(self.antes, ahora)
        self.antes = ahora
        tareas = seleccion()
        toma = audio()
        decision, pesos, pedir = self.politica.paso(tareas, d, toma, radeon.bateria(), radeon.protegido())
        if pedir:
            energia = self.perfil.poner()
        else:
            self.perfil.soltar()
            energia = "normal"
        n = self.pesos.aplicar(pesos)
        d.update(modo="equilibrio", tareas=tareas, decision=decision, pesos=pesos,
                 ajustadas=n, grabando=toma is True, audio_disponible=toma is not None,
                 energia=energia, cuando=time.monotonic())
        with contextlib.suppress(OSError):
            comun.escribir_json(registro(), d)
        if d["alerta"] and toma is False and decision != "escenario":
            creacion.vigilar_memoria(d)
        return True

    def cerrar(self):
        self.perfil.soltar()
        self.pesos.cerrar()
        with contextlib.suppress(OSError):
            registro().unlink(missing_ok=True)
