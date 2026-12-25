#!/bin/bash
# Las fotos del caracol y de la cajita, con Blender.
#
#   fotos.sh CUÁL DESTINO        CUÁL: caracol, chicos o cajita-DE-HASTA (cajita-0-7: los cuadros 0 a 7 de la tapa)
#
# PY es el Python que tiene bpy, numpy y opencv; MUESTRAS, la calidad. Después: hojas.py DESTINO.
#
# SPDX-FileCopyrightText: 2026 Andromeda Linux
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
cual="$1" destino="$2"
PY="${PY:-python3.13}"
export MUESTRAS="${MUESTRAS:-256}"
modelo() { "$PY" "$aqui/modelos/$1.py" "${@:2}" 2>&1 | grep --line-buffered -v "render  \|^Fra:" || true; }

case "$cual" in
caracol) modelo caracol "$destino" 2 ;;
chicos)
    modelo caracol "$destino/chico" 1 chico
    modelo cajita "$destino/chico" 1 0 14 chico
    ;;
cajita-*)
    IFS=- read -r _ de hasta <<<"$cual"
    # shellcheck disable=SC2046
    modelo cajita "$destino" 2 $(seq "$de" "$hasta")
    ;;
*) echo "no sé qué es «$cual»" >&2; exit 2 ;;
esac
