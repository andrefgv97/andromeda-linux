#!/usr/bin/env bash
# Revisar la consola original antes de filtrar o recortar el registro de Anaconda.
set -euo pipefail
serie=${1:?registro de instalación}
[[ -s $serie ]] || exit 1
# El registro de inicio de servicios de audit incluye el contexto real de PID 1.
# Pedir evidencia positiva evita confundir un registro incompleto con un éxito.
if ! grep -aEm1 'audit: type=1130 .* pid=1 .* subj=system_u:system_r:init_t:s0 .*comm="systemd"' "$serie"; then
    echo 'Falta confirmar que systemd inició servicios con el contexto init_t.' >&2
    exit 1
fi
# grep distingue entre ningún hallazgo (1) y un error de lectura (2).
if grep -aiE 'avc:[[:space:]]*denied.*(name|path)="((/proc/sys/kernel/)?core_pattern|(/etc/)?ld\.so\.cache~?)"' "$serie"; then
    exit 1
else
    [[ $? == 1 ]]
fi
