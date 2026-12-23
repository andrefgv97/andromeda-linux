#!/usr/bin/env bash
# Paso 92 — las pruebas de los programas propios (pruebas/), sobre lo ya instalado.
#
# Corren con una carpeta personal de mentira y sin sesión gráfica. La máquina completa de la
# Cuarentena no se prueba aquí (ANDROMEDA_PRUEBA_MAQUINA=1): tarda y necesita más memoria.
set -euo pipefail

CTX="${CTX:-/ctx}"
ROOT="${ROOT:-}"
if [[ -n "${ROOT}" ]]; then
    exit 0
fi

# Todo lo que las pruebas escriben (carpeta personal y de sesión) queda aquí y se borra al final.
temporal="$(mktemp -d)"
mkdir -m 700 "${temporal}/casa" "${temporal}/sesion"
cp -R "${CTX}/pruebas" "${temporal}/pruebas"
cd "${temporal}/pruebas"
HOME="${temporal}/casa" XDG_RUNTIME_DIR="${temporal}/sesion" LANG=es_MX.UTF-8 ANDROMEDA_RAIZ=/ \
    timeout 900 python3 -B -W ignore::ResourceWarning -m unittest discover -p 'test_*.py' -v
cd /
rm -rf "${temporal}"
