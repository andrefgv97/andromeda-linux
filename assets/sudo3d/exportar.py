"""Exporta Sudo animado a glTF binario (.glb) con todas sus animaciones.

La textura original mide 8192 px; para el .glb se baja a `lado` px (JPEG). Cada
acción del esqueleto sale como una animación con su nombre (reposo, caminar…).

    python exportar.py -- <sudo.blend> <salida.glb> [lado]
"""

import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
origen, destino = args[0], args[1]
lado = int(args[2]) if len(args) > 2 else 2048

bpy.ops.wm.open_mainfile(filepath=origen)

for img in bpy.data.images:
    if img.size[0] > lado:
        # Queda «modificada» en memoria: el exportador la codifica desde los píxeles.
        img.scale(lado, lado)
        print("textura:", img.name, img.size[:], "modificada:", img.is_dirty)

arm = bpy.data.objects["Esqueleto"]
arm.animation_data.action = bpy.data.actions["reposo"]

bpy.ops.export_scene.gltf(
    filepath=destino,
    export_format='GLB',
    export_image_format='JPEG',
    export_jpeg_quality=88,
    export_texcoords=True,
    export_normals=True,
    export_materials='EXPORT',
    export_skins=True,
    export_all_influences=False,
    export_def_bones=False,
    export_animations=True,
    export_animation_mode='ACTIONS',
    export_force_sampling=True,
    export_optimize_animation_size=True,
    export_anim_slide_to_zero=True,
    export_yup=True,
    export_apply=False,
)
print("exportado:", destino)
