"""Pruebas deterministas del período de audio, las cargas y el retorno por cable.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import contextlib
import ctypes
import io
import json
import queue
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

import numpy as np

from apoyo import CasaDePrueba, cargar
from andromeda import comun, estudio, estudio_latencia as rtl, estudio_prueba as prueba

programa = cargar("usr/bin/andromeda-estudio", "estudio_para_medir")


def grafo(buffer=128, tasa=44100, errores=0):
    def nodo(numero, nombre, sigue):
        return {"id": numero, "nombre": nombre, "cuadro": 0 if sigue else buffer, "tasa": tasa,
                "errores": errores, "sigue": sigue, "andando": True, "medido": True, "carga": 0.2}
    return [nodo(1, "interfaz", False), nodo(2, "andromeda-prueba", True), nodo(3, "andromeda-prueba-salida", True)]


class Medicion(unittest.TestCase):
    def medir(self, cuadros, escritura=True):
        trabajo = SimpleNamespace(comprobar=lambda: None, escritos=0)
        datos = iter(cuadros)

        def siguiente():
            instante, filas = next(datos)
            trabajo.escritos += 44100 * 4 * 16 if escritura else 0
            return instante, filas

        with mock.patch.object(prueba.time, "monotonic", return_value=0):
            return prueba.medir(SimpleNamespace(siguiente=siguiente), trabajo, 128, 2, None, lambda *a: None)

    def test_con_la_frecuencia_de_la_interfaz(self):
        p = self.medir([(0, []), (3, grafo()), (4, grafo(errores=1)), (5, grafo(errores=1))])
        self.assertEqual((p["tasa"], p["periodo_ms"], p["cortes"], p["lecturas"]), (44100, 2.9, 1, 3))
        self.assertIn("44100 Hz", prueba.conclusion({128: 0, 64: 1}, tasa=44100)["texto"])
        self.assertEqual(p["relojes"], ["interfaz"])

    def test_no_confundir_otra_aplicacion_con_la_prueba(self):
        otros = grafo(buffer=256)
        for i, nodo in enumerate(otros):
            nodo.update(id=i + 50, nombre=f"otro-{i}")
        self.assertEqual(prueba.lectura(otros + grafo(), 128)[0], 44100)
        with self.assertRaises(prueba.Interrumpida):
            prueba.lectura(otros, 128)

    def test_no_se_puede_fingir_el_buffer_ni_perder_un_cuadro(self):
        sin_dato, sin_medir, sin_audio, nuevo = grafo(), grafo(), grafo(), grafo()
        sin_dato[0]["tasa"] = 0
        sin_medir[0]["medido"] = False
        sin_audio[1]["andando"] = False
        nuevo[1]["id"] = 70
        for malas in ([], grafo(256), grafo(tasa=96000), sin_dato, sin_medir, sin_audio, nuevo, grafo()[:-1]):
            with self.subTest(malas=malas), self.assertRaises(prueba.Interrumpida):
                self.medir([(3, grafo()), (4, malas), (5, grafo())])
        with self.assertRaises(prueba.Interrumpida):
            self.medir([(3, grafo(errores=2)), (4, grafo()), (5, grafo())])
        with self.assertRaises(prueba.Interrumpida):
            self.medir([(3, grafo()), (6, grafo()), (7, grafo())])

    def test_orden_rechazada_no_cuenta_como_cero_cortes(self):
        with mock.patch.object(prueba, "Reloj"), mock.patch.object(prueba, "Trabajo"), \
                mock.patch.object(prueba, "Contador"), mock.patch.object(estudio, "_virtual", False):
            for fallo in (False, None):
                with self.assertRaises(prueba.Interrumpida):
                    prueba.probar(lambda b: fallo)

    def test_sin_lecturas_o_lector_caido(self):
        contador = prueba.Contador()
        contador.cola = queue.SimpleQueue()
        contador.proceso = mock.Mock()
        contador.proceso.poll.return_value = None
        with mock.patch.object(prueba, "VIGENCIA", 0.001):
            for valor in ([0, grafo()], None, "esperar"):
                if valor != "esperar":
                    contador.cola.put(valor)
                with self.assertRaises(prueba.Interrumpida):
                    contador.siguiente()

    def test_el_disco_y_los_efectos_son_parte_de_la_prueba(self):
        with self.assertRaises(prueba.Interrumpida):
            self.medir([(3, grafo()), (4, grafo()), (5, grafo())], escritura=False)
        trabajo = prueba.Trabajo()
        trabajo.parar = threading.Event()
        trabajo.procesos, trabajo.fallo = [], False
        with CasaDePrueba(), mock.patch.object(prueba.tempfile, "TemporaryFile", side_effect=OSError("ENOSPC")):
            trabajo._grabar()
            self.assertTrue(trabajo.fallo)
            with self.assertRaises(prueba.Interrumpida):
                trabajo.comprobar()
        trabajo.procesos, trabajo.fallo = [SimpleNamespace(poll=lambda: 1)], False
        with self.assertRaises(prueba.Interrumpida):
            trabajo.comprobar()

    def test_si_falla_el_arranque_tambien_limpia(self):
        primero = mock.Mock()
        primero.poll.return_value = None
        with mock.patch.object(prueba.subprocess, "Popen", side_effect=[primero, OSError("EAGAIN")]):
            with self.assertRaises(OSError):
                with prueba.Trabajo():
                    self.fail()
        primero.terminate.assert_called_once()
        primero.wait.assert_called_once()

    def test_exclusion_entre_mediciones(self):
        with CasaDePrueba():
            with estudio.prueba_exclusiva(), self.assertRaises(BlockingIOError):
                with estudio.prueba_exclusiva():
                    self.fail()
            with estudio.prueba_exclusiva():
                pass

    def test_no_reutilizar_un_aprobado_viejo(self):
        with CasaDePrueba(), contextlib.redirect_stdout(io.StringIO()) as salida:
            comun.escribir_json(estudio.ruta_resultado(), {"escalones": [{"buffer": 128, "cortes": 0}]})
            programa.cmd_resultado()
            self.assertEqual(json.loads(salida.getvalue())["veredicto"], "inconclusa")

    def test_restauracion_tras_cancelar_sin_reescribir_preferencias(self):
        from andromeda import estudio_servicio
        for activo in (True, False):
            with self.subTest(activo=activo), CasaDePrueba(), mock.patch.object(estudio, "estado", return_value={"activo": activo}), \
                    mock.patch.object(estudio, "revisar", return_value=[]), mock.patch.object(programa, "encender", return_value={"activo": True}), \
                    mock.patch.object(programa, "apagar", return_value={"activo": False}) as apagar, \
                    mock.patch.object(estudio_servicio, "metadatos", side_effect=["2048", "64", True, "2048"]) as metadatos, \
                    mock.patch.object(prueba, "probar", side_effect=prueba.Interrumpida("cancelada")), \
                    contextlib.redirect_stdout(io.StringIO()) as salida:
                programa.cmd_probar({"--json"}, 1)
                self.assertEqual(json.loads(salida.getvalue())["veredicto"], "inconclusa")
                self.assertIsNone(comun.leer_json(estudio.ruta_resultado())["recomendado"])
                self.assertFalse(estudio.ruta_prueba().exists() or estudio.ruta_config().exists())
                metadatos.assert_any_call("clock.force-quantum", "2048")
                self.assertEqual(apagar.call_count, int(not activo))


class Retorno(unittest.TestCase):
    def test_mide_tres_veces_con_ruido_y_polaridad_invertida(self):
        for tasa in (44100, 48000, 96000, 192000):
            s, posiciones, n = rtl.preparar(tasa)
            self.assertLessEqual(float(np.max(np.abs(s))), 0.016)
            r = np.roll(-s, 380) * 0.25 + np.random.default_rng(2).normal(0, 0.00005, s.shape)
            d = rtl.calcular(tasa, s, r, posiciones, n)
            self.assertEqual(d["medidas"], [380] * 3)
            self.assertEqual(d["latencia_ida_vuelta_ms"], round(380000 / tasa, 3))

    def test_no_hay_cable_saturacion_eco_o_reloj_inestable(self):
        s, posiciones, n = rtl.preparar(48000)
        irregular = np.roll(s, 380)
        irregular[posiciones[1]:] = np.roll(s, 450)[posiciones[1]:]
        for r in (s, np.zeros_like(s), np.ones_like(s), np.roll(s, 300) + np.roll(s, 600), irregular,
                  np.random.default_rng(1).normal(0, 0.05, s.shape)):
            with self.assertRaises(prueba.Interrumpida):
                rtl.calcular(48000, s, r, posiciones, n)

    def test_sin_confirmacion_no_registra_ni_conecta_puertos(self):
        j = mock.Mock()
        j.jack_get_ports.return_value = [b"USB:line", b"USB:monitor_FL", None]
        with mock.patch.object(rtl, "biblioteca", return_value=j):
            self.assertEqual(rtl.ejecutar()["salidas"], ["USB:line"])
            with self.assertRaises(prueba.Interrumpida):
                rtl.ejecutar("USB:line", "USB:monitor_FL", True)
            self.assertFalse(j.jack_activate.called or j.jack_connect.called or j.jack_port_register.called)
            self.assertEqual(j.jack_client_close.call_count, 2)

    def test_jack_simulado_en_callback_de_bloques(self):
        j = mock.Mock()
        j.jack_get_sample_rate.return_value = 48000
        j.jack_get_buffer_size.return_value = 128
        j.jack_port_register.side_effect = [1, 2]
        j.jack_port_name.side_effect = [b"test:send", b"test:return"]
        j.jack_port_by_name.side_effect = lambda cliente, nombre: nombre
        j.jack_set_process_callback.return_value = j.jack_set_xrun_callback.return_value = 0
        j.jack_activate.return_value = j.jack_connect.return_value = 0
        puertos = {b"line:out": b"test:send", b"line:in": b"test:return", b"test:send": b"line:out", b"test:return": b"line:in"}
        j.jack_port_get_all_connections.side_effect = lambda cliente, nombre: [puertos[nombre], None] if j.jack_connect.called else []
        envio, retorno = ctypes.create_string_buffer(512), ctypes.create_string_buffer(512)
        j.jack_port_get_buffer.side_effect = lambda puerto, cuantos: ctypes.addressof(envio if puerto == 1 else retorno)
        historial = [bytes(512)] * 3

        def ciclo(_):
            callback = j.jack_set_process_callback.call_args.args[1]
            for _ in range(50):
                retorno.raw = historial.pop(0)
                callback(128, None)
                historial.append(envio.raw)

        with mock.patch.object(rtl.time, "sleep", ciclo):
            r = rtl._medir(j, 33, "line:out", "line:in")
        self.assertEqual(r["medidas"], [384, 384, 384])
        self.assertEqual(r["latencia_ida_vuelta_ms"], 8.0)
        j.jack_deactivate.assert_called_once_with(33)


if __name__ == "__main__":
    unittest.main()
