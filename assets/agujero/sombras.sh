#!/usr/bin/env bash
# Compila los shaders de Agujero Negro (*.frag) para cualquier tarjeta: OpenGL y Vulkan.
#
# Necesita qsb, el compilador de shaders de Qt 6 (paquete qt6-qtshadertools-devel en Fedora, o
# el que trae PySide6: pyside6-qsb). QSB=/ruta/a/qsb para usar otro.
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
destino="${aqui}/../../system_files/usr/share/plasma/plasmoids/org.andromeda.agujero/contents/shaders"
qsb="${QSB:-$(command -v qsb || command -v pyside6-qsb)}"
mkdir -p "${destino}"
for fuente in "${aqui}"/*.frag; do
    nombre="$(basename "${fuente}" .frag)"
    LC_ALL=C.UTF-8 "${qsb}" --glsl "300 es,130,150,330" -o "${destino}/${nombre}.frag.qsb" "${fuente}"
    echo "${nombre}.frag.qsb  $(stat -c %s "${destino}/${nombre}.frag.qsb") bytes"
done
