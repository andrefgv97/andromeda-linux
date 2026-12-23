"""¿Por qué no suena?: la parte que escucha, mide y arregla (las reglas están en suena.py).

El servicio vive mientras la ventana está abierta: la ventana lo llama por D-Bus, D-Bus lo
enciende y, cuando la ventana se cierra, se apaga solo. Mientras tanto mira el grafo de
PipeWire, mide qué tan fuerte suena cada punto del camino y se lo cuenta a la ventana.

Medir es escuchar con pw-record los puertos por donde ya pasa el sonido: nada se guarda ni
sale del equipo. La entrada (el micrófono) solo se abre si se eligió seguir un instrumento.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import math
import os
import signal
import subprocess
import sys
import time
from array import array
from pathlib import Path

from . import suena
from .comun import t

TASA = 48000
SONIDO = Path(os.environ.get("ANDROMEDA_PRUEBA_SONIDO", "/usr/share/andromeda/suena/prueba.oga"))
MEMORIA = {"entrada": 3.0, "programa": 3.5, "salida": 3.5}       # segundos: una pausa de la música no es silencio
NADA = -120.0


def correr(*orden, espera=10):
    try:
        return subprocess.run(orden, capture_output=True, text=True, timeout=espera)
    except (OSError, subprocess.TimeoutExpired):
        return None


def leer_grafo():
    hecho = correr("pw-dump")
    try:
        return suena.Grafo(json.loads(hecho.stdout)) if hecho and hecho.returncode == 0 else suena.Grafo([])
    except ValueError:
        return suena.Grafo([])


# ── Medir ────────────────────────────────────────────────────────────────────
class Medidor:
    """Escucha unos puertos y dice qué tan fuerte suenan: el pico, en dB, de cada canal."""

    def __init__(self, cual, canales):
        self.cual, self.canales = cual, canales
        self.nombre = f"{suena.MARCA}-{cual}"
        self.desde = time.monotonic()
        self.unido = False
        self.picos = [NADA] * len(canales)
        self.historia = []                       # [(cuándo, [pico por canal])] de los últimos segundos
        self.sobra = b""
        propiedades = {"node.name": self.nombre, "application.name": "Andromeda", "media.name": t("¿Por qué no suena?", "Why is there no sound?"),
                       "application.icon-name": "andromeda-suena", "stream.monitor": True, "node.dont-reconnect": True,
                       "state.restore-props": False, "state.restore-target": False}
        if cual != "entrada":
            # Medir lo que sale no es usar el micrófono: así Plasma no enciende ese aviso. Al seguir
            # un instrumento sí se abre la entrada, y entonces el aviso tiene que verse.
            propiedades["media.class"] = "Stream/Input/Audio/Internal"
        orden = ["pw-record", "--raw", "--target", "0", "--rate", str(TASA), "--channels", str(len(canales)), "--format", "s16",
                 "--latency", "40ms", "-P", json.dumps(propiedades)]
        if len(canales) > 1:
            orden += ["--channel-map", ",".join(f"AUX{i}" for i in range(len(canales)))]
        try:
            self.proceso = subprocess.Popen([*orden, "-"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            os.set_blocking(self.proceso.stdout.fileno(), False)
        except OSError:
            self.proceso = None

    @property
    def vivo(self):
        return self.proceso is not None and self.proceso.poll() is None

    def unir(self, grafo):
        """Conecta el medidor en cuanto sus puertos aparecen. En una salida, sin mantenerla despierta."""
        if self.unido or not self.vivo:
            return
        # Se busca por proceso: puede quedar por un momento el medidor anterior, con el mismo nombre.
        propio = next((n for n in grafo.nodos.values() if n.nombre == self.nombre and grafo.pid(n) == self.proceso.pid), None)
        oidos = grafo.puertos_de(propio, False) if propio else []
        if len(oidos) < len(self.canales):
            return
        pasivo = [] if self.cual == "entrada" else ["-P"]
        for oido, puertos in zip(oidos, self.canales):
            for puerto in puertos:
                correr("pw-link", *pasivo, str(puerto), str(oido["id"]))
        self.unido = True
        self.desde = time.monotonic()

    def tragar(self):
        """Lee lo que haya llegado y saca los picos."""
        if self.proceso is None:
            return
        datos = self.sobra
        try:
            while pedazo := os.read(self.proceso.stdout.fileno(), 65536):
                datos += pedazo
        except (BlockingIOError, OSError):
            pass
        cuantos = len(self.canales)
        enteros = len(datos) // (2 * cuantos) * 2 * cuantos
        self.sobra = datos[enteros:]
        ahora = time.monotonic()
        if enteros and self.unido:
            muestras = array("h")
            muestras.frombytes(datos[:enteros])
            if sys.byteorder == "big":
                muestras.byteswap()
            self.picos = []
            for canal in range(cuantos):
                suyas = muestras[canal::cuantos]
                pico = max(max(suyas), -min(suyas))
                self.picos.append(20 * math.log10(pico / 32768) if pico > 0 else NADA)
            self.historia.append((ahora, self.picos))
        else:
            self.picos = [NADA] * cuantos        # nadie toca: el grafo está quieto
        limite = ahora - MEMORIA[self.cual]
        while self.historia and self.historia[0][0] < limite:
            self.historia.pop(0)

    def reciente(self):
        """Lo más fuerte de los últimos segundos, por canal; None si es pronto para saberlo."""
        if not self.unido:
            return None
        maximos = [max((p[i] for _, p in self.historia), default=NADA) for i in range(len(self.canales))]
        if max(maximos) < suena.HAY_SENAL and time.monotonic() - self.desde < min(1.6, MEMORIA[self.cual]):
            return None
        return maximos

    def cerrar(self):
        if self.vivo:
            self.proceso.terminate()
        if self.proceso is not None:
            try:
                self.proceso.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.proceso.kill()
                self.proceso.wait()
            self.proceso.stdout.close()


class Oido:
    """Los medidores que hacen falta para lo elegido; se cambian solos cuando cambia el camino."""

    def __init__(self):
        self.medidores = {}

    def poner(self, grafo, elegido):
        puntos = suena.puntos_de_medida(grafo, elegido)
        for cual, medidor in list(self.medidores.items()):
            if medidor.canales != puntos.get(cual) or not medidor.vivo:
                medidor.cerrar()
                del self.medidores[cual]
        for cual, canales in puntos.items():
            if cual not in self.medidores:
                self.medidores[cual] = Medidor(cual, canales)
            self.medidores[cual].unir(grafo)

    def tragar(self):
        for medidor in self.medidores.values():
            medidor.tragar()

    def niveles(self):
        """Para las reglas: lo de los últimos segundos."""
        juntos = {}
        for cual, medidor in self.medidores.items():
            reciente = medidor.reciente()
            if reciente is not None:
                juntos[cual] = reciente if cual == "entrada" else max(reciente)
        return juntos

    def al_momento(self, diagnostico, grafo):
        """Para las luces: el nivel de cada estación ahora mismo."""
        def pico(cual):
            return max(self.medidores[cual].picos) if cual in self.medidores else NADA

        def ganancia(ident):
            nodo = grafo.nodos.get(ident)
            return nodo.ganancia if nodo else -math.inf
        luces = []
        for e in diagnostico["estaciones"]:
            if e["id"] == "programa":
                valor = pico("programa")
                if diagnostico["modo"] == "programa" and valor > NADA and ganancia(e["nodo"]) > -math.inf:
                    valor -= ganancia(e["nodo"])          # lo que manda, antes de su volumen
            elif e["id"] == "suyo":
                valor = pico("programa")
            elif e["id"] == "entrada":
                valor = pico("entrada")
            elif e["id"] == "equipo" or e["id"] == "salida":
                valor = pico("salida") + ganancia(diagnostico["salida"])
            else:
                valor = NADA
            luces.append(max(NADA, min(6.0, valor)))
        return luces

    def cerrar(self):
        for medidor in self.medidores.values():
            medidor.cerrar()
        self.medidores = {}


# ── Los reproductores (MPRIS) ────────────────────────────────────────────────
class Reproductores:
    """Lo que cada programa dice de sí mismo: si está tocando, en pausa y qué."""

    INTERFAZ = "org.mpris.MediaPlayer2"

    def __init__(self, sesion):
        self.sesion = sesion
        self.mudos = {}                          # los que no contestan, para no esperarlos siempre

    def leer(self):
        import dbus
        lista = []
        try:
            nombres = [str(n) for n in self.sesion.list_names() if str(n).startswith(self.INTERFAZ + ".")]
        except dbus.DBusException:
            return []
        # El del navegador vale más que el que pone Plasma por él.
        for nombre in sorted(nombres, key=lambda n: "plasma-browser-integration" in n):
            if nombre.endswith(".playerctld") or self.mudos.get(nombre, 0) > time.monotonic():
                continue
            try:
                objeto = self.sesion.get_object(nombre, "/org/mpris/MediaPlayer2", introspect=False)
                pedir = dbus.Interface(objeto, "org.freedesktop.DBus.Properties").GetAll
                suyo = pedir(self.INTERFAZ, timeout=0.4)
                toca = pedir(self.INTERFAZ + ".Player", timeout=0.4)
                pid = int(self.sesion.get_name_owner(nombre) and self.sesion.call_blocking(
                    "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "GetConnectionUnixProcessID", "s", (nombre,), timeout=0.4))
            except (dbus.DBusException, ValueError):
                self.mudos[nombre] = time.monotonic() + 30
                continue
            datos = toca.get("Metadata") or {}
            lista.append({"nombre": str(suyo.get("Identity") or nombre.rsplit(".", 1)[-1]), "bus": nombre, "pid": pid,
                          "icono": str(suyo.get("DesktopEntry") or ""), "estado": str(toca.get("PlaybackStatus") or ""),
                          "titulo": str(datos.get("xesam:title") or "")})
        return lista

    def tocar(self, nombre, que="Play"):
        import dbus
        try:
            objeto = self.sesion.get_object(nombre, "/org/mpris/MediaPlayer2", introspect=False)
            dbus.Interface(objeto, self.INTERFAZ + ".Player").get_dbus_method(que)(timeout=3)
            return True
        except dbus.DBusException:
            return False


# ── Arreglar ─────────────────────────────────────────────────────────────────
def _bien(*hechos):
    return all(h is not None and h.returncode == 0 for h in hechos)


def _conectar(grafo, nodo, salida):
    """Los cables que faltan entre un programa y una salida: el primero a la izquierda, el segundo a la derecha."""
    salen, entran = grafo.puertos_de(nodo, True), grafo.puertos_de(salida, False)[:2]
    # La salida principal de un DAW se llama Master; si la hay, es la que va a las bocinas.
    usados = [p for p in salen if p["nombre"].lower().startswith("master/")] or salen
    if not usados or not entran:
        return False
    pares = [(usados[0], e) for e in entran] if len(usados) == 1 else list(zip(usados, entran))
    return _bien(*(correr("pw-link", str(s["id"]), str(e["id"])) for s, e in pares))


def _mover(grafo, nodo, destino):
    if not nodo.clase:                                     # JACK: se cambian los cables a mano
        for sale, puerto, entra, otro, _ in grafo.enlaces:
            if sale == nodo.id and entra in grafo.nodos and grafo.nodos[entra].salida:
                correr("pw-link", "-d", str(puerto), str(otro))
        return _conectar(grafo, nodo, destino)
    return _bien(correr("pactl", "move-sink-input", str(nodo.serie), destino.nombre))


def tocar_prueba(destino=None):
    """Toca el sonido de prueba en una salida (o en la de siempre). Devuelve el proceso."""
    orden = ["pw-play", "-P", json.dumps({
        "node.name": suena.PRUEBA, "application.name": t("Prueba de sonido", "Sound test"), "application.icon-name": "andromeda-suena",
        "media.name": t("Tres cuerdas: izquierda, derecha y las dos", "Three plucks: left, right and both"),
        "state.restore-props": False, "state.restore-target": False})]
    if destino:
        orden += ["--target", destino]
    try:
        return subprocess.Popen([*orden, str(SONIDO)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return None


def arreglar(arreglo, grafo, reproductores=None):
    """Hace lo que propone un corte. Contesta si pudo (o el proceso, si puso a sonar algo)."""
    que, datos = arreglo[0], arreglo[1:]
    if que == "mudo":
        return _bien(correr("wpctl", "set-mute", str(datos[0]), "0"))
    if que == "volumen":
        return _bien(correr("wpctl", "set-volume", str(datos[0]), str(datos[1])))
    if que == "usar":
        return _bien(correr("wpctl", "set-default", str(datos[0])))
    if que == "perfil":
        return _bien(correr("wpctl", "set-profile", str(datos[0]), str(datos[1])))
    if que == "play":
        return bool(reproductores and reproductores.tocar(datos[0]))
    if que == "reiniciar":
        unidades = ("pipewire.service", "pipewire-pulse.service", "wireplumber.service")
        correr("systemctl", "--user", "reset-failed", *unidades)
        hecho = _bien(correr("systemctl", "--user", "restart", *unidades, espera=30))
        time.sleep(1.5)
        return hecho
    if que == "probar":
        return tocar_prueba() or False
    if que == "abrir":
        return abrir(datos[0])
    if que in ("conectar", "mover", "conectar-entrada"):
        uno, otro = grafo.nodos.get(datos[0]), grafo.nodos.get(datos[1])
        if uno is None or otro is None:
            return False
        if que == "conectar-entrada":
            return _conectar_entrada(grafo, uno, otro, datos[2])
        if que == "conectar" and uno.clase:
            # Primero por la buena; si el programa pidió que no lo conectaran, con cables.
            if _mover(grafo, uno, otro):
                time.sleep(0.4)
                if leer_grafo().siguientes(uno):
                    return True
            return _conectar(grafo, uno, otro)
        return _conectar(grafo, uno, otro) if que == "conectar" else _mover(grafo, uno, otro)
    return False


def _conectar_entrada(grafo, entrada, programa, cual):
    """El instrumento, a la primera entrada del programa (quitando la que escuchaba, si era otra)."""
    salen, entran = grafo.bocas(entrada), grafo.puertos_de(programa, False)
    if not salen or not entran:
        return False
    puerto = salen[min(int(cual), len(salen) - 1)]
    destinos = {otro for sale, _, entra, otro, _ in grafo.enlaces if sale == entrada.id and entra == programa.id} or {entran[0]["id"]}
    for sale, viejo, entra, otro, _ in grafo.enlaces:
        if sale == entrada.id and entra == programa.id and viejo != puerto["id"]:
            correr("pw-link", "-d", str(viejo), str(otro))
    return _bien(*(correr("pw-link", str(puerto["id"]), str(d)) for d in destinos))


def abrir(programa):
    """Abre un programa como desde el menú."""
    for orden in (["kstart", "--application", programa], ["gtk-launch", programa], [programa]):
        try:
            subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return True
        except OSError:
            continue
    return False


# ── Una sola mirada (la terminal) ────────────────────────────────────────────
def mirar(elegido=None, segundos=1.9, reproductores=None):
    """El diagnóstico una vez, midiendo un momento: (diagnóstico, grafo, opciones)."""
    grafo = leer_grafo()
    dicen = reproductores.leer() if reproductores else []
    tomadas = suena.tarjetas_tomadas()
    opciones = suena.opciones(grafo, dicen)
    if elegido is None:
        elegido = suena.elegir(grafo, dicen, {}, tomadas)
    oido = Oido()
    try:
        fin = time.monotonic() + segundos
        while grafo.vivo and time.monotonic() < fin:
            oido.poner(grafo, elegido)
            if not oido.medidores:
                break
            for _ in range(6):
                time.sleep(0.04)
                oido.tragar()
            grafo = leer_grafo()
        niveles = oido.niveles()
    finally:
        oido.cerrar()
    return suena.diagnosticar(grafo, elegido, niveles, dicen, tomadas), grafo, opciones


# ── El servicio ──────────────────────────────────────────────────────────────
def servir():
    import dbus
    import dbus.service
    from dbus.mainloop.glib import DBusGMainLoop
    from gi.repository import GLib

    class Servicio(dbus.service.Object):
        def __init__(self, sesion, bucle):
            self.sesion, self.bucle = sesion, bucle
            self.grafo = suena.Grafo([])
            self.oido = Oido()
            self.reproductores = Reproductores(sesion)
            self.dicen, self.tomadas = [], []
            self.elegido = None                  # lo que eligió la persona; None = lo que convenga
            self.actual = "p:"
            self.antes_de_probar = None
            self.prueba = None
            self.destino = ""
            self.diagnostico = suena.diagnosticar(self.grafo, "p:")
            self.dicho = ""
            self.orden = []                      # en qué orden aparecieron las opciones, para que no brinquen
            self.quienes = {}
            self.vueltas = 0
            nombre = dbus.service.BusName(suena.NOMBRE_BUS, sesion, do_not_queue=True)
            super().__init__(nombre, suena.OBJETO)
            GLib.timeout_add(600, self.revisar)
            GLib.timeout_add(50, self.escuchar)
            GLib.timeout_add_seconds(20, self.nadie)

        # ── Quién está mirando ──
        def anotar(self, quien):
            if quien not in self.quienes:
                def cambio(dueno):
                    if not dueno and self.quienes.pop(quien, None) and not self.quienes:
                        self.bucle.quit()
                self.quienes[quien] = self.sesion.watch_name_owner(quien, cambio)

        def nadie(self):
            """Alguien lo encendió y no se quedó."""
            if not self.quienes:
                self.bucle.quit()
            return False

        # ── El trabajo ──
        def revisar(self):
            self.vueltas += 1
            self.grafo = leer_grafo()
            if self.vueltas % 3 == 1:
                self.dicen = self.reproductores.leer()
                self.tomadas = suena.tarjetas_tomadas()
            if self.prueba is not None and self.prueba.poll() is not None:
                self.prueba = None
                self.elegido, self.antes_de_probar = self.antes_de_probar, None
            self.pensar()
            return True

        def pensar(self):
            opciones = suena.opciones(self.grafo, self.dicen)
            niveles = self.oido.niveles()
            if self.prueba is not None:
                actual = f"p:{suena.clave_de(t('Prueba de sonido', 'Sound test'))}"
                if not any(o["id"] == actual for o in opciones):
                    return                       # todavía no aparece en el grafo
            elif self.elegido is not None and (any(o["id"] == self.elegido for o in opciones) or self.elegido.startswith("e:")):
                actual = self.elegido
            elif any(o["id"] == self.actual and o["suena"] for o in opciones):
                actual = self.actual             # no salta de un programa a otro mientras el que miras siga sonando
            else:
                actual = suena.elegir(self.grafo, self.dicen, niveles, self.tomadas)
            if actual != self.actual:
                self.actual = actual
                niveles = {}
            self.oido.poner(self.grafo, actual)
            self.diagnostico = suena.diagnosticar(self.grafo, actual, niveles, self.dicen, self.tomadas)
            presentes = [o["id"] for o in opciones]
            self.orden = [i for i in self.orden if i in presentes] + [i for i in presentes if i not in self.orden]
            opciones.sort(key=lambda o: (o["tipo"] != "programa", self.orden.index(o["id"])))
            self.diagnostico["opciones"] = [{k: o[k] for k in ("id", "tipo", "nombre", "icono", "suena")} for o in opciones]
            self.diagnostico["probando"] = self.destino if self.prueba is not None else None
            texto = json.dumps(self.diagnostico, ensure_ascii=False)
            if texto != self.dicho:
                self.dicho = texto
                self.Cambio(texto)

        def escuchar(self):
            self.oido.tragar()
            self.Niveles(*self.oido.al_momento(self.diagnostico, self.grafo))
            return True

        def pronto(self):
            """Después de tocar algo, mira enseguida en lugar de esperar su turno."""
            GLib.timeout_add(120, lambda: self.revisar() and False)

        # ── Lo que se le puede pedir ──
        @dbus.service.method(suena.NOMBRE_BUS, in_signature="", out_signature="s", sender_keyword="quien")
        def Mirar(self, quien=None):
            self.anotar(quien)
            self.dicho = ""
            self.revisar()
            return self.dicho

        @dbus.service.method(suena.NOMBRE_BUS, in_signature="s", out_signature="")
        def Elegir(self, ident):
            self.parar_prueba()
            self.elegido = str(ident) or None
            self.pronto()

        @dbus.service.method(suena.NOMBRE_BUS, in_signature="", out_signature="b")
        def Arreglar(self):
            """Hace lo que propone el corte de ahora; no acepta otra cosa."""
            corte = self.diagnostico.get("corte")
            if not corte or not corte["arreglo"]:
                return False
            if corte["arreglo"][0] == "probar":
                return self.poner_prueba("")
            hecho = bool(arreglar(corte["arreglo"], self.grafo, self.reproductores))
            self.pronto()
            return hecho

        @dbus.service.method(suena.NOMBRE_BUS, in_signature="s", out_signature="b")
        def Pisar(self, estacion):
            """El interruptor de un pedal: si ahí se corta, lo arregla; si no, silencia o vuelve a dar paso."""
            corte = self.diagnostico.get("corte")
            if corte and corte["lugar"] == estacion and corte["arreglo"]:
                return self.Arreglar()
            pieza = next((e for e in self.diagnostico["estaciones"] if e["id"] == estacion), None)
            if pieza is None or pieza["nodo"] is None:
                return False
            if estacion == "programa":
                clave = self.actual[2:] if self.actual.startswith("p:") else ""
                quien = suena.su_reproductor(self.grafo, clave, self.dicen) if clave else None
                hecho = bool(quien and self.reproductores.tocar(quien["bus"], "PlayPause"))
                self.dicen = self.reproductores.leer()
            else:
                hecho = _bien(correr("wpctl", "set-mute", str(pieza["nodo"]), "toggle"))
            self.pronto()
            return hecho

        @dbus.service.method(suena.NOMBRE_BUS, in_signature="i", out_signature="b")
        def Probar(self, salida):
            """Toca el sonido de prueba en una salida (0: la de siempre)."""
            nodo = self.grafo.nodos.get(int(salida))
            return self.poner_prueba(nodo.nombre if nodo is not None and nodo.salida else "")

        @dbus.service.method(suena.NOMBRE_BUS, in_signature="i", out_signature="b")
        def Usar(self, salida):
            """Deja una salida como la de siempre y pasa ahí lo que se está mirando."""
            nodo = self.grafo.nodos.get(int(salida))
            if nodo is None or not nodo.salida:
                return False
            hecho = bool(arreglar(("usar", nodo.id), self.grafo))
            self.pronto()
            return hecho

        @dbus.service.method(suena.NOMBRE_BUS, in_signature="sd", out_signature="b")
        def Volumen(self, estacion, valor):
            """Las perillas: el volumen del programa o el del equipo."""
            for e in self.diagnostico["estaciones"]:
                if e["id"] == estacion and e["volumen"] is not None and e["nodo"]:
                    hecho = _bien(correr("wpctl", "set-volume", str(e["nodo"]), f"{max(0.0, min(1.0, float(valor))):.3f}"))
                    self.pronto()
                    return hecho
            return False

        @dbus.service.signal(suena.NOMBRE_BUS, signature="s")
        def Cambio(self, estado):
            pass

        @dbus.service.signal(suena.NOMBRE_BUS, signature="dddd")
        def Niveles(self, primera, segunda, tercera, cuarta):
            pass

        # ── La prueba ──
        def poner_prueba(self, destino):
            if self.prueba is None:
                self.antes_de_probar = self.elegido
            self.parar_prueba(sigue=True)
            self.prueba, self.destino = tocar_prueba(destino or None), destino
            self.pronto()
            return self.prueba is not None

        def parar_prueba(self, sigue=False):
            if self.prueba is not None:
                self.prueba.terminate()
                self.prueba.wait()
                self.prueba = None
                if not sigue:
                    self.elegido, self.antes_de_probar = self.antes_de_probar, None

        def cerrar(self):
            self.parar_prueba()
            self.oido.cerrar()

    DBusGMainLoop(set_as_default=True)
    bucle = GLib.MainLoop()
    try:
        servicio = Servicio(dbus.SessionBus(), bucle)
    except dbus.DBusException as error:
        print(error, file=sys.stderr)            # ya hay uno
        return 1
    for senal in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_HIGH, senal, bucle.quit)
    try:
        bucle.run()
    finally:
        servicio.cerrar()
    return 0
