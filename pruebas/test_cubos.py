"""El Cubo por fuera: cómo se viste cada cara, que un archivo raro no lo descomponga, y el servicio que lo
hace girar o dice que no hay quien."""

import json
import os
import re
import subprocess
import sys
import unittest

from apoyo import RAIZ, CasaDePrueba
from escritorio import Escritorio, dbus, espera

from andromeda import comun, cubo, cubos

EFECTO = RAIZ / "usr/share/kwin/effects/andromeda_cubo"

KWIN = '''
import sys, dbus, dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
DBusGMainLoop(set_as_default=True)
bus = dbus.SessionBus()
class Efectos(dbus.service.Object):
    tarda = int(sys.argv[2])                     # cuántas veces hay que preguntar antes de que se vea; -1, nunca
    @dbus.service.method("org.kde.kwin.Effects", in_signature="s", out_signature="b")
    def isEffectLoaded(self, cual): return cual == sys.argv[1]
    @dbus.service.method("org.freedesktop.DBus.Properties", in_signature="ss", out_signature="v")
    def Get(self, interfaz, cual):
        assert (interfaz, cual) == ("org.kde.kwin.Effects", "activeEffects")
        self.tarda -= 1
        return dbus.Array([sys.argv[1]] if self.tarda == -1 else [], signature="s")
class Atajos(dbus.service.Object):
    @dbus.service.method("org.kde.kglobalaccel.Component", in_signature="s", out_signature="")
    def invokeShortcut(self, cual): print("atajo", cual, flush=True)
vivos = [Efectos(dbus.service.BusName("org.kde.KWin", bus), "/Effects"), Atajos(dbus.service.BusName("org.kde.kglobalaccel", bus), "/component/kwin")]
print("listo", flush=True)
GLib.MainLoop().run()
'''


class ConCasa(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        self.casa = casa.__enter__()
        self.addCleanup(casa.__exit__)

    def cara(self, cual):
        return next(c for c in cubos.mirar()["cubos"][0]["caras"] if c["id"] == cual)


class Vestir(ConCasa):
    def test_de_fabrica(self):
        caras = cubos.mirar()["cubos"][0]["caras"]
        self.assertEqual([c["id"] for c in caras], list(cubo.CARAS), "en su lugar del dado")
        for c in caras:
            self.assertTrue(cubos.vale("luz", c["luz"]) and cubos.vale("marco", c["marco"]) and c["nombre"] and c["lema"] and len(c["efectos"]) == 3, c["id"])
            self.assertEqual(cubos.MARCOS[c["moldura"]], c["marco"])
        self.assertEqual(set(cubos.VESTIDOS), set(cubo.CARAS))
        self.assertEqual(set(cubos.LEMAS), set(cubo.CARAS))

    def test_solo_se_guarda_lo_que_cambiaste(self):
        cubos.vestir("papel", {"nombre": " Letras ", "marco": "laton", "luz": "#F3DCAE"})
        self.assertEqual(comun.leer_json(cubos.ruta_config()), {"vestidos": {"papel": {"nombre": "Letras", "marco": "laton"}}})
        self.assertEqual((self.cara("papel")["nombre"], self.cara("papel")["original"], self.cara("papel")["cambiada"]), ("Letras", "Papel", True))
        cubos.vestir("papel", {"nombre": "", "marco": None})
        self.assertEqual(comun.leer_json(cubos.ruta_config()), {})
        self.assertFalse(self.cara("papel")["cambiada"])

    def test_lo_que_no_vale_no_entra(self):
        for cambios in ({"luz": "rojo"}, {"luz": "#12345"}, {"marco": "oro"}, {"nombre": "x" * 40}, {"nombre": "a\nb"}, {"otra": "cosa"}, {"luz": 7}, "nada"):
            cubos.vestir("papel", cambios)
        cubos.vestir("cocina", {"marco": "laton"})
        self.assertEqual(comun.leer_json(cubos.ruta_config(), {}), {})

    def test_cambiar_de_lugar(self):
        cubos.cambiar_lugar("1", 0, 5)
        self.assertEqual([c["id"] for c in cubos.mirar()["cubos"][0]["caras"]], ["juegos", "consola", "torre", "fantasma", "papel", "escritorio"])
        cubos.cambiar_lugar("1", 0, 9)
        cubos.cambiar_lugar("7", 0, 1)
        cubos.cambiar_lugar("1", 5, 0)
        self.assertEqual(comun.leer_json(cubos.ruta_config()), {})

    def test_un_archivo_raro_no_lo_descompone(self):
        for raro in ([], "x", {"cubos": []}, {"cubos": [{"caras": ["papel"] * 6}]}, {"cubos": [{"caras": [*list(cubo.CARAS)[:5], "cocina"]}]}, {"cubos": 3, "vestidos": [1], "notas": "si"},
                     {"vestidos": {"papel": 4, "juegos": {"luz": 3, "marco": "oro"}, "x": {}}}):
            comun.escribir_json(cubos.ruta_config(), raro)
            self.assertEqual([c["id"] for c in cubos.mirar()["cubos"][0]["caras"]], list(cubo.CARAS), raro)
            self.assertFalse(any(c["cambiada"] for c in cubos.mirar()["cubos"][0]["caras"]), raro)


class Retratos(ConCasa):
    def test_el_tuyo_si_hay(self):
        self.assertRegex(self.cara("papel")["retrato"], r"^file:///usr/share/andromeda/caras/papel/retrato-es\.webp$")
        archivo = cubos.donde_retratar("papel")
        self.assertEqual(os.stat(os.path.dirname(archivo)).st_mode & 0o777, 0o700, "solo tú puedes verlos")
        open(archivo, "w").close()
        self.assertRegex(self.cara("papel")["retrato"], rf"^file://{re.escape(archivo)}\?\d+$")
        self.assertEqual(self.cara("escritorio")["retrato"], "", "el escritorio se ve en vivo")

    def test_phantom_no_deja_ninguno(self):
        self.assertEqual(cubos.donde_retratar("fantasma"), "")
        cubos.carpeta_retratos().mkdir(parents=True)
        (cubos.carpeta_retratos() / "fantasma.jpg").write_text("x")
        self.assertIn("/usr/share/andromeda/", self.cara("fantasma")["retrato"])

    def test_lo_que_dice_que_cambia_es_lo_que_cambia(self):
        self.assertIn(["desconecta", "Sin internet"], self.cara("papel")["efectos"])
        cubo.guardar("papel", {"internet": "normal", "avisos": True})
        self.assertEqual([e[0] for e in self.cara("papel")["efectos"]], ["avisos", "internet", "energia"])
        self.assertIn(["candado", "4 cerrojos puestos"], self.cara("fantasma")["efectos"])
        cubo.guardar("fantasma", {"abiertos": ["microfono", "camara", "usb"]})
        self.assertIn(["candado", "Un cerrojo puesto"], self.cara("fantasma")["efectos"])


class Girar(Escritorio):
    PROGRAMA = "usr/bin/andromeda-cubo"
    CARPETA = "andromeda-cubo"
    FINGIDOS = {"systemd-run": '#!/bin/sh\necho "$*" >> "$FINGIDO/abiertas"\n'}

    def setUp(self):
        super().setUp()
        self.servir()
        bus = dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        self.addCleanup(bus.close)
        espera(lambda: bus.name_has_owner(cubo.NOMBRE_BUS))
        self.cubos = dbus.Interface(self.llamar(cubo.NOMBRE_BUS, cubo.OBJETO)[1], cubo.NOMBRE_BUS + ".Cubos")

    def kwin(self, cargado, tarda=0):
        salida = open(self.fingido / "kwin", "w")
        self.addCleanup(salida.close)
        programa = subprocess.Popen([sys.executable, "-B", "-c", KWIN, cargado, str(tarda)], stdout=salida)
        self.addCleanup(lambda: (programa.terminate(), programa.wait()))
        espera(lambda: "listo" in (self.fingido / "kwin").read_text())

    def test_gira_si_hay_quien_lo_dibuje(self):
        self.kwin(cubos.EFECTO)
        dice = json.loads(self.cubos.Girar("papel"))
        self.assertTrue(dice["gira"])
        self.assertTrue(dice["retrato"].endswith("/cubo/papel.jpg"))
        espera(lambda: f"atajo {cubos.ATAJO}" in (self.fingido / "kwin").read_text())

    def test_se_espera_a_que_de_verdad_se_abra(self):
        self.kwin(cubos.EFECTO, tarda=4)
        self.assertTrue(json.loads(self.cubos.Girar("papel"))["gira"])

    def test_si_no_se_abre_nadie_se_queda_adentro(self):
        """KWin contesta que sí al atajo aunque no enseñe nada. La cara tiene que enterarse, para salir por su cuenta."""
        self.kwin(cubos.EFECTO, tarda=-1)
        self.assertEqual(json.loads(self.cubos.Girar("torre", timeout=20)), {"gira": False, "retrato": ""})

    def test_sin_el_efecto_lo_dice(self):
        self.assertEqual(json.loads(self.cubos.Girar("papel")), {"gira": False, "retrato": ""})
        self.kwin("otro")
        self.assertEqual(json.loads(self.cubos.Girar("papel")), {"gira": False, "retrato": ""})
        hecho = subprocess.run([sys.executable, "-B", str(RAIZ / self.PROGRAMA), "girar"], capture_output=True, text=True)
        self.assertEqual(hecho.returncode, 1)
        self.assertIn("Efectos del escritorio", hecho.stderr)

    def test_abrir_y_volver(self):
        self.assertEqual(bool(self.cubos.Abrir("juegos")), os.access(cubos.VENTANA, os.X_OK))
        if os.access(cubos.VENTANA, os.X_OK):
            espera(lambda: (self.fingido / "abiertas").exists() and (self.fingido / "abiertas").read_text().strip().endswith("andromeda-cara juegos"))
        self.assertTrue(self.cubos.Abrir("escritorio"))
        self.assertTrue(self.cubos.Abrir("../../bin/sh"), "lo que no es una cara te regresa al escritorio, no abre nada")
        self.assertNotIn("bin/sh", (self.fingido / "abiertas").read_text() if (self.fingido / "abiertas").exists() else "")

    def test_el_comando_viste(self):
        def corre(*orden):
            return subprocess.run([sys.executable, "-B", str(RAIZ / self.PROGRAMA), *orden], capture_output=True, text=True, env={**os.environ, "NO_COLOR": "1"})
        self.assertEqual(json.loads(corre("vestir", "papel", "marco=Laton", "nombre=Mis letras", "--json").stdout)["nombre"], "Mis letras")
        self.assertIn("laton", corre("dress", "paper", "light=#7F7BFF").stdout)
        self.assertEqual(corre("vestir", "papel", "marco=oro").returncode, 2)
        self.assertFalse(json.loads(corre("vestir", "papel", "marco=", "nombre=", "luz=", "--json").stdout)["cambiada"])


@unittest.skipUnless(EFECTO.is_dir(), "esta imagen no trae el Cubo que gira")
class Efecto(unittest.TestCase):
    def test_esta_completo(self):
        datos = json.loads((EFECTO / "metadata.json").read_text())
        self.assertEqual(datos["KPlugin"]["Id"], cubos.EFECTO)
        self.assertTrue(datos["KPlugin"]["EnabledByDefault"])
        adentro = EFECTO / "contents/ui"
        texto = "\n".join(p.read_text(encoding="utf-8") for p in adentro.glob("*.qml"))
        self.assertIn(f'name: "{cubos.ATAJO}"', texto)
        for archivo in set(re.findall(r'"((?:imagenes|sombras)/[\w.-]+\.(?:webp|qsb))"', texto)):
            self.assertTrue((adentro / archivo).is_file(), archivo)

    def test_las_molduras_son_las_que_hay(self):
        """Una moldura por renglón en marcos.webp: el dibujo las busca por su número."""
        sombra = RAIZ.parent / "assets/cubo/sombras/cubo/cubo.glsl"
        if sombra.is_file():
            self.assertIn(f"{len(cubos.MARCOS) * 144}.0", sombra.read_text())

    def test_el_cubito_de_la_barra_nace_vestido_igual(self):
        """Mientras el servicio no contesta, el botón enseña las caras de fábrica: tienen que ser las mismas."""
        boton = (RAIZ / "usr/share/plasma/plasmoids/org.andromeda.cubo/contents/ui/main.qml").read_text(encoding="utf-8")
        suyas = re.findall(r'\{ id: "(\w+)", nombre: [^{}]*?, luz: "(#\w{6})"', boton)
        self.assertEqual(suyas, [(c, cubos.VESTIDOS[c]["luz"]) for c in cubo.CARAS])

    def test_cada_cara_trae_su_retrato(self):
        for cara in cubo.VENTANAS:
            for idioma in ("es", "en"):
                self.assertTrue((RAIZ / f"usr/share/andromeda/caras/{cara}/retrato-{idioma}.webp").is_file(), f"{cara} {idioma}")

    def test_el_icono_es_el_que_dibuja_su_guion(self):
        guion = RAIZ.parent / "assets/cubo/icono.py"
        if guion.is_file():
            hecho = subprocess.run([sys.executable, "-B", str(guion)], capture_output=True, text=True, check=True).stdout
            self.assertEqual((RAIZ / "usr/share/icons/hicolor/scalable/apps/andromeda-cubo.svg").read_text(encoding="utf-8"), hecho)


if __name__ == "__main__":
    unittest.main()
