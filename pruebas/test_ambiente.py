"""El ambiente y la música de cada tema: que los sonidos estén y cierren bien, que la mezcla nunca truene, que se
calle cuando debe y que el servicio de verdad lo haga todo, con unas bocinas y un PipeWire de mentira."""

import contextlib
import io
import json
import math
import os
import signal
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from apoyo import RAIZ, CasaDePrueba, cargar
from escritorio import Escritorio, dbus, espera

os.environ["ANDROMEDA_AMBIENTE"] = str(RAIZ / "usr/share/andromeda/ambiente")

import numpy as np  # noqa: E402
from test_suena import Mesa  # noqa: E402

from andromeda import ambiente, suena, temas  # noqa: E402

try:
    from andromeda import grafo_vivo
except ImportError:                                          # sin PyGObject
    grafo_vivo = None

programa = cargar("usr/bin/andromeda-ambiente")
CARPETA = ambiente.CARPETA
TASA, BLOQUE = ambiente.TASA, ambiente.TASA // 10


def fuerza(y):
    """Qué tan fuerte, en decibeles."""
    return 20 * math.log10(math.sqrt(float(np.mean(np.square(y, dtype=np.float64)))) + 1e-9)


class Archivos(unittest.TestCase):
    def test_todos_los_temas_tienen_lo_suyo(self):
        self.assertEqual(set(ambiente.temas()), {tema["id"] for tema in temas.lista()})
        self.assertEqual([x[0] for x in ambiente.lista("musica")], [tema["id"] for tema in temas.lista()], "en el orden de los temas")
        dichos = set()
        for tema, suyo in ambiente.temas().items():
            for cual in ambiente.CUALES:
                self.assertTrue(suyo[cual]["es"] and suyo[cual]["en"], tema)
                self.assertNotIn(suyo[cual]["es"], dichos, "dos con el mismo nombre")
                dichos.add(suyo[cual]["es"])

    def test_no_falta_ni_sobra_ningun_archivo(self):
        nombrados = set()
        for tema in ambiente.temas():
            d = ambiente.leer(tema)
            nombrados |= {c["archivo"] for c in d["camas"]} | {a for s in d["sucesos"] for a, _ in s["archivos"]} | set(d["musica"]["archivos"])
        self.assertEqual(nombrados, {str(p.relative_to(CARPETA)) for p in CARPETA.rglob("*.oga")})
        self.assertLess(sum((CARPETA / a).stat().st_size for a in nombrados), 48e6, "se está poniendo pesado")
        for archivo in nombrados:
            suyo = ambiente.Archivo(CARPETA / archivo)       # a 48 kHz, de uno o dos canales: si no, truena
            self.assertGreater(suyo.cuadros, TASA / 20, archivo)
            suyo.cierra()

    def test_ninguna_nota_trae_un_chasquido(self):
        """Un milésimo de segundo que sobresale mucho de lo que canta la nota se oye como un tronido."""
        for tema in ambiente.temas():
            for archivo in ambiente.leer(tema)["musica"]["archivos"]:
                suyo = ambiente.Archivo(CARPETA / archivo)
                y = suyo.lee(suyo.cuadros)
                suyo.cierra()
                energia = np.cumsum(np.square(y, dtype=np.float64).mean(1))
                canta = float((energia[TASA // 12:] - energia[:-(TASA // 12)]).max()) / (TASA // 12)
                self.assertLess(20 * math.log10(float(abs(y).max()) / math.sqrt(canta)), 12.5, archivo)

    def test_las_camas_se_muerden_la_cola(self):
        for tema in ambiente.temas():
            for cama in ambiente.leer(tema)["camas"]:
                largo = ambiente.Archivo(CARPETA / cama["archivo"])
                self.assertGreaterEqual(largo.cuadros, cama["vuelta"] + ambiente.UNION, cama["archivo"])
                largo.cierra()
                principio, cola = ambiente.Archivo(CARPETA / cama["archivo"]), ambiente.Archivo(CARPETA / cama["archivo"], cama["vuelta"])
                a, b = principio.lee(ambiente.UNION), cola.lee(ambiente.UNION)
                # Son lo mismo dos veces (el compresor las deja casi iguales): al cruzarlas no se nota nada.
                self.assertLess(fuerza(a - b), fuerza(a) - 9, cama["archivo"])


class Partituras(unittest.TestCase):
    def test_la_pieza_va_en_orden_y_dentro_de_sus_notas(self):
        for tema in ambiente.temas():
            pieza = ambiente.leer(tema)["musica"]
            toca, antes, usadas = ambiente.toca(pieza, np.random.default_rng(3)), 0.0, set()
            for _ in range(1500):
                cuando, nota, volumen, lugar, _ = next(toca)
                self.assertGreaterEqual(cuando, antes - 1e-6, tema)
                self.assertLess(cuando - antes, 36, f"{tema}: un hueco demasiado largo")
                self.assertTrue(0 <= nota < len(pieza["archivos"]) and abs(lugar) <= 1 and -60 < volumen < 24, tema)
                antes = max(antes, cuando)
                usadas.add(nota)
            self.assertGreater(len(usadas), 8, f"{tema}: siempre las mismas notas")

    def test_cada_vuelta_tiene_quien_la_toque(self):
        self.assertEqual([ambiente._turno(voz)[:2] for voz in ("canta", "canta@2", "eco@0-16")], [("canta", 0), ("canta", 2), ("eco", 0)])
        self.assertEqual((ambiente._turno("eco@0-16")[2], ambiente._turno("canta@2")[2] > 1000), (16, True))
        for tema in ambiente.temas():
            pieza = ambiente.leer(tema)["musica"]
            for de, a, voces in pieza["vueltas"]:
                self.assertTrue(0 <= de < a <= len(pieza["acordes"]), tema)
                for voz, entra, sale in map(ambiente._turno, voces):
                    self.assertTrue(any(acorde.get(voz) for acorde in pieza["acordes"][de:a][entra:sale]), f"{tema}: {voz} nunca toca")
            for acorde in pieza["acordes"]:
                if "melodia" in acorde:
                    self.assertAlmostEqual(sum(dura for *_, dura in acorde["melodia"]), pieza["compas"], msg=f"{tema}: un compás cojo")

    def test_cada_nota_dice_con_que_mano_se_toca(self):
        for tema in ambiente.temas():
            pieza = ambiente.leer(tema)["musica"]
            self.assertEqual(len(pieza["manos"]), len(pieza["archivos"]), tema)
            for archivo, mano in zip(pieza["archivos"], pieza["manos"], strict=True):
                if mano is None:
                    self.assertIn("/colchon-", archivo, "solo un colchón se queda sin quien lo apague")
                else:
                    tono, quien, cerca, tarda, _ = mano
                    self.assertTrue(archivo.endswith(f"-{tono}.oga") and quien and cerca >= 0 and 0.1 <= tarda <= 2, archivo)

    def test_quien_toca_tambien_apaga(self):
        """Dos notas de junto, en las mismas manos, nunca se quedan sonando una encima de la otra: un mi y un fa raspan."""
        for tema in ambiente.temas():
            concierto = ambiente.Concierto(ambiente.leer(tema), CARPETA, np.random.default_rng(8))
            apagadas = 0
            for _ in range(240):
                concierto.suena(TASA, True)
                suenan = [n for n in concierto.notas if n.mano]
                apagadas += sum(n.dedo is not None for n in suenan)
                for vieja in suenan:
                    for nueva in suenan:
                        if vieja.mano[1] == nueva.mano[1] and abs(vieja.mano[0] - nueva.mano[0]) <= nueva.mano[2] and vieja.edad - nueva.edad > TASA // 4:
                            self.assertIsNotNone(vieja.dedo, f"{tema}: {vieja.mano} debajo de {nueva.mano}")
            self.assertGreater(apagadas, 0, tema)

    def test_nunca_es_igual_salvo_con_la_misma_semilla(self):
        pieza = ambiente.leer("papel")["musica"]

        def vuelta(semilla):
            toca = ambiente.toca(pieza, np.random.default_rng(semilla))
            return [next(toca) for _ in range(120)]
        self.assertEqual(vuelta(5), vuelta(5))
        self.assertNotEqual([x[1] for x in vuelta(5)], [x[1] for x in vuelta(6)])


class LaMezcla(unittest.TestCase):
    @staticmethod
    def rato(mezcla, segundos):
        return np.vstack([mezcla.bloque(BLOQUE) for _ in range(round(segundos * 10))])

    def test_cada_tema_suena_parejo_y_sin_tronar(self):
        for tema in ambiente.temas():
            for cual, entre in (("ambiente", (-38, -20)), ("musica", (-38, -17))):
                mezcla = ambiente.Mezcla(CARPETA, 11, lambda: True)
                mezcla.pon(cual, tema)
                mezcla.volumen(cual, 1, 0.5)
                y = self.rato(mezcla, 40)[TASA * 8:]
                self.assertLess(float(abs(y).max()), 0.99, f"{tema}: {cual}")
                self.assertTrue(entre[0] < fuerza(y) < entre[1], f"{tema}: {cual} a {fuerza(y):.1f} dB")

    def test_el_dedo_apaga_sin_cortar(self):
        ruta = CARPETA / ambiente.leer("papel")["musica"]["archivos"][0]
        y = []
        for apaga in (False, True):
            nota, trozos = ambiente.Nota(ruta, 0, espera=700), []
            for i in range(30):
                if apaga and i == 10:
                    nota.apaga(1234, 0.4)
                    nota.apaga(0, 0.01)                      # ya se iba: el segundo dedo no cambia nada
                trozos.append(np.zeros((BLOQUE, 2), np.float32))
                if not nota.suena(trozos[-1]):
                    break
            y.append(np.vstack(trozos))
        entera, apagada = y
        desde, hasta = 10 * BLOQUE + 1234, 10 * BLOQUE + 1234 + int(0.4 * TASA)
        self.assertFalse(entera[:700].any())
        self.assertTrue(np.array_equal(entera[:desde], apagada[:desde]))
        self.assertFalse(apagada[hasta:].any())
        self.assertLess(len(apagada), len(entera), "ya callada, se suelta")
        medio = slice(desde + int(0.19 * TASA), desde + int(0.21 * TASA))
        self.assertAlmostEqual(fuerza(apagada[medio]) - fuerza(entera[medio]), -6, delta=0.6)

    def test_encender_y_apagar_van_caminando(self):
        mezcla = ambiente.Mezcla(CARPETA, 2, lambda: True)
        self.assertTrue(mezcla.muda)
        self.assertFalse(mezcla.bloque(BLOQUE).any())
        mezcla.pon("ambiente", "lino")
        mezcla.volumen("ambiente", 0.8)
        y = self.rato(mezcla, 6)
        self.assertLess(fuerza(y[:TASA // 5]), fuerza(y[-TASA:]) - 15, "empezó de golpe")
        mezcla.volumen("ambiente", 0)
        y = self.rato(mezcla, 2)
        self.assertGreater(fuerza(y[:TASA // 10]), -60, "se cortó de golpe")
        self.assertFalse(y[-TASA // 5:].any())
        self.assertTrue(mezcla.muda)

    def test_de_un_tema_a_otro_no_hay_silencio(self):
        mezcla = ambiente.Mezcla(CARPETA, 2, lambda: True)
        mezcla.pon("ambiente", "lino")
        mezcla.volumen("ambiente", 1, 0.1)
        antes = fuerza(self.rato(mezcla, 6)[-TASA * 2:])
        mezcla.pon("ambiente", "cristal")
        y = self.rato(mezcla, 6)
        for i in range(12):
            self.assertGreater(fuerza(y[i * TASA // 2:(i + 1) * TASA // 2]), antes - 14, f"a los {i / 2} segundos")
        self.assertEqual(len(mezcla.canales["ambiente"].suenan), 1, "el de antes ya se fue")

    def test_callarse_y_volver(self):
        mezcla = ambiente.Mezcla(CARPETA, 2, lambda: True)
        for cual in ambiente.CUALES:
            mezcla.pon(cual, "papel")
            mezcla.volumen(cual, 1, 0.1)
        self.rato(mezcla, 5)
        mezcla.calla(0.25)
        self.assertFalse(self.rato(mezcla, 0.6)[-BLOQUE:].any())
        self.assertTrue(mezcla.muda)
        mezcla.vuelve(1)
        self.assertGreater(fuerza(self.rato(mezcla, 8)[-TASA * 2:]), -45)

    def test_de_noche_es_otro_lugar(self):
        distintos = 0
        for tema in ambiente.temas():
            d = ambiente.leer(tema)
            if any(x.get("cuando") for x in (*d["camas"], *d["sucesos"])):
                distintos += 1
                ratos = []
                for de_dia in (True, False):
                    mezcla = ambiente.Mezcla(CARPETA, 4, lambda si=de_dia: si)
                    mezcla.pon("ambiente", tema)
                    mezcla.volumen("ambiente", 1, 0.1)
                    ratos.append(self.rato(mezcla, 20))
                self.assertFalse(np.array_equal(*ratos), tema)
        self.assertGreaterEqual(distintos, 2)
        self.assertEqual([ambiente.es_de_dia(h) for h in (3, 6, 7, 12, 18, 19, 23)], [False, False, True, True, True, False, False])

    def test_muy_fuerte_se_redondea(self):
        y = ambiente._sin_tronar(np.linspace(-4, 4, 4000, dtype=np.float32)[:, None].repeat(2, 1))
        self.assertLessEqual(float(abs(y).max()), 0.991)
        self.assertTrue((np.diff(y[:, 0]) >= 0).all())


class Reglas(unittest.TestCase):
    def setUp(self):
        self.mesa = Mesa()
        self.mesa.salida("alsa_output.bocinas", "Bocinas", puesta=True)

    def razon(self, ignorar=()):
        return ambiente.razon(suena.Grafo(self.mesa.objetos), ignorar)

    def programa(self, nombre, clase="Stream/Output/Audio", **mas):
        return self.mesa.nodo(nombre, clase, sale=("output_FL", "output_FR"), application_name=nombre, **mas)

    def test_se_puede_tocar(self):
        self.assertIsNone(self.razon())

    def test_otro_programa_suena(self):
        self.programa("Firefox")
        modo, quien, clave = self.razon()
        self.assertEqual((modo, quien), ("otro", "Firefox"))
        self.assertIsNone(self.razon({clave}), "pidió que no se callara por él")

    def test_uno_que_no_se_oye_no_cuenta(self):
        self.programa("Firefox", pulse_corked=True)
        self.programa("Discord", mudo=True)
        self.programa("VLC", volumen=0)
        self.programa("Spotify", estado="idle")
        self.programa(ambiente.NODO)
        self.assertIsNone(self.razon())

    def test_el_microfono_manda(self):
        self.programa("Firefox")
        self.mesa.nodo("Zoom", "Stream/Input/Audio", entra=("input_FL",), application_name="Zoom")
        self.assertEqual(self.razon()[:2], ("microfono", "Zoom"))

    def test_quien_solo_escucha_no_cuenta(self):
        for nombre in ambiente.OYEN:
            self.mesa.nodo(nombre, "Stream/Input/Audio", entra=("input_FL",), application_name="Andromeda")
        self.mesa.nodo("medidor", "Stream/Input/Audio", entra=("input_FL",), application_name="Medidor", stream_monitor=True)
        self.assertIsNone(self.razon())

    def test_sin_por_donde_sonar(self):
        self.mesa = Mesa()
        self.assertEqual(self.razon()[0], "salida")
        self.mesa.salida("alsa_output.bocinas", "Bocinas", puesta=True, mudo=True)
        self.assertEqual(self.razon()[0], "mudo")

    def test_los_tiempos(self):
        d = ambiente.Decision()
        otro, microfono = ("otro", "Firefox", "firefox"), ("microfono", "Zoom", "zoom")
        self.assertIsNone(d.poner(otro, 0.0))
        self.assertIsNone(d.poner(None, 0.5), "un aviso cortito no lo calla")
        self.assertIsNone(d.poner(otro, 1.0))
        self.assertTrue(d.pendiente)
        self.assertEqual(d.poner(otro, 1.9)[0], "calla")
        self.assertEqual(d.callado, otro)
        self.assertIsNone(d.poner(None, 3.0))
        self.assertIsNone(d.poner(otro, 6.0), "volvió a sonar: la espera empieza de nuevo")
        self.assertIsNone(d.poner(None, 7.0))
        self.assertIsNone(d.poner(None, 14.0))
        self.assertEqual(d.poner(None, 15.1)[0], "vuelve")
        self.assertEqual(d.poner(microfono, 20.0)[0], "calla", "el micrófono no espera")
        self.assertIsNone(d.poner(otro, 21.0))
        self.assertEqual(d.callado, otro, "sigue callado, por otra razón")
        d.perdonar()
        self.assertEqual(d.poner(None, 21.1), ("vuelve", 1.5), "si lo pidió la persona, no se espera")
        d.perdonar()
        self.assertIsNone(d.callado)
        self.assertIsNone(d.poner(None, 22.0))
        self.assertEqual(d.poner(microfono, 23.0)[0], "calla")
        d.perdonar()
        self.assertIsNone(d.poner(otro, 23.1), "perdonó a uno, pero suena otro")
        self.assertIsNone(d.poner(None, 24.0))

    def test_cada_razon_se_explica(self):
        for modo in ambiente.MODOS:
            self.assertGreater(len(ambiente.explica((modo, "Firefox", "firefox"))), 10)


class Ajustes(unittest.TestCase):
    def test_lo_que_no_se_entiende_queda_como_de_fabrica(self):
        for malo in (None, 3, [], "x", {"ambiente": 4, "musica": {"volumen": "mucho", "de": "../../etc", "encendido": "si"}, "ignorar": {"a": 1}},
                     {"musica": {"volumen": float("nan")}}, {"musica": {"volumen": True}}):
            self.assertEqual(ambiente.limpia(malo), ambiente.DE_FABRICA, malo)
        self.assertEqual(ambiente.limpia({"musica": {"volumen": 450}})["musica"]["volumen"], 100)
        self.assertEqual(ambiente.limpia({"musica": {"volumen": -3.7}})["musica"]["volumen"], 0)

    def test_de_fabrica_no_suena_nada(self):
        self.assertFalse(any(ambiente.DE_FABRICA[cual]["encendido"] for cual in ambiente.CUALES))

    def test_cambiar_solo_toca_lo_que_se_pide(self):
        antes = ambiente.limpia({"musica": {"encendido": True, "volumen": 30, "de": "lino"}, "ignorar": ["firefox"]})
        luego = ambiente.cambiar(antes, {"musica": {"volumen": 44}})
        self.assertEqual(luego["musica"], {"encendido": True, "volumen": 44, "de": "lino"})
        self.assertEqual((luego["ambiente"], luego["ignorar"]), (antes["ambiente"], ["firefox"]))
        self.assertEqual(ambiente.cambiar(antes, ["no"]), antes)

    def test_la_marca_esta_mientras_algo_suene(self):
        with CasaDePrueba():
            ambiente.guardar({"musica": {"encendido": True}})
            self.assertTrue(ambiente.ruta_marca().exists())
            self.assertTrue(ambiente.ajustes()["musica"]["encendido"])
            ambiente.guardar({})
            self.assertFalse(ambiente.ruta_marca().exists())


class ElComando(unittest.TestCase):
    """Sin sesión gráfica: contesta y guarda sin despertar a nadie."""

    def correr(self, *palabras):
        salida = io.StringIO()
        with mock.patch.object(sys, "argv", ["andromeda-ambiente", *palabras]), mock.patch.object(programa, "llamar", return_value=None), \
                contextlib.redirect_stdout(salida), contextlib.redirect_stderr(salida):
            try:
                codigo = programa.main()
            except SystemExit as fin:
                codigo = fin.code
        return codigo, salida.getvalue()

    def test_equilibrio_pausa_y_creacion_conserva_el_ambiente(self):
        with CasaDePrueba(), mock.patch.object(programa.modo, "actual", return_value="equilibrio") as actual:
            self.correr("ambiente", "on")
            self.assertEqual(programa.en_papel()["callado"]["por"], "equilibrio")
            self.assertEqual(ambiente.MODOS["equilibrio"], ambiente.MODOS["juegos"])
            for modo in ("creacion", "render", "normal"):
                actual.return_value = modo
                self.assertIsNone(programa.en_papel()["callado"])

    def test_lo_de_siempre(self):
        with CasaDePrueba():
            self.assertEqual(self.correr("ambiente", "on")[0], 0)
            self.correr("musica", "40")
            self.correr("musica", "de", "lino")
            self.correr("ambiente", "seguir", "Firefox")
            codigo, dicho = self.correr("--json")
            d = json.loads(dicho)
            self.assertEqual((codigo, d["ambiente"]["encendido"], d["musica"]["encendido"]), (0, True, False))
            self.assertEqual((d["musica"]["volumen"], d["musica"]["de"], d["musica"]["tema"]), (40, "lino", "lino"))
            self.assertEqual(len(d["ignorar"]), 1)
            self.assertEqual(len(d["musica"]["lista"]), len(temas.lista()))
            self.correr("musica", "de", "tema")
            self.correr("ambiente", "callarse", "Firefox")
            self.correr("callar")
            d = json.loads(self.correr("--json")[1])
            self.assertEqual((d["musica"]["de"], d["ignorar"], d["ambiente"]["encendido"]), ("", [], False))

    def test_lo_que_no_se_puede(self):
        with CasaDePrueba():
            codigo, dicho = self.correr("musica", "de", "marte")
            self.assertEqual(codigo, 2)
            self.assertIn("marte", dicho)
            self.assertEqual(self.correr("musica", "baila")[0], 2)
            self.assertIn("andromeda musica on", self.correr("ayuda")[1])


@unittest.skipUnless(grafo_vivo, "hace falta PyGObject")
class ElGrafoVivo(unittest.TestCase):
    def setUp(self):
        self.vivo = grafo_vivo.GrafoVivo(lambda: None)

    def llega(self, *objetos):
        return self.vivo.recibir(json.dumps(list(objetos), ensure_ascii=False).encode())

    def test_los_cambios_se_van_sumando(self):
        mesa = Mesa()
        mesa.salida("alsa_output.bocinas", "Bocinas", puesta=True)
        self.assertTrue(self.llega(*mesa.objetos))
        self.assertIsNone(ambiente.razon(self.vivo.grafo))
        ident = mesa.nodo("Firefox", "Stream/Output/Audio", sale=("output_FL",), application_name="Firefox")
        self.assertTrue(self.llega(*[o for o in mesa.objetos if o["id"] >= ident]))
        self.assertEqual(ambiente.razon(self.vivo.grafo)[0], "otro")
        self.assertTrue(self.llega({"id": ident, "type": None, "info": None}))
        self.assertIsNone(ambiente.razon(self.vivo.grafo))

    def test_que_alguien_se_asome_no_es_un_cambio(self):
        self.assertFalse(self.llega({"id": 90, "type": "PipeWire:Interface:Client", "info": {"props": {"application.name": "pw-dump"}}}))
        self.assertFalse(self.llega({"id": 90, "type": None, "info": None}))

    def test_a_medias_y_con_acentos_partidos(self):
        datos = json.dumps([{"id": 1, "type": "PipeWire:Interface:Node", "info": {"props": {"node.description": "Bocinas de atrás"}}}], ensure_ascii=False).encode()
        self.assertFalse(any(self.vivo.recibir(datos[i:i + 1]) for i in range(len(datos) - 1)))
        self.assertTrue(self.vivo.recibir(datos[-1:] + b"\n["))
        self.assertEqual(self.vivo.objetos[1]["info"]["props"]["node.description"], "Bocinas de atrás")

    def test_los_ajustes_llegan_de_a_uno(self):
        def ajuste(clave, valor):
            return {"id": 38, "type": "PipeWire:Interface:Metadata", "props": {"metadata.name": "default"}, "metadata": [{"subject": 0, "key": clave, "value": valor}]}
        self.llega(ajuste("default.audio.sink", {"name": "a"}))
        self.llega(ajuste("default.audio.source", {"name": "b"}))
        self.llega(ajuste("default.audio.sink", {"name": "c"}))
        self.assertEqual({d["key"]: d["value"]["name"] for d in self.vivo.objetos[38]["metadata"]}, {"default.audio.sink": "c", "default.audio.source": "b"})
        self.llega(ajuste("default.audio.source", None))
        self.assertEqual([d["key"] for d in self.vivo.objetos[38]["metadata"]], ["default.audio.sink"])


# Unas bocinas que van al paso de la música, a cinco veces su velocidad, y anotan qué tan fuerte oyen.
PW_CAT = f'''#!{sys.executable} -B
import math, os, sys, time
import numpy as np
carpeta = os.environ["FINGIDO"]
anota = open(carpeta + "/oido", "a", buffering=1)
print("abre", file=anota)
while True:
    datos = sys.stdin.buffer.read({BLOQUE * 8})
    if len(datos) < {BLOQUE * 8}:
        break
    print(round(20 * math.log10(float(np.sqrt(np.mean(np.frombuffer(datos, np.float32) ** 2))) + 1e-9), 1), file=anota)
    time.sleep(0.02)
print("cierra", file=anota)
'''
# Un PipeWire que cuenta lo que diga «grafo.json», y otra vez si cambia.
PW_DUMP = f'''#!{sys.executable} -B
import json, os, sys, time
ruta = os.environ["FINGIDO"] + "/grafo.json"
antes = {{}}
while True:
    ahora = {{o["id"]: o for o in json.load(open(ruta))}}
    cambio = [o for i, o in ahora.items() if antes.get(i) != o] + [{{"id": i, "type": None, "info": None}} for i in antes if i not in ahora]
    if cambio:
        print(json.dumps(cambio, ensure_ascii=False), flush=True)
    antes = ahora
    if "--monitor" not in sys.argv:
        break
    time.sleep(0.05)
'''


class ElServicio(Escritorio):
    PROGRAMA = "usr/bin/andromeda-ambiente"
    CARPETA = "andromeda-ambiente"
    FINGIDOS = {"pw-cat": PW_CAT, "pw-dump": PW_DUMP}
    ARCHIVOS = {"oido": "", "grafo.json": "[]"}

    def setUp(self):
        super().setUp()
        self.mesa = Mesa()
        self.mesa.salida("alsa_output.bocinas", "Bocinas", puesta=True)
        self.pasa()

    def pasa(self):
        """Lo que pasa en PipeWire, de una vez: nadie lo lee a medias."""
        nuevo = self.fingido / "grafo.nuevo"
        nuevo.write_text(json.dumps(self.mesa.objetos, ensure_ascii=False))
        nuevo.rename(self.fingido / "grafo.json")

    def oido(self):
        return (self.fingido / "oido").read_text().split()

    def suena(self):
        ultimos = self.oido()[-3:]
        return len(ultimos) == 3 and all(x[-1].isdigit() and float(x) > -70 for x in ultimos)

    def calla(self):
        return self.oido()[-1:] == ["cierra"]

    def test_un_dia_completo(self):
        servicio = self.servir()
        conexion = espera(lambda: self.conecta())
        pide = lambda cambios: json.loads(str(conexion.Cambiar(json.dumps(cambios))))  # noqa: E731
        como = lambda: json.loads(str(conexion.Estado()))  # noqa: E731
        d = como()
        self.assertFalse(d["ambiente"]["encendido"] or d["musica"]["encendido"])
        self.assertEqual(self.oido(), [], "apagado, no abre la tarjeta de sonido")

        d = pide({"ambiente": {"encendido": True, "volumen": 80}})
        self.assertIsNone(d["callado"])
        self.assertTrue(ambiente.ruta_marca().exists())
        espera(self.suena)

        # Un video en el navegador.
        ident = self.mesa.nodo("Firefox", "Stream/Output/Audio", sale=("output_FL",), application_name="Firefox")
        self.pasa()
        callado = espera(lambda: como()["callado"])
        self.assertEqual((callado["por"], callado["quien"]), ("otro", "Firefox"))
        espera(self.calla)                                   # y soltó la tarjeta
        self.assertIsNone(pide({"ignorar": [callado["clave"]]})["callado"] and None)
        espera(lambda: como()["callado"] is None, 3)         # lo pidió la persona: no espera los ocho segundos
        espera(self.suena)

        # Una llamada.
        llamada = self.mesa.nodo("Zoom", "Stream/Input/Audio", entra=("input_FL",), application_name="Zoom")
        self.pasa()
        self.assertEqual(espera(lambda: como()["callado"])["por"], "microfono")
        self.mesa.objetos = [o for o in self.mesa.objetos if o["id"] not in (ident, llamada)]
        self.pasa()
        espera(lambda: como()["callado"] is None)

        # El Modo Estudio, y al terminar vuelve.
        bus = dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        for servicio_bus, clave in (("Estudio", "estudio"), ("Modo.Equilibrio", "equilibrio")):
            bus.request_name("org.andromedalinux." + servicio_bus)
            self.assertEqual(espera(lambda: como()["callado"])["por"], clave)
            bus.release_name("org.andromedalinux." + servicio_bus)
            espera(lambda: como()["callado"] is None)

        # Otro tema: el lugar cambia con él, y la música que se dejó fija, no.
        pide({"musica": {"encendido": True, "de": "papel"}})
        paquete = Path(os.environ["HOME"]) / ".config/kdedefaults"
        paquete.mkdir(parents=True)
        (paquete / "package").write_text("org.andromeda.lino.desktop")
        d = espera(lambda: (lambda x: x["tema"] == "lino" and x)(como()), 40)
        self.assertEqual((d["ambiente"]["tema"], d["musica"]["tema"]), ("lino", "papel"))

        pide({"ambiente": {"encendido": False}, "musica": {"encendido": False}})
        espera(self.calla)
        self.assertFalse(ambiente.ruta_marca().exists())
        servicio.send_signal(signal.SIGTERM)
        self.assertEqual(servicio.wait(5), 0)

    def conecta(self):
        # Si se le llama antes de que llegue, el bus levanta otro por su cuenta, sin los programas fingidos.
        if not dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"]).name_has_owner(ambiente.NOMBRE_BUS):
            return None
        try:
            return self.llamar(ambiente.NOMBRE_BUS, ambiente.OBJETO)[1]
        except dbus.DBusException:
            return None

    def test_si_ya_hay_uno_el_otro_se_va(self):
        self.servir()
        espera(self.conecta)
        self.assertEqual(self.servir().wait(10), 0)

    def test_al_entrar_con_algo_sonando_ni_empieza(self):
        ambiente.guardar({"ambiente": {"encendido": True}})
        self.mesa.nodo("Spotify", "Stream/Output/Audio", sale=("output_FL",), application_name="Spotify")
        self.pasa()
        self.servir()
        conexion = espera(self.conecta)
        self.assertEqual(espera(lambda: json.loads(str(conexion.Estado()))["callado"])["quien"], "Spotify")
        time.sleep(1)
        self.assertFalse(self.suena())


class ElWidget(unittest.TestCase):
    CARPETA = RAIZ / "usr/share/plasma/plasmoids/org.andromeda.ambiente/contents"

    def test_estan_todas_sus_fotos(self):
        medidas = {linea.split()[1]: json.loads(linea.split("=", 1)[1].rstrip().rstrip(";"))
                   for linea in (self.CARPETA / "ui/medidas.js").read_text().splitlines() if linea.startswith("var ")}
        for i in range(len(medidas["caracol"]["piezas"])):
            self.assertTrue((self.CARPETA / f"images/luz/{i:02d}.webp").is_file(), i)
        for i in range(medidas["cajita"]["cuadros"]):
            self.assertTrue((self.CARPETA / f"images/cajita/{i:02d}.webp").is_file(), i)
        self.assertEqual(len(medidas["caracol"]["centros"]), len(medidas["caracol"]["piezas"]) - 1)

    def test_se_puede_llamar_sin_sesion(self):
        with CasaDePrueba():
            hecho = subprocess.run([sys.executable, "-B", str(RAIZ / "usr/bin/andromeda-ambiente"), "--json"], capture_output=True, text=True, timeout=30, check=True)
            self.assertIn("lista", json.loads(hecho.stdout)["ambiente"])


if __name__ == "__main__":
    unittest.main()
