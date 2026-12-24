#!/usr/bin/env bash
# compila.sh DESTINO: hace andromeda_forro.so, el complemento de Dolphin. Pide gcc-c++ y qt6-qtbase-devel.
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
destino="$1"
obra="$(mktemp -d)"
trap 'rm -rf "${obra}"' EXIT
moc="$(command -v moc-qt6 || echo /usr/lib64/qt6/libexec/moc)"
"${moc}" "${aqui}/forro.cpp" -o "${obra}/forro.moc"
mkdir -p "${destino}"
# Sin nada que cambie de una compilación a otra: la capa solo baja de nuevo si cambia el código.
read -ra banderas <<<"$(pkg-config --cflags --libs Qt6Widgets)"
g++ -std=c++20 -O2 -fPIC -shared -fvisibility=hidden -Wall -Wextra -Werror "-ffile-prefix-map=${aqui}=." "-ffile-prefix-map=${obra}=." -Wl,--build-id=none -Wl,--as-needed -s \
    "-I${obra}" "${aqui}/forro.cpp" -o "${destino}/andromeda_forro.so" "${banderas[@]}"
