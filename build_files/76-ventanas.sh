#!/usr/bin/env bash
# Paso 76 — A cada ventana de Andromeda, su propio programa.
#
# Despegue, Ecos, Cabinas, Cuarentena, los Modos, el Modo Estudio, el Modo Escenario, ¿Por qué no suena?, Actualizar, Agujero Negro
# y Constelaciones son plasmoides que se abren en su propia ventana con plasmawindowed. Ese programa
# es de instancia única y siempre se presenta con el mismo nombre: abrir Cabinas cerraba Ecos, y en el dock todas salían como
# «Plasma en ventanas», con su ícono. Aquí cada una recibe una copia con su nombre
# (80 KB; en ostree, archivos iguales ocupan una sola vez): la barra de tareas compara el
# nombre del ejecutable con el StartupWMClass del acceso del menú y así sabe cuál es.
#
# Las abre /usr/libexec/andromeda-ventana. ROOT permite probar el script sobre una copia
# del sistema (vacío = la imagen real).
set -xeuo pipefail

ROOT="${ROOT:-}"

if [[ -s "${TALLER:-/run/taller}/andromeda-fp32" ]]; then
    install -Dm0755 "${TALLER:-/run/taller}/andromeda-fp32" "${ROOT}/usr/libexec/andromeda-fp32"
    install -Dm0644 "${TALLER:-/run/taller}/fp32.spv" "${ROOT}/usr/share/andromeda/fp32.spv"
fi

carpeta="${ROOT}/usr/libexec/andromeda-ventanas"
install -d -m 0755 "${carpeta}"
for ventana in despegue ecos cabinas cuarentena preparar creadores radeon estudio modos suena escenario actualizar agujero constelaciones; do
    install -m 0755 "${ROOT}/usr/bin/plasmawindowed" "${carpeta}/andromeda-${ventana}"
done

# Las caras del Cubo van a pantalla completa, con un programa propio que llega hecho de la etapa
# «taller» del Containerfile (ver build_files/cubo), junto con el motor de sonido del Estudio. Sin él
# no hay cómo abrirlas: se quitan enteras, con el Cubo que gira y su botón, para no dejar algo que no abre.
if [[ -s "${TALLER:-/run/taller}/andromeda-cara" ]]; then
    install -Dm755 -t "${ROOT}/usr/libexec" "${TALLER:-/run/taller}"/andromeda-{cara,consola}
    systemctl --root="${ROOT:-/}" enable andromeda-cerrojos.socket
else
    rm -rf "${ROOT}/usr/share/andromeda/caras" "${ROOT}"/usr/share/applications/andromeda-{papel,consola,juegos,fantasma,torre,cubo}.desktop \
        "${ROOT}/usr/share/kwin/effects/andromeda_cubo" "${ROOT}/usr/share/plasma/plasmoids/org.andromeda.cubo" \
        "${ROOT}/usr/share/dbus-1/services/org.andromedalinux.Consola.service" \
        "${ROOT}"/usr/lib/systemd/system/andromeda-cerrojos.{socket,service} "${ROOT}/usr/libexec/andromeda-cerrojos"
fi

# El actualizador de Bazzite hace lo mismo con otra ventana, y además ofrece pasarse a las
# imágenes de Bazzite, sin nada de Andromeda. Se queda instalado (Steam y ujust lo llaman),
# pero en el menú va «Actualizar Andromeda».
otro="${ROOT}/usr/share/applications/io.github.rfrench3.bazzite-updater.desktop"
if [[ -s "${otro}" ]] && ! grep -q '^NoDisplay=' "${otro}"; then
    sed -i '/^\[Desktop Entry\]/a NoDisplay=true' "${otro}"
fi
