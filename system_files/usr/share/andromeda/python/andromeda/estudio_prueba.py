"""La prueba de sonido: hasta dónde aguanta este equipo sin cortes.

Hace lo que hace un estudio mientras grabas: entrada y salida abiertas, efectos a tiempo
real, pistas escribiéndose en el disco y el procesador ocupado con otras cosas. Empieza con
128 muestras; si pasa limpio baja a 64, y si se corta sube a 256 y luego a 512. Al final dice
hasta dónde aguantó y cuál conviene.

No se oye nada: lo que entra se queda en cero antes de llegar a las bocinas.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import queue
import re
import shutil
import signal
import subprocess
import tempfile
import threading
import time

from . import comun, estudio
from .comun import t

SEGUNDOS = 20                    # cada escalón
ACOMODO = 3                      # al cambiar de buffer el audio se reacomoda: eso no cuenta
CARGA = os.environ.get("ANDROMEDA_ESTUDIO_CARGA", "/usr/share/andromeda/estudio/prueba.conf")
PISTAS = 16                      # las que «graba» la prueba: 16 en 32 bits son 3 MB por segundo


# util-linux evita que el trabajo intensivo continúe tras matar la terminal.
PREFIJO = ["setpriv", "--pdeathsig", "KILL", "--"] if shutil.which("setpriv") else []


class Interrumpida(Exception):
    pass


def detener(proceso):
    if proceso.poll() is None:
        proceso.terminate()
    try:
        proceso.wait(timeout=2)
    except subprocess.TimeoutExpired:
        proceso.kill()
        proceso.wait()


class Trabajo:
    """Una etapa solo vale si se mantuvieron los efectos, la CPU y las 16 pistas."""

    def __enter__(self):
        self.parar = threading.Event()
        self.procesos = []
        self.disco = None
        self.tasa = estudio.TASA
        self.escritos = 0
        self.fallo = False
        try:
            self.procesos.append(subprocess.Popen(PREFIJO + ["pipewire", "-c", CARGA], stdin=subprocess.DEVNULL,
                                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            ocupar = ["nice", "-n", "5", "sh", "-c", 'while test -d "/proc/$1"; do :; done', "cpu", str(os.getpid())]
            for _ in range(max(1, (os.cpu_count() or 2) // 2)):
                self.procesos.append(subprocess.Popen(PREFIJO + ocupar, stdin=subprocess.DEVNULL))
            self.disco = threading.Thread(target=self._grabar, daemon=True)
            self.disco.start()
            return self
        except BaseException:
            self.__exit__()
            raise

    def comprobar(self):
        if any(p.poll() is not None for p in self.procesos):
            raise Interrumpida(t("Se detuvo la carga de efectos o de CPU.", "The effects or CPU load stopped."))
        if self.fallo or not self.disco.is_alive():
            raise Interrumpida(t("Falló la escritura de las 16 pistas. Revisa el espacio libre.",
                                 "Could not write the 16 tracks. Check free disk space."))

    def _grabar(self):
        carpeta = comun.casa() / ".cache"
        try:
            carpeta.mkdir(exist_ok=True)
            with tempfile.TemporaryFile(dir=carpeta) as f:
                siguiente, tasa = time.monotonic(), 0
                while not self.parar.is_set():
                    if tasa != self.tasa:
                        tasa = self.tasa
                        trozo = os.urandom(tasa * 4 * PISTAS // 4)
                    if f.write(trozo) != len(trozo):
                        raise OSError("short write")
                    f.flush()
                    os.fdatasync(f.fileno())
                    self.escritos += len(trozo)
                    if f.tell() >= 100_000_000:
                        f.seek(0)
                    siguiente += 0.25
                    self.parar.wait(max(0, siguiente - time.monotonic()))
        except OSError:
            self.fallo = True

    def __exit__(self, tipo=None, *_):
        self.parar.set()
        for proceso in self.procesos:
            detener(proceso)
        if self.disco and self.disco.ident is not None:
            self.disco.join(2)
            if tipo is None and (self.disco.is_alive() or self.fallo):
                raise Interrumpida(t("El disco no terminó de escribir.", "The disk did not finish writing."))


NODOS = {"andromeda-prueba", "andromeda-prueba-salida"}    # prueba.conf
VIGENCIA = 2.25   # pw-top entrega un cuadro por segundo. No reutilizar un cuadro congelado.


def lectura(filas, pedido):
    """Usa los dos nodos del filtro y sus relojes, aunque otra aplicación tenga más conexiones."""
    entrada, salida = {}, {}
    conductor = None
    for r in filas:
        if not r["sigue"]:
            conductor = r
        if r["nombre"] in NODOS and conductor:
            if r["nombre"] in entrada:
                raise Interrumpida(t("Hay dos pruebas de audio activas.", "Two audio tests are active."))
            entrada[r["nombre"]] = r
            salida[conductor["id"]] = conductor
    if set(entrada) != NODOS or not all(r["andando"] and r["medido"] for r in (*entrada.values(), *salida.values())):
        raise Interrumpida(t("Falta la entrada o la salida de la prueba en PipeWire.", "PipeWire test input or output is missing."))
    for c in salida.values():
        if c["cuadro"] != pedido:
            raise Interrumpida(t(f"Se pidieron {pedido} muestras y PipeWire usó {c['cuadro']}.",
                                 f"Requested {pedido} samples but PipeWire used {c['cuadro']}."))
    tasas = {c["tasa"] for c in salida.values()}
    if len(tasas) != 1 or not 8000 <= min(tasas) <= 768000:
        raise Interrumpida(t("No hay una frecuencia de muestreo común.", "No common sample rate was reported."))
    errores = {(r["id"], r["nombre"]): r["errores"] for r in (*entrada.values(), *salida.values())}
    return tasas.pop(), errores


class Contador:
    """Consume todos los cuadros. Un cambio fugaz de buffer también invalida la etapa."""

    def __enter__(self):
        self.cola = queue.SimpleQueue()
        self.proceso = subprocess.Popen(PREFIJO + estudio.PW_TOP, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, text=True, bufsize=1, errors="replace")
        self.hilo = threading.Thread(target=self._leer, daemon=True)
        try:
            self.hilo.start()
        except BaseException:
            detener(self.proceso)
            self.proceso.stdout.close()
            raise
        return self

    def _leer(self):
        filas, inicio = [], None
        try:
            for linea in self.proceso.stdout:
                if estudio.es_encabezado(linea):
                    if inicio is not None:
                        self.cola.put((inicio, filas))
                    filas, inicio = [], time.monotonic()
                else:
                    r = estudio.leer_renglon(linea)
                    if r:
                        filas.append(r)
        finally:
            self.cola.put(None)

    def siguiente(self):
        try:
            dato = self.cola.get(timeout=VIGENCIA)
        except queue.Empty:
            dato = None
        if dato is None or self.proceso.poll() is not None or time.monotonic() - dato[0] > VIGENCIA:
            raise Interrumpida(t("Se perdió la lectura de pw-top.", "Lost pw-top readings."))
        return dato

    def __exit__(self, *_):
        detener(self.proceso)
        self.hilo.join(2)
        self.proceso.stdout.close()


class Reloj:
    """cyclictest: despierta mil veces por segundo en cada núcleo y anota el peor retraso."""

    def __init__(self):
        self.proceso = None
        try:
            self.proceso = subprocess.Popen(
                PREFIJO + ["cyclictest", "--default-system", "--mlockall", "--smp", "--policy=fifo", f"--priority={estudio.PRIORIDAD - 10}",
                 "--interval=1000", "--quiet"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        except OSError:
            pass

    def terminar(self):
        """El peor retraso en microsegundos, o None si no se pudo medir (sin permiso de tiempo real)."""
        if self.proceso is None:
            return None
        if self.proceso.poll() is None:
            self.proceso.send_signal(signal.SIGINT)
        try:
            salida, _ = self.proceso.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            self.proceso.kill()
            self.proceso.communicate()
            return None
        peores = [int(m) for m in re.findall(r"Max:\s*(\d+)", salida)]
        return max(peores) if peores else None


def escalera(resultados):
    """Con lo que ya se probó ({buffer: cortes}), el siguiente buffer por probar, o None."""
    if estudio.BUFFER not in resultados:
        return estudio.BUFFER
    if resultados[estudio.BUFFER] == 0:
        abajo = [b for b in estudio.BUFFERS if b < estudio.BUFFER and b not in resultados]
        return abajo[-1] if abajo else None
    if any(cortes == 0 for b, cortes in resultados.items() if b > estudio.BUFFER):
        return None
    arriba = [b for b in estudio.BUFFERS if b > estudio.BUFFER and b not in resultados]
    return arriba[0] if arriba else None


def conclusion(resultados, virtual=False, tasa=estudio.TASA):
    """El veredicto en palabras: {"veredicto", "aguanta", "recomendado", "titulo", "texto"}."""
    limpios = sorted(b for b, cortes in resultados.items() if cortes == 0)
    def ms(b):
        return estudio.milisegundos(b, tasa)

    if virtual:
        cortes = sum(resultados.values())
        return {"veredicto": "virtual", "aguanta": 0, "recomendado": None,
                "titulo": t("Aquí no se puede medir", "Cannot be measured here"), "cortes": cortes,
                "texto": t("En una máquina virtual el sonido pasa por la otra computadora. Repítela en un equipo real.",
                           "In a virtual machine, sound goes through the other computer. Try again on a real one.")}
    if not limpios:
        return {"veredicto": "cortes", "aguanta": 0, "recomendado": None,
                "titulo": t("Cortes en todos los tamaños", "Dropouts at every size"),
                "texto": t("Revisa las luces en amarillo o rojo, cierra lo que no uses y vuelve a probar.",
                           "Check the yellow or red lights, close what you are not using and try again.")}
    aguanta = limpios[0]
    if aguanta < estudio.BUFFER:
        return {"veredicto": "listo", "aguanta": aguanta, "recomendado": estudio.BUFFER,
                "titulo": t("Listo para grabar", "Ready to record"),
                "texto": t(f"{aguanta} muestras sin cortes ({ms(aguanta)} ms por ciclo a {tasa} Hz). Para grabar, usa {estudio.BUFFER}.",
                           f"{aguanta} samples without dropouts ({ms(aguanta)} ms per cycle at {tasa} Hz). Record at {estudio.BUFFER}.")}
    if aguanta == estudio.BUFFER:
        return {"veredicto": "listo", "aguanta": aguanta, "recomendado": aguanta,
                "titulo": t("Listo para grabar", "Ready to record"),
                "texto": t(f"{aguanta} muestras sin cortes ({ms(aguanta)} ms por ciclo a {tasa} Hz). Con menos hubo cortes.",
                           f"{aguanta} samples without dropouts ({ms(aguanta)} ms per cycle at {tasa} Hz). Lower settings dropped out.")}
    return {"veredicto": "holgado", "aguanta": aguanta, "recomendado": aguanta,
            "titulo": t(f"Mejor con {aguanta}", f"Better at {aguanta}"),
            "texto": t(f"Sin cortes a {aguanta} muestras ({ms(aguanta)} ms por ciclo a {tasa} Hz). Con menos hubo cortes.",
                       f"No dropouts at {aguanta} samples ({ms(aguanta)} ms per cycle at {tasa} Hz). Lower settings dropped out.")}


def medir(contador, trabajo, pedido, segundos, tasa, avisar):
    """Exige un cuadro de referencia y observaciones nuevas durante todo el intervalo."""
    inicio = time.monotonic()
    cortes, avisados, vistos, anterior = 0, 0, 0, None
    cuenta = estudio.Cortes()
    while True:
        trabajo.comprobar()
        ahora, filas = contador.siguiente()
        if ahora < inicio:
            continue
        transcurrido = ahora - inicio
        if anterior and ahora - anterior > VIGENCIA:
            raise Interrumpida(t("Hay un hueco en la medición de PipeWire.", "There is a gap in the PipeWire readings."))
        anterior = ahora
        if transcurrido >= ACOMODO - 0.05:
            hz, errores = lectura(filas, pedido)
            if tasa and hz != tasa:
                raise Interrumpida(t("Cambió la frecuencia de muestreo.", "The sample rate changed."))
            if vistos == 0:
                tasa = trabajo.tasa = hz
                base, bytes_antes = ahora, trabajo.escritos
                previos = errores
            if errores.keys() != previos.keys() or any(n < previos[k] for k, n in errores.items()):
                raise Interrumpida(t("Cambió la interfaz o se reinició el contador.", "The interface changed or its counters reset."))
            previos = errores
            cortes += cuenta.cuadro(filas)["cortes"]
            vistos += 1
            if ahora - base >= segundos - 0.05 and vistos > segundos:
                trabajo.comprobar()
                escritos = trabajo.escritos - bytes_antes
                # El hilo escribe en cuartos de segundo. Tolera uno en curso en el límite.
                if escritos < (segundos - 0.25) * hz * 4 * PISTAS:
                    raise Interrumpida(t("El disco no sostuvo la carga de 16 pistas.", "The disk could not sustain 16 tracks."))
                return {"buffer": pedido, "cortes": cortes, "tasa": hz, "periodo_ms": estudio.milisegundos(pedido, hz),
                        "lecturas": vistos, "duracion_s": round(ahora - base, 3), "bytes_disco": escritos,
                        "relojes": sorted(n for _, n in errores if n not in NODOS)}
        if transcurrido > ACOMODO + segundos + VIGENCIA * 2:
            raise Interrumpida(t("Faltan lecturas de PipeWire.", "Too few PipeWire readings."))
        if avisados < segundos + ACOMODO and transcurrido >= avisados - 0.05:
            avisar(avisados, cortes, tasa if vistos else None)
            avisados += 1


def probar(poner, segundos=SEGUNDOS, avisar=lambda datos: None):
    """La prueba silenciosa mide estabilidad y período, no la ida y vuelta por los convertidores."""
    virtual = estudio.maquina_virtual()
    resultados, orden, tasa = {}, [], None

    def avance(segundo, cortes, hz):
        avisar({"buffer": buffer, "tasa": hz, "ms": estudio.milisegundos(buffer, hz) if hz else None,
                "segundo": segundo, "total": segundos + ACOMODO, "cortes": cortes,
                "escalon": len(orden) + 1, "listos": list(orden)})

    reloj = Reloj()
    try:
        with Trabajo() as trabajo, Contador() as contador:
            while True:
                buffer = estudio.BUFFER_VIRTUAL if virtual else escalera(resultados)
                if buffer is None:
                    break
                if not poner(buffer):
                    raise Interrumpida(t(f"PipeWire no aceptó {buffer} muestras.", f"PipeWire rejected {buffer} samples."))
                paso = medir(contador, trabajo, buffer, segundos, tasa, avance)
                tasa = paso["tasa"]
                resultados[buffer] = paso["cortes"]
                orden.append(paso)
                if virtual:
                    break
    except OSError as e:
        raise Interrumpida(t("No se pudo iniciar la prueba de audio.", "Could not start the audio test.")) from e
    finally:
        peor = reloj.terminar()
    return {"cuando": time.time(), "escalones": orden, "retraso_us": peor, "virtual": virtual, "segundos": segundos,
            "tasa": tasa, "version_prueba": 2, "latencia_ida_vuelta_ms": None, **conclusion(resultados, virtual, tasa)}
