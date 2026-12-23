#!/usr/bin/env bash
# Paso 80 — los programas del estudio, para que funcionen bien en un sistema de imagen.
set -xeuo pipefail

ROOT="${ROOT:-}"

# Guitarix toma la fecha 0 de un archivo como «no existe», y en un sistema de imagen todo
# lo de /usr lleva fecha 0 (1970): sin esto avisa un error cada vez que abre y se queda sin
# sus sonidos de fábrica. En /etc los archivos sí tienen fecha, y se actualizan igual.
fabrica="${ROOT}/usr/share/gx_head/factorysettings"
if [[ -d "${fabrica}" && ! -L "${fabrica}" ]]; then
    mkdir -p "${ROOT}/etc/gx_head"
    rm -rf "${ROOT}/etc/gx_head/factorysettings"
    mv "${fabrica}" "${ROOT}/etc/gx_head/factorysettings"
    ln -s /etc/gx_head/factorysettings "${fabrica}"
fi
