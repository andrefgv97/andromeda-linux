#!/usr/bin/env bash
# No se modifican las reglas de SELinux ni las capacidades de los servicios.
set -euo pipefail
[[ -z ${ROOT:-} ]] || exit 0
if [[ -f /run/taller/bootc.rpm ]]; then
    rpm -U /run/taller/bootc.rpm
    rpm -q bootc-1.17.1-1.fc45.andromeda1
    bootc --version
fi
