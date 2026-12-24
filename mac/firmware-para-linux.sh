#!/bin/bash
# Andromeda Linux — en macOS, antes de instalar: aparta el firmware del Wi-Fi de esta Mac.
#
# El Wi-Fi y el Bluetooth de una Mac necesitan un firmware que es de Apple. Andromeda no lo puede
# repartir, pero ya está en tu Mac: este guion copia esos archivos, y nada más, a la partición EFI
# (la del arranque). Andromeda los encuentra ahí y el Wi-Fi funciona desde el primer arranque.
#
#   bash firmware-para-linux.sh             a la partición EFI; pide la contraseña de tu Mac
#   bash firmware-para-linux.sh CARPETA     a una carpeta, por ejemplo una memoria USB. Después, en
#                                           Andromeda: andromeda mac wifi ARCHIVO
#
# Si vas a borrar macOS por completo, usa una memoria: la partición EFI se borra con él.
# Está escrito para el bash de macOS, que es de 2007.
#
# SPDX-FileCopyrightText: 2026 Andromeda Linux
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail

origen=/usr/share/firmware
paquete=andromeda-firmware.tar.gz
destino="${1:-}"

if [ "$(uname -s)" != Darwin ] || [ ! -d "${origen}/wifi" ]; then
    echo "Este guion se corre en macOS, en la Mac donde vas a instalar Andromeda." >&2
    exit 1
fi

temporal="$(mktemp -d)"
trap 'rm -rf "${temporal}"' EXIT

# Solo los chips que usan las Mac con T2. Con -h se copia el archivo y no el enlace: hay decenas.
cd "${origen}"
shopt -s nullglob
piezas=(wifi/C-4355__s-C1 wifi/C-4364__s-B2 wifi/C-4364__s-B3 wifi/C-4377__s-B3 bluetooth/BCM4377*)
hay=()
for pieza in "${piezas[@]}"; do
    if [ -e "${pieza}" ]; then
        hay+=("${pieza}")
    fi
done
if [ "${#hay[@]}" -eq 0 ]; then
    echo "Este macOS no trae el firmware de una Mac con chip T2." >&2
    exit 1
fi
tar -czhf "${temporal}/${paquete}" "${hay[@]}"

if [ -n "${destino}" ]; then
    cp "${temporal}/${paquete}" "${destino}/"
    echo "Listo: ${destino%/}/${paquete}"
    echo "En Andromeda, abre la terminal y escribe: andromeda mac wifi «ese archivo»"
    exit 0
fi

efi="$(diskutil list internal physical | awk '$2 == "EFI" { print $NF; exit }')"
if [ -z "${efi}" ]; then
    echo "No encontré la partición EFI. Conecta una memoria USB y usa: bash $0 /Volumes/NOMBRE" >&2
    exit 1
fi
echo "Voy a copiar el firmware del Wi-Fi a la partición EFI (${efi}). macOS pide tu contraseña:"
sudo diskutil mount "${efi}" >/dev/null
punto="$(diskutil info "${efi}" | sed -n 's/^ *Mount Point: *//p')"
soltar() { sudo diskutil unmount "${efi}" >/dev/null 2>&1 || true; }
trap 'soltar; rm -rf "${temporal}"' EXIT
if [ -z "${punto}" ]; then
    echo "No se pudo abrir la partición EFI." >&2
    exit 1
fi
sudo cp "${temporal}/${paquete}" "${punto}/"
sync
echo "Listo. Ya puedes instalar Andromeda: el Wi-Fi va a funcionar desde el primer arranque."
