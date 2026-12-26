#!/usr/bin/env bash
# Prueba la Cuarentena de verdad: enciende la máquina desechable con el núcleo de la imagen y
# deja que el ladrón de mentira haga lo suyo. Corre en un contenedor de la imagen, como una
# persona cualquiera. Con /dev/kvm tarda segundos; sin él (ARM), unos minutos.
# Aquí hay internet, así que de paso un agente instala un programa en su cabina, con Homebrew.
#
#   podman run --rm --privileged --device /dev/kvm -v ./pruebas:/pruebas:ro IMAGEN bash /pruebas/maquina.sh
#
# Con CON_WINE=si baja Wine de Flathub y prueba también un programa de Windows. Los paquetes y los
# programas que se prueban son de juguete, hechos por fabrica.py: nunca programas malos de verdad.
set -euo pipefail

persona=prueba
id "${persona}" >/dev/null 2>&1 || useradd --create-home --home-dir "/var/lib/${persona}" "${persona}"
copia="$(mktemp -d)"
cp -R "$(dirname "$0")/." "${copia}/"
chmod -R a+rX "${copia}"
cd "${copia}"
if [[ -w /dev/kvm ]]; then echo "Con KVM"; else echo "Sin KVM: emulada"; fi
if [[ "${CON_WINE:-}" == si && -w /dev/kvm && "$(uname -m)" == x86_64 ]]; then
    flatpak install -y --noninteractive --system --no-related flathub org.winehq.Wine//stable ||
        echo "::warning title=Cuarentena::Flathub no contestó: sin probar los programas de Windows"
fi
persona() { # persona VARIABLE=VALOR… PRUEBA: como ella, y con una carpeta personal
    setpriv --reuid "${persona}" --regid "${persona}" --init-groups env -i PATH=/usr/bin:/usr/sbin HOME="/var/lib/${persona}" USER="${persona}" \
        LANG=es_MX.UTF-8 ANDROMEDA_RAIZ=/ "${@:1:$#-1}" python3 -B -W ignore::ResourceWarning -m unittest -v "${!#}"
}
time persona ANDROMEDA_PRUEBA_RED=1 test_taller.ConInternet
time persona ANDROMEDA_PRUEBA_MAQUINA=1 ANDROMEDA_CUARENTENA_CONSOLA="/tmp/consola-${persona}.txt" test_cuarentena.Maquina || {
    codigo=$?
    tail -c 6000 "/tmp/consola-${persona}.txt" || true
    exit "${codigo}"
}
