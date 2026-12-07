#!/usr/bin/env bash
# Andromeda Linux — sustituto de «mkefiboot» que no necesita privilegios.
#
# mkksiso llama a mkefiboot para rehacer la pequeña partición de arranque UEFI de la
# ISO con el menú ya cambiado. El de lorax 45.4 (el que trae Fedora 45) monta la
# imagen con un dispositivo «loop», y eso pide ser root de verdad; desde lorax 45.5 se
# hace con mkfs.fat y mtools, sin privilegios. Este guion hace eso mismo y solo se usa
# cuando el lorax instalado es de los anteriores (ver iso/remaster.sh).
#
#   mkefiboot [--debug] --label=ETIQUETA <carpeta EFI/BOOT> <imagen de salida>
set -euo pipefail

etiqueta="ANACONDA"
argumentos=()
for argumento in "$@"; do
    case "${argumento}" in
        --label=*) etiqueta="${argumento#--label=}" ;;
        --debug) ;;
        -*)
            echo "mkefiboot (sin root): opción no prevista: ${argumento}" >&2
            exit 2
            ;;
        *) argumentos+=("${argumento}") ;;
    esac
done
if ((${#argumentos[@]} != 2)) || [[ ! -d "${argumentos[0]}" ]]; then
    echo "uso: mkefiboot [--debug] --label=ETIQUETA <carpeta EFI/BOOT> <imagen de salida>" >&2
    exit 2
fi
carpeta="${argumentos[0]}"
salida="${argumentos[1]}"

# El mismo cálculo de tamaño que lorax: bloques de 2048 bytes y 256 de margen.
bloque=2048
total=$((256 * bloque))
while IFS= read -r -d '' entrada; do
    bytes="$(stat -L -c %s "${entrada}")"
    total=$((total + (bytes / bloque + 1) * bloque))
done < <(find "${carpeta}" -mindepth 1 -print0)

truncate -s 0 "${salida}"
truncate -s "${total}" "${salida}"
mkfs.fat -n "${etiqueta}" "${salida}" >/dev/null
mmd -i "${salida}" ::/EFI ::/EFI/BOOT
mcopy -s -m -o -i "${salida}" "${carpeta}"/* ::/EFI/BOOT/
