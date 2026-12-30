"""El servicio de los modos Eco, IA, Juegos, Creación 3D y Equilibrio.

Mientras corre, sostiene lo que el modo le pide prestado al equipo (ver prestado.py y la tabla de modo.py) y, al terminar,
«andromeda-modo soltar» devuelve lo que no se suelta solo. systemd lo corre siempre al final, también si este programa se
cierra de golpe:

  pantalla     sus hercios, su brillo y su ritmo de antes (pantallas.py)
  servicios    los que se pausaron vuelven a andar
  ambiente     vuelve si estaba encendido
  actualizar   las automáticas dejan de esperar
  modelos      al pasar de IA a Equilibrio siguen cargados para trabajar con ellos
  pesos        Equilibrio y Edición devuelven prioridades y pruebas con GameMode

IA y Creación 3D piden rendimiento solo con corriente. En IA hay un fusible que suelta el modelo si falta memoria.
En Creación 3D y Equilibrio solo se avisa para que la persona pueda guardar su trabajo.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import signal
import threading
import time

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

from . import comun, fusible, modo, pantallas, prestado

CORRIENTE = "org.freedesktop.UPower"
OBJETO_CORRIENTE = "/org/freedesktop/UPower"
PROPIEDADES = "org.freedesktop.DBus.Properties"


def vigilar_memoria(fin):
    """Un aviso lento no debe bloquear el bucle que atiende la corriente y la salida."""
    from . import creacion
    while not fin.wait(7):
        try:
            creacion.vigilar_memoria()
        except (OSError, ValueError):
            continue


class Servicio(prestado.Prestamos, dbus.service.Object):
    QUIEN = "andromeda-modo"

    def __init__(self, cual):
        self.cual = cual
        nombre = modo.NOMBRES[cual]
        self.MODO = (f"Modo {nombre[0]}", f"{nombre[1]} mode")
        self.RAZON = modo.RAZON[cual]
        self.PERFIL = modo.PERFIL.get(cual)                # Equilibrio pide rendimiento solo cuando lo necesita.
        self.PIDE = tuple(modo.PRESTAMO[luz] for luz in modo.PIDE[cual] if luz in modo.PRESTAMO)
        self.preparar()
        self.fusible = fusible.Fusible(self.se_fundio, pronto=False) if "fusible" in modo.PIDE[cual] else None
        self.fundido = None
        self.desde = time.time()
        self.cuida_bateria = cual in modo.SOLO_CON_CORRIENTE
        self.bateria = False
        self.pausados = []
        self.imagen = None
        self.bucle = GLib.MainLoop()
        self.control = None
        if cual == "equilibrio":
            from . import equilibrio
            self.control = equilibrio.Control()
        elif cual == "creacion":
            from . import partidas
            self.control = partidas.Control()

    # ── La energía ───────────────────────────────────────────────────────────
    def con_bateria(self):
        try:
            corriente = dbus.Interface(self.sistema.get_object(CORRIENTE, OBJETO_CORRIENTE, introspect=False), PROPIEDADES)
            return bool(corriente.Get(CORRIENTE, "OnBattery", timeout=5))
        except dbus.DBusException:
            if self.cual in modo.CREACION:
                from . import radeon
                return radeon.bateria()
            return False

    def pedir_energia(self):
        self.bateria = self.cuida_bateria and self.con_bateria()
        if self.bateria:
            self.puesto["energia"] = False
            return
        super().pedir_energia()

    def cambio_la_corriente(self, interfaz, cambios, _):
        if interfaz != CORRIENTE or "OnBattery" not in cambios:
            return
        self.bateria = bool(cambios["OnBattery"])
        if self.bateria and self.ficha is not None:
            self.devolver_energia()
        elif not self.bateria and self.ficha is None and "energia" not in self.esperando:
            self.pedir_energia()

    def devolver_energia(self):
        energia = dbus.Interface(self.sistema.get_object(prestado.ENERGIA, prestado.OBJETO_ENERGIA, introspect=False), prestado.ENERGIA)
        energia.ReleaseProfile(dbus.UInt32(self.ficha), reply_handler=lambda: None, error_handler=lambda _: None)
        self.ficha, self.puesto["energia"] = None, False

    # ── Lo que se pausa ──────────────────────────────────────────────────────
    def pausar(self, marca):
        """Detiene los servicios que estén andando y apunta cuáles, para que «soltar» los devuelva."""
        unidades = [*modo.PAUSA[self.cual], *(modo.AMBIENTE if "ambiente" in modo.PIDE[self.cual] else ())]
        if not unidades:
            return
        dicho = modo.sistema("is-active", *unidades).stdout.split()
        self.pausados = [u for u, como in zip(unidades, dicho, strict=False) if como in ("active", "activating")]
        if self.pausados:
            (marca / "pausados").write_text("\n".join(self.pausados))
            modo.sistema("stop", "--no-block", *self.pausados)

    def se_fundio(self, fuera):
        self.fundido = fusible.anotar(fuera)
        self.publicar()

    def equilibrar(self):
        try:
            if self.cual == "creacion":
                self.control.paso(self.bateria, self.ficha is not None and not self.puesto.get("energia"))
            else:
                self.control.paso()
        except Exception:
            # Si falla el controlador hay que devolver los pesos y el perfil, aunque GLib descarte el temporizador.
            self.bucle.quit()
            raise
        return True

    # ── Decir cómo va ────────────────────────────────────────────────────────
    def estado(self):
        return {"modo": self.cual, "desde": self.desde, "puesto": dict(self.puesto), "esperando": sorted(self.esperando), "bateria": self.bateria,
                "pausados": [u for u in self.pausados if u in modo.SERVICIOS], "imagen": self.imagen, "fundido": self.fundido}

    def publicar(self):
        """Solo escribe cuando algo cambió: aquí no hay nada que contar cada segundo."""
        if self.bateria and self.ficha is not None:          # se desconectó la corriente mientras respondía HoldProfile
            self.devolver_energia()
        nuevo = self.estado()
        if nuevo != self.dicho:
            try:
                comun.escribir_json(modo.ruta_estado(), nuevo)
                self.dicho = nuevo
            except OSError:
                pass
        return True

    # ── Vida ─────────────────────────────────────────────────────────────────
    def servir(self):
        self.dicho = None
        marca = prestado.carpeta_marca(modo.CARPETA)
        marca.mkdir(mode=0o700, parents=True, exist_ok=True)
        (marca / "modo").write_text(self.cual)
        if "actualizar" in modo.PIDE[self.cual]:
            prestado.apartar_actualizaciones(marca)
        self.pausar(marca)
        if "imagen" in modo.PIDE[self.cual]:
            self.imagen = pantallas.pedir(self.cual)
        self.pedir_prestado()
        if self.fusible:
            self.puesto["fusible"] = self.fusible.poner()
        if self.sistema is not None and self.cuida_bateria:
            self.sistema.add_signal_receiver(self.cambio_la_corriente, "PropertiesChanged", PROPIEDADES, CORRIENTE, OBJETO_CORRIENTE)
        self.publicar()
        # Mientras contestan, seguido; después basta con asomarse de vez en cuando.
        GLib.timeout_add(150, lambda: self.publicar() and bool(self.esperando))
        GLib.timeout_add_seconds(3, self.publicar)
        for senal in (signal.SIGTERM, signal.SIGINT):
            GLib.unix_signal_add(GLib.PRIORITY_HIGH, senal, self.bucle.quit)
        # Tomar los nombres es lo último: el fondo, los widgets, el ambiente y la barra se enteran por ellos. El que vigila
        # systemd va al final, para que al terminar de arrancar ya estén los dos.
        apellido = dbus.service.BusName(f"{modo.NOMBRE_BUS}.{modo.APELLIDO[self.cual]}", self.sesion, do_not_queue=True)
        nombre = dbus.service.BusName(modo.NOMBRE_BUS, self.sesion, do_not_queue=True)
        dbus.service.Object.__init__(self, nombre, modo.OBJETO)
        fin = threading.Event()
        try:
            if self.cual in modo.CREACION:
                threading.Thread(target=vigilar_memoria, args=(fin,), daemon=True).start()
            if self.control is not None:
                GLib.timeout_add_seconds(2 if self.cual == "creacion" else 3, self.equilibrar)
            self.bucle.run()
        finally:
            fin.set()
            modo.ruta_estado().unlink(missing_ok=True)
            if self.control is not None:
                self.control.cerrar()
            del apellido


def pedido():
    try:
        return modo.ruta_pedido().read_text().strip()
    except OSError:
        return ""


def soltar():
    """Lo corre systemd al terminar el servicio, también si se cerró de golpe."""
    marca = prestado.carpeta_marca(modo.CARPETA)
    modo.ruta_estado().unlink(missing_ok=True)
    try:
        pausados = [u for u in (marca / "pausados").read_text().split() if u in modo.SERVICIOS or u in modo.AMBIENTE]
    except OSError:
        pausados = []
    if pausados:
        modo.sistema("start", "--no-block", *pausados)
    pantallas.devolver()
    if (marca / "activo").exists():
        prestado.retomar_actualizaciones(marca)
    try:
        anterior = (marca / "modo").read_text().strip()
    except OSError:
        return
    if anterior == "creacion":
        from . import partidas
        partidas.restaurar()
    if anterior == "equilibrio":
        from . import equilibrio, pesos
        pesos.restaurar()                                # también después de un cierre forzoso
        equilibrio.registro().unlink(missing_ok=True)
    if anterior == "ia" and pedido() != "equilibrio":
        from . import ia
        solto, quedan = ia.soltar()
        comun.escribir_json(modo.ruta_solto(), {"cuando": time.time(), "solto": solto, "quedan": quedan})


def servir():
    DBusGMainLoop(set_as_default=True)
    cual = pedido()
    if cual not in modo.DEL_SERVICIO:
        return 2                                         # nadie giró la perilla: no se inventa un modo
    Servicio(cual).servir()
    return 0
