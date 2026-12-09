"""Hojas de contacto para revisar las animaciones a ojo (Workbench, rápido).

    python revisar.py -- <Sudo.blend> <carpeta> <anim1,anim2,...> [cuadros] [tres|frente|izq]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from comun import escena_render, camara, apuntar
args = sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=args[0])
salida = args[1]
clips = args[2].split(",")
cuadros = int(args[3]) if len(args) > 3 else 6
arm = bpy.data.objects["Esqueleto"]
esc = escena_render((300, 340))
cam = camara(ortho=1.45)
c = Vector((0, 0, 0.58))
vista = args[4] if len(args) > 4 else "tres"
dirs = {"tres": (0.55, -0.85, 0.18), "frente": (0.0, -1, 0.12), "izq": (-0.55, -0.85, 0.18)}
apuntar(cam, c + Vector(dirs[vista]).normalized() * 4, c)
for nombre in clips:
    accion = bpy.data.actions[nombre]
    arm.animation_data.action = accion
    if hasattr(arm.animation_data, "action_slot") and arm.animation_data.action_slot is None and len(accion.slots):
        arm.animation_data.action_slot = accion.slots[0]
    a, b = int(accion.frame_range[0]), int(accion.frame_range[1])
    for i in range(cuadros):
        f = a + round(i * (b - a) / cuadros)
        esc.frame_set(f)
        if nombre == "despegue":
            cam.data.ortho_scale = 1.45 + 2.0 * i / cuadros
        else:
            cam.data.ortho_scale = 1.45
        esc.render.filepath = f"{salida}/{nombre}-{i:02d}.png"
        bpy.ops.render.render(write_still=True)
print("ok")
