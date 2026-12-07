#!/usr/bin/env bash
# Paso 90 — revisiones finales. Si algo no cuadra, la compilación falla aquí y la
# imagen nunca llega al canal testing.
set -xeuo pipefail

CTX="${CTX:-/ctx}"
ROOT="${ROOT:-}"
# shellcheck source=build_files/lib.sh
source "${CTX}/lib.sh"

# os-release se puede leer y dice Andromeda.
(
    set +u
    # shellcheck disable=SC1091
    source "${ROOT}/usr/lib/os-release"
    # shellcheck disable=SC2153  # NAME viene de os-release
    [[ "${ID}" == "andromeda" && "${NAME}" == "Andromeda Linux" && -n "${VERSION_ID}" ]]
)

# Los JSON que leen Bazzite (si la base es de Universal Blue) y el comando andromeda
# son válidos.
if [[ -f "${ROOT}/usr/share/ublue-os/image-info.json" ]]; then
    jq -e '."image-name" and ."image-ref"' "${ROOT}/usr/share/ublue-os/image-info.json" >/dev/null
fi
jq -e '.name and .version and .image' "${ROOT}/usr/share/andromeda/image-info.json" >/dev/null

# La política de firmas en vigor (en /etc o en /usr/share, según la base) es válida.
policy="$(find_policy)"
if [[ -n "${policy}" ]]; then
    jq empty "${policy}"
fi

# Si hay llave pública, la regla de firma quedó escrita en esa política.
if [[ -s "${CTX}/keys/cosign.pub" ]]; then
    [[ -s "${ROOT}/etc/pki/containers/andromeda.pub" ]]
    [[ -n "${policy}" ]]
    jq -e '[.transports.docker | to_entries[] | select(.value[0].keyPath == "/etc/pki/containers/andromeda.pub")] | length > 0' \
        "${policy}" >/dev/null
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

# Modo Phantom: sus piezas están, su sintaxis es válida y nada queda encendido.
for script in /usr/bin/andromeda-phantom /usr/bin/andromeda-phantom-browser \
    /usr/libexec/andromeda-phantom-root /usr/libexec/andromeda-phantom-net; do
    [[ -x "${ROOT}${script}" ]]
    bash -n "${ROOT}${script}"
done
[[ -s "${ROOT}/usr/share/andromeda/phantom/phantom.nft" ]]
[[ -s "${ROOT}/usr/share/andromeda/phantom/tor-browser-developers.asc" ]]
[[ -s "${ROOT}/etc/tor/andromeda-phantom.torrc" ]]
# Con NoNewPrivileges, SELinux no deja a Tor entrar en su dominio y no arranca.
if grep -Eq '^\s*NoNewPrivileges\s*=\s*(yes|true|on|1)' "${ROOT}/usr/lib/systemd/system/andromeda-phantom-tor.service"; then
    echo "andromeda-phantom-tor.service no puede usar NoNewPrivileges (SELinux)" >&2
    exit 1
fi
[[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-phantom.svg" ]]
[[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-phantom-browser.svg" ]]
for unit in tor.service andromeda-phantom.service andromeda-phantom-tor.service; do
    state="$(systemctl --root="${ROOT:-/}" is-enabled "${unit}" 2>/dev/null || true)"
    if [[ "${state}" =~ ^(enabled|enabled-runtime|linked)$ ]]; then
        echo "${unit} quedó encendido y debe venir apagado" >&2
        exit 1
    fi
done
if [[ -z "${ROOT}" ]]; then
    command -v tor >/dev/null
    command -v nft >/dev/null
    command -v gpg >/dev/null
    # La llave del Navegador Phantom es la del Proyecto Tor (misma huella que usa el guion).
    # (gpg necesita una carpeta propia; durante la compilación no existe la de root)
    huella="$(gpg --homedir "$(mktemp -d)" --batch --show-keys --with-colons \
        /usr/share/andromeda/phantom/tor-browser-developers.asc |
        awk -F: '$1 == "fpr" {print $10; exit}')"
    [[ "${huella}" == "EF6E286DDA85EA2A4BA7DE684E2C6E8793298290" ]]
    grep -q "KEY_FINGERPRINT=\"${huella}\"" /usr/bin/andromeda-phantom-browser
    # Informativo: versión de Tor y si acepta la configuración del Modo Phantom.
    tor --version | head -n 1
    datos_de_prueba="$(mktemp -d)"
    chown toranon:toranon "${datos_de_prueba}" 2>/dev/null || true
    tor --verify-config -f /etc/tor/andromeda-phantom.torrc --DataDirectory "${datos_de_prueba}" || true
    getent passwd toranon || grep -rs toranon /usr/lib/sysusers.d/
fi
