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
import re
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


class Interrumpida(Exception):
    pass


class Trabajo:
    """El ajetreo de un estudio: efectos a tiempo real, disco y procesador."""

    def __enter__(self):
        self.seguir = True
        self.efectos = subprocess.Popen(["pipewire", "-c", CARGA], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL)
        # La mitad de los núcleos, ocupados con prioridad baja: dibujar, buscar archivos…
        self.ocupados = [subprocess.Popen(["nice", "-n", "5", "sh", "-c", "while :; do :; done"], stdin=subprocess.DEVNULL)
                         for _ in range(max(1, (os.cpu_count() or 2) // 2))]
        self.disco = threading.Thread(target=self._grabar, daemon=True)
        self.disco.start()
        return self

    def _grabar(self):
        """Escribe al disco de la carpeta personal lo que escribirían 16 pistas a la vez."""
        carpeta = comun.casa() / ".cache"
        trozo = os.urandom(estudio.TASA * 4 * PISTAS // 4)       # un cuarto de segundo
        try:
            carpeta.mkdir(exist_ok=True)
            with tempfile.TemporaryFile(dir=carpeta) as f:       # sin nombre: se borra solo
                escritos = 0
                while self.seguir:
                    f.write(trozo)
                    f.flush()
                    os.fdatasync(f.fileno())
                    escritos += len(trozo)
                    if escritos > 100_000_000:
                        f.seek(0)
                        escritos = 0
                    time.sleep(0.25)
        except OSError:
            pass                                                 # disco lleno: la prueba sigue sin esa parte

    def __exit__(self, *_):
        self.seguir = False
        for proceso in [self.efectos, *self.ocupados]:
            proceso.terminate()
        for proceso in [self.efectos, *self.ocupados]:
            try:
                proceso.wait(3)
            except subprocess.TimeoutExpired:
                proceso.kill()
        self.disco.join(2)


class Contador:
    """Cuenta los cortes con su propio pw-top (el servicio no suma los de la prueba)."""

    def __enter__(self):
        self.cortes = estudio.Cortes()
        self.total = 0
        self.suena = False
        self.buffer = 0
        self.proceso = subprocess.Popen(estudio.PW_TOP, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, text=True, bufsize=1, errors="replace")
        threading.Thread(target=self._leer, daemon=True).start()
        return self

    def _leer(self):
        renglones = []
        for linea in self.proceso.stdout:
            if estudio.es_encabezado(linea):
                c = self.cortes.cuadro(renglones)
                self.total += c["cortes"]
                self.suena, self.buffer = c["suena"], c.get("buffer", 0)
                renglones = []
            else:
                r = estudio.leer_renglon(linea)
                if r:
                    renglones.append(r)

    def __exit__(self, *_):
        self.proceso.terminate()
        self.proceso.wait()


class Reloj:
    """cyclictest: despierta mil veces por segundo en cada núcleo y anota el peor retraso."""

    def __init__(self):
        self.proceso = None
        try:
            self.proceso = subprocess.Popen(
                ["cyclictest", "--default-system", "--mlockall", "--smp", "--policy=fifo", f"--priority={estudio.PRIORIDAD - 10}",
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


def conclusion(resultados, virtual=False):
    """El veredicto en palabras: {"veredicto", "aguanta", "recomendado", "titulo", "texto"}."""
    limpios = sorted(b for b, cortes in resultados.items() if cortes == 0)
    ms = estudio.milisegundos
    if virtual:
        cortes = sum(resultados.values())
        return {"veredicto": "virtual", "aguanta": 0, "recomendado": estudio.BUFFER,
                "titulo": t("Funciona, pero aquí no se puede medir", "It works, but it cannot be measured here"),
                "texto": t(f"Esto es una máquina virtual: el sonido pasa por la otra computadora ({cortes} cortes en la prueba). Repítela en tu PC.",
                           f"This is a virtual machine: sound goes through the other computer ({cortes} dropouts in the test). Try again on your PC.")}
    if not limpios:
        return {"veredicto": "cortes", "aguanta": 0, "recomendado": estudio.BUFFERS[-1],
                "titulo": t("Hay cortes en todos los tamaños", "Dropouts at every size"),
                "texto": t("Revisa los puntos en amarillo o rojo, cierra lo que no uses y vuelve a probar.",
                           "Check the yellow or red lights, close what you are not using and try again.")}
    aguanta = limpios[0]
    if aguanta < estudio.BUFFER:
        return {"veredicto": "listo", "aguanta": aguanta, "recomendado": estudio.BUFFER,
                "titulo": t("Listo para grabar", "Ready to record"),
                "texto": t(f"Aguantó {aguanta} muestras ({ms(aguanta)} ms) sin un solo corte. Quédate en {estudio.BUFFER}: así les dejas aire a tus efectos.",
                           f"It held {aguanta} samples ({ms(aguanta)} ms) without a single dropout. Stay at {estudio.BUFFER}: it leaves room for your effects.")}
    if aguanta == estudio.BUFFER:
        return {"veredicto": "listo", "aguanta": aguanta, "recomendado": aguanta,
                "titulo": t("Listo para grabar", "Ready to record"),
                "texto": t(f"{aguanta} muestras ({ms(aguanta)} ms) sin un solo corte. Más abajo ya se corta.",
                           f"{aguanta} samples ({ms(aguanta)} ms) without a single dropout. Any lower and it breaks up.")}
    return {"veredicto": "holgado", "aguanta": aguanta, "recomendado": aguanta,
            "titulo": t(f"Mejor con {aguanta}", f"Better at {aguanta}"),
            "texto": t(f"Con {aguanta} muestras ({ms(aguanta)} ms) no hubo cortes; con menos, sí. Sirve para grabar, con un poco más de retraso al tocar.",
                       f"At {aguanta} samples ({ms(aguanta)} ms) there were no dropouts; with fewer there were. It works for recording, with a bit more delay while playing.")}


def probar(poner, segundos=SEGUNDOS, avisar=lambda datos: None):
    """Corre la escalera. «poner» cambia el buffer de PipeWire; «avisar» recibe cómo va, cada segundo."""
    virtual = estudio.maquina_virtual()
    resultados, orden = {}, []
    reloj = Reloj()
    try:
        with Trabajo(), Contador() as contador:
            total = segundos + ACOMODO
            while True:
                buffer = estudio.BUFFER_VIRTUAL if virtual else escalera(resultados)
                if buffer is None:
                    break
                poner(buffer)
                antes = 0
                for segundo in range(total):
                    if segundo == ACOMODO:
                        antes = contador.total
                    avisar({"buffer": buffer, "ms": estudio.milisegundos(buffer), "segundo": segundo, "total": total,
                            "cortes": contador.total - antes if segundo >= ACOMODO else 0, "escalon": len(orden) + 1,
                            "listos": orden})
                    time.sleep(1)
                if not contador.suena:
                    raise Interrumpida(t("El audio no arrancó: revisa que haya una salida conectada.",
                                         "Audio did not start: check that an output is connected."))
                resultados[buffer] = contador.total - antes
                orden = [*orden, {"buffer": buffer, "cortes": resultados[buffer]}]
                if virtual:              # ahí el buffer no cambia: basta un escalón
                    break
    finally:
        peor = reloj.terminar()
    return {"cuando": time.time(), "escalones": orden, "retraso_us": peor, "virtual": virtual, "segundos": segundos,
            **conclusion(resultados, virtual)}
