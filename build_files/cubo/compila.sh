#!/usr/bin/env bash
# compila.sh DESTINO: hace andromeda-cara, el programa que abre las caras del Cubo, y andromeda-consola,
# el motor de sonido del Estudio. Pide gcc-c++, qt6-qtdeclarative-devel y
# pipewire-devel.
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
destino="$1"
obra="$(mktemp -d)"
trap 'rm -rf "${obra}"' EXIT
moc="$(command -v moc-qt6 || echo /usr/lib64/qt6/libexec/moc)"
"${moc}" "${aqui}/cara.cpp" -o "${obra}/cara.moc"
mkdir -p "${destino}"
# Sin nada que cambie de una compilación a otra: la capa solo baja de nuevo si cambia el código.
read -ra banderas <<<"$(pkg-config --cflags --libs Qt6Quick Qt6DBus)"
comunes=(-O2 -fPIC -pie -Wall -Wextra -Werror "-ffile-prefix-map=${aqui}=." "-ffile-prefix-map=${obra}=." "-Wl,--build-id=none" "-Wl,--as-needed" -s)
g++ -std=c++20 "${comunes[@]}" "-I${obra}" "${aqui}/cara.cpp" -o "${destino}/andromeda-cara" "${banderas[@]}"
read -ra banderas <<<"$(pkg-config --cflags --libs libpipewire-0.3)"
gcc -std=gnu11 "${comunes[@]}" "${aqui}/consola.c" -o "${destino}/andromeda-consola" "${banderas[@]}" -lm
