"""Pruebas de Creación 3D sin depender de editores instalados ni de una gráfica."""
import contextlib
import io
import json
import os
import signal
import sys
import unittest
from unittest.mock import patch

from apoyo import CasaDePrueba, cargar
from andromeda import comun, creacion as c, ia, modo, radeon

cli = cargar("usr/bin/andromeda-3d")


class Creacion(unittest.TestCase):
    def setUp(self):
        self.casa = self.enterContext(CasaDePrueba())
        self.cambio = self.enterContext(patch.object(modo, "cambiar", return_value={"modo": "render", "desde": 3}))
        self.actual = self.enterContext(patch.object(modo, "actual", return_value="creacion"))
        self.estado = self.enterContext(patch.object(modo, "estado", return_value={"modo": "render", "desde": 3}))
        self.bloqueo = self.enterContext(patch.object(modo, "impedimento", return_value=None))
        self.aviso = self.enterContext(patch.object(comun, "avisar"))
        self.enterContext(patch.object(radeon, "protegido", return_value=False))
        self.gpu = self.enterContext(patch.object(radeon, "detectar", return_value=(None, None)))

    def test_localizar_nativo_y_flatpak_de_usuario(self):
        with patch.object(c.shutil, "which", side_effect=lambda n: "/bin/"+n if n in ("flatpak", "godot4") else None):
            destino = self.casa / ".local/share/flatpak/app/org.blender.Blender/current/active"
            destino.mkdir(parents=True)
            self.assertEqual(c.localizar("godot"), ["/bin/godot4"])
            self.assertEqual(c.localizar("blender"), ["/bin/flatpak", "run", "org.blender.Blender"])
            with self.assertRaises(ValueError):
                c.abrir("blender --otro")
            self.cambio.assert_not_called()

    def test_gtt_sin_duplicar_ram_y_aviso_espaciado(self):
        g = 2**30
        self.gpu.return_value = ("/prueba", "0000:02:00.0")
        with (patch.object(ia, "memoria", return_value={"total": 32*g, "libre": 12*g}),
              patch.object(radeon, "sensores", return_value={"gtt_total": 16*g, "gtt_usada": 15*g})):
            d = c.recursos()
            self.assertEqual(d["disponible"], 12*g)
            self.assertTrue(d["alerta"])
            c.vigilar_memoria(d)
            c.vigilar_memoria(d)
            self.aviso.assert_called_once()

    def test_ram_sin_radeon(self):
        with patch.object(ia, "memoria", return_value={"total": 32*2**30, "libre": 2**30}):
            d = c.recursos()
            self.assertIsNone(d["gpu"])
            self.assertTrue(d["alerta"])
            self.assertFalse(d["compatible"])

    def test_abrir_no_saca_de_equilibrio_ni_fuerza_resolucion(self):
        self.actual.return_value = "equilibrio"
        with (patch.object(c.shutil, "which", side_effect=lambda n: "/usr/bin/"+n), patch.object(c.subprocess, "Popen") as crear,
              patch.dict(os.environ, {"DBUS_SESSION_BUS_ADDRESS": "unix:path=/prueba"})):
            cli.main(["abrir", "blender"])
            args = crear.call_args.args[0]
            self.assertEqual(args[-2:], ["--", "/usr/bin/blender"])
            self.assertIn("--scope", args)
            self.assertIn("--slice=app.slice", args)
            self.assertEqual(crear.call_args.kwargs["env"], dict(os.environ))
            self.cambio.assert_not_called()

    def test_render_orden_literal_devuelve_modo_y_codigo(self):
        ruta = self.casa / "ruta con espacios"
        programa = "import sys,pathlib; pathlib.Path(sys.argv[1]).write_text(sys.argv[2]); sys.exit(17)"
        literal = "$(false); --json"
        self.assertEqual(cli.main(["render", "--", sys.executable, "-c", programa, str(ruta), literal]), 17)
        self.assertEqual(ruta.read_text(), literal)
        self.assertEqual([i.args[0] for i in self.cambio.call_args_list], ["render", "creacion"])
        self.aviso.assert_called_once()

    def test_terminacion_por_senal(self):
        self.assertEqual(c.render([sys.executable, "-c", "import os,signal;os.kill(os.getpid(),signal.SIGTERM)"]),
                         128 + signal.SIGTERM)
        self.cambio.assert_called_with("creacion")

    def test_render_ausente_devuelve_modo(self):
        with self.assertRaises(FileNotFoundError):
            c.render([str(self.casa / "no-existe")])
        self.cambio.assert_called_with("creacion")
        self.aviso.assert_called_once()

    def test_render_no_deshace_cambio_manual(self):
        self.estado.return_value = {"modo": "render", "desde": 4}
        with patch.object(c, "_ejecutar", return_value=0):
            self.assertEqual(c.render(["blender"]), 0)
        self.cambio.assert_called_once_with("render")

    def test_render_en_equilibrio_conserva_modo_y_excluye_otro_seguimiento(self):
        self.actual.return_value = "equilibrio"

        def trabajo(_):
            with self.assertRaises(ValueError):
                c.render(["otro"])
            return 0

        with patch.object(c, "_ejecutar", side_effect=trabajo):
            self.assertEqual(c.render(["blender"]), 0)
        self.cambio.assert_not_called()
        self.aviso.assert_called_once()

    def test_estudio_toma_y_orden_vacia(self):
        with patch.object(c, "_ejecutar") as iniciar:
            self.actual.return_value = "estudio"
            with self.assertRaises(ValueError):
                c.render(["blender"])
            self.actual.return_value = "normal"
            self.bloqueo.return_value = {"texto": "toma"}
            with self.assertRaisesRegex(ValueError, "toma"):
                c.render(["blender"])
            with self.assertRaises(ValueError):
                c.render([])
            iniciar.assert_not_called()
            self.cambio.assert_not_called()

    def test_off_ajeno_y_estado_json(self):
        self.actual.return_value = "equilibrio"
        with contextlib.redirect_stdout(io.StringIO()) as salida:
            self.assertEqual(cli.main(["off", "--json"]), 0)
        self.assertEqual(json.loads(salida.getvalue())["modo"], "equilibrio")
        self.cambio.assert_not_called()
