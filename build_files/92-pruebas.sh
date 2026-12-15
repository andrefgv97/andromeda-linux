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

copia="$(mktemp -d)"
cp -r "${CTX}/pruebas/." "${copia}/"
cd "${copia}"
HOME="$(mktemp -d)" LANG=es_MX.UTF-8 ANDROMEDA_RAIZ=/ timeout 900 python3 -B -W ignore::ResourceWarning -m unittest discover -p 'test_*.py' -v
cd /
rm -rf "${copia}"
