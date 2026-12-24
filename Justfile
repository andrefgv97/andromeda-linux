# Andromeda Linux — tareas de construcción.
# Adaptado de ublue-os/image-template (Apache-2.0).
#
#   just build                     construye la variante andromeda (canal testing)
#   just build andromeda-nvidia    construye la variante NVIDIA
#   just build andromeda-arm       construye la variante ARM (en una máquina ARM)
#   just iso                       genera la ISO de instalación de andromeda
#   just lint                      revisa los scripts con shellcheck

set dotenv-filename := "andromeda.env"
set dotenv-load

export repo_organization := env("REPO_ORGANIZATION", "andrefgv97")
export repo_name := env("REPO_NAME", "andromeda-linux")
export image_name := env("IMAGE_NAME", "andromeda")
export image_variants := env("IMAGE_VARIANTS", "andromeda andromeda-nvidia andromeda-arm")
export default_tag := env("DEFAULT_TAG", "testing")
export image_desc := env("IMAGE_DESC", "Andromeda Linux")
export image_keywords := env("IMAGE_KEYWORDS", "bootc,ublue,bazzite")
export image_registry := "ghcr.io/" + lowercase(repo_organization)

[private]
default:
    @just --list

# Imagen base de cada variante. Bazzite solo existe para x86_64, así que la de ARM
# parte de Fedora Kinoite; su versión de Fedora se sube a mano cuando Bazzite cambie.
[group('Build')]
base-image $variant=image_name:
    #!/usr/bin/env bash
    set -euo pipefail
    case "${variant}" in
        andromeda) echo "ghcr.io/ublue-os/bazzite:stable" ;;
        andromeda-nvidia) echo "ghcr.io/ublue-os/bazzite-nvidia:stable" ;;
        andromeda-arm) echo "quay.io/fedora/fedora-kinoite:45" ;;
        *)
            echo "Variante desconocida: ${variant}" >&2
            exit 1
            ;;
    esac

# Construye una variante con podman: just build [variante] [etiqueta]
[group('Build')]
build $target_image=image_name $tag=default_tag:
    #!/usr/bin/env bash
    set -euo pipefail

    # En GitHub Actions la base llega fijada por digest (BASE_IMAGE); en local se usa la etiqueta.
    base_name="$(just base-image "${target_image}")"
    base="${BASE_IMAGE:-${base_name}}"

    git_sha=""
    git_rev=""
    if git rev-parse --is-inside-work-tree &>/dev/null && [[ -z "$(git status --porcelain)" ]]; then
        git_sha="$(git rev-parse --short HEAD)"
        git_rev="$(git rev-parse HEAD)"
    fi

    labels=(
        --label "containers.bootc=1"
        --label "org.opencontainers.image.title=${target_image}"
        --label "org.opencontainers.image.description=${image_desc}"
        --label "org.opencontainers.image.vendor=${repo_organization}"
        --label "org.opencontainers.image.licenses=Apache-2.0"
        --label "org.opencontainers.image.url=https://github.com/${repo_organization}/${repo_name}"
        --label "org.opencontainers.image.source=https://github.com/${repo_organization}/${repo_name}"
        --label "org.opencontainers.image.created=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
        --label "org.opencontainers.image.base.name=${base_name}"
        --label "io.artifacthub.package.keywords=${image_keywords}"
        # «Actualizar ahora» lee de aquí qué trae una versión antes de bajarla.
        --label "org.andromedalinux.novedades=$(jq -c . system_files/usr/share/andromeda/novedades.json)"
    )
    if [[ -n "${IMAGE_VERSION:-}" ]]; then
        labels+=(--label "org.opencontainers.image.version=${IMAGE_VERSION}")
    fi
    if [[ -n "${git_rev}" ]]; then
        labels+=(--label "org.opencontainers.image.revision=${git_rev}")
    fi
    if [[ -n "${BASE_DIGEST:-}" ]]; then
        labels+=(--label "org.opencontainers.image.base.digest=${BASE_DIGEST}")
    fi

    build_args=(
        --build-arg "BASE_IMAGE=${base}"
        --build-arg "BASE_IMAGE_NAME=${base_name}"
        --build-arg "IMAGE_NAME=${target_image}"
        --build-arg "IMAGE_VENDOR=${repo_organization}"
        --build-arg "IMAGE_REGISTRY=${image_registry}"
        --build-arg "IMAGE_VARIANTS=${image_variants}"
        --build-arg "IMAGE_TAG=${tag}"
        --build-arg "IMAGE_VERSION=${IMAGE_VERSION:-}"
        --build-arg "REPO_URL=https://github.com/${repo_organization}/${repo_name}"
        --build-arg "GIT_SHA=${git_sha}"
    )

    podman build "${build_args[@]}" "${labels[@]}" \
        --pull=newer \
        --tag "${target_image}:${tag}" \
        --file Containerfile .

# Genera la ISO de instalación de una variante: just iso [variante] [canal]
[group('Build')]
iso $variant=image_name $channel=default_tag:
    iso/build-iso.sh "${variant}" "${channel}"

# Revisa los scripts con shellcheck
[group('Utility')]
lint:
    shellcheck -x -P build_files build_files/*.sh build_files/forro/*.sh build_files/cubo/*.sh build_files/mac/*.sh system_files/usr/bin/andromeda \
        system_files/usr/libexec/andromeda-{ventana,saludo} build_files/mac/sistema/usr/libexec/andromeda-mac-controladores
    shellcheck iso/*.sh iso/test/*.sh mac/*.sh pruebas/arranque/*.sh pruebas/arranque/equipo/*.sh

# Corre las pruebas de los programas propios (necesita restic, flac y los paquetes de Python que usan)
[group('Utility')]
pruebas *cuales:
    cd pruebas && python3 -B -m unittest {{ if cuales == "" { "discover -p 'test_*.py'" } else { cuales } }}

# Corre las pruebas de las cuentas del cielo y las frases del arranque (necesita node)
[group('Utility')]
pruebas-js:
    node --test pruebas/js/*.mjs

# Vuelve a generar el emblema provisional (SVG y PNG)
[group('Utility')]
logo:
    python3 assets/logo/generar-logo.py

# Borra lo que deja una construcción local
[group('Utility')]
clean:
    rm -rf output _build*

# Revisa el formato de los archivos de just
[group('Just')]
check:
    #!/usr/bin/env bash
    set -euo pipefail
    find . -type f -name "*.just" -not -path "./.git/*" | while read -r file; do
        echo "Revisando: ${file}"
        just --unstable --fmt --check -f "${file}"
    done
    echo "Revisando: Justfile"
    just --unstable --fmt --check -f Justfile

# Corrige el formato de los archivos de just
[group('Just')]
fix:
    #!/usr/bin/env bash
    set -euo pipefail
    find . -type f -name "*.just" -not -path "./.git/*" | while read -r file; do
        just --unstable --fmt -f "${file}"
    done
    just --unstable --fmt -f Justfile
