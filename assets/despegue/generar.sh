#!/usr/bin/env bash
# Vuelve a generar lo que Despegue (la bienvenida) trae hecho de antemano y lo deja
# en su plasmoide:
#   contents/images/llama.png, brillo-*.png   la llama de la mochila y los brillos
#   contents/images/destello.png, rotulo.png  destellos y el rótulo de la intro
#   contents/sounds/despegue.oga              el sonido de la intro
#   contents/sounds/fiesta.oga                la música de la fiesta escondida
# Sudo (sudo-<pose>.png y @2x) sale de sus retratos en 3D: assets/sudo3d/generar.sh.
# Requiere python3 con numpy, scipy y pillow, y ffmpeg (con libvorbis).
#   assets/despegue/generar.sh
set -euo pipefail
aqui="$(cd "$(dirname "$0")" && pwd)"
raiz="$(cd "${aqui}/../.." && pwd)"
paquete="${raiz}/system_files/usr/share/plasma/plasmoids/org.andromeda.despegue/contents"

mkdir -p "${paquete}/images" "${paquete}/sounds"

python3 "${aqui}/luces.py" "${paquete}/images" "${raiz}/system_files/usr/share/fonts/andromeda"
python3 "${aqui}/sonido.py" "${paquete}/sounds/despegue.oga"
python3 "${aqui}/fiesta.py" "${paquete}/sounds/fiesta.oga"
echo "Listo: ${paquete}"
