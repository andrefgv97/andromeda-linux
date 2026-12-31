#!/usr/bin/env bash
# Pruebas del lector que se instala únicamente en la VM automática.
set -euo pipefail
aqui=$(dirname "$(realpath "$0")")
temporal=$(mktemp -d)
trap 'rm -rf "$temporal"' EXIT
sed -n '/^registrar_avc() (/,/^# Espera a que termine/p' "$aqui/test.ks.in" >"$temporal/funciones"
# shellcheck disable=SC1091
source "$temporal/funciones"
journalctl() {
    [[ ${falla:-0} == 0 ]] || return 1
    case " $* " in
        *" --sync "*) return 0 ;;
        *" -o json "*) cat "$temporal/plasma" ;;
        *) cat "$temporal/diario" ;;
    esac
}
: >"$temporal/diario"
if registrar_avc avc_denegados; then exit 1; fi
if registrar_plasma 1000; then exit 1; fi
echo "Iniciando el sistema" >>"$temporal/diario"
[[ $(registrar_avc avc_denegados) == avc_denegados=0 ]]
if falla=1 registrar_avc avc_denegados; then exit 1; fi
for _ in {1..8}; do echo 'audit: AVC avc:  denied  { mac_admin } comm="chcon"'; done >>"$temporal/diario"
for _ in {1..3}; do echo 'audit: AVC avc:  denied  { execute } comm="wayland-session"'; done >>"$temporal/diario"
registrar_avc avc_denegados >"$temporal/avc"
grep -qx 'avc_denegados=11' "$temporal/avc"
[[ $(grep -c '^avc: ' "$temporal/avc") == 11 ]]
cat >"$temporal/plasma" <<'JSON'
{"MESSAGE":"Started andromeda-tema.path - Seguir al tema de Andromeda.","PRIORITY":"6"}
{"MESSAGE":"The fullRepresentation of \"org.andromeda.modos\" is not an Item","PRIORITY":"4"}
{"MESSAGE":"The fullRepresentation of \"org.andromeda.ambiente\" is not an Item","PRIORITY":"6"}
{"MESSAGE":"The fullRepresentation of \"org.andromeda.actualizar\" is not an Item","PRIORITY":"4"}
{"MESSAGE":"The fullRepresentation of \"org.andromeda.cubo\" is not an Item","PRIORITY":"4"}
JSON
registrar_plasma 1000 >"$temporal/mensajes"
[[ $(grep -c '^escritorio_aviso: ' "$temporal/mensajes") == 4 ]]
[[ $(grep -c '^escritorio_info: ' "$temporal/mensajes") == 1 ]]
if falla=1 registrar_plasma 1000; then exit 1; fi
echo 'OK: se distinguen las 11 denegaciones, los 4 avisos de Plasma y el inicio del servicio.'
