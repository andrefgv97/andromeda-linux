#!/usr/bin/env bash
# Andromeda Linux — enciende una imagen en una máquina virtual y la revisa por dentro (ver probar.py).
#
#     pruebas/arranque/arrancar.sh IMAGEN CARPETA [PUBLICADA]
#
# IMAGEN es la que se acaba de construir, en el podman de quien lo corre. Con PUBLICADA (por
# ejemplo ghcr.io/andrefgv97/andromeda:testing) la máquina instala esa y se actualiza a IMAGEN,
# que es como le llega a la gente; sin ella, instala IMAGEN directo.
# Todo va firmado con una llave de mentira, hecha para la ocasión, y la máquina solo acepta lo firmado
# con ella: así el camino de la firma está probado, haya o no una llave de verdad (keys/cosign.pub).
# Necesita podman, skopeo, curl, nc, sudo y lo que pide probar.py.
set -euo pipefail

imagen="$1"
mkdir -p "$2"
carpeta="$(cd "$2" && pwd)"
publicada="${3:-}"
aqui="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Un registro en este mismo equipo, con las dos versiones: es todo lo que la máquina ve de la red.
registro=127.0.0.1:5000
destino="${publicada:-ghcr.io/andrefgv97/andromeda:testing}"
repo="${destino#*/}"
repo="${repo%:*}"
# Docker Hub a veces contesta 403 o que ya fueron muchas; hay una copia en el espejo de Google.
programa_registro=""
for lugar in docker.io/library mirror.gcr.io/library docker.io/library; do
    podman pull -q "${lugar}/registry:2" >/dev/null && programa_registro="${lugar}/registry:2" && break
    sleep 5
done
podman run -d --rm --name andromeda-registro --network host -e "REGISTRY_HTTP_ADDR=${registro}" "${programa_registro:?no se pudo bajar el registro de prueba}" >/dev/null
trap 'podman stop -t 2 andromeda-registro >/dev/null' EXIT
for _ in {1..50}; do
    curl -fs "http://${registro}/v2/" >/dev/null && break
    sleep 0.2
done

# La misma versión de cosign que firma al publicar (build.yml).
cosign="${carpeta}/cosign"
curl -fsSL --retry 5 --retry-all-errors -o "${cosign}" https://github.com/sigstore/cosign/releases/download/v3.1.5/cosign-linux-amd64
echo "912502def4baf810eaf36b210a4f51e1da214f9f6d664e2a9a2154cfc67ee0d6  ${cosign}" | sha256sum --check --quiet
chmod 755 "${cosign}"

argumentos=("${carpeta}" --destino "${destino}" --cosign "${cosign}")
if [[ -n "${publicada}" ]]; then
    # Copiada tal cual: sus capas conservan su huella, y las que comparten las dos versiones no
    # se suben ni se bajan otra vez. Así, lo que descarga la máquina es lo que descargaría un equipo.
    echo "Copiando ${publicada}…"
    skopeo copy -q --retry-times 3 --preserve-digests --dest-tls-verify=false "docker://${publicada}" "docker://${registro}/${repo}:vieja"
    argumentos+=(--actualizar)
fi
echo "Subiendo ${imagen}…"
# Comprimida igual que al publicar (build.yml): así, una capa que no cambió tiene la misma huella.
podman push -q --tls-verify=false --compression-format zstd --compression-level 12 --force-compression=false "${imagen}" "docker://${registro}/${repo}:nueva"

# Lo mismo que se hace al publicar: fuera las capas de la base que la nuestra ya reemplaza.
python3 -B "${aqui}/../../build_files/relevar.py" "${registro}/${repo}:nueva" --sin-tls

sudo RETRATOS_EN_EL_REGISTRO="${RETRATOS_EN_EL_REGISTRO:-}" GITHUB_EVENT_NAME="${GITHUB_EVENT_NAME:-}" /usr/bin/python3 -B "${aqui}/probar.py" "${argumentos[@]}"
