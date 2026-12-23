"""Modo Estudio: cuenta bien los cortes, elige bien el buffer, y todo lo que pide lo devuelve,
aunque el servicio se muera de golpe.

El servicio corre de verdad, en un bus propio, contra un Plasma y un PipeWire de mentira.
"""

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from apoyo import RAIZ, CasaDePrueba, cargar

from andromeda import comun, estudio, estudio_prueba, ocupado

programa = cargar("usr/bin/andromeda-estudio")

try:
    import dbus
    from gi.repository import GLib  # noqa: F401
except ImportError:
    dbus = None

ENCABEZADO = "S   ID  QUANT   RATE    WAIT    BUSY   W/Q   B/Q  ERR FORMAT           NAME "


def renglon(ident, cuadro, espera, trabajo, carga, errores, nombre, sigue="", tasa=48000, estado="R"):
    """Un renglón como los de pw-top 1.6, con sus mismas columnas."""
    formato = f"F32P 2 {tasa}" if cuadro else "F32P 2 0"
    return (f"{estado} {ident:4d} {cuadro:6d} {tasa if cuadro else 0:6d} {espera:>7} {trabajo:>7} {carga:5.2f} {0.01:5.2f} "
            f"{errores:4d} {formato:>16} {' ' + sigue + ' ' if sigue else ''}{nombre}")


def cuadro(*renglones):
    return [r for r in map(estudio.leer_renglon, renglones) if r]


class Cortes(unittest.TestCase):
    def test_lee_lo_que_escribe_pw_top(self):
        # Copiado tal cual de pw-top 1.6.12.
        r = cuadro("S   29      0      0    ---     ---   ---   ---     0                  Dummy-Driver",
                   "R   43   1024  48000 147.1us  23.4us  0.01  0.00  298     F32P 2 48000 interfaz-de-prueba",
                   "R   58      0      0  11.2us   8.8us  0.00  0.00    0         F32P 2 0  + andromeda-prueba")
        self.assertEqual([x["nombre"] for x in r], ["Dummy-Driver", "interfaz-de-prueba", "andromeda-prueba"])
        self.assertEqual([(x["cuadro"], x["tasa"], x["errores"], bool(x["sigue"])) for x in r],
                         [(0, 0, 0, False), (1024, 48000, 298, False), (0, 0, 0, True)])
        self.assertTrue(estudio.es_encabezado(ENCABEZADO))
        self.assertIsNone(estudio.leer_renglon(ENCABEZADO))
        self.assertIsNone(estudio.leer_renglon(""))

    def test_lo_de_antes_no_cuenta(self):
        c = estudio.Cortes()
        self.assertEqual(c.cuadro(cuadro(renglon(40, 128, "80us", "2us", 0.2, 57, "scarlett")))["cortes"], 0)
        self.assertEqual(c.cuadro(cuadro(renglon(40, 128, "80us", "2us", 0.2, 59, "scarlett")))["cortes"], 2)
        self.assertEqual(c.cuadro(cuadro(renglon(40, 128, "80us", "2us", 0.2, 59, "scarlett")))["cortes"], 0)

    def test_un_corte_es_uno_y_dice_de_quien_fue(self):
        c = estudio.Cortes()
        def vuelta(interfaz, amplificador, reverb):
            return c.cuadro(cuadro(renglon(40, 128, "80us", "2us", 0.31, interfaz, "scarlett"),
                                   renglon(51, 0, "9us", "300us", 0, amplificador, "gx_head_amp", "+"),
                                   renglon(52, 0, "9us", "20us", 0, reverb, "gx_head_fx", "=")))
        vuelta(0, 0, 0)
        r = vuelta(1, 1, 0)                              # el mismo corte, anotado en los dos
        self.assertEqual((r["cortes"], r["culpable"]), (1, "gx_head_amp"))
        self.assertEqual((r["suena"], r["conductor"], r["buffer"], r["tasa"], r["carga"]), (True, "scarlett", 128, 48000, 0.31))
        r = vuelta(3, 1, 0)                              # solo la interfaz: no hay a quién señalar
        self.assertEqual((r["cortes"], r["culpable"]), (2, ""))

    def test_sin_nada_sonando(self):
        r = estudio.Cortes().cuadro(cuadro("S   29      0      0    ---     ---   ---   ---     0                  Dummy-Driver"))
        self.assertEqual(r, {"cortes": 0, "culpable": "", "suena": False})

    def test_un_nodo_nuevo_con_el_mismo_numero(self):
        c = estudio.Cortes()
        c.cuadro(cuadro(renglon(51, 128, "9us", "3us", 0, 3, "ardour")))
        self.assertEqual(c.cuadro(cuadro(renglon(51, 128, "9us", "3us", 0, 9, "guitarix")))["cortes"], 0)


class Escalera(unittest.TestCase):
    def recorre(self, cortes):
        """Los tamaños que prueba, si en cada uno hay tantos cortes."""
        hecho = {}
        while (b := estudio_prueba.escalera(hecho)) is not None:
            hecho[b] = cortes[b]
        return list(hecho), estudio_prueba.conclusion(hecho)

    def test_un_equipo_holgado_baja_a_64(self):
        orden, fin = self.recorre({128: 0, 64: 0})
        self.assertEqual((orden, fin["veredicto"], fin["aguanta"], fin["recomendado"]), ([128, 64], "listo", 64, 128))

    def test_uno_justo_se_queda_en_128(self):
        orden, fin = self.recorre({128: 0, 64: 4})
        self.assertEqual((orden, fin["veredicto"], fin["aguanta"], fin["recomendado"]), ([128, 64], "listo", 128, 128))

    def test_uno_lento_sube_hasta_donde_aguanta(self):
        orden, fin = self.recorre({128: 9, 256: 0})
        self.assertEqual((orden, fin["veredicto"], fin["recomendado"]), ([128, 256], "holgado", 256))
        orden, fin = self.recorre({128: 9, 256: 2, 512: 0})
        self.assertEqual((orden, fin["recomendado"]), ([128, 256, 512], 512))

    def test_uno_que_no_aguanta(self):
        orden, fin = self.recorre({128: 9, 256: 2, 512: 1})
        self.assertEqual((orden, fin["veredicto"], fin["aguanta"]), ([128, 256, 512], "cortes", 0))

    def test_el_resultado_guardado_se_dice_en_el_idioma_de_hoy(self):
        with CasaDePrueba():
            comun.escribir_json(estudio.ruta_resultado(), {"escalones": [{"buffer": 128, "cortes": 0}, {"buffer": 64, "cortes": 3}], "titulo": "Listo para grabar", "puntos": []})
            for idioma, titulo in (("es_MX.UTF-8", "Listo para grabar"), ("en_US.UTF-8", "Ready to record")):
                dicho = subprocess.run([sys.executable, "-B", str(RAIZ / "usr/bin/andromeda-estudio"), "resultado"], capture_output=True, text=True, check=True,
                                       env={**os.environ, "LANG": idioma, "LC_ALL": "", "LC_MESSAGES": "", "LANGUAGE": ""}).stdout
                self.assertEqual((json.loads(dicho)["titulo"], json.loads(dicho)["aguanta"]), (titulo, 128))
            estudio.ruta_resultado().unlink()
            dicho = subprocess.run([sys.executable, "-B", str(RAIZ / "usr/bin/andromeda-estudio"), "resultado"], capture_output=True, text=True, check=True).stdout
            self.assertEqual(json.loads(dicho), {})

    def test_en_una_maquina_virtual_no_promete_nada(self):
        fin = estudio_prueba.conclusion({1024: 0}, virtual=True)
        self.assertEqual((fin["veredicto"], fin["aguanta"]), ("virtual", 0))


class Revision(unittest.TestCase):
    """Qué dice de cada equipo, y que quepa en la pantalla del rack (dos renglones)."""

    USB = [{"id": 1, "info": {"props": {"device.bus": "usb", "device.description": "Scarlett 2i2 USB"}}},
           {"id": 2, "info": {"props": {"media.class": "Audio/Source", "device.id": 1, "node.name": "alsa_input.usb"}}},
           {"id": 3, "info": {"props": {"media.class": "Audio/Sink", "device.id": 1, "node.name": "alsa_output.usb"}}}]
    INTERNA = [{"id": 5, "info": {"props": {"device.bus": "pci", "device.description": "Audio interno"}}},
               {"id": 6, "info": {"props": {"media.class": "Audio/Source", "device.id": 5, "node.name": "alsa_input.pci"}}},
               {"id": 7, "info": {"props": {"media.class": "Audio/Sink", "device.id": 5, "node.name": "alsa_output.hdmi-stereo"}}}]

    def revisar(self, activo=True, lista=(), faltan=(), hilo=(True, 60), rapido=True, bateria=False, virtual=False):
        with mock.patch.multiple(estudio, maquina_virtual=lambda: virtual, argumentos=lambda: ["preempt=full"],
                                 argumentos_que_faltan=lambda linea=None: list(faltan), hilo_de_audio=lambda: hilo,
                                 procesador_al_maximo=lambda: rapido, con_bateria=lambda: bateria):
            return {p["clave"]: p for p in estudio.revisar(activo, list(lista))}

    def como(self, **equipo):
        return {clave: p["como"] for clave, p in self.revisar(**equipo).items()}

    def test_una_pc_lista(self):
        with CasaDePrueba():
            self.assertEqual(self.como(lista=self.INTERNA + self.USB),
                             {"nucleo": "bien", "tiempo_real": "bien", "energia": "bien", "interfaz": "bien"})
            self.assertEqual(self.revisar(lista=self.INTERNA + self.USB)["interfaz"]["texto"], "Scarlett 2i2 USB")

    def test_lo_que_falta(self):
        with CasaDePrueba():
            peor = self.revisar(lista=self.INTERNA, faltan=["threadirqs"], hilo=(False, 0), rapido=False, bateria=True, virtual=True)
            self.assertEqual({c: p["como"] for c, p in peor.items()},
                             {"nucleo": "aviso", "tiempo_real": "mal", "energia": "aviso", "corriente": "aviso", "interfaz": "aviso", "virtual": "aviso"})
            self.assertEqual(peor["nucleo"]["arreglo"], "arranque")
            estudio.ruta_reinicio().touch()              # ya se arregló: falta reiniciar, y no se ofrece otra vez
            self.assertEqual(self.revisar(faltan=["threadirqs"])["nucleo"]["arreglo"], "")
            self.assertEqual(self.como(activo=False, rapido=False)["energia"], "igual")
            self.assertEqual(self.como(hilo=None)["tiempo_real"], "mal")
            self.assertEqual(self.como(hilo=(True, 20))["tiempo_real"], "aviso")

    def test_una_salida_hdmi_no_es_una_interfaz(self):
        self.assertEqual([(i["nombre"], i["salida"]) for i in estudio.interfaces(self.INTERNA)], [("Audio interno", False)])

    def test_los_textos_caben(self):
        frases, titulos = [], []
        for idioma in ("es_MX.UTF-8", "en_US.UTF-8"):
            # El idioma se elige al arrancar cada programa: se pregunta en otro proceso.
            guion = ("import json, sys; sys.path.insert(0, sys.argv[1]); from unittest import mock; from andromeda import estudio, estudio_prueba as p; f = [];\n"
                     "from pathlib import Path\n"
                     "for virtual, faltan, hilo, rapido, bateria in ((0, [], (1, 60), 1, 0), (1, ['x'], (0, 0), 0, 1), (0, ['x'], (1, 20), None, 1), (0, [], None, 0, 0)):\n"
                     "    for activo in (True, False):\n"
                     "        with mock.patch.multiple(estudio, maquina_virtual=lambda: virtual, argumentos=lambda: ['x'], argumentos_que_faltan=lambda l=None: faltan, hilo_de_audio=lambda: hilo, procesador_al_maximo=lambda: rapido, con_bateria=lambda: bateria, ruta_reinicio=lambda: Path('/no')):\n"
                     "            f += [[q['nombre'], q['texto']] for q in estudio.revisar(activo, [])]\n"
                     "g = [p.conclusion(r, v) for r, v in (({128: 0, 64: 0}, 0), ({128: 0, 64: 3}, 0), ({128: 2, 256: 0}, 0), ({128: 2, 256: 1, 512: 0}, 0), ({128: 2, 256: 1, 512: 5}, 0), ({1024: 0}, 1))]\n"
                     "print(json.dumps({'puntos': f, 'fin': [[c['titulo'], c['texto']] for c in g]}))")
            datos = json.loads(subprocess.run([sys.executable, "-B", "-c", guion, os.environ["ANDROMEDA_PYTHON"]], check=True, text=True,
                                              capture_output=True, env={**os.environ, "LANG": idioma, "LC_ALL": "", "LC_MESSAGES": "", "LANGUAGE": ""}).stdout)
            frases += [texto for _, texto in datos["puntos"] + datos["fin"]]
            titulos += [titulo for titulo, _ in datos["fin"]]
            self.assertTrue(all(len(nombre) <= 11 for nombre, _ in datos["puntos"]), datos["puntos"])
        self.assertTrue(any("ready" in x.lower() for x in titulos) and any("listo" in x.lower() for x in titulos))
        self.assertLessEqual(max(map(len, frases)), 104, max(frases, key=len))
        self.assertLessEqual(max(map(len, titulos)), 28, max(titulos, key=len))


class Ajustes(unittest.TestCase):
    def test_el_buffer_se_recuerda_y_no_acepta_cualquiera(self):
        with CasaDePrueba():
            self.assertEqual(estudio.ajustes()["buffer"], 128)
            estudio.guardar_buffer(256)
            self.assertEqual(estudio.ajustes()["buffer"], 256)
            estudio.ruta_config().write_text('{"buffer": 7}')
            self.assertEqual(estudio.ajustes()["buffer"], 128)
            estudio.ruta_config().write_text("roto")
            self.assertEqual(estudio.ajustes()["buffer"], 128)

    def test_los_argumentos_de_arranque(self):
        with mock.patch.object(estudio, "ARGUMENTOS", RAIZ / "usr/lib/bootc/kargs.d/20-andromeda-estudio.toml"):
            with mock.patch("platform.machine", lambda: "x86_64"):
                self.assertEqual(estudio.argumentos(), ["preempt=full", "threadirqs"])
                self.assertEqual(estudio.argumentos_que_faltan("quiet preempt=full rhgb"), ["threadirqs"])
                self.assertEqual(estudio.argumentos_que_faltan("threadirqs quiet preempt=full"), [])
            with mock.patch("platform.machine", lambda: "aarch64"):
                self.assertEqual(estudio.argumentos(), [])

    def test_milisegundos(self):
        self.assertEqual([estudio.milisegundos(b) for b in estudio.BUFFERS], [1.3, 2.7, 5.3, 10.7])

    def test_la_prueba_no_cuenta_como_grabar(self):
        self.assertIn("andromeda-prueba", ocupado.SIN_GRABAR)


# ── De punta a punta ─────────────────────────────────────────────────────────
PLASMA = '''
import sys, dbus, dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
DBusGMainLoop(set_as_default=True)
bus = dbus.SessionBus()
def anotar(que, nombre): print(que, nombre, flush=True)
def pide(nombre, quien):
    anotar("pide", nombre)
    guarda = []
    guarda.append(bus.watch_name_owner(quien, lambda d: None if d else (anotar("suelta", nombre), guarda[0].cancel())))
    return dbus.UInt32(7)
N, S, P, E = "org.freedesktop.Notifications", "org.freedesktop.ScreenSaver", "org.freedesktop.PowerManagement.Inhibit", "org.freedesktop.UPower.PowerProfiles"
class Avisos(dbus.service.Object):
    @dbus.service.method(N, in_signature="ssa{sv}", out_signature="u", sender_keyword="quien")
    def Inhibit(self, app, motivo, datos, quien=None): return pide("avisos", quien)
class Pantalla(dbus.service.Object):
    @dbus.service.method(S, in_signature="ss", out_signature="u", sender_keyword="quien")
    def Inhibit(self, app, motivo, quien=None): return pide("bloqueo", quien)
class Suspension(dbus.service.Object):
    @dbus.service.method(P, in_signature="ss", out_signature="u", sender_keyword="quien")
    def Inhibit(self, app, motivo, quien=None): return pide("suspension", quien)
class Energia(dbus.service.Object):
    @dbus.service.method(E, in_signature="sss", out_signature="u", sender_keyword="quien")
    def HoldProfile(self, perfil, motivo, app, quien=None):
        assert perfil == "performance"
        return pide("energia", quien)
vivos = [Avisos(dbus.service.BusName(N, bus), "/org/freedesktop/Notifications"), Pantalla(dbus.service.BusName(S, bus), "/org/freedesktop/ScreenSaver"),
         Suspension(dbus.service.BusName(P, bus), "/org/freedesktop/PowerManagement/Inhibit"), Energia(dbus.service.BusName(E, bus), "/org/freedesktop/UPower/PowerProfiles")]
anotar("listo", "plasma")
GLib.MainLoop().run()
'''

FINGIDOS = {
    # El ajuste vivo de PipeWire es un archivo.
    "pw-metadata": '''#!/bin/sh
if [ -n "$5" ]; then echo "$5" > "$FINGIDO/cuadro"; else echo "update: id:0 key:'clock.force-quantum' value:'$(cat "$FINGIDO/cuadro")' type:''"; fi
''',
    # Cada cuadro, un cuarto de segundo. Por debajo del mínimo del equipo, un corte por cuadro.
    "pw-top": '''#!/bin/sh
e=5
while :; do
  q=$(cat "$FINGIDO/cuadro"); [ "$q" -gt 0 ] || q=1024
  [ "$q" -lt "$(cat "$FINGIDO/aguanta")" ] && e=$((e + 1))
  printf '%s\\n' "S   ID  QUANT   RATE    WAIT    BUSY   W/Q   B/Q  ERR FORMAT           NAME "
  printf 'R   43 %6d  48000 147.1us  23.4us  0.25  0.00 %4d     F32P 2 48000 alsa_input.usb\\n' "$q" "$e"
  printf 'R   58      0      0  11.2us   8.8us  0.00  0.24 %4d         F32P 2 0  + gx_head_amp\\n' "$e"
  sleep 0.25
done
''',
    "pw-dump": '''#!/bin/sh
echo '[{"id":1,"info":{"props":{"device.bus":"usb","device.description":"Scarlett 2i2 USB"}}},{"id":2,"info":{"props":{"media.class":"Audio/Source","device.id":1,"node.name":"alsa_input.usb"}}}]'
''',
    # El actualizador está corriendo la primera vez que se pregunta.
    "systemctl": '''#!/bin/sh
echo "$*" >> "$FINGIDO/systemctl"
case "$*" in *is-active*) cat "$FINGIDO/actualizador" ;; esac
''',
    "pipewire": "#!/bin/sh\nexec sleep 60\n",
    "cyclictest": "#!/bin/sh\ntrap 'echo \"T: 0 Max:    41\"; echo \"T: 1 Max:    38\"; exit 0' INT\nwhile :; do sleep 0.1; done\n",
}


def espera(que, segundos=15):
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        valor = que()
        if valor:
            return valor
        time.sleep(0.05)
    raise AssertionError("se acabó el tiempo")


@unittest.skipUnless(dbus and shutil.which("dbus-daemon") and shutil.which("stdbuf"), "hacen falta python3-dbus, dbus-daemon y stdbuf")
class DePuntaAPunta(unittest.TestCase):
    def setUp(self):
        self.casa = CasaDePrueba()
        self.casa.__enter__()
        self.addCleanup(self.casa.__exit__)
        carpeta = tempfile.TemporaryDirectory(prefix="andromeda-estudio-")
        self.addCleanup(carpeta.cleanup)
        self.fingido = Path(carpeta.name)
        for nombre, guion in FINGIDOS.items():
            (self.fingido / nombre).write_text(guion)
            (self.fingido / nombre).chmod(0o755)
        for nombre, valor in {"cuadro": "0", "aguanta": "64", "actualizador": "inactive"}.items():
            (self.fingido / nombre).write_text(valor + "\n")
        bus = subprocess.Popen(["dbus-daemon", "--session", "--nofork", "--print-address=1"], stdout=subprocess.PIPE, text=True)
        self.addCleanup(lambda: (bus.terminate(), bus.wait(), bus.stdout.close()))
        direccion = bus.stdout.readline().strip()
        self.marca = Path(os.environ["XDG_RUNTIME_DIR"]) / "andromeda-estudio"
        self.entorno = mock.patch.dict(os.environ, {
            "FINGIDO": str(self.fingido), "PATH": f"{self.fingido}:{os.environ['PATH']}", "ANDROMEDA_VIRTUAL": "0",
            "DBUS_SESSION_BUS_ADDRESS": direccion, "DBUS_SYSTEM_BUS_ADDRESS": direccion, "RUNTIME_DIRECTORY": str(self.marca)})
        self.entorno.start()
        self.addCleanup(self.entorno.stop)
        self.diario = self.fingido / "plasma"
        with open(self.diario, "w") as salida:
            plasma = subprocess.Popen([sys.executable, "-B", "-c", PLASMA], stdout=salida)
        self.addCleanup(lambda: (plasma.terminate(), plasma.wait()))
        espera(lambda: "listo" in self.diario.read_text())

    def cuadro(self):
        return (self.fingido / "cuadro").read_text().strip()

    def estado(self):
        return comun.leer_json(estudio.ruta_estado()) or {}

    def encender(self):
        servicio = subprocess.Popen([sys.executable, "-B", str(RAIZ / "usr/bin/andromeda-estudio"), "servir"], stderr=subprocess.DEVNULL)
        self.addCleanup(lambda: servicio.poll() is None and (servicio.kill(), servicio.wait()))
        espera(lambda: self.estado().get("puesto") and all(v for k, v in self.estado()["puesto"].items() if k != "despierto"))
        return servicio

    def soltar(self):
        """Lo que systemd corre siempre al terminar el servicio (ExecStopPost)."""
        subprocess.run([sys.executable, "-B", str(RAIZ / "usr/bin/andromeda-estudio"), "soltar"], check=True)

    def test_enciende_cuenta_y_lo_devuelve_todo(self):
        servicio = self.encender()
        self.assertEqual(self.cuadro(), "128")
        self.assertTrue((self.marca / "activo").exists())
        espera(lambda: self.estado().get("racha", 0) >= 2 and self.estado().get("interfaz"))
        e = self.estado()
        self.assertEqual((e["activo"], e["buffer"], e["ms"], e["carga"], e["cortes"], e["interfaz"]), (True, 128, 2.7, 25, 0, "Scarlett 2i2 USB"))

        # El equipo deja de aguantar 128: cuenta los cortes y dice quién llegó tarde.
        (self.fingido / "aguanta").write_text("256\n")
        espera(lambda: self.estado().get("cortes", 0) >= 2)
        e = self.estado()
        self.assertEqual((e["culpable"], e["racha"]), ("gx_head_amp", 0))
        self.assertGreater(e["record"], 0)

        # Subir el buffer sin apagar: los cortes se acaban.
        remoto = dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"]).get_object(estudio.NOMBRE_BUS, estudio.OBJETO)
        self.assertEqual(json.loads(remoto.Buffer(256, dbus_interface=estudio.NOMBRE_BUS))["pedido"], 256)
        remoto.Buffer(100, dbus_interface=estudio.NOMBRE_BUS)         # no existe ese tamaño: no hace nada
        self.assertEqual(self.cuadro(), "256")
        espera(lambda: self.estado().get("racha", 0) >= 2)

        # Con la prueba de sonido corriendo, sus cortes no van a tu cuenta.
        comun.escribir_json(estudio.ruta_prueba(), {})
        time.sleep(0.6)
        antes = self.estado()["cortes"]
        (self.fingido / "aguanta").write_text("512\n")
        time.sleep(1.5)
        self.assertEqual(self.estado()["cortes"], antes)

        servicio.send_signal(signal.SIGTERM)
        servicio.wait(10)
        self.soltar()
        self.assertEqual(self.cuadro(), "0")
        self.assertFalse(estudio.ruta_estado().exists() or (self.marca / "activo").exists())
        espera(lambda: self.diario.read_text().count("suelta") == 4)
        self.assertGreaterEqual(comun.leer_json(comun.carpeta_estado() / "estudio.json")["racha"], 2)
        self.assertNotIn("start", (self.fingido / "systemctl").read_text().replace("is-active", ""))

    def test_si_se_muere_de_golpe_tambien_lo_devuelve(self):
        (self.fingido / "cuadro").write_text("2048\n")                # alguien ya había fijado otro
        servicio = self.encender()
        self.assertEqual(self.cuadro(), "128")
        servicio.kill()
        servicio.wait(10)
        self.soltar()
        self.assertEqual(self.cuadro(), "2048")
        self.assertFalse(estudio.ruta_estado().exists() or (self.marca / "activo").exists())
        espera(lambda: sorted(x.split()[1] for x in self.diario.read_text().splitlines() if x.startswith("suelta"))
               == ["avisos", "bloqueo", "energia", "suspension"])

    def test_la_actualizacion_que_detuvo_la_retoma(self):
        (self.fingido / "actualizador").write_text("active\n")
        servicio = self.encender()
        ordenes = (self.fingido / "systemctl").read_text()
        self.assertIn("--no-ask-password stop --no-block uupd.service", ordenes)
        self.assertNotIn(" start ", ordenes)
        servicio.terminate()
        servicio.wait(10)
        self.soltar()
        self.assertIn("--no-ask-password start --no-block uupd.service", (self.fingido / "systemctl").read_text())

    def test_la_prueba_de_sonido_encuentra_el_tamano(self):
        (self.fingido / "aguanta").write_text("256\n")                # con 128 se corta; con 256, no
        avances = []
        from andromeda import estudio_servicio
        with mock.patch.object(estudio_prueba, "ACOMODO", 1), mock.patch.object(estudio, "_virtual", False):
            r = estudio_prueba.probar(lambda b: estudio_servicio.metadatos("clock.force-quantum", b), 1, avances.append)
        self.assertEqual([(p["buffer"], p["cortes"] > 0) for p in r["escalones"]], [(128, True), (256, False)])
        self.assertEqual((r["veredicto"], r["recomendado"], r["retraso_us"]), ("holgado", 256, 41))
        self.assertEqual([a["buffer"] for a in avances], [128, 128, 256, 256])


if __name__ == "__main__":
    unittest.main()
