#!/usr/bin/env bash
# Vuelve a generar la marca de Andromeda para el instalador (Anaconda) y la deja en
# iso/marca/, de donde la toma iso/remaster.sh al armar la ISO. Requiere python3 con
# numpy y pillow, y rsvg-convert.
#   assets/instalador/generar.sh
set -euo pipefail
aqui="$(cd "$(dirname "$0")" && pwd)"
raiz="$(cd "${aqui}/../.." && pwd)"
python3 "${aqui}/generar.py" "${raiz}" "${raiz}/iso/marca"
