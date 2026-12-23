#!/usr/bin/env bash
# Sudo en 3D: del modelo de Tripo (original/) al pingüino con plumas, sus trajes y sus retratos.
#
#   assets/sudo3d/generar.sh            todo: el modelo, Sudo.blend, Sudo.glb y las poses de Despegue
#   assets/sudo3d/generar.sh modelo     lo mismo, sin los retratos (que son lo que más tarda)
#
# Pasos:
#   rig.py         esqueleto y pesos sobre el modelo original (de aquí salen los pesos)
#   forma.py       la piel sin costuras, los ojos con párpados, el pico que abre, las patas y el metal
#   esqueleto.py   pasa los pesos a la piel nueva          trajes.py   piloto, superusuario, DJ y Navidad
#   poses.js       los movimientos, escritos una sola vez: los usan Blender, Sudo.glb y la página
#   web.py         mallas y texturas ligeras (para vivo/)  glb.py      Sudo.glb           blend.py  Sudo.blend
#   retratos.py    los retratos con plumas (Cycles)        escenas.py  fantasma, trineo y fondo de pantalla
#
# Necesita Blender como módulo de Python (`pip install bpy numpy scipy pillow opencv-python-headless`,
# con el Python que pida esa versión; el intérprete que diga PYTHON_BPY), Node y unos 5 GB de memoria
# libres. Sin tarjeta de video y con dos núcleos, el modelo tarda tres minutos y cada retrato, dos.
set -euo pipefail
aqui="$(cd "$(dirname "$0")" && pwd)"
raiz="$(cd "${aqui}/../.." && pwd)"
py="${PYTHON_BPY:-python3}"
tmp="$(mktemp -d)"
trap 'rm -rf "${tmp}"' EXIT

"${py}" "${aqui}/rig.py" -- "${tmp}/con-esqueleto.blend"
"${py}" "${aqui}/forma.py" -- "${tmp}/forma.blend"
"${py}" "${aqui}/esqueleto.py" -- "${tmp}/forma.blend" "${tmp}/con-esqueleto.blend"
"${py}" "${aqui}/trajes.py" -- "${tmp}/forma.blend" "${tmp}/sudo.blend"
"${py}" "${aqui}/web.py" -- "${tmp}/sudo.blend" "${aqui}/vivo/datos"
"${py}" "${aqui}/glb.py" "${aqui}/vivo/datos" "${aqui}/_cache/poses.json" "${aqui}/Sudo.glb"
"${py}" "${aqui}/blend.py" -- "${tmp}/sudo.blend" "${aqui}/Sudo.blend"
cp "${aqui}/poses.js" "${aqui}/vivo/poses.js"
[[ "${1:-}" == modelo ]] && exit 0

"${py}" "${aqui}/retratos.py" -- "${tmp}/sudo.blend" "${tmp}" despegue 640 128
"${py}" "${aqui}/../despegue/sudo.py" "${tmp}/despegue" \
    "${raiz}/system_files/usr/share/plasma/plasmoids/org.andromeda.despegue/contents/images"
echo "Listo. Falta volver a hacer lo que sale de esas poses:"
echo "  python3 assets/terminal/generar.py   (Sudo en la terminal)"
echo "  python3 assets/estudio/generar.py    (la calcomanía del Modo Estudio)"
