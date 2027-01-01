#!/usr/bin/env bash
# Solo para el sistema temporal del instalador. Recibe un SquashFS de la ISO ya verificada.
# Si Fedora ya corrigió la etiqueta, no genera un segundo archivo.
set -euo pipefail
aqui=$(dirname "$(realpath "$0")")
imagen="${1:?se necesita install.img}"
salida="${2:?se necesita la ruta de salida}"
[[ ! -e $salida && ! -L $salida ]] || exit 1
accion="$(sqfs2tar -r . -d usr/lib/systemd/systemd "$imagen" |
    python3 -B "$aqui/contextos-instalador.py" examinar)"
if [[ $accion == conservar ]]; then
    echo "Fedora ya etiqueta systemd como init_exec_t. Se conserva la imagen original."
    exit 0
fi
[[ $accion == corregir ]]
temporal="$(mktemp -d "$(dirname "$salida")/contextos.XXXXXXXX")"
trap 'rm -rf "$temporal"' EXIT
# Usar las reglas de esta ISO, nunca las del sistema que la construye.
for f in file_contexts file_contexts.subs_dist file_contexts.homedirs; do
    unsquashfs -cat "$imagen" "etc/selinux/targeted/contexts/files/$f" >"$temporal/$f"
done
sqfs2tar -r . "$imagen" |
    python3 -B "$aqui/contextos-instalador.py" corregir \
        --contextos "$temporal/file_contexts" --huella "$temporal/sha256" |
    tar2sqfs -s -q -e -j 4 -c zstd -X level=7 "$temporal/nueva.img"
sqfs2tar -r . "$temporal/nueva.img" |
    python3 -B "$aqui/contextos-instalador.py" verificar --huella "$temporal/sha256"
mv "$temporal/nueva.img" "$salida"
