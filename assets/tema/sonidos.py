#!/usr/bin/env python3
"""Andromeda Linux — los sonidos de fábrica de los seis temas, cada uno en su tono de casa.

    python3 assets/tema/sonidos.py DESTINO     escribe DESTINO/andromeda-TEMA/stereo/*.oga

Las recetas están en la imagen (python/andromeda/sonidos.py), porque el Sistema afinado las
vuelve a usar para llevarlos a la tonalidad de una canción. Requiere numpy y libsndfile.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "system_files/usr/share/andromeda/python"))
from andromeda import sonidos  # noqa: E402

if __name__ == "__main__":
    for tema in sonidos.TEMAS:
        sonidos.escribir_tema(tema, sys.argv[1])
        print("tema", tema, "listo")
