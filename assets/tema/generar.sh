#!/usr/bin/env bash
# Vuelve a generar las imágenes y los sonidos del tema «Andromeda cósmico» y los copia
# a system_files/. Requiere python3 con numpy, scipy y pillow, y ffmpeg con libvorbis.
#   assets/tema/generar.sh
set -euo pipefail
aqui="$(cd "$(dirname "$0")" && pwd)"
raiz="$(cd "${aqui}/../.." && pwd)"
export SALIDA="${aqui}/salida"
compartido="${raiz}/system_files/usr/share"
lnf="${compartido}/plasma/look-and-feel/org.andromeda.cosmico.desktop/contents"
fondo="${compartido}/plasma/wallpapers/org.andromeda.cosmos/contents/images"
estatico="${compartido}/wallpapers/AndromedaCosmico/contents"

python3 "${aqui}/galaxia.py"
cp "${SALIDA}"/{cielo.jpg,disco.png,m32.png,m110.png,estrellas-a.png,estrellas-b.png} "${fondo}/"
python3 "${aqui}/fugaces.py" "${fondo}"

python3 - "${aqui}" "${estatico}" "${lnf}/splash/images" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from componer import componer, SAL
from PIL import Image
estatico, splash = sys.argv[2], sys.argv[3]
grande = componer(3840, 2160)
for w, h in [(3840, 2160), (2560, 1440), (1920, 1080)]:
    im = grande if w == 3840 else grande.resize((w, h), Image.LANCZOS)
    im.save(f'{estatico}/images/{w}x{h}.jpg', quality=90, subsampling=0, optimize=True)
grande.resize((640, 360), Image.LANCZOS).save(f'{estatico}/screenshot.png', optimize=True)
Image.open(SAL + 'cielo.jpg').resize((1920, 1080), Image.LANCZOS).save(f'{splash}/cielo.jpg', quality=88, optimize=True)
Image.open(SAL + 'disco.png').resize((1024, 1024), Image.LANCZOS).save(f'{splash}/disco.png', optimize=True)
PY

mkdir -p "${SALIDA}/splash"
python3 "${aqui}/splash_y_vistas.py" "${SALIDA}/splash"
cp "${SALIDA}/splash/vinilo.png" "${SALIDA}/splash/brazo.svg" "${lnf}/splash/images/"
# (Las otras dos muestras son fotos del escritorio de verdad: assets/temas/generar.sh cosmico --foto)
cp "${SALIDA}/splash/splash.png" "${lnf}/previews/"

rm -rf "${SALIDA}/sonidos"
python3 "${aqui}/sonidos.py" "${SALIDA}/sonidos"
for tema in "${SALIDA}"/sonidos/andromeda-*; do
    rm -rf "${compartido}/sounds/$(basename "${tema}")"
    cp -a "${tema}" "${compartido}/sounds/"
done
echo "Listo: recursos del tema regenerados."
