#!/usr/bin/env bash
# Paso 20 — identidad de Andromeda Linux.
#
#  - /usr/lib/os-release: nombre, ID, versión y nombre en el menú de arranque.
#  - /etc/system-release: nombre que usa GRUB.
#  - /usr/share/ublue-os/image-info.json (solo en bases de Universal Blue): los scripts
#    de Bazzite (ujust, configuración de hardware, mensaje de la terminal) leen aquí qué
#    imagen está instalada. Los nombres conservan "nvidia" para que Bazzite siga
#    detectando la variante NVIDIA.
#  - /usr/share/andromeda/image-info.json: datos propios para el comando `andromeda`.
#  - /etc/xdg/kcm-about-distrorc: «Acerca de este sistema» de KDE.
#  - Mensaje de bienvenida de la terminal: enlace al repositorio.
#
# ROOT permite probar el script sobre una copia del sistema (vacío = la imagen real).
set -xeuo pipefail

CTX="${CTX:-/ctx}"
ROOT="${ROOT:-}"

IMAGE_NAME="${IMAGE_NAME:-andromeda}"
IMAGE_VENDOR="${IMAGE_VENDOR:-andrefgv97}"
IMAGE_REGISTRY="${IMAGE_REGISTRY:-ghcr.io/${IMAGE_VENDOR}}"
IMAGE_VARIANTS="${IMAGE_VARIANTS:-andromeda andromeda-nvidia andromeda-arm}"
IMAGE_TAG="${IMAGE_TAG:-testing}"
IMAGE_VERSION="${IMAGE_VERSION:-}"
BASE_IMAGE="${BASE_IMAGE:-}"
BASE_IMAGE_NAME="${BASE_IMAGE_NAME:-}"
REPO_URL="${REPO_URL:-https://github.com/andrefgv97/andromeda-linux}"
GIT_SHA="${GIT_SHA:-}"

OS_RELEASE="${ROOT}/usr/lib/os-release"
SYSTEM_RELEASE="${ROOT}/etc/system-release"
UBLUE_INFO="${ROOT}/usr/share/ublue-os/image-info.json"
ANDROMEDA_INFO="${ROOT}/usr/share/andromeda/image-info.json"
ABOUT_RC="${ROOT}/etc/xdg/kcm-about-distrorc"
MOTD_TEMPLATE="${ROOT}/usr/share/ublue-os/motd/template.md"

PRETTY="Andromeda Linux"
case "${IMAGE_NAME}" in
*nvidia*) EDITION="Studio Edition (NVIDIA)" ;;
*arm*) EDITION="Studio Edition (ARM)" ;;
*) EDITION="Studio Edition" ;;
esac

# --- Datos de la base (Bazzite) ----------------------------------------------
# Lee un campo del os-release de la base sin cargar todo el archivo en este script.
base_field() {
    (
        set +u
        # shellcheck disable=SC1090
        source "${OS_RELEASE}"
        printf '%s' "${!1:-}"
    )
}

FEDORA_VERSION="$(base_field VERSION_ID)"
BASE_ID="$(base_field ID)"
# Nombre de la base para mostrar: "Bazzite" o, en Fedora, "Fedora Kinoite".
if [[ "${BASE_ID}" == "fedora" && -n "$(base_field VARIANT)" ]]; then
    BASE_NAME="Fedora $(base_field VARIANT)"
else
    BASE_NAME="$(base_field NAME)"
fi
# ID_LIKE: la base y aquello de lo que deriva ella, sin repetir (Bazzite → "bazzite fedora").
ID_LIKE_VALUE=""
for word in ${BASE_ID} $(base_field ID_LIKE); do
    if [[ "${word}" != "andromeda" && " ${ID_LIKE_VALUE} " != *" ${word} "* ]]; then
        ID_LIKE_VALUE="${ID_LIKE_VALUE:+${ID_LIKE_VALUE} }${word}"
    fi
done
ID_LIKE_VALUE="${ID_LIKE_VALUE:-fedora}"
# Imagen base a la que vuelve `andromeda base`. El Justfile la pasa; si falta (una
# construcción a mano), se deduce del os-release de la base.
if [[ -z "${BASE_IMAGE_NAME}" ]]; then
    case "${BASE_ID}" in
    bazzite) BASE_IMAGE_NAME="ghcr.io/ublue-os/$(base_field VARIANT_ID):stable" ;;
    fedora) BASE_IMAGE_NAME="quay.io/fedora/fedora-$(base_field VARIANT_ID):${FEDORA_VERSION}" ;;
    *) BASE_IMAGE_NAME="" ;;
    esac
fi
BASE_VERSION="$(base_field OSTREE_VERSION)"
if [[ -z "${BASE_VERSION}" ]]; then
    BASE_VERSION="${FEDORA_VERSION}"
fi
if [[ -z "${IMAGE_VERSION}" ]]; then
    IMAGE_VERSION="${FEDORA_VERSION}.$(date -u +%Y%m%d)"
fi
BASE_DIGEST=""
if [[ "${BASE_IMAGE}" == *@sha256:* ]]; then
    BASE_DIGEST="${BASE_IMAGE##*@}"
fi

if [[ -s "${CTX}/keys/cosign.pub" ]]; then
    SIGNED=true
    IMAGE_REF="ostree-image-signed:docker://${IMAGE_REGISTRY}/${IMAGE_NAME}"
else
    SIGNED=false
    IMAGE_REF="ostree-unverified-registry:${IMAGE_REGISTRY}/${IMAGE_NAME}"
fi

# --- os-release --------------------------------------------------------------
# Se conservan los campos de la base que no se tocan aquí (VERSION_ID, CPE_NAME,
# SUPPORT_END...). ID_LIKE dice de quién deriva Andromeda, así los programas que
# buscan "fedora" la siguen reconociendo.
declare -A FIELDS=(
    [NAME]="${PRETTY}"
    [PRETTY_NAME]="${PRETTY}"
    [ID]="andromeda"
    [ID_LIKE]="${ID_LIKE_VALUE}"
    [VERSION]="${IMAGE_VERSION} (Studio)"
    [VARIANT]="${EDITION}"
    [VARIANT_ID]="${IMAGE_NAME}"
    [LOGO]="andromeda-logo"
    [ANSI_COLOR]="0;38;2;139;92;246"
    [DEFAULT_HOSTNAME]="andromeda"
    [HOME_URL]="${REPO_URL}"
    [DOCUMENTATION_URL]="${REPO_URL}#readme"
    [SUPPORT_URL]="${REPO_URL}/issues"
    [BUG_REPORT_URL]="${REPO_URL}/issues"
    [IMAGE_ID]="${IMAGE_NAME}"
    [IMAGE_VERSION]="${IMAGE_VERSION}"
    [OSTREE_VERSION]="${IMAGE_VERSION}"
    [BUILD_ID]="${IMAGE_TAG}-${IMAGE_VERSION}${GIT_SHA:+-${GIT_SHA}}"
    [BOOTLOADER_NAME]="${PRETTY} ${IMAGE_VERSION}"
)
FIELD_ORDER=(
    NAME PRETTY_NAME ID ID_LIKE VERSION VARIANT VARIANT_ID LOGO ANSI_COLOR
    DEFAULT_HOSTNAME HOME_URL DOCUMENTATION_URL SUPPORT_URL BUG_REPORT_URL
    IMAGE_ID IMAGE_VERSION OSTREE_VERSION BUILD_ID BOOTLOADER_NAME
)

# Valor en formato de os-release: sin comillas si es una palabra simple (como hace
# Fedora: ID=fedora), si no entre comillas dobles con \ " $ ` escapados.
quote() {
    local v="$1"
    if [[ "${v}" =~ ^[A-Za-z0-9._-]+$ ]]; then
        printf '%s' "${v}"
        return
    fi
    v="${v//\\/\\\\}"
    v="${v//\"/\\\"}"
    v="${v//\$/\\\$}"
    v="${v//\`/\\\`}"
    printf '"%s"' "${v}"
}

{ set +x; } 2>/dev/null
tmp="$(mktemp)"
while IFS= read -r line || [[ -n "${line}" ]]; do
    key="${line%%=*}"
    if [[ "${line}" == *=* && -n "${FIELDS[${key}]+set}" ]]; then
        continue
    fi
    printf '%s\n' "${line}"
done <"${OS_RELEASE}" >"${tmp}"
for key in "${FIELD_ORDER[@]}"; do
    printf '%s=%s\n' "${key}" "$(quote "${FIELDS[${key}]}")"
done >>"${tmp}"
cat "${tmp}" >"${OS_RELEASE}"
rm -f "${tmp}"
set -x
cat "${OS_RELEASE}"

printf '%s release %s (Studio)\n' "${PRETTY}" "${FEDORA_VERSION}" >"${SYSTEM_RELEASE}"

# --- image-info.json de Universal Blue (no existe en Fedora Kinoite) ----------
if [[ -s "${UBLUE_INFO}" ]]; then
    tmp="$(mktemp)"
    jq \
        --arg name "${IMAGE_NAME}" \
        --arg vendor "${IMAGE_VENDOR}" \
        --arg ref "${IMAGE_REF}" \
        --arg tag "${IMAGE_TAG}" \
        --arg version "${IMAGE_VERSION}" \
        --arg pretty "${PRETTY} ${IMAGE_VERSION}" \
        --arg fedora "${FEDORA_VERSION}" \
        '. + {
            "image-name": $name,
            "image-vendor": $vendor,
            "image-ref": $ref,
            "image-tag": $tag,
            "image-branch": $tag,
            "version": $version,
            "version-pretty": $pretty
        } | .["fedora-version"] //= $fedora' \
        "${UBLUE_INFO}" >"${tmp}"
    cat "${tmp}" >"${UBLUE_INFO}"
    rm -f "${tmp}"
fi

# --- image-info.json de Andromeda ----------------------------------------------
mkdir -p "$(dirname "${ANDROMEDA_INFO}")"
jq -n \
    --arg name "${IMAGE_NAME}" \
    --arg pretty "${PRETTY}" \
    --arg edition "${EDITION}" \
    --arg version "${IMAGE_VERSION}" \
    --arg channel "${IMAGE_TAG}" \
    --arg registry "${IMAGE_REGISTRY}" \
    --arg image "${IMAGE_REGISTRY}/${IMAGE_NAME}" \
    --arg variants "${IMAGE_VARIANTS}" \
    --argjson signed "${SIGNED}" \
    --arg base_image "${BASE_IMAGE_NAME}" \
    --arg base_digest "${BASE_DIGEST}" \
    --arg base_name "${BASE_NAME}" \
    --arg base_version "${BASE_VERSION}" \
    --arg fedora "${FEDORA_VERSION}" \
    --arg arch "$(uname -m)" \
    --arg git_sha "${GIT_SHA}" \
    --arg built "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    --arg repo "${REPO_URL}" \
    '{
        "name": $name,
        "pretty-name": $pretty,
        "edition": $edition,
        "version": $version,
        "build-channel": $channel,
        "registry": $registry,
        "image": $image,
        "variants": ($variants | split(" ") | map(select(length > 0))),
        "signed": $signed,
        "base-image": $base_image,
        "base-digest": $base_digest,
        "base-name": $base_name,
        "base-version": $base_version,
        "fedora-version": $fedora,
        "arch": $arch,
        "git-sha": $git_sha,
        "built": $built,
        "repo-url": $repo
    }' >"${ANDROMEDA_INFO}"
chmod 0644 "${ANDROMEDA_INFO}"
cat "${ANDROMEDA_INFO}"

# --- «Acerca de este sistema» (KDE) --------------------------------------------
mkdir -p "$(dirname "${ABOUT_RC}")"
cat >"${ABOUT_RC}" <<EOF
[General]
LogoPath=/usr/share/pixmaps/andromeda-logo.png
Name=${PRETTY}
Website=${REPO_URL}
Variant=${EDITION}
EOF

# --- Mensaje de bienvenida de la terminal --------------------------------------
if [[ -f "${MOTD_TEMPLATE}" ]]; then
    sed -i "s|@REPO_URL@|${REPO_URL}|g" "${MOTD_TEMPLATE}"
fi
