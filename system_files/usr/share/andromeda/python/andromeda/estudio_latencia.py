"""Ida y vuelta por un cable de línea. Solo a petición explícita, sin guardar el audio.

JACK entrega captura y reproducción en el mismo reloj. La señal de entrada nunca se
envía a la salida. Solo se reproducen tres pulsos conocidos, separados por silencios.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import ctypes as c
import time

import numpy as np

from .comun import t
from .estudio_prueba import Interrumpida

GUIA = t(
    "Baja la ganancia y desconecta monitores y audífonos. Desactiva la monitorización directa y la alimentación "
    "phantom. Cierra el DAW y conecta con un cable una salida de línea libre a una entrada de línea de la misma "
    "interfaz. Evita salidas de potencia, micrófonos y retornos internos. Se enviarán tres pulsos a −36 dBFS. "
    "Usa andromeda estudio latencia --salida 'puerto' --entrada 'puerto' --confirmar-cable",
    "Turn the gain down and disconnect speakers and headphones. Disable direct monitoring and phantom power. "
    "Close your DAW and cable a free line output to a line input on the same interface. Avoid speaker outputs, "
    "microphones and internal loopbacks. Three pulses will play at −36 dBFS. "
    "Run andromeda estudio latencia --salida 'port' --entrada 'port' --confirmar-cable")
PICO = 10 ** (-36 / 20)
AUDIO = b"32 bit float mono audio"
ENTRADA, SALIDA, FISICO = 1, 2, 4   # los puertos de reproducción de JACK son entradas
PROCESO = c.CFUNCTYPE(c.c_int, c.c_uint, c.c_void_p)
CORTE = c.CFUNCTYPE(c.c_int, c.c_void_p)


def preparar(hz):
    """Tres referencias de banda ancha diferentes, con fundidos cortos en ambos extremos."""
    if not 8000 <= hz <= 384000:
        raise Interrumpida(t("Frecuencia fuera de rango.", "Unsupported sample rate."))
    envio = np.zeros(2 * hz, dtype=np.float32)
    n = hz // 25
    referencia = np.random.default_rng(97)
    posiciones = [hz // 2, hz, hz + hz // 2]
    for inicio in posiciones:
        pulso = referencia.uniform(-1, 1, n) * np.hanning(n)
        envio[inicio:inicio + n] = pulso * (PICO / np.max(np.abs(pulso)))
    return envio, posiciones, n


def calcular(hz, envio, retorno, posiciones, n):
    """Correlación normalizada por energía. Descarta ecos ambiguos, ruido, saturación y deriva."""
    if retorno.shape != envio.shape or not np.all(np.isfinite(retorno)) or np.max(np.abs(retorno)) >= 0.98:
        raise Interrumpida(t("Retorno incompleto o saturado. Baja la ganancia.", "Missing or clipped return. Lower the gain."))
    demoras, calidad = [], []
    for inicio in posiciones:
        pulso = envio[inicio:inicio + n].astype(np.float64)
        tramo = retorno[inicio:inicio + n + hz // 4].astype(np.float64)
        ancho = 1 << (len(tramo) + n - 2).bit_length()
        fft = np.fft.rfft(tramo, ancho) * np.fft.rfft(pulso[::-1], ancho)
        coincidencia = np.abs(np.fft.irfft(fft, ancho)[n - 1:len(tramo)])
        energia = np.cumsum(np.r_[0., tramo * tramo])
        potencias = energia[n:] - energia[:-n]
        coincidencia /= np.sqrt(np.maximum(potencias, 1e-20) * np.dot(pulso, pulso))
        pico = int(np.argmax(coincidencia))
        valor = float(coincidencia[pico])
        coincidencia[max(0, pico - 4):pico + 5] = 0
        if (pico == 0 or pico == len(coincidencia) - 1 or valor < 0.40 or np.max(coincidencia) > valor * 0.75
                or potencias[pico] / n < 1e-10):
            raise Interrumpida(t("Retorno incierto. Revisa el cable de línea y la ganancia.", "Unclear return. Check the cable and gain."))
        demoras.append(pico)
        calidad.append(round(valor, 3))
    if max(demoras) - min(demoras) > max(2, hz // 10000):
        raise Interrumpida(t("Las tres medidas no coinciden. Repite la prueba.", "The three measurements disagree. Try again."))
    muestras = sorted(demoras)[1]
    return {"tasa": hz, "muestras": muestras, "latencia_ida_vuelta_ms": round(1000 * muestras / hz, 3),
            "medidas": demoras, "correlaciones": calidad}


def biblioteca():
    """Solo la ABI de libjack que ya usa el estudio, sin instalar otro servidor."""
    try:
        jack = c.CDLL("libjack.so.0")
    except OSError as e:
        raise Interrumpida(t("Falta JACK de PipeWire.", "PipeWire JACK is unavailable.")) from e
    p, cadena, entero, u, flags = c.c_void_p, c.c_char_p, c.c_int, c.c_uint, c.c_ulong
    lista = c.POINTER(cadena)
    firmas = {
        "client_open": (p, cadena, u, p), "client_close": (entero, p), "activate": (entero, p),
        "deactivate": (entero, p), "get_ports": (lista, p, cadena, cadena, flags), "free": (None, p),
        "get_sample_rate": (u, p), "get_buffer_size": (u, p), "port_by_name": (p, p, cadena),
        "port_register": (p, p, cadena, cadena, flags, flags), "port_name": (cadena, p),
        "port_get_all_connections": (lista, p, p), "port_get_buffer": (p, p, u),
        "set_process_callback": (entero, p, PROCESO, p), "set_xrun_callback": (entero, p, CORTE, p),
        "connect": (entero, p, cadena, cadena),
    }
    for nombre, (retorno, *args) in firmas.items():
        f = getattr(jack, "jack_" + nombre)
        f.argtypes, f.restype = args, retorno
    return jack


def lista(jack, nombres):
    if not nombres:
        return []
    try:
        r = []
        while nombres[len(r)]:
            r.append(nombres[len(r)].decode("utf-8", errors="replace"))
        return r
    finally:
        jack.jack_free(nombres)


def ejecutar(salida=None, entrada=None, confirmar=False):
    """Sin confirmación solo enumera. Nunca elige puertos por el usuario."""
    jack = biblioteca()
    cliente = jack.jack_client_open(b"andromeda-retorno", 1, None)     # JackNoStartServer
    if not cliente:
        raise Interrumpida(t("No se pudo conectar con JACK.", "Could not connect to JACK."))
    try:
        def puertos(sentido):
            nombres = lista(jack, jack.jack_get_ports(cliente, None, AUDIO, FISICO | sentido))
            return [p for p in nombres if "monitor" not in p.lower() and "loopback" not in p.lower()]

        opciones = {"salidas": puertos(ENTRADA), "entradas": puertos(SALIDA), "guia": GUIA}
        if not confirmar:
            return opciones
        if salida not in opciones["salidas"] or entrada not in opciones["entradas"]:
            raise Interrumpida(t("Elige dos puertos físicos de la lista.", "Choose two listed hardware ports."))
        return _medir(jack, cliente, salida, entrada)
    finally:
        jack.jack_client_close(cliente)


def _medir(jack, cliente, salida, entrada):
    def conexiones(nombre):
        puerto = jack.jack_port_by_name(cliente, nombre.encode())
        if not puerto:
            raise Interrumpida(t("Se desconectó la interfaz.", "Interface disconnected."))
        return lista(jack, jack.jack_port_get_all_connections(cliente, puerto))

    if conexiones(salida) or conexiones(entrada):
        raise Interrumpida(t("Los puertos deben estar libres. Cierra las demás aplicaciones de audio.",
                             "Ports must be free. Close other audio applications."))
    hz, ciclo = jack.jack_get_sample_rate(cliente), jack.jack_get_buffer_size(cliente)
    envio, posiciones, n = preparar(hz)
    retorno = np.zeros_like(envio)
    origen, destino = envio.ctypes.data, retorno.ctypes.data
    emisor = jack.jack_port_register(cliente, b"pulso", AUDIO, SALIDA, 0)
    receptor = jack.jack_port_register(cliente, b"retorno", AUDIO, ENTRADA, 0)
    if not emisor or not receptor:
        raise Interrumpida(t("JACK no pudo abrir los puertos.", "JACK could not open the ports."))
    listo, fallo, cursor = False, False, 0

    @CORTE
    def corte(_):
        nonlocal fallo
        if listo:
            fallo = True
        return 0

    @PROCESO
    def procesar(cuantas, _):
        # El callback solo copia bloques preasignados. Análisis tras desactivar JACK.
        nonlocal cursor, fallo
        out = jack.jack_port_get_buffer(emisor, cuantas)
        if not out:
            fallo = True
            return 0
        c.memset(out, 0, cuantas * 4)
        if listo and not fallo and cursor < len(envio):
            datos = jack.jack_port_get_buffer(receptor, cuantas)
            if not datos or cuantas != ciclo:
                fallo = True
                return 0
            parte = min(cuantas, len(envio) - cursor)
            c.memmove(destino + 4 * cursor, datos, 4 * parte)
            c.memmove(out, origen + 4 * cursor, 4 * parte)
            cursor += parte
        return 0

    if (jack.jack_set_process_callback(cliente, procesar, None) or jack.jack_set_xrun_callback(cliente, corte, None)
            or jack.jack_activate(cliente)):
        raise Interrumpida(t("No se pudo activar JACK.", "Could not activate JACK."))
    try:
        emite, recibe = jack.jack_port_name(emisor), jack.jack_port_name(receptor)
        if jack.jack_connect(cliente, entrada.encode(), recibe) or jack.jack_connect(cliente, emite, salida.encode()):
            raise Interrumpida(t("Falló la conexión de los puertos.", "Could not connect ports."))
        time.sleep(0.25)
        limite = time.monotonic() + 5
        while True:
            if (fallo or time.monotonic() > limite or jack.jack_get_sample_rate(cliente) != hz
                    or conexiones(salida) != [emite.decode()] or conexiones(entrada) != [recibe.decode()]
                    or conexiones(emite.decode()) != [salida] or conexiones(recibe.decode()) != [entrada]):
                raise Interrumpida(t("Corte o cambio de conexión. Repite la medición.", "Dropout or route change. Repeat the measurement."))
            if cursor >= len(envio):
                break
            listo = True
            time.sleep(0.05)
    finally:
        listo = False
        jack.jack_deactivate(cliente)
    return {"entrada": entrada, "salida": salida, "buffer": ciclo, **calcular(hz, envio, retorno, posiciones, n)}
