#!/usr/bin/env python3
"""La sombra de Sudo saludando, para el fondo «Sombra de hojas»: solo su silueta.

    sombra.py CARPETA LADO

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from comun import *  # noqa: E402,F403
from mathutils import Quaternion  # noqa: E402
from nadador import trae_a_sudo  # noqa: E402

CUANTAS = 24


def main():
    salida, lado = Path(sys.argv[1]), int(sys.argv[2])
    salida.mkdir(parents=True, exist_ok=True)
    s = empezar(lado, lado, 8, True)
    s.cycles.use_denoising = False
    trae_a_sudo("saludo")
    accion = bpy.data.objects["esqueleto"].animation_data.action
    a, b = accion.frame_range
    print("saludo", a, b, flush=True)
    # Como en las sombras chinescas: el cuerpo de frente, con la aleta que saluda, y la cabeza de perfil, con su pico.
    esq = bpy.data.objects["esqueleto"]
    bolsa = accion.layers[0].strips[0].channelbags[0]
    for c in [c for c in bolsa.fcurves if c.data_path == 'pose.bones["cabeza"].rotation_quaternion']:
        bolsa.fcurves.remove(c)
    esq.pose.bones["cabeza"].rotation_quaternion = Quaternion((0, 0, 1), math.radians(float(os.environ.get("GIRO", 80))))
    camara("ORTHO", (0.5, -4, 0.62), (0, 0, 0.50), "Y", ortho_scale=1.34)
    for k in [int(k) for k in os.environ.get("CUADROS", "").split(",") if k] or range(CUANTAS):
        f = a + (b - a) * k / CUANTAS
        s.frame_set(int(f), subframe=f - int(f))
        np.save(salida / f"sombra-{k:02d}.npy", retrata()[:, :, 3].astype(np.float16))
    print("listo", flush=True)


if __name__ == "__main__":
    main()
