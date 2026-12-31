# Andromeda Linux
# Imagen bootc derivada de Bazzite (Universal Blue).
# Adaptado de ublue-os/image-template (Apache-2.0).
#
# No edites la imagen base aquí: el Justfile la elige según la variante
# (andromeda → bazzite, andromeda-nvidia → bazzite-nvidia, andromeda-arm → Fedora
# Kinoite) y en GitHub Actions llega fijada por digest, para saber exactamente sobre
# qué base se construyó.
ARG BASE_IMAGE="ghcr.io/ublue-os/bazzite:stable"

# Contexto de construcción: scripts, archivos del sistema y material de firma.
# Solo se monta durante el RUN; no queda copiado en la imagen final.
FROM scratch AS ctx
COPY build_files /
COPY system_files /system_files
COPY pruebas /pruebas
COPY keys /keys
COPY listas /listas

FROM ${BASE_IMAGE} AS base

# --- El taller: lo que se compila ----------------------------------------------------
# El forro de Archivos y, en la variante andromeda, los controladores para Mac con chip T2. En una
# etapa aparte, para que el compilador no quede en la imagen.
FROM base AS taller

ARG IMAGE_NAME="andromeda"

RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    bash /ctx/forro/taller.sh /hecho && bash /ctx/cubo/taller.sh /hecho && bash /ctx/mac/taller.sh /hecho && \
    bash /ctx/bootc/taller.sh /hecho

# --- Aquí se construye todo, sobre la base -----------------------------------------
FROM base AS construida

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
    --mount=type=bind,from=taller,source=/hecho,target=/run/taller \
    --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    /ctx/build.sh

# Lo que Andromeda añade a la base, repartido en pedazos según qué tan seguido cambia.
RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=bind,from=base,source=/,target=/base \
    python3 -B /ctx/partir.py /base /partes

# --- Y esto es lo que se publica: la base intacta y, encima, los pedazos ------------
# Quien actualiza solo baja los pedazos que cambiaron: un ajuste nuestro es cosa de un
# mega, y los programas (los más pesados) vuelven a bajar cuando sale una versión nueva.
# El orden importa poco: cada pedazo es independiente de los demás.
FROM base

RUN --mount=type=bind,from=construida,source=/partes,target=/partes \
    cd / && xargs -0r -a /partes/quitar rm -rf --
COPY --from=construida /partes/arranque/ /
COPY --from=construida /partes/programas/ /
COPY --from=construida /partes/registro/ /
COPY --from=construida /partes/arte/ /
COPY --from=construida /partes/sonidos/ /
COPY --from=construida /partes/listas/ /
COPY --from=construida /partes/andromeda/ /

# Revisa que los pedazos juntos sean exactamente lo que se construyó y se probó, y que la
# imagen siga las reglas de bootc.
RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=bind,from=construida,source=/,target=/construida \
    python3 -B /ctx/partir.py --revisar /construida && bootc container lint
