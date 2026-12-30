"""Modo Escenario: encuentra y lee bien las letras, el repertorio se puede escribir a mano, los
visuales oyen los golpes, y todo lo que el modo pide lo devuelve, aunque se cierre la ventana.
"""

import contextlib
import io
import json
import math
import os
import signal
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from apoyo import RAIZ, CasaDePrueba, cargar
from escritorio import Escritorio, espera

from andromeda import escenario, letras

programa = cargar("usr/bin/andromeda-escenario")

try:
    import numpy as np

    from andromeda import pulso
except ImportError:
    np = None

FARO = """{title: Faro}
{artist: Andromeda Phantom}
# una nota para mí
{start_of_verse}
[Am]Prende la luz del [G]faro
{end_of_verse}

{soc: Coro final}
[F#m7/C#]Guíame [Sol]siempre [susurrado] [N.C.]
{comment: suave}
hasta aquí
"""


class Letras(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        self.casa = casa.__enter__()
        self.addCleanup(casa.__exit__)
        self.carpeta = letras.carpetas()[0]
        self.carpeta.mkdir(parents=True)

    def poner(self, nombre, texto=""):
        ruta = self.carpeta / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(texto, encoding="utf-8")
        return ruta

    def test_la_hora_de_cada_verso(self):
        r = letras.leer(self.poner("a.lrc", "\ufeff[ti:Órbita]\r\n[ar:Yo]\r\n[offset:+500]\r\n[00:12.50][01:02.5]Coro\r\n[00:01.00]Uno\r\n[00:05:25]Dos\r\n"))
        self.assertTrue(r["sincronizada"])
        self.assertEqual((r["titulo"], r["artista"]), ("Órbita", "Yo"))
        self.assertEqual([(v["t"], v["x"]) for v in r["lineas"]], [(0.5, "Uno"), (4.75, "Dos"), (12.0, "Coro"), (62.0, "Coro")])

    def test_acordes_en_su_silaba(self):
        r = letras.leer(self.poner("a.cho", FARO))
        self.assertEqual((r["titulo"], r["artista"], r["sincronizada"]), ("Faro", "Andromeda Phantom", False))
        self.assertEqual([v["x"] for v in r["lineas"] if v.get("s")], ["Estrofa", "Coro final", "suave"])
        primera, segunda = [v for v in r["lineas"] if v.get("a")]
        self.assertEqual((primera["x"], primera["a"]), ("Prende la luz del faro", [[0, "Am"], [18, "G"]]))
        # Lo que no es un acorde se queda en la letra.
        self.assertEqual((segunda["x"], [a[1] for a in segunda["a"]]), ("Guíame siempre [susurrado]", ["F#m7/C#", "Sol", "N.C."]))
        self.assertNotIn("nota para mí", json.dumps(r, ensure_ascii=False))

    def test_que_es_un_acorde(self):
        for si in ("C", "Am", "G7", "Cmaj7", "F#m7b5", "Bb/D", "Dsus4", "E7(#9)", "Lam", "Do#m", "Re7/Fa#", "C°", "Aadd9"):
            self.assertRegex(si, letras.ACORDE)
        for no in ("Coro", "Verso 1", "x2", "Amor", "Intro", "Solo", "Mira", "Fade"):
            self.assertNotRegex(no, letras.ACORDE)

    def test_texto_simple(self):
        r = letras.leer(self.poner("a.txt", "\n\n[Coro]\nuno\n\ndos\n\n"))
        self.assertEqual([(v["x"], v.get("s", False)) for v in r["lineas"]], [("Coro", True), ("uno", False), ("", False), ("dos", False)])

    def test_encuentra_la_de_cada_cancion(self):
        self.poner("Canción única.txt")
        self.poner("disco/Yo - Señal.lrc")
        self.assertEqual([p.name for p in letras.buscar("CANCION UNICA!")], ["Canción única.txt"])
        self.assertEqual([p.name for p in letras.buscar("Señal", "Yo") if p.is_file()], ["Yo - Señal.lrc"])
        self.assertEqual(list(letras.buscar("otra")), [])

    def test_la_biblioteca_dice_el_nombre_de_la_cancion(self):
        self.poner("Yo - Señal.lrc")
        self.poner("Faro.txt")
        self.poner("Faro.lrc")                                        # gana la que trae las horas
        self.poner("Intro.txt")
        self.poner("Otra banda - Intro.txt")
        self.poner("Bajo cero - Yo.cho", "{title: Bajo cero}\n")      # al revés, pero adentro lo dice
        self.poner("Repertorio.txt", "x\n")
        self.poner(".oculta.txt")
        b = {c["titulo"]: Path(c["archivo"]).name for c in letras.biblioteca()}
        self.assertEqual(b, {"Señal": "Yo - Señal.lrc", "Faro": "Faro.lrc", "Intro": "Intro.txt", "Otra banda - Intro": "Otra banda - Intro.txt", "Bajo cero": "Bajo cero - Yo.cho"})

    def test_el_repertorio_se_escribe_a_mano(self):
        self.poner("Yo - Señal.lrc")
        self.poner("Faro.txt")
        self.assertEqual([c["titulo"] for c in letras.repertorio()], ["Faro", "Señal"])        # sin repertorio, van todas
        self.poner("Repertorio.txt", "# Viernes en el foro\n\n1. senal\n2) Yo - Señal\n- FARO\n33 vueltas\n")
        r = letras.repertorio()
        self.assertEqual([(c["titulo"], bool(c["archivo"])) for c in r], [("senal", True), ("Yo - Señal", True), ("FARO", True), ("33 vueltas", False)])
        # Al guardarlo desde la ventana se conservan las notas de arriba.
        letras.guardar_repertorio(["Faro", "  Una   nueva ", ""])
        self.assertEqual((self.carpeta / "Repertorio.txt").read_text(encoding="utf-8"), "# Viernes en el foro\nFaro\nUna nueva\n")

    def test_un_repertorio_vacio_sigue_vacio(self):
        self.poner("Faro.txt")
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            sys.argv = ["andromeda-escenario", "repertorio", "--json", " "]      # así lo pide la ventana
            programa.main()
        datos = json.loads(salida.getvalue())
        self.assertEqual((datos["canciones"], datos["propio"], [c["titulo"] for c in datos["biblioteca"]]), ([], True, ["Faro"]))
        self.assertEqual(letras.repertorio(), [])


class AntesDeSalir(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        casa.__enter__()
        self.addCleanup(casa.__exit__)
        self.carpeta = letras.carpetas()[0]
        self.carpeta.mkdir(parents=True)
        self.una = self.carpeta / "Primera.cho"
        self.una.write_text("[C]Una línea\notra línea\n", encoding="utf-8")
        (self.carpeta / "Segunda.txt").write_text("[Coro]\n  ")
        (self.carpeta / "Repertorio.txt").write_text("Primera\nSegunda\nImprovisación\nPrimera\n")
        self.lista = letras.repertorio()

    def test_precarga_sin_duplicar_y_distingue_letra_vacia(self):
        d = escenario.preparar(self.lista)
        self.assertEqual(len(d["hojas"]), 1)
        self.una.unlink()
        self.assertEqual(d["hojas"][str(self.una)]["lineas"][1]["x"], "otra línea")
        self.assertEqual(d["avisos"], [{"numero": 1, "motivo": "vacia"}, {"numero": 2, "motivo": "falta"}])
        d = escenario.preparar(self.lista)
        self.assertEqual([a["numero"] for a in d["avisos"] if a["motivo"] == "ilegible"], [0, 3])

    def test_una_muy_grande_no_impide_cargar_las_demas(self):
        (self.carpeta / "Segunda.txt").write_text("a" * (escenario.MAX_LETRA + 1))
        d = escenario.preparar(self.lista)
        self.assertEqual(d["avisos"][0]["motivo"], "al_tocar")
        self.assertIn(str(self.una), d["hojas"])
        with mock.patch.object(escenario, "MAX_REPERTORIO", 10):
            self.assertEqual(escenario.preparar(self.lista)["hojas"], {})

    def test_inicio_desde_la_ventana_tiene_plazo_incluso_si_el_arranque_falla(self):
        def sistema(operacion, unidad):
            self.assertEqual(escenario.espera_ventana(), operacion == "start")
            return subprocess.CompletedProcess([], 1, "", "rechazado")

        with mock.patch.object(programa, "sistema", side_effect=sistema):
            self.assertFalse(programa.encender(con_ventana=True)["activo"])
        self.assertFalse(escenario.ruta_espera().exists())

    def test_apunte_privado_y_caducidad(self):
        d = escenario.preparar(self.lista)
        self.assertIsNone(d["retomar"])
        self.assertFalse(escenario.marcar("letra", 0, 0))
        self.assertTrue(escenario.marcar(d["huella"], 3, 1))
        ruta = escenario.ruta_pausa()
        self.assertEqual(ruta.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("Primera", ruta.read_text())
        self.assertEqual(escenario.preparar(self.lista)["retomar"], {"numero": 3, "renglon": 1})
        self.assertIsNone(escenario.preparar(self.lista[::-1])["retomar"])
        with mock.patch.object(escenario.time, "time", return_value=json.loads(ruta.read_text())["fecha"] + 13 * 3600):
            self.assertIsNone(escenario.preparar(self.lista)["retomar"])
        self.una.write_text("versión distinta")
        self.assertIsNone(escenario.preparar(self.lista)["retomar"])
        ruta.write_text("interrumpido")
        self.assertIsNone(escenario.preparar(self.lista)["retomar"])

    def test_fallo_al_guardar_no_detiene_el_concierto(self):
        with mock.patch.object(escenario.comun, "escribir_json", side_effect=OSError("disco lleno")):
            self.assertFalse(escenario.marcar("a" * 64, 0, 5))

    def test_salida_intencional_pierde_la_marca_solo_si_funciona(self):
        escenario.marcar("a" * 64, 0, 5)
        with mock.patch.object(programa, "sistema", return_value=subprocess.CompletedProcess([], 1, "", "falló")):
            self.assertIn("error", programa.apagar())
            self.assertTrue(escenario.ruta_pausa().exists())
        with mock.patch.object(programa, "sistema", return_value=subprocess.CompletedProcess([], 0, "", "")):
            self.assertFalse(programa.apagar()["activo"])
            self.assertFalse(escenario.ruta_pausa().exists())

    def test_aviso_si_se_va_a_cerrar_otro_modo_durante_una_toma(self):
        def nodo(nombre, clase):
            return {"info": {"state": "running", "props": {"node.name": nombre, "media.class": clase}}}
        nodos = [nodo("andromeda-pulso", "Stream/Input/Audio"), nodo("usb", "Audio/Source"), nodo("salida", "Audio/Sink")]
        estado = escenario.audio(nodos, "usb")
        self.assertTrue(estado["fuente"] and estado["salida"])
        self.assertFalse(estado["grabando"])
        self.assertFalse(escenario.audio(nodos, "otra")["fuente"])
        nodos.append(nodo("DAW", "Stream/Input/Audio"))
        with mock.patch.object(programa.modo, "actual", return_value="eco"), mock.patch.object(programa.estudio, "nodos", return_value=nodos), \
                mock.patch.object(programa, "sistema", return_value=subprocess.CompletedProcess([], 0, "", "")) as sistema:
            self.assertEqual(programa.encender()["error"], "grabando")
            sistema.assert_not_called()
            programa.encender(aunque_grabe=True)
            sistema.assert_called_with("start", escenario.UNIDAD)


class Ajustes(unittest.TestCase):
    def test_solo_acepta_lo_que_existe(self):
        with CasaDePrueba():
            self.assertEqual(escenario.ajustes(), escenario.DE_FABRICA)
            a = escenario.guardar({"nombre": "Yo", "escena": "luces", "tamano": 9, "tinta": "rosa", "letra_publico": "si", "otra": 1, "pantallas": {"HDMI-A-1": "telon"}})
            self.assertEqual((a["nombre"], a["escena"], a["tamano"], a["tinta"], a["letra_publico"], a["pantallas"]), ("Yo", "luces", 2.2, "blanca", False, {"HDMI-A-1": "telon"}))
            self.assertNotIn("otra", a)
            escenario.ruta_config().write_text("roto{")
            self.assertEqual(escenario.ajustes(), escenario.DE_FABRICA)

    def test_apagado(self):
        with CasaDePrueba():
            self.assertEqual(escenario.estado(), {"activo": False})


@unittest.skipUnless(np, "hace falta numpy")
class Pulso(unittest.TestCase):
    TASA = 48000

    def musica(self, segundos=8, fuerza=1.0):
        """Bombo cada medio segundo, un bajo sostenido y un platillo a contratiempo."""
        rng = np.random.default_rng(3)
        n = int(segundos * self.TASA)
        x, tiempo = 0.06 * np.sin(2 * math.pi * 55 * np.arange(n) / self.TASA), np.arange(int(0.25 * self.TASA)) / self.TASA
        bombo = np.sin(2 * math.pi * (48 * tiempo + 5 * (1 - np.exp(-tiempo / 0.03)))) * np.exp(-tiempo / 0.09)
        platillo = rng.normal(0, 1, len(tiempo)) * np.exp(-tiempo / 0.03) * 0.25
        bombos = np.arange(0.5, segundos - 0.3, 0.5)
        for cuando in bombos:
            i = int(cuando * self.TASA)
            x[i:i + len(tiempo)] += 0.7 * bombo
            j = i + self.TASA // 4
            x[j:j + len(tiempo)] += platillo[:len(x) - j]
        return np.repeat((x * fuerza)[:, None], 2, axis=1), bombos

    def golpes(self, cuadros, clave):
        """Los momentos en que entra un golpe."""
        v = [q[clave] for q in cuadros]
        return [i * pulso.SALTO / self.TASA for i in range(1, len(v)) if v[i] == 1.0 and v[i - 1] < 1.0]

    def test_oye_cada_bombo_con_cualquier_volumen(self):
        for fuerza in (1.0, 0.05):
            audio, bombos = self.musica(fuerza=fuerza)
            cuadros = pulso.Pulso().oir(audio)
            vistos = self.golpes(cuadros, "golpe")
            self.assertEqual(len(vistos), len(bombos), fuerza)
            for visto, real in zip(vistos, bombos, strict=True):
                self.assertLess(abs(visto - real), 0.06)
            self.assertAlmostEqual(len(self.golpes(cuadros, "chispa")), len(bombos), delta=1)
            self.assertGreater(max(q["volumen"] for q in cuadros), 0.3)

    def test_el_silencio_se_queda_quieto(self):
        p = pulso.Pulso()
        cuadros = p.oir(np.random.default_rng(1).normal(0, 0.00005, (self.TASA * 2, 2)))
        self.assertLess(max(max(q["volumen"], q["golpe"], *q["bandas"]) for q in cuadros), 0.02)

    def test_da_lo_mismo_en_pedazos(self):
        audio, _ = self.musica(2)
        uno, otro = pulso.Pulso(), pulso.Pulso()
        a = uno.oir(audio)
        b = [q for i in range(0, len(audio), 700) for q in otro.oir(audio[i:i + 700])]
        self.assertEqual([pulso.escribir(q, True) for q in a], [pulso.escribir(q, True) for q in b])

    def test_como_viaja(self):
        cuadro = {"volumen": 0.5, "golpe": 1, "chispa": 0, "bandas": np.linspace(0, 1, 8), "onda": np.zeros((pulso.PUNTOS, 2))}
        self.assertEqual(pulso.escribir(cuadro)[:6], "80ff00")
        self.assertEqual(len(pulso.escribir(cuadro)), 22)             # así lo lee main.qml
        self.assertEqual(len(pulso.escribir(cuadro, True)), 22 + 4 * pulso.PUNTOS)


# ── De punta a punta ─────────────────────────────────────────────────────────
class DePuntaAPunta(Escritorio):
    PROGRAMA = "usr/bin/andromeda-escenario"
    CARPETA = "andromeda-escenario"
    SONIDOS = '{"channels":["MONO"],"mute":false,"volumes":[0.4]}'
    # El volumen de los avisos es un archivo.
    FINGIDOS = {"pw-metadata": '''#!/bin/sh
if [ -n "$5" ]; then echo "$6" > "$FINGIDO/tipo"; echo "$5" > "$FINGIDO/sonidos"; else echo "update: id:0 key:'$4' value:'$(cat "$FINGIDO/sonidos")' type:'Spa:String:JSON'"; fi
'''}
    ARCHIVOS = {"sonidos": SONIDOS}

    def sonidos(self):
        return json.loads((self.fingido / "sonidos").read_text())

    def encender(self, cuantos=5):
        servicio = self.servir()
        espera(lambda: sum(escenario.estado().get("puesto", {}).values()) == cuantos and not escenario.estado()["esperando"])
        return servicio

    def test_calla_todo_y_lo_devuelve(self):
        servicio = self.encender()
        self.assertEqual(self.diarios("pide"), ["avisos", "bloqueo", "energia", "suspension"])
        self.assertEqual(self.diarios("perfil"), ["performance"])
        self.assertEqual(self.sonidos(), {"channels": ["MONO"], "mute": True, "volumes": [0.4]})
        self.assertTrue((self.marca / "activo").exists())
        servicio.send_signal(signal.SIGTERM)
        servicio.wait(10)
        self.soltar()
        espera(lambda: self.diarios("suelta") == ["avisos", "bloqueo", "energia", "suspension"])
        self.assertEqual(self.sonidos(), json.loads(self.SONIDOS))
        self.assertFalse(escenario.ruta_estado().exists() or (self.marca / "activo").exists())
        self.assertNotIn(" start ", (self.fingido / "ordenes").read_text())

    def test_con_bateria_no_gasta_de_mas(self):
        (self.fingido / "bateria").write_text("si\n")
        self.encender(4)
        self.assertEqual(self.diarios("pide"), ["avisos", "bloqueo", "suspension"])

    def test_si_la_ventana_se_cierra_se_apaga_solo(self):
        servicio = self.encender()
        conexion, remoto = self.llamar(escenario.NOMBRE_BUS, escenario.OBJETO)
        self.assertTrue(json.loads(remoto.Acompanar())["ventana"])
        conexion.close()
        servicio.wait(12)
        self.soltar()
        self.assertFalse(self.sonidos()["mute"])

    def test_solo_la_ventana_acompanante_marca_y_sobrevive_al_fallo(self):
        servicio = self.encender()
        conexion, remoto = self.llamar(escenario.NOMBRE_BUS, escenario.OBJETO)
        self.addCleanup(conexion.close)
        self.assertFalse(remoto.Marcar("b" * 64, 5, 9))
        remoto.Acompanar()
        self.assertTrue(remoto.Marcar("b" * 64, 5, 9))
        servicio.kill()
        servicio.wait(10)
        self.soltar()
        self.assertEqual(json.loads(escenario.ruta_pausa().read_text())["renglon"], 9)

    def test_la_actualizacion_que_detuvo_la_retoma(self):
        (self.fingido / "actualizador").write_text("active\n")
        servicio = self.encender()
        self.assertIn("stop --no-block uupd.service", (self.fingido / "ordenes").read_text())
        servicio.kill()
        servicio.wait(10)
        self.soltar()
        self.assertIn("start --no-block uupd.service", (self.fingido / "ordenes").read_text())
        self.assertFalse(self.sonidos()["mute"])

    def test_los_dos_modos_detienen_las_actualizaciones(self):
        for unidad in ("uupd", "rpm-ostreed-automatic"):
            texto = (RAIZ / f"usr/lib/systemd/system/{unidad}.service.d/20-andromeda-estudio.conf").read_text()
            for modo in ("estudio", "escenario"):
                self.assertIn(f"ConditionPathExistsGlob=!/run/user/*/andromeda-{modo}/activo", texto)


@unittest.skipUnless(np, "hace falta numpy")
class Reconectar(Escritorio):
    CARPETA = "andromeda-escenario"
    FINGIDOS = {"pw-dump": '#!/bin/sh\ncat "$FINGIDO/nodos"\n',
                "pw-record": '''#!/bin/sh
echo "$*" >> "$FINGIDO/abiertos"
exec sleep 90
'''}

    def test_vuelve_la_misma_entrada_sin_abrir_otro_microfono(self):
        def conectar(*nombres):
            datos = [{"info": {"props": {"node.name": nombre, "media.class": "Audio/Source"}}} for nombre in nombres]
            (self.fingido / "nodos").write_text(json.dumps(datos))

        conectar("portatil", "usb-guitarra")
        servicio = subprocess.Popen([sys.executable, "-B", str(RAIZ / "usr/bin/andromeda-escenario"), "pulso"])
        self.addCleanup(lambda: servicio.poll() is None and (servicio.terminate(), servicio.wait(timeout=5)))
        import dbus
        bus = dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        self.addCleanup(bus.close)
        espera(lambda: bus.name_has_owner(pulso.NOMBRE_BUS))
        remoto = dbus.Interface(bus.get_object(pulso.NOMBRE_BUS, pulso.OBJETO), pulso.NOMBRE_BUS)
        remoto.Fuente("usb-guitarra")
        remoto.Mirar(False)
        abiertos = self.fingido / "abiertos"
        espera(abiertos.exists)
        conectar("portatil")
        espera(lambda: not json.loads(remoto.Fuente(""))["oyendo"])
        self.assertEqual(json.loads(remoto.Fuente(""))["fuente"], "usb-guitarra")
        conectar("usb-guitarra", "portatil")
        espera(lambda: len(abiertos.read_text().splitlines()) == 2)
        self.assertTrue(json.loads(remoto.Fuente(""))["oyendo"])
        for linea in abiertos.read_text().splitlines():
            self.assertIn("--target usb-guitarra", linea)
            self.assertIn('"node.dont-fallback": true', linea)
        remoto.Dejar()
        self.assertFalse(json.loads(remoto.Fuente(""))["oyendo"])


class Orden(unittest.TestCase):
    def correr(self, *partes, idioma="es_MX.UTF-8"):
        return subprocess.run([sys.executable, "-B", str(RAIZ / "usr/bin/andromeda-escenario"), *partes], capture_output=True, text=True, check=False,
                              env={**os.environ, "LANG": idioma, "LC_ALL": "", "LC_MESSAGES": "", "LANGUAGE": ""})

    def test_revision_en_dos_idiomas_y_en_json(self):
        with CasaDePrueba():
            ruta = letras.ruta_repertorio()
            ruta.parent.mkdir(parents=True)
            ruta.write_text("Intro\n")
            self.assertIn("Intro · sin letra", self.correr("revisar").stdout)
            self.assertIn("Intro · no lyrics", self.correr("check", idioma="en_US.UTF-8").stdout)
            datos = json.loads(self.correr("check", "--json").stdout)
            self.assertEqual(datos["avisos"], [{"numero": 0, "motivo": "falta", "titulo": "Intro"}])
            self.assertNotIn("hojas", datos)


    def test_en_los_dos_idiomas(self):
        with CasaDePrueba():
            self.assertIn("apagado", self.correr().stdout)
            self.assertIn("empty: put your lyrics in", self.correr(idioma="en_US.UTF-8").stdout)
            self.assertEqual(self.correr("bailar").returncode, 2)
            self.assertIn("andromeda escenario on", self.correr("ayuda").stdout)
            letra = letras.carpetas()[0] / "Faro.cho"
            letra.parent.mkdir(parents=True)
            letra.write_text(FARO, encoding="utf-8")
            dicho = self.correr("letra", "faro").stdout
            self.assertLess(dicho.index("Am"), dicho.index("Prende la luz"))


if __name__ == "__main__":
    unittest.main()
