#!/usr/bin/env bash
# Paso 30 — verificación de firmas.
#
# Cada imagen publicada se firma con la identidad del flujo de main y con una
# clave efímera. El verificador solo instala la pública en /run tras comprobar
# el mensaje firmado. La VM aislada usa en su lugar una clave fija de prueba.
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
KEY_PATH="/run/andromeda-firma/cosign.pub"
REGISTRIES_D="${ROOT}/etc/containers/registries.d"

if [[ -s "${KEY_SRC}" ]]; then
    # Solo el ensayo de arranque, sobre una raíz temporal sin red.
    [[ -n "${ROOT}" ]] || { echo "No se aceptan llaves estáticas en la imagen oficial" >&2; exit 1; }
    ! grep -q 'PRIVATE KEY' "${KEY_SRC}" || exit 1
    grep -q 'BEGIN PUBLIC KEY' "${KEY_SRC}"
    KEY_PATH="/etc/pki/containers/andromeda.pub"
    install -Dm0644 "${KEY_SRC}" "${ROOT}${KEY_PATH}"
elif [[ -z "${ROOT}" ]]; then
    case "$(uname -m)" in
        x86_64) arq=amd64; suma=912502def4baf810eaf36b210a4f51e1da214f9f6d664e2a9a2154cfc67ee0d6 ;;
        aarch64) arq=arm64; suma=516893301e9ec0f2594edfcf8f943ec3b3ba96f3aad2b507eff2b71e644e5fca ;;
        *) exit 1 ;;
    esac
    archivo="$(mktemp)"
    trap 'rm -f "${archivo}"' EXIT
    curl -fsSL --retry 4 --retry-all-errors -o "${archivo}" \
        "https://github.com/sigstore/cosign/releases/download/v3.1.5/cosign-linux-${arq}"
    echo "${suma}  ${archivo}" | sha256sum --check --quiet
    install -Dm0755 "${archivo}" /usr/libexec/andromeda-cosign
    install -Dm0644 "${CTX}/keys/LICENSE-cosign" /usr/share/licenses/andromeda-cosign/LICENSE
fi

# Se edita la política que está en vigor, sin crear otra que la tape.
POLICY="$(find_policy)"
if [[ -z "${POLICY}" ]]; then
    echo "ERROR: la base no trae policy.json en /etc/containers ni en /usr/share/containers." >&2
    exit 1
fi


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
    # bootc rechaza una política global permisiva. Conserva la política
    # heredada para los transportes conocidos y cualquier excepción de la base.
    if .default == [{"type":"insecureAcceptAnything"}] then
        .default as $heredada |
        reduce ["docker","containers-storage","oci","oci-archive","docker-archive",
                "docker-daemon","dir","tarball","ostree","sif"][] as $tipo (.;
            .transports[$tipo][""] //= $heredada) |
        .default = [{"type":"reject"}]
    else . end |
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
