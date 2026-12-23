#!/usr/bin/env bash
# Andromeda Linux — arranca una ISO por UEFI en una máquina virtual hasta que empieza
# a cargar Linux. No instala nada: es la prueba rápida para ARM, donde GitHub no
# ofrece virtualización (KVM) y la máquina se emula, mucho más lenta. En Intel/AMD,
# iso/test/run-qemu-test.sh hace la prueba completa.
#
#   iso/test/probar-arranque-uefi.sh <archivo.iso> [carpeta-de-trabajo]
#
# La máquina imita a Andromeda Capsule: UEFI sin arranque seguro y la ISO conectada
# como unidad USB. Todo lo que muestran el firmware, GRUB y Linux sale por el puerto
# serie; la prueba lo va leyendo:
#
#   pasa   cuando Linux empieza a arrancar («EFI stub: Booting Linux Kernel»,
#          «Linux version …»). Para entonces el firmware encontró la ISO, arrancó
#          su cargador y GRUB cargó el núcleo con el menú de esta ISO.
#   falla  si el firmware no encuentra con qué arrancar, si GRUB no puede cargar el
#          núcleo o cae a su consola, o si se acaba el tiempo.
#
# Necesita xorriso y, según la ISO, qemu-system-aarch64 + qemu-efi-aarch64 o
# qemu-system-x86 + ovmf.
#
# Variables opcionales:
#   PRUEBA_UEFI_ESPERA   segundos como máximo (1500 emulando, 300 con KVM)
#   PRUEBA_UEFI_ARQ      x86_64 o aarch64, si el nombre de la ISO no lo dice
set -euo pipefail

iso="$(realpath "${1:?uso: probar-arranque-uefi.sh <archivo.iso> [carpeta-de-trabajo]}")"
trabajo="$(realpath -m "${2:-${iso%.iso}-arranque-uefi}")"

falla() {
    echo "::error::$*" >&2
    exit 1
}
[[ -s "${iso}" ]] || falla "no existe ${iso}"

arq="${PRUEBA_UEFI_ARQ:-}"
if [[ -z "${arq}" ]]; then
    case "${iso}" in
        *aarch64*.iso) arq=aarch64 ;;
        *x86_64*.iso) arq=x86_64 ;;
        *)
            command -v xorriso >/dev/null || falla "falta xorriso"
            if [[ -n "$(xorriso -indev "${iso}" -find /EFI/BOOT -name 'BOOTAA64.EFI' 2>/dev/null)" ]]; then
                arq=aarch64
            else
                arq=x86_64
            fi
            ;;
    esac
fi

mkdir -p "${trabajo}"
serie="${trabajo}/puerto-serie.log"
rm -f "${serie}"

# ── La máquina ───────────────────────────────────────────────────────────────
codigo=""
variables=""
elegir_firmware() {
    local par c v
    for par in "$@"; do
        c="${par%%|*}"
        v="${par#*|}"
        if [[ -s "${c}" && -s "${v}" ]]; then
            codigo="${c}"
            variables="${v}"
            return 0
        fi
    done
    return 1
}

kvm=0
if [[ "$(uname -m)" == "${arq}" && -r /dev/kvm && -w /dev/kvm ]]; then
    kvm=1
fi

case "${arq}" in
    aarch64)
        qemu="qemu-system-aarch64"
        elegir_firmware \
            "/usr/share/AAVMF/AAVMF_CODE.no-secboot.fd|/usr/share/AAVMF/AAVMF_VARS.fd" \
            "/usr/share/AAVMF/AAVMF_CODE.fd|/usr/share/AAVMF/AAVMF_VARS.fd" \
            "/usr/share/edk2/aarch64/QEMU_EFI-pflash.raw|/usr/share/edk2/aarch64/vars-template-pflash.raw" ||
            falla "no encontré el firmware UEFI para ARM (paquete qemu-efi-aarch64)"
        # Emulando, un Cortex-A72 (ARMv8.0, lo mínimo de Fedora): con «-cpu max», QEMU
        # emula la autenticación de punteros, y el firmware, GRUB y Linux la usan en
        # cada función; así la máquina se arrastra y no pasa del aviso del firmware.
        if ((kvm)); then
            maquina=(-machine virt -accel kvm -cpu host)
        else
            maquina=(-machine virt -accel "tcg,thread=multi" -cpu cortex-a72)
        fi
        ;;
    x86_64)
        qemu="qemu-system-x86_64"
        elegir_firmware \
            "/usr/share/OVMF/OVMF_CODE_4M.fd|/usr/share/OVMF/OVMF_VARS_4M.fd" \
            "/usr/share/OVMF/OVMF_CODE.fd|/usr/share/OVMF/OVMF_VARS.fd" \
            "/usr/share/edk2/ovmf/OVMF_CODE.fd|/usr/share/edk2/ovmf/OVMF_VARS.fd" ||
            falla "no encontré el firmware UEFI (paquete ovmf)"
        if ((kvm)); then
            maquina=(-machine q35 -accel kvm -cpu host)
        else
            maquina=(-machine q35 -accel tcg -cpu max)
        fi
        ;;
    *) falla "arquitectura no prevista: ${arq}" ;;
esac
command -v "${qemu}" >/dev/null || falla "falta ${qemu}"
if ((kvm)); then
    espera="${PRUEBA_UEFI_ESPERA:-300}"
    modo="con KVM"
else
    espera="${PRUEBA_UEFI_ESPERA:-1500}"
    modo="emulada, sin KVM"
fi

# El firmware guarda sus variables en una copia propia, como en una máquina nueva.
cp -f "${variables}" "${trabajo}/uefi-vars.fd"
cpus=$(($(nproc) > 4 ? 4 : $(nproc)))

echo "Máquina ${arq} (${modo}): ${cpus} procesadores, 3 GB, UEFI sin arranque seguro"
echo "  firmware: ${codigo}"
echo "  ISO como unidad USB: ${iso}"
echo "  tiempo máximo: ${espera} s"

"${qemu}" "${maquina[@]}" -smp "${cpus}" -m 3072 -nodefaults -no-reboot \
    -drive "if=pflash,format=raw,readonly=on,file=${codigo}" \
    -drive "if=pflash,format=raw,file=${trabajo}/uefi-vars.fd" \
    -display none -serial "file:${serie}" -monitor none \
    -device qemu-xhci,id=usb \
    -drive "if=none,id=instalador,format=raw,readonly=on,file=${iso}" \
    -device "usb-storage,bus=usb.0,drive=instalador,removable=on,bootindex=1" \
    >"${trabajo}/qemu.log" 2>&1 &
pid=$!
trap 'kill "${pid}" 2>/dev/null || true' EXIT

# El puerto serie trae códigos de terminal (colores, posiciones); se quitan para leerlo.
limpio() {
    sed -E 's/\x1b\[[0-9;?=]*[A-Za-z]//g; s/\x1b[()][A-Za-z0-9]//g; s/\x1b[=>]//g; s/\r/\n/g' "${serie}" 2>/dev/null |
        tr -d '\000-\010\013-\037\177' | grep -v '^[[:space:]]*$' || true
}

resultado=""
motivo=""
inicio=${SECONDS}
visto_firmware=0
visto_menu=0
siguiente_aviso=60
while ((SECONDS - inicio < espera)); do
    sleep 3
    texto="$(limpio)"
    # Cada minuto, la última línea del puerto serie: si algo se atora, se ve dónde.
    if ((SECONDS - inicio >= siguiente_aviso)); then
        echo "  [$((SECONDS - inicio)) s] … $(tail -n 1 <<<"${texto}" | cut -c1-150)"
        siguiente_aviso=$((siguiente_aviso + 60))
    fi
    if ((!visto_firmware)) && grep -qiE 'BdsDxe|UEFI|EDK II|Booting|Boot0' <<<"${texto}"; then
        visto_firmware=1
        echo "  [$((SECONDS - inicio)) s] el firmware arrancó"
    fi
    if ((!visto_menu)) && grep -qE 'Andromeda Linux' <<<"${texto}"; then
        visto_menu=1
        echo "  [$((SECONDS - inicio)) s] GRUB muestra el menú de Andromeda Linux"
    fi
    if grep -qE 'EFI stub: Booting Linux Kernel|Linux version [0-9]|Booting Linux on physical CPU' <<<"${texto}"; then
        resultado=bien
        echo "  [$((SECONDS - inicio)) s] Linux empezó a arrancar"
        break
    fi
    if grep -qE 'No bootable option|Boot Failed|Shell> |grub> |Minimal BASH-like|Press any key to continue' <<<"${texto}"; then
        resultado=mal
        motivo="$(grep -E 'failed to load|No bootable option|Boot Failed|Access Denied|Security Violation|grub> |Minimal BASH-like|Press any key to continue|error:' <<<"${texto}" | head -n 5)"
        [[ -n "${motivo}" ]] || motivo="el firmware terminó en su consola (Shell>)"
        break
    fi
    if ! kill -0 "${pid}" 2>/dev/null; then
        resultado=mal
        motivo="la máquina virtual se cerró sola"
        break
    fi
done
kill "${pid}" 2>/dev/null || true
wait "${pid}" 2>/dev/null || true
trap - EXIT

echo
echo "::group::Puerto serie (últimas líneas)"
limpio | tail -n 60
echo "::endgroup::"
if [[ -s "${trabajo}/qemu.log" ]]; then
    echo "QEMU dijo:"
    sed 's/^/    /' "${trabajo}/qemu.log" | tail -n 20
fi

case "${resultado}" in
    bien)
        if ((!visto_menu)); then
            echo "Aviso: Linux arrancó, pero no vi el menú de Andromeda Linux en el puerto serie."
        fi
        echo "UEFI: la ISO arrancó por UEFI desde USB y cargó Linux (${arq}, $((SECONDS - inicio)) s)"
        ;;
    mal)
        falla "la ISO no arrancó por UEFI (${arq}): ${motivo//$'\n'/ · }"
        ;;
    *)
        falla "la ISO no llegó a cargar Linux en ${espera} s (${arq}; firmware: $([[ ${visto_firmware} == 1 ]] && echo sí || echo no), menú: $([[ ${visto_menu} == 1 ]] && echo sí || echo no))"
        ;;
esac
