"""Escenas de prueba desde el editor, con recursos simulados y sin tocar la sesión del usuario."""
import os
import sys
from types import SimpleNamespace
import time
import unittest
from unittest.mock import Mock, patch

from apoyo import CasaDePrueba
from andromeda import comun, creacion, equilibrio, modo, partidas as juego, pesos, radeon

GRUPO = "app-andromeda-engine-23.scope"
JUEGOS = {GRUPO: {34: 1024}}


class Identificacion(unittest.TestCase):
    def test_escena_lanzada_por_el_editor(self):
        # Argumentos de una escena propia lanzada con EditorInterface.play_main_scene() en Godot 4.8.
        datos = [b"--path", b"/ruta al proyecto", b"--remote-debug", b"tcp://127.0.0.1:6007",
                 b"--editor-pid", b"7", b"--scene", b"res://juego.tscn"]
        self.assertTrue(pesos._es_partida([b"--editor"], datos, "7"))
        self.assertTrue(pesos._es_partida([b"-e"], datos[:4], "7"))
        self.assertFalse(pesos._es_partida([b"-e"], datos, "9"))
        self.assertFalse(pesos._es_partida([], datos[:4], "7"))
        for tarea in (b"-e", b"--editor", b"--project-manager", b"--import", b"--script", b"--export-release",
                      b"--write-movie", b"--check-only"):
            self.assertFalse(pesos._es_partida([b"-e"], datos + [tarea], "7"))

    def test_argumentos_de_usuario_no_identifican_una_partida(self):
        with CasaDePrueba() as raiz, patch.object(pesos, "PROC", raiz):
            (raiz / "7").mkdir()
            for separador in (b"++", b"--"):
                (raiz / "7/cmdline").write_bytes(b"x\0--path\0.\0" + separador + b"\0--editor-pid\0" + b"1\0")
                self.assertEqual(pesos._orden("7"), [b"--path", b"."])

    def test_proceso_reciclado_no_sirve(self):
        pid = os.getpid()
        inicio = pesos.inicio(pid)
        self.assertTrue(juego._mismo(pid, inicio))
        self.assertFalse(juego._mismo(pid, inicio + 1))

    def test_supervisor_dbus_solo_para_el_pid_comprobado(self):
        pid = os.getpid()
        inicio = pesos.inicio(pid)
        gm = Mock()
        metodo = gm.get_dbus_method.return_value
        metodo.return_value = 2

        class MetodoAntiguo(Exception):
            def get_dbus_name(self):
                return "org.freedesktop.DBus.Error.UnknownMethod"

        dbus = SimpleNamespace(SessionBus=Mock(), Interface=Mock(return_value=gm), Int32=int,
                               DBusException=MetodoAntiguo, types=SimpleNamespace(UnixFd=lambda d: d))
        with (patch.dict(sys.modules, dbus=dbus), patch.object(os, "pidfd_open", create=True, return_value=373743),
              patch.object(os, "close") as cerrar):
            self.assertEqual(juego._pedir("QueryStatus", pid, inicio), 2)
            gm.get_dbus_method.assert_called_once_with("QueryStatusByPIDFd")
            self.assertEqual(cerrar.call_count, 2)
            metodo.side_effect = [MetodoAntiguo(), 0]
            self.assertEqual(juego._pedir("RegisterGame", pid, inicio), 0)
            gm.get_dbus_method.assert_called_with("RegisterGameByPID")
            metodo.assert_called_with(pid, os.getpid(), timeout=.5)
            gm.reset_mock()
            self.assertEqual(juego._pedir("UnregisterGame", pid, inicio + 1), -1)
            gm.get_dbus_method.assert_not_called()


class Pruebas(unittest.TestCase):
    def setUp(self):
        self.enterContext(CasaDePrueba())
        self.actual = self.enterContext(patch.object(modo, "actual", return_value="creacion"))
        self.protegido = self.enterContext(patch.object(radeon, "protegido", return_value=False))
        self.toma = self.enterContext(patch.object(equilibrio, "audio", return_value=False))
        self.enterContext(patch.object(radeon, "bateria", return_value=False))
        self.datos = self.enterContext(patch.object(creacion, "recursos", return_value={
            "compatible": True, "alerta": False, "temperatura": 54}))
        self.grupos = self.enterContext(patch.object(pesos, "partidas", return_value=JUEGOS))
        self.mismo = self.enterContext(patch.object(juego, "_mismo", return_value=True))
        self.pedir = self.enterContext(patch.object(juego, "_pedir", side_effect=self.simular))
        self.ajustes = self.enterContext(patch.object(pesos, "Pesos")).return_value
        self.ajustes.jugar.side_effect = len
        self.registrados = {}
        self.control = juego.Control()

    def simular(self, accion, pid, inicio):
        if accion == "QueryStatus":
            return 2 if pid in self.registrados else 0
        if accion == "RegisterGame":
            self.assertIn(str(pid), comun.leer_json(juego._registro()))
            self.registrados[pid] = inicio
        if accion == "UnregisterGame":
            self.registrados.pop(pid, None)
        return 0

    def test_acepta_solo_el_juego_y_devuelve_al_cerrar(self):
        self.control.paso()
        self.control.paso()
        self.assertEqual(juego.estado(), {"activas": 1, "gamemode": 1, "ajustadas": 0, "motivo": "gamemode"})
        self.assertEqual(self.registrados, {34: 1024})
        self.assertEqual([i.args[0] for i in self.pedir.call_args_list], ["QueryStatus", "RegisterGame", "QueryStatus"])
        self.grupos.return_value = {}
        self.control.paso()
        self.assertFalse(self.registrados)
        self.assertEqual(juego.estado(), juego.INACTIVO)
        self.assertFalse(juego._registro().exists())

    def test_liberar_durante_tomas_bateria_y_calor(self):
        self.control.paso()
        self.toma.return_value = True
        self.control.paso()
        self.assertEqual(juego.estado()["motivo"], "audio")
        self.assertFalse(self.registrados)
        self.toma.return_value = None
        self.control.paso()
        self.assertFalse(self.registrados)
        self.toma.return_value = False
        self.control.paso(bateria=True)
        self.assertEqual(juego.estado()["motivo"], "bateria")
        self.control.paso(manual=True)
        self.assertEqual(juego.estado()["motivo"], "manual")
        for temp in (85, 80, 75, None):
            self.datos.return_value["temperatura"] = temp
            self.control.paso()
            self.assertEqual(juego.estado()["motivo"], "temperatura")
            self.assertFalse(self.registrados)
        self.datos.return_value["temperatura"] = 74
        self.control.paso()
        self.assertTrue(self.registrados)
        self.datos.return_value["alerta"] = True
        self.control.paso()
        self.assertFalse(self.registrados)
        self.assertEqual(juego.estado()["motivo"], "memoria")

    def test_no_pisa_las_decisiones_de_la_persona(self):
        self.control.paso()
        self.registrados.clear()
        self.control.paso()
        self.control.paso()
        self.assertFalse(self.registrados)
        self.ajustes.jugar.assert_called_with({})
        self.control.cerrar()
        self.ajustes.cerrar.assert_called_once()

    def test_ya_registrado_por_otro_programa(self):
        self.registrados[34] = 1024
        self.control.paso()
        self.control.cerrar()
        self.assertEqual(self.registrados, {34: 1024})
        self.pedir.assert_called_once_with("QueryStatus", 34, 1024)

    def test_sin_gamemode_aplica_peso_solo_al_grupo_durante_la_prueba(self):
        self.pedir.side_effect = None
        self.pedir.return_value = -1
        self.control.paso()
        self.control.paso()
        self.pedir.assert_called_once()
        self.ajustes.jugar.assert_called_with(JUEGOS)
        self.assertEqual(juego.estado()["ajustadas"], 1)
        self.toma.return_value = True
        self.control.paso()
        self.ajustes.jugar.assert_called_with({})
        self.assertEqual(juego.estado()["ajustadas"], 0)

    def test_partidas_multiples_y_recuperacion_forzosa(self):
        self.grupos.return_value = {GRUPO: {34: 1024, 40: 2048}}
        self.control.paso()
        self.assertEqual(juego.estado()["gamemode"], 2)
        self.assertEqual(juego.estado()["activas"], 2)
        with patch.object(pesos, "restaurar") as restaurar:
            juego.restaurar()
            restaurar.assert_called_once()
        self.assertFalse(self.registrados)
        self.assertFalse(juego._registro().exists())
        self.assertFalse(juego._ruta().exists())

    def test_no_cambia_un_pid_reciclado(self):
        self.control.paso()
        self.mismo.return_value = False
        self.pedir.reset_mock()
        self.control.cerrar()
        self.pedir.assert_not_called()

    def test_escenario_estudio_equilibrio_y_cambio_de_modo(self):
        self.protegido.return_value = True
        self.control.paso()
        self.assertEqual(juego.estado()["motivo"], "protegido")
        self.protegido.return_value = False
        for cual in ("normal", "render", "estudio", "equilibrio", "juegos"):
            self.actual.return_value = cual
            self.control.paso()
            self.assertEqual(juego.estado(), juego.INACTIVO)
        self.pedir.assert_not_called()
        self.ajustes.jugar.assert_called_with({})

    def test_caduca_y_no_se_reutilizan_registros_corruptos(self):
        comun.escribir_json(juego._ruta(), {"cuando": time.monotonic() - 20, "activas": 2})
        self.assertEqual(juego.estado(), juego.INACTIVO)
        comun.escribir_json(juego._registro(), {"nombre": 500, "234": False, "50": -1})
        with patch.object(pesos, "restaurar"):
            juego.restaurar()
        self.pedir.assert_not_called()
