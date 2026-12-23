#!/usr/bin/env bash
# Paso 95 — revisión de privacidad y acceso remoto de la imagen terminada.
#
# Detiene la compilación (y la imagen no se publica) si encuentra algo que permita
# entrar al equipo sin tu permiso o que mande datos sin que lo pidas:
#   - llaves SSH (authorized_keys) incluidas en la imagen
#   - cuentas sin contraseña, otra cuenta con poderes de root o una cuenta personal
#   - reglas de sudo sin contraseña
#   - un servicio de acceso remoto encendido, o que se encendería al instalar
#   - el conteo anónimo de Fedora (Count Me) o las estadísticas de Homebrew encendidos
# Además deja en el registro qué servicios quedan encendidos y qué partes del
# sistema se conectan a internet, para revisarlo a mano.
#
# ROOT permite probar el script sobre una copia del sistema (vacío = la imagen real).
set -euo pipefail

ROOT="${ROOT:-}"
# shellcheck source=build_files/lib.sh
source "${CTX:-/ctx}/lib.sh"

problems=0
bad() {
    printf '  ✗ %s\n' "$1"
    problems=$((problems + 1))
}
good() { printf '  ✓ %s\n' "$1"; }
note() { printf '  · %s\n' "$1"; }
section() { printf '\n== %s\n' "$1"; }
sc() { systemctl --root="${ROOT:-/}" --no-legend --no-pager "$@" 2>/dev/null; }

# Sin la lista de servicios, la revisión no vale: mejor detenerse.
if [[ -z "$(sc list-unit-files | head -1)" ]]; then
    bad "No pude leer los servicios de la imagen (systemctl list-unit-files)"
fi

# --- Acceso remoto ----------------------------------------------------------------
section "Acceso remoto"
remote_found=0
for scope in system user; do
    flag=()
    if [[ "${scope}" == user ]]; then
        flag=(--global)
    fi
    while read -r unit state preset _; do
        [[ -n "${unit}" ]] || continue
        if [[ "${state}" =~ ^(enabled|enabled-runtime|linked)$ ]]; then
            bad "${unit} (${scope}) está encendido"
            remote_found=1
        elif [[ "${preset}" == enabled && "${state}" != masked ]]; then
            bad "${unit} (${scope}) se encendería al instalar (preset)"
            remote_found=1
        else
            note "${unit} (${scope}): instalado, apagado (${state})"
        fi
    done < <(sc "${flag[@]}" list-unit-files | grep -E "${REMOTE_ACCESS_RE}" || true)
done
if ((remote_found == 0)); then
    good "Ningún servicio de acceso remoto encendido"
fi

# Contenedores que systemd arranca solo (quadlets con [Install]).
shopt -s nullglob
for quadlet in "${ROOT}"/usr/share/containers/systemd/*.container "${ROOT}"/etc/containers/systemd/*.container; do
    if grep -q '^\[Install\]' "${quadlet}"; then
        note "${quadlet#"${ROOT}"} arranca solo al encender"
    else
        note "${quadlet#"${ROOT}"} solo arranca si lo enciendes"
    fi
done
shopt -u nullglob

# --- Llaves SSH -------------------------------------------------------------------
section "Llaves y cuentas"
mapfile -t keys < <(
    find "${ROOT:-/}" -xdev \
        \( -path "${ROOT}/proc" -o -path "${ROOT}/sys" -o -path "${ROOT}/dev" -o -path "${ROOT}/run" \
        -o -path "${ROOT}/tmp" -o -path "${ROOT}/ctx" -o -path "${ROOT}/var/cache" -o -path "${ROOT}/var/log" \) -prune \
        -o \( -name authorized_keys -o -name authorized_keys2 \) -print 2>/dev/null || true
)
if ((${#keys[@]} > 0)); then
    for key in "${keys[@]}"; do
        bad "Llave SSH incluida en la imagen: ${key#"${ROOT}"}"
    done
else
    good "Ninguna llave SSH (authorized_keys) en la imagen"
fi

# --- Cuentas ----------------------------------------------------------------------
accounts_ok=1
for passwd in "${ROOT}/etc/passwd" "${ROOT}/usr/lib/passwd"; do
    [[ -f "${passwd}" ]] || continue
    while IFS=: read -r name pw uid _; do
        [[ -n "${name}" && "${name}" != \#* ]] || continue
        if [[ "${uid}" == 0 && "${name}" != root ]]; then
            bad "Otra cuenta con poderes de root: ${name} (${passwd#"${ROOT}"})"
            accounts_ok=0
        fi
        if [[ -z "${pw}" ]]; then
            bad "Cuenta sin contraseña: ${name} (${passwd#"${ROOT}"})"
            accounts_ok=0
        fi
        if [[ "${uid}" =~ ^[0-9]+$ ]] && ((uid >= 1000 && uid < 60000)); then
            bad "Cuenta personal incluida en la imagen: ${name} (uid ${uid})"
            accounts_ok=0
        fi
    done <"${passwd}"
done
if [[ -f "${ROOT}/etc/shadow" ]]; then
    while IFS=: read -r name pw _; do
        [[ -n "${name}" ]] || continue
        if [[ -z "${pw}" ]]; then
            bad "Cuenta sin contraseña: ${name} (/etc/shadow)"
            accounts_ok=0
        fi
    done <"${ROOT}/etc/shadow"
fi
if ((accounts_ok)); then
    good "Sin cuentas sin contraseña, sin cuentas personales, root es la única con poderes de root"
fi

# --- sudo -------------------------------------------------------------------------
sudoers=("${ROOT}/etc/sudoers")
shopt -s nullglob
sudoers+=("${ROOT}"/etc/sudoers.d/*)
shopt -u nullglob
nopasswd="$(grep -HnE '^[[:space:]]*[^#[:space:]].*NOPASSWD' "${sudoers[@]}" 2>/dev/null || true)"
if [[ -n "${nopasswd}" ]]; then
    while read -r line; do
        bad "sudo sin contraseña: ${line#"${ROOT}"}"
    done <<<"${nopasswd}"
else
    good "sudo siempre pide contraseña"
fi

# --- polkit -----------------------------------------------------------------------
# Reglas que permiten una acción sin pedir contraseña: se listan para revisarlas.
shopt -s nullglob
for rule in "${ROOT}"/usr/share/polkit-1/rules.d/*.rules "${ROOT}"/etc/polkit-1/rules.d/*.rules; do
    grep -q 'polkit.Result.YES' "${rule}" || continue
    service_users="$(grep -oE 'subject\.user[[:space:]]*[!=]==?[[:space:]]*"[^"]+"' "${rule}" | sed -E 's/.*"([^"]+)"/\1/' | sort -u | paste -sd',' - || true)"
    if grep -q 'isInGroup' "${rule}"; then
        who="solo administradores"
    elif [[ -n "${service_users}" ]]; then
        who="solo la cuenta del servicio ${service_users}"
    elif grep -q 'subject\.active && subject\.local' "${rule}"; then
        who="solo quien está frente al equipo"
    else
        who="cualquier usuario del equipo"
    fi
    actions="$(grep -oE '(org\.[A-Za-z0-9._-]+|"[a-z0-9-]+\.service")' "${rule}" | tr -d '"' | sort -u | paste -sd' ' - || true)"
    note "polkit ${rule##*/}: sin contraseña para ${who} · ${actions}"
    # Si no se ve a quién limita, se imprime la regla para leerla completa.
    if [[ "${who}" == "cualquier usuario del equipo" ]]; then
        grep -vE '^[[:space:]]*(//|$)' "${rule}" | head -40 | sed 's/^/        | /'
    fi
done
shopt -u nullglob

# --- Telemetría -------------------------------------------------------------------
section "Datos que salen del equipo"
countme_ok=1
for unit in rpm-ostree-countme.timer rpm-ostree-countme.service; do
    if unit_file_exists system "${unit}"; then
        state="$(sc is-enabled "${unit}" || true)"
        if [[ "${state}" != masked ]]; then
            bad "Count Me de Fedora sigue activo: ${unit} (${state:-desconocido})"
            countme_ok=0
        fi
    fi
done
shopt -s nullglob
for repo in "${ROOT}"/etc/yum.repos.d/*.repo; do
    if grep -qE '^[[:space:]]*countme[[:space:]]*=[[:space:]]*(1|[Tt]rue|[Yy]es)' "${repo}"; then
        bad "Count Me activo en ${repo#"${ROOT}"}"
        countme_ok=0
    fi
done
shopt -u nullglob
if ((countme_ok)); then
    good "Count Me de Fedora apagado"
fi

if [[ -e "${ROOT}/usr/share/homebrew.tar.zst" || -d "${ROOT}/home/linuxbrew" ]]; then
    if grep -qx 'HOMEBREW_NO_ANALYTICS=1' "${ROOT}/etc/homebrew/brew.env" 2>/dev/null; then
        good "Estadísticas de Homebrew apagadas"
    else
        bad "Homebrew enviaría estadísticas de uso (falta HOMEBREW_NO_ANALYTICS en /etc/homebrew/brew.env)"
    fi
fi

# Paquetes que envían reportes o estadísticas, o que se conectan solos.
if [[ -z "${ROOT}" ]] && command -v rpm >/dev/null; then
    watch='^(abrt|abrt-.*|kf6-kuserfeedback|kuserfeedback|geoclue2|NetworkManager-config-connectivity-fedora|fwupd|steam|tailscale|cockpit-ws|cockpit-bridge|sunshine|waydroid)$'
    installed="$(rpm -qa --qf '%{NAME}\n' | grep -E "${watch}" | sort -u | paste -sd' ' - || true)"
    note "Paquetes a vigilar instalados: ${installed:-ninguno}"
fi
if [[ -f "${ROOT}/etc/abrt/abrt.conf" ]]; then
    auto="$(grep -E '^[[:space:]]*AutoreportingEnabled' "${ROOT}/etc/abrt/abrt.conf" || echo 'AutoreportingEnabled sin definir (no envía)')"
    note "ABRT (reportes de fallos): ${auto}"
fi
connectivity="$(grep -rhE '^[[:space:]]*uri[[:space:]]*=' "${ROOT}"/usr/lib/NetworkManager/conf.d "${ROOT}"/etc/NetworkManager/conf.d 2>/dev/null | head -1 || true)"
note "Comprobación de internet de NetworkManager: ${connectivity:-apagada}"
geoclue="$(grep -rhE '^[[:space:]]*url[[:space:]]*=' "${ROOT}"/etc/geoclue 2>/dev/null | head -1 || true)"
note "Ubicación por Wi-Fi (solo si una app la pide y la permites): ${geoclue:-sin servicio configurado}"
for unit in fwupd-refresh.timer uupd.timer rpm-ostreed-automatic.timer flatpak-system-update.timer; do
    if unit_file_exists system "${unit}"; then
        note "${unit}: $(sc is-enabled "${unit}" || true)"
    fi
done

# Métricas de systemd (systemd-report): responden solo dentro del equipo. Lo único
# que podría enviarlas es «systemd-report upload»: ninguna unidad encendida debe usarlo.
report_ok=1
shopt -s nullglob
for unit_file in "${ROOT}"/usr/lib/systemd/system/* "${ROOT}"/etc/systemd/system/* \
    "${ROOT}"/usr/lib/systemd/user/* "${ROOT}"/etc/systemd/user/*; do
    [[ -f "${unit_file}" ]] || continue
    if grep -qE '(systemd-report.*[[:space:]]upload|/run/systemd/metrics-upload)' "${unit_file}"; then
        unit="${unit_file##*/}"
        scope=()
        if [[ "${unit_file}" == */user/* ]]; then
            scope=(--global)
        fi
        state="$(sc "${scope[@]}" is-enabled "${unit}" || true)"
        if [[ "${state}" =~ ^(enabled|enabled-runtime|linked|static|indirect)$ ]]; then
            bad "${unit} puede enviar las métricas del sistema (${state})"
            report_ok=0
        else
            note "${unit} podría enviar métricas, pero está apagado (${state})"
        fi
    fi
done
shopt -u nullglob
if ((report_ok)); then
    good "Las métricas de systemd (systemd-report) no se envían a ningún lado"
fi

# Servicios que hablan con la red local o con el programa de máquinas virtuales.
enabled_system="$(enabled_units system)"
if grep -qx 'avahi-daemon.service' <<<"${enabled_system}"; then
    note "avahi-daemon.service: anuncia el nombre del equipo en tu red local (impresoras, otros equipos); no sale a internet"
fi
vm_agents="$(grep -xE '(qemu-guest-agent|vmtoolsd|vgauthd|vboxservice|spice-vdagentd|hypervkvpd|hypervvssd|hypervfcopyd)\.service' <<<"${enabled_system}" | paste -sd' ' - || true)"
if [[ -n "${vm_agents}" ]]; then
    note "Agentes de máquina virtual (${vm_agents}): solo arrancan dentro de una máquina virtual y solo los usa el programa que la corre"
fi

# --- Firma ------------------------------------------------------------------------
section "Firma de las actualizaciones"
policy="$(find_policy)"
if [[ -n "${policy}" ]]; then
    signed="$(jq -r '[.transports.docker // {} | to_entries[] | select(.key | test("andromeda")) | select(.value[0].type == "sigstoreSigned") | .key] | join(" ")' "${policy}")"
    if [[ -n "${signed}" ]]; then
        good "Solo acepta imágenes firmadas de: ${signed}"
    else
        note "Todavía no exige firma para las imágenes de Andromeda (falta keys/cosign.pub)"
    fi
fi

# --- Lo que queda encendido -------------------------------------------------------
section "Servicios encendidos"
note "Sistema: $(enabled_units system | paste -sd' ' -)"
note "Usuario: $(enabled_units user | paste -sd' ' -)"

echo
if ((problems > 0)); then
    echo "La imagen no pasa la revisión de privacidad y acceso: ${problems} problema(s)." >&2
    exit 1
fi
echo "Revisión de privacidad y acceso aprobada."
