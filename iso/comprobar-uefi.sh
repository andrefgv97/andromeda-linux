#!/usr/bin/env bash
# Andromeda Linux — comprueba, sin arrancarla, que una ISO arranca por UEFI.
#
#   iso/comprobar-uefi.sh <archivo.iso> <x86_64|aarch64> [etiqueta-de-volumen] [argumentos]
#
# Hay dos maneras de arrancar una ISO por UEFI, y las dos tienen que funcionar:
#
#   Como CD o DVD   El firmware lee el catálogo El Torito y su entrada UEFI.
#   Como unidad USB o disco (así la conecta Andromeda Capsule)
#                   El firmware busca una partición de sistema EFI en la tabla de
#                   particiones (GPT o MBR) que va al principio de la ISO.
#
# Para cada una revisa que la imagen de arranque sea un FAT con el cargador de la
# arquitectura (BOOTX64.EFI o BOOTAA64.EFI, un programa EFI para esa máquina). En la
# partición EFI, además, que su menú (grub.cfg) busque esta ISO por su etiqueta:
# al arrancar desde ahí, GRUB lee el menú de la propia partición. Al arrancar como
# CD, GRUB lee /EFI/BOOT/grub.cfg de la ISO, que revisa iso/remaster.sh. Si se le dan
# argumentos de arranque, exige que ese menú los lleve en todas sus opciones.
#
# Necesita xorriso 1.5.4 o posterior y mtools.
set -euo pipefail

iso="${1:?uso: comprobar-uefi.sh <archivo.iso> <x86_64|aarch64> [etiqueta-de-volumen]}"
arq="${2:?uso: comprobar-uefi.sh <archivo.iso> <x86_64|aarch64> [etiqueta-de-volumen]}"
etiqueta="${3:-}"
argumentos="${4:-}"

falla() {
    echo "::error::UEFI: $*" >&2
    exit 1
}

# maquina: el tipo de máquina de la cabecera PE, tal como va escrito en el archivo
# (dos bytes, el menos significativo primero): 0x8664 y 0xAA64.
case "${arq}" in
    x86_64) cargador=BOOTX64.EFI maquina=6486 ;;
    aarch64) cargador=BOOTAA64.EFI maquina=64aa ;;
    *) falla "arquitectura sin arranque UEFI previsto: ${arq}" ;;
esac
[[ -s "${iso}" ]] || falla "no existe ${iso}"
for herramienta in xorriso mdir mcopy mtype od; do
    command -v "${herramienta}" >/dev/null || falla "falta ${herramienta}"
done

# Las imágenes de arranque traen geometrías que mtools no conoce; no son errores.
export MTOOLS_SKIP_CHECK=1
temporal="$(mktemp -d)"
trap 'rm -rf "${temporal}"' EXIT

echo "Arranque de la ISO (catálogo El Torito y tabla de particiones):"
xorriso -indev "${iso}" -report_el_torito plain -report_system_area plain 2>/dev/null |
    sed 's/^/    /'

# Copia aparte cada imagen de arranque: las de El Torito y las particiones EFI.
if ! xorriso -osirrox on -indev "${iso}" -extract_boot_images "${temporal}/arranque" \
    >"${temporal}/xorriso.log" 2>&1; then
    sed 's/^/    /' "${temporal}/xorriso.log"
    falla "xorriso no pudo leer las imágenes de arranque (hace falta xorriso 1.5.4 o posterior)"
fi

# El cargador es un programa PE: «MZ», en el byte 60 dónde empieza la cabecera
# «PE\0\0» y, justo después, el tipo de máquina.
bytes() { od -A n -t x1 -j "$2" -N "$3" "$1" | tr -d ' \n'; }
es_programa_efi() {
    local archivo="$1" b pe
    [[ "$(bytes "${archivo}" 0 2)" == "4d5a" ]] || return 1
    b="$(bytes "${archivo}" 60 4)"
    [[ ${#b} == 8 ]] || return 1
    pe=$((16#${b:6:2}${b:4:2}${b:2:2}${b:0:2}))
    [[ "$(bytes "${archivo}" "${pe}" 4)" == "50450000" ]] || return 1
    [[ "$(bytes "${archivo}" $((pe + 4)) 2)" == "${maquina}" ]]
}

# Revisa una imagen FAT de arranque. Escribe en pantalla lo que encontró; el estado
# de salida dice si sirve. Con «menu», exige además que su grub.cfg busque esta ISO.
revisar_imagen() {
    local imagen="$1" con_menu="$2" nombre lista ruta menu
    nombre="$(basename "${imagen}")"
    if ! lista="$(mdir -/ -b -i "${imagen}" ::/EFI/BOOT 2>/dev/null)"; then
        echo "    ${nombre}: no es un FAT con /EFI/BOOT"
        return 1
    fi
    ruta="$(grep -i "/EFI/BOOT/${cargador}\$" <<<"${lista}" | head -n 1 || true)"
    if [[ -z "${ruta}" ]]; then
        echo "    ${nombre}: le falta ${cargador}"
        return 1
    fi
    rm -f "${temporal}/cargador.efi"
    mcopy -n -i "${imagen}" "${ruta}" "${temporal}/cargador.efi" 2>/dev/null || true
    if [[ ! -s "${temporal}/cargador.efi" ]] || ! es_programa_efi "${temporal}/cargador.efi"; then
        echo "    ${nombre}: ${cargador} no es un programa EFI para ${arq}"
        return 1
    fi
    if [[ "${con_menu}" == menu && -n "${etiqueta}" ]]; then
        menu="$(mtype -i "${imagen}" ::/EFI/BOOT/grub.cfg 2>/dev/null || true)"
        if ! grep -qF -- "${etiqueta}" <<<"${menu}"; then
            echo "    ${nombre}: su grub.cfg no busca la etiqueta ${etiqueta}"
            return 1
        fi
        if [[ -n "${argumentos}" ]] &&
            ! awk -v a=" ${argumentos}" '$1 ~ /^linux(efi)?$/ { n++; con += index($0, a) > 0 } END { exit !(n && n == con) }' <<<"${menu}"; then
            echo "    ${nombre}: a su grub.cfg le faltan «${argumentos}»"
            return 1
        fi
    fi
    echo "    ${nombre}: ${cargador} para ${arq}$([[ "${con_menu}" == menu && -n "${etiqueta}" ]] && echo ", menú de ${etiqueta}")"
}

echo "Imágenes de arranque UEFI:"
como_cd=0
como_disco=0
shopt -s nullglob
for imagen in "${temporal}"/arranque/eltorito_img*_uefi.img; do
    if revisar_imagen "${imagen}" cargador; then
        como_cd=1
    fi
done
for imagen in "${temporal}"/arranque/gpt_part*_efi.img "${temporal}"/arranque/mbr_part*_efi.img; do
    if revisar_imagen "${imagen}" menu; then
        como_disco=1
    fi
done
shopt -u nullglob

((como_cd)) || falla "la ISO no tiene una entrada UEFI válida en El Torito: no arrancaría como CD o DVD"
((como_disco)) || falla "la ISO no tiene una partición EFI válida: no arrancaría conectada como USB o disco (así la conecta Andromeda Capsule)"
echo "UEFI: arranca como CD o DVD y como unidad USB o disco (${arq})"
