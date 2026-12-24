#!/usr/bin/env bash
# injerta.sh INITRAMFS NÚCLEO CONTROLADORES — añade a un initramfs el teclado y el trackpad de una
# Mac con chip T2, para usarlos desde el arranque: al escribir la contraseña del disco (81-mac.sh) y
# dentro del instalador (iso/remaster.sh). CONTROLADORES es lo que deja compila.sh.
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
initramfs="$1"
nucleo="$2"
controladores="$3"
propios="usr/lib/modules/${nucleo}/andromeda-mac"
unidad=andromeda-mac-temprano.service
unidades=usr/lib/systemd/system

aparte="$(mktemp -d)"
trap 'rm -rf "${aparte}"' EXIT
mkdir -p "${aparte}/${propios}" "${aparte}/usr/libexec" "${aparte}/${unidades}/sysinit.target.wants"
cp "${controladores}/orden" "${aparte}/${propios}/"
while read -r cuando nombre _; do
    [[ "${cuando}" != temprano ]] || cp "${controladores}/${nombre}.ko" "${aparte}/${propios}/"
done <"${controladores}/orden"
install -m 0755 "${aqui}/sistema/usr/libexec/andromeda-mac-controladores" "${aparte}/usr/libexec/"
install -m 0644 "${aqui}/sistema/${unidades}/${unidad}" "${aparte}/${unidades}/"
ln -s "../${unidad}" "${aparte}/${unidades}/sysinit.target.wants/${unidad}"
chmod -R u=rwX,go=rX "${aparte}"
ROOT="${aparte}" python3 -B "${aqui}/../injertar.py" "${initramfs}" "${propios}" usr/libexec/andromeda-mac-controladores \
    "${unidades}/${unidad}" "${unidades}/sysinit.target.wants/${unidad}"
