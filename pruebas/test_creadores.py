"""Prisma y Engine sin red, sin ejecutar código local al descubrir editores."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch
import zipfile

from apoyo import CasaDePrueba, cargar
from andromeda import creacion, creadores as c, descarga_3d as d, modo, traspaso

cli = cargar("usr/bin/andromeda-3d")


class Editores(unittest.TestCase):
    def setUp(self):
        self.home = self.enterContext(CasaDePrueba())
        self.real_godot = shutil.which("godot")
        self.which = self.enterContext(patch.object(shutil, "which", return_value=None))
        self.exe = self.home / "Motor propio 2"
        self.exe.write_text("#!/bin/false\n")
        self.exe.chmod(0o700)
        self.proyecto = self.home / "Mi proyecto $"
        self.proyecto.mkdir()
        self.archivo = self.proyecto / "project.godot"
        self.archivo.write_text('config_version=5\n')

    def test_vinculos_y_ruta_perdida_sin_ejecutar(self):
        with patch.object(subprocess, "Popen") as proceso:
            c.vincular("engine", self.exe)
            self.assertEqual(c.localizar("engine"), [str(self.exe)])
            self.assertEqual(c.estado()["tipo_engine"], "vinculado")
            self.exe.unlink()
            self.which.return_value = "/usr/bin/otro"
            self.assertFalse(c.estado()["engine"])
            self.assertEqual(c.estado()["tipo_engine"], "perdido")
            proceso.assert_not_called()

    def test_desvincular_solo_olvida(self):
        c.vincular("prisma", self.exe)
        self.which.side_effect = lambda n: "/usr/bin/andromeda-prisma" if n == "andromeda-prisma" else None
        self.assertEqual(c.localizar("prisma"), [str(self.exe)])
        cli.accion(["desvincular", "prisma"])
        self.assertTrue(self.exe.is_file())
        self.assertEqual(c.localizar("prisma"), ["/usr/bin/andromeda-prisma"])

    def test_vincular_rechaza_entradas_incorrectas(self):
        for nombre, ruta in (("otra", self.exe), ("prisma", self.archivo), ("engine", self.home)):
            with self.assertRaises(ValueError):
                c.vincular(nombre, ruta)
        self.assertFalse(c.enlaces())

    def test_ambos_editores_nativos_tienen_preferencia(self):
        for app, nombre in (("prisma", "AndromedaPrisma"), ("engine", "Andromeda Engine")):
            exe = d.ejecutable(app)
            exe.parent.mkdir(parents=True)
            shutil.copy(self.exe, exe)
            self.which.side_effect = lambda n: "/bin/" + n if n == nombre else None
            self.assertEqual(c.buscar(app), (["/bin/" + nombre], "nativo"))

    def test_originales_no_se_hacen_pasar_por_las_ediciones(self):
        self.which.side_effect = lambda n: "/bin/"+n if n in ("godot", "blender") else None
        estado = c.estado()
        self.assertTrue(estado["blender"] and estado["godot"])
        self.assertFalse(estado["engine"] or estado["prisma"])

    def test_abrir_el_proyecto_es_explicito_y_conserva_estudio(self):
        c.vincular("engine", self.exe)
        traspaso.configurar(self.archivo)
        with (patch.object(modo, "actual", return_value="estudio"), patch.object(modo, "cambiar") as modo_nuevo,
              patch.object(subprocess, "Popen") as abrir):
            cli.accion(["abrir", "engine"])
            self.assertEqual(abrir.call_args.args[0], [str(self.exe)])
            cli.accion(["abrir", "engine", "--proyecto"])
            self.assertEqual(abrir.call_args.args[0], [str(self.exe), "--editor", "--path", str(self.proyecto)])
            modo_nuevo.assert_not_called()

    def test_prisma_usa_panel_y_exportador_opcional(self):
        exe = d.ejecutable("prisma")
        exe.parent.mkdir(parents=True)
        shutil.copy(self.exe, exe)
        with (patch.object(modo, "actual", return_value="equilibrio"), patch.object(subprocess, "Popen") as abrir):
            creacion.abrir("prisma")
            self.assertEqual(abrir.call_args.args[0], [str(exe), "--python", str(d.DATOS / "prisma/panel.py")])
            cli.accion(["complemento", "prisma", "on"])
            creacion.abrir("prisma")
            self.assertEqual(abrir.call_args.args[0][-2:], ["--python", str(traspaso.COMPLEMENTO)])
            cli.accion(["complemento", "prisma", "off"])
            self.assertFalse(traspaso.estado()["complemento"])

    def test_motor_con_plugin_por_peticion_sin_activar_ni_sustituir(self):
        with patch.object(c, "elegir", return_value=str(self.archivo)):
            cli.accion(["proyecto"])
        self.assertFalse((self.proyecto / "addons").exists())
        destino = Path(cli.accion(["complemento", "engine"])["archivo"])
        self.assertIn("EditorPlugin", (destino / "plugin.gd").read_text())
        self.assertEqual(self.archivo.read_text(), "config_version=5\n")
        (destino / "plugin.cfg").write_text("personal")
        with self.assertRaises(ValueError):
            c.complemento_engine()
        self.assertEqual((destino / "plugin.cfg").read_text(), "personal")

    def test_no_se_escribe_a_traves_de_enlaces(self):
        traspaso.configurar(self.archivo)
        (self.proyecto / "addons").symlink_to(self.home)
        with self.assertRaises(OSError):
            c.complemento_engine()
        self.assertFalse((self.home / c.PLUGIN).exists())

    def test_cancelacion_y_lectura_no_descargan(self):
        with (patch.object(c, "elegir", return_value=""), patch.object(d, "descargar") as red,
              contextlib.redirect_stdout(io.StringIO()) as salida):
            self.assertIn("mensaje", cli.accion(["enviar"]))
            self.assertEqual(cli.main(["estado", "--json"]), 0)
            self.assertFalse(json.loads(salida.getvalue())["valido"])
            red.assert_not_called()

    def test_descarga_rechaza_archivos_truncados_grandes_o_sin_https(self):
        for i, (url, limite, sha) in enumerate([("http://example.org/", 4, ""), ("https://example.org/", 1, ""),
                                               ("https://example.org/", 10, "0"*64)]):
            fuente = io.BytesIO(b"123")
            fuente.geturl = lambda: url
            with patch.object(d.urllib.request, "urlopen", return_value=fuente), self.assertRaises(ValueError):
                d.descargar(url, self.home / f"tmp-{i}", limite, sha)

    def test_instalacion_atomica_e_idempotente(self):
        def descargar(url, archivo, limite, suma):
            self.assertEqual(suma, d.SUMAS["x86_64"])
            with zipfile.ZipFile(archivo, "w") as z:
                z.writestr(d.GODOT+"x86_64", b"prueba")
                z.writestr("../../fuera", b"nunca")
        with (patch.object(d.platform, "machine", return_value="x86_64"),
              patch.object(d.shutil, "disk_usage") as disco, patch.object(d, "descargar", side_effect=descargar) as red):
            disco.return_value.free = 3 * 2**30
            d.instalar("engine")
            d.instalar("engine")
            self.assertEqual(c.buscar("engine"), ([str(d.ejecutable("engine"))], "godot"))
            self.assertTrue(os.access(d.ejecutable("engine"), os.X_OK))
            self.assertEqual(list(self.home.rglob("fuera")), [])
            self.assertEqual(red.call_count, 1)

    def test_fallo_no_publica_archivos_parciales(self):
        with (patch.object(d.shutil, "disk_usage") as disco, patch.object(d.platform, "machine", return_value="aarch64"),
              patch.object(d, "descargar", side_effect=ValueError("interrumpido")) as red):
            disco.return_value.free = 3 * 2**30
            with self.assertRaises(ValueError):
                d.instalar("prisma")
            red.assert_not_called()
            with self.assertRaisesRegex(ValueError, "interrumpido"):
                d.instalar("engine")
            self.assertFalse(d.raiz("engine").exists())

    def test_plantilla_solo_copia_archivos_conocidos_y_comprobados(self):
        paquete = self.home / "prisma.zip"
        with zipfile.ZipFile(paquete, "w") as z:
            z.writestr("andromeda-prisma-"+d.REVISION+"/LICENSE", b"ejemplo")
            z.writestr("../../otra.py", b"cambio")
        with patch.object(d.comun, "leer_json", return_value={"LICENSE": hashlib.sha256(b"ejemplo").hexdigest()}):
            d._plantilla(paquete, self.home / "instalar")
            self.assertEqual([p.name for p in (self.home / "instalar").iterdir()], ["LICENSE"])
        with patch.object(d.comun, "leer_json", return_value={"LICENSE": "0"*64}), self.assertRaises(ValueError):
            d._plantilla(paquete, self.home / "descartar")

    @unittest.skipUnless(os.environ.get("ANDROMEDA_PRUEBA_TRASPASO") == "1", "Solo con Godot 4.8")
    def test_panel_de_godot_inserta_y_deshace(self):
        import wave
        godot = os.environ.get("ANDROMEDA_GODOT") or self.real_godot
        self.assertTrue(godot)
        traspaso.configurar(self.archivo)
        destino = Path(c.complemento_engine()["archivo"])
        self.archivo.write_text('config_version=5\n[application]\nconfig/name="Ensayo"\n[editor_plugins]\n'
                               'enabled=PackedStringArray("res://addons/andromeda_creacion/plugin.cfg")\n')
        (self.proyecto / "Principal.tscn").write_text('[gd_scene format=3]\n[node name="Principal" type="Node3D"]\n')
        with wave.open(str(self.home / "Pista.wav"), "wb") as f:
            f.setparams((1, 2, 48000, 48000, "NONE", ""))
            f.writeframes(bytes(96000))
        traspaso.publicar(self.home / "Pista.wav", "Musica")

        def ejecutar(*args):
            r = subprocess.run([godot, "--headless", "--path", str(self.proyecto), *args],
                               cwd=self.home, text=True, capture_output=True, timeout=120)
            self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-2400:])
            self.assertNotIn("SCRIPT ERROR", r.stderr)
            return r.stdout

        ejecutar("--import")
        guion = destino / "plugin.gd"
        contenido = guion.read_text().replace("    recargar()\n", "    recargar()\n    comprobar.call_deferred()\n", 1)
        guion.write_text(contenido + '''
func comprobar() -> void:
    EditorInterface.open_scene_from_path("res://Principal.tscn")
    for n in 120:
        await get_tree().process_frame
        if EditorInterface.get_edited_scene_root():
            break
    recargar()
    var raiz := EditorInterface.get_edited_scene_root()
    assert(raiz and entradas.item_count == 1)
    insertar(0)
    assert(raiz.get_child(0) is AudioStreamPlayer)
    assert(raiz.get_child(0).owner == raiz)
    var h := get_undo_redo()
    var historial := h.get_history_undo_redo(h.get_object_history_id(raiz))
    historial.undo()
    assert(raiz.get_child_count() == 0)
    historial.redo()
    assert(raiz.get_child_count() == 1)
    print("MUSICA_DESHACER_OK")
    get_tree().quit()
''')
        self.assertIn("MUSICA_DESHACER_OK", ejecutar("--editor", "--quit-after", "220"))
