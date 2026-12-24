#!/usr/bin/env bash
# compila.sh CABECERAS DESTINO — hace los controladores para Mac con chip T2.
#
#   CABECERAS  el paquete kernel-devel del núcleo que los va a cargar (/usr/src/kernels/VERSIÓN)
#   DESTINO    donde quedan los .ko y «orden», la lista de cómo se cargan
#
# Sirve igual para el núcleo de la imagen y para el del instalador (iso/remaster.sh). Pide gcc,
# make y elfutils-libelf-devel.
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
cabeceras="$1"
destino="$2"
obra="$(mktemp -d)"
trap 'rm -rf "${obra}"' EXIT

# Primero los que atienden cada aparato y al final el puente con el T2: en cuanto el puente se
# abre aparecen el teclado y los demás, y se quedan con el primer controlador que los reconozca.
#
# «temprano» va en el initramfs: con eso ya se puede escribir la contraseña del disco. El resto
# («completo») se carga con el sistema.
orden=(
    "temprano t2hid"
    "temprano t2_trackpad_actuator"
    "temprano t2_precision_trackpad"
    "temprano t2touchbar_bl"
    "temprano t2touchbar_kbd"
    "temprano apple-t2-bridge"
    "temprano apple-t2-vhci-hcd"
    "temprano t2smc"
    "completo t2sbs"
    "completo t2smp"
    "completo t2gmux"
    "completo t2mfi_fastcharge"
    "completo snd-apple-t2"
)

cp -R "${aqui}/kait2en/modules/." "${obra}/"
for modulo in apple-t2-bridge t2touchbar t2_precision_trackpad t2_trackpad_actuator t2smc t2sbs t2smp t2gmux t2mfi_fastcharge; do
    # El ruido de cada archivo solo interesa si algo falla.
    if ! make -C "${cabeceras}" "M=${obra}/${modulo}" "KCFLAGS=-ffile-prefix-map=${obra}=." -j"$(nproc)" modules >"${obra}/registro" 2>&1; then
        cat "${obra}/registro" >&2
        echo "No compiló ${modulo} para $(basename "${cabeceras}"). Ver build_files/mac/traer.sh" >&2
        exit 1
    fi
done

mkdir -p "${destino}"
for renglon in "${orden[@]}"; do
    nombre="${renglon#* }"
    hecho="$(find "${obra}" -name "${nombre}.ko")"
    [[ -s "${hecho}" ]]
    strip --strip-debug "${hecho}"
    install -m 0644 "${hecho}" "${destino}/${nombre}.ko"
    # Los que pide y son del núcleo; los nuestros ya van en orden.
    pide="$(modinfo -F depends "${hecho}" | tr ',' '\n' | grep -vxF -e apple-t2-bridge -e '' | paste -sd' ' || true)"
    echo "${renglon}${pide:+ ${pide}}"
done >"${destino}/orden"
