#!/usr/bin/env bash
# Compila los dibujos de los fondos vivos (*.frag y *.vert) para cualquier tarjeta, OpenGL y Vulkan.
#
#     assets/fondos/compilar.sh [archivo…]     por omisión, todos
#
# Necesita qsb, el compilador de shaders de Qt 6 (paquete qt6-qtshadertools-devel en Fedora, o el que
# trae PySide6: pyside6-qsb). QSB=/ruta/a/qsb para usar otro.
#
# SPDX-FileCopyrightText: 2026 Andromeda Linux
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
destino="${aqui}/../../system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/sombras"
qsb="${QSB:-$(command -v qsb || command -v pyside6-qsb)}"
mkdir -p "${destino}"
(($#)) || set -- "${aqui}"/*.frag "${aqui}"/*.vert
for fuente in "$@"; do
    [[ -e "${fuente}" ]] || continue
    hecho="${destino}/$(basename "${fuente}").qsb"
    mas=()
    # Lo que mueve los vértices se dibuja junto con lo demás de la escena.
    [[ "${fuente}" == *.vert ]] && mas=(-b)
    "${qsb}" "${mas[@]}" --glsl "300 es,130,150,330" -o "${hecho}" "${fuente}"
    echo "$(basename "${hecho}")  $(stat -c %s "${hecho}") bytes"
done
