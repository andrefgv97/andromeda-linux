"""El material de Sudo: plumaje suave y mate (sin «sheen», que en la web aclaraba el
índigo). La textura queda enlazada a original/ con una ruta relativa, o metida en
el .blend con --empacar (para pasarlo como un solo archivo).

    python material.py -- <entrada.blend> <salida.blend> [--empacar]
"""

import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
empacar = "--empacar" in args
args = [a for a in args if a != "--empacar"]
bpy.ops.wm.open_mainfile(filepath=args[0])

mat = bpy.data.objects["Sudo"].active_material
mat.name = "Sudo"
n = mat.node_tree.nodes.get("Principled BSDF")
n.inputs["Roughness"].default_value = 0.72
n.inputs["Specular IOR Level"].default_value = 0.35
if "Specular Tint" in n.inputs:
    n.inputs["Specular Tint"].default_value = (1, 1, 1, 1)
n.inputs["Metallic"].default_value = 0.0
if "Sheen Weight" in n.inputs:
    n.inputs["Sheen Weight"].default_value = 0.0

img = [i for i in bpy.data.images if i.size[0] > 0][0]
img.name = "Sudo_color"
if empacar:
    img.pack()
bpy.ops.wm.save_as_mainfile(filepath=args[1], compress=True)
if not empacar:
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=True)
print("ok", img.size[:], img.filepath)
