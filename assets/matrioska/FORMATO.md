# El archivo de una canción matrioska (versión 1)

Es un Matroska (`.mka`) normal con otro `.mka` adentro, que a su vez puede traer otro. Quien no sabe que hay más, abre el archivo y oye la canción.

Se recomienda llamarlo `Título.matrioska.mka`.

## Las muñecas

De afuera hacia adentro. Solo la primera es obligatoria; las que falten se saltan.

| `muneca` | Qué trae |
|---|---|
| `cancion` | La mezcla terminada |
| `pistas` | La mezcla y cada pista por separado |
| `taller` | El proyecto, en un adjunto `proyecto.zip`, y sus datos: programa, tempo, compás, tono |
| `semilla` | La primera idea: su audio, una foto (`foto.jpg`) y unas palabras |

Cada una es un archivo Matroska completo, que suena por su cuenta si se saca. La que no tiene audio propio lleva una pista corta llamada «Toc, toc».

## El audio

- FLAC (`A_FLAC`), a los bits y la velocidad del original. Al volver a sacarlo es idéntico.
- La muñeca `pistas` sigue el borrador [«MKA Stem»](https://datatracker.ietf.org/doc/draft-swhited-mka-stems/): etiqueta global `STEM_VERSION` = `1.0`; la primera pista es la mezcla (activada y por omisión) y las demás, las partes (desactivadas), con `STEM_USE`, `STEM_COLOR` y `STEM_TYPE`. Todas miden lo mismo.
- Los racimos duran dos segundos y llevan todas las pistas. El índice (`Cues`) va al principio.

## La carta

Cada muñeca lleva un adjunto `matrioska.json`:

```json
{
  "matrioska": 1,
  "muneca": "cancion",
  "titulo": "Dos millones de años",
  "artista": "Sudo",
  "hecha": "2026-12-27",
  "datos": { "tempo": 108, "compas": "3/4", "tono": "Do menor" },
  "onda": "360 valores de 0 a 255, en base64",
  "letra": "solo en la semilla: cómo nació",
  "pistas": [{ "nombre": "Bajo", "que": "bajo", "color": "#E89A1E", "onda": "…" }],
  "dentro": { "archivo": "Las pistas.mka", "muneca": "pistas", "bytes": 12980211 }
}
```

En el taller, `datos` lleva además `programa`, `notas` y `archivos` (los nombres de lo que trae `proyecto.zip`). Eso no se repite en las de afuera, para que compartir solo la canción no cuente con qué se hizo.

`dentro` es `null` en la última. Todo es opcional menos `matrioska` y `muneca`; si falta la carta, también se abre: se toma por el tipo de pistas que trae.

## Cómo va una adentro de otra

- **Si pesa hasta 48 MB,** es un adjunto de Matroska con tipo `audio/matroska`. La saca cualquier programa que saque adjuntos (`mkvextract`, `ffmpeg -dump_attachment`).
- **Si pesa más,** va al final del segmento, en un elemento propio de primer nivel con el identificador `0x1D4D5452`. Los demás programas se lo saltan. Se hace así porque muchos reproductores cargan los adjuntos completos en la memoria, y FFmpeg no acepta los que pasan de 256 MB.

En los dos casos la de adentro queda entera y seguida, y un adjunto `LEEME.txt` dice en qué byte empieza y cuánto mide, para sacarla sin ningún programa especial:

```sh
tail -c +POSICION cancion.mka | head -c TAMAÑO > "Las pistas.mka"
```

## Compartir hasta cierta muñeca

Se rehacen los adjuntos de cada una desde esa hacia afuera, sin tocar el audio. Lo que no se comparte no queda en el archivo: ni su contenido ni su nombre.
