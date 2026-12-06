#!/usr/bin/env bash
# Funciones que comparten los pasos de construcción. No es un paso: build.sh solo
# ejecuta los archivos NN-nombre.sh.

# Política de firmas en vigor (policy.json). Se busca en el mismo orden que podman,
# bootc y rpm-ostree: primero /etc/containers (ahí la pone Universal Blue) y después
# /usr/share/containers, donde la trae Fedora desde la versión 45.
# Imprime la ruta, o nada si la base no trae ninguna.
find_policy() {
    local candidate
    for candidate in /etc/containers/policy.json /usr/share/containers/policy.json; do
        if [[ -s "${ROOT:-}${candidate}" ]]; then
            printf '%s' "${ROOT:-}${candidate}"
            return 0
        fi
    done
}
