"""Sistema afinado: los nombres de las tonalidades, el oído (con canciones hechas aquí mismo),
los sonidos en su nueva tonalidad y que al apagarlo no quede nada."""

import contextlib
import ctypes
import io
import json
import math
import subprocess
import sys
import unittest
from unittest import mock

import numpy as np
from apoyo import RAIZ, CasaDePrueba, cargar

from andromeda import afinado, afinado_servicio, comun, oido, sonidos
from andromeda.afinado import Tono, leer_tono

programa = cargar("usr/bin/andromeda-afinado")

try:
    ctypes.CDLL("libsndfile.so.1")
    HAY_SNDFILE = True
except OSError:
    HAY_SNDFILE = False

MAYOR = ((0, 4, 7), (5, 9, 12), (0, 4, 7), (7, 11, 14))
MENOR = ((0, 3, 7), (5, 8, 12), (0, 3, 7), (7, 11, 14))


def cancion(tono, segundos=16, corte=0.5):
    """Tónica, subdominante, tónica y dominante, un segundo cada una: bajo, acordes, y arriba la tercera cantando."""
    x = np.zeros(int(segundos * oido.TASA), np.float32)
    acordes = MENOR if tono.menor else MAYOR
    largo = int(corte * oido.TASA)
    for i in range(len(x) // largo):
        acorde = acordes[i // 2 % 4]
        tt = np.arange(largo) / oido.TASA
        for nota, fuerza in ((36 + acorde[0], 0.26), *((60 + n, 0.12) for n in acorde), (72 + acorde[1], 0.16)):
            f = 440 * 2 ** ((nota + tono.nota - 69 + tono.centesimas / 100) / 12)
            x[i * largo:(i + 1) * largo] += sum(fuerza / h * np.sin(2 * np.pi * f * h * tt) for h in (1, 2, 3, 4)) * np.exp(-tt * 3)
    return x


def escuchar(oreja, decision, audio, cada=0.35):
    """Como el servicio: de a poquito. Contesta [(segundo, tonalidad)] de cada cambio."""
    cambios, paso = [], int(cada * oido.TASA)
    for i in range(0, len(audio), paso):
        oreja.oir(audio[i:i + paso])
        if oreja.listo and (nueva := decision.poner(oreja.puntajes(), oreja.centesimas, oreja.sonado)):
            cambios.append(((i + paso) / oido.TASA, nueva))
    return cambios


def frecuencia(audio, tasa, cerca, ancho=60):
    """La frecuencia más fuerte cerca de una, con precisión de menos de una centésima."""
    mono = np.asarray(audio, float)
    mono = mono.mean(axis=1) if mono.ndim == 2 else mono
    largo = 1 << 20
    e = np.abs(np.fft.rfft(mono * np.hanning(len(mono)), largo))
    f = np.fft.rfftfreq(largo, 1 / tasa)
    zona = (f > cerca - ancho) & (f < cerca + ancho)
    return float(f[zona][np.argmax(e[zona])])


def cents(a, b):
    return 1200 * math.log2(a / b)


class Nombres(unittest.TestCase):
    def test_se_escriben_de_muchas_maneras(self):
        for texto, nota, menor in (("La menor", 9, True), ("Am", 9, True), ("a minor", 9, True), ("A", 9, False), ("fa# menor", 6, True), ("Fa♯m", 6, True), ("F#m", 6, True),
                                   ("Si bemol", 10, False), ("Si bemol mayor", 10, False), ("Bb", 10, False), ("B♭ major", 10, False), ("do sostenido menor", 1, True), ("Cb", 11, False),
                                   ("SOL", 7, False), ("mi♭m", 3, True), ("G sharp minor", 8, True), ("  re   mayor ", 2, False), ("M", None, None), ("hola", None, None), ("", None, None), ("H", None, None)):
            with self.subTest(texto):
                self.assertEqual(leer_tono(texto), None if nota is None else Tono(nota, menor))

    def test_cada_nombre_se_puede_volver_a_leer(self):
        for menor in (False, True):
            for nota in range(12):
                tono = Tono(nota, menor)
                self.assertEqual((leer_tono(tono.en(True)), leer_tono(tono.en(False))), (tono, tono))
        self.assertEqual(len({Tono(n, m).clave for n in range(12) for m in (False, True)}), 24)

    def test_las_notas_llevan_su_nombre_de_verdad(self):
        with mock.patch.object(comun, "ES", True):
            self.assertEqual(afinado.notas(leer_tono("Re♭ mayor")), ["Re♭", "Mi♭", "Fa", "Sol♭", "La♭", "Si♭", "Do"])
            self.assertEqual(afinado.notas(leer_tono("Fa♯ mayor")), ["Fa♯", "Sol♯", "La♯", "Si", "Do♯", "Re♯", "Mi♯"])
            self.assertEqual([n for _, n in afinado.acordes(leer_tono("La menor"))], ["Lam", "Si°", "Do", "Rem", "Mim", "Fa", "Sol"])
        with mock.patch.object(comun, "ES", False):
            self.assertEqual([n for _, n in afinado.acordes(leer_tono("E♭ major"))], ["E♭", "Fm", "Gm", "A♭", "B♭", "Cm", "D°"])
        for menor in (False, True):              # siete letras distintas, sin dobles alteraciones
            for nota in range(12):
                self.assertEqual(len({n[0] for n in afinado.notas(Tono(nota, menor))}), 7 if not comun.ES else len({n[0] for n in afinado.LETRAS_ES}))

    def test_la_relativa(self):
        self.assertEqual(leer_tono("Do").relativa, leer_tono("Am"))
        for nota in range(12):
            self.assertEqual(Tono(nota, True).relativa.relativa, Tono(nota, True))
            self.assertEqual(set(Tono(nota, True).escala), set(Tono(nota, True).relativa.escala))


class Oreja(unittest.TestCase):
    def test_reconoce_la_tonalidad_y_la_afinacion(self):
        for tono in (Tono(0, False), Tono(9, True), Tono(6, True, -20), Tono(3, False, 30), Tono(10, False, -35)):
            with self.subTest(tono.nombre):
                oreja, decision = oido.Oido(), oido.Decision()
                cambios = escuchar(oreja, decision, cancion(tono))
                self.assertEqual(decision.actual[:2], tono[:2])
                self.assertAlmostEqual(oreja.centesimas, tono.centesimas, delta=4)
                self.assertLess(cambios[0][0], 15)

    def test_con_otra_cancion_cambia(self):
        una, otra = Tono(6, True, -20), Tono(10, False)
        for nombre, entre, limite in (("con silencio", np.zeros(int(1.5 * oido.TASA), np.float32), 18), ("pegadas", np.zeros(0, np.float32), 30)):
            with self.subTest(nombre):
                oreja, decision = oido.Oido(), oido.Decision()
                escuchar(oreja, decision, cancion(una, 40))
                self.assertEqual(decision.actual[:2], una[:2])
                cambios = escuchar(oreja, decision, np.concatenate([entre, cancion(otra, 40)]))
                self.assertEqual(decision.actual[:2], otra[:2])
                self.assertLess(next(s for s, t in cambios if t[:2] == otra[:2]), limite)
                self.assertAlmostEqual(oreja.centesimas, 0, delta=4)

    def test_la_misma_a_pedazos_no_cambia(self):
        # Como cuando se trabaja en una canción: se toca, se detiene, se vuelve a tocar.
        oreja, decision = oido.Oido(), oido.Decision(Tono(7, False))
        audio, pausa = cancion(Tono(7, False), 32), np.zeros(oido.TASA, np.float32)
        for desde in (0, 6, 12, 18):
            self.assertEqual(escuchar(oreja, decision, np.concatenate([audio[desde * oido.TASA:(desde + 9) * oido.TASA], pausa])), [])

    def test_sin_musica_no_opina(self):
        azar = np.random.default_rng(1)
        for nombre, audio in (("silencio", np.zeros(20 * oido.TASA, np.float32)), ("muy bajito", azar.normal(0, 0.0005, 20 * oido.TASA).astype(np.float32))):
            with self.subTest(nombre):
                oreja, decision = oido.Oido(), oido.Decision()
                self.assertEqual(escuchar(oreja, decision, audio), [])
                self.assertFalse(oreja.listo)
                self.assertTrue(np.isfinite(oreja.puntajes()).all())


class Decisiones(unittest.TestCase):
    """La decisión sola, con puntajes puestos a mano."""

    @staticmethod
    def puntajes(**notas):
        p = np.zeros((2, 12))
        for nombre, valor in notas.items():
            tono = leer_tono(nombre)
            p[int(tono.menor), tono.nota] = valor
        return p

    def oir(self, decision, segundos, *turnos, centesimas=0.0):
        desde = decision.antes
        for i in range(int(segundos / 0.35)):
            if nueva := decision.poner(turnos[i // 6 % len(turnos)], centesimas, desde + 0.35 * (i + 1)):
                return round(decision.antes - desde, 1), nueva.clave
        return None

    def test_dos_parecidas_que_se_turnan_no_dejan_atorada_la_de_antes(self):
        decision = oido.Decision(leer_tono("F#m"))
        cuando, cual = self.oir(decision, 30, self.puntajes(Bb=0.80, Eb=0.79), self.puntajes(Bb=0.79, Eb=0.81))
        self.assertIn(cual, ("Bb", "Eb"))
        self.assertLess(cuando, 8)

    def test_un_acorde_de_paso_no_la_cambia(self):
        decision = oido.Decision(leer_tono("C"))
        self.assertIsNone(self.oir(decision, 2, self.puntajes(C=0.6, G=0.7)))
        self.assertIsNone(self.oir(decision, 20, self.puntajes(C=0.8, G=0.7)))
        self.assertIsNone(self.oir(decision, 40, self.puntajes(C=0.80, G=0.82)))       # casi iguales: se queda

    def test_mientras_mas_clara_mas_pronto(self):
        tiempos = [self.oir(oido.Decision(leer_tono("C")), 60, self.puntajes(C=0.5, G=0.5 + v))[0] for v in (0.08, 0.25, 0.5)]
        self.assertEqual(tiempos, sorted(tiempos, reverse=True))
        self.assertLess(self.oir(oido.Decision(leer_tono("C")), 60, self.puntajes(C=0.5, D=0.75))[0], self.oir(oido.Decision(leer_tono("C")), 60, self.puntajes(C=0.5, Am=0.75))[0])

    def test_la_primera_aunque_haya_duda(self):
        self.assertLess(self.oir(oido.Decision(), 30, self.puntajes(D=0.8, A=0.5))[0], 5)
        self.assertLess(self.oir(oido.Decision(), 30, self.puntajes(D=0.80, A=0.79))[0], 16)

    def test_si_solo_cambia_la_afinacion(self):
        decision = oido.Decision(Tono(9, False, 0.0))
        self.assertIsNone(self.oir(decision, 20, self.puntajes(A=0.8), centesimas=7.0))
        self.assertEqual(self.oir(decision, 20, self.puntajes(A=0.8), centesimas=-22.0)[1], "A")
        self.assertEqual(decision.actual, Tono(9, False, -22.0))


class Sonidos(unittest.TestCase):
    def test_las_notas_del_tema_caen_en_la_escala(self):
        for casa in set(sonidos.CASA.values()):
            for nota in range(12):
                for menor in (False, True):
                    tono = Tono(nota, menor, 14.0)
                    afinar = sonidos.Afinador(casa, tono)
                    for grado in (0, 2, 4, 5, 7, 9, 11):
                        antes = 440 * 2 ** ((casa + grado + 60 - 69) / 12)
                        despues = afinar(antes)
                        midi = 69 + 12 * math.log2(despues / 440) - 0.14
                        self.assertAlmostEqual(midi, round(midi), places=6)
                        self.assertIn(round(midi) % 12, tono.escala)
                        self.assertLessEqual(abs(cents(despues, antes)), 720)       # por el camino más corto

    def test_en_su_casa_no_cambia_nada(self):
        for tema, casa in sonidos.CASA.items():
            np.testing.assert_allclose(sonidos.receta(tema, "notificacion"), sonidos.receta(tema, "notificacion", Tono(casa)), atol=3e-3)

    def test_el_aviso_suena_donde_debe(self):
        for texto, corrida in (("Fa♯ menor", -20.0), ("Do mayor", 0.0), ("Mi♭ mayor", 31.0)):
            tono = leer_tono(texto)._replace(centesimas=corrida)
            debe = sonidos.Afinador(sonidos.CASA["cosmico"], tono)(1318.51)
            oye = frecuencia(sonidos.receta("cosmico", "notificacion", tono), sonidos.SR, debe)
            self.assertLess(abs(cents(oye, debe)), 1.5, texto)

    def test_todos_suenan_y_ninguno_satura(self):
        for tema in sonidos.TEMAS:
            for evento in sonidos.EVENTOS:
                audio = sonidos.receta(tema, evento, Tono(1, True, -30.0))
                self.assertEqual(audio.shape[1], 2)
                self.assertTrue(0.3 < np.abs(audio).max() <= 0.61, (tema, evento))


@unittest.skipUnless(HAY_SNDFILE, "necesita libsndfile")
class Servicio(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        self.casa = casa.__enter__()
        self.addCleanup(casa.__exit__)
        self.poner_tema("andromeda-papel")

    def poner_tema(self, nombre):
        (self.casa / ".config").mkdir(exist_ok=True)
        (self.casa / ".config/kdeglobals").write_text(f"[General]\nColorScheme=X\n\n[Sounds]\nEnable=true\nTheme={nombre}\n")

    def test_afina_solo_el_tema_que_se_usa_y_al_soltar_no_queda_nada(self):
        datos = afinado_servicio.afinar(Tono(2, True, -8.0), "oido")
        carpeta = self.casa / ".local/share/sounds/andromeda-papel"
        self.assertEqual([p.name for p in carpeta.parent.iterdir()], ["andromeda-papel"])
        self.assertEqual({p.name for p in (carpeta / "stereo").iterdir()}, {f"{n}.oga" for nombres in sonidos.EVENTOS.values() for n in nombres})
        self.assertEqual((carpeta / "stereo/message-new-instant.oga").read_bytes()[:4], b"OggS")
        self.assertEqual((datos["tema"], afinado.tono_actual()), ("papel", Tono(2, True, -8.0)))
        # Si se cambia de tema, los del anterior se van.
        self.poner_tema("andromeda-lino")
        afinado_servicio.afinar(Tono(2, True), "fijo")
        self.assertEqual([p.name for p in carpeta.parent.iterdir()], ["andromeda-lino"])
        afinado_servicio.soltar()
        self.assertEqual(list(carpeta.parent.iterdir()), [])

    def test_los_sonidos_de_la_persona_no_se_tocan(self):
        suyo = self.casa / ".local/share/sounds/andromeda-papel/stereo/bell.oga"
        suyo.parent.mkdir(parents=True)
        suyo.write_text("mío")
        self.assertIn("error", afinado_servicio.afinar(Tono(0), "fijo"))
        afinado_servicio.soltar()
        self.assertEqual(suyo.read_text(), "mío")

    def test_con_otro_tema_de_sonidos_lo_dice(self):
        for nombre in ("ocean", "andromeda-inventado", "cosmico"):
            self.poner_tema(nombre)
            self.assertIn("error", afinado_servicio.afinar(Tono(0), "fijo"))
        self.assertFalse((self.casa / ".local/share/sounds").exists())

    def test_el_metronomo_da_la_tonica_y_la_quinta(self):
        def golpes():
            hecho = subprocess.run([sys.executable, "-B", str(RAIZ / "usr/libexec/andromeda-metronomo"), "120", "2"], capture_output=True, text=True, check=True)
            with open(hecho.stdout.strip(), "rb") as archivo:
                audio = np.frombuffer(archivo.read()[44:], "<i2").astype(float)
            return hecho.stdout, audio[:2400], audio[24000:26400]
        comun.escribir_json(afinado.ruta_estado(), {"activo": True, "nota": 6, "menor": True, "centesimas": -20.0})
        ruta, acento, golpe = golpes()
        tonica = 440 * 2 ** ((90 - 69 - 0.2) / 12)
        self.assertLess(abs(cents(frecuencia(golpe, 48000, tonica), tonica)), 5)
        self.assertLess(abs(cents(frecuencia(acento, 48000, tonica * 1.5), tonica * 2 ** (7 / 12))), 5)
        comun.escribir_json(afinado.ruta_estado(), {"activo": False})
        otra, _, golpe = golpes()
        self.assertNotEqual(ruta, otra)
        self.assertLess(abs(cents(frecuencia(golpe, 48000, 1175), 1175)), 5)


class Orden(unittest.TestCase):
    def correr(self, *argumentos):
        salida = io.StringIO()
        with CasaDePrueba(), mock.patch.object(sys, "argv", ["andromeda-afinado", *argumentos]), contextlib.redirect_stdout(salida), \
                mock.patch.object(programa.subprocess, "run", side_effect=self.falso):
            self.codigo = programa.main()
        return salida.getvalue()

    def setUp(self):
        self.pedidos = []

    def falso(self, orden, **_):
        self.pedidos.append(orden)
        return subprocess.CompletedProcess(orden, 1, "", "")

    def test_apagado_lo_dice_y_no_enciende_nada(self):
        self.assertEqual(json.loads(self.correr("--json")), {"activo": False})
        self.assertIn(comun.t("apagado", "off"), self.correr())
        self.assertFalse([p for p in self.pedidos if p[0] == "systemctl"])

    def test_una_tonalidad_que_no_existe(self):
        with contextlib.redirect_stderr(io.StringIO()) as queja, self.assertRaises(SystemExit) as fin:
            self.correr("azul")
        self.assertTrue(fin.exception.code)
        self.assertIn("azul", queja.getvalue() + str(fin.exception.code))
        self.assertEqual(self.pedidos, [])

    def test_la_ayuda(self):
        self.assertIn("andromeda afinado", self.correr("ayuda"))


if __name__ == "__main__":
    unittest.main()
