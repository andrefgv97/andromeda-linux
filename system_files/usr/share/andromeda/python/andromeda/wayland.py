"""Un cliente mínimo de Wayland, sin ventanas, para tres cosas que pide cada cabina:

  - una segunda puerta para las apps (wp_security_context_v1), por la que KWin no deja
    grabar la pantalla ni fingir teclas,
  - la imagen en vivo de la cabina por PipeWire (zkde_screencast_unstable_v1), y
  - cuántas ventanas tiene abiertas (org_kde_plasma_window_management).

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import array
import os
import select
import socket
import struct
import time


class ErrorWayland(RuntimeError):
    pass


def _cadena(texto):
    datos = texto.encode() + b"\0"
    return struct.pack("<I", len(datos)) + datos + b"\0" * (-len(datos) % 4)


def _leer_cadena(datos, lugar):
    largo = struct.unpack_from("<I", datos, lugar)[0]
    return datos[lugar + 4:lugar + 4 + max(0, largo - 1)].decode(errors="replace"), lugar + 4 + largo + (-largo % 4)


class Cliente:
    PANTALLA = 1                             # wl_display

    def __init__(self, ruta):
        self.enchufe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.enchufe.connect(str(ruta))
        self._ultimo = 1
        self._pendiente = b""
        self.eventos = {}                    # objeto → [(número de evento, datos)]
        self.globales = {}                   # interfaz → [(nombre, versión)]
        self._registro = self.nuevo()
        self.pedir(self.PANTALLA, 1, struct.pack("<I", self._registro))      # get_registry
        self.ida_y_vuelta()

    def nuevo(self):
        self._ultimo += 1
        return self._ultimo

    def pedir(self, objeto, numero, datos=b"", descriptores=()):
        mensaje = struct.pack("<II", objeto, ((8 + len(datos)) << 16) | numero) + datos
        anexo = [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", descriptores))] if descriptores else []
        self.enchufe.sendmsg([mensaje], anexo)

    def atender(self, espera=0.0):
        """Lee lo que haya llegado; devuelve si llegó algo."""
        if not select.select([self.enchufe], [], [], espera)[0]:
            return False
        datos, anexos, _, _ = self.enchufe.recvmsg(1 << 16, 1024)
        for _, _, crudo in anexos:           # nadie aquí espera descriptores: se cierran
            for fd in array.array("i", crudo[:len(crudo) // 4 * 4]):
                os.close(fd)
        if not datos:
            raise ErrorWayland("el compositor cerró la conexión")
        self._pendiente += datos
        while len(self._pendiente) >= 8:
            objeto, resto = struct.unpack_from("<II", self._pendiente)
            largo, numero = resto >> 16, resto & 0xFFFF
            if len(self._pendiente) < largo:
                break
            cuerpo, self._pendiente = self._pendiente[8:largo], self._pendiente[largo:]
            if objeto == self.PANTALLA and numero == 0:
                _, codigo = struct.unpack_from("<II", cuerpo)
                raise ErrorWayland(f"{_leer_cadena(cuerpo, 8)[0]} ({codigo})")
            if objeto == self._registro and numero == 0:
                interfaz, lugar = _leer_cadena(cuerpo, 4)
                self.globales.setdefault(interfaz, []).append(
                    (struct.unpack_from("<I", cuerpo)[0], struct.unpack_from("<I", cuerpo, lugar)[0]))
            else:
                self.eventos.setdefault(objeto, []).append((numero, cuerpo))
        return True

    def ida_y_vuelta(self, espera=10.0):
        """Espera a que el compositor haya procesado todo lo pedido."""
        aviso = self.nuevo()
        self.pedir(self.PANTALLA, 0, struct.pack("<I", aviso))               # sync
        limite = time.monotonic() + espera
        while not self.eventos.pop(aviso, None):
            if time.monotonic() > limite:
                raise ErrorWayland("el compositor no responde")
            self.atender(0.2)

    def unir(self, interfaz, version):
        """Pide un objeto global. ErrorWayland si el compositor no lo ofrece."""
        if interfaz not in self.globales:
            raise ErrorWayland(f"el compositor no ofrece {interfaz}")
        nombre, ofrecida = self.globales[interfaz][0]
        objeto = self.nuevo()
        self.pedir(self._registro, 0, struct.pack("<I", nombre) + _cadena(interfaz)
                   + struct.pack("<II", min(version, ofrecida), objeto))
        return objeto

    # ── La puerta de las apps ────────────────────────────────────────────────
    def abrir_puerta(self, ruta, app, instancia):
        """Crea un enchufe de Wayland restringido. Vale mientras viva este cliente."""
        gestor = self.unir("wp_security_context_manager_v1", 1)
        puerta = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        puerta.bind(str(ruta))
        puerta.listen(64)
        lectura, self._cierre = os.pipe()    # al cerrarse (o morir este proceso), KWin cierra la puerta
        contexto = self.nuevo()
        self.pedir(gestor, 1, struct.pack("<I", contexto), [puerta.fileno(), lectura])
        self.pedir(contexto, 1, _cadena("org.andromedalinux.cabina"))
        self.pedir(contexto, 2, _cadena(app))
        self.pedir(contexto, 3, _cadena(instancia))
        self.pedir(contexto, 4)                                              # commit
        self.ida_y_vuelta()
        os.close(lectura)
        puerta.close()

    # ── La imagen en vivo ────────────────────────────────────────────────────
    def transmitir(self, con_puntero=True, espera=10.0):
        """Empieza a mandar la pantalla a PipeWire. Devuelve (nodo, serie)."""
        pantalla = self.unir("wl_output", 2)
        gestor = self.unir("zkde_screencast_unstable_v1", 6)
        flujo = self.nuevo()
        self.pedir(gestor, 0, struct.pack("<III", flujo, pantalla, 2 if con_puntero else 1))
        limite, serie = time.monotonic() + espera, 0
        while time.monotonic() < limite:
            for numero, cuerpo in self.eventos.pop(flujo, []):
                if numero == 3:
                    alto, bajo = struct.unpack_from("<II", cuerpo)
                    serie = (alto << 32) | bajo
                elif numero == 1:
                    return struct.unpack_from("<I", cuerpo)[0], serie
                elif numero == 2:
                    raise ErrorWayland(_leer_cadena(cuerpo, 0)[0])
                elif numero == 0:
                    raise ErrorWayland("KWin cerró la transmisión")
            self.atender(0.2)
        raise ErrorWayland("KWin no empezó la transmisión")

    # ── Las ventanas ─────────────────────────────────────────────────────────
    def mirar_ventanas(self):
        """Desde aquí, KWin avisa cada vez que se abre o se cierra una."""
        self._ventanas = self.unir("org_kde_plasma_window_management", 11)
        self.ida_y_vuelta()

    def cuantas_ventanas(self):
        """Las que hay ahora, las haya abierto quien las haya abierto. None si no ha cambiado nada desde la última vez."""
        listas = [cuerpo for numero, cuerpo in self.eventos.pop(self._ventanas, []) if numero == 2]
        return struct.unpack_from("<I", listas[-1])[0] // 4 if listas else None

    def cerrar(self):
        self.enchufe.close()
