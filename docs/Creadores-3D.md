# Prisma y Engine en Andromeda Linux 1.0

Abre **Despegue → Tus apps → Prisma y Engine** o busca **Prisma y Engine** en el menú de aplicaciones. También puedes ejecutar `andromeda creadores`. Desde **Modos → Creación 3D** tienes accesos a los cuatro editores.

## Elige los editores

| Opción | Qué abre | Disponibilidad |
|---|---|---|
| Instalar Prisma | Motor de [Andromeda Prisma](https://github.com/andrefgv97/andromeda-prisma/tree/a646242af1c71fb967f552f565baccad6b95fc18) y panel local en Blender 5.3.1 | x86_64, descarga de 406 MB |
| Instalar Godot 4.8 | Editor oficial de Godot para proyectos compatibles con Engine | x86_64 y ARM64, hasta 67 MB |
| Vincular | Tu ejecutable de Andromeda Prisma o Andromeda Engine | Compilación compatible con tu equipo |
| Abrir Blender o Godot del sistema | Tu instalación actual | Programa nativo o Flatpak |

La integración con Engine funciona con Godot 4.8 mientras se prepara la edición nativa de Andromeda Engine. Si ya tienes una compilación propia, elige **Vincular** y selecciona el ejecutable de confianza. Un vínculo tiene preferencia sobre las instalaciones detectadas. **Desvincular** conserva los archivos.

Cada descarga requiere confirmación en el panel. El instalador comprueba las sumas SHA-256 y prepara los archivos en la cuenta del usuario, normalmente en `~/.local/share/andromeda/creadores/`. Consultar el estado y elegir un proyecto funciona sin red. Las descargas de editores se hacen por separado de la ISO.

## De la escena y la música al juego

1. Crea o abre un proyecto en Engine o Godot. En **Prisma y Engine → Elegir proyecto**, selecciona su archivo `project.godot`. El panel recuerda este destino para modelos y música. **Abrir proyecto** inicia el editor explícitamente.
2. En **Prisma**, abre la barra lateral de la vista 3D con **N**. En la pestaña **Prisma** puedes revisar la malla seleccionada. Si utilizas un asistente compatible, pulsa **Conectar MCP local** para recibir propuestas y decide si quieres crear una toma nueva o descartarla. La conexión empieza desactivada. El instalador no incluye modelos de IA ni contrata servicios.
3. Pulsa **Activar exportador** y vuelve a abrir Prisma o Blender nativo desde Andromeda. En **Archivo → Exportar → Enviar a Engine o Godot** puedes enviar la escena actual. También puedes pulsar **Enviar modelo** para entregar un GLB autocontenido o un archivo de Blender guardado. Consulta los [límites de materiales y animaciones](Traspaso-3D.md).
4. Desde **Música y FX**, entrega una mezcla WAV PCM u Ogg Vorbis. La [guía de Estudio](Estudio-Creativo.md) explica cómo encontrar instrumentos y efectos y vincular las herramientas locales.
5. Si quieres insertar recursos desde el editor, pulsa **Plugin de Engine** y confirma. Se crea `addons/andromeda_creacion/` en el proyecto, sin sobrescribir un complemento existente ni modificar `project.godot`. Actívalo en **Proyecto → Ajustes del proyecto → Plugins**.
6. Abre una escena con un nodo raíz. El panel inferior **Andromeda** muestra los modelos de `res://Prisma/` y las pistas de `res://Musica/`. Espera a que terminen de importarse o pulsa **Buscar recursos**. Con doble clic añades una instancia del modelo o un nodo de audio. Puedes deshacer y rehacer la inserción. El complemento es opcional y los archivos también se pueden arrastrar desde el explorador de Godot.

## Prueba y producción simultánea

En **Creación 3D → Edición**, abre el editor desde Andromeda y pulsa **F5** o **F6** para probar el juego. Consulta [cuándo se aplica GameMode y cómo comprobarlo](Partidas.md). Para combinar modelado, un asistente local y una sesión musical, marca **3D**, **IA** y **Música** en **Equilibrio**. El reparto de CPU depende de que el sistema pueda distinguir los grupos de procesos. Una grabación tiene preferencia. Abrir un editor desde Equilibrio o Estudio conserva ese modo.

## Terminal

Cada comando de instalación inicia la descarga indicada. Para usar tus propios editores puedes omitir estos dos comandos.

```bash
andromeda 3d instalar prisma
andromeda 3d instalar engine   # instala Godot 4.8
```

Puedes vincular un editor propio y preparar el proyecto desde la terminal.

```bash
andromeda 3d vincular engine "/ruta/AndromedaEngine"
andromeda 3d proyecto "/ruta/Mi juego/project.godot"
andromeda 3d complemento prisma on
andromeda 3d complemento engine
andromeda 3d abrir prisma
andromeda 3d abrir engine --proyecto
andromeda 3d estado --json
```

Usa `andromeda 3d complemento prisma off` para desactivar el exportador en las siguientes aperturas. En el editor de juegos, desactiva el complemento desde **Plugins** antes de retirar su carpeta.

## Pruebas reproducibles

En `pruebas/`, con Blender y Godot 4.8 en la ruta de búsqueda o definidos en `ANDROMEDA_BLENDER` y `ANDROMEDA_GODOT`, ejecuta lo siguiente.

```bash
ANDROMEDA_PRUEBA_TRASPASO=1 python3 -B -m unittest -v test_creadores test_traspaso
```

Estas pruebas usan proyectos temporales. Comprueban la importación de una malla, su material y una animación, además de la inserción de audio con deshacer y rehacer en el editor.
