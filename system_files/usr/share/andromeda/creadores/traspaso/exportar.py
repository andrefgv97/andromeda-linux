"""Ejecutar solo con Prisma/Blender en segundo plano.

SPDX-License-Identifier: GPL-3.0-or-later
"""

from pathlib import Path
import sys

import bpy


if __name__ == "__main__":
    origen, salida = sys.argv[sys.argv.index("--") + 1:]
    if bpy.context.preferences.filepaths.use_scripts_auto_execute:
        raise RuntimeError("Disable automatic script execution before importing .blend files")
    resultado = bpy.ops.wm.open_mainfile(filepath=origen, load_ui=False, use_scripts=False)
    if "FINISHED" not in resultado:
        raise RuntimeError("Could not load scene")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from andromeda_traspaso import exportar
    exportar(Path(salida))
