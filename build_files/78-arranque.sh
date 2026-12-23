#!/usr/bin/env bash
# Paso 78 — la pantalla de arranque: el disco-galaxia gira a 33⅓ mientras el equipo enciende.
#
# Plymouth la pinta desde el initramfs, antes de abrir el disco, así que el tema tiene que ir
# también ahí. No se rehace con dracut: se le añade al final (ver injertar.py).
set -xeuo pipefail

CTX="${CTX:-/ctx}"
ROOT="${ROOT:-}"

# De fábrica; quien quiera otro tema lo pone en /etc/plymouth/plymouthd.conf, como siempre.
defecto="${ROOT}/usr/share/plymouth/plymouthd.defaults"
sed -i 's/^Theme=.*/Theme=andromeda/' "${defecto}"
grep -qx 'Theme=andromeda' "${defecto}"

if [[ -n "${ROOT}" ]]; then
    exit 0
fi

# Las letras de los avisos y de la contraseña del disco. En el sistema las encuentra por su
# nombre; en el initramfs, Plymouth busca siempre este archivo.
aparte="$(mktemp -d)"
mkdir -p "${aparte}/usr/share/fonts/andromeda" "${aparte}/usr/share/plymouth/themes"
cp -a /usr/share/fonts/andromeda/Tomorrow-Regular.ttf "${aparte}/usr/share/fonts/andromeda/"
ln -s /usr/share/fonts/andromeda/Tomorrow-Regular.ttf "${aparte}/usr/share/fonts/Plymouth.ttf"
cp -a "${defecto}" "${aparte}/usr/share/plymouth/"
cp -a /usr/share/plymouth/themes/andromeda "${aparte}/usr/share/plymouth/themes/"

initramfs="$(find /usr/lib/modules -mindepth 2 -maxdepth 2 -name initramfs.img)"
[[ "$(wc -l <<<"${initramfs}")" -eq 1 ]]
ROOT="${aparte}" python3 "${CTX}/injertar.py" "${initramfs}" usr/share/fonts/andromeda usr/share/fonts/Plymouth.ttf \
    usr/share/plymouth/plymouthd.defaults usr/share/plymouth/themes/andromeda
rm -rf "${aparte}"
