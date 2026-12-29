"""Manos para una cabina: un ratón y un teclado de mentira sobre libei.

libei es la vía de Wayland para que un programa mande teclas y movimientos a un
compositor que se lo permite. KWin entrega la conexión por D-Bus
(org.kde.KWin.EIS.RemoteDesktop). Aquí solo se usa con el KWin privado de cada cabina,
así que nunca mueve el ratón de la persona.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import ctypes
import select
import threading
import time

PUNTERO, ABSOLUTO, TECLADO, TACTIL, RUEDA, BOTONES, TEXTO = (1 << n for n in range(7))
CONECTADO, DESCONECTADO, ASIENTO, _SIN_ASIENTO, APARATO, SIN_APARATO, EN_PAUSA, LISTO, MODIFICADORES = range(1, 10)

IZQUIERDO, DERECHO, MEDIO = 0x110, 0x111, 0x112

# Nombres de teclas → código de Linux (el de la posición en un teclado de EE. UU., que es
# el de la cabina mientras trabaja un agente, ver teclado.py; el texto va por otra vía y no depende de él).
TECLAS = {
    "esc": 1, "escape": 1, "1": 2, "2": 3, "3": 4, "4": 5, "5": 6, "6": 7, "7": 8, "8": 9, "9": 10, "0": 11,
    "-": 12, "minus": 12, "=": 13, "equal": 13, "+": 13, "plus": 13, "backspace": 14, "retroceso": 14, "tab": 15,
    "q": 16, "w": 17, "e": 18, "r": 19, "t": 20, "y": 21, "u": 22, "i": 23, "o": 24, "p": 25, "[": 26, "]": 27,
    "return": 28, "enter": 28, "intro": 28, "ctrl": 29, "control": 29, "a": 30, "s": 31, "d": 32, "f": 33, "g": 34,
    "h": 35, "j": 36, "k": 37, "l": 38, ";": 39, "'": 40, "`": 41, "shift": 42, "mayus": 42, "mayús": 42, "\\": 43,
    "z": 44, "x": 45, "c": 46, "v": 47, "b": 48, "n": 49, "m": 50, ",": 51, ".": 52, "/": 53, "alt": 56,
    "space": 57, "espacio": 57, " ": 57, "capslock": 58, "f1": 59, "f2": 60, "f3": 61, "f4": 62, "f5": 63, "f6": 64,
    "f7": 65, "f8": 66, "f9": 67, "f10": 68, "f11": 87, "f12": 88, "altgr": 100, "home": 102, "inicio": 102,
    "up": 103, "arriba": 103, "pageup": 104, "page_up": 104, "repag": 104, "left": 105, "izquierda": 105,
    "right": 106, "derecha": 106, "end": 107, "fin": 107, "down": 108, "abajo": 108, "pagedown": 109, "page_down": 109,
    "avpag": 109, "insert": 110, "delete": 111, "del": 111, "supr": 111, "meta": 125, "super": 125, "win": 125,
    "cmd": 125, "menu": 127,
}


class SinManos(RuntimeError):
    """El compositor no dio (o quitó) el ratón y el teclado."""


def _cargar():
    lib = ctypes.CDLL("libei.so.1")
    p, i, u32, u64, d, b = ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32, ctypes.c_uint64, ctypes.c_double, ctypes.c_bool
    for nombre, devuelve, recibe in (
            ("ei_new_sender", p, [p]), ("ei_unref", p, [p]), ("ei_configure_name", None, [p, ctypes.c_char_p]),
            ("ei_setup_backend_fd", i, [p, i]), ("ei_get_fd", i, [p]), ("ei_dispatch", None, [p]),
            ("ei_get_event", p, [p]), ("ei_event_unref", p, [p]), ("ei_event_get_type", i, [p]),
            ("ei_event_get_seat", p, [p]), ("ei_event_get_device", p, [p]), ("ei_device_ref", p, [p]),
            ("ei_device_unref", p, [p]), ("ei_device_has_capability", b, [p, i]),
            ("ei_device_start_emulating", None, [p, u32]), ("ei_device_frame", None, [p, u64]), ("ei_now", u64, [p]),
            ("ei_device_pointer_motion_absolute", None, [p, d, d]), ("ei_device_button_button", None, [p, u32, b]),
            ("ei_device_scroll_discrete", None, [p, ctypes.c_int32, ctypes.c_int32]),
            ("ei_device_scroll_delta", None, [p, d, d]),
            ("ei_device_keyboard_key", None, [p, u32, b]), ("ei_device_text_utf8", None, [p, ctypes.c_char_p]),
            ("ei_event_keyboard_get_xkb_mods_locked", u32, [p])):
        funcion = getattr(lib, nombre)
        funcion.restype, funcion.argtypes = devuelve, recibe
    return lib


class Manos:
    """Se conecta con el descriptor que da KWin y espera a que el ratón y el teclado estén listos."""

    def __init__(self, fd, nombre="Andromeda", espera=8.0):
        self._lib = _cargar()
        self._candado = threading.RLock()
        self._aparatos = {}                  # capacidad → aparato en uso
        self._secuencia = 0
        self._viva = True
        self.teclados = 0                    # cuántos ha dado KWin: al cambiar de distribución, quita uno y da otro
        self.trabadas = 0                    # Bloq Mayús, Bloq Num… en el teclado de la cabina
        self._ei = self._lib.ei_new_sender(None)
        self._lib.ei_configure_name(self._ei, nombre.encode())
        if self._lib.ei_setup_backend_fd(self._ei, fd) != 0:
            raise SinManos("libei no aceptó la conexión")
        limite = time.monotonic() + espera
        while not (ABSOLUTO in self._aparatos and BOTONES in self._aparatos and TECLADO in self._aparatos):
            if not self._viva or time.monotonic() > limite:
                raise SinManos("KWin no entregó el ratón y el teclado")
            select.select([self._lib.ei_get_fd(self._ei)], [], [], 0.2)
            self.atender()

    def atender(self):
        """Procesa lo que haya dicho el compositor. Hay que llamarla de vez en cuando."""
        with self._candado:
            lib = self._lib
            lib.ei_dispatch(self._ei)
            while evento := lib.ei_get_event(self._ei):
                tipo = lib.ei_event_get_type(evento)
                if tipo == DESCONECTADO:
                    self._viva = False
                elif tipo == ASIENTO:
                    # Función variádica: las capacidades que se piden y un nulo al final.
                    lib.ei_seat_bind_capabilities.restype = None
                    lib.ei_seat_bind_capabilities(ctypes.c_void_p(lib.ei_event_get_seat(evento)), *(
                        ctypes.c_int(c) for c in (ABSOLUTO, BOTONES, RUEDA, TECLADO, TEXTO)), ctypes.c_void_p(None))
                elif tipo == LISTO:
                    aparato = lib.ei_device_ref(lib.ei_event_get_device(evento))
                    self._secuencia += 1
                    lib.ei_device_start_emulating(aparato, self._secuencia)
                    for capacidad in (ABSOLUTO, BOTONES, RUEDA, TECLADO, TEXTO):
                        # El ratón, los botones y la rueda, del mismo aparato absoluto si se puede.
                        if lib.ei_device_has_capability(aparato, capacidad) and (
                                capacidad not in self._aparatos or lib.ei_device_has_capability(aparato, ABSOLUTO)):
                            self._aparatos[capacidad] = aparato
                    self.teclados += lib.ei_device_has_capability(aparato, TECLADO)
                elif tipo in (EN_PAUSA, SIN_APARATO):
                    aparato = lib.ei_event_get_device(evento)
                    self._aparatos = {c: a for c, a in self._aparatos.items() if a != aparato}
                elif tipo == MODIFICADORES:
                    self.trabadas = lib.ei_event_keyboard_get_xkb_mods_locked(evento)
                lib.ei_event_unref(evento)

    @property
    def viva(self):
        return self._viva

    @property
    def escribe_texto(self):
        return TEXTO in self._aparatos

    def _hasta(self, condicion, segundos):
        """Atiende al compositor hasta que se cumpla. Dice si se cumplió."""
        limite = time.monotonic() + segundos
        self.atender()
        while self._viva and not condicion() and time.monotonic() < limite:
            select.select([self._lib.ei_get_fd(self._ei)], [], [], 0.02)
            self.atender()
        return self._viva and bool(condicion())

    def esperar_teclado(self, antes, segundos=2.0):
        """Después de cambiar la distribución: ¿ya llegó el teclado nuevo? «antes» es cuántos iban."""
        with self._candado:
            return self._hasta(lambda: self.teclados > antes and TECLADO in self._aparatos, segundos)

    def _con(self, capacidad):
        # Entre que KWin quita un teclado y da el otro pasan unas milésimas.
        if not self._hasta(lambda: capacidad in self._aparatos, 0.5):
            raise SinManos("la cabina dejó de aceptar el ratón o el teclado")
        return self._aparatos[capacidad]

    def _cuadro(self, aparato):
        self._lib.ei_device_frame(aparato, self._lib.ei_now(self._ei))
        self._lib.ei_dispatch(self._ei)

    def mover(self, x, y):
        with self._candado:
            aparato = self._con(ABSOLUTO)
            self._lib.ei_device_pointer_motion_absolute(aparato, float(x), float(y))
            self._cuadro(aparato)

    def boton(self, codigo, abajo):
        with self._candado:
            aparato = self._con(BOTONES)
            self._lib.ei_device_button_button(aparato, codigo, abajo)
            self._cuadro(aparato)

    def rueda(self, horizontal, vertical):
        """Muescas de la rueda: positivas hacia la derecha y hacia abajo."""
        with self._candado:
            aparato = self._con(RUEDA)
            self._lib.ei_device_scroll_discrete(aparato, int(horizontal * 120), int(vertical * 120))
            self._cuadro(aparato)

    def rueda_fina(self, horizontal, vertical):
        with self._candado:
            aparato = self._con(RUEDA)
            self._lib.ei_device_scroll_delta(aparato, float(horizontal), float(vertical))
            self._cuadro(aparato)

    def tecla(self, codigo, abajo):
        with self._candado:
            aparato = self._con(TECLADO)
            self._lib.ei_device_keyboard_key(aparato, codigo, abajo)
            self._cuadro(aparato)

    def texto(self, texto):
        """Escribe tal cual, con acentos y signos, sin depender de la distribución del teclado."""
        with self._candado:
            aparato = self._con(TEXTO)
            self._lib.ei_device_text_utf8(aparato, texto.encode())
            self._cuadro(aparato)


def combinacion(texto):
    """«ctrl+mayús+s» → [29, 42, 31]. ValueError si alguna tecla no existe."""
    partes = [p.strip().lower() for p in texto.replace("++", "+plus").split("+")]
    partes = [p for p in partes if p] or ([" "] if texto == " " else [])
    if not partes:
        raise ValueError(texto)
    codigos = []
    for parte in partes:
        if parte not in TECLAS:
            raise ValueError(parte)
        codigos.append(TECLAS[parte])
    return codigos
