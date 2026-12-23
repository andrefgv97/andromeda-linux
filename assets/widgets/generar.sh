#!/usr/bin/env bash
# Vuelve a generar las imágenes de los widgets de Andromeda (módulo QML
# org.andromeda.estilo) y las deja en system_files/. Requiere python3 con numpy,
# pillow, opencv y cairocffi.
#   assets/widgets/generar.sh
set -euo pipefail
aqui="$(cd "$(dirname "$0")" && pwd)"
raiz="$(cd "${aqui}/../.." && pwd)"
estilo="${raiz}/system_files/usr/lib64/qt6/qml/org/andromeda/estilo"

python3 "${aqui}/generar.py" "${estilo}"
python3 "${aqui}/../temas/objetos.py" cosmico "${estilo}"
# La galaxia que gira sobre el vinilo de «Sonando ahora» es la del fondo, en chico.
python3 - "${raiz}/system_files/usr/share/plasma/wallpapers/org.andromeda.cosmos/contents/images/disco.png" "${estilo}" <<'PY'
import sys
from PIL import Image
disco = Image.open(sys.argv[1])
for lado, sufijo in ((110, ""), (220, "@2x")):
    disco.resize((lado, lado), Image.LANCZOS).save(f"{sys.argv[2]}/galaxia{sufijo}.png", optimize=True)
PY
