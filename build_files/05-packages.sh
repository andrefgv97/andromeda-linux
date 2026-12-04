#!/usr/bin/env bash
# Paso 05 — paquetes que necesitan los pasos siguientes y el comando `andromeda`.
# Bazzite ya trae jq; Fedora Kinoite (la base de la variante ARM) no.
set -xeuo pipefail

ROOT="${ROOT:-}"

# Con ROOT (pruebas fuera de la imagen) no se instala nada.
if [[ -z "${ROOT}" ]] && ! command -v jq >/dev/null; then
    dnf5 install -y jq
fi
