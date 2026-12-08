#!/usr/bin/env bash
# Paso 77 — Despegue, la bienvenida de Andromeda, en lugar de las genéricas.
#
#  - Despegue (el plasmoide org.andromeda.despegue, en su propia ventana) se abre solo
#    la primera vez que entra cada cuenta y cuando sube su versión; también está en el
#    menú. Lo abre /etc/xdg/autostart/andromeda-despegue.desktop.
#  - Fuera el Portal de Bazzite (yafti) y los anuncios de Bazzite: Despegue ya ofrece
#    las apps, y las novedades las cuenta Andromeda.
#  - Fuera la bienvenida de KDE (plasma-welcome): su módulo de kded la abre la primera
#    vez y tras cada versión grande de Plasma, salvo que vea una versión ya vista y
#    que no se pidan las novedades.
#
# Los archivos ya los copió el paso 10. ROOT permite probar el script sobre una copia
# del sistema (vacío = la imagen real).
set -xeuo pipefail

ROOT="${ROOT:-}"

chmod 0755 "${ROOT}/usr/libexec/andromeda-despegue"

rm -f "${ROOT}/etc/skel/.config/autostart/bazzite-portal.desktop" \
    "${ROOT}/etc/xdg/autostart/bazzite-announcement.desktop"

XDG_CONFIG_HOME="$(mktemp -d)"
export XDG_CONFIG_HOME
destinos=("${ROOT}/etc/xdg")
perfil="${ROOT}/usr/share/kde-settings/kde-profile/default/xdg"
if [[ -d "${perfil}" ]]; then
    destinos+=("${perfil}")
fi
for dir in "${destinos[@]}"; do
    mkdir -p "${dir}"
    kwriteconfig6 --file "${dir}/plasma-welcomerc" --group General --key LastSeenVersion 6.0.0
    kwriteconfig6 --file "${dir}/plasma-welcomerc" --group General --key ShowUpdatePage false
done
