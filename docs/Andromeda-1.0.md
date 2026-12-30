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

Conecta la alimentación, deja libre la ventilación y cierra juegos, DAW y otras cargas gráficas. Vuelve al modo Normal y sal de Escenario.

1. Abre **Rendimiento Radeon** o usa `andromeda gpu estado`. Comprueba el modelo, el uso y la temperatura. Un guion en el panel indica que falta una lectura.
2. Pulsa **Medir con Vulkan** o ejecuta `andromeda gpu probar`. Si la prueba se detiene, revisa el motivo antes de repetir.
3. Compara varias mediciones con `andromeda gpu auto off` y otras tantas con `andromeda gpu auto on` a temperaturas iniciales parecidas. El modo automático solicita alto rendimiento bajo carga sostenida y cede ante calor, batería, ahorro de energía o trabajo de audio.
4. Si tienes Steam, ciérralo por completo y ábrelo con `andromeda gpu juegos -- steam`. Compara la misma escena, resolución y ajustes. Anota los FPS y los tirones por separado.

**Cómo leer las cifras.** Para el H 255, el panel calcula picos teóricos FP32 de 3.99 TFLOPS con emisión simple y 7.99 con doble emisión. Vulkan mide una carga de cálculo concreta. Los FPS dependen del juego y se miden dentro de él.

**Límites del overclock.** El controlador y el firmware deciden las frecuencias. Andromeda consulta OverDrive en modo de lectura y deja intactos voltajes, relojes y límites de potencia. Un rango visible no implica permiso para hacer overclock.

## 5. Crea en 3D

En **Modos**, pulsa **6** y elige **Edición** o **Render**. Abre [Prisma y Engine](Creadores-3D.md) para vincular tus editores, instalar Prisma sobre Blender o usar Godot 4.8 con el complemento de Engine. También puedes abrir Godot y Blender del sistema. El proyecto de destino se comparte con [Estudio](Estudio-Creativo.md). En Edición, [F5 y F6](Partidas.md) permiten probar el juego con ajustes temporales. Ambos perfiles pausan la indexación y los fondos en movimiento, solicitan rendimiento con alimentación externa y conservan la resolución, las copias de seguridad y las notificaciones. El panel muestra la RAM disponible y, si la Radeon 780M la informa, la memoria compartida GTT. Ambas cifras se superponen.

**Render** también aplaza las actualizaciones automáticas y pide evitar la suspensión. Si lo activas a mano, vuelve a Edición al terminar. Para recibir un aviso al final y regresar automáticamente al perfil anterior, inicia un trabajo desde Normal o Edición con un comando como este.

```bash
andromeda 3d render -- blender -b "/ruta/mi escena.blend" -a
```

Se sigue una orden en primer plano a la vez. Si ya estabas en Equilibrio, se mantiene la combinación elegida. Si cambias de modo durante el trabajo, se respeta tu elección. Una grabación en curso o Escenario impiden iniciar el seguimiento.

## 6. Combina IA, 3D y producción musical

Abre **Modos**, pulsa **7** y marca **IA**, **3D** y **Música** antes de empezar la toma. Puedes sumar **Juegos** o desmarcar tareas. Debe quedar al menos una. Se conserva la selección para la próxima vez. Si llegas desde IA, el modelo queda cargado. Al abrir Prisma, Engine, Godot o Blender desde Andromeda sigues en Equilibrio.

```bash
andromeda equilibrio activar ia 3d musica
andromeda equilibrio estado
andromeda equilibrio elegir musica 3d
andromeda equilibrio off
```

Cada tres segundos se revisan la CPU, la RAM, la alimentación y la captura de audio o actividad JACK en PipeWire. En una 780M compatible también se leen la carga, la temperatura y la GTT. El tablero muestra la decisión y cuántos grupos de aplicaciones tienen un peso de CPU comprobado en Linux.

| Situación | Respuesta |
|---|---|
| Edición y mezcla | Da más peso a Música y mantiene activas las demás tareas. Respeta el búfer y las conexiones de audio |
| Grabación o JACK activo | Sube la prioridad relativa de Música y baja la de IA, 3D y Juegos. Conserva la protección unos segundos tras la toma |
| PipeWire sin respuesta | Aplica las prioridades conservadoras de audio y muestra el motivo |
| Carga sostenida | Tras dos lecturas de al menos 75 % de CPU o GPU, pide rendimiento al sistema. Suelta la petición tras cuatro lecturas al 40 % o menos |
| Batería, toma, memoria baja o GPU caliente | Retira la petición de rendimiento. A partir de 85 °C en la 780M espera a bajar de 75 °C. Respeta el ahorro de energía del sistema |
| Poca memoria | Reduce la prioridad de IA si está seleccionada. Avisa fuera de una toma y conserva los proyectos y modelos abiertos |

Los pesos actúan al competir por CPU. La memoria y la GPU siguen compartidas. **Cero grupos ajustados** indica que no se pudo comprobar ningún cambio de prioridad. Esto puede ocurrir con aplicaciones que comparten una terminal, un servidor de IA del sistema o una sesión sin control de CPU delegado. El servicio solo ajusta grupos privados reconocidos del usuario, como Blender, Godot, Ardour, REAPER u Ollama. Al salir restaura los pesos que modificó y respeta cambios manuales.

Si sueles abrir programas desde la terminal, puedes darle a cada uno un grupo propio. Por ejemplo, con Equilibrio activo ejecuta `andromeda equilibrio ejecutar -- ardour9` o `andromeda equilibrio ejecutar -- llama-server -m "/ruta/modelo.gguf"`. Esto solo agrupa el programa que inicies. Un servicio externo que ya estuviera ejecutándose conserva su prioridad.

Para comprobar tu combinación, reproduce un proyecto conocido, inicia una vista 3D y lanza una consulta local. Consulta `andromeda equilibrio estado --json` antes, durante y después de una grabación de ensayo. Si oyes cortes, reduce la carga del render o el contexto del modelo y prueba **Estudio** para la toma definitiva.
