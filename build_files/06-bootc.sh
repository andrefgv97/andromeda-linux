#!/usr/bin/env bash
# No se modifican las reglas de SELinux ni las capacidades de los servicios.
set -euo pipefail
[[ -z ${ROOT:-} ]] || exit 0
if [[ -f /run/taller/bootc.rpm ]]; then
    # Este RPM proviene de la etapa de compilación local. Verificar su
    # integridad aquí sin modificar la política del sistema o de DNF.
    (cd /run/taller && sha256sum --check --strict bootc.rpm.sha256)
    rpm --define '_pkgverify_level digest' -U /run/taller/bootc.rpm
    rpm -q bootc-1.17.1-1.fc45.andromeda1
    bootc --version
fi
