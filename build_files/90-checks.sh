#!/usr/bin/env bash
# Paso 90 — revisiones finales. Si algo no cuadra, la compilación falla aquí y la
# imagen nunca llega al canal testing.
set -xeuo pipefail

CTX="${CTX:-/ctx}"
ROOT="${ROOT:-}"

# os-release se puede leer y dice Andromeda.
(
    set +u
    # shellcheck disable=SC1091
    source "${ROOT}/usr/lib/os-release"
    [[ "${ID}" == "andromeda" && "${NAME}" == "Andromeda Linux" && -n "${VERSION_ID}" ]]
)

# Los JSON que leen Bazzite (si la base es de Universal Blue) y el comando andromeda
# son válidos.
if [[ -f "${ROOT}/usr/share/ublue-os/image-info.json" ]]; then
    jq -e '."image-name" and ."image-ref"' "${ROOT}/usr/share/ublue-os/image-info.json" >/dev/null
fi
jq -e '.name and .version and .image' "${ROOT}/usr/share/andromeda/image-info.json" >/dev/null
jq empty "${ROOT}/etc/containers/policy.json"

# Si hay llave pública, la regla de firma quedó escrita.
if [[ -s "${CTX}/keys/cosign.pub" ]]; then
    [[ -s "${ROOT}/etc/pki/containers/andromeda.pub" ]]
    jq -e '[.transports.docker | to_entries[] | select(.value[0].keyPath == "/etc/pki/containers/andromeda.pub")] | length > 0' \
        "${ROOT}/etc/containers/policy.json" >/dev/null
fi

# El comando andromeda existe y su sintaxis es válida.
[[ -x "${ROOT}/usr/bin/andromeda" ]]
bash -n "${ROOT}/usr/bin/andromeda"

# Archivos de identidad visual.
[[ -s "${ROOT}/usr/share/pixmaps/andromeda-logo.png" ]]
[[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-logo.svg" ]]
[[ -s "${ROOT}/etc/xdg/kcm-about-distrorc" ]]

# ujust sigue pudiendo leer todos sus comandos (incluidos los de Andromeda).
if [[ -z "${ROOT}" && -f /usr/share/ublue-os/justfile ]] && command -v just >/dev/null; then
    recipes="$(just --justfile /usr/share/ublue-os/justfile --summary)"
    [[ " ${recipes} " == *" andromeda-info "* ]]
fi
