"""Lo que un agente le pide a la persona a media tarea: levanta la mano, ella contesta donde quiera (el vidrio, la
torre, un aviso, la terminal) o toma el control, y la respuesta le llega. Y la libreta de lo que le estorbó.

El servicio de la cabina y la conexión del agente (MCP) son los de verdad; los avisos los recibe un Plasma de mentira."""

import io
import json
import os
import select
import shutil
import subprocess
import sys
import threading
import time
import unittest
from contextlib import redirect_stdout
from unittest import mock

from apoyo import cargar
from escritorio import espera
from test_cabinas import ConCasa
from test_taller import ConServicio

from andromeda import cabina_mcp, cabinas, comun, encargos, libreta, torre

try:
    import dbus
    from dbus.mainloop.glib import DBusGMainLoop
    from gi.repository import GLib

    from andromeda import cabina_servicio, manos
except ImportError:                      # sin python3-dbus
    dbus = None

cabina = cargar("usr/bin/andromeda-cabina")

# Apunta lo que le piden y, cuando se le dice, hace lo que haría la persona con el aviso.
AVISOS = '''
import json, os, sys, dbus, dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
DBusGMainLoop(set_as_default=True)
N = "org.freedesktop.Notifications"
class Avisos(dbus.service.Object):
    cuantos = 40
    @dbus.service.method(N, in_signature="susssasa{sv}i", out_signature="u")
    def Notify(self, app, en_lugar_de, icono, titulo, cuerpo, acciones, pistas, caduca):
        Avisos.cuantos += not en_lugar_de
        n = int(en_lugar_de) or Avisos.cuantos
        print(json.dumps({"aviso": n, "titulo": titulo, "cuerpo": cuerpo, "acciones": acciones, "caduca": caduca, "de": pistas["desktop-entry"]}), flush=True)
        return dbus.UInt32(n)
    @dbus.service.method(N, in_signature="u")
    def CloseNotification(self, n):
        print(json.dumps({"cierra": int(n)}), flush=True)
        self.NotificationClosed(n, 3)
    @dbus.service.signal(N, signature="uu")
    def NotificationClosed(self, n, por): pass
    @dbus.service.signal(N, signature="us")
    def ActionInvoked(self, n, cual): pass
    @dbus.service.signal(N, signature="us")
    def ActivationToken(self, n, permiso): pass
    @dbus.service.signal(N, signature="us")
    def NotificationReplied(self, n, texto): pass
bus = dbus.SessionBus()
suyo = Avisos(dbus.service.BusName(N, bus), "/org/freedesktop/Notifications")
def orden(*_):
    ordenes = os.read(0, 65536).decode().splitlines()
    for que, *datos in map(json.loads, ordenes): getattr(suyo, que)(*datos)
    if not ordenes: bucle.quit()
    return bool(ordenes)
bucle = GLib.MainLoop()
GLib.io_add_watch(0, GLib.IO_IN | GLib.IO_HUP, orden)
print("{}", flush=True)
bucle.run()
'''


@unittest.skipUnless(dbus, "hace falta python3-dbus")
class LaMano(unittest.TestCase):
    def setUp(self):
        self.mano = manos.Mano()

    def test_se_pregunta_y_se_contesta(self):
        n = self.mano.levantar("  ¿Qué tono\n le pongo\x07\u202e? ", ["Lam", " Mi ", "", "Lam", "Sol", "Re", "Do"])
        self.assertEqual({k: self.mano.pide[k] for k in ("numero", "pregunta", "opciones", "pantalla", "delicada")},
                         {"numero": n, "pregunta": "¿Qué tono le pongo?", "opciones": ["Lam", "Mi", "Sol", "Re"], "pantalla": False, "delicada": False})
        self.assertIsNone(self.mano.esperar(n, 0))
        self.assertFalse(self.mano.contestar(n + 1, "texto", "otra"))
        self.assertTrue(self.mano.contestar(n, "texto", " Lam \n"))
        self.assertIsNone(self.mano.pide)
        self.assertTrue(self.mano.sin_leer())
        self.assertEqual(self.mano.leer(), {"numero": n, "pregunta": "¿Qué tono le pongo?", "como": "texto", "texto": "Lam"})
        self.assertIsNone(self.mano.leer(), "se lee una vez")
        with self.assertRaises(ValueError):
            self.mano.levantar(" \n ")

    def test_quien_espera_la_recibe_primero(self):
        n, dichos = self.mano.levantar("¿Sigo?"), []
        hilo = threading.Thread(target=lambda: dichos.append(self.mano.esperar(n, 20)))
        hilo.start()
        espera(lambda: self.mano.atentos)
        self.mano.contestar(n, "texto", "Sí")
        self.assertFalse(self.mano.sin_leer())
        self.assertIsNone(self.mano.leer())
        hilo.join(5)
        self.assertEqual(dichos[0]["texto"], "Sí")

    def test_hay_una_sola(self):
        uno = self.mano.levantar("¿Uno?")
        self.assertEqual(self.mano.levantar("¿Uno?"), uno, "la misma pregunta es la misma mano")
        dos = self.mano.levantar("¿Dos?")
        self.assertNotEqual(uno, dos)
        self.assertEqual(self.mano.esperar(uno, 5)["como"], "baja")
        self.assertTrue(self.mano.bajar())
        self.assertFalse(self.mano.bajar())
        self.assertEqual(self.mano.esperar(dos, 5)["como"], "baja")

    def test_ahora_no_se_respeta(self):
        self.mano.contestar(self.mano.levantar("¿Compro el dominio?"), "no")
        self.assertEqual(self.mano.leer()["como"], "no")
        n = self.mano.levantar("¿Compro el dominio?")
        self.assertIsNone(self.mano.pide, "no te lo vuelve a preguntar")
        self.assertEqual(self.mano.esperar(n, 5)["como"], "no")
        with mock.patch.object(manos.time, "time", lambda: time.monotonic() + 1e10):
            self.mano.levantar("¿Compro el dominio?")
            self.assertTrue(self.mano.pide)

    def test_si_insiste_mucho_deja_de_llamar(self):
        for i in range(manos.SEGUIDAS):
            self.mano.levantar(f"¿Pregunta {i}?")
        self.assertFalse(self.mano.insiste())
        self.mano.levantar("¿Y otra?")
        self.assertTrue(self.mano.insiste())

    def test_lo_que_se_hace_en_la_pantalla(self):
        self.mano.levantar("Inicia sesión en tu correo", ["no", "aplica"], pantalla=True)
        self.assertEqual((self.mano.pide["opciones"], self.mano.pide["delicada"]), ([], False))
        self.assertFalse(self.mano.devuelven_el_control(), "no la habías tomado por esto")
        self.assertTrue(self.mano.pide)
        self.mano.toman_el_control()
        self.assertTrue(self.mano.devuelven_el_control())
        self.assertEqual(self.mano.leer()["como"], "hecho")
        self.mano.levantar("¿De qué color?")
        self.mano.toman_el_control()
        self.assertFalse(self.mano.devuelven_el_control(), "una pregunta no se contesta con el ratón")
        self.assertTrue(self.mano.pide)

    def test_lo_que_no_va_por_escrito(self):
        for si in ("¿Cuál es la contraseña del wifi?", "Dame tu clave", "¿Me pasas el código de verificación?", "Escribe el código que te llegó", "What is your password?", "Your PIN, please", "número de tu tarjeta y CVV", "Necesito tu API key"):
            self.assertTrue(manos.DELICADO.search(si), si)
        for no in ("¿En qué clave va la canción?", "¿Código abierto o cerrado?", "¿La tarjeta de presentación va en azul?", "¿Pinto el fondo?", "Which key is the song in?", "¿Qué opinas?"):
            self.assertFalse(manos.DELICADO.search(no), no)


@unittest.skipUnless(dbus and shutil.which("dbus-daemon"), "hacen falta python3-dbus y dbus-daemon")
class ElAviso(unittest.TestCase):
    def setUp(self):
        demonio = subprocess.Popen(["dbus-daemon", "--session", "--nofork", "--print-address=1"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(lambda: (demonio.terminate(), demonio.wait(), demonio.stdout.close()))
        direccion = demonio.stdout.readline().strip()
        self.plasma = subprocess.Popen([sys.executable, "-B", "-c", AVISOS], env={**os.environ, "DBUS_SESSION_BUS_ADDRESS": direccion}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.addCleanup(lambda: (self.plasma.terminate(), self.plasma.wait(), self.plasma.stdin.close(), self.plasma.stdout.close()))
        self.plasma.stdout.readline()
        self.bus = dbus.bus.BusConnection(direccion, mainloop=DBusGMainLoop())
        self.addCleanup(self.bus.close)
        self.tocados, self.mano = [], manos.Mano()
        self.aviso = manos.Aviso(self.bus, "Verso", lambda *datos: self.tocados.append(datos))

    def girar(self, que):
        """Deja correr el bucle de D-Bus hasta que pase algo."""
        def listo():
            while GLib.MainContext.default().iteration(False):
                pass
            return que()
        return espera(listo, 10)

    def dice(self):
        self.girar(lambda: select.select([self.plasma.stdout], [], [], 0)[0])
        return json.loads(self.plasma.stdout.readline())

    def haz(self, *que):
        self.plasma.stdin.write(json.dumps(que) + "\n")
        self.plasma.stdin.flush()

    def poner(self, *a, **k):
        self.mano.levantar(*a, **k)
        self.aviso.poner(self.mano.pide)
        r = self.dice()
        self.girar(lambda: self.aviso.id == r["aviso"])
        return r

    def test_una_pregunta_se_contesta_ahi_mismo(self):
        r = self.poner("¿Le pongo <b>negritas</b> & más?")
        self.assertEqual((r["titulo"], r["cuerpo"], r["caduca"], r["de"]), ("«Verso» levantó la mano", "¿Le pongo &lt;b&gt;negritas&lt;/b&gt; &amp; más?", 0, "andromeda-cabinas"))
        self.assertEqual(r["acciones"], ["inline-reply", "Contestar", "default", "Ver la cabina"])
        self.haz("NotificationReplied", 7, "de otro aviso")
        self.haz("NotificationReplied", r["aviso"], "Sí, pocas")
        self.girar(lambda: self.tocados)
        self.assertEqual(self.tocados, [("texto", 1, "Sí, pocas", "")])

    def test_las_opciones_son_botones(self):
        r = self.poner("¿Cuál?", ["Azul", "Verde"])
        self.assertEqual(r["acciones"], ["inline-reply", "Escribir…", "opcion-0", "Azul", "opcion-1", "Verde", "default", "Ver la cabina"])
        self.haz("ActivationToken", r["aviso"], "permiso-1")
        self.haz("ActionInvoked", r["aviso"], "opcion-1")
        self.girar(lambda: self.tocados)
        self.assertEqual(self.tocados, [("texto", 1, "Verde", "permiso-1")])
        self.assertEqual(self.poner("¿Cuál?", ["Una respuesta larguísima que no cabe", "No"])["acciones"][:2], ["ver", "Contestar en la cabina"])

    def test_lo_de_la_pantalla_y_lo_delicado(self):
        r = self.poner("Inicia sesión en Bandcamp", pantalla=True)
        self.assertEqual(r["acciones"], ["control", "Tomar el control", "no", "Ahora no", "default", "Ver la cabina"])
        self.assertIn("el agente no la ve", r["cuerpo"])
        self.haz("ActivationToken", r["aviso"], "permiso-2")
        self.haz("ActionInvoked", r["aviso"], "control")
        self.girar(lambda: self.tocados)
        self.assertEqual(self.tocados, [("control", 1, "", "permiso-2")])
        r = self.poner("¿Cuál es tu contraseña?")
        self.assertNotIn("inline-reply", r["acciones"], "una contraseña no se escribe en un aviso")

    def test_se_quita_y_se_reemplaza(self):
        uno = self.poner("¿Uno?")
        self.assertEqual(self.poner("¿Dos?")["aviso"], uno["aviso"], "el nuevo toma el lugar del otro")
        self.aviso.quitar()
        self.assertEqual(self.dice(), {"cierra": uno["aviso"]})
        self.aviso.quitar()
        tres = self.poner("¿Tres?")
        self.assertNotEqual(tres["aviso"], uno["aviso"])
        self.haz("NotificationClosed", tres["aviso"], 2)                 # la persona lo cerró: la mano sigue arriba
        self.girar(lambda: not self.aviso.id)
        self.assertEqual((self.tocados, bool(self.mano.pide)), ([], True))
        # Si se baja mientras Plasma lo está poniendo, se quita al llegar.
        self.aviso.poner(self.mano.pide)
        self.aviso.quitar()
        cuatro = self.dice()["aviso"]
        self.assertEqual(self.dice(), {"cierra": cuatro})


@unittest.skipUnless(dbus, "hace falta python3-dbus")
class EnLaCabina(ConServicio):
    """Con el servicio y su enchufe de verdad."""

    def setUp(self):
        super().setUp()
        del self.s.publicar                                              # aquí sí cuenta cómo va
        self.s.lista = True
        self.poner(encargos, "en_la_torre", lambda: False)
        self.poner(cabina_servicio.ocupado, "grabando", lambda: False)
        self.s.aviso = mock.Mock()
        self.s.Cambio = mock.Mock()                                      # no hay sesión a la que contarle
        self.s.publicar()
        threading.Thread(target=self.s.puerta_de_ordenes, args=(self.s.abrir_enchufe(),), daemon=True).start()

    def cerrar(self):
        self.s.cerrando.set()
        super().cerrar()

    def poner(self, donde, que, falso):
        parche = mock.patch.object(donde, que, falso)
        parche.start()
        self.addCleanup(parche.stop)

    def hablar(self, **pedido):
        return cabinas.hablar("mezcla", pedido)

    def girar(self, que):
        def listo():
            while GLib.MainContext.default().iteration(False):
                pass
            return que()
        return espera(listo)

    def aparte(self, hacer):
        salio = []
        hilo = threading.Thread(target=lambda: salio.append(hacer()), daemon=True)
        hilo.start()
        return salio, hilo

    def test_levantarla_esperar_y_contestar(self):
        salio, hilo = self.aparte(lambda: self.hablar(hacer="mano", pregunta="¿Lam o Mim?", opciones=["Lam", "Mim"], esperar=20, de=os.getpid()))
        espera(lambda: (cabinas.estado("mezcla") or {}).get("mano"))
        self.assertEqual(cabinas.estado("mezcla")["mano"]["opciones"], ["Lam", "Mim"])
        self.assertEqual(self.hablar(hacer="contestar", texto="  ")["error"], "vacia")
        self.assertEqual(self.hablar(hacer="contestar", numero=9, texto="Lam")["error"], "sin-mano")
        self.assertEqual(self.hablar(hacer="contestar", numero=1, texto="Lam"), {"listo": True})
        hilo.join(5)
        self.assertEqual((salio[0]["dicho"]["como"], salio[0]["dicho"]["texto"]), ("texto", "Lam"))
        espera(lambda: cabinas.estado("mezcla")["mano"] is None)
        self.assertFalse(cabinas.estado("mezcla")["contesto"])
        self.assertEqual(self.hablar(hacer="contestar", texto="tarde")["error"], "sin-mano")

    def test_contesta_cuando_ya_nadie_esperaba(self):
        self.assertEqual(self.hablar(hacer="mano", pregunta="¿Sigo?"), {"listo": True, "numero": 1, "dicho": None})
        self.s.Contestar(dbus.Int32(1), dbus.String("Sigue"))            # desde el vidrio
        self.assertTrue(cabinas.estado("mezcla")["contesto"])
        self.assertEqual(self.hablar(hacer="mano", leer=True)["dicho"]["texto"], "Sigue")
        self.assertFalse(cabinas.estado("mezcla")["contesto"])
        self.assertEqual(self.hablar(hacer="mano")["error"], "sin-mano")

    def test_contigo_al_mando_no_ve(self):
        self.poner(self.s, "soltar_todo", lambda: None)
        self.poner(self.s, "ver", lambda p=None: {"listo": True})
        self.hablar(hacer="mano", pregunta="Entra a tu cuenta", en_pantalla=True, de=os.getpid())
        self.assertEqual(self.s.ejecutar({"hacer": "ver"}), {"listo": True})
        self.s.poner_control("persona")
        with self.assertRaises(cabina_servicio.Interrumpida):
            self.s.ejecutar({"hacer": "ver"})
        self.assertEqual(self.s.ejecutar({"hacer": "ver", "persona": True}), {"listo": True}, "tu ventana sí")
        self.assertTrue(self.s.mano.pide)
        self.s.poner_control("agente")
        self.assertEqual(self.hablar(hacer="mano", leer=True)["dicho"]["como"], "hecho")
        self.assertEqual(self.s.ejecutar({"hacer": "ver"}), {"listo": True})

    def test_si_el_agente_se_va_se_baja(self):
        import socket
        enchufe = socket.socket(socket.AF_UNIX)
        enchufe.connect(str(self.s.dir / "control.sock"))
        enchufe.sendall(b'{"hacer": "mano", "pregunta": "hola?", "esperar": 30}\n')
        espera(lambda: self.s.mano.pide)
        enchufe.close()                                                  # se murió mientras esperaba
        espera(lambda: self.s.mano.pide is None)
        muerto = subprocess.Popen(["true"])
        muerto.wait()
        self.hablar(hacer="mano", pregunta="¿Y ahora?", de=muerto.pid)
        self.s.cuidar_la_mano()
        self.assertIsNone(self.s.mano.pide)

    def test_cuando_avisa(self):
        def pregunta(texto):
            self.hablar(hacer="mano", pregunta=texto, de=os.getpid())
            for _ in range(8):
                self.s.cuidar_la_mano()
                self.girar(lambda: True)
                time.sleep(0.02)
            return self.s.aviso.poner.call_count
        self.assertEqual(pregunta("¿Uno?"), 1, "una sola vez, aunque siga arriba")
        self.poner(encargos, "en_la_torre", lambda: True)
        self.assertEqual(pregunta("¿Dos?"), 1, "en la torre ya se ve")
        self.poner(encargos, "en_la_torre", lambda: False)
        self.poner(cabina_servicio.ocupado, "grabando", lambda: True)
        self.assertEqual(pregunta("¿Dos?"), 1, "mientras grabas no suena")
        self.poner(cabina_servicio.ocupado, "grabando", lambda: False)
        self.assertEqual(pregunta("¿Dos?"), 2, "al terminar, sí")
        self.hablar(hacer="contestar", no=True)
        self.s.aviso.quitar.reset_mock()
        self.girar(lambda: self.s.aviso.quitar.called)
        for i in range(manos.SEGUIDAS + 3):
            pregunta(f"¿Otra {i}?")
        self.assertEqual(self.s.aviso.poner.call_count, manos.SEGUIDAS, "un agente atorado no te llena de avisos")

    def test_lo_que_se_toca_en_el_aviso(self):
        self.hablar(hacer="mano", pregunta="¿Uno?")
        self.s.toco_el_aviso("texto", 1, "Sí", "")
        self.assertEqual(self.hablar(hacer="mano", leer=True)["dicho"]["texto"], "Sí")
        with mock.patch.object(cabina_servicio.subprocess, "Popen") as abre:
            self.s.toco_el_aviso("control", 2, "", "permiso")
            self.s.toco_el_aviso("ver", 2, "", "")
        uno, dos = (c.args[0] for c in abre.call_args_list)
        self.assertEqual((uno[0], uno[-2:], dos[-1]), ("systemd-run", ["cabinas", "mezcla:control"], "mezcla"))
        self.assertIn("--setenv=XDG_ACTIVATION_TOKEN=permiso", uno)

    def test_esperarte_no_desvela_al_equipo(self):
        self.poner(cabina_servicio.ocupado, "con_poca_bateria", lambda: False)
        self.poner(encargos, "en", lambda n: {"numero": 1})
        self.poner(encargos, "agente", lambda n: "claude-code")
        self.s.actividad = self.s.movido = time.time() - 2 * cabina_servicio.CALMA
        self.assertTrue(self.s.trabajando())
        self.s.mano.levantar("¿Sigo?")
        self.assertFalse(self.s.trabajando())

    def test_al_terminar_una_orden_ya_se_sabe(self):
        self.assertFalse(self.hablar(hacer="terminal", orden="sleep 0.3; echo hola")["sigue"])
        self.assertEqual({k: cabinas.estado("mezcla")["terminal"][k] for k in ("sigue", "codigo", "texto")}, {"sigue": False, "codigo": 0, "texto": "hola\n"})

    def test_al_cerrar_no_deja_a_nadie_esperando(self):
        salio, hilo = self.aparte(lambda: self.hablar(hacer="mano", pregunta="¿Sigo?", esperar=30))
        espera(lambda: self.s.mano.pide)
        self.s.cerrando.set()
        self.s.mano.bajar()
        hilo.join(5)
        self.assertEqual(salio[0]["dicho"]["como"], "baja")


class PorMCP(EnLaCabina):
    """El agente, hablando con esa misma cabina."""

    def setUp(self):
        super().setUp()
        self.poner(cabina_mcp, "LATIDO", 0.25)
        lee, self.escribe = os.pipe()
        self.lee, escribe = os.pipe()
        self.servidor = cabina_mcp.Servidor("mezcla")
        self.entrada, self.salida = os.fdopen(lee, encoding="utf-8"), os.fdopen(escribe, "w", encoding="utf-8")
        self.de_vuelta = os.fdopen(self.lee, encoding="utf-8")
        hilo = threading.Thread(target=self.servidor.servir, args=(self.entrada, self.salida), daemon=True)
        hilo.start()
        self.colgado = False

        def colgar():
            if not self.colgado:
                os.close(self.escribe)
            hilo.join(5)
            self.s.mano.bajar()
            time.sleep(0.1)
            for f in (self.entrada, self.salida, self.de_vuelta):
                f.close()
        self.addCleanup(colgar)
        self.n = 0

    def manda(self, metodo, con_id=True, **parametros):
        self.n += con_id
        os.write(self.escribe, (json.dumps({"jsonrpc": "2.0", "method": metodo, "params": parametros, **({"id": self.n} if con_id else {})}) + "\n").encode())
        return self.n

    def usa(self, nombre, **argumentos):
        return self.manda("tools/call", name=nombre, arguments=argumentos)

    def recibe(self, segundos=5):
        self.assertTrue(select.select([self.lee], [], [], segundos)[0], "no contestó")
        return json.loads(self.de_vuelta.readline())

    def texto(self, r):
        return "\n".join(c["text"] for c in r["result"]["content"])

    def saluda(self, quien="otro"):
        self.manda("initialize", clientInfo={"name": quien})
        return self.recibe()

    def test_espera_sin_quedarse_sordo(self):
        self.saluda("claude-code")
        n = self.manda("tools/call", name="levantar_mano", arguments={"pregunta": "¿Publico ya?", "opciones": ["Sí", "No"]}, _meta={"progressToken": "f1"})
        espera(lambda: self.s.mano.pide)
        self.assertEqual(self.recibe()["params"], {"progressToken": "f1", "progress": 1, "message": "La persona todavía no contesta"})
        self.manda("ping")
        while "id" not in (r := self.recibe()):
            pass
        self.assertEqual(r["id"], n + 1, "mientras, contesta lo demás")
        self.s.Contestar(1, "Sí")
        while r.get("id") != n:
            r = self.recibe()
        self.assertEqual((self.texto(r), r["result"]["isError"]), ("La persona contestó: Sí", False))

    def test_los_que_se_rinden_pronto_siguen_y_les_llega_despues(self):
        self.poner(cabina_mcp, "ATENTO", 0.3)
        self.saluda()
        self.usa("levantar_mano", pregunta="¿Lam o Mim?")
        self.assertIn("La persona ya tiene tu pregunta", self.texto(self.recibe()))
        self.assertTrue(self.s.mano.pide, "la mano sigue arriba")
        self.s.Contestar(1, "Mim")
        self.usa("tropiezo", que="No hay afinador")
        self.assertEqual(self.texto(self.recibe()), "Apuntado. Sigue con lo tuyo.\nSobre lo que preguntaste («¿Lam o Mim?»): La persona contestó: Mim")
        self.usa("tropiezo", que="No hay metrónomo")
        self.assertEqual(self.texto(self.recibe()), "Apuntado. Sigue con lo tuyo.", "una sola vez")
        self.usa("levantar_mano")
        self.assertIn("No has preguntado nada", self.texto(self.recibe()))

    def test_sin_esperar_y_otra_pregunta_no_borra_la_respuesta(self):
        self.saluda("claude-code")
        self.usa("levantar_mano", pregunta="¿Uno?", esperar=False)
        self.assertIn("ya tiene tu pregunta", self.texto(self.recibe()))
        self.s.AhoraNo(1)
        self.usa("levantar_mano", pregunta="¿Dos?", esperar=False)
        dice = self.texto(self.recibe())
        self.assertIn("(«¿Uno?»): La persona dice que ahora no", dice)
        self.assertIn("ya tiene tu pregunta", dice)
        self.usa("levantar_mano", bajar=True)
        self.assertEqual(self.texto(self.recibe()), "Bajaste la mano.")
        self.assertIsNone(self.s.mano.pide)

    def test_si_lo_interrumpen_se_baja_y_no_contesta(self):
        self.saluda("claude-code")
        n = self.usa("levantar_mano", pregunta="¿Sigo?")
        espera(lambda: self.s.mano.pide)
        self.manda("notifications/cancelled", con_id=False, requestId=n)
        espera(lambda: self.s.mano.pide is None)
        self.manda("ping")
        self.assertEqual(self.recibe()["id"], n + 1)

    def test_entregar_la_baja(self):
        encargos.nuevo("Una portada")
        encargos.mandar(1, "mezcla")
        self.saluda("claude-code")
        self.usa("levantar_mano", pregunta="¿Azul?", esperar=False)
        self.recibe()
        self.usa("entregar", resumen="Quedó azul")
        self.assertIn("Entregado", self.texto(self.recibe()))
        espera(lambda: self.s.mano.pide is None)

    def test_lo_que_se_le_explica(self):
        conf = cabinas.leer("mezcla")
        dice = cabina_mcp.instrucciones(conf)
        self.assertIn("«levantar_mano»", dice)
        self.assertIn("«tropiezo»", dice)
        suyas = {h["name"]: h for h in cabina_mcp.herramientas(conf)}
        self.assertIn("Nunca pidas contraseñas", suyas["levantar_mano"]["description"])
        self.assertEqual(suyas["levantar_mano"]["inputSchema"]["required"], [])


# Lo que hereda de EnLaCabina ya se probó allá.
for _nombre in [n for n in dir(EnLaCabina) if n.startswith("test_") and n not in vars(PorMCP)]:
    setattr(PorMCP, _nombre, None)


class LaLibreta(ConCasa):
    def setUp(self):
        super().setUp()
        cabinas.nueva("Mezcla", color="cian")

    def test_apuntar_leer_y_tachar(self):
        libreta.apuntar("mezcla", "No hay\n ffmpeg\x1b[2J", "Que venga  puesto", "claude-code")
        libreta.apuntar("mezcla", "KWrite no abre")
        otra = libreta.apuntar("mezcla", "no hay ffmpeg[2J")
        self.assertEqual((otra["numero"], otra["veces"], otra["ayudaria"]), (1, 2, "Que venga puesto"))
        self.assertEqual([(n["numero"], n["que"], n["titulo"], n["color"]) for n in libreta.lista()], [(2, "KWrite no abre", "Mezcla", "cian"), (1, "No hay ffmpeg[2J", "Mezcla", "cian")])
        self.assertEqual(oct(libreta.ruta().stat().st_mode & 0o777), "0o600")
        self.assertEqual(libreta.cuenta(), {"hay": 2, "nuevas": 2})
        self.assertEqual([n["visto"] for n in libreta.leer()], [False, False])
        self.assertEqual(libreta.cuenta(), {"hay": 2, "nuevas": 0})
        libreta.apuntar("mezcla", "KWrite no abre")
        self.assertEqual(libreta.cuenta()["nuevas"], 1, "si vuelve a pasar, cuenta otra vez")
        self.assertIn("· Mezcla · claude-code · ×2: No hay ffmpeg[2J → Que venga puesto", libreta.en_texto(libreta.lista()))
        libreta.borrar(1)
        with self.assertRaises(cabinas.Fallo):
            libreta.borrar(1)
        self.assertEqual(libreta.apuntar("mezcla", "Otra")["numero"], 3, "los números no se repiten")
        self.assertEqual((libreta.borrar(), libreta.lista()), (2, []))
        with self.assertRaises(ValueError):
            libreta.apuntar("mezcla", " ")

    def test_no_crece_sin_fin_ni_se_rompe(self):
        with mock.patch.object(libreta, "HOJAS", 3):
            for i in range(5):
                libreta.apuntar("mezcla", f"Falla {i}")
        self.assertEqual([n["que"] for n in libreta.lista()], ["Falla 2", "Falla 3", "Falla 4"])
        for roto in ("", "[1]", '{"notas": 5}', '{"notas": [7, {"numero": "x", "que": "y"}, {"numero": 4, "que": "bien", "titulo": 9}], "siguiente": "z"}'):
            libreta.ruta().write_text(roto)
            self.assertIsInstance(libreta.lista(), list)
        self.assertEqual([(n["que"], n["titulo"]) for n in libreta.lista()], [("bien", "")])

    def test_en_la_torre(self):
        libreta.apuntar("mezcla", "Uno")
        libreta.apuntar("mezcla", "Dos")
        with mock.patch.object(cabinas, "estado", lambda n: None):
            self.assertEqual(torre.mirar()["libreta"], {"hay": 2, "nuevas": 2})
        r = torre.hacer("libreta", {})["listo"]
        self.assertEqual([(n["que"], n["visto"]) for n in r["notas"]], [("Dos", False), ("Uno", False)])
        self.assertEqual(len(r["texto"].splitlines()), 2)
        self.assertEqual([n["que"] for n in torre.hacer("tachar", {"numero": 2})["listo"]["notas"]], ["Uno"])
        self.assertEqual(torre.hacer("tachar", {"numero": 2})["error"], "no-existe")
        self.assertEqual(torre.hacer("vaciar", {}), {"listo": None})


class DesdeTuTerminal(ConCasa):
    def setUp(self):
        super().setUp()
        cabinas.nueva("Mezcla")
        self.pedidos = []
        self.estado = {"lista": True, "control": "agente", "pausa": "", "mano": {"numero": 4, "pregunta": "¿Lam o Mim?", "opciones": ["Lam", "Mim"], "pantalla": False, "delicada": False}}
        for que, falso in (("estado", lambda n: self.estado), ("hablar", lambda n, pedido, espera=0: self.pedidos.append(pedido) or {"listo": True})):
            parche = mock.patch.object(cabinas, que, falso)
            parche.start()
            self.addCleanup(parche.stop)

    def andromeda(self, *orden):
        salida, codigo = io.StringIO(), 0
        with mock.patch.object(sys, "argv", ["andromeda-cabina", *orden]), redirect_stdout(salida), mock.patch.object(sys, "stderr", io.StringIO()):
            try:
                cabina.main()
            except SystemExit as e:
                codigo = e.code
        return codigo, salida.getvalue()

    def test_contestar(self):
        self.assertIn("levantó la mano  ¿Lam o Mim?", self.andromeda("lista")[1])
        self.assertIn("andromeda cabina contestar mezcla", self.andromeda("lista")[1])
        self.assertEqual(self.andromeda("contestar", "mezcla", "mejor", "en", "Sol"), (0, "Contestado.\n"))
        self.andromeda("contestar", "mezcla", "2")
        self.andromeda("answer", "mezcla", "7")
        self.andromeda("contestar", "mezcla", "--no")
        self.assertEqual([(p["numero"], p["texto"], p["no"]) for p in self.pedidos], [(4, "mejor en Sol", False), (4, "Mim", False), (4, "7", False), (4, "", True)])
        dice = self.andromeda("contestar", "mezcla")[1]                    # sin respuesta, la enseña
        self.assertIn("¿Lam o Mim?", dice)
        self.assertIn("2 Mim", dice)
        self.estado["mano"].update(pantalla=True, opciones=[])
        self.assertIn("andromeda cabina ver mezcla", self.andromeda("contestar", "mezcla")[1])
        self.assertEqual(len(self.pedidos), 4)
        self.estado["mano"] = None
        self.assertEqual(self.andromeda("contestar", "mezcla", "sí")[0], 1)

    def test_la_libreta(self):
        self.assertIn("en blanco", self.andromeda("libreta")[1])
        libreta.apuntar("mezcla", "No hay ffmpeg", "Que venga puesto")
        dice = self.andromeda("libreta")[1]
        self.assertIn("No hay ffmpeg", dice)
        self.assertIn("→ Que venga puesto", dice)
        self.assertEqual(json.loads(self.andromeda("notebook", "--json")[1])["notas"][0]["que"], "No hay ffmpeg")
        self.assertEqual(self.andromeda("libreta", "tachar")[0], 1)
        self.assertEqual(self.andromeda("libreta", "tachar", "1"), (0, "Tachado.\n"))
        libreta.apuntar("mezcla", "Otra")
        self.andromeda("libreta", "tachar", "todo")
        self.assertEqual(libreta.lista(), [])


class LoQueSeEnsena(unittest.TestCase):
    def test_en_un_renglon(self):
        self.assertEqual(comun.en_un_renglon(" a\n\tb\x1b[31m\u202ec\u2066 ", 40), "a b[31mc")
        self.assertEqual(comun.en_un_renglon("abcdef", 3), "abc")


if __name__ == "__main__":
    unittest.main()
