#!/usr/bin/env bash
# Paso 82 — la memoria, libre: lo que solo le sirve a algunos equipos arranca cuando hace falta.
#
# No se quita nada. Cada cosa sigue instalada y despierta sola cuando alguien la usa (entre paréntesis, lo que
# gastaba en reposo, medido en una máquina virtual el 29 de diciembre de 2026):
#
#  - Steam ya no se abre al iniciar sesión (420 MB). Sigue en «Arranque automático», apagado: un clic lo enciende.
#  - input-remapper, para cambiar teclas y botones (50 MB): al iniciar sesión si guardaste alguna, o al abrirlo.
#  - cardwired, que reparte los programas entre dos gráficas (41 MB): si el equipo tiene dos, o al abrirlo.
#  - ds-inhibit, que calla el panel de un control de PlayStation mientras Steam lo usa (11 MB): con uno conectado.
#
# ROOT permite probar el script sobre una copia del sistema (vacío = la imagen real).
set -xeuo pipefail

ROOT="${ROOT:-}"
# shellcheck source=build_files/lib.sh
source "${CTX:-/ctx}/lib.sh"

sistema="${ROOT}/usr/lib/systemd/system"
reglas="${ROOT}/usr/lib/udev/rules.d/72-andromeda-al-conectar.rules"
echo "# Andromeda Linux — servicios que arrancan cuando se conecta lo que atienden (ver el paso 82)." >"${reglas}"

# --- Steam ------------------------------------------------------------------------
# Lo apaga el mismo programa que lo apaga en las cuentas que ya existían.
if [[ -f "${ROOT}/etc/skel/.config/autostart/steam.desktop" ]]; then
    if XDG_CONFIG_HOME="${ROOT}/etc/skel/.config" bash "${ROOT}/usr/libexec/andromeda-steam-callado"; then
        echo "::error::Bazzite cambió cómo abre Steam al iniciar sesión: hay que poner al día andromeda-steam-callado" >&2
        exit 1
    fi
fi

# --- input-remapper ---------------------------------------------------------------
if unit_file_exists system input-remapper.service; then
    systemctl --root="${ROOT:-/}" disable input-remapper.service
    # Su ventana lo llama por su nombre en el bus: con esto, al llamarlo arranca, sin pedir la contraseña.
    printf '[D-BUS Service]\nName=inputremapper.Control\nExec=/bin/false\nUser=root\nSystemdService=input-remapper.service\n' \
        >"${ROOT}/usr/share/dbus-1/system-services/inputremapper.Control.service"
    # Como ya no ocupa siempre ese nombre, que nadie más que el sistema lo pueda tomar.
    cat >"${ROOT}/usr/share/dbus-1/system.d/inputremapper.Control.conf" <<'FIN'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-BUS Bus Configuration 1.0//EN"
"http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig>
  <policy user="root">
    <allow own="inputremapper.Control"/>
  </policy>
  <policy context="default">
    <allow send_destination="inputremapper.Control"/>
  </policy>
</busconfig>
FIN
    # Con cada teclado, ratón o control que aparece (al encender, todos) corría un programa de Python que le
    # preguntaba al servicio qué ponerle. Ahora, solo si el servicio está: mientras corre existe esa carpeta.
    install -d "${sistema}/input-remapper.service.d"
    printf '[Service]\nRuntimeDirectory=input-remapper\n' >"${sistema}/input-remapper.service.d/10-andromeda.conf"
    regla="${ROOT}/usr/lib/udev/rules.d/99-input-remapper.rules"
    sed -i 's|RUN+="/bin/input-remapper-control |TEST=="/run/input-remapper", &|' "${regla}"
    grep -q 'TEST=="/run/input-remapper", RUN+=' "${regla}"
    # Al iniciar sesión pone las teclas guardadas. Sin ninguna, no hay nada que poner. (El nombre de la carpeta
    # lleva barras invertidas, que en Windows no caben en un repositorio: por eso se crea aquí.)
    sesion="${ROOT}/usr/lib/systemd/user/app-$(systemd-escape input-remapper-autoload)@autostart.service.d"
    install -d "${sesion}"
    printf '[Unit]\nConditionPathExistsGlob=%%E/input-remapper-2/presets/*/*.json\n' >"${sesion}/10-andromeda.conf"
fi

# --- cardwired --------------------------------------------------------------------
if unit_file_exists system cardwired.service; then
    install -d "${sistema}/cardwired.service.d"
    printf '[Service]\nExecCondition=/usr/libexec/andromeda-dos-graficas\n' >"${sistema}/cardwired.service.d/10-andromeda.conf"
    # El bus no lo despierta por su nombre, a propósito: Steam lo llama al abrirse para saber cuántas gráficas hay,
    # y sin respuesta entiende que una. Quien lo despierta es su ventana.
    acceso="${ROOT}/usr/share/applications/cardwire-gui.desktop"
    sed -i 's|^Exec=cardwire-gui|Exec=/usr/libexec/andromeda-despierta cardwired.service cardwire-gui|' "${acceso}"
    grep -q '^Exec=/usr/libexec/andromeda-despierta ' "${acceso}"
    # Una segunda gráfica que se conecta después, por Thunderbolt: que vuelva a contar.
    echo 'ACTION=="add", SUBSYSTEM=="drm", KERNEL=="card[0-9]|card[0-9][0-9]", TAG+="systemd", ENV{SYSTEMD_WANTS}+="cardwired.service"' >>"${reglas}"
fi

# --- ds-inhibit -------------------------------------------------------------------
if unit_file_exists system ds-inhibit.service; then
    systemctl --root="${ROOT:-/}" disable ds-inhibit.service
    install -d "${sistema}/ds-inhibit.service.d"
    printf '[Unit]\nStopWhenUnneeded=yes\n' >"${sistema}/ds-inhibit.service.d/10-andromeda.conf"
    # El panel táctil del control es, para Linux, un ratón: es lo que ds-inhibit calla, y aparece al final.
    echo 'ACTION=="add", SUBSYSTEM=="input", KERNEL=="mouse[0-9]*", DRIVERS=="playstation|sony", TAG+="systemd", ENV{SYSTEMD_WANTS}+="ds-inhibit.service"' >>"${reglas}"
fi
