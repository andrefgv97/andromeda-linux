# Canción matrioska

Una canción que se abre como muñeca rusa: por fuera suena completa; adentro trae sus pistas, luego el proyecto y, al centro, la primera idea.

Es una página que corre entera en el navegador, en la computadora o en el teléfono:

- **Se oye por capas.** Al abrir la muñeca la canción no se corta: cambia de entera a en partes en la misma muestra.
- **«Haz la tuya»** arma una con tus archivos (WAV, AIFF, FLAC, MP3 o M4A, la carpeta del proyecto, una nota de voz, una foto). No se sube nada.
- **Tú decides hasta dónde compartes:** solo la canción, o también lo de adentro.

Las muñecas son Sudo, talladas y pintadas con código. El dibujo está inspirado en el rayado, la técnica de los laqueros de Olinalá, Guerrero: una laca encima de otra, y la de arriba rayada con una espina montada en una pluma de guajolote. Aquí esa espina lee la canción, que va rayada en la faja.

## Verla

```sh
python3 -m http.server -d pagina
```

Y abre <http://localhost:8000>. Three.js y las letras vienen de internet; lo demás está aquí.

## Qué hay

| Carpeta | Qué es |
|---|---|
| `pagina/` | La página. `matrioska.js` escribe y lee el formato, `flac.js` comprime sin perder nada, `sonido.js` toca, `munecas.js` y `escena.js` dibujan |
| `cancion/` | «Dos millones de años», la canción de muestra: un programa que toca cada instrumento |
| `pruebas/` | El formato contra ffmpeg, y la página en un navegador |
| `FORMATO.md` | Cómo es el archivo por dentro, para hacer otros programas que lo abran |

La canción se vuelve a hacer así (pide numpy, scipy, numba y ffmpeg):

```sh
python3 cancion/cancion.py /tmp/cancion ../ambiente
node cancion/muestra.cjs /tmp/cancion ../ambiente pagina           # lo que usa la página
node cancion/arma.cjs /tmp/cancion ../ambiente /tmp/cancion.mka    # una matrioska completa, desde la terminal
```

Y las pruebas:

```sh
for p in flac archivos matrioska larga; do node pruebas/$p.cjs; done
npm i --no-save three@0.187.0 @fontsource/almendra @fontsource/alegreya-sans
python3 pruebas/sonido.py /tmp/cancion /tmp/cancion.mka            # estas tres usan Playwright con Chromium
python3 pruebas/recorre.py /tmp/cancion /tmp/fotos movil
python3 pruebas/fugas.py
```

## Licencia

El código es GPL-2.0-or-later. Sudo es CC BY-NC 4.0 (ver [MASCOTA.md](../../MASCOTA.md)).
