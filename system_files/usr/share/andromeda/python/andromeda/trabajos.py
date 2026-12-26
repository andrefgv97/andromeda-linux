"""La terminal de una cabina: lo que el agente corre con comandos, y lo que contestan, en texto.

Corre adentro (lo usa andromeda-cabina-interior), así que alcanza lo mismo que las apps de la
cabina: sus carpetas, su internet y nada más. No es una sesión: cada orden es un Bash nuevo que
empieza en la carpeta donde terminó la anterior. La que tarda se queda corriendo con su número,
y se le pregunta después; así una compilación larga o un servidor no dejan a nadie esperando.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import codecs
import os
import re
import signal
import subprocess
import tempfile
import threading
import time

from .comun import t

ENTREGA = 20_000                          # letras que se entregan de una vez, como mucho: es lo que va a leer el agente
PRINCIPIO = 6_000                         # de una salida enorme, tantas del principio y las demás del final…
FINAL = 40_000                            # …que se guardan de sobra, por si al limpiarlas quedan en nada
PANTALLA = 1_200                          # y lo último, que es lo que ve la persona
LARGA = 120_000                           # octetos en una orden: Linux no acepta un argumento más grande
HERRAMIENTAS = "/home/linuxbrew/.linuxbrew"        # lo que se instala el agente
A_LA_VEZ = 12                             # órdenes corriendo al mismo tiempo
SE_ACUERDA = 24                           # de cuántas que ya terminaron

# La orden va como argumento, así que sus comillas no se pierden en el camino. Al salir apunta en qué carpeta quedó.
BASH = "_orden=$1 _donde=$2; set --; trap 'pwd -P 2>/dev/null >\"$_donde\"' EXIT; eval \"$_orden\""

# Nada de colores ni de programas que esperan una tecla para seguir.
CALLADO = {"TERM": "dumb", "NO_COLOR": "1", "PAGER": "cat", "GIT_PAGER": "cat", "MANPAGER": "cat", "SYSTEMD_PAGER": "cat", "GIT_TERMINAL_PROMPT": "0"}

ADORNOS = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?|\x1b[@-_]|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def en_limpio(texto):
    """Lo que se leería en una pantalla: sin colores, y de un renglón que se reescribe (una barra de avance), solo cómo quedó."""
    texto = ADORNOS.sub("", texto.replace("\r\n", "\n"))
    if "\r" not in texto:
        return texto
    return "\n".join(next((x for x in reversed(renglon.split("\r")) if x.strip()), "") for renglon in texto.split("\n"))


class Trabajo:
    """Una orden corriendo, o que ya terminó, con lo que ha dicho y nadie ha leído todavía."""

    def __init__(self, numero, orden, carpeta, ambiente):
        self.numero, self.orden, self.carpeta = numero, orden, carpeta
        self.empezo, self.termino, self.codigo = time.monotonic(), 0.0, None
        self.principio, self.final, self.perdidas, self.cola = "", "", 0, ""
        self.quieto = False                  # terminó, y tampoco dejó nada en el fondo
        self.candado = threading.Lock()
        fd, self.apunte = tempfile.mkstemp(prefix=".donde-")
        os.close(fd)
        lee, escribe = os.pipe()
        try:
            self.proceso = subprocess.Popen(["/bin/bash", "-c", BASH, "bash", orden, self.apunte], cwd=carpeta, env=ambiente, stdin=subprocess.DEVNULL,
                                            stdout=escribe, stderr=escribe, start_new_session=True)
        except (OSError, ValueError):
            os.close(lee)
            os.unlink(self.apunte)
            raise
        finally:
            os.close(escribe)
        self.oido = threading.Thread(target=self._oir, args=(lee,), daemon=True)
        self.oido.start()

    def _oir(self, lee):
        """Nunca deja de leer, aunque lo tire: con el tubo lleno, el programa se quedaría parado."""
        letras = codecs.getincrementaldecoder("utf-8")("replace")
        while trozo := os.read(lee, 1 << 16):
            texto = letras.decode(trozo)
            with self.candado:
                self.cola = (self.cola + texto)[-4 * PANTALLA:]
                cabe = PRINCIPIO - len(self.principio) if not self.final else 0
                self.principio += texto[:cabe]
                self.final += texto[cabe:]
                if len(self.final) > FINAL * 5 // 4:                     # de a trozos: recortar en cada lectura saldría caro
                    self.perdidas += len(self.final) - FINAL
                    self.final = self.final[-FINAL:]
        os.close(lee)

    def leer(self):
        """Lo que dijo desde la última vez. Si no cabe, el principio y el final, que es donde suele estar lo que importa."""
        with self.candado:
            principio, final, faltan = self.principio, self.final, self.perdidas
            self.principio, self.final, self.perdidas = "", "", 0
        if faltan:
            principio, final = en_limpio(principio), en_limpio(final)
        else:
            texto = en_limpio(principio + final)
            if len(texto) <= ENTREGA:
                return texto
            principio, final = texto[:PRINCIPIO], texto[PRINCIPIO:]
        faltan += max(0, len(final) - (ENTREGA - PRINCIPIO))
        return principio + t(f"\n[… {faltan} letras que no cupieron …]\n", f"\n[… {faltan} characters that did not fit …]\n") + final[PRINCIPIO - ENTREGA:]

    def ultimo(self):
        """Los últimos renglones, sin darlos por leídos."""
        with self.candado:
            cola = self.cola
        return en_limpio(cola)[-PANTALLA:]

    def revisar(self):
        """¿Sigue? Al terminar apunta su código y la carpeta en la que quedó."""
        if self.codigo is None and self.proceso.poll() is not None:
            self.termino = time.monotonic()
            self.oido.join(0.4)              # lo último que dijo todavía puede venir en camino
            self.codigo = self.proceso.returncode
            try:
                with open(self.apunte, "rb") as f:
                    self.carpeta = os.fsdecode(f.read()).removesuffix("\n") or self.carpeta
                os.unlink(self.apunte)
            except OSError:
                pass
        return self.codigo is None

    def dejo_algo(self):
        """Terminó, pero algo que mandó al fondo (un servidor, por ejemplo) sigue vivo."""
        if self.codigo is None or self.quieto:
            return False
        try:
            os.killpg(self.proceso.pid, 0)
            return True
        except OSError:
            self.quieto = True               # no se vuelve a buscar: ese número le puede tocar a otro
            return False

    def parar(self):
        """Primero por las buenas; a los dos segundos, por las malas. También lo que dejó en el fondo."""
        for senal, paciencia in ((signal.SIGTERM, 2.0), (signal.SIGKILL, 1.0)):
            if not (self.revisar() or self.dejo_algo()):
                return
            try:
                os.killpg(self.proceso.pid, senal)
            except OSError:
                pass
            limite = time.monotonic() + paciencia
            while (self.revisar() or self.dejo_algo()) and time.monotonic() < limite:
                time.sleep(0.03)

    def cuenta(self):
        sigue = self.revisar()
        return {"trabajo": self.numero, "orden": self.orden, "sigue": sigue, "fondo": self.dejo_algo(), "codigo": self.codigo,
                "carpeta": os.fsencode(self.carpeta).decode("utf-8", "replace"), "tardo": round((time.monotonic() if sigue else self.termino) - self.empezo, 2)}


class Terminal:
    """Las órdenes de una cabina y la carpeta en la que va."""

    def __init__(self, casa, ambiente=None):
        self.casa = self.donde = os.path.abspath(casa)
        self.ambiente = {**(os.environ if ambiente is None else ambiente), **CALLADO}
        self.ambiente["PATH"] = f"{HERRAMIENTAS}/bin:{HERRAMIENTAS}/sbin:{self.ambiente.get('PATH', '/usr/bin')}"      # aquí, lo suyo va antes que lo del sistema
        self.trabajos, self.ultima = {}, 0

    def aqui(self):
        """La carpeta en la que quedó la última orden que terminó. Si ya no existe, la personal."""
        ultima = self.trabajos.get(self.ultima)
        if ultima and not ultima.revisar():
            self.donde = ultima.carpeta
        return self.donde if os.path.isdir(self.donde) else self.casa

    def correr(self, orden, carpeta="", numero=0):
        """Echa a andar una orden y contesta enseguida, con su número."""
        if "\0" in orden or not orden.strip():
            return {"error": "vacia"}
        if len(orden.encode("utf-8", "replace")) > LARGA:
            return {"error": "larga"}
        if self.vivos() >= A_LA_VEZ:
            return {"error": "muchas", "cuantas": A_LA_VEZ}
        donde = os.path.join(self.aqui(), os.path.expanduser(carpeta)) if carpeta else self.aqui()
        numero = max(numero, self.ultima + 1)
        try:
            self.trabajos[numero] = Trabajo(numero, orden, donde, self.ambiente)
        except (FileNotFoundError, NotADirectoryError):
            return {"error": "carpeta"}
        except (OSError, ValueError) as e:
            return {"error": "abrir", "mensaje": str(e)}
        self.ultima = numero
        self._olvidar()
        return {"listo": True, "trabajo": numero}

    def mirar(self, numero, leer=False, parar=False):
        """Cómo va una. «leer»: con lo que ha dicho desde la última vez que se leyó."""
        trabajo = self.trabajos.get(numero)
        if not trabajo:
            return {"error": "no-existe"}
        if parar:
            trabajo.parar()
        cuenta = trabajo.cuenta()            # antes de leer: así, si ya terminó, no falta nada por leer
        return {"listo": True, **cuenta, "ultimo": trabajo.ultimo(), **({"texto": trabajo.leer()} if leer else {})}

    def lista(self):
        return [trabajo.cuenta() for trabajo in self.trabajos.values()]

    def vivos(self):
        return sum(trabajo.revisar() or trabajo.dejo_algo() for trabajo in self.trabajos.values())

    def _olvidar(self):
        quietos = [n for n, trabajo in self.trabajos.items() if not trabajo.revisar() and not trabajo.dejo_algo()]
        for n in quietos[:-SE_ACUERDA]:
            del self.trabajos[n]

    def cerrar(self):
        for trabajo in self.trabajos.values():
            if trabajo.revisar() or trabajo.dejo_algo():
                try:
                    os.killpg(trabajo.proceso.pid, signal.SIGTERM)
                except OSError:
                    pass
