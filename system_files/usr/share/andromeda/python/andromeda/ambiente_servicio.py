"""El servicio del ambiente y la música (andromeda-ambiente.service, org.andromedalinux.Ambiente).

Manda a las bocinas lo que toca ambiente.py y vigila cuándo conviene callarse: si otro programa suena, si alguien usa
el micrófono, en los modos Estudio, IA, Juegos y Equilibrio y en el escenario, con la pantalla bloqueada o con poca batería. Al
volver el silencio regresa solo, despacio. Sigue al tema puesto: al cambiar de tema se cruza de un lugar a otro.

Lo enciende andromeda-ambiente.path mientras algo esté encendido, o D-Bus cuando la barra lo llama. En silencio suelta
la tarjeta de sonido (así puede dormirse) y, con los dos apagados, se va.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import contextlib
import fcntl
import json
import signal
import subprocess
import threading
import time

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import Gio, GLib

from . import ambiente, comun, grafo_vivo, ocupado, suena, temas
from .comun import t

BLOQUE = ambiente.TASA // 10               # una décima de segundo
SUELTA = 2.0                               # segundos en silencio antes de soltar la tarjeta
DORMIDO = 45                               # con los dos apagados y sin que nadie llame, para terminar
AVISAN = {
    "org.andromedalinux.Estudio": "estudio",
    "org.andromedalinux.Escenario": "escenario",
    "org.andromedalinux.Modo.IA": "ia",
    "org.andromedalinux.Modo.Juegos": "juegos",
    "org.andromedalinux.Modo.Equilibrio": "equilibrio",
}


# ── A las bocinas ────────────────────────────────────────────────────────────
class Bocina(threading.Thread):
    """Mezcla y escribe. El tubo hacia pw-cat marca el paso: cuando está lleno, espera."""

    def __init__(self, mezcla):
        super().__init__(daemon=True)
        self.mezcla, self.candado, self.despierta = mezcla, threading.Lock(), threading.Event()
        self.proceso, self.fin, self.error = None, False, ""

    def abrir(self):
        propiedades = {"node.name": ambiente.NODO, "application.name": "Andromeda", "media.name": t("Ambiente", "Ambience"),
                       "node.description": t("Ambiente de Andromeda", "Andromeda ambience"), "application.icon-name": "andromeda-ambiente"}
        self.proceso = subprocess.Popen(
            ["pw-cat", "--playback", "--raw", "--rate", str(ambiente.TASA), "--channels", "2", "--format", "f32", "--latency", "100ms",
             "--media-role", "Music", "-P", json.dumps(propiedades), "-"],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, bufsize=0)
        with contextlib.suppress(OSError):
            fcntl.fcntl(self.proceso.stdin.fileno(), fcntl.F_SETPIPE_SZ, 32768)      # menos de una décima: la perilla responde

    def cerrar(self):
        proceso, self.proceso = self.proceso, None
        if proceso is None:
            return
        with contextlib.suppress(OSError):
            proceso.stdin.close()
        try:
            proceso.wait(2)                                  # deja salir lo que ya iba en camino
        except subprocess.TimeoutExpired:
            proceso.kill()
            proceso.wait()

    def run(self):
        ultimo = time.monotonic()
        while not self.fin:
            try:
                with self.candado:
                    y = None if self.mezcla.muda else self.mezcla.bloque(BLOQUE)
                if y is None:
                    if self.proceso and time.monotonic() - ultimo > SUELTA:
                        self.cerrar()
                    self.despierta.wait(0.5 if self.proceso else None)
                    self.despierta.clear()
                    continue
                if self.proceso is None or self.proceso.poll() is not None:
                    self.cerrar()
                    self.abrir()
                datos = memoryview(y.tobytes())
                while datos:
                    datos = datos[self.proceso.stdin.write(datos):]
                ultimo, self.error = time.monotonic(), ""
            except (OSError, ValueError, StopIteration) as error:       # PipeWire se reinició, o falta un archivo
                if str(error) != self.error:
                    self.error = str(error)
                    print(f"ambiente: {error}", flush=True)
                self.cerrar()
                time.sleep(2)
        self.cerrar()

    def hacer(self, que, *cosas):
        """Un cambio en la mezcla, sin que se le mueva el piso a quien está tocando."""
        with self.candado:
            getattr(self.mezcla, que)(*cosas)
        self.despierta.set()

    def terminar(self):
        self.fin = True
        self.despierta.set()
        self.join(4)


# ── El servicio ──────────────────────────────────────────────────────────────
class Servicio(dbus.service.Object):
    def __init__(self):
        self.sesion = dbus.SessionBus()
        self.bucle = GLib.MainLoop()
        self.ajustes = ambiente.ajustes()
        self.tema = temas.puesto() or temas.DE_FABRICA
        self.decision = ambiente.Decision()
        self.avisos = set()                                  # estudio, escenario, ia, juegos, equilibrio, bloqueo, bateria
        self.oido = None                                     # lo que dice PipeWire
        self.bocina = Bocina(ambiente.Mezcla())
        self.vivo = grafo_vivo.GrafoVivo(self.oir)
        self.pulso = 0
        self.llamada = time.monotonic()
        self.dicho = ""

    # ── Lo que suena ─────────────────────────────────────────────────────────
    @property
    def algo(self):
        return any(self.ajustes[cual]["encendido"] for cual in ambiente.CUALES)

    def aplicar(self):
        """Lleva los ajustes y el tema a la mezcla."""
        hay = ambiente.temas()
        for cual in ambiente.CUALES:
            suyo = self.ajustes[cual]
            cual_tema = next((x for x in (suyo["de"], self.tema, temas.DE_FABRICA) if x in hay), "")
            self.bocina.hacer("pon", cual, cual_tema)
            self.bocina.hacer("volumen", cual, suyo["volumen"] / 100 if suyo["encendido"] and cual_tema else 0)
        if self.algo:
            self.vivo.abrir()
        else:
            self.vivo.cerrar()

    # ── Cuándo callarse ──────────────────────────────────────────────────────
    def oir(self):
        self.oido = ambiente.razon(self.vivo.grafo, self.ajustes["ignorar"])
        self.decidir()

    def oir_ya(self):
        """Antes de la primera nota: si justo ahora suena algo, ni empieza."""
        try:
            hecho = subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=5, check=False)
            self.oido = ambiente.razon(suena.Grafo(json.loads(hecho.stdout)), self.ajustes["ignorar"])
        except (OSError, ValueError, subprocess.TimeoutExpired):
            self.oido = None
        if self.oido:
            self.decision.callado = self.oido
            self.bocina.hacer("calla", 0)

    def decidir(self):
        # Primero lo que pidió la persona (escenario, estudio, ia, juegos, equilibrio) y después lo que se oye.
        aviso = next((x for x in ("escenario", "estudio", "ia", "juegos", "equilibrio", "bloqueo", "bateria") if x in self.avisos), None)
        que = self.decision.poner((aviso, "", "") if aviso else self.oido, time.monotonic())
        if que:
            self.bocina.hacer("calla" if que[0] == "calla" else "vuelve", que[1])
        if self.decision.pendiente and not self.pulso:
            self.pulso = GLib.timeout_add(250, self.otra_vez)
        self.contar()

    def otra_vez(self):
        self.pulso = 0
        self.decidir()
        return False

    def avisa(self, cual, si):
        (self.avisos.add if si else self.avisos.discard)(cual)
        self.decidir()

    # ── Contar ───────────────────────────────────────────────────────────────
    def resumen(self):
        d = {"tema": self.tema, "callado": None, "error": self.bocina.error}
        if self.decision.callado and self.algo:
            modo, quien, clave = self.decision.callado
            d["callado"] = {"por": modo, "quien": quien, "clave": clave, "dice": ambiente.explica(self.decision.callado)}
        for cual in ambiente.CUALES:
            tema = self.bocina.mezcla.canales[cual].tema or temas.DE_FABRICA
            d[cual] = {**self.ajustes[cual], "tema": tema, "nombre": ambiente.nombre(cual, tema), "lista": ambiente.lista(cual)}
        d["ignorar"] = self.ajustes["ignorar"]
        return d

    def contar(self):
        texto = json.dumps(self.resumen(), ensure_ascii=False)
        if texto != self.dicho:
            self.dicho = texto
            self.Cambio(texto)

    def cuidar(self):
        if self.algo and temas.puesto() not in (self.tema, None):
            self.otro_tema()
        si = self.algo and ocupado.con_poca_bateria(15)
        if si != ("bateria" in self.avisos):
            self.avisa("bateria", si)
        # En los modos IA, Juegos y Equilibrio tampoco se queda ocupando memoria: el modo lo vuelve a encender al salir.
        if (not self.algo or self.avisos & {"ia", "juegos", "equilibrio"}) and time.monotonic() - self.llamada > DORMIDO:
            self.bucle.quit()
        return True

    def otro_tema(self, *_):
        tema = temas.puesto() or temas.DE_FABRICA
        if tema != self.tema:
            self.tema = tema
            self.aplicar()
            self.contar()
        return False

    # ── Lo que se le pide ────────────────────────────────────────────────────
    @dbus.service.method(ambiente.NOMBRE_BUS, in_signature="", out_signature="s")
    def Estado(self):
        self.llamada = time.monotonic()
        return json.dumps(self.resumen(), ensure_ascii=False)

    @dbus.service.method(ambiente.NOMBRE_BUS, in_signature="s", out_signature="s")
    def Cambiar(self, cambios):
        """{"musica": {"encendido": true, "volumen": 40, "de": "lino"}, "ignorar": [...]}: solo lo que cambia."""
        self.llamada = time.monotonic()
        try:
            pedido = json.loads(str(cambios))
        except ValueError:
            pedido = {}
        nuevo = ambiente.cambiar(self.ajustes, pedido)
        if nuevo != self.ajustes:
            enciende = any(nuevo[c]["encendido"] and not self.ajustes[c]["encendido"] for c in ambiente.CUALES)
            self.ajustes = nuevo
            ambiente.guardar(nuevo)
            if enciende and not self.vivo.objetos:
                self.oir_ya()
            self.aplicar()
            if "ignorar" in pedido:
                if self.decision.callado and self.decision.callado[2] in nuevo["ignorar"]:
                    self.decision.perdonar()
                self.oir()
            self.contar()
        return self.Estado()

    @dbus.service.signal(ambiente.NOMBRE_BUS, signature="s")
    def Cambio(self, estado):
        """A todos: el estado completo, cada vez que algo cambia."""

    # ── Vida ─────────────────────────────────────────────────────────────────
    def servir(self):
        for senal in (signal.SIGTERM, signal.SIGINT):
            GLib.unix_signal_add(GLib.PRIORITY_HIGH, senal, self.bucle.quit)
        nombre = dbus.service.BusName(ambiente.NOMBRE_BUS, self.sesion, do_not_queue=True)
        dbus.service.Object.__init__(self, nombre, ambiente.OBJETO)
        for nombre, cual in AVISAN.items():
            self.sesion.watch_name_owner(nombre, lambda dueno, cual=cual: self.avisa(cual, bool(dueno)))
        self.sesion.add_signal_receiver(lambda si: self.avisa("bloqueo", bool(si)), "ActiveChanged", "org.freedesktop.ScreenSaver")
        # El tema: Plasma lo anota en un archivo. Se mira ese archivo, no al reloj.
        ajustes = Gio.File.new_for_path(str(temas.config() / "kdedefaults" / "package")).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
        ajustes.connect("changed", lambda *_: GLib.timeout_add(300, self.otro_tema) and None)
        if self.algo:
            self.oir_ya()
        self.aplicar()
        self.bocina.start()
        GLib.timeout_add_seconds(30, self.cuidar)
        try:
            self.bucle.run()
        finally:
            self.vivo.cerrar()
            self.bocina.hacer("calla", 0.25)
            time.sleep(0.4 if self.bocina.proceso else 0)
            self.bocina.terminar()


def servir():
    DBusGMainLoop(set_as_default=True)
    comun.carpeta_estado().mkdir(parents=True, exist_ok=True)
    try:
        Servicio().servir()
    except dbus.exceptions.NameExistsException:
        return 0                                             # ya hay uno
    return 0
