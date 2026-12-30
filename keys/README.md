# Firmas de Andromeda 1.0

En el repositorio oficial, `build.yml` publica las candidatas de la rama `main` en GHCR. El digest se calcula después de preparar las capas finales. Una solicitud de cambio no publica imágenes. El flujo pide un token de identidad a GitHub Actions durante la firma y usa Cosign 3.1.5. No requiere guardar una clave privada en el repositorio ni en los secretos de Actions.

## Qué se verifica

1. Para cada imagen, `firmar.sh` genera una clave efímera, firma el digest en el formato que entiende containers/image y retira la privada. La firma de compatibilidad se guarda junto a la imagen sin un segundo registro de transparencia.
2. Con la identidad de Actions se firma el mismo digest y se incluyen el repositorio y la pública en las anotaciones firmadas. Esta firma usa el registro de transparencia de Sigstore. La identidad aceptada es `https://github.com/andrefgv97/andromeda-linux/.github/workflows/build.yml@refs/heads/main` y el emisor es `https://token.actions.githubusercontent.com`.
3. [El verificador](../system_files/usr/libexec/andromeda-firma) comprueba ambas firmas antes de mover `testing`, promover a `stable` o construir una ISO. La ISO lleva la imagen por digest y deja el origen firmado configurado desde la instalación. Verifica también la procedencia y suma de la ISO descargada.
4. Antes de actualizar, el sistema resuelve el canal, repite la verificación y coloca la pública en `/run/andromeda-firma/cosign.pub`. La política de containers/image exige esa clave y el mismo repositorio. Una sustitución por una imagen firmada con otra clave falla. Reiniciar borra la clave de ejecución.

Estas comprobaciones protegen la procedencia de la imagen. Un cambio autorizado en el propio flujo de `main` puede publicar software diferente. Conviene proteger la rama y revisar los cambios de los flujos. Una versión anterior válidamente firmada podría volver a publicarse. Se necesita conectividad con GHCR y, para renovar datos de confianza, Sigstore.

## Comprobación manual

Desde una copia de confianza del proyecto con Cosign 3.1.5 y skopeo, tras una compilación oficial satisfactoria, ejecuta

```bash
repo=ghcr.io/andrefgv97/andromeda
digest="$(skopeo inspect --no-tags --format '{{.Digest}}' "docker://$repo:testing")"
system_files/usr/libexec/andromeda-firma verificar "$repo@$digest"
```

Si falla una comprobación, conserva la versión que ya funciona. Comprueba la hora del sistema, la red, el resultado de Actions y el digest. Al migrar desde una referencia antigua, sigue [los pasos de cambio de canal](../README.md#probarla-sin-reinstalar).

## Pruebas

`pruebas/test_firma.py` simula los datos de verificación y sus errores. `pruebas/firma.sh` prueba la generación de políticas en un directorio temporal y el rechazo de orígenes de publicación ajenos. En la prueba de arranque sin red, el instalador usa una clave temporal local exclusiva del ensayo. La identidad de GitHub se comprueba en el propio flujo de publicación.

Cosign se distribuye con [licencia Apache 2.0](LICENSE-cosign). El paso 30 fija la versión y las sumas SHA-256 de ambas arquitecturas.
