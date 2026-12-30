"""Intercambio de Prisma a Engine. La prueba con editores reales es voluntaria."""

import concurrent.futures
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import unittest
from unittest.mock import patch

from apoyo import CasaDePrueba
from andromeda import comun, traspaso


def glb(**extras):
    datos = json.dumps({"asset": {"version": "2.0"}, "meshes": [{}], "materials": [{}],
                        "animations": [{}, {}], "buffers": [{"byteLength": 6}], **extras}).encode()
    datos += b" " * (-len(datos) % 4)
    return struct.pack("<4sIII4s", b"glTF", 2, len(datos) + 36, len(datos), b"JSON") + datos + \
        struct.pack("<I4s", 8, b"BIN\0") + b"123456\0\0"


class Traspaso(unittest.TestCase):
    def setUp(self):
        self.casa = self.enterContext(CasaDePrueba())
        self.proyecto = self.casa / "Mi juego"
        self.proyecto.mkdir()
        self.archivo = self.proyecto / "project.godot"
        self.archivo.write_text('config_version=5\n[application]\nconfig/name="Ejemplo"\n')
        self.glb = self.casa / "Camión azul.glb"
        self.glb.write_bytes(glb())

    def test_recordar_proyecto_y_enviar_sin_ejecutar_nada(self):
        with patch.object(subprocess, "run") as ejecutar:
            self.assertFalse(traspaso.estado()["valido"])
            d = traspaso.configurar(self.archivo)
            self.assertEqual(d["proyecto"], str(self.proyecto))
            self.assertTrue(d["valido"])
            r = traspaso.enviar(self.glb)
            self.assertEqual(r["recurso"], "res://Prisma/Camión azul.glb")
            self.assertEqual((r["mallas"], r["materiales"], r["animaciones"]), (1, 1, 2))
            self.assertEqual(Path(r["archivo"]).read_bytes(), self.glb.read_bytes())
            ejecutar.assert_not_called()

    def test_no_reemplaza_el_destino_si_no_es_proyecto(self):
        traspaso.configurar(self.proyecto)
        (self.casa / "project.godot").write_text("no es un proyecto")
        with self.assertRaises(ValueError):
            traspaso.configurar(self.casa)
        self.assertEqual(traspaso.estado()["proyecto"], str(self.proyecto))
        self.archivo.unlink()
        self.assertFalse(traspaso.estado()["valido"])
        with self.assertRaises(OSError):
            traspaso.enviar(self.glb)

    def test_publicacion_concurrente_no_sobrescribe(self):
        destino = self.proyecto / "Prisma"
        destino.mkdir()
        (destino / self.glb.name).write_bytes(b"mi proyecto")
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            futuros = [pool.submit(traspaso.enviar, self.glb, self.proyecto) for _ in range(6)]
            self.assertEqual(len({f.result()["recurso"] for f in futuros}), 6)
        self.assertEqual((destino / self.glb.name).read_bytes(), b"mi proyecto")
        self.assertEqual(len(list(destino.iterdir())), 7)

    def test_rechaza_enlaces_y_carpetas_fuera_del_proyecto(self):
        enlace = self.casa / "enlace.glb"
        enlace.symlink_to(self.glb)
        with self.assertRaises(OSError):
            traspaso.enviar(enlace, self.proyecto)
        with self.assertRaises(ValueError):
            traspaso.publicar(self.glb, "../otra", self.proyecto)
        destino = self.proyecto / "Prisma"
        destino.symlink_to(self.casa)
        with self.assertRaises(OSError):
            traspaso.enviar(self.glb, self.proyecto)
        self.archivo.unlink()
        self.archivo.symlink_to(self.glb)
        with self.assertRaises(OSError):
            traspaso.configurar(self.archivo)

    def test_glb_incompleto_y_recursos_externos_no_se_publican(self):
        for datos in (b"", b"truncado", glb()[:-2], glb(buffers=[]), glb(meshes={}),
                      glb(images=[{"uri": "../../externa.png"}]), glb(images=[{"uri": "https://example.org/a"}])):
            with self.subTest(tamano=len(datos)):
                self.glb.write_bytes(datos)
                with self.assertRaises(ValueError):
                    traspaso.enviar(self.glb, self.proyecto)
                self.assertFalse(list((self.proyecto / "Prisma").glob("*")))

    def test_complemento_solo_si_se_eligio_y_sin_pisar_archivos(self):
        self.assertEqual(traspaso.argumentos("prisma"), [])
        self.assertTrue(traspaso.instalar()["complemento"])
        d = traspaso.instalar()
        self.assertEqual(traspaso.argumentos("blender"), ["--python", str(traspaso.COMPLEMENTO)])
        self.assertEqual(traspaso.argumentos("engine"), [])
        self.assertFalse(traspaso.desactivar()["complemento"])
        ruta = Path(d["ruta_complemento"])
        ruta.write_text("mis cambios")
        with self.assertRaises(FileExistsError):
            traspaso.instalar()
        traspaso.desactivar()
        self.assertEqual(ruta.read_text(), "mis cambios")

    def test_blend_se_abre_en_otro_proceso_con_scripts_desactivados(self):
        origen = self.casa / "Escena (1).blend"
        origen.write_bytes(b"prueba")
        with (patch("andromeda.creadores.localizar", return_value=["/usr/bin/blender"]),
              patch.object(subprocess, "run") as run):
            run.return_value.returncode = 17
            with self.assertRaises(ValueError):
                traspaso.enviar(origen, self.proyecto)
            args = run.call_args.args[0]
            self.assertEqual(args[-2], str(origen))
            self.assertIn("--disable-autoexec", args)
            self.assertIn("--offline-mode", args)
            self.assertIn("--factory-startup", args)
            self.assertNotEqual(run.call_args.kwargs["env"]["HOME"], str(comun.casa()))
            self.assertFalse((self.proyecto / "Prisma").exists())

    @unittest.skipUnless(os.environ.get("ANDROMEDA_PRUEBA_TRASPASO") == "1", "Solo con editores instalados")
    def test_blender_y_godot_reales(self):
        blender = os.environ.get("ANDROMEDA_BLENDER") or shutil.which("blender")
        godot = os.environ.get("ANDROMEDA_GODOT") or shutil.which("godot")
        self.assertTrue(blender and godot)
        origen = self.casa / "Figura con movimiento.blend"
        guardar = self.casa / "guardar.py"
        guardar.write_text(r'''
import bpy, sys, subprocess, shutil
from pathlib import Path
from unittest.mock import patch
assert hasattr(bpy.ops.export_scene, "andromeda_engine")
objeto = bpy.context.active_object
objeto.name = "Figura"
material = bpy.data.materials.new("Granate")
material.diffuse_color = (0.55, 0.04, 0.08, 1)
objeto.data.materials.clear()
objeto.data.materials.append(material)
for frame in (1, 24):
    objeto.location.x = frame / 10
    objeto.keyframe_insert(data_path="location", frame=frame)
objeto.animation_data.action.name = "Avance"
archivo = Path(sys.argv[-1])
marca = archivo.parent / "ejecutado.txt"
texto = bpy.data.texts.new("traza.py")
texto.write("from pathlib import Path\nPath(" + repr(str(marca)) + ").touch()")
texto.use_module = True
bpy.ops.wm.save_as_mainfile(filepath=str(archivo))

# En el checkout no hay /usr/bin/andromeda. Interceptar solo la entrega del archivo al sistema.
def entrega(orden, **kw):
    assert orden[:3] == ["/usr/bin/andromeda", "3d", "enviar"]
    assert orden[4:] == [str(archivo.parent / "Mi juego"), "--json"]
    shutil.copyfile(orden[3], archivo.parent / "operador.glb")
    return subprocess.CompletedProcess(orden, 0, stdout='{"recurso":"res://Prisma/operador.glb"}')

with patch("subprocess.run", side_effect=entrega):
    assert "FINISHED" in bpy.ops.export_scene.andromeda_engine(proyecto=str(archivo.parent / "Mi juego"))

''')
        leer = self.casa / "leer.gd"
        leer.write_text('''
extends SceneTree
func _initialize():
    var recurso = load(OS.get_cmdline_user_args()[0])
    if recurso == null:
        quit(1)
        return
    var escena = recurso.instantiate()
    var figura = escena.find_child("Figura", true, false)
    var anim = escena.find_children("*", "AnimationPlayer", true, false)
    var correcto = figura is MeshInstance3D and figura.mesh.surface_get_material(0).resource_name == "Granate"
    correcto = correcto and anim.size() > 0 and anim[0].has_animation("Avance")
    escena.free()
    if correcto:
        print("MALLA_MATERIAL_ANIMACION_OK")
    quit(0 if correcto else 2)
''')

        def ejecutar(*args):
            r = subprocess.run(args, cwd=self.casa, capture_output=True, timeout=180)
            self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-2000:])
            return r.stdout

        ejecutar(blender, "--background", "--factory-startup", "--disable-autoexec", "--offline-mode", "-noaudio",
                 "--python-exit-code", "17", "--python", traspaso.COMPLEMENTO, "--python", guardar, "--", origen)
        operador = traspaso.enviar(self.casa / "operador.glb", self.proyecto)
        self.assertGreaterEqual(operador["animaciones"], 1)
        with patch("andromeda.creadores.localizar", return_value=[blender]):
            datos = traspaso.enviar(origen, self.proyecto)
        self.assertFalse((self.casa / "ejecutado.txt").exists())
        self.assertGreaterEqual(datos["animaciones"], 1)
        ejecutar(godot, "--headless", "--path", self.proyecto, "--import")
        for copia in (operador, datos):
            salida = ejecutar(godot, "--headless", "--path", self.proyecto, "--script", leer, "--", copia["recurso"])
            self.assertIn(b"MALLA_MATERIAL_ANIMACION_OK", salida)
