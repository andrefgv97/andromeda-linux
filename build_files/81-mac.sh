#!/usr/bin/env bash
# Paso 81 — Andromeda en una Mac con chip T2: las Intel de 2018 a 2020.
#
# Solo en la variante andromeda: esas Mac llevan gráficas de Intel y AMD, nunca de NVIDIA. En
# cualquier otro equipo nada de esto se mueve: los controladores no van en los índices del núcleo y
# los servicios ni empiezan (ver andromeda-mac-controladores).
set -xeuo pipefail

CTX="${CTX:-/ctx}"
ROOT="${ROOT:-}"

[[ "${IMAGE_NAME:-andromeda}" == andromeda ]] || exit 0

cp -a "${CTX}/mac/sistema/." "${ROOT}/"
chmod 0755 "${ROOT}"/usr/{bin/andromeda-mac,libexec/andromeda-mac-{controladores,raiz}}
licencias="${ROOT}/usr/share/licenses/andromeda-mac"
mkdir -p "${licencias}"
cp "${CTX}"/mac/kait2en/{AUTHORS,LICENSE,LICENSING.md,PROCEDENCIA} "${CTX}"/mac/kait2en/LICENSES/* "${CTX}"/mac/licencias/* "${licencias}/"
if [[ -n "${ROOT}" ]]; then
    exit 0
fi

# Lo que dejó el taller: los controladores, junto a los del núcleo que los va a cargar (SELinux solo
# deja abrir los de ahí), y el sonido de cada modelo.
nucleo="$(find /usr/lib/modules -mindepth 1 -maxdepth 1 -type d -printf '%f\n')"
cp -R /run/taller/mac/nucleo "/usr/lib/modules/${nucleo}/andromeda-mac"
cp -R /run/taller/mac/raiz/. /

systemctl enable andromeda-mac.service andromeda-mac-firmware.service
systemctl --global enable andromeda-mac-saludo.service

# Al initramfs, para poder escribir la contraseña del disco: solo los del teclado y el trackpad.
bash "${CTX}/mac/injerta.sh" "/usr/lib/modules/${nucleo}/initramfs.img" "${nucleo}" /run/taller/mac/nucleo
