"""Modo Estudio: los ajustes, lo que PipeWire cuenta de los cortes y la revisión del equipo.

Lo comparten el comando (andromeda-estudio), el servicio que sostiene el modo encendido
(estudio_servicio.py) y la prueba de sonido (estudio_prueba.py).

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import contextlib
import fcntl
import json
import os
import platform
import re
import subprocess
import tomllib
from pathlib import Path

from . import comun, ocupado
from .comun import t

UNIDAD = "andromeda-estudio.service"
NOMBRE_BUS = "org.andromedalinux.Estudio"
OBJETO = "/org/andromedalinux/Estudio"

TASA = 48000
BUFFERS = (64, 128, 256, 512)    # muestras: de lo más inmediato a lo más holgado
BUFFER = 128
BUFFER_VIRTUAL = 1024            # en una máquina virtual, por debajo de esto se corta solo
PRIORIDAD = 60                   # la que pide PipeWire para su hilo de audio

# Los argumentos de arranque salen del mismo archivo que lee bootc: una sola fuente.
ARGUMENTOS = Path(os.environ.get("ANDROMEDA_KARGS", "/usr/lib/bootc/kargs.d/20-andromeda-estudio.toml"))


# ── Ajustes y estado ─────────────────────────────────────────────────────────
def ruta_config():
    return comun.carpeta_config() / "estudio.json"


def ruta_estado():
    """Lo que publica el servicio cada segundo; si no existe, el modo está apagado."""
    return comun.carpeta_sesion() / "estudio.json"


def ruta_prueba():
    """Cómo va la prueba de sonido (solo mientras corre)."""
    return comun.carpeta_sesion() / "estudio-prueba.json"


@contextlib.contextmanager
def prueba_exclusiva():
    """Un bloqueo del kernel se libera incluso si muere el cliente. No reemplazar este archivo."""
    with (comun.carpeta_sesion() / "estudio-prueba.lock").open("a") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def ruta_resultado():
    """El resultado de la última prueba de sonido."""
    return comun.carpeta_estado() / "estudio-prueba.json"


def ruta_reinicio():
    """Marca de que el arranque ya se arregló y falta reiniciar. Vive en la sesión: al reiniciar se va sola."""
    return comun.carpeta_sesion() / "estudio-reinicia"


def _guardado(ruta):
    datos = comun.leer_json(ruta)
    return datos if isinstance(datos, dict) else {}


def ajustes():
    buffer = _guardado(ruta_config()).get("buffer")
    return {"buffer": buffer if buffer in BUFFERS else BUFFER}


def guardar_buffer(buffer):
    comun.escribir_json(ruta_config(), {**_guardado(ruta_config()), "buffer": buffer})


def milisegundos(buffer, tasa=TASA):
    return round(1000 * buffer / tasa, 1) if tasa else 0.0


def estado():
    """Lo último que publicó el servicio, o el modo apagado."""
    datos = _guardado(ruta_estado())
    if datos.get("activo"):
        return datos
    buffer = ajustes()["buffer"]
    return {"activo": False, "buffer": buffer, "pedido": buffer, "tasa": None, "ms": None, "medido": False,
            "virtual": maquina_virtual()}


# ── El equipo ────────────────────────────────────────────────────────────────
_virtual = None


def maquina_virtual():
    global _virtual
    if _virtual is None and os.environ.get("ANDROMEDA_VIRTUAL"):         # para las pruebas
        _virtual = os.environ["ANDROMEDA_VIRTUAL"] == "1"
    if _virtual is None:
        try:
            _virtual = subprocess.run(["systemd-detect-virt", "--vm", "--quiet"], timeout=5).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            _virtual = False
    return _virtual


def buffer_real(pedido):
    """El buffer que de verdad se pone: en una máquina virtual no se baja de 1024."""
    return max(pedido, BUFFER_VIRTUAL) if maquina_virtual() else pedido


def argumentos():
    """Los argumentos de arranque que declara la imagen para esta arquitectura."""
    try:
        datos = tomllib.loads(ARGUMENTOS.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return []
    permitidas = datos.get("match-architectures")
    if permitidas and platform.machine() not in permitidas:
        return []
    return [a for entrada in datos.get("kargs", []) for a in str(entrada).split()]


def argumentos_que_faltan(linea=None):
    if linea is None:
        try:
            linea = Path("/proc/cmdline").read_text()
        except OSError:
            return []
    puestos = linea.split()
    return [a for a in argumentos() if a not in puestos]


# ── Los cortes ───────────────────────────────────────────────────────────────
# «pw-top -b» imprime un cuadro por segundo: un renglón por nodo, con los errores (ERR)
# que lleva acumulados. Los nodos que siguen a otro llevan « = » o « + » antes del nombre.
RENGLON = re.compile(r"^(\S)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\d+) .{16} (.*)$")
PW_TOP = ["stdbuf", "-oL", "pw-top", "-b"]       # sin stdbuf guarda todo hasta llenar 4 kB


def es_encabezado(linea):
    return linea.startswith("S ") and "QUANT" in linea


def leer_renglon(linea):
    m = RENGLON.match(linea.rstrip("\n"))
    if not m:
        return None
    letra, numero, cuadro, tasa, espera, _, carga, _, errores, nombre = m.groups()
    sigue = nombre.startswith((" = ", " + "))
    try:
        parte = float(carga)
    except ValueError:
        parte = 0.0
    return {"andando": letra == "R", "medido": not espera.startswith("---"), "id": int(numero), "cuadro": int(cuadro),
            "tasa": int(tasa), "carga": parte, "errores": int(errores), "sigue": sigue,
            "nombre": nombre[3:].strip() if sigue else nombre.strip()}


class Cortes:
    """Suma los cortes nuevos de cada cuadro de pw-top.

    Un ciclo que no llegó a tiempo se anota en quien lleva el compás (la interfaz), en el
    programa que se tardó, o en los dos: por grupo se cuenta el mayor, para no contarlo doble.
    Lo que un nodo traía acumulado al verlo por primera vez no cuenta: fue antes, o al
    conectarse.
    """

    def __init__(self):
        self.vistos = {}

    def _nuevos(self, r):
        if not r["medido"]:
            return 0
        clave = (r["id"], r["nombre"])
        antes = self.vistos.get(clave)
        self.vistos[clave] = r["errores"]
        return max(0, r["errores"] - antes) if antes is not None else 0

    def cuadro(self, renglones):
        """→ {"cortes", "culpable", "suena", "conductor", "id", "buffer", "tasa", "carga"}"""
        grupos = []
        for r in renglones:
            if r["sigue"] and grupos:
                grupos[-1][1].append(r)
            else:
                grupos.append((r, []))
        cortes, culpable, peor = 0, "", 0
        principal = None
        for conductor, siguen in grupos:
            propios = self._nuevos(conductor)
            ajenos = [(self._nuevos(s), s["nombre"]) for s in siguen]
            mayor = max(ajenos, default=(0, ""))
            de_este = max(propios, mayor[0])
            cortes += de_este
            if de_este > peor:
                peor, culpable = de_este, mayor[1] if mayor[0] else ""
            if conductor["andando"] and conductor["cuadro"] and any(s["andando"] for s in siguen):
                if principal is None or len(siguen) > principal[1]:
                    principal = (conductor, len(siguen))
        salida = {"cortes": cortes, "culpable": culpable, "suena": principal is not None}
        if principal:
            c = principal[0]
            salida.update(conductor=c["nombre"], id=c["id"], buffer=c["cuadro"], tasa=c["tasa"], carga=c["carga"], medido=c["medido"] and bool(c["tasa"]))
        return salida


# ── Lo que hay conectado ─────────────────────────────────────────────────────
def nodos():
    try:
        return json.loads(subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=10).stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []


def interfaces(lista):
    """Las tarjetas de sonido de verdad: [{"nombre", "usb", "entrada", "salida", "nodos"}], la mejor primero.

    La mejor para grabar es una USB con entrada; una salida HDMI no cuenta como interfaz.
    """
    objetos = {o.get("id"): (o.get("info") or {}).get("props") or {} for o in lista}
    tarjetas = {}
    for objeto in lista:
        p = (objeto.get("info") or {}).get("props") or {}
        clase = str(p.get("media.class", ""))
        if not clase.startswith(("Audio/Source", "Audio/Sink", "Audio/Duplex")) or p.get("device.id") is None:
            continue
        aparato = objetos.get(p["device.id"], {})
        if "hdmi" in str(p.get("node.name", "")).lower():
            continue
        una = tarjetas.setdefault(p["device.id"], {
            "nombre": aparato.get("device.description") or aparato.get("device.nick") or p.get("node.description") or "",
            "usb": (aparato.get("device.bus") or p.get("device.bus")) == "usb",
            "entrada": False, "salida": False, "nodos": []})
        una["entrada"] |= clase.startswith(("Audio/Source", "Audio/Duplex"))
        una["salida"] |= clase.startswith(("Audio/Sink", "Audio/Duplex"))
        una["nodos"].append(p.get("node.name", ""))
    return sorted(tarjetas.values(), key=lambda i: (not (i["usb"] and i["entrada"]), not i["entrada"], not i["usb"], i["nombre"]))


def hilo_de_audio():
    """(en tiempo real, prioridad) del hilo de audio de PipeWire, o None si no se encuentra."""
    yo = os.getuid()
    for carpeta in Path("/proc").iterdir():
        try:
            if not carpeta.name.isdigit() or carpeta.stat().st_uid != yo or (carpeta / "comm").read_text().strip() != "pipewire":
                continue
            for hilo in (carpeta / "task").iterdir():
                if (hilo / "comm").read_text().startswith("data-loop"):
                    numero = int(hilo.name)
                    turno = os.sched_getscheduler(numero) & ~getattr(os, "SCHED_RESET_ON_FORK", 0x40000000)
                    return turno in (os.SCHED_FIFO, os.SCHED_RR), os.sched_getparam(numero).sched_priority
        except OSError:
            continue
    return None


def procesador_al_maximo():
    """¿El procesador está en su modo rápido? None si este equipo no lo dice (máquinas virtuales)."""
    for archivo in ("energy_performance_preference", "scaling_governor"):
        try:
            valor = Path("/sys/devices/system/cpu/cpu0/cpufreq", archivo).read_text().strip()
        except OSError:
            continue
        if valor == "performance":
            return True
        if archivo == "scaling_governor":
            return False
    return None


def con_bateria():
    """¿Laptop desconectada de la corriente?"""
    return ocupado.con_poca_bateria(menos_de=101)


# ── La revisión ──────────────────────────────────────────────────────────────
def revisar(activo=None, lista=None):
    """Qué tan listo está el equipo para grabar. Cada punto dice cómo está («bien», «aviso»,
    «mal» o «igual», cuando aquí no aplica) y, si se puede, cómo se arregla."""
    if activo is None:
        activo = estado()["activo"]
    if lista is None:
        lista = nodos()
    virtual = maquina_virtual()
    puntos = []

    def punto(clave, nombre, como, texto, arreglo=""):
        puntos.append({"clave": clave, "nombre": nombre, "como": como, "texto": texto, "arreglo": arreglo})

    # El núcleo: que atienda al audio sin terminar primero lo que estaba haciendo.
    nombre = t("Núcleo", "Kernel")
    if not argumentos():
        punto("nucleo", nombre, "igual", t("En una máquina virtual manda el reloj de la computadora que la corre.",
                                           "In a virtual machine the clock belongs to the computer running it."))
    elif not argumentos_que_faltan():
        punto("nucleo", nombre, "bien", t("Le da paso al audio de inmediato.", "It lets audio through right away."))
    elif ruta_reinicio().exists():
        punto("nucleo", nombre, "aviso", t("Ya quedó: entra al reiniciar el equipo.", "All set: it takes effect after a restart."))
    else:
        punto("nucleo", nombre, "aviso", t("Todavía arranca sin la baja latencia.", "It still boots without low latency."), "arranque")

    # Tiempo real: lo que de verdad tiene el hilo de audio, no lo que dicen los ajustes.
    nombre = t("Tiempo real", "Real time")
    hilo = hilo_de_audio()
    if hilo is None:
        punto("tiempo_real", nombre, "mal", t("PipeWire no está corriendo.", "PipeWire is not running."))
    elif hilo[0] and hilo[1] >= PRIORIDAD:
        punto("tiempo_real", nombre, "bien", t(f"El audio va primero (prioridad {hilo[1]}).", f"Audio goes first (priority {hilo[1]})."))
    elif hilo[0]:
        punto("tiempo_real", nombre, "aviso", t(f"El audio va primero, pero con poca prioridad ({hilo[1]}). Reinicia el equipo.",
                                                f"Audio goes first, but with low priority ({hilo[1]}). Restart the computer."))
    else:
        punto("tiempo_real", nombre, "mal", t("El audio espera su turno como cualquier programa. Reinicia el equipo.",
                                              "Audio waits its turn like any other program. Restart the computer."))

    # Energía.
    nombre = t("Procesador", "Processor")
    rapido = procesador_al_maximo()
    if rapido is None:
        punto("energia", nombre, "igual", t("Este equipo no dice a qué velocidad va.", "This computer does not report its speed."))
    elif rapido:
        punto("energia", nombre, "bien", t("A toda velocidad.", "At full speed."))
    elif activo:
        punto("energia", nombre, "aviso", t("Algo lo está frenando: revisa el modo de energía.", "Something is slowing it down: check the power mode."))
    else:
        punto("energia", nombre, "igual", t("Sube al encender el Modo Estudio.", "It speeds up when Studio Mode is on."))
    if con_bateria():
        punto("corriente", t("Corriente", "Power"), "aviso", t("Vas con batería: conéctala para grabar.", "You are on battery: plug it in to record."))

    # La interfaz.
    nombre = t("Interfaz", "Interface")
    tarjetas = interfaces(lista)
    mejor = tarjetas[0] if tarjetas else None
    if mejor and mejor["entrada"] and mejor["usb"]:
        punto("interfaz", nombre, "bien", mejor["nombre"])
    elif mejor and mejor["entrada"]:
        punto("interfaz", nombre, "aviso", t(f"Solo está la entrada del equipo ({mejor['nombre']}). ¿Conectaste tu interfaz?",
                                             f"Only the built-in input is here ({mejor['nombre']}). Is your interface plugged in?"))
    else:
        punto("interfaz", nombre, "aviso", t("No hay ninguna entrada de audio conectada.", "No audio input is connected."))

    if virtual:
        punto("virtual", t("Virtual", "Virtual"), "aviso",
              t(f"En una máquina virtual el buffer se queda en {BUFFER_VIRTUAL}. Para grabar hace falta un equipo real.",
                f"In a virtual machine the buffer stays at {BUFFER_VIRTUAL}. To record you need a real computer."))
    return puntos
