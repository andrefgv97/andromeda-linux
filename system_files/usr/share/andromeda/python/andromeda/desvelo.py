"""Que el equipo no se duerma mientras un agente trabaja.

Se le pide a Plasma igual que lo pide un reproductor de video, y va atado a su propia conexión:
al terminar se corta y el equipo vuelve a dormirse cuando le toca. Si la cabina se cierra de
golpe, también. La pantalla sí se apaga y se bloquea como siempre, y cerrar la tapa o suspender
a mano sigue mandando.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import dbus

from . import prestado


class Desvelo(prestado.Prestamos):
    def __init__(self, es, en):
        self.RAZON = (es, en)                # se lee en el ícono de la batería
        self.sesion, self.puesto, self.esperando = None, {}, set()

    @property
    def despierto(self):
        return self.sesion is not None

    def poner(self, despierto):
        """Lo pide o lo suelta. Contesta si cambió algo."""
        if despierto == self.despierto:
            return False
        if despierto:
            try:
                self.sesion = dbus.bus.BusConnection(dbus.bus.BusConnection.TYPE_SESSION)
            except dbus.DBusException as error:
                print("sin desvelo:", error, flush=True)
                return False
            self.cuidar(self.sesion, prestado.SUSPENSION, self.pedir_suspension)
        else:
            self.sesion.close()
            self.sesion = None
        return True

    def pedir_suspension(self):
        if self.sesion:                      # si Plasma se reinició justo al soltarlo, ya no hay nada que pedir
            super().pedir_suspension()
