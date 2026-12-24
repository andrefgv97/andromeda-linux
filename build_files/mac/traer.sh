#!/usr/bin/env bash
# traer.sh COMMIT — trae los controladores para Mac con chip T2, tal cual, de un punto exacto
# de la historia de KaiT2en, y los deja en kait2en/.
#
# Van copiados en la repo, y no se bajan al compilar, por tres razones: se puede leer aquí mismo
# todo lo que corre dentro del núcleo, la compilación no depende de que otra página siga viva, y
# su licencia (GPL) pide que el código acompañe a los programas.
#
# Cuando un núcleo nuevo cambie algo y dejen de compilar: correr esto con el último commit de
# https://github.com/kaiT2en/KaiT2en-Fedora, leer qué cambió (git diff) y probar.
set -euo pipefail

origen=https://github.com/kaiT2en/KaiT2en-Fedora
commit="${1:?Falta el commit (los 40 caracteres)}"
[[ "${commit}" =~ ^[0-9a-f]{40}$ ]] || { echo "Un commit son 40 caracteres: ${commit}" >&2; exit 1; }

aqui="$(cd "$(dirname "$0")" && pwd)"
temporal="$(mktemp -d)"
trap 'rm -rf "${temporal}"' EXIT

# git comprueba lo que baja contra el nombre del commit: si algo cambió en el camino, falla.
git -C "${temporal}" init -q
git -C "${temporal}" fetch -q --depth 1 "${origen}" "${commit}"
git -C "${temporal}" -c advice.detachedHead=false checkout -q FETCH_HEAD
[[ "$(git -C "${temporal}" rev-parse HEAD)" == "${commit}" ]]

# Teclado, trackpad, Touch Bar, sonido, ventiladores, batería, suspensión y las dos gráficas; los
# perfiles de sonido de cada modelo, y las licencias. Lo demás (sus apps, su marca, su instalador)
# se queda allá.
de_aqui=(
    modules/apple-t2-bridge modules/apple-t2-alsa-ucm-conf modules/t2touchbar
    modules/t2_precision_trackpad modules/t2_trackpad_actuator modules/t2smc modules/t2sbs
    modules/t2smp modules/t2gmux modules/t2mfi_fastcharge
    dsp/config dsp/integration/wireplumber dsp/profiles dsp/tools dsp/README.md
    AUTHORS LICENSE LICENSES LICENSING.md
)
rm -rf "${aqui:?}/kait2en"
mkdir "${aqui}/kait2en"
tar -C "${temporal}" -cf - "${de_aqui[@]}" | tar -C "${aqui}/kait2en" -xf -
# Sus .gitignore esconderían archivos en esta repo.
find "${aqui}/kait2en" \( -name .gitignore -o -name '.checkpatch*' -o -name dkms.conf \) -delete
printf '%s %s\n' "${origen}" "${commit}" >"${aqui}/kait2en/PROCEDENCIA"
echo "Listo: KaiT2en ${commit:0:12}, $(du -sh --apparent-size "${aqui}/kait2en" | cut -f1)"
