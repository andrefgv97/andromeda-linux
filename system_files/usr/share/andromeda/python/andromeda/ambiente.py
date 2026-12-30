"""El ambiente y la música de cada tema: qué suena, cuándo y qué tan fuerte.

Aquí vive quien toca. Lee la partitura de un tema (la escribe assets/ambiente/generar.py), decide qué nota sigue y
mezcla. La música se compone mientras suena: los acordes van siempre en su orden, pero qué instrumentos entran, qué
frase cantan y cuánto descansan sale de los dados, así que no hay dos vueltas iguales. Con la misma semilla sale lo
mismo, y por eso se puede probar (pruebas/test_ambiente.py).

Aquí están también las reglas: qué se guarda y cuándo hay que callarse. Quien lo manda a las bocinas y vigila el
equipo es ambiente_servicio.py.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import ctypes
import functools
import heapq
import json
import math
import os
import time
from pathlib import Path

from . import comun, suena
from . import temas as catalogo
from .comun import t


class _Luego:
    """numpy tarda en llegar, y casi siempre solo se pregunta cómo se llama lo que suena: viene la primera vez que se usa."""

    def __getattr__(self, cosa):
        import numpy
        globals()["np"] = numpy
        return getattr(numpy, cosa)


np = _Luego()

NOMBRE_BUS = "org.andromedalinux.Ambiente"
OBJETO = "/org/andromedalinux/Ambiente"
NODO = "andromeda-ambiente"                                  # así se llama lo nuestro en PipeWire

TASA = 48000
CARPETA = Path(os.environ.get("ANDROMEDA_AMBIENTE", "/usr/share/andromeda/ambiente"))
CUALES = ("ambiente", "musica")

CRUCE = 4.0                      # segundos de un tema a otro
LLAVE = 1.5                      # lo que tarda en irse o llegar uno de los dos al apagarlo o encenderlo
PERILLA = 0.12                   # al moverle al volumen
UNION = TASA // 2                # donde una cama se muerde la cola
SALTO = 4.0                      # el cruce de una cama que brinca a otro lugar de sí misma

DE_FABRICA = {"ambiente": {"encendido": False, "volumen": 60, "de": ""}, "musica": {"encendido": False, "volumen": 60, "de": ""}, "ignorar": []}


# ── Lo que se guarda ─────────────────────────────────────────────────────────
def ruta_config():
    return comun.carpeta_config() / "ambiente.json"


def ruta_marca():
    """Existe mientras algo esté encendido: por ella andromeda-ambiente.path enciende el servicio al entrar."""
    return comun.carpeta_estado() / "ambiente-encendido"


def limpia(datos):
    """Unos ajustes válidos, pase lo que pase: lo que no se entiende queda como de fábrica."""
    datos = datos if isinstance(datos, dict) else {}
    sale = {}
    for cual in CUALES:
        suyo = datos.get(cual) if isinstance(datos.get(cual), dict) else {}
        v = suyo.get("volumen")
        sale[cual] = {
            "encendido": suyo.get("encendido") is True,
            "volumen": int(min(100, max(0, round(v)))) if isinstance(v, int | float) and not isinstance(v, bool) and math.isfinite(v) else DE_FABRICA[cual]["volumen"],
            "de": suyo["de"] if isinstance(suyo.get("de"), str) and suyo["de"].isalnum() else "",         # un tema fijo, o el que esté puesto
        }
    ignorar = datos.get("ignorar")
    sale["ignorar"] = sorted({str(x) for x in ignorar if isinstance(x, str) and x})[:50] if isinstance(ignorar, list) else []
    return sale


def ajustes():
    return limpia(comun.leer_json(ruta_config()))


def guardar(datos):
    datos = limpia(datos)
    comun.escribir_json(ruta_config(), datos)
    if any(datos[cual]["encendido"] for cual in CUALES):
        ruta_marca().parent.mkdir(parents=True, exist_ok=True)
        ruta_marca().touch()
    else:
        ruta_marca().unlink(missing_ok=True)
    return datos


def cambiar(datos, cambios):
    """Los ajustes con esos cambios encima: {"musica": {"volumen": 40}} solo toca el volumen de la música."""
    cambios = cambios if isinstance(cambios, dict) else {}
    nuevo = {**datos, **{k: v for k, v in cambios.items() if k == "ignorar"}}
    for cual in CUALES:
        if isinstance(cambios.get(cual), dict):
            nuevo[cual] = {**datos[cual], **cambios[cual]}
    return limpia(nuevo)


# ── Cuándo callarse ──────────────────────────────────────────────────────────
# Quien oye sin estar grabando a nadie: la memoria de «Se me fue», la prueba del Modo Estudio, el pulso del fondo.
OYEN = ("andromeda-semefue", "andromeda-prueba", "andromeda-pulso", "andromeda-afinado")
#        lo que se aguanta antes de callarse, lo que tarda en irse y lo que espera, ya en silencio, para volver
MODOS = {
    "microfono": (0.0, 0.25, 4.0), "estudio": (0.0, 0.6, 3.0), "escenario": (0.0, 0.6, 3.0),
    "ia": (0.0, 0.6, 3.0), "juegos": (0.0, 0.6, 3.0), "equilibrio": (0.0, 0.6, 3.0), "otro": (0.8, 1.5, 8.0),
    "bloqueo": (0.0, 1.5, 0.5), "bateria": (0.0, 3.0, 5.0), "mudo": (0.3, 0.1, 0.0), "salida": (0.3, 0.1, 0.5),
}


def razon(grafo, ignorar=()):
    """Por qué hay que callarse, según lo que pasa en el sonido: (modo, quién, su clave), o None si se puede tocar."""
    for n in grafo.nodos.values():
        if n.clase == "Stream/Input/Audio" and n.estado == "running" and n.nombre not in OYEN \
                and not any(str(n.props.get(p, "")).lower() == "true" for p in ("stream.monitor", "stream.capture.sink")):
            return "microfono", grafo.programa(n), suena.clave_de(grafo.programa(n))
    for clave, nodos in grafo.programas().items():
        if clave in ignorar:
            continue
        for n in nodos:
            if n.nombre != NODO and n.estado == "running" and not n.en_pausa and not n.mudo and n.lineal > 0.0005:
                return ("otro" if n.clase else "estudio"), grafo.programa(n), clave
    salida = grafo.elegida()
    if grafo.vivo and not grafo.salidas():
        return "salida", "", ""
    if salida is not None and (salida.mudo or salida.lineal <= 0):
        return "mudo", "", ""
    return None


class Decision:
    """Se le dice a cada rato qué pasa y contesta qué hacer: ("calla", segundos), ("vuelve", segundos) o None."""

    def __init__(self):
        self.callado = None                                  # (modo, quién, su clave) mientras esté en silencio
        self.visto, self.desde, self.libre = None, 0.0, None

    def perdonar(self):
        """La persona acaba de decir que por esa app no hay que callarse: se vuelve sin hacerla esperar."""
        if self.callado is not None:
            self.libre = -math.inf

    def poner(self, porque, ahora):
        if porque is None:
            self.visto = None
            if self.callado is None:
                return None
            if self.libre is None:
                self.libre = ahora
            if ahora - self.libre >= MODOS[self.callado[0]][2]:
                tarda = 0.4 if self.callado[0] == "mudo" else 1.5 if self.libre == -math.inf else 5.0
                self.callado = self.libre = None
                return "vuelve", tarda
            return None
        self.libre = None
        if self.callado is not None:
            self.callado = porque                            # ya está en silencio: solo cambia por qué
            return None
        if self.visto is None:
            self.desde = ahora
        self.visto = porque
        aguanta, tarda, _ = MODOS[porque[0]]
        if ahora - self.desde >= aguanta:
            self.callado = porque
            return "calla", tarda
        return None

    @property
    def pendiente(self):
        """Falta que pase el tiempo para decidir algo."""
        return self.libre is not None or (self.visto is not None and self.callado is None)


def explica(callado):
    """Por qué está en silencio, en una frase."""
    modo, quien, _ = callado
    return {
        "otro": t(f"Se calló porque suena {quien}", f"Quiet because {quien} is playing"),
        "microfono": t(f"Se calló porque {quien} usa el micrófono", f"Quiet because {quien} is using the microphone"),
        "estudio": t("En silencio mientras trabajas en el estudio", "Silent while you work in the studio"),
        "escenario": t("En silencio: estás en el escenario", "Silent: you are on stage"),
        "ia": t("En pausa mientras dura el modo IA", "Paused while AI mode lasts"),
        "juegos": t("En pausa mientras dura el modo Juegos", "Paused while Games mode lasts"),
        "equilibrio": t("En pausa mientras dura el modo Equilibrio", "Paused while Balance mode is on"),
        "bloqueo": t("En silencio con la pantalla bloqueada", "Silent while the screen is locked"),
        "bateria": t("Descansa para cuidar la batería", "Resting to save the battery"),
        "mudo": t("El equipo está en silencio", "The computer is muted"),
        "salida": t("No hay bocinas ni audífonos conectados", "No speakers or headphones connected"),
    }[modo]


def dB(x):
    return 10.0 ** (x / 20.0)


def es_de_dia(hora=None):
    hora = time.localtime().tm_hour if hora is None else hora
    return 7 <= hora < 19


# ── Leer ─────────────────────────────────────────────────────────────────────
class _Informe(ctypes.Structure):
    _fields_ = [("frames", ctypes.c_int64), ("samplerate", ctypes.c_int), ("channels", ctypes.c_int),
                ("format", ctypes.c_int), ("sections", ctypes.c_int), ("seekable", ctypes.c_int)]


@functools.cache
def _sndfile():
    lib = ctypes.CDLL("libsndfile.so.1")
    lib.sf_open.restype = ctypes.c_void_p
    lib.sf_open.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.POINTER(_Informe)]
    lib.sf_readf_float.restype = ctypes.c_int64
    lib.sf_readf_float.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64]
    lib.sf_seek.restype = ctypes.c_int64
    lib.sf_seek.argtypes = [ctypes.c_void_p, ctypes.c_int64, ctypes.c_int]
    lib.sf_close.argtypes = [ctypes.c_void_p]
    return lib


class Archivo:
    """Un archivo de sonido que se lee de a poquito, sin subirlo entero a la memoria."""

    def __init__(self, ruta, desde=0):
        informe = _Informe()
        self.lib = _sndfile()
        self.asa = self.lib.sf_open(os.fsencode(ruta), 0x10, ctypes.byref(informe))
        if not self.asa:
            raise OSError(f"no se pudo leer {ruta}")
        self.cuadros, self.canales = informe.frames, informe.channels
        if informe.samplerate != TASA or self.canales not in (1, 2):
            self.cierra()
            raise OSError(f"{ruta}: se esperaba a {TASA} Hz, de uno o dos canales")
        if desde:
            self.lib.sf_seek(self.asa, desde, 0)

    def lee(self, n):
        """Los siguientes n cuadros. Si ya se acabó, lo que falte es silencio."""
        y = np.zeros((n, self.canales), np.float32)
        hechos = 0
        while self.asa and hechos < n:
            m = self.lib.sf_readf_float(self.asa, y.ctypes.data + hechos * 4 * self.canales, n - hechos)
            if m <= 0:
                self.cierra()
                break
            hechos += m
        return y if self.canales == 2 else np.repeat(y, 2, 1)

    @property
    def acabado(self):
        return not self.asa

    def cierra(self):
        if self.asa:
            self.lib.sf_close(self.asa)
            self.asa = None

    def __del__(self):
        self.cierra()


# ── Volúmenes que no brincan ─────────────────────────────────────────────────
class Rampa:
    """Un volumen que siempre llega caminando."""

    def __init__(self, valor=0.0):
        self.de = self.a = float(valor)
        self.van = self.son = 0

    def hacia(self, valor, segundos):
        if valor == self.a:
            return
        self.de, self.a = self.ahora, float(valor)
        self.van, self.son = 0, max(1, int(segundos * TASA))

    @property
    def ahora(self):
        if self.van >= self.son:
            return self.a
        return self.de + (self.a - self.de) * (0.5 - 0.5 * math.cos(math.pi * self.van / self.son))

    @property
    def quieta(self):
        return self.van >= self.son

    @property
    def nada(self):
        """Está en cero y ahí se va a quedar."""
        return self.a == 0 and self.van >= self.son

    def bloque(self, n):
        """Los siguientes n cuadros: una columna, o un solo número si no se está moviendo."""
        if self.quieta:
            return self.a
        u = np.minimum((self.van + np.arange(1, n + 1, dtype=np.float32)) / self.son, 1)
        self.van += n
        return (self.de + (self.a - self.de) * (0.5 - 0.5 * np.cos(np.pi * u)))[:, None]


# ── Lo que suena ─────────────────────────────────────────────────────────────
class Nota:
    """Algo que suena una vez y se acaba, solo o porque quien lo toca lo apaga."""

    def __init__(self, ruta, volumen, lugar=0.0, espera=0, mano=None, acorde=0):
        self.archivo = Archivo(ruta)
        self.espera, self.edad, self.mano, self.acorde = espera, -espera, mano, acorde
        self.dedo, self.falta = None, 0
        g = dB(volumen)
        self.g = np.array([g * min(1, 1 - lugar), g * min(1, 1 + lugar)], np.float32)

    def apaga(self, en, tarda):
        """De aquí a «en» cuadros, el dedo la calla en «tarda» segundos."""
        if self.dedo is None:
            self.dedo, self.falta = Rampa(1), en
            self.dedo.hacia(0, tarda)

    def suena(self, y):
        n = len(y)
        self.edad += n
        if self.espera >= n:
            self.espera -= n
            return True
        x = self.archivo.lee(n - self.espera) * self.g
        if self.dedo is not None:
            i = min(n, self.falta)
            self.falta -= i
            if i < n:
                x[i - self.espera:] *= self.dedo.bloque(n - i)
        y[self.espera:] += x
        self.espera = 0
        if self.dedo is not None and self.dedo.nada:
            self.archivo.cierra()
        return not self.archivo.acabado


class Cinta:
    """Una grabación que se muerde la cola. Su archivo trae, después de la vuelta, el principio repetido."""

    def __init__(self, ruta, vuelta, desde=0):
        self.ruta, self.vuelta, self.pos = ruta, vuelta, desde
        self.a, self.b = Archivo(ruta, desde), None

    def lee(self, n):
        x = self.a.lee(n)
        fin = self.pos + n
        if fin > self.vuelta:
            i = max(0, self.vuelta - self.pos)
            if self.b is None:
                self.b = Archivo(self.ruta)
            u = np.clip((self.pos + i - self.vuelta + np.arange(n - i, dtype=np.float32)) / UNION, 0, 1)[:, None]
            x[i:] = x[i:] * (1 - u) + self.b.lee(n - i) * u
            if fin >= self.vuelta + UNION:
                self.a.cierra()
                self.a, self.b = self.b, None
                fin -= self.vuelta
        self.pos = fin
        return x

    def cierra(self):
        for archivo in (self.a, self.b):
            if archivo:
                archivo.cierra()


class Cama:
    """El fondo de un lugar. La que «salta» se cruza cada tanto con otro momento de sí misma: así no se le nota la vuelta."""

    def __init__(self, datos, carpeta, rng):
        self.ruta, self.vuelta = carpeta / datos["archivo"], datos["vuelta"]
        self.cuando, self.salta, self.rng = datos.get("cuando"), datos.get("salta"), rng
        self.g = dB(datos["db"])
        self.hora = Rampa(0)
        self.cintas = []

    def otra(self):
        """Pone una cinta nueva desde cualquier lado, y despide a la anterior."""
        cinta, sube = Cinta(self.ruta, self.vuelta, int(self.rng.random() * self.vuelta) if self.salta or not self.cintas else 0), Rampa(0 if self.cintas else 1)
        sube.hacia(1, SALTO)
        for _, vieja in self.cintas:
            vieja.hacia(0, SALTO)
        self.cintas.append((cinta, sube))
        self.falta = int(self.rng.uniform(28, 60) * TASA)

    def suena(self, y, de_dia):
        toca = self.cuando is None or (self.cuando == "dia") == de_dia
        self.hora.hacia(1 if toca else 0, 12 if self.cintas else 0.01)
        if self.hora.nada:
            self.cierra()
            return
        if not self.cintas or (self.salta and self.falta <= 0):
            self.otra()
        self.falta -= len(y)
        g = self.hora.bloque(len(y)) * self.g
        for cinta, sube in list(self.cintas):
            x = cinta.lee(len(y))
            # Dos momentos distintos se cruzan por energía: el volumen no se hunde a la mitad
            y += x * (g * np.sqrt(sube.bloque(len(y))))
            if sube.nada:
                cinta.cierra()
                self.cintas.remove((cinta, sube))

    def cierra(self):
        for cinta, _ in self.cintas:
            cinta.cierra()
        self.cintas = []


# ── La pieza ─────────────────────────────────────────────────────────────────
def _fuerza(v):
    """De qué tan fuerte se toca (0 a 1) a decibeles; 0.7 es lo normal."""
    return 16 * (v - 0.7)


def _turno(voz):
    """De «canta@2-16»: quién, desde qué acorde y hasta cuál. Sin nada, de principio a fin."""
    voz, _, rato = voz.partition("@")
    entra, _, sale = rato.partition("-")
    return voz, int(entra or 0), int(sale or 10 ** 6)


def toca(pieza, rng):
    """La pieza, sin fin. Va soltando (segundo, archivo, dB, lugar, en qué acorde va), en orden.

    Cada acorde trae escrito qué puede tocar cada voz: el bajo y el colchón son una sola nota larga; el arpegio y el
    acorde, varias que se reparten según una figura; quien canta escoge una frase y la dice con las notas que ese
    acorde le permite (o, si la melodía ya está escrita, la toca tal cual, y a veces el eco le contesta).
    """
    hora = rng.uniform(1.0, 3.5)
    acordes, vueltas, ultima = pieza["acordes"], pieza["vueltas"], None
    cual = van = 0
    while True:
        desde, hasta, voces = vueltas[cual % len(vueltas)]
        cual += 1 if rng.random() < 0.8 else 2
        tramo, turnos = acordes[desde:hasta], [_turno(voz) for voz in voces]
        paso = rng.uniform(0.97, 1.03)                       # ninguna vuelta va exactamente al mismo paso
        for i, acorde in enumerate(tramo):
            if i % 8 == 0 and "figuras" in pieza:
                figura = pieza["figuras"][rng.integers(len(pieza["figuras"]))]
            p = 60 / pieza["pulso"] * paso * acorde.get("rubato", 1)
            crece = 2.2 * math.sin(math.pi * (i + 0.5) / len(tramo)) - 1.3 + acorde.get("matiz", 0)
            notas = []

            def pon(pulso, nota, fuerza, lugar=0.0, tarde=0.0):
                notas.append((max(0.0, pulso * p + abs(rng.normal(0, 0.014)) + tarde), nota[0], nota[1] + _fuerza(fuerza) + rng.normal(0, 0.6) + crece, lugar))

            tocan = [voz for voz, entra, sale in turnos if entra <= i < sale and acorde.get(voz)]
            for voz in tocan:
                suyas = acorde[voz]
                if voz in ("bajo", "colchon"):
                    pon(0, suyas, 0.7)
                elif voz == "arpegio":
                    for k, (pulso, nota, fuerza) in enumerate(figura):
                        if k == 0 or rng.random() < 0.88:
                            pon(pulso, suyas[nota % len(suyas)], fuerza, 0.35 * (-1) ** k)
                elif voz == "acorde":
                    for pulso, cuales, fuerza in pieza["golpes"][rng.integers(len(pieza["golpes"]))]:
                        rodado = rng.uniform(0.010, 0.045)
                        for k, nota in enumerate(cuales if cuales else range(len(suyas))):
                            pon(pulso, suyas[nota % len(suyas)], fuerza, 0.0, k * rodado)
                elif "melodia" in acorde:                      # canta o eco, con la melodía escrita
                    for pulso, nota, fuerza, dura in acorde["melodia"]:
                        pon(pulso, suyas[nota], fuerza, 0.12)
                        if dura >= 2 and "eco" not in tocan and rng.random() < pieza.get("contesta", 0):
                            pon(pulso + dura - 1, acorde["eco"][nota], 0.4, -0.3)
                elif rng.random() < pieza.get("canta", 1):
                    frases = pieza["frases"]
                    k = rng.integers(len(frases))
                    if k == ultima:
                        k = (k + 1 + rng.integers(len(frases) - 1)) % len(frases)
                    ultima, corre = k, int(rng.choice([-1, 0, 0, 0, 1]))
                    lado = rng.uniform(-0.3, 0.3)
                    for pulso, nota, fuerza in frases[k]:
                        if rng.random() < 0.94:
                            pon(pulso, suyas[min(max(nota + corre, 0), len(suyas) - 1)], fuerza, lado)
            for cuando, archivo, volumen, lugar in sorted(notas):
                yield hora + min(cuando, pieza["compas"] * p * 0.999), archivo, volumen, lugar, van
            hora += pieza["compas"] * p
            van += 1
        hora += rng.uniform(*pieza["descanso"])


# ── Un tema ──────────────────────────────────────────────────────────────────
class Lugar:
    """El ambiente de un tema: sus camas y lo que pasa de vez en cuando."""

    def __init__(self, datos, carpeta, rng):
        self.carpeta, self.rng, self.ahora = carpeta, rng, 0
        self.g = dB(datos["db_ambiente"])
        self.camas = [Cama(c, carpeta, rng) for c in datos["camas"] if not c.get("con")]
        self.notas, self.proximos = [], []
        for i, suceso in enumerate(datos["sucesos"]):
            a, b = suceso["cada"]
            heapq.heappush(self.proximos, (rng.uniform(0.25, 0.9) * b, i, -1))
        self.sucesos = datos["sucesos"]

    def suena(self, n, de_dia):
        y = np.zeros((n, 2), np.float32)
        for cama in self.camas:
            cama.suena(y, de_dia)
        while self.proximos and self.proximos[0][0] * TASA < self.ahora + n:
            cuando, i, ultimo = heapq.heappop(self.proximos)
            suceso = self.sucesos[i]
            k = int(self.rng.integers(len(suceso["archivos"])))
            if k == ultimo:
                k = (k + 1) % len(suceso["archivos"])
            if suceso.get("cuando") is None or (suceso["cuando"] == "dia") == de_dia:
                archivo, volumen = suceso["archivos"][k]
                self.notas.append(Nota(self.carpeta / archivo, volumen + self.rng.uniform(*suceso["db"]), self.rng.uniform(-0.75, 0.75),
                                       max(0, int(cuando * TASA) - self.ahora)))
            heapq.heappush(self.proximos, (cuando + self.rng.uniform(*suceso["cada"]), i, k))
        self.notas = [nota for nota in self.notas if nota.suena(y)]
        self.ahora += n
        return y * self.g

    def cierra(self):
        for cama in self.camas:
            cama.cierra()
        self.notas = []


class Concierto:
    """La música de un tema."""

    def __init__(self, datos, carpeta, rng):
        self.carpeta, self.ahora = carpeta, 0
        self.g = dB(datos["db_musica"])
        self.camas = [Cama(c, carpeta, rng) for c in datos["camas"] if c.get("con") == "musica"]      # la aguja sobre el disco
        self.archivos, self.manos = datos["musica"]["archivos"], datos["musica"]["manos"]
        self.pieza, self.notas = toca(datos["musica"], rng), []
        self.sigue = next(self.pieza)

    def levanta(self, nueva):
        """Quien toca también apaga. El dedo que va a la nota de junto levanta la que venía sonando: si no, un mi se queda
        debajo de su fa y los dos raspan. El bajo canta una a la vez, y el que lleva pedal lo cambia con cada acorde."""
        if nueva.mano is None:
            return
        tono, quien, cerca, tarda, pedal = nueva.mano
        for nota in self.notas:
            if nota.mano and nota.mano[1] == quien and nota.edad - nueva.edad > TASA // 4 \
                    and (abs(nota.mano[0] - tono) <= cerca or (pedal and nota.acorde != nueva.acorde)):
                nota.apaga(nueva.espera, tarda)

    def suena(self, n, de_dia):
        y = np.zeros((n, 2), np.float32)
        for cama in self.camas:
            cama.suena(y, de_dia)
        while self.sigue[0] * TASA < self.ahora + n:
            cuando, archivo, volumen, lugar, acorde = self.sigue
            nota = Nota(self.carpeta / self.archivos[archivo], volumen, lugar, max(0, int(cuando * TASA) - self.ahora), self.manos[archivo], acorde)
            self.levanta(nota)
            self.notas.append(nota)
            self.sigue = next(self.pieza)
        self.notas = [nota for nota in self.notas if nota.suena(y)]
        self.ahora += n
        return y * self.g

    cierra = Lugar.cierra


class Canal:
    """Una de las dos llaves, el ambiente o la música. Sabe pasar de un tema a otro sin que se corte."""

    PARTES = {"ambiente": Lugar, "musica": Concierto}

    def __init__(self, cual, carpeta, rng):
        self.cual, self.carpeta, self.rng = cual, carpeta, rng
        self.tema = ""
        self.llave = Rampa(0)
        self.suenan = []                                     # [(Lugar o Concierto, cómo va entrando o saliendo)]

    def pon(self, tema, cruce=CRUCE):
        if tema == self.tema:
            return
        self.tema = tema
        for _, sube in self.suenan:
            sube.hacia(0, cruce)
        if self.suenan:
            self.entra(cruce)

    def entra(self, cruce):
        sube = Rampa(0)
        sube.hacia(1, cruce)
        self.suenan.append((self.PARTES[self.cual](leer(self.tema, self.carpeta), self.carpeta, self.rng), sube))

    def volumen(self, v, segundos=None):
        """v: de 0 (apagado) a 1. Va al cuadrado: así la mitad de la perilla suena a la mitad."""
        meta = max(0.0, min(1.0, v)) ** 2
        self.llave.hacia(meta, segundos if segundos is not None else LLAVE if not meta or self.llave.nada else PERILLA)

    def bloque(self, n, de_dia):
        """Los siguientes n cuadros, o None si no suena."""
        if self.llave.nada or not self.tema:
            self.suelta()
            return None
        if not self.suenan:
            self.entra(0.01)
        y = np.zeros((n, 2), np.float32)
        for parte, sube in list(self.suenan):
            y += parte.suena(n, de_dia) * sube.bloque(n)
            if sube.nada:
                parte.cierra()
                self.suenan.remove((parte, sube))
        return y * self.llave.bloque(n)

    def suelta(self):
        for parte, _ in self.suenan:
            parte.cierra()
        self.suenan = []


def leer(tema, carpeta=CARPETA):
    """La partitura de un tema."""
    return json.loads((Path(carpeta) / f"{tema}.json").read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=2)
def _leidas(carpeta, _cuando):
    """{tema: {"ambiente": cómo se llama su lugar, "musica": cómo se llama su pieza}}"""
    return {p.stem: {"ambiente": d["lugar"], "musica": d["nombre"]} for p in sorted(carpeta.glob("*.json")) for d in [json.loads(p.read_text(encoding="utf-8"))]}


def temas(carpeta=CARPETA):
    try:
        return _leidas(Path(carpeta), Path(carpeta).stat().st_mtime_ns)
    except (OSError, ValueError, KeyError):
        return {}


def lista(cual):
    """Lo que se puede poner: [[tema, cómo se llama], …], en el orden de los temas."""
    orden = [tema["id"] for tema in catalogo.lista()]
    return [[tema, nombre(cual, tema)] for tema in sorted(temas(), key=lambda x: (orden.index(x) if x in orden else len(orden), x))]


def nombre(cual, tema):
    """«Un arroyo entre piedras», «Vals de papel»."""
    suyo = temas().get(tema, {}).get(cual) or {}
    return t(suyo.get("es", ""), suyo.get("en", ""))


# ── La mezcla ────────────────────────────────────────────────────────────────
class Mezcla:
    """Todo junto. Se le pide un bloque tras otro y nunca truena: todo lo que cambia, cambia caminando."""

    def __init__(self, carpeta=CARPETA, semilla=None, de_dia=es_de_dia):
        rng = np.random.default_rng(semilla)
        self.canales = {cual: Canal(cual, Path(carpeta), rng) for cual in CUALES}
        self.general, self.de_dia = Rampa(1), de_dia

    def pon(self, cual, tema, cruce=CRUCE):
        self.canales[cual].pon(tema, cruce)

    def volumen(self, cual, v, segundos=None):
        self.canales[cual].volumen(v, segundos)

    def calla(self, segundos=1.5):
        self.general.hacia(0, segundos)

    def vuelve(self, segundos=5.0):
        if self.general.nada:                                # el lugar sigue ahí, y la música empieza una vuelta nueva
            self.suelta()
        self.general.hacia(1, segundos)

    def suelta(self):
        for canal in self.canales.values():
            canal.suelta()

    @property
    def muda(self):
        """No sale nada, ni está por salir."""
        return self.general.nada or all(canal.llave.nada or not canal.tema for canal in self.canales.values())

    def bloque(self, n):
        y = np.zeros((n, 2), np.float32)
        if self.muda:
            self.suelta()
            return y
        de_dia = self.de_dia()
        for canal in self.canales.values():
            suyo = canal.bloque(n, de_dia)
            if suyo is not None:
                y += suyo
        return _sin_tronar(y * self.general.bloque(n))


def _sin_tronar(y):
    """Si algo se pasa de fuerte, se redondea en vez de recortarse."""
    if abs(y).max(initial=0) > 0.7:
        a = np.abs(y)
        y = np.where(a > 0.7, np.sign(y) * (0.7 + 0.29 * np.tanh((a - 0.7) / 0.29)), y).astype(np.float32)
    return y
