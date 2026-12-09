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
#  - plasma-setup (el primer arranque de KDE, que crea la cuenta cuando el instalador
#    no la creó): Sudo despide en su última página en lugar de Konqi. Con la ISO de
#    Andromeda la cuenta se crea en el instalador y plasma-setup ni se abre (ver
#    iso/andromeda.ks.in).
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

final="${ROOT}/usr/share/plasma/packages/org.kde.plasmasetup.finished/contents/ui"
if [[ -f "${final}/main.qml" ]] && grep -q 'konqi-calling.png' "${final}/main.qml"; then
    install -m 0644 "${ROOT}/usr/share/plasma/plasmoids/org.andromeda.despegue/contents/images/sudo-piloto-saluda@2x.png" \
        "${final}/konqi-calling.png"
    # Es Sudo, no Konqi: lleva la licencia de la mascota (ver MASCOTA.md).
    printf 'SPDX-FileCopyrightText: 2026 Andromeda Phantom\nSPDX-License-Identifier: CC-BY-NC-4.0\n' \
        >"${final}/konqi-calling.png.license"
fi
