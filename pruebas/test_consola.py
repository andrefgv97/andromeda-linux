"""La consola del Estudio: el ritmo, el archivo MIDI, las ideas guardadas y su servicio.

El motor de sonido (build_files/cubo/consola.c) se prueba de verdad cuando ya está compilado, como en
la imagen: aquí arma archivos, que no necesitan bocinas.
"""

import json
import os
import re
import struct
import subprocess
import sys
import time
import unittest
import wave
from pathlib import Path
from unittest import mock

from apoyo import RAIZ, CasaDePrueba
from escritorio import Escritorio, dbus, espera

from andromeda import consola, cubo

CARA = RAIZ / "usr/share/andromeda/caras/consola"
MOTOR = Path(os.environ.get("ANDROMEDA_CONSOLA_REAL") or RAIZ / "usr/libexec/andromeda-consola")

# Un motor de mentira: anota las órdenes y, mientras toca, cuenta los pasos.
FINGE = '''#!/usr/bin/env python3
import os, select, sys, time
if sys.argv[1] == "--wav":
    if "malo" in os.environ.get("FINGIDO_WAV", ""): sys.exit("no hay espacio")
    open(sys.argv[2], "wb").write(b"RIFF" + sys.stdin.readline().encode()); sys.exit()
diario = open(os.environ["FINGIDO"] + "/motor", "a", buffering=1)
diario.write("encendido " + sys.argv[1] + "\\n")
toca, n = False, 0
while True:
    if select.select([0], [], [], .02)[0]:
        datos = os.read(0, 4096).decode()
        if not datos: break
        diario.write(datos)
        for r in datos.splitlines():
            if r.startswith("t "): toca = r == "t 1"
    if toca:
        try: os.write(1, f"c {n % 16} {n // 16 % 4} 0.500 0.400\\n".encode()); n += 1
        except BrokenPipeError: break
'''


def leer_midi(datos):
    """El archivo, pista por pista: [[(cuándo, estado, dato, dato), …], …]. Se queja si algo no cuadra."""
    tipo, cuantas, negra = struct.unpack(">4sIHHH", datos[:14])[2:]
    assert datos[:4] == b"MThd" and tipo == 1, datos[:14]
    lugar, pistas = 14, []
    for _ in range(cuantas):
        assert datos[lugar:lugar + 4] == b"MTrk"
        fin = lugar + 8 + struct.unpack(">I", datos[lugar + 4:lugar + 8])[0]
        lugar, cuando, pista = lugar + 8, 0, []
        while lugar < fin:
            salto = 0
            while True:
                b = datos[lugar]
                lugar += 1
                salto = salto << 7 | b & 127
                if b < 128:
                    break
            cuando += salto
            estado = datos[lugar]
            if estado == 0xFF:
                largo = datos[lugar + 2]
                pista.append((cuando, estado, datos[lugar + 1], datos[lugar + 3:lugar + 3 + largo]))
                lugar += 3 + largo
            else:
                n = 1 if estado & 0xF0 in (0xC0, 0xD0) else 2
                pista.append((cuando, estado, *datos[lugar + 1:lugar + 1 + n]))
                lugar += 1 + n
        assert lugar == fin and pista[-1][1:3] == (0xFF, 0x2F), "la pista no cierra donde dice"
        pistas.append(pista)
    assert lugar == len(datos), "sobra algo al final"
    return negra, pistas


class Ritmo(unittest.TestCase):
    def test_lo_que_no_se_entiende_queda_como_venia(self):
        for malo in (None, [], 3, "x", {"bpm": "rápido", "vol": [1], "mudo": None, "acordes": [0, 1, 2], "caja": [True] * 16, "bateria": "gong"}, {"bpm": float("nan")}, {"eco": True}):
            self.assertEqual(consola.limpia(malo), consola.DE_FABRICA, malo)

    def test_todo_queda_dentro_de_su_rango(self):
        r = consola.limpia({"bpm": 9000, "eco": -5, "monitor": 55.4, "vol": [-1, 200, 50, 50, 50], "acordes": [99, 0, 6, -3], "bajo": [9] * 16, "caja": [7] + [0] * 15})
        self.assertEqual((r["bpm"], r["eco"], r["monitor"], r["vol"][:2], r["acordes"], r["bajo"], r["caja"][0]), (220, 0, 55, [0, 100], [6, 0, 6, 0], [3] * 16, 1))

    def test_no_se_cambia_lo_de_fabrica(self):
        r = consola.limpia({})
        r["caja"][0] = 1
        self.assertEqual(consola.DE_FABRICA["caja"][0], 0)

    def test_el_renglon_para_el_motor(self):
        letra, *numeros = consola.renglon(consola.DE_FABRICA).split()
        self.assertEqual((letra, len(numeros)), ("p", 3 + 5 + 5 + 4 + 16 * 4 + 1))
        self.assertTrue(all(n.isdigit() for n in numeros))

    def test_midi(self):
        r = consola.limpia({"bpm": 120, "bateria": "reactor", "acordes": [0, 6, 2, 3]})
        negra, (tempo, acordes, bajo, tambores) = leer_midi(consola.midi(r, 8))
        self.assertEqual(int.from_bytes(tempo[0][3], "big"), 500000)
        paso = negra // 4
        # En el segundo compás no hay acorde: tampoco bajo.
        self.assertEqual({e[0] // (16 * paso) for e in acordes if e[1] & 0xF0 == 0x90}, {0, 2, 3, 4, 6, 7})
        self.assertEqual({e[0] // (16 * paso) for e in bajo if e[1] & 0xF0 == 0x90}, {0, 2, 3, 4, 6, 7})
        self.assertEqual(len([e for e in tambores if e[1:3] == (0x99, 36)]), 8 * sum(r["bombo"]))
        self.assertEqual([e[0] // paso for e in tambores if e[1:3] == (0x99, 38)][:3], [n for n, v in enumerate(r["caja"]) if v])
        # Raíz, quinta y octava de La menor.
        self.assertEqual([e[2] for e in bajo if e[1] & 0xF0 == 0x90][:5], [33, 33, 40, 33, 45])
        for pista in (acordes, bajo, tambores):
            sonando = set()
            for _, estado, *resto in pista:
                if estado & 0xF0 == 0x90:
                    self.assertNotIn(resto[0], sonando, "una nota que ya estaba sonando")
                    sonando.add(resto[0])
                elif estado & 0xF0 == 0x80:
                    sonando.remove(resto[0])
            self.assertFalse(sonando, "quedó una nota pegada")

    @unittest.skipUnless(CARA.is_dir(), "esta imagen salió sin caras")
    def test_la_ventana_trae_lo_mismo_de_fabrica(self):
        texto = (CARA / "main.qml").read_text(encoding="utf-8")
        objeto = re.search(r"property var fabrica: \(\{(.*?)\}\)", texto, re.DOTALL).group(1)
        self.assertEqual(json.loads("{" + re.sub(r"(\w+):", r'"\1":', objeto) + "}"), consola.DE_FABRICA)
        nombres = json.loads(re.search(r"property var acordes: (\[\[.*\]\])", texto).group(1))
        self.assertEqual([tuple(n) for n in nombres], [a[:2] for a in consola.ACORDES])
        raices = json.loads(re.search(r"const raices = (\[.*?\])", texto).group(1))
        self.assertEqual(raices[:6], [a[3] for a in consola.ACORDES[:6]])


class Ideas(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        self.casa = casa.__enter__()
        self.addCleanup(casa.__exit__)
        self.motor = self.casa / "motor"
        self.motor.write_text(FINGE)
        self.motor.chmod(0o755)

    def test_un_wav_y_un_midi_con_el_mismo_nombre(self):
        r = consola.limpia({"bpm": 101, "acordes": [0, 6, 2, 3]})
        dos = [consola.guardar_idea(r, motor=str(self.motor)) for _ in range(2)]
        for idea in dos:
            wav, mid = map(Path, idea["archivos"])
            self.assertEqual((wav.parent, wav.stem, mid.stem), (self.casa / "Música/Ideas", idea["nombre"], idea["nombre"]))
            self.assertEqual(wav.read_bytes(), b"RIFF" + consola.renglon(r).encode())
            leer_midi(mid.read_bytes())
        self.assertIn("Ritmo 101 Lam Do Sol", dos[0]["nombre"])
        self.assertNotEqual(dos[0]["nombre"], dos[1]["nombre"])
        self.assertEqual(len(list((self.casa / "Música/Ideas").iterdir())), 4, "sin archivos a medias")

    def test_si_no_se_puede_no_deja_basura(self):
        with mock.patch.dict(os.environ, {"FINGIDO_WAV": "malo"}), self.assertRaisesRegex(OSError, "no hay espacio"):
            consola.guardar_idea(consola.limpia({}), motor=str(self.motor))
        self.assertEqual(list((self.casa / "Música/Ideas").iterdir()), [])


class Servicio(Escritorio):
    PROGRAMA = "usr/bin/andromeda-cubo"
    CARPETA = "andromeda-cubo"
    FINGIDOS = {"motor-fingido": FINGE}

    def setUp(self):
        super().setUp()
        entorno = mock.patch.dict(os.environ, {"ANDROMEDA_CONSOLA": str(self.fingido / "motor-fingido")})
        entorno.start()
        self.addCleanup(entorno.stop)
        self.servicio = subprocess.Popen([sys.executable, "-B", str(RAIZ / self.PROGRAMA), "consola", "servir"])
        self.addCleanup(lambda: self.servicio.poll() is None and (self.servicio.kill(), self.servicio.wait()))
        bus = dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        espera(lambda: bus.name_has_owner(consola.NOMBRE_BUS))
        bus.close()
        self.conexion, self.remoto = self.llamar(consola.NOMBRE_BUS, consola.OBJETO)

    def motor(self):
        archivo = self.fingido / "motor"
        return archivo.read_text().splitlines() if archivo.exists() else []

    def oye(self, *ordenes):
        """Que lo último que recibió el motor sea esto."""
        espera(lambda: self.motor()[-len(ordenes):] == list(ordenes))

    def test_tocar_y_parar(self):
        self.assertFalse(json.loads(self.remoto.Estado())["suena"])
        self.assertEqual(self.motor(), [], "sin tocar nada, el motor no se enciende")
        self.assertTrue(json.loads(self.remoto.Tocar(True))["suena"])
        espera(lambda: "t 1" in self.motor())
        self.assertEqual(self.motor()[:3], ["encendido Consola de ideas", consola.renglon(consola.DE_FABRICA).strip(), "a 1.0"])
        self.remoto.Tocar(False)
        self.oye("t 0")

    def test_lo_que_cambias_se_oye_y_se_recuerda(self):
        self.remoto.Tocar(True)
        dice = json.loads(self.remoto.Cambiar(json.dumps({"bpm": 140, "caja": [1] * 16, "suena": False, "nada": 1})))
        self.assertEqual((dice["bpm"], dice["caja"], dice["suena"]), (140, [1] * 16, True))
        espera(lambda: any(r.startswith("p 140 ") for r in self.motor()))
        espera(lambda: consola.leer()["bpm"] == 140)
        self.remoto.Cambiar("esto no es json")
        self.assertEqual(json.loads(self.remoto.Estado())["bpm"], 140)

    def test_te_sigue_a_las_otras_caras_o_se_calla(self):
        self.remoto.Tocar(True)
        self.remoto.Cerca("papel")
        self.oye("a 0.5")
        self.remoto.Cerca("escritorio")
        self.oye("t 0")
        self.assertFalse(json.loads(self.remoto.Estado())["suena"])

    def test_si_el_motor_se_cae_vuelve_a_tocar(self):
        self.remoto.Tocar(True)
        espera(lambda: "t 1" in self.motor())
        subprocess.run(["pkill", "-KILL", "-f", str(self.fingido / "motor-fingido")], check=True)
        espera(lambda: self.motor().count("t 1") == 2 and self.motor().count("encendido Consola de ideas") == 2)

    def test_las_notas_de_las_otras_caras(self):
        self.remoto.Nota(440.0, 0.1, 1.7, 0.0, 3200.0)
        self.remoto.Golpe(0.5, 74.0)
        self.remoto.Probar(2, 0)
        self.remoto.Probar(77, 0)
        self.oye("n 440.000 0.1000 1.700 0.000 3200", "g 0.500 74.00", "d 2 0")

    def test_guardar_no_detiene_el_ritmo(self):
        self.remoto.Tocar(True)
        idea = json.loads(self.remoto.Guardar())
        self.assertTrue(all(Path(a).is_file() for a in idea["archivos"]), idea)
        self.assertNotIn("t 0", self.motor())

    def test_los_cuadros_solo_a_quien_mira(self):
        programa = '''
import sys, dbus
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
DBusGMainLoop(set_as_default=True)
b, L, visto = dbus.SessionBus(), GLib.MainLoop(), []
b.add_signal_receiver(lambda c: (visto.append(str(c)), len(visto) > 4 and L.quit()), "Cuadro", "org.andromedalinux.Consola")
o = b.get_object("org.andromedalinux.Consola", "/org/andromedalinux/Consola", introspect=False)
if sys.argv[1] == "mira": o.Mirar(dbus_interface="org.andromedalinux.Consola")
GLib.timeout_add(2500, L.quit); L.run(); print(len(visto), visto[:1])
'''
        self.remoto.Tocar(True)
        ve = [subprocess.run([sys.executable, "-B", "-c", programa, como], capture_output=True, text=True).stdout for como in ("no", "mira", "no")]
        self.assertEqual(ve[0], "0 []\n")
        self.assertRegex(ve[1], r"^5 \['\d+ \d 0\.500 0\.400'\]")
        self.assertEqual(ve[2], "0 []\n", "al cerrarse la ventana, ya nadie mira")

    def test_el_comando(self):
        orden = [sys.executable, "-B", str(RAIZ / self.PROGRAMA), "consola"]
        subprocess.run([*orden, "tocar"], check=True)
        espera(lambda: "t 1" in self.motor())
        archivos = subprocess.run([*orden, "guardar"], capture_output=True, text=True, check=True).stdout.splitlines()
        self.assertEqual([Path(a).suffix for a in archivos], [".wav", ".mid"])
        subprocess.run([*orden, "parar"], check=True)
        self.oye("t 0")
        self.assertEqual(subprocess.run([*orden, "bailar"], capture_output=True).returncode, 2)


@unittest.skipUnless(os.access(MOTOR, os.X_OK), "el motor de sonido no está compilado")
class Motor(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        self.casa = casa.__enter__()
        self.addCleanup(casa.__exit__)

    def oir(self, compases=1, **cambios):
        """Lo que sale: cuadros por segundo, muestras de -1 a 1 y cuánto tardó."""
        archivo, r, antes = self.casa / "a.wav", consola.limpia(cambios), time.monotonic()
        subprocess.run([MOTOR, "--wav", archivo, str(compases)], input=consola.renglon(r), text=True, check=True, timeout=60)
        tardo = time.monotonic() - antes
        with wave.open(str(archivo)) as w:
            self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate()), (2, 3, 48000))
            crudo = w.readframes(w.getnframes())
        return [int.from_bytes(crudo[i:i + 3], "little", signed=True) / 8388608 for i in range(0, len(crudo), 3)], tardo

    def test_mide_lo_que_dice_y_no_satura(self):
        x, tardo = self.oir(2, bpm=120)
        self.assertAlmostEqual(len(x) / 2 / 48000, 2 * 2 + 1.5, delta=0.02)
        self.assertAlmostEqual(max(map(abs, x)), 0.891, delta=0.002)
        self.assertLess(tardo, 5, "más lento que la música no sirve")

    def test_siempre_sale_igual_y_cada_bateria_distinta(self):
        una, otra = self.oir()[0], self.oir()[0]
        self.assertEqual(una, otra)
        self.assertNotEqual(una, self.oir(bateria="vinilo")[0])

    def test_un_golpe_cae_en_su_paso(self):
        """Solo un bombo, en el paso 8 de un compás a 120: a los 1.0 segundos."""
        nada = [0] * 16
        x, _ = self.oir(bpm=120, eco=0, acordes=[6] * 4, platillos=nada, caja=nada, bajo=nada, bombo=[0] * 8 + [1] + [0] * 7, bateria="reactor")
        primero = next(i for i, v in enumerate(x) if abs(v) > 0.05) / 2 / 48000
        self.assertAlmostEqual(primero, 1.0, delta=0.01)

    def test_en_silencio_no_suena(self):
        """El archivo se nivela por su pico: aquí no hay ninguno, y no debe subir el ruido."""
        nada = [0] * 16
        x, _ = self.oir(acordes=[6] * 4, platillos=nada, caja=nada, bajo=nada, bombo=nada)
        self.assertEqual(max(map(abs, x)), 0)


class DelCubo(Escritorio):
    """La cara enciende el Modo Estudio, y al salir lo deja como estaba."""

    PROGRAMA = "usr/bin/andromeda-cubo"
    CARPETA = "andromeda-cubo"

    def entrar(self):
        servicio, bus = self.servir(), dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        self.addCleanup(bus.close)
        espera(lambda: bus.name_has_owner(cubo.NOMBRE_BUS))
        conexion, remoto = self.llamar(cubo.NOMBRE_BUS, cubo.OBJETO)
        remoto.Entrar("consola")
        espera(lambda: (e := cubo.estado())["cara"] == "consola" and not e["esperando"])
        return servicio, conexion, remoto

    def estudio(self):
        archivo = self.fingido / "ordenes"
        ordenes = [r.split()[-2] for r in (archivo.read_text().splitlines() if archivo.exists() else []) if r.endswith("andromeda-estudio.service")]
        return [o for o in ordenes if o != "is-active"]

    def test_lo_enciende_y_lo_apaga(self):
        _, _, remoto = self.entrar()
        self.assertEqual((self.estudio(), self.diarios("perfil"), cubo.estado()["puesto"]["estudio"]), (["start"], ["performance"], True))
        remoto.Salir()
        self.assertEqual(self.estudio(), ["start", "stop"])

    def test_si_ya_estaba_encendido_no_lo_toca(self):
        (self.fingido / "actualizador").write_text("active\n")          # lo que contesta is-active
        _, _, remoto = self.entrar()
        self.assertTrue(cubo.estado()["puesto"]["estudio"])
        remoto.Salir()
        self.assertEqual(self.estudio(), [])

    def test_si_el_servicio_se_muere_tambien_se_apaga(self):
        servicio, _, _ = self.entrar()
        servicio.kill()
        servicio.wait(10)
        self.soltar()
        self.soltar()
        self.assertEqual(self.estudio(), ["start", "stop"])

    def test_se_puede_elegir_que_no(self):
        _, _, remoto = self.entrar()
        remoto.Ajustar("consola", json.dumps({"estudio": False}))
        espera(lambda: self.estudio() == ["start", "stop"])
        self.assertFalse(cubo.estado()["puesto"]["estudio"])


if __name__ == "__main__":
    unittest.main()
