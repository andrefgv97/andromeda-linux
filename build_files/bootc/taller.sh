#!/usr/bin/env bash
# Mismo paquete y dependencias vendorizadas que Fedora 45, con una consulta
# previa a la política. Una versión más nueva de la base nunca se degrada.
set -euo pipefail
salida=$1
fuente=bootc-1.17.1-1.fc45.src.rpm
[[ $(rpm -q --qf '%{SOURCERPM}' bootc) == "$fuente" ]] || exit 0
parche="$(dirname "$(realpath "$0")")/consulta-selinux.patch"
taller=$(mktemp -d /var/tmp/andromeda-bootc.XXXXXXXX)
trap 'rm -rf "$taller"' EXIT
mkdir -p "$taller"/{SPECS,SOURCES,RPMS,SRPMS,BUILD,BUILDROOT}
cd "$taller/SOURCES"
# Koji distribuye el mismo contenido que updates, con su propia cabecera RPM.
curl -fsSL --retry 4 --retry-all-errors -o "$fuente" \
    "https://kojipkgs.fedoraproject.org/packages/bootc/1.17.1/1.fc45/src/$fuente"
echo "0e037cb10ba17bc3f06af3e7a3ae56ebc096673533bf5803f6571ae89ee77e32  $fuente" | sha256sum -c -
dnf5 -y install --setopt=install_weak_deps=False rpm-build cargo-rpm-macros cargo rust \
    libzstd-devel clang-devel libselinux-devel ostree-devel openssl-devel go-md2man \
    make patch cpio zstd
rpm2cpio "$fuente" | cpio -idm --no-absolute-filenames
cp "$parche" .
sed -e '/^Source1:/a Patch0:         consulta-selinux.patch' \
    -e 's/^Release:.*/Release:        1%{?dist}.andromeda1/' bootc.spec > ../SPECS/bootc.spec
# Sin descargar dependencias Rust externas. Las pruebas de integración del
# paquete se ejecutan en el sistema arrancado con SELinux, fuera del taller.
export HOME="$taller/home" CARGO_HOME="$taller/cargo" CARGO_NET_OFFLINE=true
mkdir -p "$HOME" "$CARGO_HOME"
rpmbuild -bb --nocheck --define "_topdir $taller" --define 'debug_package %{nil}' \
    --define '_smp_build_ncpus_max 4' ../SPECS/bootc.spec 2>&1 |
    # Evitar megabytes de líneas de órdenes de rustc en el registro de CI.
    # Se conservan los diagnósticos de compilación y el estado de rpmbuild.
    awk '!/^[[:space:]]+Running `.*rustc /'
install -Dm0644 "$taller/RPMS/$(uname -m)/bootc-1.17.1-1.fc45.andromeda1.$(uname -m).rpm" "$salida/bootc.rpm"
(cd "$salida" && sha256sum bootc.rpm >bootc.rpm.sha256)
