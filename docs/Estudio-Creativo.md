# Del estudio a Andromeda Engine

## Instrumentos y efectos

En **Modo Estudio**, pulsa **Andromeda** en la fila inferior del rack. Se abre la pestaña **Tocar** de **Preparar el estudio**. Desde ahí puedes trabajar con tus copias locales de **Andromeda Phantom FX** y **Orquesta Fantasma**. Pulsa **Elegir HTML** para vincular el archivo de confianza y después **Abrir**. **Desvincular** conserva el archivo original. El acceso web a FX Lite es opcional.

**Plugins** muestra las coincidencias de Andromeda entre los paquetes nativos de Linux VST3, LV2, CLAP y VST2. La identificación usa los nombres del archivo y las carpetas del paquete y, cuando está disponible en VST3, el fabricante declarado en `moduleinfo.json`. Comprueba la procedencia antes de usar un plugin. La detección solo lee archivos. Pulsa **Abrir Ardour**, vuelve a explorar los plugins en el DAW y elige el efecto o instrumento que desees cargar.

## Entregar una pista al juego

1. En **Tocar**, pulsa **Enviar música a Engine**. La pestaña **Engine** también se puede abrir directamente desde **Preparar el estudio**.
2. Verifica la carpeta de destino. Si hace falta, pulsa **Elegir proyecto** y selecciona `project.godot` de Andromeda Engine o Godot. Es el mismo destino que usa Creación 3D para las escenas de Prisma.
3. Exporta tu mezcla en WAV PCM estándar u Ogg Vorbis, mono o estéreo. Si el DAW produce WAV Extensible, selecciona WAV PCM estándar de 16 bits u Ogg Vorbis.
4. Una vez terminada la grabación, pulsa **Elegir y copiar pista**. La copia queda en `res://Musica/`. El programa conserva el archivo original y añade un sufijo si el nombre ya existe. Durante una prueba de sonido o en Modo Escenario, la entrega queda bloqueada.
5. En el editor, espera la importación y asigna el recurso a un nodo `AudioStreamPlayer`. Para una fuente localizada dentro de la escena, usa `AudioStreamPlayer3D`.

El envío comprueba la estructura básica del archivo sin reproducirlo ni convertirlo. Se mantiene la configuración de audio del estudio. El editor realiza la decodificación final.

### Desde la terminal

```bash
andromeda preparar proyecto
andromeda preparar estado
andromeda preparar enviar-audio "/ruta/Mezcla final.wav"
```

El primer comando abre un selector. Puedes omitirlo si ya elegiste el proyecto de destino en Creación 3D. El último devuelve la ruta del archivo, el recurso, el formato, los canales y la frecuencia de muestreo en JSON.
