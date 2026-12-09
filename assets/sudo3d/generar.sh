#!/usr/bin/env bash
# Sudo en 3D: del modelo de Tripo (original/) al personaje con esqueleto y animaciones.
#
#   assets/sudo3d/generar.sh
#
# Deja aquí Sudo.blend (con la textura enlazada a original/) y Sudo.glb (textura de
# 2048 px, todas las animaciones). Usa Blender 4.2 o más nuevo: el programa
# (`blender`, o el que diga BLENDER) o, si no está, Blender como módulo de Python
# (`pip install bpy`, con Python 3.11; el intérprete que diga PYTHON_BPY).
set -euo pipefail
aqui="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "${tmp}"' EXIT

if command -v "${BLENDER:-blender}" >/dev/null 2>&1; then
    correr() { "${BLENDER:-blender}" -b --factory-startup --python-exit-code 1 -P "$1" -- "${@:2}"; }
else
    correr() { "${PYTHON_BPY:-python3}" "$1" -- "${@:2}"; }
fi

correr "${aqui}/rig.py" "${tmp}/con-esqueleto.blend"
correr "${aqui}/animar.py" "${tmp}/con-esqueleto.blend" "${tmp}/animado.blend"
correr "${aqui}/material.py" "${tmp}/animado.blend" "${aqui}/Sudo.blend"
correr "${aqui}/exportar.py" "${aqui}/Sudo.blend" "${aqui}/Sudo.glb" 2048
rm -f "${aqui}/Sudo.blend1"
echo "Listo: ${aqui}/Sudo.blend y ${aqui}/Sudo.glb"
