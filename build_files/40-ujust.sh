#!/usr/bin/env bash
# Paso 40 — comandos de ujust.
# Universal Blue importa /usr/share/ublue-os/just/60-custom.just para las imágenes
# derivadas; ahí viven los comandos `ujust andromeda-*`. Si algún día la base deja de
# importarlo, este paso añade la línea.
set -xeuo pipefail

ROOT="${ROOT:-}"
JUSTFILE="${ROOT}/usr/share/ublue-os/justfile"
CUSTOM="/usr/share/ublue-os/just/60-custom.just"

if [[ ! -f "${ROOT}${CUSTOM}" ]]; then
    echo "ERROR: falta ${CUSTOM}" >&2
    exit 1
fi

if ! grep -qF "${CUSTOM}" "${JUSTFILE}"; then
    printf 'import? "%s"\n' "${CUSTOM}" >>"${JUSTFILE}"
fi
