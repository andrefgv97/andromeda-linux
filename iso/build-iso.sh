#!/usr/bin/env bash
# Andromeda Linux — genera la ISO de instalación directa de una variante.
#
#   iso/build-iso.sh [variante] [canal]
#   iso/build-iso.sh andromeda testing
#
# Qué hace:
#   1. Copia la imagen publicada (ghcr.io/<dueño>/<variante>:<canal>) tal cual sale
#      del registro. Así el sistema instalado es idéntico al publicado y su primera
#      actualización solo descarga lo que haya cambiado.
#   2. Descarga el instalador oficial de Fedora (netinst) y comprueba su firma.
#   3. Une las dos cosas con mkksiso, la herramienta de Fedora para esto.
#
# Necesita podman, skopeo, jq y unos 25 GB libres. Hay que correrlo en una máquina
# con la misma arquitectura que la variante (andromeda-arm, en una máquina ARM).
#
# Variables opcionales:
#   ISO_OUTPUT_DIR  carpeta donde queda la ISO                 (./output)
#   ISO_WORK_DIR    carpeta de trabajo, se borra al terminar   (<salida>/iso-trabajo)
#   ISO_IMAGE       imagen a incluir en lugar de la publicada
#   ISO_TARGET      imagen que seguirá el sistema instalado    (la misma etiqueta)
#   ISO_FEDORA      versión de Fedora del instalador           (la de la imagen)
#   ISO_KEEP_WORK   1 para conservar la carpeta de trabajo
set -euo pipefail
shopt -u patsub_replacement 2>/dev/null || true

raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=/dev/null
source "${raiz}/andromeda.env"

variante="${1:-${IMAGE_NAME:-andromeda}}"
canal="${2:-${DEFAULT_TAG:-testing}}"
registro="ghcr.io/${REPO_ORGANIZATION,,}"

if [[ " ${IMAGE_VARIANTS} " != *" ${variante} "* && -z "${ISO_IMAGE:-}" ]]; then
    echo "Variante desconocida: ${variante} (hay: ${IMAGE_VARIANTS})" >&2
    exit 1
fi

origen="${ISO_IMAGE:-${registro}/${variante}:${canal}}"
destino="${ISO_TARGET:-${origen}}"
salida="${ISO_OUTPUT_DIR:-${raiz}/output}"
trabajo="${ISO_WORK_DIR:-${salida}/iso-trabajo}"

aviso() { printf '\n── %s\n' "$*"; }
falla() {
    echo "ERROR: $*" >&2
    exit 1
}

for herramienta in podman skopeo jq sha256sum; do
    command -v "${herramienta}" >/dev/null || falla "falta ${herramienta}"
done

# ── 1. Qué imagen es ─────────────────────────────────────────────────────────
aviso "Imagen: ${origen}"
if ! datos="$(skopeo inspect --retry-times 3 "docker://${origen}")"; then
    falla "no pude leer ${origen}. Si el canal es nuevo, primero hay que publicarlo; si el paquete es privado, inicia sesión con: skopeo login ghcr.io"
fi
digest="$(jq -r '.Digest' <<<"${datos}")"
version="$(jq -r '.Labels["org.opencontainers.image.version"] // ""' <<<"${datos}")"
arq_imagen="$(jq -r '.Architecture' <<<"${datos}")"
peso="$(jq -r '[.LayersData[]?.Size] | add // 0' <<<"${datos}")"

case "${arq_imagen}" in
    amd64) arq=x86_64 ;;
    arm64) arq=aarch64 ;;
    *) falla "arquitectura no prevista: ${arq_imagen}" ;;
esac

# Si la etiqueta apunta a un índice con varias arquitecturas, se toma la de esta máquina.
crudo="$(skopeo inspect --retry-times 3 --raw "docker://${origen}")"
if jq -e '.manifests' <<<"${crudo}" >/dev/null 2>&1; then
    digest="$(jq -r --arg arq "${arq_imagen}" \
        '[.manifests[] | select(.platform.os == "linux" and .platform.architecture == $arq)][0].digest // empty' <<<"${crudo}")"
    [[ -n "${digest}" ]] || falla "la imagen no trae una versión para ${arq_imagen}"
fi
[[ "$(uname -m)" == "${arq}" ]] ||
    falla "esta máquina es $(uname -m) y la imagen es ${arq}: la ISO se arma en una máquina de la misma arquitectura"

# "45.20261207" → 45
fedora="${ISO_FEDORA:-$(sed -E 's/^[a-z]+-//; s/\..*$//' <<<"${version}")}"
[[ "${fedora}" =~ ^[0-9]+$ ]] ||
    falla "no pude leer la versión de Fedora de la imagen (etiqueta de versión: '${version}'); indícala con ISO_FEDORA=45"
[[ -n "${version}" ]] || version="${fedora}"

repo="${origen%:*}"
nombre_iso="${variante}-${canal}-${version}-${arq}.iso"
etiqueta_volumen="Andromeda-${fedora}-${arq}"

echo "   digest:   ${digest}"
echo "   versión:  ${version} (Fedora ${fedora}, ${arq})"
echo "   tamaño:   $((peso / 1024 / 1024)) MB comprimida"
echo "   seguirá:  ${destino}"

# ── 2. Firma de la imagen, si el proyecto ya firma ───────────────────────────
if [[ -s "${raiz}/keys/cosign.pub" && -z "${ISO_IMAGE:-}" ]]; then
    aviso "Firma de la imagen"
    command -v cosign >/dev/null || falla "hay keys/cosign.pub pero falta cosign para comprobar la firma"
    cosign verify --key "${raiz}/keys/cosign.pub" "${repo}@${digest}" >/dev/null
    echo "   firma válida"
fi

# ── 3. Espacio y carpeta de trabajo ──────────────────────────────────────────
mkdir -p "${salida}" "${trabajo}"
rm -rf "${trabajo:?}/container" "${trabajo:?}/ks.cfg" "${trabajo:?}/${nombre_iso}"
libre="$(df --output=avail -B1 "${trabajo}" | tail -n 1)"
necesario=$((peso * 2 + 4 * 1024 * 1024 * 1024))
if ((libre < necesario)); then
    falla "hacen falta unos $((necesario / 1024 / 1024 / 1024)) GB libres en ${trabajo} y hay $((libre / 1024 / 1024 / 1024))"
fi

# ── 4. Copia de la imagen, tal cual está en el registro ──────────────────────
aviso "Copiando la imagen (sin descomprimirla)"
if ! skopeo copy --retry-times 3 --preserve-digests "docker://${repo}@${digest}" "oci:${trabajo}/container"; then
    echo "   No se pudo conservar el formato original; se copia convirtiéndolo." >&2
    rm -rf "${trabajo:?}/container"
    skopeo copy --retry-times 3 "docker://${repo}@${digest}" "oci:${trabajo}/container"
fi
digest_copia="$(skopeo inspect "oci:${trabajo}/container" | jq -r '.Digest')"
if [[ "${digest_copia}" == "${digest}" ]]; then
    echo "   la copia tiene el mismo digest que la publicada"
else
    echo "   AVISO: el digest de la copia (${digest_copia}) no coincide con el publicado;"
    echo "   el sistema instalado bajará la imagen completa en su primera actualización."
fi

# ── 5. Kickstart ─────────────────────────────────────────────────────────────
ks="$(<"${raiz}/iso/andromeda.ks.in")"
ks="${ks//@VARIANTE@/${variante}}"
ks="${ks//@CANAL@/${canal}}"
ks="${ks//@VERSION@/${version}}"
ks="${ks//@IMAGEN_ORIGEN@/${repo}}"
ks="${ks//@DIGEST@/${digest}}"
ks="${ks//@IMAGEN_DESTINO@/${destino}}"
printf '%s\n' "${ks}" >"${trabajo}/ks.cfg"
if grep -n '@[A-Z_]\+@' "${trabajo}/ks.cfg"; then
    falla "quedaron variables sin rellenar en el kickstart"
fi

# ── 6. Armado dentro de un contenedor de Fedora ──────────────────────────────
aviso "Armando la ISO con las herramientas de Fedora ${fedora}"
contenedor="quay.io/fedora/fedora:${fedora}"
for intento in 1 2 3 4; do
    if podman pull --quiet "${contenedor}" >/dev/null; then
        break
    fi
    ((intento < 4)) || falla "no pude descargar ${contenedor}"
    echo "   reintento ${intento} de la descarga de ${contenedor}" >&2
    sleep $((intento * 20))
done
podman run --rm --security-opt label=disable \
    --volume "${trabajo}:/work" \
    --volume "${raiz}/iso:/src:ro" \
    --volume "${raiz}/build_files:/construccion:ro" \
    --env FEDORA_VERSION="${fedora}" \
    --env ISO_ARCH="${arq}" \
    --env ISO_VOLID="${etiqueta_volumen}" \
    --env ISO_NAME="${nombre_iso}" \
    --env ISO_FEDORA_MIRROR="${ISO_FEDORA_MIRROR:-}" \
    --env ISO_MAC="$([[ "${variante}" == andromeda ]] && echo 1 || echo 0)" \
    "${contenedor}" bash /src/remaster.sh

[[ -s "${trabajo}/${nombre_iso}" ]] || falla "no se generó la ISO"
instalador_base="$(<"${trabajo}/instalador-base.txt")"

# ── 7. Resultado ─────────────────────────────────────────────────────────────
mv -f "${trabajo}/${nombre_iso}" "${salida}/${nombre_iso}"
(cd "${salida}" && sha256sum "${nombre_iso}" >"${nombre_iso}.sha256")
suma="$(cut -d' ' -f1 "${salida}/${nombre_iso}.sha256")"
bytes="$(stat -c %s "${salida}/${nombre_iso}")"

jq -n \
    --arg iso "${nombre_iso}" --arg variante "${variante}" --arg canal "${canal}" \
    --arg version "${version}" --arg fedora "${fedora}" --arg arq "${arq}" \
    --arg imagen "${repo}" --arg digest "${digest}" --arg digest_copia "${digest_copia}" \
    --arg destino "${destino}" --arg volumen "${etiqueta_volumen}" \
    --arg instalador "${instalador_base}" --arg sha256 "${suma}" --argjson bytes "${bytes}" \
    --arg creada "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    '{iso: $iso, variante: $variante, canal: $canal, version: $version, fedora: $fedora,
      arquitectura: $arq, imagen: $imagen, digest: $digest, "digest-en-iso": $digest_copia,
      "se-actualiza-desde": $destino, "etiqueta-de-volumen": $volumen,
      "instalador-base": $instalador, sha256: $sha256, bytes: $bytes, creada: $creada}' \
    >"${salida}/${nombre_iso}.json"

if [[ "${ISO_KEEP_WORK:-0}" != "1" ]]; then
    rm -rf "${trabajo}"
fi

aviso "Lista: ${salida}/${nombre_iso}"
echo "   tamaño:  $((bytes / 1024 / 1024)) MB"
echo "   sha256:  ${suma}"
