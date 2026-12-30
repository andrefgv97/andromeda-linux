# Prueba de un juego desde el editor

1. En **Creación 3D**, elige **Edición** y abre Engine o Godot desde Andromeda. Esto permite que el editor y su juego tengan un grupo privado de procesos.
2. Abre tu proyecto y pulsa **F5** para probar el juego o **F6** para ejecutar una escena. En Edición se comprueba cada dos segundos si el editor lanzó una prueba local. Si inicias otra ventana del editor, importas recursos o exportas el juego, se conservan los ajustes de edición.
3. Para consultar el resultado, ejecuta `andromeda 3d estado --json` y busca `partidas`. Al detener la prueba o cambiar de modo se retiran los ajustes temporales.

| Campo de `partidas` | Significado |
|---|---|
| `activas` | Procesos de prueba reconocidos, vinculados al editor por su grupo, ejecutable y argumentos |
| `gamemode` | Partidas para las que Andromeda obtuvo una solicitud de GameMode |
| `ajustadas` | Grupos en los que Linux confirmó un peso temporal de CPU alternativo |
| `motivo` | Resultado del ajuste o causa de la pausa |

Andromeda pide al servicio opcional [GameMode](https://github.com/FeralInteractive/gamemode) optimizar únicamente el proceso de prueba. El servicio decide las optimizaciones de acuerdo con su configuración. Si falta o rechaza la petición, se intenta dar más peso de CPU al grupo privado que comparten el editor y el juego. Con varios juegos de un mismo editor, el grupo se cuenta una sola vez. Durante la prueba se conservan la resolución del escritorio y el perfil elegido en Modos. La prioridad afecta al reparto de CPU en competencia y no garantiza una cifra de FPS.

Al detectar una grabación, una sesión JACK, falta de respuesta de PipeWire, batería, presión de memoria o exceso de temperatura de una Radeon 780M compatible, Edición retira esta optimización de juego. Las solicitudes de otros programas se respetan. Estudio, Escenario y Render conservan su propia gestión.

En **Equilibrio**, marca **Juegos** para aplicar a la prueba la prioridad de juegos de tu combinación. Si solo seleccionaste **3D** para el editor, al probar el juego conserva la prioridad de 3D. Equilibrio prioriza el audio durante una toma y evita sumar una petición automática de GameMode.

Para el reparto de CPU, Prisma y Engine cuentan como **3D**. Los asistentes locales reconocidos en grupos privados separados, incluidos `andromeda-prisma-agent`, `andromeda-engine-agent`, Ollama y llama.cpp, cuentan como **IA**. Si un editor y un agente reconocido comparten el mismo grupo, Andromeda deja sus pesos intactos. Una llamada a un servicio de IA remoto carece de proceso de cálculo local que ajustar.

Las pruebas remotas, las exportaciones independientes y las sesiones que ocultan los procesos del editor o impiden identificar su grupo privado quedan fuera de la detección automática. Puedes seguir usando el modo Juegos manualmente.
