#!/usr/bin/env bash
# Paso 60 — privacidad y acceso remoto.
#
#  - Apaga «Count Me», el conteo anónimo de Fedora: al encender y cada pocos días avisa
#    a los servidores de Fedora que el equipo existe y su antigüedad aproximada, sin
#    datos personales.
#    Es lo único de la base que envía algo sin que lo pidas.
#  - Deja apagado todo servicio de acceso remoto (SSH, Cockpit, Tailscale, Sunshine,
#    escritorio remoto…), aunque la base lo traiga encendido. Siguen instalados.
#    Los presets de system_files/usr/lib/systemd/*-preset/01-andromeda.preset cubren
#    las instalaciones nuevas; este paso, lo que ya venía encendido en la imagen.
#
# El paso 95 revisa el resultado. ROOT permite probar el script sobre una copia del
# sistema (vacío = la imagen real).
set -xeuo pipefail

ROOT="${ROOT:-}"
# shellcheck source=build_files/lib.sh
source "${CTX:-/ctx}/lib.sh"

sc() { systemctl --root="${ROOT:-/}" "$@"; }

# --- Count Me -------------------------------------------------------------------
# Así lo indica Fedora para imágenes bootc: countme=0 en los repositorios (lo usa
# dnf) y el temporizador de rpm-ostree enmascarado.
shopt -s nullglob
for repo in "${ROOT}"/etc/yum.repos.d/*.repo; do
    sed -i -E 's/^([[:space:]]*countme[[:space:]]*=[[:space:]]*)(1|[Tt]rue|[Yy]es)[[:space:]]*$/\10/' "${repo}"
done
shopt -u nullglob
for unit in rpm-ostree-countme.timer rpm-ostree-countme.service; do
    if unit_file_exists system "${unit}"; then
        sc disable "${unit}" || true
        sc mask "${unit}"
    fi
done

# --- Acceso remoto ----------------------------------------------------------------
# Apaga los que la imagen trae encendidos (del sistema y de cada usuario).
mapfile -t enabled_system < <(enabled_units system | grep -E "${REMOTE_ACCESS_RE}" || true)
for unit in "${enabled_system[@]}"; do
    sc disable "${unit}"
done
mapfile -t enabled_user < <(enabled_units user | grep -E "${REMOTE_ACCESS_RE}" || true)
for unit in "${enabled_user[@]}"; do
    sc --global disable "${unit}"
done
echo "Acceso remoto apagado: ${enabled_system[*]:-ninguno encendido} ${enabled_user[*]:-}"
