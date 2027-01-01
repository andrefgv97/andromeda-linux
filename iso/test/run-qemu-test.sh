#!/usr/bin/env bash
# Andromeda Linux — prueba una ISO en una máquina virtual (QEMU), sin intervención.
#
#   iso/test/run-qemu-test.sh <archivo.iso> [carpeta-de-trabajo]
#
# La máquina imita a Andromeda Capsule: arranque UEFI sin arranque seguro, la ISO
# conectada como unidad USB, disco y pantalla virtio, 4 GB de memoria y sin red.
#
# Fases (PRUEBA_FASES="arranque rescate mac instalacion primer-arranque con-red"):
#   arranque         La ISO arranca sola desde su menú, pasa su comprobación interna
#                    y abre el instalador. Deja capturas de pantalla.
#   rescate          «Rescatar un sistema instalado» enseña su menú. Se ve en la pantalla
#                    de texto del instalador, que ninguna otra fase mira.
#   mac              El núcleo del instalador carga los controladores del teclado y el
#                    trackpad de una Mac con chip T2 (si la ISO los trae).
#   instalacion      Instala en un disco vacío con el kickstart de la ISO más las
#                    respuestas automáticas de iso/test/test.ks.in.
#   primer-arranque  Arranca el sistema instalado y revisa su informe.
#   con-red          Arranca otra vez el sistema instalado, ahora con internet, y
#                    corre iso/test/guest-network-checks.sh dentro: el Modo Phantom
#                    de verdad (Tor conecta, lo demás se bloquea, al apagarlo todo
#                    vuelve) y la instalación del Navegador Phantom. Si la imagen
#                    no trae el Modo Phantom, la fase solo lo anota.
#
# Necesita qemu-system-x86, ovmf, xorriso, socat, mtools, dosfstools y jq; con
# imagemagick las capturas salen en JPEG pequeño. Solo x86_64 por ahora.
set -euo pipefail

iso="$(realpath "${1:?uso: run-qemu-test.sh <archivo.iso> [carpeta-de-trabajo]}")"
trabajo="$(realpath -m "${2:-${iso%.iso}-prueba}")"
aqui="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

fases="${PRUEBA_FASES:-arranque rescate mac instalacion primer-arranque con-red}"
memoria="${PRUEBA_MEMORIA:-4096}"
cpus="${PRUEBA_CPUS:-$(($(nproc) > 4 ? 4 : $(nproc)))}"
tamano_disco="${PRUEBA_DISCO:-64G}"
espera_id="${PRUEBA_ESPERA_ID-andromeda}"
con_escritorio="${PRUEBA_CON_ESCRITORIO:-1}"
capturas_en_log="${PRUEBA_CAPTURAS_EN_LOG:-0}"

[[ "$(uname -m)" == x86_64 ]] || {
    echo "Esta prueba solo está preparada para x86_64." >&2
    exit 1
}
for herramienta in qemu-system-x86_64 qemu-img xorriso socat mcopy mkfs.vfat jq; do
    command -v "${herramienta}" >/dev/null || {
        echo "Falta ${herramienta}" >&2
        exit 1
    }
done

firmware=""
variables_firmware=""
for carpeta in /usr/share/OVMF /usr/share/edk2/ovmf; do
    if [[ -s ${carpeta}/OVMF_CODE_4M.fd && -s ${carpeta}/OVMF_VARS_4M.fd ]]; then
        firmware="${carpeta}/OVMF_CODE_4M.fd"
        variables_firmware="${carpeta}/OVMF_VARS_4M.fd"
    elif [[ -s ${carpeta}/OVMF_CODE.fd && -s ${carpeta}/OVMF_VARS.fd ]]; then
        firmware="${carpeta}/OVMF_CODE.fd"
        variables_firmware="${carpeta}/OVMF_VARS.fd"
    fi
    [[ -z ${firmware} ]] || break
done
[[ -n ${firmware} ]] || {
    echo "No encontré el firmware UEFI (paquete ovmf)." >&2
    exit 1
}

if [[ -w /dev/kvm ]]; then
    aceleracion=(-machine "q35,accel=kvm" -cpu host)
    factor=1
else
    echo "AVISO: sin KVM; la prueba va emulada y será muy lenta." >&2
    aceleracion=(-machine "q35,accel=tcg" -cpu max)
    factor=8
fi
# Las esperas se multiplican por este factor (más alto en máquinas lentas).
factor="${PRUEBA_FACTOR:-${factor}}"
esperas_arranque="${PRUEBA_ESPERAS_ARRANQUE:-150 90 90 90}"

mkdir -p "${trabajo}/capturas"
monitor="${trabajo}/monitor.sock"
disco="${trabajo}/disco.qcow2"
pid_qemu=""
red=(-nic none)
fallos=()
avisos=()
notas=()

terminar() {
    if [[ -n ${pid_qemu} ]] && kill -0 "${pid_qemu}" 2>/dev/null; then
        kill "${pid_qemu}" 2>/dev/null || true
        wait "${pid_qemu}" 2>/dev/null || true
    fi
    pid_qemu=""
}
trap terminar EXIT

orden() { printf '%s\n' "$1" | socat - "UNIX-CONNECT:${monitor}" >/dev/null 2>&1 || true; }

# Recorta el centro de la galaxia del fondo (en el 58 % del ancho y el 47 % del alto)
# de una captura sin comprimir, para ver después si se movió.
recorte_galaxia() {
    local origen="$1" destino="$2" ancho alto w h
    command -v identify >/dev/null || return 0
    read -r ancho alto < <(identify -format '%w %h\n' "${origen}" 2>/dev/null) || return 0
    w=$((alto * 40 / 100))
    h=$((alto * 20 / 100))
    convert "${origen}" -crop "${w}x${h}+$((ancho * 58 / 100 - w / 2))+$((alto * 47 / 100 - h / 2))" +repage \
        "${destino}" 2>/dev/null || true
}

# $2 = «galaxia»: además guarda el recorte de la galaxia.
captura() {
    local nombre="$1" crudo="${trabajo}/capturas/$1.ppm"
    rm -f "${crudo}"
    orden "screendump ${crudo}"
    sleep 2
    [[ -s ${crudo} ]] || return 0
    if [[ "${2:-}" == galaxia ]]; then
        recorte_galaxia "${crudo}" "${trabajo}/capturas/$1-galaxia.png"
    fi
    if command -v convert >/dev/null; then
        convert "${crudo}" -resize '1024x1024>' -quality 72 "${trabajo}/capturas/${nombre}.jpg" 2>/dev/null &&
            rm -f "${crudo}"
    fi
    echo "   captura: ${nombre}"
}

# Arranca QEMU en segundo plano. $1: nombre del registro del puerto serie; el resto,
# argumentos propios de la fase.
maquina() {
    local serie="${trabajo}/$1.log"
    shift
    rm -f "${monitor}" "${serie}"
    qemu-system-x86_64 "${aceleracion[@]}" -smp "${cpus}" -m "${memoria}" \
        -drive "if=pflash,format=raw,readonly=on,file=${firmware}" \
        -drive "if=pflash,format=raw,file=${trabajo}/uefi-vars.fd" \
        -display none -vga none -device virtio-gpu-pci \
        -device qemu-xhci,id=usb -device usb-kbd,bus=usb.0 -device usb-tablet,bus=usb.0 \
        -device virtio-rng-pci -device virtio-balloon-pci \
        "${red[@]}" -rtc base=utc \
        -serial "file:${serie}" -monitor "unix:${monitor},server,nowait" \
        "$@" >"${trabajo}/qemu.log" 2>&1 &
    pid_qemu=$!
    sleep 3
    kill -0 "${pid_qemu}" 2>/dev/null || {
        echo "QEMU no arrancó:" >&2
        cat "${trabajo}/qemu.log" >&2
        return 1
    }
}

# Texto legible de un registro del puerto serie (sin colores ni retornos de carro).
limpio() {
    tr -d '\r' <"$1" |
        sed -E 's/\x1b\[[0-9;?!>=]*[ -\/]*[@-~]//g; s/\x1b\][^\x07\x1b]*(\x07|\x1b\\)//g; s/\x1b[()][0-9A-Za-z]//g; s/\x1b[0-9=>A-Za-z]//g'
}

# Espera a que QEMU termine solo. $1: segundos como máximo.
espera_apagado() {
    local limite=$(($1 * factor)) pasado=0
    while kill -0 "${pid_qemu}" 2>/dev/null; do
        ((pasado < limite)) || return 1
        sleep 5
        pasado=$((pasado + 5))
    done
    wait "${pid_qemu}" 2>/dev/null || true
    pid_qemu=""
}

unidad_iso=(-drive "if=none,id=instalador,format=raw,readonly=on,file=${iso}"
    -device "usb-storage,bus=usb.0,drive=instalador,removable=on,bootindex=1")
unidad_disco=(-drive "if=none,id=sistema,format=qcow2,file=${disco}"
    -device "virtio-blk-pci,drive=sistema,bootindex=2")

volumen="$(blkid -s LABEL -o value "${iso}" 2>/dev/null || true)"
[[ -n ${volumen} ]] || volumen="$(xorriso -indev "${iso}" -pvd_info 2>/dev/null | sed -n 's/^Volume Id *: *//p')"
[[ -n ${volumen} ]] || {
    echo "No pude leer la etiqueta de volumen de la ISO" >&2
    exit 1
}

echo "ISO: ${iso}"
echo "Etiqueta de volumen: ${volumen}"
xorriso -osirrox on -indev "${iso}" \
    -extract /images/pxeboot/vmlinuz "${trabajo}/vmlinuz" \
    -extract /images/pxeboot/initrd.img "${trabajo}/initrd.img" \
    -extract /ks.cfg "${trabajo}/ks-de-la-iso.cfg" >/dev/null 2>&1
chmod u+rw "${trabajo}/vmlinuz" "${trabajo}/initrd.img" "${trabajo}/ks-de-la-iso.cfg"

espera_imagen="${PRUEBA_ESPERA_IMAGEN:-$(sed -n 's/^destino="\(.*\)"$/\1/p' "${trabajo}/ks-de-la-iso.cfg" | head -n 1)}"
espera_digest="${PRUEBA_ESPERA_DIGEST:-}"
if [[ -z ${espera_digest} && -s ${iso}.json ]]; then
    espera_digest="$(jq -r '."digest-en-iso" // ""' "${iso}.json")"
fi

# ── Fase 1: la ISO arranca sola ──────────────────────────────────────────────
if [[ " ${fases} " == *" arranque "* ]]; then
    echo
    echo "── Fase «arranque»: la ISO arranca como unidad USB"
    cp -f "${variables_firmware}" "${trabajo}/uefi-vars.fd"
    rm -f "${disco}"
    qemu-img create -q -f qcow2 "${disco}" "${tamano_disco}"
    maquina serie-arranque "${unidad_iso[@]}" "${unidad_disco[@]}"

    sleep $((15 * factor))
    captura 01-menu-de-arranque
    orden "sendkey ret" # la opción por omisión: comprobar la ISO e instalar
    transcurrido=0
    for espera in ${esperas_arranque}; do
        sleep $((espera * factor))
        transcurrido=$((transcurrido + espera))
        kill -0 "${pid_qemu}" 2>/dev/null || break
        captura "02-instalador-a-los-${transcurrido}-s"
    done
    if kill -0 "${pid_qemu}" 2>/dev/null; then
        orden "sendkey alt-c" # «Continue» en la pantalla de idioma
        sleep $((30 * factor))
        captura 03-resumen-del-instalador
    else
        fallos+=("arranque: la máquina virtual se apagó antes de abrir el instalador")
    fi
    terminar
fi

# ── Fase 1 y cuarto: el modo de rescate ──────────────────────────────────────
if [[ " ${fases} " == *" rescate "* ]]; then
    echo
    echo "── Fase «rescate»: «Rescatar un sistema instalado» enseña su menú"
    xorriso -osirrox on -indev "${iso}" -extract /EFI/BOOT/grub.cfg "${trabajo}/grub.cfg" >/dev/null 2>&1
    argumentos="$(awk '$1 ~ /^linux/ && / inst\.rescue / { $1 = $2 = ""; print; exit }' "${trabajo}/grub.cfg")"
    [[ -n ${argumentos} ]] || fallos+=("rescate: el menú de la ISO no trae esa opción")
    # Un servicio de la prueba (entra por el firmware, sin tocar la ISO) avisa cuando el menú está
    # escrito en la primera pantalla.
    credencial() { printf 'type=11,value=io.systemd.credential.binary:%s=%s' "$1" "$(base64 -w0)"; }
    vigia="$(credencial systemd.extra-unit.andromeda-prueba-rescate.service <<'UNIDAD'
[Unit]
DefaultDependencies=no
ConditionPathExists=!/etc/initrd-release
After=sysinit.target
[Service]
ExecStart=/bin/sh -c 'until grep -aq "3) Skip to shell" /dev/vcs1; do sleep 2; done; echo ANDROMEDA-PRUEBA-RESCATE-A-LA-VISTA >/dev/ttyS0'
UNIDAD
)"
    llamada="$(printf '[Unit]\nWants=andromeda-prueba-rescate.service\n' | credencial systemd.unit-dropin.sysinit.target)"
    cp -f "${variables_firmware}" "${trabajo}/uefi-vars.fd"
    maquina serie-rescate "${unidad_iso[@]}" -kernel "${trabajo}/vmlinuz" -initrd "${trabajo}/initrd.img" \
        -append "${argumentos}" -smbios "${vigia}" -smbios "${llamada}"
    pasado=0
    until grep -aq ANDROMEDA-PRUEBA-RESCATE-A-LA-VISTA "${trabajo}/serie-rescate.log" 2>/dev/null || ((pasado >= 240 * factor)); do
        sleep 3
        pasado=$((pasado + 3))
    done
    captura 04-modo-de-rescate
    terminar
    if ((pasado < 240 * factor)); then
        echo "   el menú de rescate se ve a los ${pasado} s"
    else
        fallos+=("rescate: su menú no se vio en 4 minutos (captura 04-modo-de-rescate)")
    fi
fi

# ── Fase 1 y media: como en una Mac con chip T2 ──────────────────────────────
if [[ " ${fases} " == *" mac "* ]] && grep -qa andromeda-mac-temprano.service "${trabajo}/initrd.img"; then
    echo
    echo "── Fase «mac»: el instalador, con los controladores de una Mac con chip T2"
    cp -f "${variables_firmware}" "${trabajo}/uefi-vars.fd"
    maquina serie-mac -kernel "${trabajo}/vmlinuz" -initrd "${trabajo}/initrd.img" \
        -append "andromeda.mac=1 systemd.journald.forward_to_console=1 systemd.log_target=journal-or-kmsg rd.timeout=5 console=ttyS0,115200"
    pasado=0
    until grep -aq 'Finished.*andromeda-mac-temprano' "${trabajo}/serie-mac.log" 2>/dev/null || ((pasado >= 90 * factor)); do
        sleep 3
        pasado=$((pasado + 3))
    done
    sleep 5
    terminar
    cargados="$(limpio "${trabajo}/serie-mac.log" | sed -n 's/.*andromeda-mac-controladores\[[0-9]*\]: //p' | paste -sd' ')"
    echo "   cargaron: ${cargados:-ninguno}"
    for nombre in t2hid t2_precision_trackpad apple-t2-bridge apple-t2-vhci-hcd; do
        [[ " ${cargados} " == *" ${nombre} "* ]] || fallos+=("mac: el instalador no cargó ${nombre}")
    done
    if queja="$(grep -aE 'Unknown symbol|disagrees about version|Kernel panic' "${trabajo}/serie-mac.log" | head -n 2)"; then
        fallos+=("mac: ${queja}")
    fi
fi

# ── Fase 2: instalación desatendida ──────────────────────────────────────────
if [[ " ${fases} " == *" instalacion "* ]]; then
    echo
    echo "── Fase «instalacion»: instala en un disco vacío, sin red"
    cat "${trabajo}/ks-de-la-iso.cfg" "${aqui}/test.ks.in" >"${trabajo}/ks-de-prueba.cfg"
    rm -f "${trabajo}/ks.img" "${disco}"
    truncate -s 16M "${trabajo}/ks.img"
    mkfs.vfat -n ANDROTEST "${trabajo}/ks.img" >/dev/null
    mcopy -i "${trabajo}/ks.img" "${trabajo}/ks-de-prueba.cfg" ::/ks.cfg
    qemu-img create -q -f qcow2 "${disco}" "${tamano_disco}"
    cp -f "${variables_firmware}" "${trabajo}/uefi-vars.fd"

    inicio=${SECONDS}
    maquina serie-instalacion "${unidad_iso[@]}" "${unidad_disco[@]}" \
        -drive "if=none,id=respuestas,format=raw,readonly=on,file=${trabajo}/ks.img" \
        -device "usb-storage,bus=usb.0,drive=respuestas" \
        -kernel "${trabajo}/vmlinuz" -initrd "${trabajo}/initrd.img" \
        -append "inst.stage2=hd:LABEL=${volumen} inst.ks=hd:LABEL=ANDROTEST:/ks.cfg inst.cmdline inst.updates=hd:LABEL=${volumen}:/andromeda.img console=ttyS0,115200"

    if espera_apagado $((60 * 60)); then
        echo "   la instalación terminó y apagó la máquina en $(((SECONDS - inicio) / 60)) min"
    else
        fallos+=("instalacion: no terminó en una hora")
        captura 04-instalacion-atascada
        terminar
    fi
    if ! bash "${aqui}/comprobar-selinux-instalador.sh" "${trabajo}/serie-instalacion.log"; then
        fallos+=("instalacion: revisar el contexto SELinux de systemd, core_pattern y ld.so.cache")
    fi
    echo "::group::Registro del instalador"
    # Lo que dijo el instalador (sin el arranque ni el apagado) y los guiones de Andromeda.
    limpio "${trabajo}/serie-instalacion.log" |
        grep -vE '^\[ *[0-9]+\.[0-9]+\] |^\[  OK  \]|^ +(Starting|Stopping|Unmounting|Mounting|Deactivating|Activating) ' |
        grep -aE 'anaconda|Anaconda|ANDROMEDA|Andromeda|rror|ostree|[Dd]eploy|[Ii]nstal|[Cc]onfigur|[Pp]ost|kickstart|Kickstart|storage|Storage|boot ?loader|[Uu]suario|user' |
        tail -n "${PRUEBA_LINEAS_REGISTRO:-150}"
    echo "::endgroup::"
    usado="$(qemu-img info --output=json "${disco}" | jq -r '."actual-size"')"
    echo "   disco instalado: $((usado / 1024 / 1024)) MB ocupados"
    ((usado > 1024 * 1024 * 1024)) || fallos+=("instalacion: el disco quedó casi vacío")
fi

# ── Fase 3: primer arranque del sistema instalado ────────────────────────────
if [[ " ${fases} " == *" primer-arranque "* && ${#fallos[@]} -eq 0 ]]; then
    echo
    echo "── Fase «primer-arranque»: arranca el sistema instalado"
    [[ -s ${trabajo}/uefi-vars.fd && -s ${disco} ]] || {
        echo "Falta el disco instalado (fase «instalacion»)" >&2
        exit 1
    }
    serie="${trabajo}/serie-primer-arranque.log"
    maquina serie-primer-arranque "${unidad_disco[@]}"

    limite=$((25 * 60 * factor))
    pasado=0
    listo=0
    while kill -0 "${pid_qemu}" 2>/dev/null && ((pasado < limite)); do
        if grep -aq "=== ANDROMEDA-PRUEBA FIN ===" "${serie}" 2>/dev/null; then
            listo=1
            break
        fi
        sleep 5
        pasado=$((pasado + 5))
    done
    if ((listo)); then
        echo "   informe recibido a los $((pasado / 60)) min $((pasado % 60)) s"
        sleep 12
        captura 05-sistema-instalado
        espera_apagado 180 || terminar
    else
        if kill -0 "${pid_qemu}" 2>/dev/null; then
            fallos+=("primer-arranque: el sistema instalado no dio su informe en $((limite / 60)) min")
            captura 05-sistema-atascado
        else
            fallos+=("primer-arranque: la máquina virtual se apagó a los ${pasado} s sin dar su informe")
        fi
        terminar
        echo "::group::Arranque del sistema instalado (final del puerto serie)"
        limpio "${serie}" | tail -n 150
        echo "--- qemu:"
        cat "${trabajo}/qemu.log"
        echo "::endgroup::"
    fi

    informe="${trabajo}/informe.txt"
    # La consola antepone a veces la hora del núcleo y el nombre del programa.
    limpio "${serie}" | sed -E 's/^(\[ *[0-9]+\.[0-9]+\] )?([A-Za-z0-9_.@-]+\[[0-9]+\]: )?//' |
        awk '/=== ANDROMEDA-PRUEBA INICIO ===/{buf=""} {buf=buf $0 "\n"} /=== ANDROMEDA-PRUEBA FIN ===/{ultimo=buf} END{printf "%s", ultimo}' >"${informe}"
    echo "::group::Informe del sistema instalado"
    cat "${informe}"
    echo "::endgroup::"

    if [[ -s ${informe} ]]; then
        dato() { sed -n "s/^.*$1//p" "${informe}" | head -n 1; }
        estado="$(dato 'estado_sistema=')"
        id_sistema="$(dato 'os-release: ID=' | tr -d '"')"
        json="$(dato 'bootc_json: ')"
        imagen="$(jq -r '.status.booted.image.image.image // ""' <<<"${json}" 2>/dev/null || true)"
        transporte="$(jq -r '.status.booted.image.image.transport // ""' <<<"${json}" 2>/dev/null || true)"
        digest="$(jq -r '.status.booted.image.imageDigest // ""' <<<"${json}" 2>/dev/null || true)"
        cmdline="$(dato 'cmdline: ')"

        [[ -z ${espera_id} || ${id_sistema} == "${espera_id}" ]] ||
            fallos+=("el sistema instalado se identifica como «${id_sistema}» y debería ser «${espera_id}»")
        [[ ${imagen} == "${espera_imagen}" && ${transporte} == registry ]] ||
            fallos+=("el sistema instalado sigue «${transporte}:${imagen}» y debería seguir «registry:${espera_imagen}»")
        if [[ ${PRUEBA_FIRMA:-0} == 1 ]]; then
            jq -e '.status.booted.image.image.signature == "containerPolicy"' <<<"${json}" >/dev/null ||
                fallos+=("el sistema instalado no exige la política de firmas de contenedores")
        fi
        if [[ -n ${espera_digest} && ${digest} != "${espera_digest}" ]]; then
            fallos+=("el sistema instalado tiene el digest ${digest} y la ISO lleva ${espera_digest}")
        fi
        [[ "$(dato 'selinux: ')" == Enforcing ]] || fallos+=("SELinux no está en modo estricto")
        [[ $(dato 'contexto_nombre=') =~ ^(hostname_etc_t|ausente)$ ]] ||
            fallos+=("primer-arranque: etiqueta del marcador del nombre de equipo incorrecta o sin verificar")
        grep -q '^usuario: uid=.*wheel' "${informe}" || fallos+=("no se creó el usuario administrador")
        if [[ ${con_escritorio} == 1 && "$(dato 'gestor_de_sesion: ')" != active ]]; then
            fallos+=("la pantalla de inicio de sesión no está activa")
        fi
        # Los argumentos de arranque que declara la imagen tienen que estar puestos.
        pedidos="$(sed -n 's/^instalacion: Andromeda: argumentos de arranque de la imagen: //p' "${informe}" | tail -n 1)"
        for argumento in ${pedidos}; do
            [[ " ${cmdline} " == *" ${argumento} "* ]] ||
                fallos+=("falta el argumento de arranque «${argumento}»")
        done
        # La compresión del disco tiene que seguir activa en el sistema instalado.
        if grep -q '^instalacion: Andromeda: opciones del disco en el arranque' "${informe}" &&
            ! grep -q '^montaje: /sysroot .*compress' "${informe}"; then
            fallos+=("el disco del sistema instalado quedó sin compresión")
        fi
        if grep -q '^unidad_fallida: systemd-remount-fs' "${informe}"; then
            fallos+=("systemd-remount-fs falla al arrancar")
        fi
        case "${estado}" in
            running) ;;
            degraded) avisos+=("el sistema arrancó con servicios fallidos: $(sed -n 's/^unidad_fallida: *\([^ ]*\).*/\1/p' "${informe}" | tr '\n' ' ')") ;;
            *) avisos+=("estado del sistema al arrancar: ${estado:-desconocido}") ;;
        esac
        denegados="$(dato 'avc_denegados=')"
        [[ ${denegados} == 0 ]] || fallos+=("SELinux en el primer arranque: ${denegados:-sin datos} denegaciones")
        if grep -q 'fallo_diario:' "${informe}"; then fallos+=("falló la lectura del diario del arranque"); fi
    else
        fallos+=("primer-arranque: no hubo informe")
    fi
fi

# ── Fase 4: el sistema instalado con internet (Modo Phantom) ─────────────────
if [[ " ${fases} " == *" con-red "* && ${#fallos[@]} -eq 0 ]]; then
    echo
    echo "── Fase «con-red»: el sistema instalado con internet (Modo Phantom)"
    [[ -s ${trabajo}/uefi-vars.fd && -s ${disco} ]] || {
        echo "Falta el disco instalado (fase «instalacion»)" >&2
        exit 1
    }
    rm -f "${trabajo}/extra.img"
    truncate -s 16M "${trabajo}/extra.img"
    mkfs.vfat -n ANDROEXTRA "${trabajo}/extra.img" >/dev/null
    mcopy -i "${trabajo}/extra.img" "${aqui}/guest-network-checks.sh" ::/pruebas.sh
    serie="${trabajo}/serie-con-red.log"
    red=(-nic "user,model=virtio-net-pci")
    maquina serie-con-red "${unidad_disco[@]}" \
        -drive "if=none,id=extra,format=raw,readonly=on,file=${trabajo}/extra.img" \
        -device "virtio-blk-pci,drive=extra"
    red=(-nic none)

    limite=$((35 * 60 * factor))
    pasado=0
    listo=0
    capturado_escritorio=0
    capturado_otra=0
    capturado_despegue=0
    while kill -0 "${pid_qemu}" 2>/dev/null && ((pasado < limite)); do
        # Despegue, la bienvenida, abierta en la primera sesión.
        if ((!capturado_despegue)) && grep -aq "=== ANDROMEDA-PRUEBA DESPEGUE ===" "${serie}" 2>/dev/null; then
            capturado_despegue=1
            sleep 2
            captura 07-despegue
        fi
        # El sistema avisa cuando el escritorio de la sesión automática ya cargó.
        if ((!capturado_escritorio)) && grep -aq "=== ANDROMEDA-PRUEBA ESCRITORIO LISTO ===" "${serie}" 2>/dev/null; then
            capturado_escritorio=1
            sleep 2
            captura 07-escritorio galaxia
        fi
        if ((!capturado_otra)) && grep -aq "=== ANDROMEDA-PRUEBA ESCRITORIO OTRA ===" "${serie}" 2>/dev/null; then
            capturado_otra=1
            captura 08-escritorio-20-s-despues galaxia
        fi
        if grep -aq "=== ANDROMEDA-PRUEBA EXTRA FIN ===" "${serie}" 2>/dev/null; then
            listo=1
            break
        fi
        sleep 5
        pasado=$((pasado + 5))
    done
    if ((listo)); then
        echo "   pruebas con red terminadas a los $((pasado / 60)) min $((pasado % 60)) s"
        espera_apagado 120 || terminar
    else
        fallos+=("con-red: las pruebas con internet no terminaron (${pasado} s)")
        captura 06-con-red-atascado
        terminar
    fi

    informe_red="${trabajo}/informe-con-red.txt"
    limpio "${serie}" | sed -E 's/^(\[ *[0-9]+\.[0-9]+\] )?([A-Za-z0-9_.@-]+\[[0-9]+\]: )?//' >"${trabajo}/serie-con-red.txt"

    # El escritorio con el tema de Andromeda (sesión automática del usuario de prueba).
    informe_escritorio="${trabajo}/informe-escritorio.txt"
    awk '/=== ANDROMEDA-PRUEBA ESCRITORIO INICIO ===/{dentro=1} dentro {print} /=== ANDROMEDA-PRUEBA ESCRITORIO LISTO ===/{dentro=0}' \
        "${trabajo}/serie-con-red.txt" >"${informe_escritorio}"
    echo "::group::Escritorio (tema Andromeda cósmico)"
    cat "${informe_escritorio}"
    echo "::endgroup::"
    if [[ -s ${informe_escritorio} ]]; then
        escritorio() { sed -n "s/^.*$1//p" "${informe_escritorio}" | head -n 1; }
        [[ "$(escritorio 'escritorio_plasmashell: ')" == si ]] ||
            fallos+=("el escritorio de Plasma no arrancó con el inicio de sesión automático")
        [[ "$(escritorio 'escritorio_fondo: ')" =~ ^[1-9] ]] ||
            avisos+=("el escritorio no usa el fondo animado de Andromeda")
        [[ "$(escritorio 'escritorio_paneles: ')" =~ ^[2-9] ]] ||
            fallos+=("el escritorio no tiene la barra y el dock de Andromeda")
        # ¿Se movió la galaxia entre las dos capturas? Sin aceleración gráfica debe
        # quedarse quieta; con ella, girar.
        aceleracion_escritorio="$(escritorio 'escritorio_aceleracion: ')"
        movimiento=desconocido
        galaxia_a="${trabajo}/capturas/07-escritorio-galaxia.png"
        galaxia_b="${trabajo}/capturas/08-escritorio-20-s-despues-galaxia.png"
        if [[ -s ${galaxia_a} && -s ${galaxia_b} ]] && command -v compare >/dev/null; then
            distintos="$(compare -metric AE -fuzz 4% "${galaxia_a}" "${galaxia_b}" null: 2>&1 | awk '{print int($1)}')"
            total="$(identify -format '%[fx:w*h]' "${galaxia_a}" 2>/dev/null || echo 0)"
            if [[ ${distintos} =~ ^[0-9]+$ && ${total} =~ ^[0-9]+$ && ${total} -gt 0 ]]; then
                if ((distintos * 100 > total * 2)); then movimiento="se mueve"; else movimiento=quieto; fi
                movimiento+=" (${distintos} de ${total} puntos cambiaron)"
            fi
        fi
        notas+=("fondo animado: ${movimiento}; aceleración gráfica: ${aceleracion_escritorio:-sin dato}")
        case "${aceleracion_escritorio}:${movimiento}" in
            no:"se mueve"*) avisos+=("sin aceleración gráfica la galaxia debía quedarse quieta, y se movió") ;;
            si:quieto*) avisos+=("con aceleración gráfica la galaxia debía girar, y se quedó quieta") ;;
        esac
        for widget in actualizar ambiente cubo modos; do
            grep -Fxq "escritorio_widget: ${widget}" "${informe_escritorio}" ||
                fallos+=("falta el widget ${widget} en la barra")
        done
        [[ $(escritorio 'escritorio_selinux: ') == Enforcing ]] || fallos+=("SELinux no está en modo estricto en el escritorio")
        [[ $(escritorio 'escritorio_nombre=') =~ ^(hostname_etc_t|ausente)$ ]] ||
            fallos+=("escritorio: etiqueta del marcador del nombre de equipo incorrecta o sin verificar")
        [[ $(escritorio 'escritorio_avc=') == 0 ]] || fallos+=("SELinux registró denegaciones o no hubo recuento en el escritorio")
        [[ $(escritorio 'escritorio_diario: ') == completo ]] || fallos+=("falta el diario de Plasma")
        if grep -q 'fallo_diario:' "${informe_escritorio}"; then fallos+=("falló la lectura del diario de sesión"); fi
        registros="$(grep -c 'escritorio_aviso: ' "${informe_escritorio}" || true)"
        ((registros == 0)) || fallos+=("Plasma registró ${registros} avisos sobre el tema (ver «Escritorio»)")
        echo "Avisos de Plasma sobre el tema: ${registros}"
    else
        fallos+=("no llegó el informe del escritorio")
    fi
    ((capturado_escritorio)) || avisos+=("no hubo captura del escritorio")
    # Despegue: se abrió sola, anotó que ya se vio y no salió ninguna otra bienvenida.
    despegue() { sed -n "s/^.*$1//p" "${trabajo}/serie-con-red.txt" | head -n 1; }
    echo "::group::Despegue (la bienvenida)"
    grep -a 'despegue_' "${trabajo}/serie-con-red.txt" | sed -E 's/^.*(despegue_)/\1/' || true
    echo "::endgroup::"
    if [[ "$(despegue 'despegue_ventana: ')" == si ]]; then
        notas+=("Despegue se abrió solo en la primera sesión")
    else
        avisos+=("Despegue no se abrió solo en la primera sesión")
    fi
    [[ "$(despegue 'despegue_visto: ')" =~ ^[1-9] ]] || avisos+=("Despegue no anotó que ya se vio")
    [[ "$(despegue 'despegue_portal: ')" == no ]] || avisos+=("se abrió el Portal de Bazzite")
    [[ "$(despegue 'despegue_bienvenida_kde: ')" == no ]] || avisos+=("se abrió la bienvenida de KDE")
    registros_despegue="$(grep -ac 'despegue_log: ' "${trabajo}/serie-con-red.txt" || true)"
    ((registros_despegue == 0)) || avisos+=("Despegue registró ${registros_despegue} mensajes (ver «Despegue»)")
    ((capturado_despegue)) || avisos+=("no hubo captura de Despegue")
    # La captura que mandó el sistema instalado (el Navegador Phantom sin ventana). Solo
    # se toman líneas de base64: la consola puede intercalar otros mensajes.
    awk '/CAPTURA-INVITADO-INICIO /{dentro=1; next} /CAPTURA-INVITADO-FIN/{dentro=0} dentro' \
        "${trabajo}/serie-con-red.txt" | grep -E '^[A-Za-z0-9+/=]+$' |
        base64 -d >"${trabajo}/capturas/06-navegador-phantom.png" 2>/dev/null || true
    if [[ -s ${trabajo}/capturas/06-navegador-phantom.png ]]; then
        if command -v convert >/dev/null &&
            convert "${trabajo}/capturas/06-navegador-phantom.png" -resize '1024x1024>' -quality 72 \
                "${trabajo}/capturas/06-navegador-phantom.jpg" 2>/dev/null; then
            rm -f "${trabajo}/capturas/06-navegador-phantom.png"
        fi
        echo "   captura: 06-navegador-phantom"
    else
        rm -f "${trabajo}/capturas/06-navegador-phantom.png"
    fi
    awk '/=== ANDROMEDA-PRUEBA PHANTOM INICIO ===/{dentro=1} /CAPTURA-INVITADO-INICIO /{salta=1} dentro && !salta {print} /CAPTURA-INVITADO-FIN/{salta=0} /=== ANDROMEDA-PRUEBA PHANTOM FIN ===/{dentro=0}' \
        "${trabajo}/serie-con-red.txt" >"${informe_red}"
    echo "::group::Informe del Modo Phantom"
    cat "${informe_red}"
    echo "::endgroup::"
    if ((listo)) && [[ ! -s ${informe_red} ]]; then
        echo "::group::Final del puerto serie (con red)"
        tail -n 80 "${trabajo}/serie-con-red.txt"
        echo "::endgroup::"
    fi

    fantasma() { sed -n "s/^.*phantom: $1=//p" "${informe_red}" | head -n 1; }
    # Un fallo del Modo Phantom detiene la prueba, salvo PRUEBA_PHANTOM_ESTRICTO=0.
    phantom_bien=1
    falla_phantom() {
        phantom_bien=0
        if [[ ${PRUEBA_PHANTOM_ESTRICTO:-1} == 1 ]]; then fallos+=("Modo Phantom: $1"); else avisos+=("Modo Phantom: $1"); fi
    }
    if [[ "$(fantasma instalado)" == si ]]; then
        if [[ -z "$(fantasma antes)" ]]; then
            avisos+=("Modo Phantom sin probar: la máquina virtual de prueba no tuvo internet")
        else
            [[ "$(fantasma antes)" == *'"IsTor":false'* ]] ||
                falla_phantom "antes de activarlo, la conexión ya salía por Tor ($(fantasma antes))"
            [[ "$(fantasma encendido_de_fabrica)" == disabled ]] ||
                falla_phantom "viene encendido de fábrica ($(fantasma encendido_de_fabrica))"
            [[ "$(fantasma tor_normal)" == disabled ]] ||
                falla_phantom "el Tor normal del sistema viene encendido ($(fantasma tor_normal))"
            [[ "$(fantasma navegador_version)" =~ ^[0-9] ]] ||
                falla_phantom "el Navegador Phantom no se pudo instalar"
            [[ "$(fantasma con_tor)" == *'"IsTor":true'* ]] ||
                falla_phantom "activado, la conexión no sale por Tor ($(fantasma con_tor))"
            [[ "$(fantasma servicio)" == active && "$(fantasma tor_servicio)" == active ]] ||
                falla_phantom "sus servicios no quedaron activos ($(fantasma servicio), Tor: $(fantasma tor_servicio))"
            [[ "$(fantasma reglas)" =~ ^[2-9] ]] || falla_phantom "sus reglas de red no quedaron cargadas"
            [[ "$(fantasma tor_dominio)" == *:tor_t:* ]] ||
                falla_phantom "Tor no corre en su dominio de SELinux (tor_t): $(fantasma tor_dominio)"
            [[ "$(fantasma usuario_con_tor)" == *'"IsTor":true'* ]] ||
                falla_phantom "activado, la conexión de un usuario normal no sale por Tor"
            [[ -n "$(fantasma nombres)" ]] || falla_phantom "activado, no se resuelven nombres de dominio"
            [[ "$(fantasma udp)" == bloqueado ]] || falla_phantom "activado, deja salir tráfico UDP fuera de Tor"
            [[ "$(fantasma ping)" == bloqueado ]] || falla_phantom "activado, deja salir ping fuera de Tor"
            [[ "$(fantasma sin_tor)" == bloqueado ]] ||
                falla_phantom "con Tor detenido, las conexiones salen directas con la IP real"
            [[ "$(fantasma de_nuevo)" == *'"IsTor":true'* ]] ||
                falla_phantom "no volvió a conectar después de reiniciar Tor"
            case "$(fantasma actualizaciones)" in
                "" | "no inactive") ;;
                *) falla_phantom "las actualizaciones automáticas no se pausan ($(fantasma actualizaciones))" ;;
            esac
            [[ "$(fantasma reglas_despues)" == 0 && "$(fantasma tor_despues)" != active && "$(fantasma marca_despues)" == no ]] ||
                falla_phantom "al apagarlo quedaron reglas de red o Tor encendido"
            [[ "$(fantasma despues)" == *'"IsTor":false'* ]] ||
                falla_phantom "al apagarlo, la conexión no volvió a la normalidad ($(fantasma despues))"
            if [[ ! "$(fantasma navegador_captura)" =~ ^[0-9]+$ ]]; then
                avisos+=("Modo Phantom: no hubo captura del Navegador Phantom abriendo una página")
            fi
            if ((phantom_bien)); then
                notas+=("Modo Phantom probado con internet: al activarlo todo sale por Tor, lo demás queda bloqueado (también con Tor detenido) y al apagarlo la conexión vuelve; el Navegador Phantom se instala con su firma comprobada")
            fi
        fi
    elif ((listo)); then
        notas+=("esta imagen todavía no trae el Modo Phantom: no hubo nada que probar con internet")
    fi
fi

# ── Resultado ────────────────────────────────────────────────────────────────
if [[ ${capturas_en_log} == 1 ]]; then
    for imagen_captura in "${trabajo}"/capturas/*.jpg; do
        [[ -s ${imagen_captura} ]] || continue
        echo "::group::Captura $(basename "${imagen_captura}")"
        echo "CAPTURA-INICIO $(basename "${imagen_captura}")"
        base64 -w 120 "${imagen_captura}"
        echo "CAPTURA-FIN"
        echo "::endgroup::"
    done
fi

{
    echo "fases: ${fases}"
    for nota in "${notas[@]}"; do echo "nota: ${nota}"; done
    for aviso in "${avisos[@]}"; do echo "aviso: ${aviso}"; done
    for fallo in "${fallos[@]}"; do echo "fallo: ${fallo}"; done
    if ((${#fallos[@]} == 0)); then echo "resultado: bien"; else echo "resultado: mal"; fi
} | tee "${trabajo}/resultado.txt"

rm -f "${disco}" "${trabajo}/ks.img" "${trabajo}/extra.img" "${trabajo}/vmlinuz" "${trabajo}/initrd.img" "${monitor}"
((${#fallos[@]} == 0))
