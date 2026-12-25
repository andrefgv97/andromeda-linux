#!/usr/bin/env python3
"""Sudo nadando, visto desde arriba: 16 fotos de una brazada, para el fondo «Agua clara».

    nadador.py CARPETA LADO

Los pingüinos vuelan bajo el agua: es su movimiento de volar (assets/sudo3d/poses.js), acostado.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from comun import *  # noqa: E402,F403
from mathutils import Quaternion  # noqa: E402

RAIZ = Path(__file__).resolve().parents[3]


def trae_a_sudo(accion, trajes=()):
    """Sudo con uno de sus movimientos, colgado de un objeto que se puede mover. Devuelve ese objeto y sus piezas."""
    antes = set(bpy.data.objects)
    fuera = tuple(f"{t}_" for t in ("piloto", "super", "navidad", "dj"))
    with bpy.data.libraries.load(str(RAIZ / "assets/sudo3d/Sudo.blend")) as (hay, trae):
        trae.collections = [c for c in hay.collections if c in trajes]
        trae.objects = [o for o in hay.objects if not o.startswith(fuera)]
        trae.actions = [accion]
    s = bpy.context.scene
    for o in [*trae.objects, *(o for c in trae.collections for o in c.objects)]:
        if o is not None and o.name not in s.collection.objects:
            s.collection.objects.link(o)
            o.hide_render = False
    for o in [o for o in bpy.data.objects if o not in antes and o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(o)                                              # la luz la pone cada escena
    d = bpy.data.objects["esqueleto"].animation_data or bpy.data.objects["esqueleto"].animation_data_create()
    d.action = trae.actions[0]
    d.action_slot = trae.actions[0].slots[0]
    base = bpy.data.objects.new("base", None)
    s.collection.objects.link(base)
    suyas = [o for o in bpy.data.objects if o not in antes and o is not base]
    bpy.context.view_layer.update()
    for o in suyas:
        if o.parent is None or o.parent not in suyas:
            m = o.matrix_world.copy()
            o.parent, o.matrix_parent_inverse, o.matrix_world = base, Matrix(), m
    return base, suyas


def main():
    salida, lado = Path(sys.argv[1]), int(sys.argv[2])
    salida.mkdir(parents=True, exist_ok=True)
    s = empezar(lado, lado, int(os.environ.get("MUESTRAS", 40)), True)
    mundo(rgb("#8fc4e6"), 0.55)
    base, _ = trae_a_sudo("volar")
    # De pie mira hacia −Y con la cabeza hacia +Z. Nadando: la cabeza hacia +X y la panza hacia abajo.
    base.rotation_mode = "QUATERNION"
    base.rotation_quaternion = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_quaternion()
    base.location = (-0.50, 0, 0)
    # La cabeza se echa para atrás, para ver a dónde va.
    esq = bpy.data.objects["esqueleto"]
    bolsa = esq.animation_data.action.layers[0].strips[0].channelbags[0]
    for hueso, grados in (("cabeza", -68), ("pecho", -6)):
        for c in [c for c in bolsa.fcurves if c.data_path == f'pose.bones["{hueso}"].rotation_quaternion']:
            bolsa.fcurves.remove(c)
        esq.pose.bones[hueso].rotation_quaternion = Quaternion((1, 0, 0), math.radians(grados))
    foco("sol", (-2.6, 3.2, 5.0), (0, 0, 0), rgb("#fff3dc"), 520, 0.8)
    camara("ORTHO", (-0.02, 0, 6), (-0.02, 0, 0), "Y", ortho_scale=1.44)
    for k in [int(k) for k in os.environ.get("CUADROS", "").split(",") if k] or range(16):
        s.frame_set(1 + k // 2, subframe=k % 2 / 2)                             # una brazada dura ocho cuadros
        np.save(salida / f"nadador-{k:02d}.npy", retrata().astype(np.float16))
        print(k, flush=True)


if __name__ == "__main__":
    main()
