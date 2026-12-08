#!/usr/bin/env bash
# Paso 05 — paquetes que necesitan los pasos siguientes y el comando `andromeda`.
# Bazzite ya trae jq; Fedora Kinoite (la base de la variante ARM) no.
set -xeuo pipefail

ROOT="${ROOT:-}"

# Con ROOT (pruebas fuera de la imagen) no se instala nada.
if [[ -z "${ROOT}" ]] && ! command -v jq >/dev/null; then
    dnf5 install -y jq
fi

# Modo Phantom: Tor para el interruptor de todo el sistema, nft para sus reglas de
# red y lo que usa el Navegador Phantom para descargarse y comprobar su firma.
# El servicio tor.service queda apagado (ver el paso 70).
if [[ -z "${ROOT}" ]]; then
    faltan=()
    command -v tor >/dev/null || faltan+=(tor)
    command -v nft >/dev/null || faltan+=(nftables)
    command -v gpg >/dev/null || faltan+=(gnupg2)
    command -v curl >/dev/null || faltan+=(curl)
    command -v xz >/dev/null || faltan+=(xz)
    command -v kdialog >/dev/null || faltan+=(kdialog)
    if ((${#faltan[@]} > 0)); then
        dnf5 install -y "${faltan[@]}"
    fi
fi

# Widgets de Andromeda: el metrónomo y la grabadora de ideas suenan con QtMultimedia
# (su módulo QML); el metrónomo arma su compás con python3; el afinador busca la nota
# con numpy; la grabadora y el afinador oyen el micrófono con pw-record (PipeWire);
# la grabadora manda ideas a la papelera con gio y las sesiones avisan con notify-send.
if [[ -z "${ROOT}" ]]; then
    faltan=()
    rpm -q qt6-qtmultimedia >/dev/null 2>&1 || faltan+=(qt6-qtmultimedia)
    command -v python3 >/dev/null || faltan+=(python3)
    python3 -c 'import numpy' 2>/dev/null || faltan+=(python3-numpy)
    command -v pw-record >/dev/null || faltan+=(pipewire-utils)
    command -v gio >/dev/null || faltan+=(glib2)
    command -v notify-send >/dev/null || faltan+=(libnotify)
    if ((${#faltan[@]} > 0)); then
        dnf5 install -y "${faltan[@]}"
    fi
fi
