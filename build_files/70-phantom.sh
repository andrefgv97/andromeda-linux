#!/usr/bin/env bash
# Paso 70 — Modo Phantom.
#
# Los archivos del modo ya están en su sitio (paso 10). Aquí se asegura que nada de
# esto quede encendido por su cuenta: el Tor normal del sistema y el Modo Phantom
# solo se encienden cuando la persona lo pide con «andromeda phantom on».
#
# ROOT permite probar el script sobre una copia del sistema (vacío = la imagen real).
set -xeuo pipefail

ROOT="${ROOT:-}"
# shellcheck source=build_files/lib.sh
source "${CTX:-/ctx}/lib.sh"

sc() { systemctl --root="${ROOT:-/}" "$@"; }

for unit in tor.service andromeda-phantom.service; do
    if unit_file_exists system "${unit}"; then
        sc disable "${unit}" || true
    fi
done

# El usuario con el que corre Tor lo crea el paquete tor. Si la imagen no lo trajera
# declarado para systemd-sysusers, se declara aquí: en equipos ya instalados, los
# usuarios nuevos del sistema solo aparecen por esa vía.
if ! grep -rqs '^u[[:space:]]\+toranon[[:space:]]' "${ROOT}/usr/lib/sysusers.d/"; then
    mkdir -p "${ROOT}/usr/lib/sysusers.d"
    cat >"${ROOT}/usr/lib/sysusers.d/andromeda-phantom.conf" <<'SYSUSERS'
# Andromeda Linux — usuario del servicio Tor (Modo Phantom).
u toranon - "Tor anonymizing user" /var/lib/tor /sbin/nologin
SYSUSERS
fi

# Íconos nuevos (andromeda-phantom y andromeda-phantom-browser).
if [[ -z "${ROOT}" ]] && command -v gtk-update-icon-cache >/dev/null; then
    gtk-update-icon-cache --force --ignore-theme-index /usr/share/icons/hicolor || true
fi
