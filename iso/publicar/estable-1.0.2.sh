#!/usr/bin/env bash
# Lanzamiento exclusivo de la versión 1.0.2 desde su rama, sin cachés ni
# artefactos de Actions. Nunca se reemplaza una versión ya publicada.
set -euo pipefail
[[ $GITHUB_REPOSITORY == andrefgv97/andromeda-linux && $GITHUB_REF == refs/heads/release-1.0.2 ]]
export GH_REPO=$GITHUB_REPOSITORY
etiqueta=v1.0.2
descarga="https://github.com/$GH_REPO/releases/download/$etiqueta"
api="repos/$GH_REPO/releases"
origen=e2d3ee4f530811389ea702a6b9a809dd3dacb5b4
compilacion=53041800024
# Imágenes firmadas que publicó esta compilación de main. No depender de
# que testing siga apuntando a las mismas imágenes durante el lanzamiento.
declare -Ar seleccion=(
    [amd64]=sha256:1a2fe1eeef14147de8c5ed8ca42aaf113972e59711659bdd1c21bc877dd38b07
    [arm64]=sha256:2944910146e8ad7b9c5d562298483678cb2d03f7f7e347e65b51708cebf24c8e
)
arquitecturas=(x86_64 aarch64)

repositorio() {
    case "$1" in
        x86_64) variante=andromeda; arch=amd64 ;;
        aarch64) variante=andromeda-arm; arch=arm64 ;;
        *) exit 1 ;;
    esac
    repo="ghcr.io/andrefgv97/$variante"
}
imagen() {
    repositorio "$1"
    if [[ $arch == amd64 ]]; then digest=$DIGEST_AMD64; else digest=$DIGEST_ARM64; fi
    [[ $digest == "${seleccion[$arch]}" && $VERSION_SISTEMA == 45.20261231 ]]
    ref="$repo@$digest"
}
verificar() {
    skopeo inspect --retry-times 3 --no-tags "docker://$ref" |
        jq -e --arg d "$digest" --arg c "$origen" --arg v "$VERSION_SISTEMA" --arg a "$arch" '
            .Digest==$d and .Architecture==$a and .Os=="linux" and
            .Labels["org.opencontainers.image.revision"]==$c and .Labels["org.opencontainers.image.version"]==$v' >/dev/null
    system_files/usr/libexec/andromeda-firma verificar "$ref"
}
borrador() {
    gh api "$api/$BORRADOR" | jq -e --arg c "$GITHUB_SHA" \
        '.draft and .target_commitish==$c and .tag_name=="v1.0.2"' >/dev/null
}
subir() {
    local f
    for f in "$@"; do
        for intento in 1 2 3 4; do
            borrador
            if gh release upload "$etiqueta" "$f" --clobber; then break; fi
            ((intento < 4)) || exit 1
            sleep "$((intento * 12))"
        done
    done
}

case "$1" in
    esperar)
        url="repos/$GH_REPO/actions/runs/$compilacion"
        hasta=$((SECONDS + 125 * 60))
        while true; do
            run="$(gh api "$url")"
            jq -e --arg c "$origen" --arg r "$GH_REPO" '
                .repository.full_name==$r and .repository.private==false and
                .event=="push" and .path==".github/workflows/build.yml" and
                .head_branch=="main" and .head_sha==$c' <<<"$run" >/dev/null
            if [[ $(jq -r .status <<<"$run") == completed ]]; then
                jq -e '.conclusion=="success"' <<<"$run" >/dev/null
                break
            fi
            ((SECONDS < hasta)) || exit 1
            echo "Esperando la compilación $compilacion de $origen"
            sleep 45
        done
        gh api "$url/jobs?per_page=100" | jq -e '
            [.jobs[] | select(.name=="andromeda" or .name=="andromeda-arm")
                | select(.conclusion=="success" and any(.steps[];
                    .name=="Publish to the testing channel" and .conclusion=="success")) | .name]
            | sort == ["andromeda","andromeda-arm"]' >/dev/null
        ;;
    fijar)
        version=45.20261231
        for arq in "${arquitecturas[@]}"; do
            repositorio "$arq"
            digest="${seleccion[$arch]}"
            consulta="$(skopeo --override-arch "$arch" inspect --retry-times 3 --no-tags "docker://$repo@$digest")"
            jq -e --arg c "$origen" --arg a "$arch" --arg d "$digest" --arg v "$version" '
                .Architecture==$a and .Os=="linux" and .Labels["org.opencontainers.image.revision"]==$c
                and .Digest==$d and .Labels["org.opencontainers.image.version"]==$v' <<<"$consulta" >/dev/null
            echo "$arch=$digest" >>"$GITHUB_OUTPUT"
        done
        echo "version=$version" >>"$GITHUB_OUTPUT"
        ;;
    iniciar)
        gh api "repos/$GH_REPO" | jq -e '.visibility=="public" and .private==false' >/dev/null
        # GitHub puede quitar la etiqueta de un borrador cuando cambia su revisión.
        previas="$(gh api --paginate "$api?per_page=100" --jq '.[]|select(.tag_name=="v1.0.2" or .id==506038909)|.id')"
        gh api "repos/$GH_REPO/git/matching-refs/tags/v1.0.2" | jq -e 'all(.[]; .ref!="refs/tags/v1.0.2")' >/dev/null
        if [[ -z $previas ]]; then
            id="$(gh api --method POST "$api" -f tag_name=v1.0.2 -f target_commitish="$GITHUB_SHA" \
                -F draft=true -f name="Andromeda Linux 1.0.2" -f body="Preparando las imágenes estables." --jq '.id')"
        else
            # Repetir las dos construcciones y todas las pruebas después de un fallo.
            # Solo reutilizar el borrador automático intacto del commit padre.
            [[ $previas =~ ^[0-9]+$ ]]
            padre="$(gh api "repos/$GH_REPO/commits/$GITHUB_SHA" --jq '.parents[0].sha')"
            gh api "$api/$previas" | jq -e --arg padre "$padre" --arg actual "$GITHUB_SHA" '
                .draft and .name=="Andromeda Linux 1.0.2" and .author.login=="github-actions[bot]" and
                (.tag_name=="v1.0.2" or (.id==506038909 and (.tag_name|startswith("untagged-")))) and
                .body=="Preparando las imágenes estables." and
                (.target_commitish==$padre or .target_commitish==$actual) and
                all(.assets[]; .uploader.login=="github-actions[bot]")' >/dev/null
            id="$(gh api --method PATCH "$api/$previas" -f tag_name=v1.0.2 -F draft=true -f target_commitish="$GITHUB_SHA" --jq '.id')"
            [[ $id == "$previas" ]]
            BORRADOR=$id borrador
        fi
        [[ $id =~ ^[0-9]+$ ]]
        echo "id=$id" >>"$GITHUB_OUTPUT"
        ;;
    construir)
        imagen "$(uname -m)"
        verificar
        export ISO_IMAGE="$ref" ISO_TARGET="$repo:stable"
        iso/build-iso.sh "$variante" stable
        archivo="$ISO_OUTPUT_DIR/$variante-stable-$VERSION_SISTEMA-$(uname -m).iso"
        [[ -s $archivo ]]
        jq -e --arg d "$digest" --arg r "$ISO_TARGET" --arg arq "$(uname -m)" \
            '.digest==$d and ."digest-en-iso"==$d and ."se-actualiza-desde"==$r and .canal=="stable" and .arquitectura==$arq' "$archivo.json" >/dev/null
        echo "archivo=$archivo" >>"$GITHUB_OUTPUT"
        echo "destino=$ISO_TARGET" >>"$GITHUB_OUTPUT"
        echo "digest=$digest" >>"$GITHUB_OUTPUT"
        ;;
    guardar)
        arq="$(uname -m)"
        datos="$(dirname "$ISO")/partes"
        SHA256_ESPERADA="$(cut -d' ' -f1 "$ISO.sha256")" iso/publicar/partir-iso.sh "$ISO" 1.0.2 "$arq" "$datos"
        cp "$ISO.json" "$datos/metadatos-$arq.json"
        subir "$datos"/*.iso.part* "$datos/metadatos-$arq.json" "$datos/andromeda-linux-1.0.2-$arq.json"
        ;;
    comprobar)
        borrador
        datos="$RUNNER_TEMP/publicacion"
        mkdir -p "$datos"
        gh release download v1.0.2 -D "$datos" -p '*.json'
        : >"$datos/SHA256SUMS"
        for arq in "${arquitecturas[@]}"; do
            imagen "$arq"
            manifiesto="$datos/andromeda-linux-1.0.2-$arq.json"
            jq -e --arg a "$arq" --arg d "$digest" --arg r "$repo:stable" --slurpfile m "$manifiesto" \
                '.arquitectura==$a and .digest==$d and ."digest-en-iso"==$d and ."se-actualiza-desde"==$r and .canal=="stable" and .sha256==$m[0].sha256 and .bytes==$m[0].tamano' \
                "$datos/metadatos-$arq.json" >/dev/null
            jq -r '.,.partes[] | "\(.sha256)  \(.archivo)"' "$manifiesto" >>"$datos/SHA256SUMS"
        done
        subir "$datos/SHA256SUMS"
        gh api "$api/$BORRADOR/assets?per_page=100" >"$RUNNER_TEMP/assets.json"
        python3 - "$datos" "$RUNNER_TEMP/assets.json" <<'PY'
import hashlib, json, pathlib, runpy, sys
datos = pathlib.Path(sys.argv[1])
validar = runpy.run_path("iso/publicar/verificar-descarga.py")["revisar_forma"]
esperados = {f.name: (f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest()) for f in datos.iterdir()}
for arq in ("x86_64", "aarch64"):
    ruta = datos / f"andromeda-linux-1.0.2-{arq}.json"
    m = json.loads(ruta.read_text())
    validar(m, str(ruta))
    esperados.update({p["archivo"]: (p["tamano"], p["sha256"]) for p in m["partes"]})
subidos = json.loads(pathlib.Path(sys.argv[2]).read_text())
if len(subidos) != len(esperados) or set(a["name"] for a in subidos) != set(esperados):
    sys.exit("Los archivos del borrador no coinciden con los esperados")
for a in subidos:
    n = a["name"]
    largo, suma = esperados[n]
    if a["state"] != "uploaded" or a["size"] != largo or a["digest"] != "sha256:"+suma:
        sys.exit(f"Archivo incompleto o cambiado en GitHub: {n}")
    print(n, largo, suma)
PY
        PROBADA=true iso/publicar/notas-del-release.sh 1.0.2 "$datos" "$descarga" >"$RUNNER_TEMP/notas.md"
        gh release edit v1.0.2 --notes-file "$RUNNER_TEMP/notas.md"
        ;;
    promover)
        # La 1.0.2 corrige únicamente el instalador. Nunca retroceder el canal stable.
        borrador
        for arq in "${arquitecturas[@]}"; do
            imagen "$arq"
            verificar
            [[ $(skopeo inspect --retry-times 3 --no-tags --format '{{.Digest}}' "docker://$repo:stable") == "$digest" ]] ||
                { echo "El canal estable de $arq cambió durante la preparación."; exit 1; }
        done
        canal=stable-1.0.2
        for arq in "${arquitecturas[@]}"; do
            imagen "$arq"
            skopeo copy --retry-times 3 --preserve-digests "docker://$ref" "docker://$repo:$canal"
            [[ $(skopeo inspect --retry-times 3 --no-tags --format '{{.Digest}}' "docker://$repo:$canal") == "$digest" ]]
            echo "$repo:$canal = $digest"
        done
        ;;
    publicar)
        borrador
        gh release edit v1.0.2 --draft=false --prerelease=false --latest
        gh api "$api/latest" | jq -e --argjson id "$BORRADOR" '.id==$id and .tag_name=="v1.0.2" and (.draft|not) and (.prerelease|not)' >/dev/null
        ;;
    verificar-descarga)
        for intento in 1 2 3; do
            if env -u GH_TOKEN -u GITHUB_TOKEN python3 -u iso/publicar/verificar-descarga.py \
                --sha256sums "$descarga/SHA256SUMS" \
                "$descarga/andromeda-linux-1.0.2-x86_64.json" "$descarga/andromeda-linux-1.0.2-aarch64.json"; then exit 0; fi
            sleep 12
        done
        gh release edit v1.0.2 --draft=true
        exit 1
        ;;
    *) exit 2 ;;
esac
