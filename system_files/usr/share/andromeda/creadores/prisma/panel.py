"""Panel local para el motor de Andromeda Prisma en Blender 5.3.1.
SPDX-License-Identifier: GPL-3.0-or-later
"""
import atexit
from pathlib import Path
import sys

import bpy
from bpy.app.handlers import persistent

# Importar únicamente los módulos instalados junto al binario verificado.
base = Path(bpy.app.binary_path).resolve().parent / "prisma"
sys.path.insert(0, str(base))
try:
    from Andromeda_Prisma import inbox, inspection, transport
finally:
    sys.path.pop(0)

bandeja = inbox.Inbox()
servidor = transport.Server(bandeja)


def t(es, en):
    return es if bpy.app.translations.locale.startswith("es") else en


@persistent
def desconectar(*_):
    servidor.stop()
    bandeja.clear()


def escuchar():
    if not servidor.enabled:
        return None
    generacion = bandeja.generation
    try:
        servidor.tick()
    except (OSError, ValueError):
        desconectar()
        return None
    if bandeja.generation != generacion:
        for ventana in bpy.context.window_manager.windows:
            for area in ventana.screen.areas:
                if area.type == "VIEW_3D":
                    area.tag_redraw()
    return .1


class PRISMA_OT_conectar(bpy.types.Operator):
    bl_idname = "prisma.conectar"
    bl_label = "Andromeda Prisma · MCP"

    def execute(self, context):
        if servidor.enabled:
            servidor.stop()
        else:
            try:
                servidor.start()
            except (OSError, ValueError) as e:
                self.report({"ERROR"}, str(e))
                return {"CANCELLED"}
            if not bpy.app.timers.is_registered(escuchar):
                bpy.app.timers.register(escuchar)
        return {"FINISHED"}


class PRISMA_OT_decidir(bpy.types.Operator):
    bl_idname = "prisma.decidir"
    bl_label = "Andromeda Prisma"
    recibo: bpy.props.StringProperty()
    aceptar: bpy.props.BoolProperty()

    def execute(self, context):
        try:
            bandeja.decide(context.scene, self.recibo, self.aceptar)
        except (ValueError, RuntimeError, KeyError) as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        return {"FINISHED"}


class PRISMA_PT_escena(bpy.types.Panel):
    bl_idname = "PRISMA_PT_escena"
    bl_label = "Andromeda Prisma"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Prisma"

    def draw(self, context):
        ui = self.layout
        obj = context.active_object
        if obj and obj.type == "MESH":
            ui.label(text=obj.name, icon="MESH_DATA")
            ui.label(text=f"{len(obj.data.vertices)} " + t("vértices", "vertices"))
            ui.operator("prisma.revisar", text=t("Revisar malla", "Inspect mesh"))
        ui.separator()
        ui.operator("prisma.conectar", text=t("Desconectar MCP", "Disconnect MCP") if servidor.enabled
                    else t("Conectar MCP local", "Connect local MCP"), depress=servidor.enabled)
        propuesta = bandeja.active()
        if not propuesta:
            ui.label(text=t("Sin propuestas", "No proposals yet"))
            return
        caja = ui.box()
        caja.label(text=propuesta.plan["title"])
        caja.label(text=f"{propuesta.client} · {propuesta.scene}")
        for paso in propuesta.plan["steps"]:
            caja.label(text=paso["op"] + "   " + str(paso.get("object", paso.get("name", ""))))
        for aceptar, texto in ((True, t("Crear toma nueva", "Create new take")), (False, t("Descartar", "Dismiss"))):
            accion = caja.operator("prisma.decidir", text=texto)
            accion.recibo, accion.aceptar = propuesta.receipt, aceptar


class PRISMA_OT_revisar(bpy.types.Operator):
    bl_idname = "prisma.revisar"
    bl_label = "Andromeda Prisma"

    def execute(self, context):
        if not context.active_object or context.active_object.type != "MESH":
            return {"CANCELLED"}
        d = inspection.audit(context.active_object)
        self.report({"INFO"}, t("Triángulos", "Triangles") + f" {d['triangles']}  ·  " +
                    t("Caras degeneradas", "Degenerate faces") + f" {d['degenerate_faces']}  ·  " +
                    t("Vértices aislados", "Isolated vertices") + f" {d['isolated_vertices']}")
        return {"FINISHED"}


for clase in (PRISMA_OT_conectar, PRISMA_OT_decidir, PRISMA_OT_revisar, PRISMA_PT_escena):
    bpy.utils.register_class(clase)
bpy.app.handlers.load_pre.append(desconectar)
atexit.register(servidor.stop)
