"""Lo que los modos le piden prestado al sistema mientras están encendidos.

Lo usan los modos (Eco, IA, Juegos y Estudio), el Modo Escenario y las caras del Cubo. Nada se cambia de forma permanente: cada cosa se
le pide a quien la maneja y va atada a la conexión de este programa, así que si se cierra de
golpe el sistema la recupera solo. Lo que no se puede atar (el buffer, las actualizaciones, el
silencio de los avisos) lo devuelve «soltar», que systemd corre siempre al final.

  energía     el procesador al máximo (la misma vía que el modo de energía de Plasma)
  avisos      No molestar
  bloqueo     la pantalla ni se apaga ni se bloquea
  suspensión  el equipo no se suspende solo
  actualizar  las actualizaciones automáticas esperan

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import subprocess
import sys
from pathlib import Path

import dbus
from gi.repository import GLib

from .comun import t

ACTUALIZADOR = "uupd.service"            # el de Bazzite; en ARM no existe y basta la condición
ENERGIA = "org.freedesktop.UPower.PowerProfiles"
OBJETO_ENERGIA = "/org/freedesktop/UPower/PowerProfiles"
AVISOS = "org.freedesktop.Notifications"
PANTALLA = "org.freedesktop.ScreenSaver"
SUSPENSION = "org.freedesktop.PowerManagement.Inhibit"


def metadatos(clave, valor=None, *, cuales="settings"):
    """Lee o cambia un ajuste vivo de PipeWire. Al leer devuelve su valor como texto."""
    orden = ["pw-metadata", "-n", cuales, "0", clave]
    if valor is not None:
        orden.append(str(valor))
        if str(valor).startswith("{"):
            orden.append("Spa:String:JSON")
    try:
        hecho = subprocess.run(orden, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if valor is not None:
        return hecho.returncode == 0 or None
    for linea in hecho.stdout.splitlines():
        if f"key:'{clave}'" in linea:
            resto = linea.split("value:'", 1)[1]
            return resto.rsplit("' type:'", 1)[0] if "' type:'" in resto else resto.split("'", 1)[0]
    return None


class Prestamos:
    """Se mezcla con el servicio de cada modo, que dice cómo se llama."""

    MODO = ("", "")
    QUIEN = ""
    RAZON = ("", "")
    PERFIL = "performance"               # o «power-saver», para el modo Eco y las caras tranquilas del Cubo
    PIDE = ("energia", "avisos", "bloqueo", "suspension")

    def preparar(self, *mas):
        self.puesto = dict.fromkeys((*self.PIDE, *mas), False)
        self.esperando = set()           # lo que se pidió y todavía no contestan
        self.ficha = None                # el número del préstamo de energía
        self.sesion = dbus.SessionBus()
        self.sistema = None

    def pedir_prestado(self):
        try:
            self.sistema = dbus.SystemBus()
            if "energia" in self.PIDE:
                self.cuidar(self.sistema, ENERGIA, self.pedir_energia)
                self.sistema.add_signal_receiver(self.soltaron_energia, "ProfileReleased", ENERGIA)
        except dbus.DBusException:
            pass
        for clave, nombre, pedir in (("avisos", AVISOS, self.pedir_avisos), ("bloqueo", PANTALLA, self.pedir_bloqueo), ("suspension", SUSPENSION, self.pedir_suspension)):
            if clave in self.PIDE:
                self.cuidar(self.sesion, nombre, pedir)

    def _pedir(self, clave, bus, nombre, objeto, metodo, *argumentos, al_lograr=None):
        """Pide algo sin quedarse esperando: si un servicio tarda, el modo ya está encendido."""
        def listo(respuesta=None):
            self.puesto[clave] = True
            self.esperando.discard(clave)
            if al_lograr:
                al_lograr(respuesta)

        def fallo(error):
            self.puesto[clave] = False
            self.esperando.discard(clave)
            print(f"{nombre}.{metodo}: {error}", file=sys.stderr, flush=True)
        self.esperando.add(clave)
        try:
            remoto = bus.get_object(nombre, objeto, introspect=False, follow_name_owner_changes=True)
            dbus.Interface(remoto, nombre).get_dbus_method(metodo)(*argumentos, reply_handler=listo, error_handler=fallo, timeout=20)
        except dbus.DBusException as error:
            fallo(error)

    def pedir_energia(self):
        self._pedir("energia", self.sistema, ENERGIA, OBJETO_ENERGIA, "HoldProfile", self.PERFIL, t(*self.MODO), self.QUIEN,
                    al_lograr=lambda ficha: setattr(self, "ficha", int(ficha)))

    def soltaron_energia(self, ficha):
        """Alguien eligió otro modo de energía a mano mientras tanto: manda la persona."""
        if self.ficha is not None and int(ficha) == self.ficha:
            self.puesto["energia"] = False

    def pedir_avisos(self):
        self._pedir("avisos", self.sesion, AVISOS, "/org/freedesktop/Notifications", "Inhibit", self.QUIEN, t(*self.MODO), dbus.Dictionary({}, signature="sv"))

    def pedir_bloqueo(self):
        self._pedir("bloqueo", self.sesion, PANTALLA, "/org/freedesktop/ScreenSaver", "Inhibit", "Andromeda", t(*self.RAZON))

    def pedir_suspension(self):
        self._pedir("suspension", self.sesion, SUSPENSION, "/org/freedesktop/PowerManagement/Inhibit", "Inhibit", "Andromeda", t(*self.RAZON))

    def cuidar(self, bus, nombre, pedir):
        """Lo pide ahora y otra vez si quien lo maneja se reinicia (Plasma, por ejemplo)."""
        pedir()
        visto = []

        def cambio(dueno):
            if visto and dueno and dueno != visto[-1]:
                GLib.timeout_add(1500, lambda: pedir() and False)
            visto.append(dueno)
        bus.watch_name_owner(nombre, cambio)


# ── La carpeta del modo ──────────────────────────────────────────────────────
def carpeta_marca(nombre):
    """La carpeta que systemd crea al encender y borra al apagar (RuntimeDirectory)."""
    ruta = os.environ.get("RUNTIME_DIRECTORY", "").split(":")[0]
    return Path(ruta) if ruta else Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}") / nombre


# ── Las actualizaciones ──────────────────────────────────────────────────────
def actualizador(*orden):
    """systemctl con el actualizador de Bazzite. Su regla de polkit deja manejarlo sin contraseña."""
    try:
        return subprocess.run(["systemctl", "--no-ask-password", *orden, ACTUALIZADOR], capture_output=True,
                              text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None


def apartar_actualizaciones(marca):
    """Con esta marca las automáticas esperan (ConditionPathExistsGlob); la que iba en camino se detiene."""
    (marca / "activo").touch()
    hecho = actualizador("is-active")
    if hecho and hecho.stdout.strip() in ("active", "activating"):
        (marca / "detenida").touch()
        actualizador("stop", "--no-block")


def _saltada(desde):
    """¿Al actualizador le tocó correr mientras el modo estaba encendido y la condición lo detuvo?"""
    hecho = actualizador("show", "--timestamp=unix", "--property=ConditionResult,ConditionTimestamp")
    if not desde or hecho is None or hecho.returncode != 0:
        return False
    datos = dict(linea.split("=", 1) for linea in hecho.stdout.splitlines() if "=" in linea)
    cuando = datos.get("ConditionTimestamp", "").lstrip("@").split(".")[0]
    return datos.get("ConditionResult") == "no" and cuando.isdigit() and int(cuando) >= int(desde)


def retomar_actualizaciones(marca):
    """Si por el modo se detuvo o se saltó una actualización, se retoma. Si el otro modo sigue
    encendido, su marca la vuelve a detener, y la retomará él."""
    try:
        desde = (marca / "activo").stat().st_mtime
    except OSError:
        desde = 0
    (marca / "activo").unlink(missing_ok=True)
    if (marca / "detenida").exists() or _saltada(desde):
        actualizador("start", "--no-block")
