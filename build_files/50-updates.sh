#!/usr/bin/env bash
# Paso 50 — actualizaciones automáticas.
#
# El sistema instalado sigue a la imagen de Andromeda, así que una imagen nueva (por
# cambios de este repositorio o de la base) le llega sola: se descarga en segundo
# plano y entra en el siguiente reinicio. Nunca reinicia por su cuenta.
#  - Bazzite ya lo hace con uupd (a diario, o al encender si estaba apagado).
#  - Fedora Kinoite (la base de ARM) lo trae apagado: aquí se enciende lo equivalente
#    de rpm-ostree, con el mismo horario.
#
# ROOT permite probar el script sobre una copia del sistema (vacío = la imagen real).
set -xeuo pipefail

ROOT="${ROOT:-}"
UNITS="${ROOT}/usr/lib/systemd/system"
WANTS="${ROOT}/etc/systemd/system/timers.target.wants"
TIMER="rpm-ostreed-automatic.timer"
CONF="${ROOT}/etc/rpm-ostreed.conf"

# Que la versión nueva de verdad entre al reiniciar. ostree la guarda en /boot justo al apagar. En
# los discos sin una partición /boot aparte, systemd monta ahí mismo la partición EFI
# (systemd-gpt-auto-generator) y al apagar quita ese montaje, a veces antes de que ostree acabe:
# el equipo volvía a encender en la versión vieja, sin avisar. Nadie usa ese montaje, así que se
# anula. Desde /usr le gana a lo que escriben los generadores tardíos, pero no a /etc/fstab.
ln -sfn /dev/null "${UNITS}/boot.automount"

if [[ -e "${UNITS}/uupd.timer" || -x "${ROOT}/usr/bin/uupd" ]]; then
    echo "Base con uupd: las actualizaciones automáticas ya vienen de Bazzite."
    ls -l "${WANTS}" || true
    exit 0
fi

if [[ ! -e "${UNITS}/${TIMER}" ]]; then
    echo "::warning title=Sin actualizaciones automáticas::Esta base no trae uupd ni ${TIMER}: la imagen solo se actualiza a mano."
    exit 0
fi

# Descargar la imagen nueva y dejarla lista; se aplica al reiniciar. Solo se cambia
# esa opción: lo demás del archivo se queda como lo trae la base.
if [[ -f "${CONF}" ]] && grep -qE '^[#[:space:]]*AutomaticUpdatePolicy=' "${CONF}"; then
    sed -i -E 's/^[#[:space:]]*AutomaticUpdatePolicy=.*/AutomaticUpdatePolicy=stage/' "${CONF}"
elif [[ -f "${CONF}" ]] && grep -q '^\[Daemon\]' "${CONF}"; then
    sed -i '/^\[Daemon\]/a AutomaticUpdatePolicy=stage' "${CONF}"
else
    printf '[Daemon]\nAutomaticUpdatePolicy=stage\n' >>"${CONF}"
fi
grep -qx 'AutomaticUpdatePolicy=stage' "${CONF}"
cat "${CONF}"

# Mismo horario que uupd: a diario y, si el equipo estaba apagado a esa hora, al
# encenderlo (el temporizador original solo revisa tras una hora de uso).
install -d "${UNITS}/${TIMER}.d"
cat >"${UNITS}/${TIMER}.d/10-andromeda.conf" <<'EOF'
[Timer]
OnCalendar=*-*-* 04:00:00
Persistent=true
RandomizedDelaySec=10m
EOF

if [[ -n "${ROOT}" ]]; then
    systemctl --root="${ROOT}" enable "${TIMER}"
else
    systemctl enable "${TIMER}"
fi
[[ -L "${WANTS}/${TIMER}" ]]
