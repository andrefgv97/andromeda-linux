#!/usr/bin/env bash
# Compila los shaders de las caras del Cubo (sombras/CARA/*.frag) para cualquier tarjeta: OpenGL y Vulkan.
#
#     sombras.sh [CARPETA]     por omisión, la de las caras: CARPETA/CARA/sombras/*.qsb
#
# Necesita qsb, el compilador de shaders de Qt 6 (paquete qt6-qtshadertools-devel en Fedora, o el
# que trae PySide6: pyside6-qsb). QSB=/ruta/a/qsb para usar otro.
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
caras="${1:-${aqui}/../../system_files/usr/share/andromeda/caras}"
qsb="${QSB:-$(command -v qsb || command -v pyside6-qsb)}"
for fuente in "${aqui}"/sombras/*/*.frag; do
    cara="$(basename "$(dirname "${fuente}")")"
    hecho="${caras}/${cara}/sombras/$(basename "${fuente}").qsb"
    mkdir -p "$(dirname "${hecho}")"
    "${qsb}" --glsl "300 es,130,150,330" -o "${hecho}" "${fuente}"
    echo "${cara}/$(basename "${hecho}")  $(stat -c %s "${hecho}") bytes"
done
