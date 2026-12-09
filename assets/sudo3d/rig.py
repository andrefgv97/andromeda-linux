"""Sudo en 3D: esqueleto y pesos.

Toma el modelo de Tripo (OBJ + textura), suelda los vértices repetidos en las
costuras de UV, arma un esqueleto de pingüino y calcula los pesos con «calor de
hueso» (heat) sobre una copia cerrada del modelo (remallado por vóxeles), porque
el original tiene piezas sueltas (collar, ojos, puños, medallón) donde el cálculo
directo falla. Los pesos pasan al modelo original por cercanía.

    python rig.py -- <salida.blend>              (con bpy, Blender como módulo de Python)
    blender -b -P rig.py -- <salida.blend>      (con Blender)
"""

import os
import sys

import bpy  # noqa: I001 (bpy primero: deja importar bmesh y mathutils)
import bmesh
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
ORIGEN = os.path.join(AQUI, "original", "Space_Penguin.obj")

# Huesos: nombre, cabeza, cola, padre, deforma. El modelo mira hacia -Y; su
# izquierda es +X (sufijo .L, como acostumbra Blender).
HUESOS = [
    ("raiz", (0, 0, 0), (0, 0.12, 0), None, False),
    ("cuerpo", (0, 0.03, 0.08), (0, 0.03, 0.30), "raiz", True),
    ("torso", (0, 0.03, 0.30), (0, 0.01, 0.46), "cuerpo", True),
    ("pecho", (0, 0.01, 0.46), (0, 0.0, 0.58), "torso", True),
    ("cabeza", (0, 0.0, 0.58), (0, -0.02, 0.86), "pecho", True),
    ("cresta", (0, -0.055, 0.875), (0, -0.085, 0.945), "cabeza", True),
    ("aleta.L", (0.20, 0.012, 0.50), (0.36, 0.012, 0.50), "pecho", True),
    ("aleta_punta.L", (0.36, 0.012, 0.50), (0.50, 0.010, 0.492), "aleta.L", True),
    ("pierna.L", (0.115, 0.03, 0.15), (0.14, 0.02, 0.06), "cuerpo", True),
    ("pie.L", (0.14, 0.02, 0.06), (0.15, -0.10, 0.012), "pierna.L", True),
]


def espejar(nombre):
    return nombre.replace(".L", ".R")


def huesos_completos():
    todos = []
    for nombre, cabeza, cola, padre, deforma in HUESOS:
        todos.append((nombre, cabeza, cola, padre, deforma))
        if nombre.endswith(".L"):
            todos.append((espejar(nombre), (-cabeza[0], cabeza[1], cabeza[2]), (-cola[0], cola[1], cola[2]),
                          espejar(padre) if padre and padre.endswith(".L") else padre, deforma))
    return todos


def importar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=ORIGEN)
    obj = bpy.context.selected_objects[0]
    obj.name = "Sudo"
    obj.data.name = "Sudo"
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def armar_esqueleto():
    datos = bpy.data.armatures.new("Esqueleto")
    arm = bpy.data.objects.new("Esqueleto", datos)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    for nombre, cabeza, cola, padre, deforma in huesos_completos():
        h = datos.edit_bones.new(nombre)
        h.head = Vector(cabeza)
        h.tail = Vector(cola)
        h.use_deform = deforma
        # El eje Z local de cada hueso apunta hacia atrás (+Y) o arriba, parejo en ambos lados.
        h.align_roll(Vector((0, 0, 1)) if abs(h.vector.z) < abs(h.vector.length) * 0.7 else Vector((0, 1, 0)))
        if padre:
            h.parent = datos.edit_bones[padre]
            h.use_connect = (Vector(cabeza) - datos.edit_bones[padre].tail).length < 1e-6
    bpy.ops.object.mode_set(mode='OBJECT')
    datos.display_type = 'STICK'
    return arm


def pesos(obj, arm):
    # Copia cerrada para el cálculo: vóxeles de 7 mm (los dedos miden unos 2 cm).
    proxy = obj.copy()
    proxy.data = obj.data.copy()
    proxy.name = "Sudo_proxy"
    bpy.context.scene.collection.objects.link(proxy)
    mod = proxy.modifiers.new("remallar", 'REMESH')
    mod.mode = 'VOXEL'
    mod.voxel_size = 0.007
    mod.use_smooth_shade = True
    bpy.context.view_layer.objects.active = proxy
    bpy.ops.object.select_all(action='DESELECT')
    proxy.select_set(True)
    bpy.ops.object.modifier_apply(modifier="remallar")
    print("proxy:", len(proxy.data.vertices), "vértices")
    # Pesos automáticos (calor de hueso) en la copia.
    bpy.ops.object.select_all(action='DESELECT')
    proxy.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    vacios = [g.name for g in proxy.vertex_groups]
    print("grupos en la copia:", vacios)
    # Pasa los pesos al original por cercanía.
    for g in proxy.vertex_groups:
        obj.vertex_groups.new(name=g.name)
    dt = obj.modifiers.new("pesos", 'DATA_TRANSFER')
    dt.object = proxy
    dt.use_vert_data = True
    dt.data_types_verts = {'VGROUP_WEIGHTS'}
    dt.vert_mapping = 'POLYINTERP_NEAREST'
    dt.layers_vgroup_select_src = 'ALL'
    dt.layers_vgroup_select_dst = 'NAME'
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.datalayout_transfer(modifier="pesos")
    bpy.ops.object.modifier_apply(modifier="pesos")
    bpy.data.objects.remove(proxy, do_unlink=True)


def corregir_pies(obj):
    """Los pies y los dedos son del hueso del pie; el tobillo se reparte con la pierna,
    y la pierna casi no toca la panza (así al levantar un pie no se abolla el cuerpo)."""
    grupos = {g.name: g for g in obj.vertex_groups}
    for lado, signo in (("L", 1), ("R", -1)):
        pie = grupos[f"pie.{lado}"]
        pierna = grupos[f"pierna.{lado}"]
        for v in obj.data.vertices:
            x, y, z = v.co
            if x * signo < 0.05:
                continue
            if z < 0.05:
                t = 1.0
            elif z < 0.085:
                t = 1.0 - (z - 0.05) / 0.035
            else:
                t = 0.0
            if t <= 0:
                continue
            # El resto del peso se escala para que la suma siga siendo 1.
            otros = [(g, g.weight(v.index)) for g in obj.vertex_groups
                     if g.name not in (pie.name, pierna.name) and _peso(g, v.index) > 0]
            for g, w in otros:
                g.add([v.index], w * (1 - t), 'REPLACE')
            pie.add([v.index], t * 0.85, 'REPLACE')
            pierna.add([v.index], t * 0.15, 'REPLACE')


def _peso(g, i):
    try:
        return g.weight(i)
    except RuntimeError:
        return 0.0


def limpiar(obj):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
    bpy.ops.object.vertex_group_clean(group_select_mode='ALL', limit=0.01)
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    bpy.ops.object.mode_set(mode='OBJECT')


def main():
    salida = sys.argv[sys.argv.index("--") + 1]
    obj = importar()
    arm = armar_esqueleto()
    pesos(obj, arm)
    corregir_pies(obj)
    limpiar(obj)
    # El modelo, hijo del esqueleto.
    obj.parent = arm
    mod = obj.modifiers.get("Armature") or obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm
    sin_peso = sum(1 for v in obj.data.vertices if not v.groups)
    print("vértices sin peso:", sin_peso)
    bpy.ops.wm.save_as_mainfile(filepath=salida)
    print("guardado", salida)


if __name__ == "__main__":
    main()
