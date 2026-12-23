"""El oído del Sistema afinado: escucha un rato lo que suena y dice en qué tonalidad está,
hasta las centésimas.

Son cuentas de toda la vida, sin inteligencia artificial: se buscan las frecuencias que
sobresalen, se juntan por nota (sin importar la octava) y se comparan con lo que pesa cada
grado en una tonalidad mayor o menor.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math

import numpy as np

from .afinado import Tono

TASA = 12000                             # con esto se oye hasta 6 kHz: las notas están mucho más abajo
VENTANA = 8192                           # 0.68 s: alcanza para distinguir dos semitonos en el bajo
SALTO = 4096
SILENCIO = 10 ** (-52 / 20)
MEMORIA = 60.0                           # segundos que tarda en olvidar poco más de la mitad de lo que oyó
RECIENTE = 10.0                          # lo mismo, en la memoria de lo que va sonando y en la de la afinación
PAUSA = 0.6                              # segundos de silencio completo que separan una canción de otra

# Cuánto pesa cada grado en una tonalidad mayor y en una menor (Albrecht y Shanahan, 2013), y en el
# bajo, donde mandan la tónica, la quinta y la cuarta. Estos números y los de más abajo se eligieron
# examinando al oído con 143 obras de Bach, Haydn, Mozart y Beethoven y 120 canciones armadas: con
# silencio entre ellas, pegadas y a pedazos, como cuando se trabaja en una.
_GRADOS = (np.array([.238, .006, .111, .006, .137, .094, .016, .214, .009, .080, .008, .081]),
           np.array([.220, .006, .104, .123, .019, .103, .012, .214, .062, .022, .061, .052]))
_BAJO = (np.array([1.0, .02, .22, .04, .22, .42, .03, .62, .04, .24, .06, .10]),
         np.array([1.0, .02, .16, .26, .03, .40, .03, .60, .26, .04, .24, .06]))
ARMONICOS = ((1, 1.0), (2, 1.0), (3, 0.3), (4, 0.3), (5, 0.1))


def _normal(v):
    v = v - v.mean()
    return v / (np.linalg.norm(v) + 1e-12)


def _plantillas(perfiles):
    return np.array([[_normal(np.roll(p, n)) for n in range(12)] for p in perfiles])     # [modo][nota][12]


GRADOS, BAJO = _plantillas(_GRADOS), _plantillas(_BAJO)


class Oido:
    """Se le va dando audio (mono, 12 kHz, de −1 a 1) y dice en qué tonalidad va.

    Cada memoria son 27 números: cuánto ha sonado cada una de las 12 notas, cuánto en el bajo, y
    hacia dónde se corre la afinación (un vector de dos y su peso)."""

    def __init__(self):
        self.ventana = np.hanning(VENTANA).astype(np.float32)
        self.frecuencias = np.fft.rfftfreq(VENTANA, 1 / TASA)
        self.olvidar()

    def olvidar(self):
        self.sobra = np.zeros(0, np.float32)
        # Lo que va de la canción, lo de los últimos segundos y lo que lleva sonando distinto a lo de antes.
        self.cancion, self.reciente, self.distinta = np.zeros((3, 27))
        self.distinto = 0.0              # segundos que lleva así
        self.sonado = self.seguido = 0.0  # segundos con música: en total y desde la última pausa
        self.callado, self.en_pausa = 0.0, True

    def oir(self, muestras):
        self.sobra = np.concatenate([self.sobra, np.asarray(muestras, np.float32)])
        while len(self.sobra) >= VENTANA:
            self._cuadro(self.sobra[:VENTANA])
            self.sobra = self.sobra[SALTO:]

    def pausa(self):
        """Entre una canción y otra: lo de antes casi se olvida, para que mande lo que viene."""
        if not self.en_pausa:
            self.en_pausa, self.seguido, self.distinto = True, 0.0, 0.0
            self.cancion, self.reciente = self.cancion * 0.04, self.reciente * 0.04

    def _cuadro(self, x):
        paso = SALTO / TASA
        if math.sqrt(float(np.mean(x * x))) < SILENCIO:
            self.callado += paso
            if self.callado >= PAUSA:
                self.pausa()
            return
        self.callado, self.en_pausa = 0.0, False
        espectro = np.abs(np.fft.rfft(x * self.ventana))
        desde, hasta = np.searchsorted(self.frecuencias, (50, 2300))
        # Los picos: más altos que sus vecinos y que lo que hay alrededor (así la batería casi no cuenta).
        ancho = 81
        alrededor = np.convolve(espectro, np.ones(ancho) / ancho, "same")
        e = espectro
        pico = (e[1:-1] > e[:-2]) & (e[1:-1] >= e[2:]) & (e[1:-1] > 2.2 * alrededor[1:-1])
        donde = np.nonzero(pico)[0] + 1
        donde = donde[(donde >= desde) & (donde < hasta)]
        if not len(donde):
            return
        tope = e[donde].max()
        donde = donde[e[donde] > tope * 0.012]
        a, b, c = (np.log(e[donde + d] + 1e-12) for d in (-1, 0, 1))
        fina = donde + 0.5 * (a - c) / np.minimum(a - 2 * b + c, -1e-9)
        frecuencia = fina * TASA / VENTANA
        fuerza = (e[donde] / tope) ** 0.5
        nota = 69 + 12 * np.log2(frecuencia / 440.0)

        # La afinación: a cuántas centésimas del temperamento caen los picos, en promedio circular.
        cuadro = np.zeros(27)
        altos = frecuencia > 180
        corrida = np.sum(fuerza[altos] * np.exp(2j * np.pi * nota[altos]))
        cuadro[24:] = corrida.real, corrida.imag, fuerza[altos].sum()
        self.reciente *= math.exp(-paso / RECIENTE)
        self.reciente[24:] += cuadro[24:]
        nota = nota - self.centesimas / 100

        croma, bajo = np.zeros(12), np.zeros(12)
        # Un pico puede ser armónico de una nota más grave: también suma, con menos fuerza, a su posible fundamental.
        for armonico, cuanto in ARMONICOS:
            n = nota - 12 * math.log2(armonico)
            cerca = np.round(n)
            peso = fuerza * cuanto * np.exp(-0.5 * ((n - cerca) / 0.22) ** 2) / (1 + (frecuencia / armonico / 1100) ** 2)
            np.add.at(croma, cerca.astype(int) % 12, np.where(frecuencia / armonico > 60, peso, 0))
        graves = frecuencia < 230
        np.add.at(bajo, np.round(nota[graves]).astype(int) % 12, fuerza[graves])
        croma **= 1.5                    # lo que más suena, que cuente todavía más
        cuadro[:12] = croma / (np.linalg.norm(croma) + 1e-9)
        cuadro[12:24] = bajo / (np.linalg.norm(bajo) + 1e-9)
        self.reciente[:24] += cuadro[:24]
        self.cancion = self.cancion * math.exp(-paso / MEMORIA) + cuadro
        self.sonado += paso
        self.seguido += paso

        # Una canción pegada a la anterior, o una que modula: si lo reciente lleva un rato contradiciendo
        # a lo de antes, solo cuenta lo que sonó desde entonces.
        ahora = _puntajes(self.reciente)
        if ahora.max() - ahora.ravel()[self.puntajes().argmax()] > 0.15:
            self.distinta = cuadro + (self.distinta if self.distinto else 0)
            self.distinto += paso
        else:
            self.distinto = 0.0
        if self.distinto >= 6:
            self.cancion, self.reciente, self.distinto = self.distinta.copy(), self.distinta.copy(), 0.0

    @property
    def centesimas(self):
        """Cuánto está corrida la afinación; 0 si no hay acuerdo entre las notas."""
        x, y, peso = self.reciente[24:]
        if peso < 1e-6 or math.hypot(x, y) / peso < 0.25:
            return 0.0
        return math.atan2(y, x) / (2 * math.pi) * 100

    @property
    def listo(self):
        """Si ya oyó lo bastante de esta canción para opinar."""
        return self.sonado >= 4 and self.seguido >= 3

    def puntajes(self):
        """[mayor, menor][nota]: qué tanto se parece lo que ha sonado a cada una de las 24 tonalidades."""
        return _puntajes(self.cancion)


def _puntajes(memoria):
    return GRADOS @ _normal(memoria[:12]) + 0.15 * (BAJO @ _normal(memoria[12:24])) + np.array([[0.0], [0.02]])


class Decision:
    """No brinca de una tonalidad a otra por un acorde de paso: la nueva tiene que ganarle un rato a la
    que está puesta, y menos tiempo mientras más clara sea la diferencia."""

    CAMBIAR = ((0.40, 4.0), (0.20, 8.0), (0.06, 14.0))     # (por cuánto le gana, segundos de música)
    PRIMERA = ((0.07, 4.0), (0.035, 7.0), (0.0, 14.0))     # sin ninguna puesta: por cuánto le gana a la segunda

    def __init__(self, actual=None):
        self.actual = actual
        self.promedio, self.antes = None, 0.0
        self.ganando, self.corrida = {}, 0.0

    def poner(self, puntajes, centesimas, sonado):
        """Con lo que se va oyendo; contesta la tonalidad nueva si toca cambiar, o None."""
        paso, self.antes = sonado - self.antes, sonado
        if paso <= 0:
            return None
        # El promedio de los últimos segundos: así no importa si dos parecidas se van turnando.
        p = np.asarray(puntajes, float).ravel()
        self.promedio = p if self.promedio is None else self.promedio + (p - self.promedio) * (1 - math.exp(-paso / 3.0))
        orden = np.argsort(self.promedio)[::-1]
        mejor = Tono(int(orden[0]) % 12, bool(orden[0] // 12), round(centesimas, 1))
        if self.actual is None:
            ventaja, tabla = self.promedio[orden[0]] - self.promedio[orden[1]], self.PRIMERA
        elif mejor[:2] == self.actual[:2]:
            self.ganando = {}
            # La misma, pero con los instrumentos afinados distinto: vale la pena a partir de 12 centésimas.
            self.corrida = self.corrida + paso if abs(centesimas - self.actual.centesimas) > 12 else 0.0
            return self._cambiar(mejor) if self.corrida >= 6 else None
        else:
            ventaja, tabla = self.promedio[orden[0]] - self.promedio[self.actual.menor * 12 + self.actual.nota], self.CAMBIAR
            if mejor[:2] == self.actual.relativa[:2]:
                ventaja /= 2             # usa las mismas notas: pasar a ella casi no cambia nada, así que con más calma
        for cuanto, _ in tabla:
            self.ganando[cuanto] = self.ganando.get(cuanto, 0.0) + paso if ventaja >= cuanto else 0.0
        if any(self.ganando[cuanto] >= segundos for cuanto, segundos in tabla):
            # El promedio dice cuándo; cuál, lo que ha sonado hasta ahora.
            cual = int(p.argmax())
            nueva = Tono(cual % 12, bool(cual // 12), mejor.centesimas)
            if self.actual is None or nueva[:2] != self.actual[:2]:
                return self._cambiar(nueva)
        return None

    def _cambiar(self, tono):
        self.actual, self.ganando, self.corrida = tono, {}, 0.0
        return tono
