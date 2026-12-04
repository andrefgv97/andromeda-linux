# Llave pública de firma

Aquí va **solo** `cosign.pub`, la llave pública con la que se comprueban las firmas de las imágenes.

- La llave privada (`cosign.key`) nunca se sube a este repositorio: va únicamente en el secreto `SIGNING_SECRET` de GitHub y en un respaldo tuyo.
- En cuanto `cosign.pub` exista aquí, cada compilación tiene que salir firmada (si falta el secreto, la compilación se detiene) y Andromeda Linux solo acepta actualizaciones con esa firma.
- Si cambias de llave, cambia las dos a la vez: este archivo y el secreto.

Los pasos para crearla están en el README principal, en «Configuración inicial».
