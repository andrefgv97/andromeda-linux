#!/usr/bin/env bash
# Paso 10 — copia system_files/ (los archivos propios de Andromeda) sobre el sistema.
# La estructura de system_files/ es la misma que la del sistema: system_files/usr/bin/x
# termina en /usr/bin/x.
set -xeuo pipefail

CTX="${CTX:-/ctx}"
ROOT="${ROOT:-}"

cp -avf "${CTX}/system_files/." "${ROOT}/"

# Ejecutables propios
chmod 0755 "${ROOT}/usr/bin/andromeda" \
    "${ROOT}/usr/bin/andromeda-phantom" \
    "${ROOT}/usr/bin/andromeda-phantom-browser" \
    "${ROOT}/usr/libexec/andromeda-phantom-root" \
    "${ROOT}/usr/libexec/andromeda-phantom-net" \
    "${ROOT}"/usr/bin/andromeda-{semefue,ecos,cabina,cuarentena,estudio,preparar,gpu,3d,equilibrio} \
    "${ROOT}"/usr/libexec/andromeda-{ventana,firma,cabina-interior,cabina-atajo,cuarentena-dentro,saludo,sorpresas}

# Que las apps encuentren el ícono nuevo (andromeda-logo) por su nombre.
if [[ -z "${ROOT}" ]] && command -v gtk-update-icon-cache >/dev/null; then
    gtk-update-icon-cache --force --ignore-theme-index /usr/share/icons/hicolor || true
fi
