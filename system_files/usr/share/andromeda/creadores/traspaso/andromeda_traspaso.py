"""Complemento local para Prisma y Blender, también utilizable desde --python.

SPDX-License-Identifier: GPL-3.0-or-later
"""

import json
from pathlib import Path
import subprocess
import tempfile

import bpy

bl_info = {
    "name": "Andromeda · Prisma → Engine",
    "author": "Andromeda Linux",
    "version": (1, 0, 0),
    "blender": (4, 3, 0),
    "location": "File > Export",
    "category": "Import-Export",
}


def t(es, en):
    return es if bpy.app.translations.locale.startswith("es") else en


def exportar(archivo, seleccion=False):
    resultado = bpy.ops.export_scene.gltf(
        filepath=str(archivo), check_existing=False, export_format="GLB",
        export_materials="EXPORT", export_animations=True, export_animation_mode="ACTIONS",
        use_active_scene=True, use_selection=seleccion)
    if "FINISHED" not in resultado or not archivo.is_file():
        raise ValueError(t("Falló la exportación GLB", "GLB export failed"))


class ANDROMEDA_OT_enviar(bpy.types.Operator):
    bl_idname = "export_scene.andromeda_engine"
    bl_label = t("Enviar a Engine o Godot", "Send to Engine or Godot")
    bl_description = t("Crea un GLB nuevo con materiales y animaciones en la carpeta Prisma del proyecto",
                       "Create a GLB with materials and animations in the project's Prisma folder")

    proyecto: bpy.props.StringProperty(
        name=t("Proyecto", "Project"), subtype="DIR_PATH", options={"SKIP_SAVE"})
    seleccion: bpy.props.BoolProperty(
        name=t("Solo la selección", "Selection only"), default=False, options={"SKIP_SAVE"})

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=440)

    def draw(self, context):
        self.layout.prop(self, "proyecto")
        self.layout.label(text=t("Vacío usa el proyecto elegido en Andromeda",
                                 "Leave blank to use Andromeda's selected project"))
        self.layout.prop(self, "seleccion")

    def execute(self, context):
        if self.seleccion and not context.selected_objects:
            self.report({"ERROR"}, t("Selecciona al menos un objeto", "Select at least one object"))
            return {"CANCELLED"}
        try:
            with tempfile.TemporaryDirectory(prefix="prisma-") as temporal:
                nombre = Path(bpy.data.filepath).stem or "Prisma"
                archivo = Path(temporal) / (nombre + ".glb")
                exportar(archivo, self.seleccion)
                orden = ["/usr/bin/andromeda", "3d", "enviar", str(archivo)]
                if self.proyecto:
                    orden.append(bpy.path.abspath(self.proyecto))
                resultado = subprocess.run([*orden, "--json"], capture_output=True, text=True, timeout=180)
                if resultado.returncode:
                    raise ValueError(resultado.stderr.strip() or t("Revisa el proyecto de destino",
                                                                   "Check the target project"))
                self.report({"INFO"}, json.loads(resultado.stdout)["recurso"])
        except (KeyError, OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as e:
            self.report({"ERROR"}, str(e)[:260])
            return {"CANCELLED"}
        return {"FINISHED"}


def menu(self, context):
    self.layout.operator(ANDROMEDA_OT_enviar.bl_idname, icon="EXPORT")


def register():
    bpy.utils.register_class(ANDROMEDA_OT_enviar)
    bpy.types.TOPBAR_MT_file_export.append(menu)


def unregister():
    bpy.types.TOPBAR_MT_file_export.remove(menu)
    bpy.utils.unregister_class(ANDROMEDA_OT_enviar)


if __name__ == "__main__":
    register()
