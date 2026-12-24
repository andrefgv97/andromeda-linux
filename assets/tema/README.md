# Tema «Andromeda cósmico»: cómo se hacen sus recursos

Todo lo del tema se genera con números, sin fotos ni sonidos ajenos:

| Archivo | Hace |
|---|---|
| `galaxia.py` | El cielo con nebulosas y estrellas, el disco-galaxia (con surcos de vinilo), M32, M110 y las estrellas que titilan |
| `componer.py` | El fondo fijo, con las mismas medidas que usa el fondo animado (`main.qml`) |
| `splash_y_vistas.py` | El vinilo y el brazo de la pantalla de bienvenida y las vistas previas del tema global |
| `sonidos.py` | Los sonidos de cada tema (los seis primeros, los mismos de los pads del lienzo de diseño), como temas de sonido freedesktop |
| `generar.sh` | Corre todo y copia el resultado a `system_files/` |

Para regenerar: `assets/tema/generar.sh` (python3 con numpy, scipy y pillow; ffmpeg con libvorbis).

Las letras vienen de google/fonts: Syncopate y Permanent Marker (licencia Apache 2.0), y Tomorrow y Courier Prime (licencia SIL OFL 1.1). Sus licencias van en `/usr/share/licenses/andromeda-fonts/`.
