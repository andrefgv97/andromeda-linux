#!/usr/bin/env bash
# Paso 79 — las listas de Agujero Negro, el filtro de anuncios, rastreadores y estafas.
#
# Son las de HaGeZi, ya compactadas por listas.py. En GitHub Actions llegan bajadas (las mismas
# toda la semana, ver build.yml); en una construcción local se bajan aquí. Van en su propia
# capa (ver partir.py): quien se actualiza solo las baja cuando cambian.
set -xeuo pipefail

CTX="${CTX:-/ctx}"
ROOT="${ROOT:-}"

origen="${CTX}/listas"
if [[ ! -s "${origen}/listas.json" ]]; then
    origen="$(mktemp -d)"
    python3 -B "${CTX}/listas.py" "${origen}"
fi

destino="${ROOT}/usr/share/andromeda/agujero"
install -d -m 0755 "${destino}" "${ROOT}/usr/share/licenses/hagezi-dns-blocklists"
install -m 0644 "${origen}"/*.bin "${origen}/listas.json" "${destino}/"
install -m 0644 "${origen}/LICENCIA.txt" "${ROOT}/usr/share/licenses/hagezi-dns-blocklists/LICENSE"
