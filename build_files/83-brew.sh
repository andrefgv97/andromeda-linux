#!/usr/bin/env bash
# Los perfiles de Bazzite también se cargan en la pantalla de acceso de
# Plasma. No ejecutar ni inspeccionar allí archivos de la cuenta de usuario.
set -euo pipefail
for perfil in "${ROOT:-}"/etc/profile.d/{brew,brew-bash-completion}.sh; do
    [[ -f $perfil ]] || continue
    grep -q '^# Andromeda: Homebrew en la cuenta propietaria$' "$perfil" && continue
    tmp=$(mktemp)
    cat >"$tmp" <<'PERFIL'
# Andromeda: Homebrew en la cuenta propietaria
# No ejecutar complementos o shellenv modificables por otra cuenta.
case "${0##*/}" in
    wayland-session|Xsession|plasmalogin*|sddm*) return 0 ;;
esac
if [ "${EUID:-$(id -u)}" -lt 1000 ]; then return 0; fi
if [ -r /proc/self/attr/current ]; then
    case "$(tr -d '\000' </proc/self/attr/current 2>/dev/null)" in
        *:xdm_t:*|*:xdm_session_t:*) return 0 ;;
    esac
fi
[ -O /home/linuxbrew/.linuxbrew ] || return 0
PERFIL
    cat "$perfil" >>"$tmp"
    cat "$tmp" >"$perfil"
    rm -f "$tmp"
    bash -n "$perfil"
done
