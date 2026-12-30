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
# qt6-qtimageformats lee WebP: en ese formato va el estuche del Modo Escenario.
if [[ -z "${ROOT}" ]]; then
    faltan=()
    rpm -q qt6-qtmultimedia >/dev/null 2>&1 || faltan+=(qt6-qtmultimedia)
    rpm -q qt6-qtimageformats >/dev/null 2>&1 || faltan+=(qt6-qtimageformats)
    command -v python3 >/dev/null || faltan+=(python3)
    python3 -c 'import numpy' 2>/dev/null || faltan+=(python3-numpy)
    command -v pw-record >/dev/null || faltan+=(pipewire-utils)
    command -v gio >/dev/null || faltan+=(glib2)
    command -v notify-send >/dev/null || faltan+=(libnotify)
    if ((${#faltan[@]} > 0)); then
        dnf5 install -y "${faltan[@]}"
    fi
fi

# «Se me fue» guarda en FLAC; Ecos hace sus copias con restic y las abre con FUSE; las
# Cabinas usan bubblewrap, pasta y un bus privado, y git para bajar el Homebrew de cada una donde
# la base no lo trae (ARM); la Cuarentena, QEMU (solo el motor, sin
# ventanas ni servicios), la auditoría del núcleo y nftables. Bazzite ya trae casi todo.
if [[ -z "${ROOT}" ]]; then
    faltan=()
    for paquete in flac restic fuse3 bubblewrap passt dbus-daemon git-core libei kpipewire audit iproute nftables \
        python3-dbus python3-gobject-base python3-pillow python3-cryptography "qemu-system-$(uname -m | sed 's/x86_64/x86/')-core"; do
        rpm -q "${paquete}" >/dev/null 2>&1 || faltan+=("${paquete}")
    done
    if ((${#faltan[@]} > 0)); then
        dnf5 install -y --setopt=install_weak_deps=False "${faltan[@]}"
    fi
fi

# El estudio: Ardour (grabar y mezclar), Guitarix (el amplificador), plugins LV2 para la
# mezcla y qpwgraph (las conexiones de audio y MIDI). Hablan con PipeWire por JACK, así que
# suenan junto a lo demás. realtime-tests trae cyclictest, que usa la prueba de sonido; la
# prueba y el Modo Estudio leen a PipeWire con pw-top, pw-dump y pw-metadata.
if [[ -z "${ROOT}" ]]; then
    faltan=()
    for paquete in ardour9 guitarix lv2-guitarix-plugins lsp-plugins-lv2 lv2-x42-plugins lv2-calf-plugins qpwgraph \
        realtime-tests pipewire-utils pipewire-jack-audio-connection-kit tuned-ppd alsa-utils skopeo vulkan-loader mesa-vulkan-drivers; do
        rpm -q "${paquete}" >/dev/null 2>&1 || faltan+=("${paquete}")
    done
    if ((${#faltan[@]} > 0)); then
        dnf5 install -y --setopt=install_weak_deps=False "${faltan[@]}"
    fi
fi

# Los temas (Lino y cuero…): Kvantum dibuja los botones, las listas y los menús de las apps.
if [[ -z "${ROOT}" ]] && ! rpm -q kvantum >/dev/null 2>&1; then
    dnf5 install -y --setopt=install_weak_deps=False kvantum
fi

# Una Mac con chip T2 (solo la variante andromeda; ver el paso 81): los plugins con los que se
# corrige el sonido de sus bocinas. 7zip abre la descarga de Apple donde viene el firmware del Wi-Fi.
if [[ -z "${ROOT}" && "${IMAGE_NAME:-}" == andromeda ]]; then
    faltan=()
    for paquete in pipewire-module-filter-chain-lv2 lv2-bankstown lsp-plugins-lv2 7zip; do
        rpm -q "${paquete}" >/dev/null 2>&1 || faltan+=("${paquete}")
    done
    if ((${#faltan[@]} > 0)); then
        dnf5 install -y --setopt=install_weak_deps=False "${faltan[@]}"
    fi
fi
