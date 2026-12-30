#!/usr/bin/env bash
# Solo se llama desde build.yml en main. La clave de bootc vive durante esta
# operación. Su pública forma parte de las anotaciones que firma Actions.
set -euo pipefail
umask 077
[[ "${GITHUB_WORKFLOW_REF:-}" == "andrefgv97/andromeda-linux/.github/workflows/build.yml@refs/heads/main" ]]
[[ "${GITHUB_EVENT_NAME:-}" =~ ^(push|schedule|workflow_dispatch)$ ]]
[[ "${IMAGE}" =~ ^ghcr\.io/andrefgv97/andromeda(-arm|-nvidia)?$ ]]
[[ "${DIGEST}" =~ ^sha256:[a-f0-9]{64}$ ]]
ref="${IMAGE}@${DIGEST}"
# Reintentar con el mismo digest no debe producir dos claves autorizadas.
if system_files/usr/libexec/andromeda-firma verificar "${ref}" 2>/dev/null; then
    echo "Las dos firmas ya coinciden con este digest"
    exit 0
fi
trabajo="$(mktemp -d)"
trap 'rm -rf -- "${trabajo}"' EXIT
export COSIGN_PASSWORD=""
cosign generate-key-pair --output-key-prefix "${trabajo}/bootc"
cosign sign -y --new-bundle-format=false --use-signing-config=false --tlog-upload=false \
    --registry-referrers-mode=legacy --key "${trabajo}/bootc.key" "${ref}"
rm -f "${trabajo}/bootc.key"
cosign sign -y --new-bundle-format=true \
    -a "andromeda.repo=${IMAGE}" -a "andromeda.pub=$(base64 -w0 <"${trabajo}/bootc.pub")" "${ref}"
