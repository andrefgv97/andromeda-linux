"""Equilibrio en una sesión de prueba sin cambiar la energía o los procesos del equipo."""
import contextlib
import io
import itertools
import json
import os
import subprocess
import time
import unittest
from unittest.mock import patch

from apoyo import CasaDePrueba, cargar
from andromeda import comun, creacion, equilibrio as eq, modo, pesos, radeon

cli = cargar("usr/bin/andromeda-equilibrio")


def datos(**cambios):
    return dict({"cpu": 10, "gpu": 2, "disponible": 8 * 2**30, "temperatura": 62,
                 "compatible": True, "alerta": False}, **cambios)


class Sesion(unittest.TestCase):
    def setUp(self):
        self.enterContext(CasaDePrueba())
        self.p = eq.Politica()
        self.actual = self.enterContext(patch.object(modo, "actual", return_value="equilibrio"))
        self.medida = self.enterContext(patch.object(creacion, "recursos", side_effect=datos))

    def paso(self, toma=False, bateria=False, vivo=False, **kw):
        return self.p.paso(eq.seleccion(), datos(**kw), toma, bateria, vivo)

    def test_todas_las_combinaciones_no_vacias(self):
        for n in range(1, 5):
            for tareas in itertools.combinations(eq.TAREAS, n):
                with self.subTest(tareas=tareas):
                    eq.elegir(list(reversed(tareas)))
                    self.assertEqual(eq.seleccion(), list(tareas))
                    self.assertEqual(list(self.paso()[1]), list(tareas))

    def test_datos_rotos_y_preferencias(self):
        for mal in [None, [], "3d", ["ia", 3], ["ia", "desconocida"]]:
            comun.escribir_json(eq.ajustes(), {"tareas": mal})
            self.assertEqual(eq.seleccion(), ["ia", "3d", "musica"])
        eq.elegir(["Music", "Música", "AI", "3D"])
        with self.assertRaises(ValueError):
            eq.elegir(["ia", "cualquier-otra"])
        self.assertEqual(eq.seleccion(), ["ia", "3d", "musica"])

    def test_carga_sostenida_y_reposo(self):
        self.assertFalse(self.paso(gpu=75)[2])
        self.assertEqual(self.paso(cpu=95), ("carga", {"ia": 115, "3d": 155, "musica": 190}, True))
        self.assertTrue(self.paso(cpu=42)[2])
        self.assertEqual([self.paso()[2] for _ in range(4)], [True, True, True, False])

    def test_grabar_tiene_prioridad_y_no_oscila(self):
        self.paso(cpu=95)
        self.assertTrue(self.paso(cpu=95)[2])
        motivo, ajuste, rendimiento = self.paso(toma=True, cpu=95)
        self.assertFalse(rendimiento)
        self.assertEqual(motivo, "audio")
        self.assertGreater(ajuste["musica"], ajuste["3d"])
        self.assertLess(ajuste["ia"], ajuste["3d"])
        self.assertEqual([self.paso()[0] for _ in range(3)], ["audio", "audio", "compartido"])

    def test_protecciones_inmediatas(self):
        for cambio, clave in [({"toma": None}, "cautela"), ({"bateria": True}, "bateria"),
                              ({"alerta": True}, "memoria"), ({"vivo": True}, "escenario"),
                              ({"temperatura": 85}, "calor")]:
            self.paso(cpu=90)
            self.assertTrue(self.paso(cpu=90)[2])
            motivo, ajuste, alto = self.paso(cpu=90, **cambio)
            self.assertFalse(alto)
            self.assertEqual(motivo, clave)
            if clave == "escenario":
                self.assertEqual(ajuste, {})
        self.assertEqual(self.paso(temperatura=75)[0], "calor")
        self.assertEqual(self.paso(temperatura=74)[0], "compartido")

    def test_sin_sensores_ni_grafica_amd(self):
        for _ in range(3):
            motivo, _, alto = self.paso(cpu=90, temperatura=None)
            self.assertEqual(motivo, "sensor")
            self.assertFalse(alto)
        for _ in range(2):
            decision = self.paso(cpu=99, gpu=None, temperatura=None, compatible=False)
        self.assertTrue(decision[2])

    def test_lecturas_cpu(self):
        self.assertEqual(eq.uso_cpu((100, 50), (200, 70)), 80)
        for valor in [None, (90, 35), (100, 50), (135, 90), (110, 40)]:
            self.assertIsNone(eq.uso_cpu((100, 50), valor))

    def test_pipewire_distingue_jack_medidor_y_error(self):
        with patch.object(subprocess, "run") as ejecutar:
            for props, esta in [({"client.api": "jack"}, True), ({"media.class": "Stream/Input/Audio"}, True),
                                ({"media.class": "Stream/Input/Audio", "stream.monitor": True}, False),
                                ({"media.class": "Stream/Output/Audio"}, False)]:
                ejecutar.return_value.stdout = json.dumps([{"info": {"state": "running", "props": props}}])
                self.assertIs(eq.audio(), esta)
            for bruto in ("{}", "no es json", "[null]"):
                ejecutar.return_value.stdout = bruto
                self.assertIsNone(eq.audio())
            ejecutar.side_effect = subprocess.TimeoutExpired("pw-dump", .6)
            self.assertIsNone(eq.audio())

    def test_control_mide_ajusta_y_devuelve(self):
        with (patch.object(eq, "audio", side_effect=[False, False, True, False]),
              patch.object(eq, "contadores", side_effect=[(10*n, n) for n in range(5)]),
              patch.object(radeon, "bateria", return_value=False), patch.object(radeon, "protegido", return_value=False),
              patch.object(radeon, "Perfil") as perfil, patch.object(pesos, "Pesos") as grupos):
            perfil.return_value.poner.return_value = "activo"
            grupos.return_value.aplicar.return_value = 2
            c = eq.Control()
            self.assertTrue(c.paso())
            self.assertTrue(c.paso())
            self.assertEqual(eq.estado()["energia"], "activo")
            self.assertEqual(eq.estado()["ajustadas"], 2)
            c.paso()
            self.assertTrue(eq.estado()["grabando"])
            self.assertEqual(eq.estado()["decision"], "audio")
            eq.elegir(["3d", "musica"])
            self.assertEqual(eq.estado()["decision"], "midiendo")
            c.paso()
            self.assertNotIn("ia", grupos.return_value.aplicar.call_args.args[0])
            c.cerrar()
            self.assertFalse(eq.registro().exists())
            grupos.return_value.cerrar.assert_called_once()
            perfil.return_value.poner.assert_called_once()
            self.assertTrue(perfil.return_value.soltar.called)

    def test_caducidad_fuera_del_modo_y_traduccion(self):
        comun.escribir_json(eq.registro(), dict(cuando=time.monotonic()-16, tareas=eq.seleccion(), decision="audio"))
        self.assertEqual(eq.estado()["decision"], "midiendo")
        self.actual.return_value = "normal"
        with patch.object(comun, "ES", False):
            self.assertEqual(eq.estado()["perfil"], "Standby")

    def test_aislar_una_aplicacion_lanzada_desde_terminal(self):
        with (patch.dict(os.environ, {"DBUS_SESSION_BUS_ADDRESS": "unix:path=/prueba"}),
              patch.object(creacion.shutil, "which", return_value="/bin/systemd-run"),
              patch.object(os, "execvp", side_effect=SystemExit) as ejecutar):
            with self.assertRaises(SystemExit):
                cli.main(["ejecutar", "--", "llama-server", "-m", "Modelo IA.gguf", "--json"])
            orden = ejecutar.call_args.args[1]
            self.assertIn("--scope", orden)
            self.assertEqual(orden[-5:], ["--", "llama-server", "-m", "Modelo IA.gguf", "--json"])
            self.actual.return_value = "normal"
            with self.assertRaises(ValueError):
                cli.main(["run", "--", "ardour9"])
            ejecutar.assert_called_once()

    def test_cli_seleccion_y_rechazo_atomico(self):
        with patch.object(modo, "cambiar", return_value={}) as cambio, contextlib.redirect_stdout(io.StringIO()) as salida:
            self.assertEqual(cli.main(["activar", "ai", "3D", "música", "--json"]), 0)
            self.assertEqual(json.loads(salida.getvalue())["tareas"], ["ia", "3d", "musica"])
            cambio.assert_called_once_with("equilibrio")
            cambio.return_value = {"error": "grabando", "texto": "grabando"}
            with self.assertRaisesRegex(ValueError, "grabando"):
                cli.main(["on", "juegos"])
            self.assertEqual(eq.seleccion(), ["ia", "3d", "musica"])
            self.actual.return_value = "estudio"
            cambio.reset_mock()
            self.assertEqual(cli.main(["off"]), 0)
            cambio.assert_not_called()
