#!/usr/bin/bash
# Andromeda Linux — deja lista la máquina de prueba la primera vez que enciende, como lo haría
# quien la instala: su cuenta (que entra sola) y un ajuste propio en /etc. Corre antes
# de la pantalla de inicio. La imagen no se toca: todo esto es del equipo, y tiene que seguir ahí
# después de actualizar.
set -euo pipefail

casa=/var/lib/andromeda-prueba
[[ -e ${casa}/lista ]] && exit 0

useradd -m -G wheel prueba
echo prueba:prueba | chpasswd
echo 'esto lo escribió la persona' >/etc/andromeda-prueba.conf
mkdir -p /etc/plasmalogin.conf.d
printf '[Autologin]\nUser=prueba\nSession=plasma\n' >/etc/plasmalogin.conf.d/zz-prueba.conf
touch /etc/plasma-setup-done

# Sin las bienvenidas: taparían el escritorio en los retratos.
suya="$(getent passwd prueba | cut -d: -f6)"
mkdir -p "${suya}/.local/state/andromeda" "${suya}/.config/autostart"
echo 99 >"${suya}/.local/state/andromeda/despegue"
printf '[Desktop Entry]\nType=Application\nName=nada\nHidden=true\n' >"${suya}/.config/autostart/bazzite-portal.desktop"
chown -R prueba:prueba "${suya}/.local" "${suya}/.config"
restorecon -RF "${suya}" /etc/plasmalogin.conf.d /etc/andromeda-prueba.conf 2>/dev/null || true
touch "${casa}/lista"
