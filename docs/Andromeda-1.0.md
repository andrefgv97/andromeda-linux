# Andromeda Linux 1.0 · De la primera toma al escenario

Con Andromeda instalada, abre **Preparar el estudio** desde el menú, en la última pantalla de Despegue o con `andromeda preparar`. Puedes completar los cuatro pasos sin conexión.

## 1. Conecta tu instrumento

1. **Audio.** Baja el volumen, conecta la interfaz y pulsa **Actualizar**. Elige la entrada y la salida de la misma interfaz. Si un programa mantiene la ruta anterior, revisa las conexiones en **qpwgraph**. La pedalera **¿Por qué no suena?** te ayuda a localizar el corte.
2. **MIDI.** Pulsa **Probar MIDI** junto al puerto del controlador. Toca una tecla o mueve una perilla en los siguientes ocho segundos. Si llega señal pero falta sonido, crea una pista con un instrumento en Ardour y conecta el teclado a esa pista.
3. **Plugins.** Elige la edición Linux para tu arquitectura y sigue las instrucciones y la licencia del fabricante. Si la instalación es manual, abre la carpeta personal del formato, copia el paquete completo y vuelve a buscar plugins en tu DAW. La guía inspecciona VST3, LV2, CLAP y VST2 sin ejecutarlos. Comprueba la compatibilidad en el DAW.
4. **Tocar.** Elige tu copia HTML de confianza de **Andromeda Phantom FX** u **Orquesta Fantasma**. La guía recuerda la ruta y conserva el archivo si lo desvinculas. Con Internet también puedes abrir [FX Lite](https://andromedaphantom.com/fx-lite/).

## 2. Encuentra un búfer estable

Cierra el DAW y pulsa **Probar** en Modo Estudio. Para dedicar un minuto a cada tamaño de búfer, usa `andromeda estudio probar --segundos 60`.

Revisa las muestras, la frecuencia y los cortes de cada etapa. Si el resultado es **inconcluso**, atiende el aviso y repite. Si recomienda 128 muestras, usa `andromeda estudio buffer 128`, activa el modo con `andromeda estudio on` y ensaya tu proyecto más exigente. Si oyes cortes, prueba con 256 muestras.

### Mide la ida y vuelta con un cable

A 48 kHz, 128 muestras duran 2.67 ms por ciclo. La [latencia de ida y vuelta](https://manual.ardour.org/synchronization/latency-and-latency-compensation/) incluye además el recorrido por la interfaz. Para medirla con el búfer elegido, deja activo el Modo Estudio.

1. Cierra el DAW, baja la ganancia y desconecta monitores y audífonos. Desactiva la monitorización directa y la alimentación phantom.
2. Une una **salida de línea** libre a una **entrada de línea** de la misma interfaz. Evita salidas de potencia, entradas de micrófono y retornos virtuales. Si dudas de los conectores, omite esta prueba.
3. Ejecuta `andromeda estudio latencia`. Elige ambos puertos y verifica el recorrido antes de escribir `CABLE`. Para listar los puertos sin emitir pulsos usa `andromeda estudio latencia --json`.
4. Anota la mediana de los tres pulsos, la frecuencia y el búfer. Retira el cable antes de reconectar los monitores.

Al terminar la sesión, usa `andromeda estudio off`.

## 3. Ensaya el concierto

Guarda las letras en `Música/Letras` en texto, LRC o ChordPro. Ordénalas en el camerino o escribe un título por línea en `Repertorio.txt` dentro de esa carpeta.

Ejecuta `andromeda escenario revisar`. Comprueba las letras pendientes, la entrada de los visuales, la salida de audio y la batería. En **Modo Escenario**, asigna las pantallas del atril y del telón. Ensaya con el proyector y el pedal conectados.

| Teclas | Acción |
| --- | --- |
| AvPág y RePág | Avanzar y retroceder en la letra |
| N y P | Canción siguiente y anterior |
| B | Fundir el telón a negro o recuperarlo |
| Esc dos veces | Salir del directo |

Tras un cierre inesperado, vuelve al camerino antes de que pasen 12 horas. Si se guardó tu posición y el repertorio coincide, podrás retomarla.

## 4. Prueba la Radeon 780M en la Beelink SER9 MAX con Ryzen 7 H 255

Conecta la alimentación, deja libre la ventilación y cierra juegos, DAW y otras cargas gráficas. Sal de Eco, Estudio y Escenario.

1. Abre **Rendimiento Radeon** o usa `andromeda gpu estado`. Comprueba el modelo, el uso y la temperatura. Un guion en el panel indica que falta una lectura.
2. Pulsa **Medir con Vulkan** o ejecuta `andromeda gpu probar`. Si la prueba se detiene, revisa el motivo antes de repetir.
3. Compara varias mediciones con `andromeda gpu auto off` y otras tantas con `andromeda gpu auto on` a temperaturas iniciales parecidas. El modo automático solicita alto rendimiento bajo carga sostenida y cede ante calor, batería, ahorro de energía o trabajo de audio.
4. Si tienes Steam, ciérralo por completo y ábrelo con `andromeda gpu juegos -- steam`. Compara la misma escena, resolución y ajustes. Anota los FPS y los tirones por separado.

**Cómo leer las cifras.** Para el H 255, el panel calcula picos teóricos FP32 de 3.99 TFLOPS con emisión simple y 7.99 con doble emisión. Vulkan mide una carga de cálculo concreta. Los FPS dependen del juego y se miden dentro de él.

**Límites del overclock.** El controlador y el firmware deciden las frecuencias. Andromeda consulta OverDrive en modo de lectura y deja intactos voltajes, relojes y límites de potencia. Un rango visible no implica permiso para hacer overclock.
