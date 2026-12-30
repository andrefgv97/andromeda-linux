#!/usr/bin/env bash
# Ensayo fuera de la imagen. No toca /etc, el registro ni un servicio de firma.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
export CTX="$tmp/contexto" ROOT="$tmp/sistema" IMAGE_REGISTRY=ghcr.io/andrefgv97
export IMAGE_VARIANTS="andromeda andromeda-nvidia andromeda-arm"
mkdir -p "$CTX/keys" "$ROOT"/{etc,usr/share}/containers
cp build_files/lib.sh "$CTX/"
base="$ROOT/usr/share/containers/policy.json"
etc="$ROOT/etc/containers/policy.json"
politica() {
    bash build_files/30-signing.sh >"$tmp/salida" 2>&1 || { cat "$tmp/salida"; return 1; }
}
printf '%s\n' '{"default":[{"type":"insecureAcceptAnything"}],"transports":{"docker":{"local.invalid":[{"type":"reject"}]}}}' > "$base"
politica
jq -e '.default == [{"type":"reject"}] and .transports.docker["local.invalid"][0].type == "reject"
    and .transports.docker[""][0].type == "insecureAcceptAnything"' "$base" >/dev/null
for v in $IMAGE_VARIANTS; do
    jq -e --arg repo "$IMAGE_REGISTRY/$v" '.transports.docker[$repo] ==
      [{"type":"sigstoreSigned","keyPath":"/run/andromeda-firma/cosign.pub","signedIdentity":{"type":"matchRepository"}}]' "$base" >/dev/null
    grep -qF "$IMAGE_REGISTRY/$v:" "$ROOT/etc/containers/registries.d/andromeda.yaml"
done
cp "$base" "$tmp/original"
politica
cmp "$tmp/original" "$base"
printf '%s\n' '{"default":[{"type":"reject"}]}' >"$etc"
politica
jq -e '.transports.docker[""] == null and .default == [{"type":"reject"}]' "$etc" >/dev/null
cmp "$tmp/original" "$base"
printf '%s\n' '-----BEGIN PRIVATE KEY-----' > "$CTX/keys/cosign.pub"
if politica >/dev/null; then exit 1; fi
export IMAGE="$IMAGE_REGISTRY/andromeda" DIGEST
DIGEST="sha256:$(printf '%064d' 1)"
export GITHUB_WORKFLOW_REF="andrefgv97/andromeda-linux/.github/workflows/build.yml@refs/heads/main"
export GITHUB_EVENT_NAME=pull_request
if keys/firmar.sh; then exit 1; fi
if GITHUB_EVENT_NAME=push GITHUB_WORKFLOW_REF="desconocido" keys/firmar.sh; then exit 1; fi
if GITHUB_EVENT_NAME=push IMAGE="ghcr.io/otro/andromeda" keys/firmar.sh; then exit 1; fi
echo "Política de las tres variantes y límites de publicación verificados."
