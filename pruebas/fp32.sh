#!/usr/bin/env bash
# Compila y comprueba el microbenchmark sin una 780M. Con --mesa también
# comprueba el envío Vulkan de prueba en lavapipe. Nunca mide rendimiento.
# SPDX-FileCopyrightText: 2026 Andromeda Linux
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail

cd "$(dirname "$0")/../build_files/cubo"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
if [[ $# -gt 1 || ( $# -eq 1 && $1 != --mesa ) ]]; then
    echo "Uso: pruebas/fp32.sh [--mesa]" >&2
    exit 2
fi

compilador="$(command -v glslangValidator || command -v glslang)"
"$compilador" -V -S comp fp32.comp -o "$tmp/fp32.spv"
spirv-val "$tmp/fp32.spv"
spirv-dis "$tmp/fp32.spv" -o "$tmp/fp32.asm"
# Ocho repeticiones de cuatro FMA vectoriales de cuatro componentes.
[[ $(grep -c 'OpExtInst %v4float .* Fma ' "$tmp/fp32.asm") -eq 32 ]]
opciones=(-std=c11 -O2 -Wall -Wextra -Werror "-DFP32_SPV=\"$tmp/fp32.spv\"")
gcc "${opciones[@]}" fp32.c -o "$tmp/fp32" -lvulkan -lm
"$tmp/fp32" --autoprueba
if "$tmp/fp32" 2>/dev/null; then exit 1; fi
[[ ${1:-} == --mesa ]] || exit 0

# No usar el controlador del usuario, aunque haya una GPU en el anfitrión.
icd="${LVP_ICD:-}"
if [[ -z "$icd" ]]; then
    for candidato in /usr/share/vulkan/icd.d/lvp_icd*.json; do
        if [[ -s "$candidato" ]]; then icd="$candidato"; break; fi
    done
fi
if [[ ! -s "$icd" || "$icd" != */lvp_icd*.json ]]; then echo "Falta lavapipe (LVP_ICD)" >&2; exit 1; fi
unset ANDROMEDA_PCI
export VK_DRIVER_FILES="$icd" VK_ICD_FILENAMES="$icd"
if "$tmp/fp32" --json > "$tmp/rechazo"; then exit 1; fi
grep -q '"error":"sin_780m"' "$tmp/rechazo"
gcc "${opciones[@]}" -DFP32_VALIDAR_MESA fp32.c -o "$tmp/validar" -lvulkan -lm
"$tmp/validar" --json
if ANDROMEDA_PCI=0000:c3:00.0 "$tmp/validar" --json > "$tmp/pci"; then exit 1; fi
grep -q '"error":"pci_sin_verificar"' "$tmp/pci"
# Un shader válido que hace un cálculo distinto debe fallar la verificación.
sed 's/vec4(p.suma)/vec4(2.0 * p.suma)/' fp32.comp > "$tmp/distinto.comp"
"$compilador" -V -S comp "$tmp/distinto.comp" -o "$tmp/fp32.spv"
if "$tmp/validar" --json > "$tmp/distinto"; then exit 1; fi
grep -q '"error":"calculo_incorrecto"' "$tmp/distinto"
