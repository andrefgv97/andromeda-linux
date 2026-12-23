#!/usr/bin/env bash
# Paso 42 — el saludo de la terminal y la primera vez que alguien usa sudo.
#
#  - Al abrir una terminal, Sudo saluda con la versión y un consejo en el idioma del
#    sistema (/usr/libexec/andromeda-saludo). En Bazzite toma el lugar del mensaje de
#    Universal Blue, que daba consejos de Bazzite en inglés: /etc/profile.d/user-motd.sh
#    sigue igual y `ujust toggle-user-motd` lo sigue escondiendo. En la base de ARM, que
#    no trae ninguno, lo llama un archivo propio de /etc/profile.d.
#  - /etc/sudoers.d/andromeda solo cambia el texto que sudo enseña la primera vez.
#
# ROOT permite probar el script sobre una copia del sistema (vacío = la imagen real).
set -xeuo pipefail

ROOT="${ROOT:-}"

if [[ -e "${ROOT}/etc/profile.d/user-motd.sh" ]]; then
    ln -sfn andromeda-saludo "${ROOT}/usr/libexec/ublue-motd"
else
    install -D -m 0644 "${ROOT}/usr/share/andromeda/saludo/perfil.sh" "${ROOT}/etc/profile.d/andromeda-saludo.sh"
fi

chmod 0440 "${ROOT}/etc/sudoers.d/andromeda"
