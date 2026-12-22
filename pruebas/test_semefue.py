"""«Se me fue»: la memoria no pierde ni una muestra, recorta solo el silencio y guarda FLAC exacto."""

import math
import random
import shutil
import subprocess
import time
import unittest

from apoyo import CasaDePrueba, cargar

semefue = cargar("usr/bin/andromeda-semefue")


def marcos(valores):
    """Muestras enteras de 24 bits (las mismas en los dos canales) como octetos."""
    return b"".join(v.to_bytes(3, "little", signed=True) * 2 for v in valores)


def tono(segundos, amplitud, hz=220):
    n = int(segundos * semefue.TASA)
    return marcos(int(amplitud * 8388607 * math.sin(2 * math.pi * hz * i / semefue.TASA)) for i in range(n))


class Memoria(unittest.TestCase):
    def test_recuerda_lo_ultimo_en_orden(self):
        anillo = semefue.Anillo(0.1)                       # 4800 marcos
        azar = random.Random(7)
        todo = marcos(range(1, 20001))
        lugar = 0
        while lugar < len(todo):                           # trozos de tamaños distintos
            cuanto = azar.randrange(1, 900) * semefue.MARCO
            anillo.meter(todo[lugar:lugar + cuanto])
            lugar += cuanto
            visto = min(lugar, len(todo))
            self.assertEqual(anillo.sacar(), todo[max(0, visto - anillo.tam):visto])
        self.assertEqual(anillo.sacar(0.01), todo[-480 * semefue.MARCO:])
        self.assertAlmostEqual(anillo.segundos, 0.1)

    def test_un_trozo_mas_grande_que_la_memoria(self):
        anillo = semefue.Anillo(0.01)
        todo = marcos(range(5000))
        anillo.meter(todo)
        self.assertEqual(anillo.sacar(), todo[-anillo.tam:])

    def test_apagar_borra(self):
        anillo = semefue.Anillo(0.05)
        anillo.meter(marcos(range(1, 2401)))
        anillo.borrar()
        self.assertEqual(anillo.sacar(), b"")
        self.assertEqual(bytes(anillo.mem[:]), bytes(anillo.tam))

    def test_de_32_a_24_bits(self):
        valores = [0, 1, -1, 8388607, -8388608, 123456, -654321]
        crudo = b"".join((v * 256).to_bytes(4, "little", signed=True) for v in valores)
        self.assertEqual(bytes(semefue.a_24_bits(crudo)), b"".join(v.to_bytes(3, "little", signed=True) for v in valores))


class Recorte(unittest.TestCase):
    def test_quita_el_silencio_de_las_orillas(self):
        musica = tono(2, 0.2)
        datos, quitado = semefue.recortar(tono(5, 0.0001) + musica + tono(4, 0.0001))
        self.assertIn(musica, datos)
        self.assertAlmostEqual(len(datos) / semefue.POR_SEGUNDO, 4.0, delta=0.15)    # la música y un segundo por lado
        self.assertAlmostEqual(quitado, 7.0, delta=0.15)

    def test_no_toca_el_silencio_de_en_medio(self):
        datos = tono(1, 0.2) + tono(3, 0) + tono(1, 0.2)
        self.assertEqual(semefue.recortar(datos)[0], datos)

    def test_lo_suave_no_es_silencio(self):
        datos = tono(3, 0.004)                                                       # -51 dB RMS
        self.assertEqual(semefue.recortar(datos)[0], datos)

    def test_puro_silencio(self):
        self.assertEqual(semefue.recortar(tono(2, 0.0001))[0], b"")

    def test_corriente_continua_no_es_sonido(self):
        self.assertEqual(semefue.recortar(marcos([400000] * semefue.TASA))[0], b"")


@unittest.skipUnless(shutil.which("flac") or shutil.which("ffmpeg"), "sin flac ni ffmpeg")
class Guardado(unittest.TestCase):
    def test_flac_exacto_y_sin_pisar_nombres(self):
        with CasaDePrueba() as casa:
            (casa / "Música").mkdir()
            azar = random.Random(3)
            datos = marcos(azar.randrange(-8388608, 8388608) for _ in range(9600))
            uno = semefue.guardar_archivo(datos, time.time())
            dos = semefue.guardar_archivo(datos, time.time())
            self.assertEqual([uno.name, dos.name], ["Se me fue 1.flac", "Se me fue 2.flac"])
            self.assertEqual(uno.parent, casa / "Música" / "Ideas")
            self.assertEqual(sorted(a.name for a in uno.parent.iterdir()), [uno.name, dos.name])
            if shutil.which("flac"):
                orden = ["flac", "-d", "-s", "-c", "--force-raw-format", "--endian=little", "--sign=signed", str(uno)]
            else:
                orden = ["ffmpeg", "-loglevel", "error", "-i", str(uno), "-f", "s24le", "-"]
            self.assertEqual(subprocess.run(orden, capture_output=True, check=True).stdout, datos)


class Ajustes(unittest.TestCase):
    def test_valores_raros_no_rompen_nada(self):
        with CasaDePrueba():
            self.assertEqual(semefue.ajustes()["minutos"], 5)
            for guardado, esperado in ((0, 1), (99, 30), ("x", 5), (12, 12)):
                semefue.comun.escribir_json(semefue.ruta_config(), {"minutos": guardado})
                self.assertEqual(semefue.ajustes()["minutos"], esperado)


if __name__ == "__main__":
    unittest.main()
