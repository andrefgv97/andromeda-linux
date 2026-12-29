"""El servicio del Cubo («andromeda-cubo servir», andromeda-cubo.service).

Mientras estás en una cara sostiene lo que esa cara necesita, y al salir lo devuelve:

  avisos      No molestar
  internet    tus programas no salen, pero el Wi-Fi sigue conectado (cerrojos.py)
  energía     ahorro o todo el rendimiento (la misma vía que el modo de energía de Plasma)
  estudio     el Modo Estudio, si estaba apagado
  y en Phantom, el micrófono, la cámara y las memorias USB (cerrojos.py)

Cada estancia va por sus propias conexiones. Al cerrarlas, Plasma, el modo de energía y el internet
recuperan lo suyo solos: también si este programa se cierra de golpe. El Modo Estudio lo apaga, y la
voz de los micrófonos la devuelve, «andromeda-cubo soltar», que systemd corre siempre al final.

En los cubos que se agregan, cada cara es un escritorio de la persona, y para ir a él hay que mudarse de
verdad (mudanza.py). Debajo de una cara con ventana siempre queda uno, el de siempre o uno propio.

La ventana de la cara la acompaña: si se cierra o se cae, la estancia termina. También guarda las
hojas de Papel (hojas.py), porque una ventana de QML no escribe archivos, y le cuenta a la consola
del Estudio en qué cara estás, para que el ritmo te siga bajito o se calle.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import signal
import subprocess
import sys
import threading
import time

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

from . import cerrojos, comun, consola, cubo, cubos, estudio, hojas, juegos, mando, modo, mudanza, prestado, propias, torre, ventanas

PACIENCIA = 25                            # segundos sin caras ni preguntas para irse a dormir
MIRADAS, ENTRE_MIRADAS = 54, 150          # cuántas veces se ve si el Cubo ya se abrió, y cada cuántos milésimos: ocho segundos
CADA = 60                                 # segundos entre un apunte y otro de lo que hay abierto en un escritorio propio
PERFILES = {"ahorro": "power-saver", "toda": "performance"}
PAPEL = f"{cubo.NOMBRE_BUS}.Papel"
JUEGOS = f"{cubo.NOMBRE_BUS}.Juegos"
FANTASMA = f"{cubo.NOMBRE_BUS}.Fantasma"
TORRE = f"{cubo.NOMBRE_BUS}.Torre"
CUBOS = f"{cubo.NOMBRE_BUS}.Cubos"


def propia(bus):
    """Una conexión solo para una estancia. Por omisión, cerrarla cerraría el programa entero."""
    conexion = bus(private=True)
    conexion.set_exit_on_disconnect(False)
    return conexion


# ── El Modo Estudio, prestado ────────────────────────────────────────────────
def marca_estudio():
    """Está mientras el Modo Estudio lo haya encendido una cara, y no la persona. Dice de qué modo se venía."""
    return comun.carpeta_sesion() / "cubo-estudio"


def modo_estudio(*orden):
    """systemctl con la unidad del Modo Estudio: (si salió bien, lo que dijo)."""
    try:
        hecho = subprocess.run(["systemctl", "--user", *orden, estudio.UNIDAD], capture_output=True, text=True, timeout=10)
        return hecho.returncode == 0, hecho.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return False, ""


def encender_estudio():
    # Si apenas se está apagando («deactivating»), no cuenta: se vuelve a encender.
    if modo_estudio("is-active")[1] in ("active", "activating", "reloading"):
        return True                      # ya lo tenías: al salir se queda como estaba
    de = modo.actual()
    marca_estudio().write_text(de if de in modo.DEL_SERVICIO else "")
    return modo_estudio("--no-block", "start")[0]


def apagar_estudio():
    try:
        de = marca_estudio().read_text().strip()
    except OSError:
        return
    marca_estudio().unlink(missing_ok=True)
    if de in modo.DEL_SERVICIO and modo_estudio("is-active")[1] == "active":
        modo.ruta_pedido().write_text(de)                    # la perilla vuelve a donde la dejaste; al arrancar apaga el Estudio
        modo.sistema("--no-block", "start", modo.UNIDAD)
    else:
        modo_estudio("--no-block", "stop")


class Estancia(prestado.Prestamos):
    """El tiempo que pasas en una cara, y lo que tiene prestado."""

    QUIEN = "andromeda-cubo"

    def __init__(self, cara, pide, al_cambiar):
        self.cara, self.pide, self.al_cambiar = cara, pide, al_cambiar
        self.MODO = (cubo.nombre(cara),) * 2
        self.preparar("internet", "estudio")
        self.guardia = self.microfono = None
        self.sesion, self.sistema = propia(dbus.SessionBus), None
        self.terminada = False
        perfil = PERFILES.get(pide["energia"])
        if perfil:
            self.PERFIL = perfil

    def empezar(self):
        if self.pide.get("estudio"):
            self.puesto["estudio"] = encender_estudio()
        if not self.pide["avisos"]:
            self.cuidar(self.sesion, prestado.AVISOS, self.pedir_avisos)
        self.cerrar()
        try:
            self.sistema = propia(dbus.SystemBus)
        except dbus.DBusException:
            return
        if self.pide["energia"] in PERFILES:
            self.cuidar(self.sistema, prestado.ENERGIA, self.pedir_energia)
            self.sistema.add_signal_receiver(self.soltaron_energia, "ProfileReleased", prestado.ENERGIA)

    # ── Lo que solo el sistema puede cerrar, y el micrófono ──────────────────
    def cerrar(self):
        """Echa los cerrojos de esta cara, menos los que dejaste abiertos. Lo que no se deje cerrar, se dice."""
        abiertos = self.pide.get("abiertos", ())
        suyos = ["internet"] * (self.pide["internet"] == "no")
        if self.cara == "fantasma":
            suyos += ["camara", "usb"]
            self.microfono = self.microfono or cerrojos.Microfono(self.cambio_el_microfono)
            self.microfono.poner("microfono" not in abiertos)
            self.puesto["microfono"] = self.microfono.esta_cerrado()
        if not suyos:
            return
        self.guardia = self.guardia or cerrojos.Guardia()
        self.esperando.update(suyos)

        def listo(dice):
            hechos = dice.get("cerrado") or {}
            self.puesto.update({c: hechos.get(c) is True for c in suyos})
            if not self.esperando.intersection(suyos) and not self.terminada:
                self.al_cambiar()        # nadie lo esperaba: quien lo cerraba se cayó y se le volvió a pedir
            self.esperando.difference_update(suyos)
        self.guardia.pedir(" ".join(["cerrar", *(c for c in suyos if c not in abiertos)]), listo)

    def cambio_el_microfono(self):
        self.puesto["microfono"] = self.microfono.esta_cerrado()
        self.al_cambiar()

    def _pedir(self, clave, bus, *resto, **mas):
        if not self.terminada:
            super()._pedir(clave, bus, *resto, **mas)

    def terminar(self):
        """Devuelve todo: al colgar, cada quien recupera lo suyo."""
        self.terminada = True
        apagar_estudio()
        if self.guardia:
            self.guardia.terminar()      # al colgar, el sistema abre lo que cerró
        if self.microfono:
            self.microfono.poner(False)
        for conexion in (self.sesion, self.sistema):
            if conexion:
                conexion.close()


class Servicio(dbus.service.Object):
    def __init__(self):
        self.sesion = dbus.SessionBus()
        self.estancia = None
        self.base = "escritorio"         # el escritorio que hay debajo: el de siempre, o una cara propia
        self.mudanza, self.sigue = None, None       # la que va en camino, y a dónde hay que ir después
        self.memoria, self.ojo = None, None         # lo que va habiendo abierto en ella, y quien lo ve
        self.companias = {}              # las ventanas de la cara, y quién vigila a cada una
        self.mandos = mando.Mandos(self.Boton)
        self.vigia, self.vista = None, ""
        self.bucle = GLib.MainLoop()
        self.dormir = 0

    # ── Entrar y salir ───────────────────────────────────────────────────────
    def cambiar(self, cara):
        self.mandos.parar()
        if self.vigia and cara != "torre":
            self.vigia.terminar()
            self.vigia = None
        if self.estancia:
            anterior, self.estancia = self.estancia, None
            anterior.terminar()
        if cara != "escritorio" and cubo.existe(cara):
            self.estancia = Estancia(cara, cubo.ajustes(cara), self.publicar)
            self.estancia.empezar()
        self.acompanar(cara)
        self.publicar()

    # ── De un escritorio a otro ──────────────────────────────────────────────
    def ir_a(self, cara):
        """Al escritorio de siempre o a una cara propia. Lo de Plasma (Actividad, tema, ventanas) tarda: va aparte, y al llegar avisa Llegaste."""
        self.base = cara
        self.cambiar(cara)
        self.mudar(cara)
        if propias.es(cara):
            self.ojo = self.ojo or ventanas.Ventanas(self.sesion)       # uno solo por conexión
            suya = self.memoria = mudanza.Memoria(cara, self.ojo)
            GLib.timeout_add_seconds(CADA, lambda: self.apuntar(suya))

    def apuntar(self, memoria):
        """Cada minuto, por si el equipo se apaga desde aquí. Con Phantom encima no se apunta nada."""
        if memoria is not self.memoria or self.base != memoria.cara:
            return False
        if not self.mudanza and not (self.estancia and self.estancia.cara == "fantasma"):
            memoria.apuntar()
        return True

    def mudar(self, cara):
        if self.mudanza:
            self.sigue = cara            # una a la vez; si apenas está abriendo ventanas, se le interrumpe
            if self.mudanza["llego"]:
                self.mudanza["programa"].send_signal(signal.SIGTERM)
            return
        if cara == "escritorio" and not mudanza.base():
            GLib.idle_add(lambda: self.Llegaste(cara) and False)       # no hay nada que mover
            return
        try:
            programa = subprocess.Popen([sys.executable, sys.argv[0], "mudar", cara], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)
        except OSError as error:
            print(f"mudar: {error}", file=sys.stderr, flush=True)
            self.Llegaste(cara)
            return
        esta = self.mudanza = {"cara": cara, "programa": programa, "llego": False}

        def dice(tubo, condicion):
            if condicion & GLib.IO_IN and tubo.readline().strip() == "lista":
                esta["llego"] = True
                self.Llegaste(cara)
                self.despierto()
                return True
            return not condicion & (GLib.IO_HUP | GLib.IO_ERR)
        GLib.io_add_watch(programa.stdout, GLib.PRIORITY_DEFAULT, GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, dice)
        GLib.child_watch_add(GLib.PRIORITY_DEFAULT, programa.pid, lambda *_: self.termino_mudanza())

    def termino_mudanza(self):
        esta, self.mudanza = self.mudanza, None
        if not esta["llego"]:
            self.Llegaste(esta["cara"])     # no se pudo del todo, pero nadie se queda esperando
        if self.sigue is not None:
            a, self.sigue = self.sigue, None
            if a != esta["cara"]:
                self.mudar(a)
            else:
                self.Llegaste(a)
        self.despierto()

    def acompanar(self, cara):
        """El ritmo del Estudio te sigue a las otras caras. A la consola no se le despierta para esto."""
        if self.sesion.name_has_owner(consola.NOMBRE_BUS):
            donde = cara if cara == "consola" or cubo.ajustes("consola")["sigue"] else ""
            self.sesion.call_async(consola.NOMBRE_BUS, consola.OBJETO, consola.NOMBRE_BUS, "Cerca", "s", (donde,), lambda *_: None, lambda error: print(f"consola: {error}", file=sys.stderr, flush=True))

    def estado(self):
        e = self.estancia
        if not e:
            return {"cara": "escritorio", "puesto": {}}
        return {"cara": e.cara, "puesto": dict(e.puesto), "esperando": sorted(e.esperando), "ajustes": cubo.ajustes(e.cara)}

    def publicar(self):
        """Deja el estado en la sesión y lo cuenta a quien esté oyendo. Al rato, otra vez: lo prestado tarda en contestar."""
        def decir():
            datos = self.estado()
            if datos["cara"] == "escritorio":
                cubo.ruta_estado().unlink(missing_ok=True)
            else:
                comun.escribir_json(cubo.ruta_estado(), datos)
            self.Cambio(json.dumps(datos, ensure_ascii=False))
            return bool(datos.get("esperando"))
        if decir():
            GLib.timeout_add(300, decir)
        self.despierto()

    def despierto(self):
        """Sin caras abiertas y sin preguntas, se va solo."""
        if self.dormir:
            GLib.source_remove(self.dormir)
        self.dormir = GLib.timeout_add_seconds(PACIENCIA, lambda: self.bucle.quit() if not (self.estancia or self.mudanza) else True)

    @dbus.service.method(cubo.NOMBRE_BUS, in_signature="s", out_signature="s", sender_keyword="quien")
    def Entrar(self, cara, quien=None):
        """La llama la ventana de la cara. Si después se va sin avisar, la estancia termina."""
        cara = str(cara)
        if cara not in cubo.VENTANAS:
            raise dbus.DBusException(f"no conozco la cara «{cara}»", name=f"{cubo.NOMBRE_BUS}.Desconocida")
        if not self.estancia or self.estancia.cara != cara:
            self.cambiar(cara)
        if quien not in self.companias:
            def cambio(dueno):
                if not dueno and quien in self.companias:
                    self.olvidar(quien)
                    if not any(c == cara for _, c in self.companias.values()) and self.estancia and self.estancia.cara == cara:
                        self.cambiar(self.base)
            self.companias[quien] = (self.sesion.watch_name_owner(quien, cambio), cara)
        else:
            self.companias[quien] = (self.companias[quien][0], cara)
        return json.dumps(self.estado(), ensure_ascii=False)

    def olvidar(self, quien):
        vigia, _ = self.companias.pop(quien)
        vigia.cancel()

    @dbus.service.method(cubo.NOMBRE_BUS, in_signature="", out_signature="s")
    def Salir(self):
        """De una cara con ventana, al escritorio que haya debajo; de una propia, al de siempre."""
        if self.estancia and self.estancia.cara == self.base:
            self.ir_a("escritorio")
        else:
            self.cambiar(self.base)
        return json.dumps(self.estado(), ensure_ascii=False)

    @dbus.service.method(cubo.NOMBRE_BUS, in_signature="", out_signature="s")
    def Estado(self):
        self.despierto()
        return json.dumps(self.estado(), ensure_ascii=False)

    @dbus.service.method(cubo.NOMBRE_BUS, in_signature="ss", out_signature="s")
    def Ajustar(self, cara, cambios):
        """Guarda ajustes de una cara. Si estás en ella y cambia lo que pide prestado, se aplica al momento."""
        cara = str(cara)
        antes = cubo.ajustes(cara)
        try:
            pedido = json.loads(str(cambios))
        except ValueError:
            pedido = {}
        ahora = cubo.guardar(cara, pedido if isinstance(pedido, dict) else {})
        if self.estancia and self.estancia.cara == cara and antes.get("abiertos") != ahora.get("abiertos"):
            self.estancia.pide = ahora
            self.estancia.cerrar()
        if self.estancia and self.estancia.cara == cara and any(antes.get(c) != ahora.get(c) for c in cubo.CONDICIONES):
            self.cambiar(cara)
        elif self.estancia and self.estancia.cara == cara and antes != ahora:
            self.publicar()              # también si se cambió desde la terminal, la ventana se entera
        self.despierto()
        return json.dumps(ahora, ensure_ascii=False)

    @dbus.service.signal(cubo.NOMBRE_BUS, signature="s")
    def Cambio(self, estado):
        pass

    # ── El Cubo que gira ─────────────────────────────────────────────────────
    def _como_van(self, **mas):
        self.despierto()
        principal = mudanza.base().get("actividad", "") if self.base != "escritorio" else ""
        return json.dumps({**cubos.mirar(self.estancia.cara if self.estancia else self.base, principal), "base": self.base, **mas}, ensure_ascii=False)

    @dbus.service.method(CUBOS, in_signature="", out_signature="s")
    def Cubos(self):
        """Todo lo que hace falta para dibujarlo: las caras en su lugar, con su marco, su luz y su retrato."""
        return self._como_van()

    @dbus.service.method(CUBOS, in_signature="ss", out_signature="s")
    def Vestir(self, cara, cambios):
        """El nombre, la luz o el marco de una cara; de una propia, también su tema y su fondo. Lo que cambia al entrar, con Ajustar."""
        cara = str(cara)
        try:
            pedido = json.loads(str(cambios))
        except ValueError:
            pedido = {}
        cubos.vestir(cara, pedido)
        if cara == self.base != "escritorio" and isinstance(pedido, dict) and {"tema", "fondo", "nombre"} & set(pedido):
            self.mudar(cara)             # estás en ella: se ve al momento
        return self._como_van()

    @dbus.service.method(CUBOS, in_signature="sii", out_signature="s")
    def CambiarLugar(self, cual, uno, otro):
        cubos.cambiar_lugar(str(cual), int(uno), int(otro))
        return self._como_van()

    @dbus.service.method(CUBOS, in_signature="b", out_signature="s")
    def Notas(self, si):
        cubos.notas(bool(si))
        return self._como_van()

    # La repisa: hasta seis cubos. En los que se agregan, cada cara es un escritorio de la persona.
    @dbus.service.method(CUBOS, in_signature="s", out_signature="s")
    def Agregar(self, nombre):
        return self._como_van(nuevo=cubos.agregar(str(nombre)))

    @dbus.service.method(CUBOS, in_signature="ss", out_signature="s")
    def Bautizar(self, cual, nombre):
        cubos.bautizar(str(cual), str(nombre))
        return self._como_van()

    @dbus.service.method(CUBOS, in_signature="s", out_signature="s")
    def Quitar(self, cual):
        """Un cubo, con todo y sus escritorios. El primero no se puede quitar."""
        suyo = next((c for c in cubos.leer()["cubos"][1:] if c["id"] == str(cual)), None)
        if suyo and self.base in suyo["caras"]:
            self.ir_a("escritorio")
        self._quitar_actividades(cubos.quitar(str(cual)))
        return self._como_van()

    @dbus.service.method(CUBOS, in_signature="sis", out_signature="s")
    def Estrenar(self, cual, lugar, como):
        """Un escritorio nuevo en una cara vacía. En «nueva» va cuál es."""
        try:
            pedido = json.loads(str(como) or "{}")
        except ValueError:
            pedido = {}
        return self._como_van(nueva=cubos.estrenar(str(cual), int(lugar), **(pedido if isinstance(pedido, dict) else {})))

    @dbus.service.method(CUBOS, in_signature="s", out_signature="s")
    def Vaciar(self, cara):
        if str(cara) == self.base != "escritorio":
            self.ir_a("escritorio")
        self._quitar_actividades(cubos.vaciar(str(cara)))
        return self._como_van()

    def _quitar_actividades(self, cuales):
        if cuales:                       # espera su turno: si apenas vas de salida, primero sales
            GLib.timeout_add(400, lambda: self._abrir([sys.executable, sys.argv[0], "mudar", "--quitar", *cuales]) and False)

    @dbus.service.method(CUBOS, in_signature="s", out_signature="")
    def Sigue(self, actividad):
        """La persona se cambió de Actividad por su cuenta (con Meta + Tab, por ejemplo): la cara va con ella. Siempre acaba en Llegaste."""
        self.despierto()
        cara = propias.por_actividad(str(actividad)) or "escritorio"
        if self.mudanza:
            return                       # vamos para allá: avisa al llegar
        if cara != self.base:
            self.ir_a(cara)
        else:
            self.Llegaste(cara)

    @dbus.service.signal(CUBOS, signature="s")
    def Llegaste(self, cara):
        """Ese escritorio ya se puede ver: está su fondo, su tema y su Actividad."""
        return True

    @dbus.service.method(CUBOS, in_signature="s", out_signature="b")
    def Abrir(self, cara):
        """Abre la ventana de una cara (la que estuviera se cierra sola). A un escritorio, el de siempre o uno propio, te lleva, y al llegar avisa Llegaste."""
        self.despierto()
        cara = str(cara)
        if cara not in cubo.VENTANAS:
            cara = cara if cubo.existe(cara) else "escritorio"
            if cara == self.base and not self.mudanza:
                if self.estancia and self.estancia.cara != cara:
                    self.cambiar(cara)   # solo se quita la ventana de encima
                GLib.idle_add(lambda: self.Llegaste(cara) and False)
            else:
                self.ir_a(cara)
            return True
        # En su propia unidad: si este servicio se reinicia, la ventana sigue.
        return os.access(cubos.VENTANA, os.X_OK) and self._abrir(["systemd-run", "--user", "--quiet", "--collect", "--slice=app.slice", cubos.VENTANA, cara])

    @dbus.service.method(CUBOS, in_signature="s", out_signature="s", async_callbacks=("listo", "fallo"))
    def Girar(self, cara, listo, fallo):
        """Abre el Cubo encima de todo y le dice a la cara dónde dejar su retrato. Si no se abrió, {"gira": false}: la cara sale sola al escritorio y nadie se queda adentro."""
        self.despierto()

        def no(*_):
            listo(json.dumps({"gira": False, "retrato": ""}))

        def se_abrio(faltan):
            """KWin contesta que sí aunque no enseñe nada (con otro efecto encima, por ejemplo): se ve si de verdad está."""
            def activos(cuales):
                if cubos.EFECTO in cuales:
                    listo(json.dumps({"gira": True, "retrato": cubos.donde_retratar(str(cara))}))
                elif faltan:
                    GLib.timeout_add(ENTRE_MIRADAS, lambda: se_abrio(faltan - 1) and False)
                else:
                    no()
            self.sesion.call_async("org.kde.KWin", "/Effects", "org.freedesktop.DBus.Properties", "Get", "ss", ("org.kde.kwin.Effects", "activeEffects"), activos, no, timeout=3)

        def esta(cargado):
            if not cargado:
                return no()
            self.sesion.call_async("org.kde.kglobalaccel", "/component/kwin", "org.kde.kglobalaccel.Component", "invokeShortcut", "s", (cubos.ATAJO,),
                                   lambda *_: se_abrio(MIRADAS), no, timeout=3)
        self.sesion.call_async("org.kde.KWin", "/Effects", "org.kde.kwin.Effects", "isEffectLoaded", "s", (cubos.EFECTO,), esta, no, timeout=3)

    # ── Las hojas de Papel ───────────────────────────────────────────────────
    def _hojas(self, hacer, *argumentos):
        self.despierto()
        try:
            return json.dumps(hacer(*argumentos), ensure_ascii=False)
        except OSError as error:
            return json.dumps({"error": error.strerror or str(error)}, ensure_ascii=False)

    @dbus.service.method(PAPEL, in_signature="", out_signature="s")
    def Hojas(self):
        return self._hojas(hojas.lista)

    @dbus.service.method(PAPEL, in_signature="s", out_signature="s")
    def Leer(self, nombre):
        return self._hojas(hojas.leer, str(nombre))

    @dbus.service.method(PAPEL, in_signature="ssd", out_signature="s")
    def Guardar(self, nombre, texto, cuando):
        return self._hojas(hojas.guardar, str(nombre), str(texto), float(cuando))

    @dbus.service.method(PAPEL, in_signature="ss", out_signature="s")
    def Renombrar(self, antes, despues):
        return self._hojas(hojas.renombrar, str(antes), str(despues))

    @dbus.service.method(PAPEL, in_signature="s", out_signature="s")
    def Tirar(self, nombre):
        return self._hojas(hojas.tirar, str(nombre))

    @dbus.service.method(PAPEL, in_signature="s", out_signature="s")
    def ALetras(self, nombre):
        return self._hojas(hojas.a_letras, str(nombre))

    # ── El camino de Phantom ─────────────────────────────────────────────────
    def _camino(self, orden, listo):
        self.despierto()
        guardia = self.estancia and self.estancia.guardia
        if guardia and cerrojos.phantom_activo():
            guardia.pedir(orden, lambda dice: listo(json.dumps(cerrojos.contar(dice), ensure_ascii=False)))
        else:
            listo(json.dumps(cerrojos.contar({})))

    @dbus.service.method(FANTASMA, in_signature="", out_signature="s", async_callbacks=("listo", "fallo"))
    def Camino(self, listo, fallo):
        """Por qué países va tu conexión, si el Modo Phantom está activo."""
        self._camino("camino", listo)

    @dbus.service.method(FANTASMA, in_signature="", out_signature="s", async_callbacks=("listo", "fallo"))
    def OtroCamino(self, listo, fallo):
        self._camino("otro", listo)

    @dbus.service.method(FANTASMA, in_signature="b", out_signature="")
    def Tor(self, si):
        """El Modo Phantom, el de todo el sistema. Pide la contraseña en su propia ventana, y no se apaga al salir de aquí."""
        self._abrir(["andromeda-phantom", "on" if si else "off"])

    @dbus.service.method(FANTASMA, in_signature="", out_signature="")
    def Navegador(self):
        self._abrir(["kstart", "--application", "andromeda-phantom-browser"])

    @dbus.service.method(FANTASMA, in_signature="", out_signature="")
    def CerrarNavegador(self):
        """La salida rápida. Plasma abre cada app en su propia unidad: al detenerla se va con todo lo suyo."""
        self._abrir(["systemctl", "--user", "--no-block", "stop", r"app-andromeda\x2dphantom\x2dbrowser@*.service"])

    @staticmethod
    def _abrir(orden):
        try:
            subprocess.Popen(orden, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except OSError as error:
            print(f"{orden[0]}: {error}", file=sys.stderr, flush=True)
            return False

    # ── La torre de Cabinas ──────────────────────────────────────────────────
    def _aparte(self, hacer, listo):
        """Lo que puede tardar (abrir una cabina, comparar carpetas), sin detener lo demás."""
        self.despierto()

        def correr():
            datos = json.dumps(hacer(), ensure_ascii=False)
            GLib.idle_add(lambda: listo(datos) and False)
        threading.Thread(target=correr, daemon=True).start()

    @dbus.service.method(TORRE, in_signature="", out_signature="s", async_callbacks=("listo", "fallo"))
    def Mirar(self, listo, fallo):
        """Las cabinas y las tiras. Mientras sigas en la torre, cada cambio llega después con la señal Vista."""
        if not self.vigia and self.estancia and self.estancia.cara == "torre":
            self.vigia = torre.Vigia(self.sesion, self.ver)
        self._aparte(torre.mirar, listo)

    @dbus.service.method(TORRE, in_signature="ss", out_signature="s", async_callbacks=("listo", "fallo"))
    def Hacer(self, orden, datos, listo, fallo):
        """Una orden de torre.py, con sus datos en JSON."""
        self._aparte(lambda: torre.hacer(str(orden), json.loads(str(datos))), listo)

    def ver(self):
        def contar(vista):
            if vista != self.vista and self.vigia:
                self.vista = vista
                self.Vista(vista)
        self._aparte(torre.mirar, contar)

    @dbus.service.signal(TORRE, signature="s")
    def Vista(self, datos):
        pass

    # ── La pared de Juegos ───────────────────────────────────────────────────
    @dbus.service.method(JUEGOS, in_signature="", out_signature="s", async_callbacks=("listo", "fallo"))
    def Lista(self, listo, fallo):
        """Los juegos que hay. Con cientos en un disco lento tarda: se buscan aparte."""
        self.despierto()
        ajustes = cubo.ajustes("juegos")

        def buscar():
            try:
                datos = juegos.lista(ajustes)
            except OSError as error:
                datos = {"error": str(error)}
            GLib.idle_add(lambda: listo(json.dumps(datos, ensure_ascii=False)) and False)
        threading.Thread(target=buscar, daemon=True).start()

    @dbus.service.method(JUEGOS, in_signature="s", out_signature="b")
    def Lanzar(self, ident):
        """Abre uno de los de la lista, y solo de esos."""
        orden = juegos.orden_para(str(ident))
        if not orden or not self._abrir(orden):
            return False
        cubo.guardar("juegos", {"jugados": {**cubo.ajustes("juegos")["jugados"], str(ident): int(time.time())}})
        return True

    @dbus.service.method(JUEGOS, in_signature="b", out_signature="")
    def Mando(self, si):
        """Leer los controles de juego, o dejarlos en paz: solo mientras la pared está al frente."""
        if si and self.estancia and self.estancia.cara == "juegos":
            self.mandos.empezar()
        else:
            self.mandos.parar()

    @dbus.service.signal(JUEGOS, signature="sb")
    def Boton(self, nombre, apretado):
        pass

    # ── Vida ─────────────────────────────────────────────────────────────────
    def servir(self):
        for senal in (signal.SIGTERM, signal.SIGINT):
            GLib.unix_signal_add(GLib.PRIORITY_HIGH, senal, self.bucle.quit)
        nombre = dbus.service.BusName(cubo.NOMBRE_BUS, self.sesion, do_not_queue=True)
        dbus.service.Object.__init__(self, nombre, cubo.OBJETO)
        self.despierto()
        try:
            self.bucle.run()
        finally:
            if self.estancia:
                self.estancia.terminar()
            cubo.ruta_estado().unlink(missing_ok=True)


def soltar(paciencia=2):
    """Lo corre systemd al terminar el servicio, también si se cerró de golpe. Y al iniciar sesión, si quedó
    algún micrófono callado porque el equipo se apagó estando en Phantom."""
    cerrojos.devolver_voz(paciencia)
    apagar_estudio()
    cubo.ruta_estado().unlink(missing_ok=True)
    mudanza.regresar()


def servir():
    DBusGMainLoop(set_as_default=True)
    Servicio().servir()
