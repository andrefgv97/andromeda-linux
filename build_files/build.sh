#!/usr/bin/env bash
# Andromeda Linux — punto de entrada de la construcción (lo llama el Containerfile).
# Ejecuta en orden los pasos numerados de build_files/: 10-*.sh, 20-*.sh, ...
# Para añadir un paso, crea un archivo NN-nombre.sh; no hace falta tocar este.
set -euo pipefail

export CTX="${CTX:-/ctx}"

shopt -s nullglob
steps=("${CTX}"/[0-9][0-9]-*.sh)
if ((${#steps[@]} == 0)); then
    echo "No hay pasos de construcción en ${CTX}" >&2
    exit 1
fi

for step in "${steps[@]}"; do
    echo "::group::${step##*/}"
    bash "${step}"
    echo "::endgroup::"
done
