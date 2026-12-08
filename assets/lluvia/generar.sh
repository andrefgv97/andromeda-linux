#!/usr/bin/env bash
# Vuelve a generar las imágenes del fondo «Lluvia de código y notas» (el animado,
# org.andromeda.lluvia, y su versión fija, AndromedaLluvia) y las deja en
# system_files/. Baja la letra Martian Mono (OFL) de Google Fonts y comprueba su
# huella. Requiere python3 con numpy y pillow, y curl.
#   assets/lluvia/generar.sh
set -euo pipefail
aqui="$(cd "$(dirname "$0")" && pwd)"
raiz="$(cd "${aqui}/../.." && pwd)"
url='https://raw.githubusercontent.com/google/fonts/main/ofl/martianmono/MartianMono%5Bwdth%2Cwght%5D.ttf'
huella=c3467843ec1c2574b05fbcfd7147c7bfbcf63ddca8fc2bcb9d117f1bfb1b22e7

tmp="$(mktemp -d)"
trap 'rm -rf "${tmp}"' EXIT
curl -fsSL --retry 3 -o "${tmp}/MartianMono.ttf" "${url}"
echo "${huella}  ${tmp}/MartianMono.ttf" | sha256sum -c --quiet -

python3 "${aqui}/generar.py" "${tmp}/MartianMono.ttf" \
    "${raiz}/system_files/usr/share/plasma/wallpapers/org.andromeda.lluvia/contents/images" \
    "${raiz}/system_files/usr/share/wallpapers/AndromedaLluvia/contents"
