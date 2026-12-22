# Andromeda Linux
# Imagen bootc derivada de Bazzite (Universal Blue).
# Adaptado de ublue-os/image-template (Apache-2.0).
#
# No edites la imagen base aquí: el Justfile la elige según la variante
# (andromeda → bazzite, andromeda-nvidia → bazzite-nvidia, andromeda-arm → Fedora
# Kinoite) y en GitHub Actions llega fijada por digest, para saber exactamente sobre
# qué base se construyó.
ARG BASE_IMAGE="ghcr.io/ublue-os/bazzite:stable"

# Contexto de construcción: scripts, archivos del sistema y llave pública.
# Solo se monta durante el RUN; no queda copiado en la imagen final.
FROM scratch AS ctx
COPY build_files /
COPY system_files /system_files
COPY pruebas /pruebas
COPY keys /keys

FROM ${BASE_IMAGE}

ARG BASE_IMAGE
ARG BASE_IMAGE_NAME=""
ARG IMAGE_NAME="andromeda"
ARG IMAGE_VENDOR="andrefgv97"
ARG IMAGE_REGISTRY="ghcr.io/andrefgv97"
ARG IMAGE_VARIANTS="andromeda andromeda-nvidia andromeda-arm"
ARG IMAGE_TAG="testing"
ARG IMAGE_VERSION=""
ARG REPO_URL="https://github.com/andrefgv97/andromeda-linux"
ARG GIT_SHA=""

RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    /ctx/build.sh

# Revisa que la imagen siga las reglas de bootc antes de publicarla.
RUN bootc container lint
