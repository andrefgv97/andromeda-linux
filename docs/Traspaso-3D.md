# Enviar una escena de Prisma a Engine

El intercambio funciona en la misma computadora. Usa GLB 2.0, la versión binaria de glTF. También puedes usar Blender y Godot.

## Desde el editor

1. Crea o abre el juego en Engine o Godot y localiza su archivo `project.godot`. Elige ese proyecto en Andromeda. La selección se comparte con **Preparar el estudio**.
2. Activa el complemento de envío de Prisma en Andromeda. Vuelve a abrir Prisma o Blender nativo desde los controles de Creación 3D.
3. En el editor, abre **Archivo → Exportar → Enviar a Engine o Godot**. Deja vacía la carpeta para usar el proyecto elegido o selecciona la raíz de otro proyecto para este envío. Puedes marcar **Solo la selección**. El complemento usa la escena activa, incluidos los cambios que aún no hayas guardado.
4. En Engine o Godot, busca el GLB en **Sistema de archivos → Prisma**. Espera la importación y arrástralo a la escena. Revisa los materiales y los clips en el reproductor de animaciones.

Desactivar el complemento afecta a las siguientes aperturas del editor. Para una instalación Flatpak exporta un GLB con recursos incluidos a una carpeta personal y envíalo desde Creación 3D.

## Desde la terminal

Para elegir el proyecto y habilitar la opción del menú puedes ejecutar estos dos comandos. Si omites la ruta en el primero, se abre un selector.

```bash
andromeda 3d proyecto "$HOME/Juegos/Mi juego"
andromeda 3d complemento prisma on
```

Puedes desactivar el complemento con `andromeda 3d complemento prisma off`. Los siguientes comandos envían archivos guardados y funcionan con el complemento desactivado.

```bash
andromeda 3d enviar "$HOME/Modelos/Robot.glb" "$HOME/Juegos/Mi juego"
andromeda 3d enviar "$HOME/Modelos/Robot.blend" "$HOME/Juegos/Mi juego/project.godot" --json
```

Si ya elegiste un destino puedes omitir el segundo argumento. La opción `--json` informa la ruta `res://` y el número de mallas, materiales y animaciones del GLB. El destino se conserva al enviar a otro proyecto de forma puntual.

- El primer envío produce `res://Prisma/Robot.glb`. Los siguientes crean `Robot-2.glb`, `Robot-3.glb` y así sucesivamente. Los envíos nunca sobrescriben archivos. El proyecto debe estar en un sistema de archivos con soporte para enlaces duros.
- Los GLB deben contener sus imágenes y buffers. El envío comprueba la cabecera, el tamaño y los recursos externos, y deja la lectura completa del modelo al importador del motor.
- Para un `.blend` se requiere una instalación nativa de Prisma o Blender compatible. El proceso abre la copia guardada con ajustes de fábrica, modo sin conexión y ejecución automática de scripts desactivada. Solo procesa escenas de confianza. El proceso conserva los permisos de tu usuario.
- Los materiales procedurales y efectos de Blender que glTF no represente tendrán que convertirse a texturas o recrearse en el motor. Conviene hornear las simulaciones y comprobar en el juego cada animación.
- El envío de recursos conserva el original y deja al usuario la apertura del proyecto y la ejecución del juego.

## Verificación para desarrollo

Con Blender y Godot instalados, desde `pruebas/` puedes ejecutar una prueba sin interfaz gráfica.

```bash
ANDROMEDA_PRUEBA_TRASPASO=1 python3 -B -m unittest -v test_traspaso
```

Puede indicarse una ruta específica con `ANDROMEDA_BLENDER` y `ANDROMEDA_GODOT`. Se exporta una figura con un material y un movimiento. Godot importa ambos GLB, el del operador y el obtenido del archivo guardado, y verifica por nombre la malla, el material y la animación.
