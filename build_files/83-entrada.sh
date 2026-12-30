#!/usr/bin/env bash
# Paso 83 — a la pantalla de entrada, sin esperas de más: tres cosas que la retrasaban en todos los equipos.
#
# No se quita ninguna función. Se midió encendiendo la misma máquina virtual con y sin los cambios, tres o cuatro veces
# cada uno (30 de diciembre de 2026). Desde que arranca el núcleo hasta la pantalla de entrada: de 11.2 a 7.6 segundos
# (las cuentas, unos 2; el Wi-Fi y la configuración, 1.5). Con lo del paso 82, que quita competencia, 6.4.
#
#  - Las cuentas. Cada vez que arranca un servicio con su propio usuario, systemd pregunta a qué grupos pertenece, y le
#    pregunta también al que reparte usuarios de prestado para contenedores (systemd-nsresourced). Con esa pregunta
#    despertaba en cada arranque y cargaba su filtro en el núcleo, y medio sistema se quedaba esperándolo. Ya no se
#    anuncia ante las cuentas; quien lo necesita le habla directo a su enchufe, y ahí sigue.
#  - El Wi-Fi. Una mudanza que Bazzite hizo una vez se repetía en cada arranque, y obligaba a systemd a releer
#    todas sus unidades. Ahora corre solo si queda algo por mudar.
#  - La configuración del equipo. En la consola de Valve apaga tuned (quien manda sobre la energía), y por eso
#    esperaba a que terminara de arrancar. En un escritorio no lo toca: no hay nada que esperar.
#
# ROOT permite probar el script sobre una copia del sistema (vacío = la imagen real).
set -xeuo pipefail

ROOT="${ROOT:-}"
# shellcheck source=build_files/lib.sh
source "${CTX:-/ctx}/lib.sh"

sistema="${ROOT}/usr/lib/systemd/system"

# --- Las cuentas --------------------------------------------------------------------
# Lo único que deja de verse es el nombre de esos usuarios de prestado (ns-…), que solo existen mientras corre su
# contenedor: en una lista de archivos saldrían con su número. (systemd 262 ya filtra a quién le pregunta por un nombre
# o por un número, pero no por los grupos: membershipdb_by_user, en userdb.c.)
enchufe=systemd-nsresourced.socket
if unit_file_exists system "${enchufe}" && grep -q '^Symlinks=.*/run/systemd/userdb/' "${sistema}/${enchufe}"; then
    otros="$(sed -n 's/^Symlinks=//p' "${sistema}/${enchufe}" | tr ' ' '\n' | sed '\|^/run/systemd/userdb/|d' | paste -sd' ')"
    install -d "${sistema}/${enchufe}.d"
    printf '[Socket]\nSymlinks=\nSymlinks=%s\n' "${otros}" >"${sistema}/${enchufe}.d/10-andromeda.conf"
fi

# --- El Wi-Fi -----------------------------------------------------------------------
# Las tres huellas que busca su programa. Si Bazzite le agrega otra tarea, aquí se nota.
if unit_file_exists system bazzite-iwd-migration.service; then
    mudanza="${ROOT}/usr/libexec/bazzite-iwd-migration"
    if [[ "$(grep -cE '^ *(systemctl|rm|mv|cp|ln|sed|install|nmcli|if) ' "${mudanza}")" != 5 ]] || ! grep -q '^systemctl unmask wpa_supplicant.service$' "${mudanza}"; then
        echo "::error::Bazzite cambió bazzite-iwd-migration: revisar cuándo tiene que correr (paso 83)" >&2
        exit 1
    fi
    install -d "${sistema}/bazzite-iwd-migration.service.d"
    printf '[Unit]\n%s\n%s\n%s\n' 'ConditionPathIsSymbolicLink=|/etc/systemd/system/wpa_supplicant.service' \
        'ConditionPathExists=|/etc/NetworkManager/conf.d/99-valve-wifi-backend.conf' \
        'ConditionPathExists=|/etc/NetworkManager/conf.d/iwd.conf' >"${sistema}/bazzite-iwd-migration.service.d/10-andromeda.conf"
fi

# --- La configuración del equipo ----------------------------------------------------
# systemd no deja quitar un «After=» desde un archivo aparte: se quita del suyo.
if unit_file_exists system bazzite-hardware-setup.service && ! jq -e '."image-name" | test("deck")' "${ROOT}/usr/share/ublue-os/image-info.json" >/dev/null; then
    sed -i -E '/^After=/s/ ?\btuned\.service\b//' "${sistema}/bazzite-hardware-setup.service"
    if grep -q tuned "${sistema}/bazzite-hardware-setup.service"; then
        echo "::error::bazzite-hardware-setup sigue esperando a tuned" >&2
        exit 1
    fi
fi
