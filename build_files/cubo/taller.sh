#!/usr/bin/env bash
# taller.sh DESTINO: hace andromeda-cara, el programa que abre las caras del Cubo, y andromeda-consola,
# el motor de sonido de la del Estudio.
#
# Corre en la etapa «taller» del Containerfile, después de forro/taller.sh, que ya instaló el
# compilador y las cabeceras de Qt.
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
destino="$1"
mkdir -p "${destino}"

# Con las cabeceras de la misma versión de Qt que trae la base (ver forro/taller.sh).
arquitectura="$(uname -m)"
read -r version entrega <<<"$(rpm -q --qf '%{version} %{release}' "qt6-qtdeclarative.${arquitectura}")"
exactas="qt6-qtdeclarative-devel-${version}-${entrega}.${arquitectura}"
instala() { dnf5 -y install --setopt=install_weak_deps=False gcc-c++ "$@"; }
instala "${exactas}" ||
    instala "https://kojipkgs.fedoraproject.org/packages/qt6-qtdeclarative/${version}/${entrega}/${arquitectura}/${exactas}.rpm" ||
    instala qt6-qtdeclarative-devel

# Las de PipeWire, para el motor de la consola. Su biblioteca no cambia de una versión a otra: si no
# hay de la misma, sirven las que haya.
read -r suya de <<<"$(rpm -q --qf '%{version} %{release}' "pipewire-libs.${arquitectura}")"
instala "pipewire-devel-${suya}-${de}.${arquitectura}" ||
    instala "https://kojipkgs.fedoraproject.org/packages/pipewire/${suya}/${de}/${arquitectura}/pipewire-devel-${suya}-${de}.${arquitectura}.rpm" ||
    instala pipewire-devel

# Prueba corta FP32 de la Radeon integrada. Solo se lanza bajo demanda.
if [[ "${arquitectura}" == x86_64 ]]; then
    instala gcc glslang vulkan-headers vulkan-loader-devel
    compilador="$(command -v glslangValidator || command -v glslang)"
    "${compilador}" -V -S comp "${aqui}/fp32.comp" -o "${destino}/fp32.spv"
    gcc -std=c11 -O2 -Wall -Wextra "${aqui}/fp32.c" -o "${destino}/andromeda-fp32" -lvulkan -lm
fi

usadas="$(rpm -q --qf '%{version}' qt6-qtdeclarative-devel)"
if [[ "${usadas%.*}" != "${version%.*}" ]]; then
    # Sin este programa la imagen sale sin las caras del Cubo (las quita el paso 76). No es motivo
    # para dejar a nadie sin sus actualizaciones.
    echo "::warning::El Cubo se queda fuera: la base trae Qt ${version} y solo hay cabeceras de Qt ${usadas}"
    exit 0
fi
bash "${aqui}/compila.sh" "${destino}"
