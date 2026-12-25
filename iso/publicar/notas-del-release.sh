#!/usr/bin/env bash
# Andromeda Linux — escribe las notas de un Release de la ISO (Markdown, a la salida).
#
#   iso/publicar/notas-del-release.sh <versión> <carpeta> [URL de descarga del Release]
#
# En la carpeta van, por cada arquitectura publicada, su manifiesto
# (andromeda-linux-<versión>-<arq>.json) y los datos de su compilación
# (metadatos-<arq>.json, el .json que deja iso/build-iso.sh).
# Con PROBADA=true, las notas dicen qué pruebas pasó cada ISO antes de publicarse.
# Lo nuevo de la versión, si está escrito, sale de iso/publicar/novedades/<versión>.md.
set -euo pipefail

version="${1:?uso: notas-del-release.sh <versión> <carpeta> [URL de descarga]}"
carpeta="${2:?uso: notas-del-release.sh <versión> <carpeta> [URL de descarga]}"
descarga="${3:-}"
novedades="$(dirname "${BASH_SOURCE[0]}")/novedades/${version}.md"

arquitecturas=()
for arq in x86_64 aarch64; do
    if [[ -s "${carpeta}/andromeda-linux-${version}-${arq}.json" ]]; then
        arquitecturas+=("${arq}")
    fi
done
((${#arquitecturas[@]} > 0)) || {
    echo "No hay manifiestos de la versión ${version} en ${carpeta}" >&2
    exit 1
}

manifiesto() { jq -r "$2" "${carpeta}/andromeda-linux-${version}-$1.json"; }
dato() {
    local archivo="${carpeta}/metadatos-$1.json"
    if [[ -s "${archivo}" ]]; then jq -r "$2 // \"\"" "${archivo}"; fi
}
para() {
    case "$1" in
        x86_64) echo "PC y Mac con Intel o AMD" ;;
        aarch64) echo "Mac con Apple Silicon y equipos ARM" ;;
    esac
}
gib() { awk -v b="$1" 'BEGIN { printf "%.2f GiB", b / 1073741824 }'; }
enlace() {
    if [[ -n "${descarga}" ]]; then echo "[\`$1\`](${descarga}/$1)"; else echo "\`$1\`"; fi
}

echo "Instalador de **Andromeda Linux ${version}**. Arranca por UEFI, como CD o conectado como unidad USB (en Intel/AMD también por BIOS)."
echo
if [[ -s "${novedades}" ]]; then
    echo "### Novedades"
    echo
    # Sus fotos se enlazan en el commit de esta versión: no cambian cuando salga otra.
    fotos="https://raw.githubusercontent.com/${GITHUB_REPOSITORY:-andrefgv97/andromeda-linux}/${GITHUB_SHA:-main}"
    sed "s|\.\./\.\./\.\./assets/|${fotos}/assets/|g" "${novedades}"
    echo
fi
echo "| Arquitectura | Para | ISO completa | Partes | Manifiesto |"
echo "|---|---|---|---|---|"
for arq in "${arquitecturas[@]}"; do
    echo "| **${arq}** | $(para "${arq}") | \`$(manifiesto "${arq}" .archivo)\` · $(gib "$(manifiesto "${arq}" .tamano)") | $(manifiesto "${arq}" '.partes | length') | $(enlace "andromeda-linux-${version}-${arq}.json") |"
done
echo
echo "Cada ISO va partida en pedazos de 1900 MiB como máximo, porque GitHub no acepta archivos de más de 2 GiB."
echo "**Andromeda Capsule** la descarga, la comprueba y la une sola a partir del manifiesto."
echo
echo "### Unir las partes a mano"
echo
echo "En macOS o Linux, en la carpeta con las partes y \`SHA256SUMS\`:"
echo
echo '```sh'
for arq in "${arquitecturas[@]}"; do
    iso="$(manifiesto "${arq}" .archivo)"
    echo "cat ${iso}.part* > ${iso}"
    echo "grep ' ${iso}\$' SHA256SUMS | shasum -a 256 -c"
done
echo '```'
echo
echo "Tiene que decir \`OK\`. (En Linux también sirve \`sha256sum -c\` en lugar de \`shasum -a 256 -c\`.)"
echo
echo "### Qué trae"
echo
encabezado="| |"
separador="|---|"
for arq in "${arquitecturas[@]}"; do
    encabezado+=" ${arq} |"
    separador+="---|"
done
echo "${encabezado}"
echo "${separador}"
fila() {
    local titulo="$1" consulta="$2" formato="${3:-codigo}" linea arq valor
    linea="| ${titulo} |"
    for arq in "${arquitecturas[@]}"; do
        valor="$(dato "${arq}" "${consulta}")"
        if [[ -z "${valor}" ]]; then
            valor="—"
        elif [[ "${formato}" == codigo ]]; then
            valor="\`${valor}\`"
        fi
        linea+=" ${valor} |"
    done
    echo "${linea}"
}
fila "Sistema" '.imagen + ":" + .canal'
fila "Versión del sistema" '.version + " · Fedora " + .fedora' texto
fila "Digest de la imagen" '.digest'
fila "Se actualiza desde" '."se-actualiza-desde"'
fila "Instalador base" '."instalador-base"'
echo
echo "El instalador base es el oficial de Fedora; su firma se comprobó al armar la ISO."
echo "El instalador pregunta idioma, teclado, disco y cuenta: no toca ningún disco que no elijas."
if [[ "${PROBADA:-}" == "true" ]]; then
    echo
    echo "### Pruebas antes de publicar"
    echo
    for arq in "${arquitecturas[@]}"; do
        case "${arq}" in
            x86_64) echo "- **x86_64**: en una máquina virtual con UEFI y la ISO conectada como USB (como Andromeda Capsule) se instaló sola, el sistema arrancó hasta el escritorio y la ISO abrió su modo de rescate." ;;
            aarch64) echo "- **aarch64**: en una máquina ARM emulada con UEFI y la ISO conectada como USB arrancó hasta cargar Linux." ;;
        esac
    done
    echo "- Las dos maneras de arrancar por UEFI (como CD y como unidad USB) se revisaron dentro de cada ISO."
    echo "- Unir las partes da exactamente la ISO del manifiesto (mismo tamaño y mismo SHA-256)."
fi
echo
echo "---"
echo
echo "**English:** Andromeda Linux ${version} installer (UEFI, as CD or USB drive; BIOS too on x86_64). Each ISO is split into parts of at most 1900 MiB: join them in order with \`cat\` and check the result against \`SHA256SUMS\`. Andromeda Capsule reads the \`.json\` manifest and does this automatically."
