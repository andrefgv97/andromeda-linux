#!/usr/bin/env bash
# taller.sh DESTINO — los controladores y el sonido para Mac con chip T2.
#
# Corre en la etapa «taller» del Containerfile, que no llega a la imagen, y solo para la variante
# andromeda: esas Mac llevan gráficas de Intel y AMD, nunca de NVIDIA.
#
# Si un núcleo nuevo cambia algo y no compilan, la variante no se publica: una Mac que se
# actualizara a una versión sin ellos se quedaría sin teclado. Las otras variantes siguen su camino.
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
destino="$1/mac"
if [[ "${IMAGE_NAME:-}" != andromeda ]]; then
    echo "Los controladores para Mac van solo en la variante andromeda."
    exit 0
fi

mapfile -t nucleos < <(find /usr/lib/modules -mindepth 1 -maxdepth 1 -type d -printf '%f\n')
((${#nucleos[@]} == 1))
cabeceras="/usr/src/kernels/${nucleos[0]}"
# Bazzite trae las de su núcleo. Las de otra versión harían controladores que no abren.
[[ -f "${cabeceras}/Module.symvers" ]] || {
    echo "La base no trae las cabeceras de su núcleo (${nucleos[0]})" >&2
    exit 1
}
dnf5 -y install --setopt=install_weak_deps=False gcc make elfutils-libelf-devel
mkdir -p "${destino}"
bash "${aqui}/compila.sh" "${cabeceras}" "${destino}/nucleo"

# Los ajustes de sonido de cada modelo, con la herramienta de quien los hizo.
sonido="$(mktemp -d)"
cp -R "${aqui}/kait2en/dsp" "${sonido}/dsp"
python3 -B "${sonido}/dsp/tools/build.py" --datadir /usr/share
hecho="${sonido}/dsp/build"
# PipeWire arma esto al encender, quizá antes de que aparezca la tarjeta de sonido. Sin «linger»,
# WirePlumber no espera: como no la encuentra, quita la salida de las bocinas.
python3 -B - "${hecho}"/pipewire/*.conf <<'FIN'
import json, sys
for archivo in sys.argv[1:]:
    ajuste = json.load(open(archivo, encoding="utf-8"))
    for modulo in ajuste["context.modules"]:
        toca = modulo["args"].get("playback.props", {})
        if "node.dont-fallback" in toca:
            toca["node.linger"] = "true"
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(ajuste, f, ensure_ascii=False, indent=2)
        f.write("\n")
FIN
mkdir -p "${destino}"/raiz/usr/{lib/udev/rules.d,share/{t2-dsp,wireplumber/{wireplumber.conf.d,scripts},alsa}}
find "${hecho}/profiles" -type f ! -name '*.wav' -delete        # lo demás ya va dentro de cada .conf
cp -R "${hecho}"/{profiles,pipewire,models.json} "${destino}/raiz/usr/share/t2-dsp/"
cp "${hecho}/51-t2-dsp.conf" "${destino}/raiz/usr/share/wireplumber/wireplumber.conf.d/"
cp "${sonido}/dsp/integration/wireplumber/t2-default-output.lua" "${destino}/raiz/usr/share/wireplumber/scripts/"
cp "${hecho}/89-t2-dsp.rules" "${destino}/raiz/usr/lib/udev/rules.d/"
cp -R "${aqui}/kait2en/modules/apple-t2-alsa-ucm-conf/ucm2" "${destino}/raiz/usr/share/alsa/ucm2"
rm -rf "${sonido}"
find "${destino}/raiz" -type d -exec chmod 0755 {} +
find "${destino}/raiz" -type f -exec chmod 0644 {} +
