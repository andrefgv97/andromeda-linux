"""Pruebas de juego desde Engine o Godot durante Edición 3D.

GameMode se solicita solo para el hijo en ejecución. Si el servicio no existe,
el peso de CPU se aplica al grupo privado que comparten el editor y la prueba.
Nunca se gira la perilla ni se cambia la pantalla.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import contextlib
import os
import time

from . import comun, creacion, equilibrio, modo, pesos, radeon

SERVICIO = "com.feralinteractive.GameMode"
OBJETO = "/com/feralinteractive/GameMode"
INACTIVO = {"activas": 0, "gamemode": 0, "ajustadas": 0, "motivo": "espera"}


def _ruta():
    return comun.carpeta_sesion() / "partidas.json"


def _registro():
    return comun.carpeta_sesion() / "partidas-pedidas.json"


def estado():
    dato = comun.leer_json(_ruta())
    if modo.actual() == "creacion" and isinstance(dato, dict):
        cuando = dato.get("cuando")
        if type(cuando) in (int, float) and 0 <= time.monotonic() - cuando < 10:
            return {k: dato.get(k, v) for k, v in INACTIVO.items()}
    return dict(INACTIVO)


def _mismo(pid, comienzo):
    try:
        return (pid > 1 and (pesos.PROC / str(pid)).stat().st_uid == os.getuid()
                and pesos.inicio(pid) == comienzo)
    except (OSError, IndexError, ValueError):
        return False


def _pedir(metodo, pid, comienzo):
    """API de supervisor de GameMode. No heredar los plazos largos del cliente C en el bucle de Plasma."""
    try:
        import dbus
    except ImportError:
        return -1
    try:
        objeto = dbus.SessionBus().get_object(SERVICIO, OBJETO, introspect=False)
        gm = dbus.Interface(objeto, SERVICIO)
        with contextlib.ExitStack() as pila:
            fds = []
            if hasattr(os, "pidfd_open") and hasattr(dbus.types, "UnixFd"):
                for numero in (pid, os.getpid()):
                    fd = os.pidfd_open(numero)
                    pila.callback(os.close, fd)
                    fds.append(dbus.types.UnixFd(fd))
            if not _mismo(pid, comienzo):
                return -1
            if fds:
                try:
                    return int(gm.get_dbus_method(metodo + "ByPIDFd")(*fds, timeout=.5))
                except dbus.DBusException as e:
                    if e.get_dbus_name() != "org.freedesktop.DBus.Error.UnknownMethod":
                        return -1
            # GameMode anterior a la API con descriptores.
            if _mismo(pid, comienzo):
                return int(gm.get_dbus_method(metodo + "ByPID")(dbus.Int32(pid), dbus.Int32(os.getpid()), timeout=.5))
    except (OSError, ValueError, TypeError, OverflowError, dbus.DBusException):
        pass
    return -1


def _devolver(pedidas, conservar):
    """La sesión recupera cada solicitud que hizo, incluso si se cerró el editor o murió el servicio."""
    for pid, comienzo in list(pedidas.items()):
        if conservar.get(pid) == comienzo:
            continue
        if not _mismo(pid, comienzo) or _pedir("UnregisterGame", pid, comienzo) == 0:
            del pedidas[pid]
        elif _pedir("QueryStatus", pid, comienzo) in (0, 1):
            del pedidas[pid]


def _guardar(pedidas):
    if pedidas:
        comun.escribir_json(_registro(), pedidas)
    else:
        _registro().unlink(missing_ok=True)


def restaurar():
    """ExecStopPost se ocupa de los préstamos que sigan vivos tras un cierre inesperado."""
    pesos.restaurar()
    _ruta().unlink(missing_ok=True)
    datos = comun.leer_json(_registro())
    if isinstance(datos, dict):
        pedidas = {int(p): t for p, t in datos.items()
                   if p.isdecimal() and len(p) <= 10 and type(t) is int and t >= 0}
        _devolver(pedidas, {})
        _guardar(pedidas)


class Control:
    def __init__(self):
        self.pesos = pesos.Pesos()
        self.pedidas = {}
        self.ajenas = set()
        self.sin_servicio = set()
        self.caliente = False

    def _bloqueo(self, bateria, manual):
        if modo.actual() != "creacion" or radeon.protegido():
            return "protegido"
        if bateria or radeon.bateria():
            return "bateria"
        if manual:
            return "manual"
        recursos = creacion.recursos()
        if recursos["alerta"]:
            return "memoria"
        temperatura = recursos["temperatura"]
        if temperatura is not None:
            self.caliente = temperatura >= (75 if self.caliente else 85)
        if self.caliente or (recursos["compatible"] and temperatura is None):
            return "temperatura"
        if equilibrio.audio() is not False:
            return "audio"
        return ""

    def _jugar(self, pid, comienzo):
        ficha = (pid, comienzo)
        if ficha in self.ajenas:
            return False
        if ficha in self.sin_servicio:
            return True
        situacion = _pedir("QueryStatus", pid, comienzo)
        if self.pedidas.get(pid) == comienzo:
            if situacion in (0, 1):
                del self.pedidas[pid]
                self.ajenas.add(ficha)                     # se retiró a mano
            return False
        if situacion == 2:
            self.ajenas.add(ficha)                         # ya lo pidió otro programa
            return False
        if situacion in (0, 1):
            # ExecStopPost debe conocer la identidad incluso si se corta el servicio durante la petición.
            self.pedidas[pid] = comienzo
            try:
                _guardar(self.pedidas)
            except OSError:
                del self.pedidas[pid]
                return True
            if _pedir("RegisterGame", pid, comienzo) == 0:
                return False
            del self.pedidas[pid]
        self.sin_servicio.add(ficha)
        return True

    def paso(self, bateria=False, manual=False):
        grupos = pesos.partidas()
        activos = {pid: inicio for juegos in grupos.values() for pid, inicio in juegos.items()}
        self.ajenas.intersection_update(activos.items())
        self.sin_servicio.intersection_update(activos.items())
        motivo = self._bloqueo(bateria, manual) if activos else "espera"
        anteriores = self.pedidas.copy()
        _devolver(self.pedidas, {} if motivo else activos)
        alternativos = {}
        if not motivo:
            for grupo, juegos in grupos.items():
                # No dar peso adicional al mismo grupo si GameMode ya atiende a uno de sus jugadores.
                alternativas = [self._jugar(p, t) for p, t in juegos.items()]
                if all(alternativas):
                    alternativos[grupo] = juegos
        ajustadas = self.pesos.jugar(alternativos)
        with contextlib.suppress(OSError):
            if anteriores != self.pedidas or _registro().exists():
                _guardar(self.pedidas)
            if activos:
                n = sum(self.pedidas.get(p) == t for p, t in activos.items())
                d = dict(activas=len(activos), gamemode=n, ajustadas=ajustadas, cuando=time.monotonic(),
                         motivo=motivo or ("gamemode" if n else "cpu" if ajustadas else "sin-ajuste"))
                comun.escribir_json(_ruta(), d)
            else:
                _ruta().unlink(missing_ok=True)
        return True

    def cerrar(self):
        self.pesos.cerrar()
        _devolver(self.pedidas, {})
        with contextlib.suppress(OSError):
            _guardar(self.pedidas)
            _ruta().unlink(missing_ok=True)
