#!/usr/bin/bash
# Dibuja los temas completos y los deja en system_files/, listos para la imagen.
#
#   assets/temas/generar.sh            todos
#   assets/temas/generar.sh lino       solo ese
#   assets/temas/generar.sh lino --foto
#                                      solo las muestras de Ajustes y Despegue, con la foto de
#                                      assets/temas/vistas/<tema>.jpg
#
# Necesita Python 3 con numpy, opencv, pillow, cairocffi e imagequant. Cada tema es una clase (lino.py) sobre
# las piezas comunes: materiales.py (cuero, latón, madera…), piezas.py (marcos que se estiran sin
# deformarse) y pieles.py (cada botón, lista y barra). El resultado es siempre el mismo, letra por
# letra: si no cambió el dibujo, no cambian los archivos.
#
# SPDX-FileCopyrightText: 2026 Andromeda Linux
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
raiz="$(cd "${aqui}/../.." && pwd)"
compartido="${raiz}/system_files/usr/share"
estilo="${raiz}/system_files/usr/lib64/qt6/qml/org/andromeda/estilo"

foto=0
temas=()
for a in "$@"; do
    if [[ "${a}" == --foto ]]; then foto=1; else temas+=("${a}"); fi
done
if ((${#temas[@]} == 0)); then
    temas=(cosmico lino metal papel cristal consola mercury mercuryclaro)
fi

cd "${aqui}"
export PYTHONDONTWRITEBYTECODE=1
for tema in "${temas[@]}"; do
    echo "── ${tema}"
    if ((foto)); then
        python3 tema.py "${tema}" "${compartido}" muestras
        continue
    fi
    python3 tema.py "${tema}" "${compartido}"
    # Que ninguna pieza se asome por la orilla y deje rendijas (si está PyQt6).
    if python3 -c 'import PyQt6.QtSvg' 2>/dev/null; then
        python3 revisa.py "${compartido}" "${tema}"
    fi
    python3 carpetas.py "${tema}" "${compartido}/icons"
    python3 fondos.py "${tema}" "${compartido}/plasma/wallpapers/org.andromeda.mesa/contents/images" "${compartido}/wallpapers"
    python3 capas.py "${tema}" "${compartido}/plasma/wallpapers/org.andromeda.capas/contents/images" "${compartido}/wallpapers"
    # Los del cósmico son los de siempre, sin carpeta: también los usan las ventanas propias.
    objetos="${estilo}/${tema}"
    [[ "${tema}" == cosmico ]] && objetos="${estilo}"
    mkdir -p "${objetos}"
    python3 objetos.py "${tema}" "${objetos}"
done
