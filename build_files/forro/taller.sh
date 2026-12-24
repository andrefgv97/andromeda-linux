#!/usr/bin/env bash
# taller.sh DESTINO: instala el compilador y hace el forro de Archivos (Dolphin).
#
# Corre en la etapa «taller» del Containerfile, que no llega a la imagen: de aquí solo sale el
# complemento, unos 56 KB.
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
destino="$1"
mkdir -p "${destino}"

# Con las cabeceras de la misma versión de Qt que trae la base: un complemento hecho con un Qt más
# nuevo no abre en uno anterior. Si Fedora ya va adelante, las de esa versión siguen en Koji, donde
# Fedora guarda lo que compila.
arquitectura="$(uname -m)"
read -r version entrega <<<"$(rpm -q --qf '%{version} %{release}' "qt6-qtbase.${arquitectura}")"
exactas="qt6-qtbase-devel-${version}-${entrega}.${arquitectura}"
instala() { dnf5 -y install --setopt=install_weak_deps=False gcc-c++ "$@"; }
instala "${exactas}" ||
    instala "https://kojipkgs.fedoraproject.org/packages/qt6-qtbase/${version}/${entrega}/${arquitectura}/${exactas}.rpm" ||
    instala qt6-qtbase-devel

usadas="$(rpm -q --qf '%{version}' qt6-qtbase-devel)"
if [[ "${usadas%.*}" != "${version%.*}" ]]; then
    # Sin forro, la vista de carpetas se queda del material de la ventana. No es motivo para dejar a
    # nadie sin sus actualizaciones.
    echo "::warning::Archivos va sin su forro: la base trae Qt ${version} y solo hay cabeceras de Qt ${usadas}"
    exit 0
fi
bash "${aqui}/compila.sh" "${destino}"
