"""Con qué teclado se escribe en una cabina: el agente, siempre con el de EE. UU.; la persona, mientras tiene el control,
con el que usa en su escritorio.

El KWin es de mentira, pero se entera como el de verdad: lee sus ajustes solo cuando le llega el aviso de KConfig. Con el
KWin de verdad y teclas físicas, en la máquina virtual (pruebas/arranque)."""

import io
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from apoyo import CasaDePrueba
from escritorio import espera
from test_taller import ConServicio

try:
    import dbus

    from andromeda import cabina_servicio, ei, teclado
except ImportError:                      # sin python3-dbus
    dbus = None

LATAM = "[Layout]\nLayoutList=latam,us\nVariantList=,\nUse=true\n"

# Con «roto» no puede, como el de verdad con una distribución que no existe: se queda con la de fábrica.
KWIN = '''
import configparser, os, sys, dbus, dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
DBusGMainLoop(set_as_default=True)
N = "org.kde.KeyboardLayouts"
def ajuste(archivo, grupo, clave):
    ini = configparser.RawConfigParser(strict=False)
    ini.optionxform = str
    ini.read(os.path.join(sys.argv[1], archivo))
    return ini.get(grupo, clave, fallback="")
class Teclado(dbus.service.Object):
    cual, veces, tiene, pegajosas = 0, 0, ["us"], ""
    def lee(self, cambios, path):
        if path == "/kaccessrc" and "Keyboard" in cambios:
            self.pegajosas = ajuste("kaccessrc", "Keyboard", "StickyKeys")
        elif path == "/kxkbrc" and "Layout" in cambios:
            pide = ajuste("kxkbrc", "Layout", "LayoutList").split(",")
            self.tiene, self.cual, self.veces = pide if "roto" not in pide else [""], 0, self.veces + 1
    @dbus.service.method(N, out_signature="a(sss)")
    def getLayoutsList(self): return [(x, "", x) for x in self.tiene]
    @dbus.service.method(N, out_signature="u")
    def getLayout(self): return self.cual
    @dbus.service.method(N, in_signature="u", out_signature="b")
    def setLayout(self, cual):
        if cual < len(self.tiene): self.cual = int(cual)
        return cual < len(self.tiene)
    @dbus.service.method("org.prueba", out_signature="(asuus)")
    def Todo(self): return self.tiene, self.cual, self.veces, self.pegajosas
bus = dbus.SessionBus()
suyo = Teclado(dbus.service.BusName("org.kde.keyboard", bus), "/Layouts")
if os.path.exists(os.path.join(sys.argv[1], "kxkbrc")):
    suyo.lee({"Layout": []}, "/kxkbrc")
    suyo.veces = 0
bus.add_signal_receiver(suyo.lee, "ConfigChanged", "org.kde.kconfig.notify", path_keyword="path")
print("{}", flush=True)
GLib.MainLoop().run()
'''


class KWinDeMentira:
    def __init__(self, prueba, config):
        demonio = subprocess.Popen(["dbus-daemon", "--session", "--nofork", "--print-address=1"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        prueba.addCleanup(lambda: (demonio.terminate(), demonio.wait(), demonio.stdout.close()))
        self.direccion = demonio.stdout.readline().strip()
        self.proceso = subprocess.Popen([sys.executable, "-B", "-c", KWIN, str(config)], env={**os.environ, "DBUS_SESSION_BUS_ADDRESS": self.direccion}, stdout=subprocess.PIPE, text=True)
        prueba.addCleanup(lambda: (self.proceso.kill(), self.proceso.wait(), self.proceso.stdout.close()))
        self.proceso.stdout.readline()
        self.bus = dbus.bus.BusConnection(self.direccion, mainloop=dbus.mainloop.NULL_MAIN_LOOP)
        prueba.addCleanup(self.bus.close)

    def pedir(self, que, *datos, interfaz="org.kde.KeyboardLayouts"):
        return getattr(dbus.Interface(self.bus.get_object("org.kde.keyboard", "/Layouts", introspect=False), interfaz), que)(*datos)

    @property
    def tiene(self):
        """(distribuciones, cuál está puesta)"""
        cuales, cual, _, _ = self.pedir("Todo", interfaz="org.prueba")
        return ",".join(cuales), int(cual)

    @property
    def veces(self):
        return int(self.pedir("Todo", interfaz="org.prueba")[2])

    @property
    def pegajosas(self):
        return str(self.pedir("Todo", interfaz="org.prueba")[3])


class ManosDeMentira:
    """Apunta lo que se aprieta. Bloq Mayús y Bloq Num se traban al apretarlas."""

    def __init__(self):
        self.apretadas, self.diario, self.teclados, self.trabadas, self.llega = [], [], 1, 0, True

    def tecla(self, codigo, abajo):
        self.diario.append((codigo, abajo))
        (self.apretadas.append if abajo else self.apretadas.remove)(codigo)
        if abajo:
            self.trabadas ^= {58: 2, 69: 16}.get(codigo, 0)

    def texto(self, letras):
        self.diario.append(letras)

    def esperar_teclado(self, antes, segundos=2.0):
        self.teclados += self.llega
        return self.teclados > antes

    def boton(self, codigo, abajo):
        self.diario.append((codigo, abajo))

    def atender(self):
        pass


@unittest.skipUnless(dbus, "hace falta python3-dbus")
class LoQueUsaLaPersona(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        self.config = casa.__enter__() / ".config"
        self.addCleanup(casa.__exit__)
        self.sistema = self.config.parent / "sistema"
        for carpeta in (self.config, self.sistema):
            carpeta.mkdir()
        ambiente = mock.patch.dict(os.environ, {"XDG_CONFIG_DIRS": f"/no/existe:{self.sistema}"})
        ambiente.start()
        self.addCleanup(ambiente.stop)
        for que in ("LAYOUT", "VARIANT", "OPTIONS"):
            os.environ.pop(f"XKB_DEFAULT_{que}", None)

    def test_lo_que_escogio_en_preferencias(self):
        os.environ["XKB_DEFAULT_LAYOUT"], os.environ["XKB_DEFAULT_OPTIONS"] = "de", "caps:escape"
        (self.config / "kxkbrc").write_text("[$Version]\nupdate_info=x\n\n[Layout]\nDisplayNames=,\nLayoutList=latam,us\nLayoutLoopCount=-1\nModel=pc105\nOptions=ctrl:nocaps,compose:ralt\n"
                                            "ResetOldOptions=true\nVariantList=nodeadkeys,\n\n[Otro]\nLayoutList=xx\n")
        self.assertEqual(teclado.de_la_persona(), teclado.ajustes("latam,us", "nodeadkeys,", "ctrl:nocaps,compose:ralt", "pc105"))
        # Sin «ResetOldOptions», KWin no mira las opciones de ese archivo: valen las del sistema.
        (self.config / "kxkbrc").write_text("[Layout]\nLayoutList=es\nOptions=ctrl:nocaps\n")
        self.assertEqual(teclado.de_la_persona(), teclado.ajustes("es", "", "caps:escape"))

    def test_si_no_ha_escogido_vale_el_del_sistema(self):
        self.assertEqual(teclado.de_la_persona(), teclado.ajustes("us"), "nadie ha dicho nada")
        os.environ["XKB_DEFAULT_LAYOUT"], os.environ["XKB_DEFAULT_VARIANT"] = "es", "cat"
        self.assertEqual(teclado.de_la_persona(), teclado.ajustes("es", "cat"))
        (self.config / "kxkbrc").write_text("[Layout]\nVariantList=nodeadkeys\nLayoutList=\n")
        self.assertEqual(teclado.de_la_persona(), teclado.ajustes("es", "cat"), "una variante sin distribución no cuenta")

    def test_lo_suyo_va_sobre_lo_que_trae_el_sistema(self):
        (self.sistema / "kxkbrc").write_text("[Layout][$i]\nLayoutList[$i]=us\nModel=evdev\n")
        self.assertEqual(teclado.de_la_persona(), teclado.ajustes("us", modelo="evdev"))
        (self.config / "kxkbrc").write_text("[Layout]\nLayoutList=latam\n")
        self.assertEqual(teclado.de_la_persona(), teclado.ajustes("latam", modelo="evdev"))
        os.environ["XKB_DEFAULT_LAYOUT"] = "es"
        (self.config / "kxkbrc").write_text("[Layout]\nLayoutList[$d]\n")
        self.assertEqual(teclado.de_la_persona(), teclado.ajustes("es", modelo="evdev"), "la quitó: vuelve a mandar la del sistema")

    def test_no_le_deja_nada_a_la_suerte(self):
        """Lo que la cabina no diga, su KWin lo toma de la sesión de la persona: al agente se le colarían sus opciones."""
        dice = teclado._leer(self.guardar(teclado.DE_LA_CABINA), "Layout")
        self.assertEqual({k: dice[k] for k in ("LayoutList", "VariantList", "ResetOldOptions", "Options")}, {"LayoutList": "us", "VariantList": "altgr-intl", "ResetOldOptions": "true", "Options": ""})

    def guardar(self, texto):
        (self.config / "algo").write_text(texto)
        return self.config / "algo"

    def test_las_teclas_pegajosas_solo_si_las_usa(self):
        self.assertEqual(teclado.pegajosas(), teclado.SUELTAS)
        (self.config / "kaccessrc").write_text("[Keyboard]\nStickyKeys=false\nStickyKeysLatch=true\n")
        self.assertEqual(teclado.pegajosas(), teclado.SUELTAS)
        (self.config / "kaccessrc").write_text("[Keyboard]\nSlowKeys=true\nStickyKeys=true\nStickyKeysAutoOff=true\n")
        self.assertEqual(teclado.pegajosas(), "[Keyboard]\nStickyKeys=true\nStickyKeysAutoOff=true\n", "las lentas ya se las filtró su escritorio")

    def test_sus_luces(self):
        luces = self.config / "luces"

        def pon(**cuales):
            shutil.rmtree(luces, ignore_errors=True)
            for nombre, valor in cuales.items():
                (luces / nombre.replace("__", "::")).mkdir(parents=True)
                (luces / nombre.replace("__", "::") / "brightness").write_text(f"{valor}\n")
        with mock.patch.object(teclado, "LUCES", str(luces)):
            self.assertEqual(teclado.luces(), {teclado.MAYUS: None, teclado.NUM: None}, "sin luces no se sabe")
            pon(input3__capslock=0, input3__numlock=1, input9__numlock=1, input3__scrolllock=1)
            self.assertEqual(teclado.luces(), {teclado.MAYUS: False, teclado.NUM: True})
            pon(input3__capslock=1, input9__capslock=0)
            self.assertIsNone(teclado.luces()[teclado.MAYUS], "si dos teclados no coinciden, no se adivina")
            pon(input3__capslock=1, input3__numlock=1)
            self.assertEqual(teclado.luces("Options=grp_led:caps,compose:ralt"), {teclado.MAYUS: None, teclado.NUM: True}, "esa luz dice qué distribución está puesta")


@unittest.skipUnless(dbus and shutil.which("dbus-daemon"), "hacen falta python3-dbus y dbus-daemon")
class ElDeLaCabina(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory(prefix="andromeda-prueba-")
        self.addCleanup(carpeta.cleanup)
        self.config, self.manos = Path(carpeta.name), ManosDeMentira()
        self.kwin = KWinDeMentira(self, self.config)
        self.teclado = teclado.Teclado(self.kwin.direccion, self.config)
        self.latam = teclado.ajustes("latam,us", ",")

    def test_se_presta_y_se_devuelve(self):
        with CasaDePrueba():
            self.teclado.estrenar()
        self.assertEqual((self.config / "kxkbrc").read_text(), teclado.DE_LA_CABINA)
        self.assertFalse(self.teclado.prestado)
        self.teclado.poner(self.manos, self.latam, 1, "[Keyboard]\nStickyKeys=true\n")
        self.assertEqual((self.kwin.tiene, self.kwin.pegajosas, self.teclado.prestado), (("latam,us", 1), "true", True))
        self.teclado.poner(self.manos)
        self.assertEqual((self.kwin.tiene, self.kwin.pegajosas, self.teclado.prestado), (("us", 0), "false", False))

    def test_no_se_cambia_de_mas(self):
        self.teclado.poner(self.manos)
        self.assertEqual(self.kwin.veces, 0, "ya era el suyo")
        self.teclado.poner(self.manos, self.latam)
        self.teclado.poner(self.manos, self.latam, 1)
        self.assertEqual((self.kwin.tiene, self.kwin.veces), (("latam,us", 1), 1), "pasar a la otra de la lista no la vuelve a cargar")

    def test_si_no_se_puede_se_sabe_y_se_vuelve_a_intentar(self):
        with self.assertRaises(RuntimeError):
            self.teclado.poner(self.manos, teclado.ajustes("roto"))
        self.assertTrue(self.teclado.prestado)
        self.manos.llega = False                                         # la acepta, pero no da el teclado nuevo
        with self.assertRaises(RuntimeError):
            self.teclado.poner(self.manos)
        self.assertTrue(self.teclado.prestado)
        self.manos.llega = True
        self.teclado.poner(self.manos)
        self.assertEqual((self.kwin.tiene, self.teclado.prestado), (("us", 0), False))

    def test_la_distribucion_que_se_hizo_la_persona(self):
        with CasaDePrueba() as casa:
            (casa / ".config/xkb/symbols").mkdir(parents=True)
            self.teclado.estrenar()
            self.assertEqual((self.config / "xkb").resolve(), (casa / ".config/xkb").resolve())

    def test_se_traba_solo_lo_que_haga_falta(self):
        teclado.trabar(self.manos, {teclado.MAYUS: None, teclado.NUM: True})
        teclado.trabar(self.manos, {teclado.MAYUS: False, teclado.NUM: True})
        self.assertEqual((self.manos.diario, self.manos.trabadas), ([(69, True), (69, False)], 16))
        teclado.trabar(self.manos, {teclado.MAYUS: True, teclado.NUM: False})
        self.assertEqual(self.manos.trabadas, 2)


@unittest.skipUnless(dbus and shutil.which("dbus-daemon"), "hacen falta python3-dbus y dbus-daemon")
class AlTomarElControl(ConServicio):
    """El servicio de verdad, entre el escritorio de la persona y el de la cabina."""

    def setUp(self):
        super().setUp()
        (self.casa / ".config").mkdir(exist_ok=True)
        (self.casa / ".config/kxkbrc").write_text(LATAM)
        self.persona = KWinDeMentira(self, self.casa / ".config")
        config = self.casa / "config-cabina"
        config.mkdir()
        self.kwin = KWinDeMentira(self, config)
        self.s.teclado, self.s.manos = teclado.Teclado(self.kwin.direccion, config), ManosDeMentira()
        for donde, que, falso in ((os.environ, "DBUS_SESSION_BUS_ADDRESS", self.persona.direccion), (teclado.__dict__, "LUCES", str(self.casa / "sin luces"))):
            parche = mock.patch.dict(donde, {que: falso})
            parche.start()
            self.addCleanup(parche.stop)
        self.dice = io.StringIO()                                        # lo que iría al diario
        callado = redirect_stdout(self.dice)
        callado.__enter__()
        self.addCleanup(callado.__exit__, None, None, None)

    @property
    def m(self):
        return self.s.manos

    def test_cada_quien_escribe_con_el_suyo(self):
        self.persona.pedir("setLayout", dbus.UInt32(1))
        self.s.poner_control("persona")
        self.assertEqual(self.kwin.tiene, ("latam,us", 1), "y en la que tiene puesta")
        self.s.Tecla(dbus.Int32(39), True)
        self.s.poner_control("agente")
        self.assertEqual((self.kwin.tiene, self.m.apretadas, self.dice.getvalue()), (("us", 0), [], ""), "lo que dejó apretado se suelta")
        self.s.Tecla(dbus.Int32(39), True)
        self.assertEqual(self.m.apretadas, [], "sin el control, sus teclas no entran")
        self.assertTrue(self.s.ejecutar({"hacer": "tecla", "tecla": "ctrl+a"})["listo"])

    def test_si_cambia_de_distribucion_a_media_sesion(self):
        self.persona.pedir("setLayout", dbus.UInt32(1))
        self.s.cambio_tu_teclado(dbus.UInt32(1))
        self.assertEqual(self.kwin.tiene, ("us", 0), "sin el control, no importa")
        self.s.poner_control("persona")
        self.persona.pedir("setLayout", dbus.UInt32(0))
        self.s.cambio_tu_teclado(dbus.UInt32(0))
        self.assertEqual(self.kwin.tiene, ("latam,us", 0))
        (self.casa / ".config/kxkbrc").write_text("[Layout]\nLayoutList=es\n")
        self.s.cambio_tu_teclado()
        self.assertEqual(self.kwin.tiene, ("es", 0))

    def test_bloq_mayus_va_y_no_se_queda(self):
        with mock.patch.object(teclado, "luces", lambda _: {teclado.MAYUS: True, teclado.NUM: True}):
            self.s.poner_control("persona")
        self.assertEqual(self.m.trabadas, 2 | 16)
        self.s.poner_control("agente")
        self.assertEqual(self.m.trabadas, 0)

    def test_con_el_de_la_persona_el_agente_no_toca_una_tecla(self):
        """En un teclado francés, su «ctrl+a» cerraría la app."""
        self.s.poner_control("persona")
        self.m.llega = False                                             # el suyo no regresa
        self.s.poner_control("agente")
        self.assertEqual(self.s.control, "agente", "el control sí se devuelve")
        self.m.diario.clear()
        for pedido in ({"hacer": "tecla", "tecla": "ctrl+a"}, {"hacer": "escribir", "texto": "hola\n"}, {"hacer": "clic", "teclas": "ctrl"}):
            with self.assertRaises(cabina_servicio.Interrumpida):
                self.s.ejecutar(pedido)
        self.assertEqual(self.m.diario, [])
        self.assertIn("sin devolver el teclado", self.dice.getvalue())
        self.m.llega = True
        self.s.ejecutar({"hacer": "tecla", "tecla": "ctrl+a"})
        self.assertEqual((self.kwin.tiene, [c for c, abajo in self.m.diario if abajo]), (("us", 0), [29, 30]))

    def test_antes_de_cambiarlo_el_agente_suelta_lo_que_tenga(self):
        """A una app no le gusta que le cambien el teclado con una tecla apretada."""
        visto, poner = [], self.s.teclado.poner

        def mira(*a, **k):
            visto.append(list(self.m.apretadas))
            poner(*a, **k)
        self.s.teclado.poner = mira
        apretado, sigue = threading.Event(), threading.Event()

        def agente():
            self.s.con_teclas("ctrl+shift", lambda: (apretado.set(), sigue.wait(10)))
        hilo = threading.Thread(target=agente)
        hilo.start()
        apretado.wait(10)
        toma = threading.Thread(target=self.s.poner_control, args=("persona",))
        toma.start()
        espera(lambda: self.s.control == "persona")
        time.sleep(0.1)
        self.assertEqual((visto, self.m.apretadas), ([], [29, 42]), "espera su turno")
        sigue.set()
        toma.join(10)
        hilo.join(10)
        self.assertEqual((visto, self.kwin.tiene), ([[]], ("latam,us", 0)))

    def test_una_tecla_a_media_mudanza_no_se_queda_apretada(self):
        self.s.poner_control("persona")
        devolver, mudando = self.s.devolver_teclado, threading.Event()

        def despacio():
            quedo = devolver()
            mudando.set()                                                # ya es el de la cabina, y el control todavía es tuyo
            time.sleep(0.2)
            return quedo
        self.s.devolver_teclado = despacio
        suelta = threading.Thread(target=self.s.poner_control, args=("agente",))         # desde la sala de control, en otro hilo
        suelta.start()
        mudando.wait(10)
        self.s.Tecla(dbus.Int32(30), True)
        self.s.Boton(dbus.Int32(1), True)
        suelta.join(10)
        self.assertEqual((self.m.apretadas, self.s.pulsado), ([], set()))

    def test_al_irse_a_otra_ventana_nada_se_queda_apretado(self):
        """Con Alt + Tab, su ventana se entera del Alt que baja, pero no del que sube."""
        self.s.Atento(False)
        self.s.Atento(True)
        self.assertEqual((self.m.diario, self.kwin.veces), ([], 0), "sin el control, no importa")
        self.s.poner_control("persona")
        self.s.Boton(dbus.Int32(1), True)
        self.s.Tecla(dbus.Int32(56), True)
        self.m.diario.clear()
        self.s.Atento(False)
        self.assertEqual((self.m.apretadas, self.s.pulsado), ([], set()))
        self.assertEqual(self.m.diario[:2], [(29, True), (29, False)], "con un toque de Ctrl, para que ese Alt no abra el menú de la app")
        self.persona.pedir("setLayout", dbus.UInt32(1))
        with mock.patch.object(teclado, "luces", lambda _: {teclado.MAYUS: True, teclado.NUM: None}):
            self.s.Atento(True)
        self.assertEqual((self.kwin.tiene, self.m.trabadas), (("latam,us", 1), 2), "al volver, como lo traiga")

    def test_sin_escritorio_el_control_es_tuyo_igual(self):
        self.kwin.proceso.kill()
        self.kwin.proceso.wait()
        self.assertEqual(self.s.poner_control("persona"), {"listo": True, "control": "persona"})
        self.s.Tecla(dbus.Int32(30), True)
        self.assertEqual(self.m.apretadas, [30])
        self.assertIn("sin prestar el teclado", self.dice.getvalue())

    def test_las_apps_de_gtk_ponen_los_acentos(self):
        """GTK 4 se los deja al método de entrada, y en la cabina no hay."""
        self.assertIn("--setenv GTK_IM_MODULE simple", " ".join(self.args))


@unittest.skipUnless(dbus, "hace falta python3-dbus")
class ElTecladoNuevo(unittest.TestCase):
    """KWin quita un teclado y da el otro unas milésimas después."""

    def manos(self, llega_en):
        lectura, escritura = os.pipe()
        self.addCleanup(lambda: (os.close(lectura), os.close(escritura)))
        m, desde = ei.Manos.__new__(ei.Manos), time.monotonic()
        m._candado, m._aparatos, m._viva, m._ei, m.teclados = threading.RLock(), {ei.TEXTO: 5}, True, None, 1
        m._lib = mock.Mock(ei_get_fd=lambda _: lectura)

        def atender():
            if ei.TECLADO not in m._aparatos and time.monotonic() - desde > llega_en:
                m._aparatos[ei.TECLADO] = 7
                m.teclados += 1
        m.atender = atender
        return m

    def test_se_le_espera(self):
        m = self.manos(0.08)
        self.assertEqual(m._con(ei.TEXTO), 5, "lo que sí está no espera")
        self.assertEqual(m._con(ei.TECLADO), 7)
        self.assertTrue(self.manos(0.08).esperar_teclado(1))
        self.assertFalse(self.manos(9).esperar_teclado(1, 0.1))

    def test_si_no_llega_se_dice(self):
        with self.assertRaises(ei.SinManos):
            self.manos(9)._con(ei.TECLADO)
        m, antes = self.manos(9), time.monotonic()
        m._viva = False
        with self.assertRaises(ei.SinManos):
            m._con(ei.TECLADO)
        self.assertLess(time.monotonic() - antes, 0.2, "si KWin colgó, no hay a quién esperar")


if __name__ == "__main__":
    unittest.main()
