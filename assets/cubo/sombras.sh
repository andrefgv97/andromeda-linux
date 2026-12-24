#!/usr/bin/env bash
# Compila los shaders de las caras del Cubo (sombras/*.frag) para cualquier tarjeta: OpenGL y Vulkan.
#
# Necesita qsb, el compilador de shaders de Qt 6 (paquete qt6-qtshadertools-devel en Fedora, o el
# que trae PySide6: pyside6-qsb). QSB=/ruta/a/qsb para usar otro.
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
destino="${1:-${aqui}/../../system_files/usr/share/andromeda/caras/juegos/sombras}"
qsb="${QSB:-$(command -v qsb || command -v pyside6-qsb)}"
mkdir -p "${destino}"
for fuente in "${aqui}"/sombras/*.frag; do
    nombre="$(basename "${fuente}" .frag)"
    "${qsb}" --glsl "300 es,130,150,330" -o "${destino}/${nombre}.frag.qsb" "${fuente}"
    echo "${nombre}.frag.qsb  $(stat -c %s "${destino}/${nombre}.frag.qsb") bytes"
done
