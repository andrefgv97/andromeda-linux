#!/usr/bin/env bash
# Andromeda Linux — punto de entrada de la construcción (lo llama el Containerfile).
# Ejecuta en orden los pasos numerados de build_files/: 10-*.sh, 20-*.sh, ...
# Para añadir un paso, crea un archivo NN-nombre.sh; no hace falta tocar este.
set -euo pipefail

export CTX="${CTX:-/ctx}"

# Construir dos veces lo mismo tiene que dar lo mismo, o quien actualiza vuelve a bajar lo que
# ya tenía (ver partir.py). La base de datos de paquetes apunta a qué hora se instaló cada uno:
# en vez de la hora de hoy, la del paquete más nuevo de la base. Y que Python no deje sus
# precompilados por ahí al correr.
export PYTHONDONTWRITEBYTECODE=1
if [[ -z "${ROOT:-}" ]] && command -v rpm >/dev/null; then
    SOURCE_DATE_EPOCH="$(rpm -qa --qf '%{INSTALLTIME}\n' | sort -n | tail -n 1)"
    export SOURCE_DATE_EPOCH
fi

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
