"""El servicio de Constelaciones: abre las ventanas de una canción, las acomoda y las cierra al dejarla.

Corre solo mientras hay una abierta (andromeda-constelacion.service). Al abrir enciende sus
estrellas una por una: pide cada app con su archivo, espera a que aparezca su ventana y la pone en
su lugar; después vuelve a conectar los cables. Mientras trabajas apunta cada minuto cómo va todo,
por si se va la luz. Al dejarla guarda la nota y les pide a las ventanas que se cierren: si alguna
tiene algo sin guardar, pregunta como siempre.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import signal
import subprocess
import time

import dbus
import dbus.service
from gi.repository import GLib

from . import afinado, comun, constelaciones, estudio
from .constelaciones import Fallo, ruta_estado
from .suena_servicio import correr, leer_grafo
from .ventanas import SinVentanas, Ventanas

ENTRE_UNA_Y_OTRA = 260                   # ms: se encienden de a una, no todas de golpe
ESPERA = 45                              # segundos para que aparezca la ventana de una app
TELON = 14                               # segundos, a lo más, que el atlas tapa a las que van llegando
REPASOS = (700, 2000)                    # milisegundos después de que llegó la última ventana
CADA = 60                                # segundos entre apunte y apunte
PACIENCIA = 180                          # segundos para que cierren las que preguntan algo
SOLTARSE = 8                             # segundos sin nada abierto, y el servicio se va


def lanzar(orden):
    try:
        subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        return False


def pantalla_bloqueada(bus):
    try:
        return bool(dbus.Interface(bus.get_object("org.freedesktop.ScreenSaver", "/ScreenSaver", introspect=False), "org.freedesktop.ScreenSaver").GetActive(timeout=2))
    except dbus.DBusException:
        return False


class Servicio(dbus.service.Object):
    def __init__(self, bucle):
        self.bucle, self.ojo, self.menu = bucle, Ventanas(), constelaciones.Menu()
        self.c, self.momento, self.desde = None, "", 0.0
        self.como, self.vivas = [], {}           # de cada estrella: cómo va, y su ventana de hoy
        self.quedan, self.antes, self.atlas = [], {}, ""
        self.cables = {"puestos": 0, "total": 0, "sueltos": []}
        self.fila, self.trabajando = [], False
        self.relojes = []
        nombre = dbus.service.BusName(constelaciones.NOMBRE_BUS, self.ojo.bus, do_not_queue=True)
        super().__init__(nombre, constelaciones.OBJETO)
        GLib.timeout_add_seconds(SOLTARSE, self.nadie)

    # ── Una cosa a la vez ──
    def despues(self, que, *con):
        """Lo pone en la fila. Hablar con KWin deja correr otros avisos: así ninguno se mete a media orden."""
        self.fila.append((que, con))
        if not self.trabajando:
            self.trabajando = True
            GLib.idle_add(self._una)

    def _una(self):
        if not self.fila:
            self.trabajando = False
            return False
        que, con = self.fila.pop(0)
        try:
            que(*con)
        except (SinVentanas, Fallo, OSError, dbus.DBusException) as error:
            print(f"{getattr(que, '__name__', que)}: {error}", flush=True)
        return True

    def cada(self, milisegundos, que):
        self.relojes.append(GLib.timeout_add(milisegundos, lambda: self.despues(que) or True))
        return self.relojes[-1]

    def parar(self, reloj=None):
        for r in [reloj] if reloj else self.relojes[:]:
            if r in self.relojes:
                self.relojes.remove(r)
                GLib.source_remove(r)

    def nadie(self):
        if self.c is None:
            self.bucle.quit()
        return False

    def publicar(self):
        if self.c is None:
            ruta_estado().unlink(missing_ok=True)
            return
        comun.escribir_json(ruta_estado(), {
            "nombre": self.c["nombre"], "titulo": self.c["titulo"], "momento": self.momento, "desde": self.desde, "nota": self.c["nota"], "nota_de": self.c["nota_de"],
            "estrellas": [{"nombre": e["nombre"], "icono": e.get("icono", ""), "archivo": e.get("archivo", ""), "como": como} for e, como in zip(self.c["estrellas"], self.como)],
            "cables": self.cables, "quedan": self.quedan})

    # ── Abrir ──
    def abrir(self, nombre):
        c = constelaciones.leer(nombre)
        if self.c is not None:                   # puede que todavía se esté cerrando
            if self.c["nombre"] == nombre and self.momento != "cerrando":
                return
            if self.momento == "cerrando":       # cambió de opinión, o ya quiere seguir con otra: lo que siga abierto se queda
                self.parar()
                self.c = None
        if self.c is not None:
            raise Fallo(f"Primero deja «{self.c['titulo']}» para mañana.", f"First leave “{self.c['titulo']}” for tomorrow.", "abierta")
        self.empezar(c, "abriendo")
        self.como = ["esperando"] * len(c["estrellas"])
        self.publicar()
        self.despues(self.encender)

    def empezar(self, c, momento):
        self.c, self.momento, self.desde, self.vivas, self.quedan = c, momento, time.time(), {}, []
        self.antes = {"afinado": afinado.estado(), "estudio": bool(estudio.estado().get("activo"))}
        self.cables = {"puestos": 0, "total": len(c["cables"]), "sueltos": []}
        self.vistos, self.vueltas = {}, 0
        c["abierta"] = True
        constelaciones.trabajar(c, 0)
        constelaciones.guardar(c)

    def encender(self):
        """Las que ya estaban abiertas solo se acomodan; las demás se van pidiendo."""
        hay = self.ojo.lista()
        # Si la abriste desde el atlas, se queda enfrente mientras sus estrellas se encienden: es el telón.
        self.atlas = next((v["id"] for v in hay if v["programa"] == "andromeda-constelaciones"), "")
        if self.atlas:
            self.ojo.encima(self.atlas)
            GLib.timeout_add_seconds(TELON, lambda: self.despues(self.subir_telon) or False)
        for i, v in constelaciones.emparejar(self.c["estrellas"], hay, self.menu, estricto=True).items():
            self.puesta(i, v)
        self.ojo.vigilar(lambda v: self.despues(self.llego, v))
        self.pedir = self.cada(ENTRE_UNA_Y_OTRA, self.otra)
        self.vence = time.time() + ESPERA
        self.espera = self.cada(1000, self.revisar_espera)
        if self.c["estudio"] and not self.antes["estudio"]:
            lanzar(["andromeda-estudio", "on"])
        if self.c["tono"]:
            lanzar(["andromeda-afinado", self.c["tono"]])
        if self.c["cables"]:
            self.cablear = self.cada(1000, self.conectar)

    def subir_telon(self):
        if self.atlas:
            atlas, self.atlas = self.atlas, ""
            self.ojo.encima(atlas, False)

    def otra(self):
        if self.momento != "abriendo":
            return
        i = next((i for i, como in enumerate(self.como) if como == "esperando"), None)
        if i is None:
            self.parar(self.pedir)
            return
        orden = constelaciones.orden_para(self.c["estrellas"][i], self.menu)
        self.como[i] = "abriendo" if orden and lanzar(orden) else "falta"
        self.vence = time.time() + ESPERA
        self.publicar()

    def llego(self, v):
        """Apareció una ventana, o cambió su título: ¿es alguna de las que faltan?"""
        if self.momento != "abriendo" or any(x["id"] == v["id"] for x in self.vivas.values()):
            return
        if not self.reconocer([v], estricto=True) and self.reconocer([v], estricto=False, solo_ver=True):
            # Es la misma app, pero todavía no dice qué archivo abrió: se le da un momento.
            GLib.timeout_add(2200, lambda: self.despues(self.conformarse, v["id"]) or False)

    def reconocer(self, ventanas, estricto, solo_ver=False):
        faltan = [i for i, como in enumerate(self.como) if como in ("esperando", "abriendo")]
        parejas = constelaciones.emparejar([self.c["estrellas"][i] for i in faltan], ventanas, self.menu, estricto)
        for k, v in parejas.items() if not solo_ver else ():
            self.puesta(faltan[k], v)
        return bool(parejas)

    def conformarse(self, ident):
        if self.momento == "abriendo" and all(x["id"] != ident for x in self.vivas.values()):
            self.reconocer([v for v in self.ojo.lista() if v["id"] == ident], estricto=False)

    def puesta(self, i, v):
        self.vivas[i], self.como[i] = v, "puesta"
        self.ojo.acomodar([constelaciones.lugar(self.c["estrellas"][i], v)])
        self.publicar()

    def revisar_espera(self):
        if self.momento != "abriendo":
            return
        if any(como in ("esperando", "abriendo") for como in self.como):
            if time.time() < self.vence:
                return
            self.como = ["puesta" if como == "puesta" else "falta" for como in self.como]
        self.parar(self.espera)
        self.parar(self.pedir)
        self.ojo.soltar()
        # Otra vez, ahora que ya terminaron de abrir: hay apps que se acomodan solas después de aparecer.
        en_orden = sorted(self.vivas, key=lambda i: self.c["estrellas"][i].get("arriba", 0))
        self.ojo.acomodar([constelaciones.lugar(self.c["estrellas"][i], self.vivas[i]) for i in en_orden])
        self.momento = "lista"
        self.publicar()
        for cuando in REPASOS:
            GLib.timeout_add(cuando, lambda: self.despues(self.repasar) or False)
        # Un momento para verla completa, y se abre el telón.
        al_frente = [self.vivas[i]["id"] for i in en_orden if not self.c["estrellas"][i].get("min")]
        GLib.timeout_add(1500 if self.atlas else 10, lambda: self.despues(self.a_trabajar, al_frente) or False)

    def repasar(self):
        """En un equipo lento hay ventanas que se mueven solas cuando ya las habíamos puesto: a esas se les repite."""
        if self.c is None or self.momento != "lista":
            return
        hay = {v["id"]: v for v in self.ojo.lista()}
        suyas = [(self.c["estrellas"][i], hay[v["id"]]) for i, v in self.vivas.items() if v["id"] in hay]
        self.ojo.acomodar([constelaciones.lugar(e, v) for e, v in suyas if not (e.get("max") or e.get("entera") or e.get("min")) and v["geo"] != e["geo"]])

    def a_trabajar(self, al_frente):
        self.subir_telon()
        if self.momento == "lista":
            self.ojo.subir(al_frente)
            self.lista_para_trabajar()

    def lista_para_trabajar(self):
        self.momento = "lista"
        self.publicar()
        self.apuntando = self.cada(CADA * 1000, self.apuntar)

    def conectar(self):
        """Los cables se ponen conforme van apareciendo sus dos conectores."""
        if self.momento not in ("abriendo", "lista"):
            return
        self.vueltas += 1
        grafo = leer_grafo()
        poner, quitar, sueltos = constelaciones.por_conectar(grafo, self.c["cables"])
        for a, b in poner:
            correr("pw-link", str(a), str(b))
        for a, b in quitar:                      # a los de sobra se les da un momento: a veces los quita la misma app
            self.vistos.setdefault((a, b), time.time())
            if time.time() - self.vistos[(a, b)] > 2:
                correr("pw-link", "-d", str(a), str(b))
        total = len(self.c["cables"])
        self.cables = {"puestos": total - len(sueltos) - len(poner), "total": total, "sueltos": sueltos if self.momento == "lista" else []}
        if (not poner and not quitar and not sueltos and self.momento == "lista") or self.vueltas > ESPERA + 15:
            self.parar(self.cablear)
        self.publicar()

    # ── Dibujarla con lo que ya está abierto ──
    def adoptar(self, nombre, cuales):
        c = constelaciones.leer(nombre)
        if self.c is not None and self.c["nombre"] != nombre:
            raise Fallo(f"Primero deja «{self.c['titulo']}» para mañana.", f"First leave “{self.c['titulo']}” for tomorrow.", "abierta")
        self.empezar(c, "lista")
        self.fotografiar(cuales)
        constelaciones.guardar(self.c)
        self.lista_para_trabajar()

    # ── Apuntar cómo va ──
    def presentes(self, cuales=None):
        """Las ventanas de esta canción que hay ahora: las que dijo la persona o, si no dijo, las suyas."""
        todas = constelaciones.estrellas(self.ojo.lista(), self.menu, self.c["carpeta"], self.c["estrellas"])
        suyas = {v["id"] for v in self.vivas.values()}
        return [e for e in todas if (e["id"] in cuales if cuales is not None else e["suya"] or e["id"] in suyas)]

    def fotografiar(self, cuales=None):
        """Las estrellas, los cables, la tonalidad y el modo, como están en este momento."""
        hay = self.presentes(cuales)
        self.c["estrellas"] = [constelaciones.limpia(e) for e in hay]
        self.vivas = {i: {"id": e["id"], "pid": e["pid"]} for i, e in enumerate(hay)}
        self.como = ["puesta"] * len(hay)
        grafo = leer_grafo()
        if grafo.vivo:
            self.c["cables"] = constelaciones.cables(grafo, {e["pid"] for e in hay})
            self.cables = {"puestos": len(self.c["cables"]), "total": len(self.c["cables"]), "sueltos": []}
        tono = afinado.tono_actual()
        self.c["tono"] = tono.clave if tono else ""
        self.c["estudio"] = bool(estudio.estado().get("activo"))
        return hay

    def apuntar(self):
        """Cada minuto. Si de pronto desapareció más de la mitad (se está apagando el equipo), se espera a verlo dos veces."""
        if self.momento != "lista":
            return
        if not pantalla_bloqueada(self.ojo.bus):
            constelaciones.trabajar(self.c, CADA)
        hay = self.presentes()
        if len(hay) * 2 < len(self.vivas) and not getattr(self, "sospecha", False):
            self.sospecha = True
        else:
            self.sospecha = False
            if hay:
                self.fotografiar()
        constelaciones.guardar(self.c)
        self.publicar()

    def guardar(self, cuales):
        if self.c is None:
            raise Fallo("No hay ninguna constelación abierta.", "There is no open constellation.", "ninguna")
        self.fotografiar(cuales)
        constelaciones.guardar(self.c)
        self.publicar()

    def anotar(self, nota):
        if self.c is None:
            raise Fallo("No hay ninguna constelación abierta.", "There is no open constellation.", "ninguna")
        constelaciones.anotar(self.c, nota)
        constelaciones.guardar(self.c)
        self.publicar()

    # ── Dejarla para mañana ──
    def dejar(self, nota, cuales):
        if self.c is None:
            raise Fallo("No hay ninguna constelación abierta.", "There is no open constellation.", "ninguna")
        self.subir_telon()
        self.ojo.soltar()
        self.parar()
        constelaciones.trabajar(self.c, 0)
        hay = self.fotografiar(cuales)
        constelaciones.anotar(self.c, nota)
        self.c["abierta"] = False
        constelaciones.guardar(self.c)
        self.momento = "cerrando"
        # Lo que encendió ella, se apaga con ella.
        if self.c["estudio"] and not self.antes["estudio"]:
            lanzar(["andromeda-estudio", "off"])
        if self.c["tono"]:
            antes = self.antes["afinado"]
            lanzar(["andromeda-afinado", *(["off"] if not antes else ["oido"] if antes.get("como") == "oido" else [afinado.Tono(int(antes["nota"]), bool(antes["menor"])).clave])])
        self.por_cerrar = {e["id"]: e["nombre"] for e in hay}
        self.quedan = list(self.por_cerrar.values())
        self.publicar()
        self.ojo.cerrar(self.por_cerrar)
        self.limite, self.al_frente = time.time() + PACIENCIA, time.time() + 1.6
        self.cada(350, self.ver_si_cerraron)

    def ver_si_cerraron(self):
        if self.c is None:
            return
        abiertas = {v["id"] for v in self.ojo.lista()}
        for i, v in self.vivas.items():
            if v["id"] not in abiertas:
                self.como[i] = "cerrada"
        quedan = [nombre for ident, nombre in self.por_cerrar.items() if ident in abiertas]
        if quedan != self.quedan:
            self.quedan = quedan
            self.publicar()
        if quedan and self.al_frente and time.time() > self.al_frente:
            self.al_frente = 0                   # preguntan algo: que la pregunta no se quede detrás del atlas
            self.ojo.subir([ident for ident in self.por_cerrar if ident in abiertas])
        if not quedan or time.time() > self.limite:
            self.parar()
            self.c = None
            self.publicar()
            GLib.timeout_add(200, self.bucle.quit)

    # ── Lo que se le puede pedir ──
    def _pedido(self, contestar, que, *con):
        """También va en la fila: nada se cruza con lo que ya se está haciendo."""
        def hacerlo():
            try:
                que(*con)
                contestar(json.dumps({"listo": True}))
            except Fallo as error:
                contestar(json.dumps({"error": error.clave, "mensaje": str(error)}, ensure_ascii=False))
            except SinVentanas as error:
                contestar(json.dumps({"error": "sin-ventanas", "mensaje": str(error)}, ensure_ascii=False))
        self.despues(hacerlo)

    @dbus.service.method(constelaciones.NOMBRE_BUS, in_signature="s", out_signature="s", async_callbacks=("bien", "mal"))
    def Abrir(self, nombre, bien, mal):                              # noqa: N802
        self._pedido(bien, self.abrir, str(nombre))

    @dbus.service.method(constelaciones.NOMBRE_BUS, in_signature="ss", out_signature="s", async_callbacks=("bien", "mal"))
    def Adoptar(self, nombre, cuales, bien, mal):                    # noqa: N802
        self._pedido(bien, self.adoptar, str(nombre), json.loads(cuales))

    @dbus.service.method(constelaciones.NOMBRE_BUS, in_signature="ss", out_signature="s", async_callbacks=("bien", "mal"))
    def Dejar(self, nota, cuales, bien, mal):                        # noqa: N802
        self._pedido(bien, self.dejar, str(nota), json.loads(cuales))

    @dbus.service.method(constelaciones.NOMBRE_BUS, in_signature="s", out_signature="s", async_callbacks=("bien", "mal"))
    def Anotar(self, nota, bien, mal):                               # noqa: N802
        self._pedido(bien, self.anotar, str(nota))

    @dbus.service.method(constelaciones.NOMBRE_BUS, in_signature="s", out_signature="s", async_callbacks=("bien", "mal"))
    def Guardar(self, cuales, bien, mal):                            # noqa: N802
        self._pedido(bien, self.guardar, json.loads(cuales))


def servir():
    bucle = GLib.MainLoop()
    ruta_estado().unlink(missing_ok=True)
    servicio = Servicio(bucle)
    for senal in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_HIGH, senal, bucle.quit)
    bucle.run()
    try:
        servicio.subir_telon()
        servicio.ojo.soltar()
    except SinVentanas:
        pass
    ruta_estado().unlink(missing_ok=True)
    return os.EX_OK
