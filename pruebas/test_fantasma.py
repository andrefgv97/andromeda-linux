"""Phantom, la cara a oscuras del Cubo: el micrófono, los cerrojos y el camino, con el servicio de verdad."""

import json
import os
import re
import subprocess
import sys
import time
import unittest
from unittest import mock

from apoyo import RAIZ, CasaDePrueba
from escritorio import Escritorio, dbus, espera
from test_cubo import SistemaDeMentira

from andromeda import comun, cubo

CARA = RAIZ / "usr/share/andromeda/caras/fantasma"

# PipeWire de mentira: los micrófonos viven en un archivo, uno por renglón: «id nombre mudo».
PW_DUMP = '''#!/usr/bin/env python3
import json, os, sys, time
ruta = os.environ["FINGIDO"] + "/micros"
def cuenta(texto):
    nodos = [{"id": int(i), "type": "PipeWire:Interface:Node", "info": {"props": {"media.class": "Audio/Source", "node.name": n, "device.id": 1}, "params": {"Props": [{"mute": m == "si", "channelVolumes": [1.0]}]}}}
             for i, n, m in (r.split() for r in texto.splitlines() if r.strip())]
    nodos.append({"id": 9, "type": "PipeWire:Interface:Node", "info": {"props": {"media.class": "Audio/Source", "node.name": "inventado.por.un.programa"}, "params": {"Props": [{"mute": False}]}}})
    print(json.dumps(nodos), flush=True)
antes = None
while True:
    ahora = open(ruta).read()
    if ahora != antes: cuenta(ahora)
    if "--monitor" not in sys.argv: break
    antes = ahora; time.sleep(.05)
'''
WPCTL = '''#!/usr/bin/env python3
import os, sys
assert sys.argv[1] == "set-mute"
base = os.environ["FINGIDO"]
renglones = [r.split() for r in open(base + "/micros") if r.strip()]
for r in renglones:
    if r[0] == sys.argv[2]: r[2] = "si" if sys.argv[3] == "1" else "no"
open(base + "/micros.nuevo", "w").write("".join(" ".join(r) + "\\n" for r in renglones)); os.replace(base + "/micros.nuevo", base + "/micros")
open(base + "/callados", "a").write(" ".join(sys.argv[2:]) + "\\n")
'''
ANOTA = '''#!/bin/sh
echo "$(basename "$0") $*" >> "$FINGIDO/abiertos"
'''


class Fantasma(Escritorio):
    PROGRAMA = "usr/bin/andromeda-cubo"
    CARPETA = "andromeda-cubo"
    FINGIDOS = {"pw-dump": PW_DUMP, "wpctl": WPCTL, "andromeda-phantom": ANOTA, "kstart": ANOTA}
    ARCHIVOS = {"micros": "31 alsa_input.scarlett no\n32 alsa_input.laptop si"}

    def setUp(self):
        super().setUp()
        ventanilla = self.fingido / "ventanilla"
        self.activo = self.fingido / "phantom-activo"
        self.sistema = SistemaDeMentira(ventanilla)
        self.addCleanup(self.sistema.enchufe.close)
        self.sistema.start()
        entorno = mock.patch.dict(os.environ, {"ANDROMEDA_CERROJOS": str(ventanilla), "ANDROMEDA_PHANTOM_FLAG": str(self.activo)})
        entorno.start()
        self.addCleanup(entorno.stop)

    def micros(self):
        return {n: m for _, n, m in (r.split() for r in (self.fingido / "micros").read_text().splitlines() if r)}

    def abiertos(self):
        archivo = self.fingido / "abiertos"
        return archivo.read_text().splitlines() if archivo.exists() else []

    def entrar(self):
        servicio, bus = self.servir(), dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        self.addCleanup(bus.close)
        espera(lambda: bus.name_has_owner(cubo.NOMBRE_BUS))
        self.ventana = conexion, remoto = self.llamar(cubo.NOMBRE_BUS, cubo.OBJETO)      # si se suelta, la ventana se cerró
        remoto.Entrar("fantasma")
        espera(lambda: (e := cubo.estado())["cara"] == "fantasma" and not e["esperando"])
        return servicio, conexion, remoto

    def puesto(self):
        return {c: v for c, v in cubo.estado()["puesto"].items() if c in cubo.CERROJOS}

    def test_al_entrar_se_cierra_todo_y_al_salir_se_abre(self):
        _, _, remoto = self.entrar()
        self.assertEqual(self.puesto(), {"microfono": True, "camara": True, "usb": True})
        self.assertEqual(self.sistema.pedidos, ["cerrar camara usb"])
        self.assertEqual(self.micros(), {"alsa_input.scarlett": "si", "alsa_input.laptop": "si"})
        self.assertEqual(self.diarios("pide"), ["avisos"])
        remoto.Salir()
        # Al que ya estaba callado no se le toca.
        self.assertEqual(self.micros(), {"alsa_input.scarlett": "no", "alsa_input.laptop": "si"})
        self.assertFalse((comun.carpeta_estado() / "microfono.json").exists())
        espera(lambda: not self.sistema.vivos)

    def test_si_la_ventana_se_cierra_de_golpe_tambien(self):
        _, conexion, _ = self.entrar()
        conexion.close()
        espera(lambda: self.micros()["alsa_input.scarlett"] == "no" and not self.sistema.vivos)

    def test_si_el_servicio_se_muere_tambien(self):
        servicio, _, _ = self.entrar()
        servicio.kill()
        servicio.wait(10)
        espera(lambda: not self.sistema.vivos)         # la cámara: el sistema se entera solo
        self.assertEqual(self.micros()["alsa_input.scarlett"], "si")
        self.soltar()
        self.assertEqual(self.micros()["alsa_input.scarlett"], "no")

    def test_un_microfono_que_llega_despues(self):
        self.entrar()
        with (self.fingido / "micros").open("a") as f:
            f.write("40 alsa_input.usb-nuevo no\n")
        espera(lambda: self.micros()["alsa_input.usb-nuevo"] == "si")
        # Si le regresas la voz a mano, manda la persona, y el cerrojo lo dice.
        subprocess.run([str(self.fingido / "wpctl"), "set-mute", "31", "0"], check=True)
        espera(lambda: self.puesto()["microfono"] is False)
        time.sleep(0.8)
        self.assertEqual(self.micros()["alsa_input.scarlett"], "no")

    def test_abrir_un_cerrojo_y_que_se_acuerde(self):
        _, _, remoto = self.entrar()
        remoto.Ajustar("fantasma", json.dumps({"abiertos": ["microfono", "usb"]}))
        espera(lambda: self.puesto() == {"microfono": False, "camara": True, "usb": False} and not cubo.estado()["esperando"])
        self.assertEqual(self.sistema.pedidos[-1], "cerrar camara")
        self.assertEqual(self.micros()["alsa_input.scarlett"], "no")
        self.assertEqual(len(self.sistema.vivos), 1, "por la misma conexión: si no, se abriría un instante")
        remoto.Ajustar("fantasma", json.dumps({"abiertos": []}))
        espera(lambda: self.puesto() == {"microfono": True, "camara": True, "usb": True})
        remoto.Ajustar("fantasma", json.dumps({"abiertos": ["camara"]}))
        remoto.Salir()
        self.sistema.pedidos.clear()
        remoto.Entrar("fantasma")
        espera(lambda: self.sistema.pedidos == ["cerrar usb"])

    def test_no_presume_lo_que_no_pudo(self):
        self.sistema.puede = False
        self.entrar()
        self.assertEqual(self.puesto(), {"microfono": True, "camara": False, "usb": False})
        dice = subprocess.run([sys.executable, "-B", str(RAIZ / self.PROGRAMA)], capture_output=True, text=True, check=True, env={**os.environ, "NO_COLOR": "1"}).stdout
        self.assertEqual(len(re.findall(r"no se pudo", dice)), 2, dice)

    def test_sin_el_servicio_del_sistema(self):
        (self.fingido / "ventanilla").unlink()
        self.entrar()
        self.assertEqual(self.puesto(), {"microfono": True, "camara": False, "usb": False})

    def test_el_camino(self):
        _, _, remoto = self.entrar()
        phantom = dbus.Interface(remoto.proxy_object, f"{cubo.NOMBRE_BUS}.Fantasma")
        apagado = json.loads(phantom.Camino())
        self.assertEqual((apagado["activo"], apagado["paises"], len(self.sistema.pedidos)), (False, [], 1), "con el modo apagado no se le pregunta a nadie")
        self.activo.touch()
        camino = json.loads(phantom.Camino())
        self.assertEqual((camino["activo"], camino["tor"], camino["avance"], len(camino["paises"])), (True, True, 100, 3))
        self.sistema.camino = {"tor": True, "avance": 100, "paises": ["SE", "RU", "DE", "", "NL"]}
        self.assertEqual(len(json.loads(phantom.OtroCamino())["paises"]), 3)
        self.assertEqual(self.sistema.pedidos[1:], ["camino", "otro"])
        self.sistema.camino = {"tor": False, "avance": 0, "paises": [], "error": "x"}
        self.assertFalse(json.loads(phantom.Camino())["tor"])

    def test_tor_solo_se_enciende_si_lo_pides_y_no_se_apaga_al_salir(self):
        _, _, remoto = self.entrar()
        phantom = dbus.Interface(remoto.proxy_object, f"{cubo.NOMBRE_BUS}.Fantasma")
        self.assertEqual(self.abiertos(), [])
        phantom.Tor(True)
        espera(lambda: self.abiertos() == ["andromeda-phantom on"])
        phantom.Navegador()
        espera(lambda: self.abiertos()[1:] == ["kstart --application andromeda-phantom-browser"])
        remoto.Salir()
        time.sleep(0.5)
        self.assertEqual(len(self.abiertos()), 2)


@unittest.skipUnless(dbus, "hace falta PyGObject")
class Paises(unittest.TestCase):
    def test_por_su_nombre(self):
        from andromeda import cerrojos
        with CasaDePrueba() as casa:
            (casa / "paises.json").write_text(json.dumps({"3166-1": [{"alpha_2": "IS", "name": "Iceland"}, {"alpha_2": "NL", "name": "Netherlands, Kingdom of the"}, {"alpha_2": "MD", "name": "Moldova, Republic of", "common_name": "Moldova"}]}))
            with mock.patch.dict(os.environ, {"ANDROMEDA_PAISES": str(casa / "paises.json")}), mock.patch.object(comun, "ES", False):
                cerrojos._paises.cache_clear()
                self.addCleanup(cerrojos._paises.cache_clear)
                self.assertEqual([cerrojos.pais(c) for c in ("IS", "NL", "MD", "RU", "", "ZZ")], ["Iceland", "Netherlands", "Moldova", "Russia", "Who knows", "ZZ"])

    def test_los_del_sistema_en_espanol(self):
        from andromeda import cerrojos
        if not os.path.exists(cerrojos.PAISES) or not os.path.exists("/usr/share/locale/es/LC_MESSAGES/iso_3166-1.mo"):
            self.skipTest("no está iso-codes")
        with mock.patch.object(comun, "ES", True):
            self.assertEqual([cerrojos.pais(c) for c in ("NL", "DE", "SE", "RU")], ["Países Bajos", "Alemania", "Suecia", "Rusia"])


@unittest.skipUnless(CARA.is_dir(), "esta imagen salió sin caras")
class Foro(unittest.TestCase):
    def test_cada_cosa_tiene_su_color_y_su_relieve(self):
        """Se piden por su nombre, sin escribir la ruta: aquí se ve que estén las dos imágenes."""
        texto = "\n".join(p.read_text(encoding="utf-8") for p in CARA.glob("*.qml"))
        cosas = set(re.findall(r'cual: "([a-z]+)"', texto)) | {f"cristal-{t}" for t in cubo.OPCIONES["fantasma"]["tinte"]}
        self.assertGreater(len(cosas), 9)
        for cosa in cosas:
            for archivo in (f"{cosa}.webp", f"{cosa}-r.webp"):
                self.assertTrue((CARA / "imagenes" / archivo).is_file(), archivo)

    def test_la_pizarra_no_se_guarda(self):
        """Lo escrito no sale de la ventana: ni a los ajustes, ni al servicio, ni al portapapeles de siempre."""
        texto = (CARA / "main.qml").read_text(encoding="utf-8")
        for renglon in texto.splitlines():
            if "nota." in renglon:
                self.assertNotRegex(renglon, r"ajustar|servicio|pedir|console|nota\.(copy|cut)\(")
        self.assertIn("Cara.reservada(true)", texto)
        self.assertIn("Qt.ImhSensitiveData", texto)


class Pendiente(unittest.TestCase):
    def test_al_iniciar_sesion_solo_si_quedo_algo(self):
        unidad = (RAIZ / "usr/lib/systemd/user/andromeda-cubo-pendiente.service").read_text()
        for archivo in ("microfono.json", "cubo-base.json"):      # con «|» basta que quede uno
            self.assertIn(f"ConditionPathExists=|%S/andromeda/{archivo}", unidad)
        self.assertIn("ExecStart=/usr/bin/andromeda-cubo soltar al-iniciar", unidad)
        enlace = RAIZ / "usr/lib/systemd/user/graphical-session.target.wants/andromeda-cubo-pendiente.service"
        self.assertTrue(enlace.is_symlink() and enlace.resolve().is_file())


if __name__ == "__main__":
    unittest.main()
