#!/usr/bin/env bash
# Paso 30 — verificación de firmas.
#
# Si keys/cosign.pub existe, el sistema instalado solo acepta actualizaciones de
# Andromeda firmadas con la llave privada que corresponde (el secreto SIGNING_SECRET
# de GitHub). Las demás imágenes siguen las reglas que ya trae la base.
# Sin keys/cosign.pub este paso no hace nada y la imagen no exige firma.
#
# ROOT permite probar el script sobre una copia del sistema (vacío = la imagen real).
set -xeuo pipefail

CTX="${CTX:-/ctx}"
ROOT="${ROOT:-}"
# shellcheck source=build_files/lib.sh
source "${CTX}/lib.sh"
IMAGE_VENDOR="${IMAGE_VENDOR:-andrefgv97}"
IMAGE_REGISTRY="${IMAGE_REGISTRY:-ghcr.io/${IMAGE_VENDOR}}"
IMAGE_VARIANTS="${IMAGE_VARIANTS:-andromeda andromeda-nvidia andromeda-arm}"

KEY_SRC="${CTX}/keys/cosign.pub"
# Ruta de la llave dentro del sistema instalado (la que se escribe en policy.json).
KEY_PATH="/etc/pki/containers/andromeda.pub"
REGISTRIES_D="${ROOT}/etc/containers/registries.d"

if [[ ! -s "${KEY_SRC}" ]]; then
    echo "Sin keys/cosign.pub: esta imagen todavía no exige firma."
    exit 0
fi

if grep -q 'PRIVATE KEY' "${KEY_SRC}"; then
    echo "ERROR: keys/cosign.pub contiene una llave PRIVADA. Bórrala del repositorio y genera otra." >&2
    exit 1
fi
if ! grep -q 'BEGIN PUBLIC KEY' "${KEY_SRC}"; then
    echo "ERROR: keys/cosign.pub no parece una llave pública de cosign." >&2
    exit 1
fi

# Se edita la política que está en vigor, sin crear otra que la tape.
POLICY="$(find_policy)"
if [[ -z "${POLICY}" ]]; then
    echo "ERROR: la base no trae policy.json en /etc/containers ni en /usr/share/containers." >&2
    exit 1
fi

install -Dm0644 "${KEY_SRC}" "${ROOT}${KEY_PATH}"

# Dónde buscar las firmas: cosign las guarda junto a la imagen en GHCR.
mkdir -p "${REGISTRIES_D}"
{
    echo "docker:"
    for variant in ${IMAGE_VARIANTS}; do
        printf '  %s/%s:\n    use-sigstore-attachments: true\n' "${IMAGE_REGISTRY}" "${variant}"
    done
} >"${REGISTRIES_D}/andromeda.yaml"
cat "${REGISTRIES_D}/andromeda.yaml"

# Regla: cada repositorio de Andromeda exige la firma de nuestra llave.
repos="$(for variant in ${IMAGE_VARIANTS}; do printf '%s/%s\n' "${IMAGE_REGISTRY}" "${variant}"; done | jq -R . | jq -s .)"
tmp="$(mktemp)"
jq --argjson repos "${repos}" --arg key "${KEY_PATH}" '
    reduce $repos[] as $repo (.;
        .transports.docker[$repo] = [{
            "type": "sigstoreSigned",
            "keyPath": $key,
            "signedIdentity": {"type": "matchRepository"}
        }])
' "${POLICY}" >"${tmp}"
cat "${tmp}" >"${POLICY}"
rm -f "${tmp}"
jq '.transports.docker | keys' "${POLICY}"
