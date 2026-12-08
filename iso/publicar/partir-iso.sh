#!/usr/bin/env bash
# Andromeda Linux — prepara una ISO para publicarla en GitHub Releases.
#
#   iso/publicar/partir-iso.sh <archivo.iso> <versión> <x86_64|aarch64> <carpeta-de-salida>
#
# Un Release de GitHub no acepta archivos de más de 2 GiB y la ISO pesa más, así que
# se publica partida en pedazos de 1900 MiB como máximo, con un manifiesto que
# Andromeda Capsule lee para descargarla, comprobarla y unirla. Deja en la carpeta:
#
#   andromeda-linux-<versión>-<arq>.iso.part01, .part02, …   los pedazos, en orden
#   andromeda-linux-<versión>-<arq>.json                     el manifiesto
#   sumas-<arq>.txt     las líneas de SHA256SUMS de esta arquitectura (la ISO
#                       completa y cada parte); el Release lleva las de todas juntas
#
# Antes de terminar vuelve a unir las partes en el orden del manifiesto
# (cat … > iso) y comprueba que el resultado tiene exactamente el tamaño y el
# SHA-256 que dice el manifiesto.
#
# La ISO se mueve a la carpeta de salida y se borra al partirla, para no ocupar más
# del doble de su tamaño. Con SHA256_ESPERADA, primero comprueba que la ISO es esa.
set -euo pipefail

uso="uso: partir-iso.sh <archivo.iso> <versión> <x86_64|aarch64> <carpeta-de-salida>"
origen="${1:?${uso}}"
version="${2:?${uso}}"
arq="${3:?${uso}}"
salida="${4:?${uso}}"
# Solo para pruebas: pedazos más chicos.
mib="${PARTIR_MIB:-1900}"

falla() {
    echo "::error::$*" >&2
    exit 1
}

[[ "${version}" =~ ^[0-9]+(\.[0-9]+){1,2}$ ]] ||
    falla "versión no válida: «${version}» (se espera algo como 0.1 o 1.2.3)"
[[ "${arq}" == x86_64 || "${arq}" == aarch64 ]] ||
    falla "arquitectura no válida: «${arq}» (x86_64 o aarch64)"
if [[ ! "${mib}" =~ ^[1-9][0-9]*$ ]] || ((mib > 1900)); then
    falla "tamaño de pedazo no válido: ${mib} MiB (máximo 1900)"
fi
[[ -f "${origen}" && -s "${origen}" ]] || falla "no existe la ISO ${origen}"
for herramienta in jq split sha256sum stat; do
    command -v "${herramienta}" >/dev/null || falla "falta ${herramienta}"
done

origen="$(realpath "${origen}")"
mkdir -p "${salida}"
cd "${salida}"

base="andromeda-linux-${version}-${arq}"
iso="${base}.iso"
manifiesto="${base}.json"
sumas="sumas-${arq}.txt"
limite=$((mib * 1024 * 1024))

shopt -s nullglob
rm -f -- "${manifiesto}" "${sumas}" "${iso}".part*
if [[ "$(realpath -m "${iso}")" != "${origen}" ]]; then
    rm -f -- "${iso}"
    mv -- "${origen}" "${iso}"
fi

echo "── ${iso}"
tamano="$(stat -c %s "${iso}")"
sha256="$(sha256sum -- "${iso}" | cut -d' ' -f1)"
echo "   tamaño:  ${tamano} bytes ($((tamano / 1024 / 1024)) MiB)"
echo "   sha256:  ${sha256}"
if [[ -n "${SHA256_ESPERADA:-}" && "${SHA256_ESPERADA}" != "${sha256}" ]]; then
    falla "la ISO no es la que salió de la compilación: su SHA-256 es ${sha256} y se esperaba ${SHA256_ESPERADA}"
fi

# ── Partir ───────────────────────────────────────────────────────────────────
split -b "${mib}m" -d -a 2 --numeric-suffixes=1 -- "${iso}" "${iso}.part"
partes=("${iso}".part[0-9][0-9])
((${#partes[@]} > 0)) || falla "split no dejó ninguna parte"
# Los nombres deben ir seguidos: part01, part02, … sin huecos.
for i in "${!partes[@]}"; do
    esperado="$(printf '%s.part%02d' "${iso}" $((i + 1)))"
    [[ "${partes[i]}" == "${esperado}" ]] || falla "parte fuera de orden: ${partes[i]} (se esperaba ${esperado})"
done

echo "── ${#partes[@]} partes de ${mib} MiB como máximo"
suma_tamanos=0
lineas_partes=()
for i in "${!partes[@]}"; do
    parte="${partes[i]}"
    bytes="$(stat -c %s "${parte}")"
    ((bytes > 0 && bytes <= limite)) || falla "${parte} mide ${bytes} bytes (límite ${limite})"
    if ((i < ${#partes[@]} - 1 && bytes != limite)); then
        falla "${parte} mide ${bytes} bytes; todas menos la última deben medir ${limite}"
    fi
    suma="$(sha256sum -- "${parte}" | cut -d' ' -f1)"
    suma_tamanos=$((suma_tamanos + bytes))
    lineas_partes+=("$(jq -cn --arg archivo "${parte}" --argjson tamano "${bytes}" --arg sha256 "${suma}" \
        '{archivo: $archivo, tamano: $tamano, sha256: $sha256}')")
    printf '   %s  %10d bytes  %s\n' "${parte}" "${bytes}" "${suma}"
done
((suma_tamanos == tamano)) || falla "las partes suman ${suma_tamanos} bytes y la ISO mide ${tamano}"

# ── Manifiesto ───────────────────────────────────────────────────────────────
printf '%s\n' "${lineas_partes[@]}" | jq -s \
    --arg nombre "Andromeda Linux" --arg version "${version}" --arg arquitectura "${arq}" \
    --arg archivo "${iso}" --argjson tamano "${tamano}" --arg sha256 "${sha256}" \
    '{nombre: $nombre, version: $version, arquitectura: $arquitectura, archivo: $archivo,
      tamano: $tamano, sha256: $sha256, partes: .}' >"${manifiesto}"

{
    echo "${sha256}  ${iso}"
    jq -r '.partes[] | "\(.sha256)  \(.archivo)"' "${manifiesto}"
} >"${sumas}"

# ── Comprobación: unir las partes da la ISO del manifiesto ──────────────────
# Se borra la original primero, así la unión cabe en el mismo espacio.
rm -f -- "${iso}"
mapfile -t en_orden < <(jq -r '.partes[].archivo' "${manifiesto}")
cat -- "${en_orden[@]}" >"${iso}"
unida_tamano="$(stat -c %s "${iso}")"
unida_sha256="$(sha256sum -- "${iso}" | cut -d' ' -f1)"
rm -f -- "${iso}"
[[ "${unida_tamano}" == "$(jq -r '.tamano' "${manifiesto}")" ]] ||
    falla "al unir las partes salen ${unida_tamano} bytes y el manifiesto dice $(jq -r '.tamano' "${manifiesto}")"
[[ "${unida_sha256}" == "$(jq -r '.sha256' "${manifiesto}")" ]] ||
    falla "al unir las partes, el SHA-256 es ${unida_sha256} y el manifiesto dice $(jq -r '.sha256' "${manifiesto}")"
echo "── Unir las partes (cat … > ${iso}) da la ISO del manifiesto: mismo tamaño y mismo SHA-256"
echo "   manifiesto: ${manifiesto}"
