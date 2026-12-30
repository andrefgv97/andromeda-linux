#!/usr/bin/env bash
# Lanzamiento exclusivo de la versión 1.0 desde su rama, sin cachés ni
# artefactos de Actions. Nunca se reemplaza una versión ya publicada.
set -euo pipefail
[[ $GITHUB_REPOSITORY == andrefgv97/andromeda-linux && $GITHUB_REF == refs/heads/release-1.0 ]]
export GH_REPO=$GITHUB_REPOSITORY
etiqueta=v1.0
descarga="https://github.com/$GH_REPO/releases/download/$etiqueta"
api="repos/$GH_REPO/releases"
origen=0a3beb36df23d236bb9c7936700498decf27c3ac
arquitecturas=(x86_64 aarch64)

imagen() {
    case "$1" in
        x86_64) variante=andromeda; digest=sha256:5ffa31b64681796217f9ce7e2185972febdc7b292f695631b4d629bb43ab2bca ;;
        aarch64) variante=andromeda-arm; digest=sha256:4ae849fb5262903618e7aa6c87150ead6ed97c54f6ab702e8eb3b882f206cd1e ;;
        *) exit 1 ;;
    esac
    repo="ghcr.io/andrefgv97/$variante"
    ref="$repo@$digest"
}
verificar() {
    skopeo inspect --retry-times 3 --no-tags "docker://$ref" |
        jq -e --arg d "$digest" --arg c "$origen" '.Digest==$d and .Labels["org.opencontainers.image.revision"]==$c and .Labels["org.opencontainers.image.version"]=="45.20261230"' >/dev/null
    system_files/usr/libexec/andromeda-firma verificar "$ref"
}
borrador() {
    gh api "$api/$BORRADOR" | jq -e --arg c "$GITHUB_SHA" \
        '.draft and .target_commitish==$c and .tag_name=="v1.0"' >/dev/null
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
    iniciar)
        gh api "repos/$GH_REPO" | jq -e '.visibility=="public" and .private==false' >/dev/null
        previas="$(gh api --paginate "$api?per_page=100" --jq '.[]|select(.tag_name=="v1.0")|.id')"
        [[ -z $previas ]] || { echo "Existe ya una publicación o un borrador v1.0"; exit 1; }
        gh api "repos/$GH_REPO/git/matching-refs/tags/v1.0" | jq -e 'all(.[]; .ref!="refs/tags/v1.0")' >/dev/null
        id="$(gh api --method POST "$api" -f tag_name=v1.0 -f target_commitish="$GITHUB_SHA" \
            -F draft=true -f name="Andromeda Linux 1.0" -f body="Preparando las imágenes estables." --jq '.id')"
        [[ $id =~ ^[0-9]+$ ]]
        echo "id=$id" >>"$GITHUB_OUTPUT"
        ;;
    construir)
        imagen "$(uname -m)"
        verificar
        export ISO_IMAGE="$ref" ISO_TARGET="$repo:stable"
        iso/build-iso.sh "$variante" stable
        archivo="$ISO_OUTPUT_DIR/$variante-stable-45.20261230-$(uname -m).iso"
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
        SHA256_ESPERADA="$(cut -d' ' -f1 "$ISO.sha256")" iso/publicar/partir-iso.sh "$ISO" 1.0 "$arq" "$datos"
        cp "$ISO.json" "$datos/metadatos-$arq.json"
        subir "$datos"/*.iso.part* "$datos/metadatos-$arq.json" "$datos/andromeda-linux-1.0-$arq.json"
        ;;
    comprobar)
        borrador
        datos="$RUNNER_TEMP/publicacion"
        mkdir -p "$datos"
        gh release download v1.0 -D "$datos" -p '*.json'
        : >"$datos/SHA256SUMS"
        for arq in "${arquitecturas[@]}"; do
            imagen "$arq"
            manifiesto="$datos/andromeda-linux-1.0-$arq.json"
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
    ruta = datos / f"andromeda-linux-1.0-{arq}.json"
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
        PROBADA=true iso/publicar/notas-del-release.sh 1.0 "$datos" "$descarga" >"$RUNNER_TEMP/notas.md"
        gh release edit v1.0 --notes-file "$RUNNER_TEMP/notas.md"
        ;;
    promover)
        # Verificar las dos firmas de las dos imágenes antes de cambiar los canales.
        for arq in "${arquitecturas[@]}"; do imagen "$arq"; verificar; done
        for canal in stable-45.20261230 stable; do
            for arq in "${arquitecturas[@]}"; do
                imagen "$arq"
                skopeo copy --retry-times 3 --preserve-digests "docker://$ref" "docker://$repo:$canal"
                [[ $(skopeo inspect --retry-times 3 --no-tags --format '{{.Digest}}' "docker://$repo:$canal") == "$digest" ]]
                echo "$repo:$canal = $digest"
            done
        done
        ;;
    publicar)
        borrador
        gh release edit v1.0 --draft=false --prerelease=false --latest
        gh api "$api/latest" | jq -e --argjson id "$BORRADOR" '.id==$id and .tag_name=="v1.0" and (.draft|not) and (.prerelease|not)' >/dev/null
        ;;
    verificar-descarga)
        for intento in 1 2 3; do
            if env -u GH_TOKEN -u GITHUB_TOKEN python3 -u iso/publicar/verificar-descarga.py \
                --sha256sums "$descarga/SHA256SUMS" \
                "$descarga/andromeda-linux-1.0-x86_64.json" "$descarga/andromeda-linux-1.0-aarch64.json"; then exit 0; fi
            sleep 12
        done
        gh release edit v1.0 --draft=true
        exit 1
        ;;
    *) exit 2 ;;
esac
