#!/bin/bash
# Las imágenes que los fondos vivos traen ya hechas: los modelos de Blender y lo que dibujan los programas de aquí.
#
#   fotos.sh CUÁL DESTINO        CUÁL: agujero, burbujas, agua, tocadiscos, hojas, mecanismo, cinta, partitura, teatro,
#                                azogue, planetario-dia o planetario-noche
#
# PY es el Python que tiene bpy, numpy, cairocffi, pillow y opencv; ANCHO y MUESTRAS, el tamaño y la calidad.
#
# SPDX-FileCopyrightText: 2026 Andromeda Linux
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
cual="$1" destino="$2"
PY="${PY:-python3.13}" ANCHO="${ANCHO:-2560}"
export MUESTRAS="${MUESTRAS:-48}"
crudo="$(mktemp -d)"
mkdir -p "$destino"

modelo() { "$PY" "$aqui/modelos/$1.py" "${@:2}" 2>&1 | grep --line-buffered -v "render  \|^Fra:" || true; }
dibuja() { "$PY" "$aqui/$1.py" "${@:2}"; }

case "$cual" in
agujero) dibuja agujero "$destino" ;;
burbujas) dibuja invernadero "$destino" ;;
teatro) dibuja teatro "$destino" ;;
agua)
    dibuja agua "$destino" "$ANCHO"
    modelo nadador "$crudo" 256
    dibuja agua "$destino" sudo "$crudo"
    ;;
azogue)
    dibuja mesa_alquimista "$destino"
    modelo laboratorio "$destino"
    ;;
planetario-dia | planetario-noche)
    modelo planetario "$destino" "${cual#planetario-}" "$ANCHO"
    ;;
tocadiscos)
    dibuja vinilo "$crudo"
    modelo tocadiscos "$crudo" figurin 256
    modelo tocadiscos "$crudo" fotos "$ANCHO"
    dibuja vinilo "$crudo" "$destino"
    ;;
partitura)
    dibuja partitura "$crudo"
    modelo escritorio "$crudo" fotos "$ANCHO"
    modelo escritorio "$crudo" pluma "$ANCHO"
    dibuja partitura "$crudo" "$destino"
    ;;
cinta)
    dibuja cinta "$crudo"
    modelo grabadora "$crudo" "$ANCHO"
    dibuja cinta "$crudo" "$destino"
    ;;
mecanismo)
    dibuja mecanismo "$crudo"
    modelo calibre "$crudo" "$ANCHO"
    dibuja mecanismo "$crudo" "$destino"
    ;;
hojas)
    modelo sombra "$crudo" 224
    dibuja hojas "$destino" "$crudo"
    ;;
*)
    echo "No conozco «$cual»" >&2
    exit 1
    ;;
esac
