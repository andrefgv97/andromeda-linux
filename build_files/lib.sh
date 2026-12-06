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

# Servicios que permiten entrar al equipo o ver su pantalla desde otro lugar.
# Andromeda los deja apagados (paso 60) y el paso 95 lo comprueba.
# shellcheck disable=SC2034  # se usa en los pasos que cargan este archivo
REMOTE_ACCESS_RE='^(sshd|cockpit|tailscaled|sunshine|homebrew\.sunshine|app-dev\.lizardbyte\.app\.Sunshine|xrdp|x11vnc|wayvnc|vncserver|tigervnc|teamviewerd|anydesk|rustdesk|zerotier-one|netbird|gnome-remote-desktop|plasma-krdp|krdp)'

# ¿Existe la unidad? $1 = system | user, $2 = nombre.
unit_file_exists() {
    local kind="$1" name="$2" dir
    for dir in /etc/systemd/"${kind}" /usr/lib/systemd/"${kind}"; do
        if [[ -e "${ROOT:-}${dir}/${name}" || -L "${ROOT:-}${dir}/${name}" ]]; then
            return 0
        fi
    done
    return 1
}

# Unidades encendidas en la imagen. $1 = system | user. Una por línea.
enabled_units() {
    local scope=()
    if [[ "$1" == user ]]; then
        scope=(--global)
    fi
    systemctl --root="${ROOT:-/}" "${scope[@]}" list-unit-files --state=enabled,enabled-runtime,linked \
        --no-legend --no-pager 2>/dev/null | awk '{print $1}'
}
