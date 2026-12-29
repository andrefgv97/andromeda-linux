#!/usr/bin/env bash
# Compila los shaders del Cubo para cualquier tarjeta, OpenGL y Vulkan, y los deja en su lugar:
#
#     sombras/CARA/       los de cada cara, en andromeda/caras/CARA/sombras/
#     sombras/cubo/       los del Cubo que gira, en el efecto de KWin
#     sombras/cubito/     el de su botón, en su widget
#
#     sombras.sh [CARPETA]     por omisión, system_files/usr/share
#
# Lo que comparten varias va en un .glsl junto a ellas (torre/oficio.glsl): entra con #include y no se compila solo.
#
# Necesita qsb, el compilador de shaders de Qt 6 (paquete qt6-qtshadertools-devel en Fedora, o el
# que trae PySide6: pyside6-qsb). QSB=/ruta/a/qsb para usar otro.
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
compartido="${1:-${aqui}/../../system_files/usr/share}"
qsb="${QSB:-$(command -v qsb || command -v pyside6-qsb)}"
for fuente in "${aqui}"/sombras/*/*.{frag,vert}; do
    [[ -e "${fuente}" ]] || continue
    de="$(basename "$(dirname "${fuente}")")"
    case "${de}" in
        cubo) carpeta="${compartido}/kwin/effects/andromeda_cubo/contents/ui/sombras" ;;
        cubito) carpeta="${compartido}/plasma/plasmoids/org.andromeda.cubo/contents/shaders" ;;
        *) carpeta="${compartido}/andromeda/caras/${de}/sombras" ;;
    esac
    hecho="${carpeta}/$(basename "${fuente}").qsb"
    mkdir -p "${carpeta}"
    "${qsb}" --glsl "300 es,130,150,330" -o "${hecho}" "${fuente}"
    echo "${de}/$(basename "${hecho}")  $(stat -c %s "${hecho}") bytes"
done
