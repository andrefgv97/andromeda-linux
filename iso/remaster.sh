#!/usr/bin/env bash
# Andromeda Linux — arma la ISO. Lo llama iso/build-iso.sh dentro de un contenedor de
# Fedora de la misma versión que la imagen, con la carpeta de trabajo en /work:
#
#   /work/container   la imagen del sistema, en formato OCI
#   /work/ks.cfg      el kickstart ya rellenado
#
# Deja en /work la ISO terminada y el nombre del instalador de Fedora que usó. Con ISO_MAC=1, el
# instalador también responde al teclado y al trackpad de una Mac con chip T2.
set -euo pipefail

: "${FEDORA_VERSION:?}" "${ISO_ARCH:?}" "${ISO_VOLID:?}" "${ISO_NAME:?}"
espejo="${ISO_FEDORA_MIRROR:-https://dl.fedoraproject.org/pub/fedora/linux}"

grupo() { echo "::group::$*"; }
fin_grupo() { echo "::endgroup::"; }
falla() {
    echo "::error::$*" >&2
    exit 1
}

cd /work
[[ -s ks.cfg && -s container/index.json && -s container/oci-layout ]] ||
    falla "faltan /work/ks.cfg o la imagen en /work/container"

grupo "Herramientas de Fedora ${FEDORA_VERSION}"
# Los espejos de Fedora a veces fallan a media descarga: se reintenta con otro
# espejo y, desde el segundo intento, sin los índices en partes (zchunk).
opciones_dnf=(--setopt=install_weak_deps=False)
for intento in 1 2 3 4; do
    if dnf -y install "${opciones_dnf[@]}" \
        lorax xorriso isomd5sum pykickstart gnupg2 mtools dosfstools diffutils findutils \
        dracut cpio gzip squashfs-tools squashfs-tools-ng \
        >/tmp/dnf.log 2>&1; then
        break
    fi
    tail -n 5 /tmp/dnf.log | sed 's/^/    /'
    if ((intento == 4)); then
        cat /tmp/dnf.log
        falla "no pude instalar las herramientas de Fedora"
    fi
    echo "Falló la descarga de las herramientas (intento ${intento} de 4); se reintenta."
    dnf clean metadata >/dev/null 2>&1 || true
    opciones_dnf=(--setopt=install_weak_deps=False --setopt=zchunk=False)
    sleep $((intento * 20))
done
rpm -q lorax xorriso isomd5sum pykickstart dracut cpio
fin_grupo

grupo "Kickstart"
if ! ksvalidator -v "F${FEDORA_VERSION}" ks.cfg; then
    falla "el kickstart no es válido para Fedora ${FEDORA_VERSION}"
fi
echo "kickstart válido"
fin_grupo

grupo "Instalador oficial de Fedora ${FEDORA_VERSION} (${ISO_ARCH})"
indice=""
url=""
for rama in "releases/${FEDORA_VERSION}" "development/${FEDORA_VERSION}"; do
    url="${espejo}/${rama}/Everything/${ISO_ARCH}/iso"
    if indice="$(curl -fsSL --retry 5 --retry-all-errors "${url}/")"; then
        break
    fi
    indice=""
done
[[ -n "${indice}" ]] || falla "no encontré el instalador de Fedora ${FEDORA_VERSION} en ${espejo}"

iso_base="$(grep -oE "Fedora-Everything-netinst-${ISO_ARCH}-[A-Za-z0-9_.-]+\.iso" <<<"${indice}" | sort -u | tail -n 1)"
sumas="$(grep -oE "Fedora-Everything-[A-Za-z0-9_.-]*CHECKSUM" <<<"${indice}" | grep -F -- "${ISO_ARCH}" | sort -u | tail -n 1)"
[[ -n "${iso_base}" && -n "${sumas}" ]] || falla "no reconocí los archivos de ${url}"
echo "instalador: ${url}/${iso_base}"

curl -fL --retry 5 --retry-all-errors --silent --show-error -o "${sumas}" "${url}/${sumas}"
curl -fL --retry 5 --retry-all-errors --silent --show-error -C - -o "${iso_base}" "${url}/${iso_base}"

# La lista de sumas va firmada con la llave de Fedora. Primero se prueba con las
# llaves que trae este contenedor (las mismas con las que comprueba sus paquetes);
# si no sirven, con el llavero que Fedora publica para comprobar sus descargas.
mapfile -t llaves < <(
    {
        rpm -ql fedora-gpg-keys 2>/dev/null
        find /etc/pki/rpm-gpg 2>/dev/null
    } | grep -E "fedora-${FEDORA_VERSION}([^0-9]|$)" | sort -u |
        while read -r ruta; do
            if [[ -f "${ruta}" ]]; then echo "${ruta}"; fi
        done
)
GNUPGHOME="$(mktemp -d)"
export GNUPGHOME
for ruta in "${llaves[@]}"; do
    if gpg --batch --quiet --import "${ruta}" 2>/dev/null; then
        echo "llave del contenedor: ${ruta}"
    else
        echo "(no es una llave que gpg entienda: ${ruta})"
    fi
done
rm -f sumas-verificadas.txt
if gpg --batch --quiet --output sumas-verificadas.txt --decrypt "${sumas}" 2>gpg-error.txt; then
    echo "firma de ${sumas}: válida (llaves del contenedor de Fedora)"
else
    sed 's/^/    /' gpg-error.txt
    echo "Con las llaves del contenedor no se pudo comprobar; se usa el llavero oficial de Fedora."
    rm -f sumas-verificadas.txt
    curl -fsSL --retry 5 --retry-all-errors -o fedora.gpg https://fedoraproject.org/fedora.gpg
    if ! gpgv --keyring ./fedora.gpg --output sumas-verificadas.txt "${sumas}"; then
        echo "Así empieza ${sumas}:"
        head -n 12 "${sumas}" | sed 's/^/    /'
        falla "la firma de ${sumas} no es de Fedora"
    fi
    echo "firma de ${sumas}: válida (llavero de fedoraproject.org)"
fi
sha256sum --check --ignore-missing sumas-verificadas.txt ||
    falla "la suma de ${iso_base} no coincide con la que publica Fedora"
rm -rf "${GNUPGHOME}" "${sumas}" sumas-verificadas.txt gpg-error.txt fedora.gpg
echo "${iso_base}" >instalador-base.txt
fin_grupo

# La marca de Andromeda en las pantallas del instalador. Anaconda toma el nombre del
# producto de /.buildstamp («Instalación de Fedora 45» → «de Andromeda Linux 45») y
# los colores, el fondo y el logo de la hoja que carga el perfil de Fedora
# (/usr/share/anaconda/pixmaps/fedora.css). Van en un updates.img que el instalador
# pone encima de su sistema al arrancar (inst.updates, lo agrega mkksiso).
grupo "Marca de Andromeda para el instalador"
marca="$(mktemp -d)"
mkdir -p "${marca}/usr/share/anaconda/pixmaps"
for imagen in sidebar-bg.png sidebar-logo.png topbar-bg.png; do
    [[ -s "/src/marca/${imagen}" ]] || falla "falta iso/marca/${imagen} (assets/instalador/generar.sh)"
    install -m 0644 "/src/marca/${imagen}" "${marca}/usr/share/anaconda/pixmaps/${imagen}"
done
install -m 0644 /src/marca/andromeda.css "${marca}/usr/share/anaconda/pixmaps/fedora.css"
# El .buildstamp original viaja en el initrd del instalador; solo cambian el nombre y
# a dónde reportar fallas.
osirrox -indev "${iso_base}" -extract /images/pxeboot/initrd.img initrd.img >/dev/null 2>&1 ||
    falla "no encontré el initrd del instalador"
lsinitrd -f .buildstamp initrd.img >buildstamp.txt 2>/dev/null || true
# Y qué systemd trae, por el nombre de su biblioteca (libsystemd-shared-262-3.fc45.so).
systemd_instalador="$(lsinitrd initrd.img 2>/dev/null | sed -nE 's/.*libsystemd-shared-([0-9]+(\.[0-9]+)*).*/\1/p' | head -n 1 || true)"
rm -f initrd.img
if grep -q '^Product=' buildstamp.txt; then
    sed -E -e 's/^Product=.*/Product=Andromeda Linux/' \
        -e 's|^BugURL=.*|BugURL=https://github.com/andrefgv97/andromeda-linux/issues|' \
        buildstamp.txt >"${marca}/.buildstamp"
    echo "buildstamp:"
    sed 's/^/    /' "${marca}/.buildstamp"
else
    echo "::warning::No encontré el .buildstamp del instalador: seguirá diciendo «Fedora» arriba a la derecha"
fi
rm -f buildstamp.txt
# Que no se quede quieta al arrancar hasta que alguien pulse una tecla (error 2439826 de Fedora).
# systemd le pregunta a la pantalla cuánto mide, y la respuesta entra por donde Plymouth lee el
# teclado: si los dos la leen a la vez, Plymouth se queda esperando una tecla y systemd espera a
# Plymouth. Con «dumb» systemd no pregunta, pero tampoco usa colores: SYSTEMD_COLORS se los
# devuelve. Desde la 262.1 systemd ya no le pregunta a una pantalla normal: cuando el instalador de
# Fedora traiga una de esas, los argumentos dejan de ponerse solos.
sin_esperar="systemd.tty.term.console=dumb SYSTEMD_COLORS=1"
if [[ -n "${systemd_instalador}" && "$(printf '%s\n' 262.1 "${systemd_instalador}" | sort -V | head -n 1)" == 262.1 ]]; then
    sin_esperar=""
fi
echo "systemd del instalador: ${systemd_instalador:-no se sabe} · argumentos de arranque: ${sin_esperar:-ninguno, ya no hacen falta}"
# El modo de rescate y el modo de texto del instalador se ven con tmux, en un servicio que copia el
# TERM de systemd. Con «dumb» tmux no abre y la pantalla se queda en negro: que lo elija por su cuenta.
# Este ajuste es parte de la distribución. Instalarlo bajo /etc en la capa de
# actualizaciones de Anaconda copiaría el directorio a tmpfs antes de cargar
# SELinux y ldconfig crearía /etc/ld.so.cache con la etiqueta tmpfs_t.
arreglo_texto="usr/lib/systemd/system/anaconda-tmux@.service.d/10-andromeda.conf"
if [[ -n "${sin_esperar}" ]]; then
    install -d "${marca}/${arreglo_texto%/*}"
    printf '[Service]\nPassEnvironment=\n' >"${marca}/${arreglo_texto}"
fi
(cd "${marca}" && find . -mindepth 1 | LC_ALL=C sort | cpio --quiet -o -H newc | gzip -9) >andromeda.img
echo "andromeda.img: $(stat -c %s andromeda.img) bytes"
rm -rf "${marca}"
fin_grupo

# Fedora 45 puede conservar las etiquetas de Mock en el sistema temporal.
# No se cambia la política de SELinux ni el contenido del sistema firmado.
base="${iso_base}"
cambios=()
contexto=""
if [[ ${FEDORA_VERSION} == 45 ]]; then
    grupo "Contextos de SELinux del instalador"
    contexto="$(mktemp -d /work/etiquetas.XXXXXXXX)"
    osirrox -indev "${iso_base}" -extract /images/install.img "${contexto}/original.img" >/dev/null 2>&1 ||
        falla "no encontré el sistema del instalador"
    bash /src/reetiquetar-instalador.sh "${contexto}/original.img" "${contexto}/install.img"
    rm -f "${contexto}/original.img"
    if [[ -s ${contexto}/install.img ]]; then
        cambios+=(-map "${contexto}/install.img" /images/install.img)
    fi
    fin_grupo
fi

# Una Mac con chip T2 necesita controladores adicionales para su teclado y trackpad.
if [[ "${ISO_MAC:-0}" == 1 ]]; then
    grupo "Teclado y trackpad de una Mac con chip T2"
    dnf -y install --setopt=install_weak_deps=False file >/dev/null
    osirrox -indev "${iso_base}" -extract /images/pxeboot/vmlinuz vmlinuz -extract /images/pxeboot/initrd.img initrd.img >/dev/null 2>&1 ||
        falla "no encontré el núcleo del instalador"
    chmod u+w vmlinuz initrd.img
    nucleo="$(file -b vmlinuz | sed -n 's/.*version \([^ ]*\).*/\1/p')"
    echo "núcleo del instalador: ${nucleo}"
    dnf -y install --setopt=install_weak_deps=False gcc make elfutils-libelf-devel kmod "kernel-devel-${nucleo}" >/tmp/dnf.log 2>&1 || {
        tail -n 20 /tmp/dnf.log
        falla "no pude instalar las cabeceras del núcleo ${nucleo}"
    }
    bash /construccion/mac/compila.sh "/usr/src/kernels/${nucleo}" /tmp/controladores
    bash /construccion/mac/injerta.sh initrd.img "${nucleo}" /tmp/controladores
    cambios+=(-map initrd.img /images/pxeboot/initrd.img)
    fin_grupo
fi

if ((${#cambios[@]})); then
    base=instalador-andromeda.iso
    rm -f "${base}"
    # Conservar en una sola operación los arranques UEFI como CD y como USB.
    xorriso -indev "${iso_base}" -outdev "${base}" -boot_image any replay \
        "${cambios[@]}" -commit >/tmp/xorriso.log 2>&1 || {
        tail -n 20 /tmp/xorriso.log
        falla "no se pudo preparar la imagen del instalador"
    }
    rm -f vmlinuz initrd.img "${iso_base}"
fi
if [[ -n ${contexto:-} ]]; then rm -rf "${contexto}"; fi

grupo "Armado de ${ISO_NAME}"
rm -f "${ISO_NAME}"
# El mkefiboot de lorax anterior a 45.5 pide ser root de verdad; ver el guion.
if ! grep -qs "_mtools_copy_contents" /usr/lib/python3*/site-packages/pylorax/imgutils.py; then
    install -D -m 0755 /src/mkefiboot-rootless.sh /usr/local/bin/mkefiboot
    export PATH="/usr/local/bin:${PATH}"
    echo "lorax $(rpm -q --qf '%{VERSION}' lorax): se usa iso/mkefiboot-rootless.sh para la partición de arranque UEFI"
fi
argumentos=()
if [[ -n "${sin_esperar}" ]]; then
    argumentos=(--cmdline "${sin_esperar}")
fi
v="${FEDORA_VERSION}"
mkksiso --ks ks.cfg --add container --updates andromeda.img --volid "${ISO_VOLID}" "${argumentos[@]}" \
    --replace "Test this media & install Fedora ${v}" "Comprobar la ISO e instalar Andromeda Linux" \
    --replace "Install Fedora ${v} in basic graphics mode" "Instalar Andromeda Linux en modo grafico basico" \
    --replace "Install Fedora ${v}" "Instalar Andromeda Linux" \
    --replace "Troubleshooting -->" "Solucion de problemas -->" \
    --replace "Rescue a Fedora system" "Rescatar un sistema instalado" \
    "${base}" "${ISO_NAME}"
rm -f "${base}" andromeda.img
fin_grupo

grupo "Comprobaciones"
revisar="$(mktemp -d)"
osirrox -indev "${ISO_NAME}" \
    -extract /ks.cfg "${revisar}/ks.cfg" \
    -extract /container/index.json "${revisar}/index.json" \
    -extract /container/oci-layout "${revisar}/oci-layout" >/dev/null 2>&1 ||
    falla "a la ISO le falta el kickstart o la imagen"
cmp -s ks.cfg "${revisar}/ks.cfg" || falla "el kickstart de la ISO no es el esperado"
cmp -s container/index.json "${revisar}/index.json" || falla "la imagen de la ISO no es la esperada"

if [[ "${ISO_MAC:-0}" == 1 ]]; then
    osirrox -indev "${ISO_NAME}" -extract /images/pxeboot/initrd.img "${revisar}/initrd.img" >/dev/null 2>&1
    grep -qa andromeda-mac-temprano.service "${revisar}/initrd.img" || falla "el arranque de la ISO no trae los controladores para Mac"
fi

# El menú de arranque (UEFI); si esta ISO lo guarda en otro sitio, el de BIOS.
for menu in /EFI/BOOT/grub.cfg /boot/grub2/grub.cfg; do
    if osirrox -indev "${ISO_NAME}" -extract "${menu}" "${revisar}/grub.cfg" >/dev/null 2>&1; then
        break
    fi
done
[[ -s "${revisar}/grub.cfg" ]] || falla "no encontré el menú de arranque de la ISO"

echo "Menú de arranque:"
grep -E "^[[:space:]]*(menuentry|submenu|linux|linuxefi|set (default|timeout))" "${revisar}/grub.cfg" | sed 's/^/    /'
grep -q "inst.ks=hd:LABEL=${ISO_VOLID}:/ks.cfg" "${revisar}/grub.cfg" ||
    falla "el menú de arranque no carga el kickstart"
grep -q "inst.updates=hd:LABEL=${ISO_VOLID}:/andromeda.img" "${revisar}/grub.cfg" ||
    falla "el menú de arranque no carga la marca de Andromeda (inst.updates)"
grep -q "inst.stage2=hd:LABEL=${ISO_VOLID}" "${revisar}/grub.cfg" ||
    falla "el menú de arranque no apunta a esta ISO"
grep -q "Andromeda Linux" "${revisar}/grub.cfg" ||
    echo "::warning::El menú de arranque conserva los textos de Fedora"
# Los argumentos van en todas las opciones, con UEFI y con BIOS, y siempre con el arreglo de la
# pantalla de texto. El menú que se lee desde una unidad USB es otro, el de la partición EFI: ese lo
# revisa comprobar-uefi.sh.
if [[ -n "${sin_esperar}" ]]; then
    osirrox -indev "${ISO_NAME}" -extract /andromeda.img "${revisar}/andromeda.img" >/dev/null 2>&1 || falla "a la ISO le falta andromeda.img"
    gzip -dc "${revisar}/andromeda.img" | cpio --quiet -i --to-stdout "${arreglo_texto}" "./${arreglo_texto}" >"${revisar}/arreglo.conf" 2>/dev/null || true
    grep -qx 'PassEnvironment=' "${revisar}/arreglo.conf" || falla "sin ${arreglo_texto}, el modo de rescate se queda en negro"
    for menu in /EFI/BOOT/grub.cfg /boot/grub2/grub.cfg; do
        rm -f "${revisar}/menu.cfg"
        osirrox -indev "${ISO_NAME}" -extract "${menu}" "${revisar}/menu.cfg" >/dev/null 2>&1 || continue
        awk -v a=" ${sin_esperar}" -v menu="${menu}" '$1 ~ /^linux(efi)?$/ { n++; con += index($0, a) > 0 }
            END { print menu ": " con + 0 " de " n + 0 " opciones con" a; exit !(n && n == con) }' "${revisar}/menu.cfg" ||
            falla "a ${menu} le falta «${sin_esperar}»"
    done
fi

# Cada capa de la imagen tiene que estar completa dentro de la ISO.
en_origen="$(find container/blobs -type f | wc -l)"
en_iso="$(xorriso -indev "${ISO_NAME}" -find /container/blobs -type f 2>/dev/null | wc -l)"
echo "Capas y manifiestos: ${en_iso} en la ISO, ${en_origen} en el origen"
[[ "${en_iso}" == "${en_origen}" ]] || falla "la ISO no contiene todas las capas de la imagen"

# Arranque por UEFI, como CD y conectada como unidad USB o disco (ver el guion).
bash /src/comprobar-uefi.sh "${ISO_NAME}" "${ISO_ARCH}" "${ISO_VOLID}" "${sin_esperar}"

# La misma comprobación que hace «Comprobar la ISO e instalar» al arrancar.
checkisomd5 "${ISO_NAME}" || falla "la comprobación interna de la ISO falla"
echo "comprobación interna (md5) correcta"
rm -rf "${revisar}"
fin_grupo
