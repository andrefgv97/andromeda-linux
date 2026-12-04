#!/usr/bin/env bash
# Paso 40 — comandos de ujust.
# Universal Blue importa /usr/share/ublue-os/just/60-custom.just para las imágenes
# derivadas; ahí viven los comandos `ujust andromeda-*`. Si algún día la base deja de
# importarlo, este paso añade la línea. En una base sin ujust (Fedora Kinoite, la de
# ARM) se quitan esos archivos y el mensaje de la terminal: el comando `andromeda`
# hace lo mismo.
set -xeuo pipefail

ROOT="${ROOT:-}"
JUSTFILE="${ROOT}/usr/share/ublue-os/justfile"
CUSTOM="/usr/share/ublue-os/just/60-custom.just"
MOTD="/usr/share/ublue-os/motd/template.md"

if [[ ! -f "${JUSTFILE}" ]]; then
    echo "Esta base no trae ujust: se quitan los archivos de ujust y del mensaje de la terminal."
    rm -f "${ROOT}${CUSTOM}" "${ROOT}${MOTD}"
    for dir in /usr/share/ublue-os/just /usr/share/ublue-os/motd /usr/share/ublue-os; do
        if [[ -d "${ROOT}${dir}" ]]; then
            rmdir --ignore-fail-on-non-empty "${ROOT}${dir}"
        fi
    done
    exit 0
fi

if [[ ! -f "${ROOT}${CUSTOM}" ]]; then
    echo "ERROR: falta ${CUSTOM}" >&2
    exit 1
fi

if ! grep -qF "${CUSTOM}" "${JUSTFILE}"; then
    printf 'import? "%s"\n' "${CUSTOM}" >>"${JUSTFILE}"
fi
