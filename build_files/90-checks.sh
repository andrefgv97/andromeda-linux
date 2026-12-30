#!/usr/bin/env bash
# Paso 90 — revisiones finales. Si algo no cuadra, la compilación falla aquí y la
# imagen nunca llega al canal testing.
set -xeuo pipefail

CTX="${CTX:-/ctx}"
ROOT="${ROOT:-}"
# shellcheck source=build_files/lib.sh
source "${CTX}/lib.sh"

# Lo que los programas propios apunten de la sesión al revisarlos no se queda en la imagen.
XDG_RUNTIME_DIR="$(mktemp -d)"
export XDG_RUNTIME_DIR
trap 'rm -rf "${XDG_RUNTIME_DIR}"' EXIT

# Nada se le atraviesa a ostree en /boot al apagar (ver el paso 50).
[[ "$(readlink "${ROOT}/usr/lib/systemd/system/boot.automount")" == /dev/null ]]

# os-release se puede leer y dice Andromeda.
(
    set +u
    # shellcheck disable=SC1091
    source "${ROOT}/usr/lib/os-release"
    # shellcheck disable=SC2153  # NAME viene de os-release
    [[ "${ID}" == "andromeda" && "${NAME}" == "Andromeda Linux" && -n "${VERSION_ID}" ]]
)

# Los JSON que leen Bazzite (si la base es de Universal Blue) y el comando andromeda
# son válidos.
if [[ -f "${ROOT}/usr/share/ublue-os/image-info.json" ]]; then
    jq -e '."image-name" and ."image-ref"' "${ROOT}/usr/share/ublue-os/image-info.json" >/dev/null
fi
jq -e '.name and .version and .image' "${ROOT}/usr/share/andromeda/image-info.json" >/dev/null

# La política de firmas en vigor (en /etc o en /usr/share, según la base) es válida.
policy="$(find_policy)"
if [[ -n "${policy}" ]]; then
    jq empty "${policy}"
fi

# Ninguna variante puede heredar el permiso general de la distribución base.
[[ -n "${policy}" && -x "${ROOT}/usr/libexec/andromeda-firma" ]]
for variante in ${IMAGE_VARIANTS:-andromeda andromeda-nvidia andromeda-arm}; do
    jq -e --arg repo "${IMAGE_REGISTRY:-ghcr.io/andrefgv97}/${variante}" '
        .transports.docker[$repo] == [{"type":"sigstoreSigned","keyPath":"/run/andromeda-firma/cosign.pub",
                                       "signedIdentity":{"type":"matchRepository"}}]' "${policy}" >/dev/null
done
if [[ -z "${ROOT}" ]]; then
    /usr/libexec/andromeda-cosign version
    command -v skopeo
fi

# El comando andromeda existe y su sintaxis es válida.
[[ -x "${ROOT}/usr/bin/andromeda" ]]
bash -n "${ROOT}/usr/bin/andromeda"

# Archivos de identidad visual.
[[ -s "${ROOT}/usr/share/pixmaps/andromeda-logo.png" ]]
[[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-logo.svg" ]]
[[ -s "${ROOT}/etc/xdg/kcm-about-distrorc" ]]

# El saludo de la terminal: lo llama el mensaje de Universal Blue o, sin él, uno propio; y
# sudo se queda con sus reglas de siempre, solo con otro texto la primera vez.
if [[ -e "${ROOT}/etc/profile.d/user-motd.sh" ]]; then
    [[ "$(readlink "${ROOT}/usr/libexec/ublue-motd")" == andromeda-saludo ]]
else
    [[ -s "${ROOT}/etc/profile.d/andromeda-saludo.sh" ]]
fi
[[ -x "${ROOT}/usr/libexec/andromeda-saludo" && -x "${ROOT}/usr/libexec/andromeda-sorpresas" ]]
[[ "$(stat -c %a "${ROOT}/etc/sudoers.d/andromeda")" == 440 ]]
[[ "$(grep -cvE '^(#|$)' "${ROOT}/etc/sudoers.d/andromeda")" -eq 1 ]]
[[ -s "${ROOT}/usr/share/andromeda/saludo/primera-vez.txt" ]]
if [[ -z "${ROOT}" ]]; then
    visudo -cq
    [[ "$(LANG=es_MX.UTF-8 /usr/libexec/andromeda-saludo)" == *"Andromeda Linux"* ]]
fi

# ujust sigue pudiendo leer todos sus comandos (incluidos los de Andromeda).
if [[ -z "${ROOT}" && -f /usr/share/ublue-os/justfile ]] && command -v just >/dev/null; then
    recipes="$(just --justfile /usr/share/ublue-os/justfile --summary)"
    [[ " ${recipes} " == *" andromeda-info "* ]]
fi

# Tema «Andromeda cósmico»: sus piezas están, los metadatos son válidos, las letras se
# encuentran por su nombre y Plasma lo usa de fábrica.
lnf=/usr/share/plasma/look-and-feel/org.andromeda.cosmico.desktop
fondo=/usr/share/plasma/wallpapers/org.andromeda.cosmos
for metadatos in "${lnf}/metadata.json" "${fondo}/metadata.json" /usr/share/wallpapers/AndromedaCosmico/metadata.json; do
    jq -e '.KPlugin.Id' "${ROOT}${metadatos}" >/dev/null
done
for archivo in "${lnf}/contents/defaults" "${lnf}/contents/splash/Splash.qml" \
    "${lnf}/contents/layouts/org.kde.plasma.desktop-layout.js" "${lnf}/contents/previews/preview.png" \
    "${fondo}/contents/ui/main.qml" "${fondo}/contents/ui/config.qml" "${fondo}/contents/ui/Vigia.qml" \
    "${fondo}/contents/ui/Bateria.qml" "${fondo}/contents/ui/Aceleracion.qml" "${fondo}/contents/config/main.xml" \
    "${fondo}/contents/images/cielo.jpg" \
    "${fondo}/contents/images/disco.png" /usr/share/wallpapers/AndromedaCosmico/contents/images/3840x2160.jpg \
    /usr/share/color-schemes/AndromedaCosmico.colors /usr/share/fonts/andromeda/Syncopate-Bold.ttf \
    /usr/share/fonts/andromeda/Tomorrow-Regular.ttf /usr/share/licenses/andromeda-fonts/Tomorrow-OFL.txt \
    /usr/share/licenses/andromeda-fonts/Syncopate-LICENSE.txt /usr/lib/plasmalogin/defaults.conf \
    /etc/xdg/kscreenlockerrc /etc/xdg/autostart/andromeda-tema.desktop; do
    [[ -s "${ROOT}${archivo}" ]]
done
for script in /usr/libexec/andromeda-tema-usuario /usr/libexec/andromeda-aceleracion-grafica; do
    [[ -x "${ROOT}${script}" ]]
    bash -n "${ROOT}${script}"
done
# Los demás temas: el motor que dibuja las apps, su cambio al elegir uno en Ajustes y sus letras.
# (Que cada tema traiga todas sus piezas lo revisa pruebas/test_temas.py, en el paso 92.)
[[ -x "${ROOT}/usr/libexec/andromeda-tema" ]]
[[ -L "${ROOT}/usr/lib/systemd/user/graphical-session.target.wants/andromeda-tema.path" ]]
[[ -e "${ROOT}/usr/lib/systemd/user/graphical-session.target.wants/andromeda-tema.path" ]]
for tema in "${ROOT}"/usr/share/icons/Andromeda-*; do
    # Sus carpetas, también en chico y para pantallas de doble densidad, sin enlaces rotos.
    [[ "$(find "${tema}/places/22/" "${tema}/places/22@2x/" "${tema}/places/16@2x/" -name '*.png' | wc -l)" -ge 200 ]]
    [[ -n "${ROOT}" || "$(readlink -f "${tema}/places/22/folder-music-symbolic.svg")" == /usr/share/icons/breeze*/places/22/*.svg ]]
    [[ -n "${ROOT}" || -z "$(find -L "${tema}" -type l)" ]]
done
if [[ -z "${ROOT}" ]]; then
    [[ -s /usr/lib64/qt6/plugins/styles/libkvantum.so ]]
    [[ -z "$(find /usr/share/Kvantum /usr/share/color-schemes -mindepth 1 -maxdepth 1 -name 'Kv*')" ]]
    [[ "$(/usr/libexec/andromeda-tema lista --json | jq -r '[.temas[].id] | join(" ")')" == cosmico* ]]
    XDG_RUNTIME_DIR=/tmp systemd-analyze --user verify /usr/lib/systemd/user/andromeda-tema.{path,service}
    while IFS= read -r letra; do
        [[ "$(fc-match -f '%{family}' "${letra}")" == *"${letra}"* ]]
    done < <(jq -r '.letras[]' /usr/share/andromeda/temas/*.json | sort -u; echo 'Martian Mono')
fi
# Lo de fábrica es lo mismo que pide el tema cósmico: una cuenta nueva y una que vuelve a él quedan iguales.
de_fabrica() {
    awk -v grupo="[$2]" -v clave="$3=" '$0 == grupo { d = 1; next } /^\[/ { d = 0 } d && index($0, clave) == 1 { print substr($0, length(clave) + 1); exit }' "${ROOT}/etc/xdg/$1"
}
cosmico="${ROOT}/usr/share/andromeda/temas/cosmico.json"
[[ "$(de_fabrica kdeglobals KDE widgetStyle)" == kvantum ]]
[[ "$(de_fabrica Kvantum/kvantum.kvconfig General theme)" == "$(jq -r .kvantum "${cosmico}")" ]]
[[ "$(de_fabrica kdeglobals Icons Theme)" == "$(jq -r .iconos "${cosmico}")" ]]
[[ "$(de_fabrica plasmarc Theme name)" == "$(jq -r .estilo "${cosmico}")" ]]
[[ "$(de_fabrica kwinrc org.kde.kdecoration2 library)" == "$(jq -r .marco.library "${cosmico}")" ]]
[[ "$(de_fabrica kwinrc org.kde.kdecoration2 theme)" == "$(jq -r .marco.theme "${cosmico}")" ]]
[[ "$(de_fabrica konsolerc 'Desktop Entry' DefaultProfile)" == "$(jq -r .terminal "${cosmico}").profile" ]]
if [[ -z "${ROOT}" ]]; then
    [[ "$(GSETTINGS_BACKEND=memory gsettings get org.gnome.desktop.interface gtk-theme)" == "'Breeze'" ]]
fi
# Las letras de fábrica son las mismas que el tema cósmico pide al volver a él.
for clave in font menuFont toolBarFont smallestReadableFont activeFont; do
    [[ "$(grep -m1 "^${clave}=" "${ROOT}${lnf}/contents/defaults")" == "$(grep -m1 "^${clave}=" "${ROOT}/etc/xdg/kdeglobals")" ]]
done
# Sin aceleración gráfica (máquinas virtuales), el fondo se queda quieto de fábrica.
grep -q '<entry name="PausarSinAceleracion" type="Bool">' "${ROOT}${fondo}/contents/config/main.xml"
grep -q 'Aceleracion.qml' "${ROOT}${fondo}/contents/ui/main.qml"
# Fondo «Lluvia de código y notas»: el animado y su versión fija, con sus 24 tiras.
lluvia=/usr/share/plasma/wallpapers/org.andromeda.lluvia
[[ "$(jq -r '.KPlugin.Id' "${ROOT}${lluvia}/metadata.json")" == org.andromeda.lluvia ]]
[[ "$(jq -r '.KPlugin.Id' "${ROOT}/usr/share/wallpapers/AndromedaLluvia/metadata.json")" == AndromedaLluvia ]]
for archivo in main.qml config.qml Vigia.qml Bateria.qml Aceleracion.qml; do
    [[ -s "${ROOT}${lluvia}/contents/ui/${archivo}" ]]
done
for archivo in "${lluvia}/contents/config/main.xml" "${lluvia}/contents/images/fondo.jpg" \
    "${lluvia}/contents/images/fondo@2x.jpg" /usr/share/wallpapers/AndromedaLluvia/contents/images/3840x2160.jpg \
    /usr/share/wallpapers/AndromedaLluvia/contents/screenshot.png; do
    [[ -s "${ROOT}${archivo}" ]]
done
# Fondo «Sudo en el mirador»: sale Sudo, así que lleva la licencia de la mascota.
mirador=/usr/share/wallpapers/AndromedaMirador
[[ "$(jq -r '.KPlugin | .Id + " " + .License' "${ROOT}${mirador}/metadata.json")" == 'AndromedaMirador CC-BY-NC-4.0' ]]
[[ -s "${ROOT}${mirador}/contents/images/3840x2400.jpg" && -s "${ROOT}${mirador}/contents/screenshot.png" ]]
hoyo=/usr/share/wallpapers/AndromedaAgujero
[[ "$(jq -r '.KPlugin.Id' "${ROOT}${hoyo}/metadata.json")" == AndromedaAgujero ]]
[[ -s "${ROOT}${hoyo}/contents/images/3840x2400.jpg" && -s "${ROOT}${hoyo}/contents/screenshot.png" ]]
[[ "$(find "${ROOT}${lluvia}/contents/images" -name 'tira-[0-9][0-9].png' -size +1k | wc -l)" -eq 24 ]]
[[ "$(find "${ROOT}${lluvia}/contents/images" -name 'tira-[0-9][0-9]@2x.png' -size +1k | wc -l)" -eq 24 ]]
grep -q '<entry name="PausarSinAceleracion" type="Bool">' "${ROOT}${lluvia}/contents/config/main.xml"
# Fondos vivos: cada uno del catálogo tiene su escena, su miniatura y, si es de pura luz, la foto que se ve
# sin tarjeta gráfica; son tres por tema, y cada tema trae puesto uno suyo.
vivos="${ROOT}/usr/share/plasma/wallpapers/org.andromeda.vivos"
[[ "$(jq -r '.KPlugin.Id' "${vivos}/metadata.json")" == org.andromeda.vivos ]]
catalogo="$(sed -n '/^var todos = \[$/,/^\];$/p' "${vivos}/contents/ui/fondos.js" | sed '1s/.*/[/; $s/.*/]/')"
[[ "$(jq length <<<"${catalogo}")" -ge 24 ]]
while IFS=$'\t' read -r id escena luz foto; do
    [[ -s "${vivos}/contents/ui/escenas/${escena}.qml" && -s "${vivos}/contents/images/chicas/${id}.jpg" ]]
    if [[ "${luz}" == true ]]; then [[ -s "${vivos}/contents/images/fijos/${id}.jpg" ]]; else [[ -d "${ROOT}/usr/share/wallpapers/${foto}" ]]; fi
done < <(jq -r '.[] | [.id, .escena, .luz, .foto] | @tsv' <<<"${catalogo}")
for tema in "${ROOT}"/usr/share/andromeda/temas/*.json; do
    jq -e --argjson todos "${catalogo}" '. as $t | $t.fondo.plugin == "org.andromeda.vivos" and any($todos[]; .id == $t.fondo.ajustes.Escena and .tema == $t.id)' "${tema}" >/dev/null
done
while read -r sombra; do
    [[ -s "${vivos}/contents/${sombra}" ]]
done < <(grep -rhoE 'sombras/[a-z]+\.(frag|vert)\.qsb' "${vivos}/contents/ui" | sort -u)
# Widgets de Andromeda: sus paquetes son válidos y cada módulo QML que importan existe.
estilo=/usr/lib64/qt6/qml/org/andromeda/estilo
for archivo in qmldir Estilo.qml Tarjeta.qml Boton.qml Medidor.qml Interruptor.qml Escenario.qml Ordenes.qml Letra.qml letra.js tarjeta.png tarjeta@2x.png \
    sombra.png esfera.png vidrio.png metronomo.png vinilo.png galaxia.png grabar.png grabar@2x.png \
    cielo.png cielo@2x.png; do
    [[ -s "${ROOT}${estilo}/${archivo}" ]]
done
for widget in metronomo sistema sonando ideas afinador cielo letra sesiones tono; do
    paquete="/usr/share/plasma/plasmoids/org.andromeda.${widget}"
    [[ "$(jq -r '.KPlugin.Id' "${ROOT}${paquete}/metadata.json")" == "org.andromeda.${widget}" ]]
    [[ -s "${ROOT}${paquete}/contents/ui/main.qml" ]]
done
# Las cuentas del cielo las comparten el widget, las fugaces del fondo y el arranque.
for archivo in astronomia.js meteoros.js frases.js Llamada.qml; do
    [[ -s "${ROOT}${estilo}/${archivo}" ]]
done
for color in azul verde dorada; do
    [[ -s "${ROOT}/usr/share/plasma/wallpapers/org.andromeda.cosmos/contents/images/fugaz-${color}.png" ]]
    [[ -s "${ROOT}/usr/share/plasma/wallpapers/org.andromeda.cosmos/contents/images/fugaz-${color}-cabeza.png" ]]
done
grep -q '<entry name="Fugaces" type="Bool">' "${ROOT}/usr/share/plasma/wallpapers/org.andromeda.cosmos/contents/config/main.xml"
for ayudante in metronomo ideas afinador cielo letra; do
    [[ -x "${ROOT}/usr/libexec/andromeda-${ayudante}" ]]
    python3 -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "${ROOT}/usr/libexec/andromeda-${ayudante}"
done
# La pantalla de arranque: el tema está completo y es el de fábrica (el paso 78 ya comprobó
# que quedara también en el initramfs).
arranque=/usr/share/plymouth/themes/andromeda
grep -qx 'ModuleName=two-step' "${ROOT}${arranque}/andromeda.plymouth"
grep -qx 'Theme=andromeda' "${ROOT}/usr/share/plymouth/plymouthd.defaults"
for imagen in watermark background-tile lock entry bullet capslock keyboard keymap-render; do
    [[ -s "${ROOT}${arranque}/${imagen}.png" ]]
done
# Una vuelta entera del disco: sesenta cuadros, uno por cada paso de Plymouth. Y las capas con que la bienvenida
# baja la aguja.
[[ "$(find "${ROOT}${arranque}" -name 'throbber-00[0-9][0-9].png' -size +1k | wc -l)" -eq 60 ]]
for capa in mueble cara brillo sombra sonando brazo surco; do
    [[ -s "${ROOT}${lnf}/contents/splash/images/${capa}.webp" ]]
done
for cuentas in medidas perspectiva; do
    [[ -s "${ROOT}${lnf}/contents/splash/${cuentas}.js" ]]
done
# Despegue, la bienvenida: su plasmoide (oculto en «Añadir widgets»), sus imágenes y
# su sonido, el ayudante, la entrada del menú y el autoinicio; lo que usa de otros
# paquetes; y ya sin el Portal de Bazzite, sus anuncios ni la bienvenida de KDE.
despegue=/usr/share/plasma/plasmoids/org.andromeda.despegue
[[ "$(jq -r '.KPlugin.Id' "${ROOT}${despegue}/metadata.json")" == org.andromeda.despegue ]]
[[ "$(jq -r '.NoDisplay' "${ROOT}${despegue}/metadata.json")" == true ]]
for archivo in main Fondo Intro Novedades Constelacion Sudo Hueco Encabezado Palomita \
    PasoConoce PasoLook PasoApps PasoPrivacidad PasoFinal FotoFondo Riel Suena; do
    [[ -s "${ROOT}${despegue}/contents/ui/${archivo}.qml" ]]
done
# Con cada versión de Despegue hay algo que contar, y nada de una que todavía no existe.
[[ "$(sed -n 's/^VERSION=//p' "${ROOT}/usr/libexec/andromeda-despegue")" -eq \
    "$(grep -oE '^ +version: [0-9]+' "${ROOT}${despegue}/contents/ui/Novedades.qml" | grep -oE '[0-9]+' | sort -n | tail -1)" ]]
for imagen in sudo-{piloto,piloto-saluda,dj,superusuario}{,-parpadea,-habla} llama brillo-cian brillo-violeta \
    sombra destello rotulo; do
    [[ -s "${ROOT}${despegue}/contents/images/${imagen}.png" && -s "${ROOT}${despegue}/contents/images/${imagen}@2x.png" ]]
done
[[ -s "${ROOT}${despegue}/contents/sounds/despegue.oga" ]]
for archivo in /usr/share/wallpapers/AndromedaCosmico/contents/screenshot.png \
    /usr/share/wallpapers/AndromedaLluvia/contents/screenshot.png \
    /usr/share/plasma/wallpapers/org.andromeda.cosmos/contents/images/cielo.jpg \
    /usr/share/plasma/wallpapers/org.andromeda.cosmos/contents/images/disco.png \
    /usr/share/plasma/wallpapers/org.andromeda.cosmos/contents/images/estrellas-a.png \
    /usr/share/plasma/wallpapers/org.andromeda.cosmos/contents/images/estrellas-b.png \
    /usr/share/icons/hicolor/scalable/apps/andromeda-phantom.svg \
    /usr/share/icons/hicolor/scalable/apps/andromeda-phantom-browser.svg \
    /usr/share/applications/andromeda-despegue.desktop /etc/xdg/autostart/andromeda-despegue.desktop; do
    [[ -s "${ROOT}${archivo}" ]]
done
[[ -s "${ROOT}${despegue}/contents/sounds/fiesta.oga" && -s "${ROOT}${despegue}/contents/ui/Fiesta.qml" ]]
[[ -x "${ROOT}/usr/libexec/andromeda-despegue" ]]
bash -n "${ROOT}/usr/libexec/andromeda-despegue"
[[ ! -e "${ROOT}/etc/skel/.config/autostart/bazzite-portal.desktop" ]]
[[ ! -e "${ROOT}/etc/xdg/autostart/bazzite-announcement.desktop" ]]
grep -qx 'ShowUpdatePage=false' "${ROOT}/etc/xdg/plasma-welcomerc"
grep -qx 'LastSeenVersion=6.0.0' "${ROOT}/etc/xdg/plasma-welcomerc"
# En plasma-setup (si la base lo trae), Sudo en lugar de Konqi.
final="${ROOT}/usr/share/plasma/packages/org.kde.plasmasetup.finished/contents/ui"
if [[ -f "${final}/main.qml" ]] && grep -q 'konqi-calling.png' "${final}/main.qml"; then
    cmp -s "${final}/konqi-calling.png" "${ROOT}${despegue}/contents/images/sudo-piloto-saluda@2x.png"
    # REUSE-IgnoreStart
    grep -qx 'SPDX-License-Identifier: CC-BY-NC-4.0' "${final}/konqi-calling.png.license"
    # REUSE-IgnoreEnd
fi
# Sudo es la mascota: su imagen lleva su propia licencia (CC BY-NC 4.0) y el aviso.
for archivo in CC-BY-NC-4.0.txt AVISO.txt; do
    [[ -s "${ROOT}/usr/share/licenses/andromeda-sudo/${archivo}" ]]
done
grep -q 'Attribution-NonCommercial 4.0 International' "${ROOT}/usr/share/licenses/andromeda-sudo/CC-BY-NC-4.0.txt"

if [[ -z "${ROOT}" ]]; then
    # Despegue: el ayudante responde aun sin sesión de Plasma.
    [[ "$(/usr/libexec/andromeda-despegue estado | jq -r '.version')" =~ ^[0-9]+$ ]]
    [[ "$(/usr/libexec/andromeda-despegue apps | jq '.apps | length')" -eq 10 ]]
    [[ "$(HOME="$(mktemp -d)" /usr/libexec/andromeda-despegue estado | jq -c '[.suena.ambiente.encendido, (.suena.musica.lista | length)]')" == '[false,8]' ]]
    # El afinador reconoce un La de 440 Hz (y numpy está para buscarlo).
    prueba="$(mktemp -d)"
    python3 -c 'import math, struct, sys; open(sys.argv[1], "wb").write(b"".join(struct.pack("<h", int(12000 * math.sin(2 * math.pi * 440 * i / 48000))) for i in range(24000)))' "${prueba}/la.raw"
    leido="$(/usr/libexec/andromeda-afinador analizar "${prueba}/la.raw" | awk 'NR == 3 { print $3 }')"
    rm -rf "${prueba}"
    awk -v f="${leido}" 'BEGIN { exit !(f > 439.9 && f < 440.1) }'
    # El cielo de esta noche sabe dónde está la Ciudad de México por su zona horaria.
    [[ "$(TZ=America/Mexico_City /usr/libexec/andromeda-cielo | jq -r '.lat')" == 19.4 ]]
    for orden in pw-record gio notify-send busctl; do
        command -v "${orden}" >/dev/null
    done
    for modulo in QtMultimedia QtQuick/Effects QtQuick/Shapes org/kde/ksysguard/sensors org/kde/plasma/private/mpris \
        org/kde/plasma/plasma5support org/kde/kirigami org/kde/kcmutils org/kde/plasma/configuration; do
        if ! compgen -G "/usr/lib*/qt6/qml/${modulo}/qmldir" >/dev/null; then
            echo "::error::Falta el módulo QML ${modulo} que usan los widgets de Andromeda"
            exit 1
        fi
    done
    # El compás del metrónomo se arma en un segundo (96 BPM, 4/4: 2.5 s de audio).
    compas="$(XDG_RUNTIME_DIR="$(mktemp -d)" /usr/libexec/andromeda-metronomo 96 4)"
    [[ "$(stat -c %s "${compas}")" -eq $((44 + 120000 * 2)) ]]
fi

# «Se me fue», Ecos, Cabinas, Cuarentena y ¿Por qué no suena?: sus programas, sus ventanas y lo que usan.
for programa in /usr/bin/andromeda-semefue /usr/bin/andromeda-ecos /usr/bin/andromeda-cabina /usr/bin/andromeda-cuarentena /usr/bin/andromeda-suena \
    /usr/libexec/andromeda-cabina-interior /usr/libexec/andromeda-cuarentena-dentro; do
    [[ -x "${ROOT}${programa}" ]]
    python3 -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "${ROOT}${programa}"
done
for programa in ventana cabina-atajo; do
    [[ -x "${ROOT}/usr/libexec/andromeda-${programa}" ]]
    bash -n "${ROOT}/usr/libexec/andromeda-${programa}"
done
# Donde viene Homebrew, cada cabina se arma el suyo con ese paquete: que siga trayéndolo donde se espera.
if [[ -e "${ROOT}/usr/share/homebrew.tar.zst" ]]; then
    tar --zstd -tf "${ROOT}/usr/share/homebrew.tar.zst" >/tmp/homebrew.txt
    grep -q 'linuxbrew/\.linuxbrew/bin/brew$' /tmp/homebrew.txt
    rm /tmp/homebrew.txt
fi
# La nota de la casa: los agentes de IA que instale la persona la encuentran donde la buscan, y es la de esta versión.
# Andromeda no trae ninguno: si un día viniera uno en la base, que se sepa aquí.
[[ -x "${ROOT}/usr/bin/andromeda-nota" ]]
nota="$(ANDROMEDA_NOTA_RAIZ="${ROOT:-/}" ANDROMEDA_PYTHON="${ROOT}/usr/share/andromeda/python" "${ROOT}/usr/bin/andromeda-nota" --json)"
[[ "$(jq -c '.archivos' <<<"${nota}")" == '{"/etc/claude-code/CLAUDE.md":"puesta","/etc/codex/config.toml":"puesta"}' ]]
for agente in claude codex; do
    [[ ! -e "${ROOT}/usr/bin/${agente}" ]]
done
# Cada ventana tiene su programa (paso 76), y su acceso del menú dice cuál es: por ahí la
# reconoce el dock.
for ventana in despegue ecos cabinas cuarentena preparar creadores radeon estudio modos suena escenario actualizar agujero constelaciones; do
    cmp -s "${ROOT}/usr/bin/plasmawindowed" "${ROOT}/usr/libexec/andromeda-ventanas/andromeda-${ventana}"
    [[ -x "${ROOT}/usr/libexec/andromeda-ventanas/andromeda-${ventana}" ]]
    acceso="${ROOT}/usr/share/applications/andromeda-${ventana}.desktop"
    grep -qx "StartupWMClass=andromeda-${ventana}" "${acceso}"
    grep -qE "^Exec=/usr/libexec/andromeda-ventana ${ventana}( %f)?$" "${acceso}"
    grep -qx 'SingleMainWindow=true' "${acceso}"
done
[[ -s "${ROOT}/usr/share/plasma/plasmoids/org.andromeda.ideas/contents/ui/SeMeFue.qml" ]]
declare -A piezas=([ecos]="Disco Renglon Boleto" [cabinas]="Ventanal Canal Cursor Letrero Rotulo Tecla Nueva Selector Cambios HojaDeTomas Teletipo Cartel" [cuarentena]="Capsula Hoja Expediente Sello Monitor Polaroid"
    [suena]="Pedalera Pedal Cable Bafle Letrero" [constelaciones]="Lamina Ocular Arco Nota Placa Renglon")
declare -A dibujos=([ecos]="disco disco-luz brazo" [cabinas]="espuma marco vidrio consola tornillo letrero letrero-vidrio tecla tecla-luz boton-rojo canal ranura fader hoja cinta circulo papel-continuo carton tirita papelito mano"
    [cuarentena]="capsula-atras capsula-frente papel broche franjas sello-peligroso-es sello-sospechoso-es sello-nada-raro-es sello-sin-probar-es sello-peligroso-en"
    [suena]="tablero pedal-entrada pedal-programa pedal-suyo pedal-equipo perilla perilla-marca mirilla mirilla-vidrio aguja aguja-vidrio pisada pisada-abajo
        foco-apagado foco-encendido foco-ambar foco-rojo cinta-1 cinta-2 cinta-3 clavija clavija-suelta bafle cono cono-luz letrero sudo nota-1 nota-2"
    [constelaciones]="astro-a astro-b astro-c ocular vidrio cielo estrella-fria estrella-blanca estrella-tibia nota chinche placa sudo")
for ventana in ecos cabinas cuarentena suena constelaciones; do
    paquete="/usr/share/plasma/plasmoids/org.andromeda.${ventana}"
    [[ "$(jq -r '.KPlugin.Id' "${ROOT}${paquete}/metadata.json")" == "org.andromeda.${ventana}" ]]
    [[ "$(jq -r '.NoDisplay' "${ROOT}${paquete}/metadata.json")" == true ]]
    for archivo in main ${piezas[${ventana}]}; do
        [[ -s "${ROOT}${paquete}/contents/ui/${archivo}.qml" ]]
    done
    for imagen in ${dibujos[${ventana}]}; do
        [[ -s "${ROOT}${paquete}/contents/images/${imagen}.png" ]]
    done
    [[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-${ventana}.svg" ]]
    grep -q "^Exec=/usr/libexec/andromeda-ventana ${ventana}" "${ROOT}/usr/share/applications/andromeda-${ventana}.desktop"
done
# El Cubo: el servicio, y cada cara con su ventana, su acceso y su ícono. Si el taller no pudo hacer
# el programa que las abre, no debe quedar ninguna a medias.
[[ -x "${ROOT}/usr/bin/andromeda-cubo" ]]
python3 -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "${ROOT}/usr/bin/andromeda-cubo"
if [[ -x "${ROOT}/usr/libexec/andromeda-cara" ]]; then
    caras="${ROOT}/usr/share/andromeda/caras"
    ventanas=(consola torre fantasma papel juegos)
    [[ -x "${ROOT}/usr/libexec/andromeda-consola" ]]
    grep -qx 'Exec=/usr/bin/andromeda-cubo consola servir' "${ROOT}/usr/share/dbus-1/services/org.andromedalinux.Consola.service"
    for cara in "${ventanas[@]}"; do
        [[ -s "${caras}/${cara}/main.qml" && -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-${cara}.svg" ]]
        acceso="${ROOT}/usr/share/applications/andromeda-${cara}.desktop"
        grep -qx "Exec=/usr/libexec/andromeda-cara ${cara}" "${acceso}"
        grep -qx "StartupWMClass=andromeda-${cara}" "${acceso}"
        # Cada imagen y cada sonido que se nombra, está.
        while read -r archivo; do
            [[ -s "${caras}/${cara}/${archivo}" ]]
        done < <(grep -ohE '"(imagenes|sonidos|sombras)/[a-z0-9.-]+\.(webp|wav|qsb)"' "${caras}/${cara}"/*.qml | tr -d '"' | sort -u)
        # Y su retrato, para verla en el Cubo antes de haber entrado.
        [[ -s "${caras}/${cara}/retrato-es.webp" && -s "${caras}/${cara}/retrato-en.webp" ]]
    done
    # El Cubo que gira: el efecto de KWin, encendido de fábrica y con todas sus piezas, y su botón.
    gira="${ROOT}/usr/share/kwin/effects/andromeda_cubo"
    [[ "$(jq -r '.KPlugin.Id + " " + .KPackageStructure + " " + (.KPlugin.EnabledByDefault | tostring)' "${gira}/metadata.json")" == "andromeda_cubo KWin/Effect true" ]]
    while read -r archivo; do
        [[ -s "${gira}/contents/ui/${archivo}" ]]
    done < <(grep -ohE '"(imagenes|sombras)/[a-z0-9.-]+\.(webp|qsb)"' "${gira}"/contents/ui/*.qml | tr -d '"' | sort -u)
    [[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-cubo.svg" ]]
    grep -qx 'Exec=/usr/bin/andromeda-cubo girar' "${ROOT}/usr/share/applications/andromeda-cubo.desktop"
    [[ -s "${ROOT}/usr/share/plasma/plasmoids/org.andromeda.cubo/contents/shaders/cubito.frag.qsb" ]]
    grep -q 'addWidget("org.andromeda.cubo")' "${ROOT}/usr/share/plasma/look-and-feel/org.andromeda.cosmico.desktop/contents/layouts/org.kde.plasma.desktop-layout.js"
    # Lo que solo el sistema puede cerrar: su ventanilla está encendida, y el servicio despierta con ella.
    python3 -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "${ROOT}/usr/libexec/andromeda-cerrojos"
    [[ -x "${ROOT}/usr/libexec/andromeda-cerrojos" && -s "${ROOT}/usr/lib/systemd/system/andromeda-cerrojos.service" ]]
    [[ "$(systemctl --root="${ROOT:-/}" is-enabled andromeda-cerrojos.socket)" == enabled ]]
    if [[ -z "${ROOT}" ]]; then
        command -v nft >/dev/null
        # Que encuentren sus bibliotecas: si no, ninguna cara abre.
        [[ "$(ldd /usr/libexec/andromeda-cara /usr/libexec/andromeda-consola)" != *"not found"* ]]
        grep -q 'no-existe' <<<"$(QT_QPA_PLATFORM=offscreen timeout 20 /usr/libexec/andromeda-cara no-existe 2>&1 || true)"
    fi
else
    [[ ! -e "${ROOT}/usr/share/andromeda/caras" && ! -e "${ROOT}/usr/share/applications/andromeda-papel.desktop" ]]
    [[ ! -e "${ROOT}/usr/share/kwin/effects/andromeda_cubo" && ! -e "${ROOT}/usr/share/plasma/plasmoids/org.andromeda.cubo" && ! -e "${ROOT}/usr/share/applications/andromeda-cubo.desktop" ]]
    [[ ! -e "${ROOT}/usr/lib/systemd/system/andromeda-cerrojos.socket" ]]
    [[ ! -e "${ROOT}/usr/share/applications/andromeda-consola.desktop" && ! -e "${ROOT}/usr/share/dbus-1/services/org.andromedalinux.Consola.service" ]]
    [[ ! -e "${ROOT}/usr/share/applications/andromeda-juegos.desktop" && ! -e "${ROOT}/usr/share/applications/andromeda-fantasma.desktop" && ! -e "${ROOT}/usr/share/applications/andromeda-torre.desktop" ]]
fi
grep -qx 'SystemdService=andromeda-cubo.service' "${ROOT}/usr/share/dbus-1/services/org.andromedalinux.Cubo.service"
for unidad in andromeda-semefue.service andromeda-ecos.service andromeda-ecos.timer andromeda-ecos-conectado@.service \
    andromeda-cabina@.service andromeda-piloto@.service andromeda-examen@.service andromeda-cabinas.slice andromeda-afinado.service andromeda-escenario.service andromeda-constelacion.service andromeda-cubo.service; do
    [[ -s "${ROOT}/usr/lib/systemd/user/${unidad}" ]]
    # Nada de esto arranca por su cuenta: ni escuchar, ni copiar, ni abrir cabinas.
    estado="$(systemctl --root="${ROOT:-/}" --global is-enabled "${unidad}" 2>/dev/null || true)"
    if [[ "${estado}" =~ ^(enabled|enabled-runtime|linked)$ ]]; then
        echo "${unidad} quedó encendido y debe venir apagado" >&2
        exit 1
    fi
done
[[ -s "${ROOT}/usr/lib/udev/rules.d/99-andromeda-ecos.rules" ]]
[[ -s "${ROOT}/usr/share/andromeda/ecos/excluir.txt" ]]
# Las copias de cada hora: su guion, sus temporizadores (apagados de fábrica) y su permiso, con contraseña.
[[ -x "${ROOT}/usr/libexec/andromeda-ecos-horas" ]]
bash -n "${ROOT}/usr/libexec/andromeda-ecos-horas"
for unidad in andromeda-ecos-horas andromeda-ecos-espacio; do
    [[ -s "${ROOT}/usr/lib/systemd/system/${unidad}.service" ]]
    [[ "$(systemctl --root="${ROOT:-/}" is-enabled "${unidad}.timer" 2>/dev/null || true)" == disabled ]]
done
grep -q '<allow_active>auth_admin</allow_active>' "${ROOT}/usr/share/polkit-1/actions/org.andromedalinux.ecos-horas.policy"
[[ -s "${ROOT}/usr/share/andromeda/cuarentena/sintetizador-gratis.py" ]]
if [[ -z "${ROOT}" ]]; then
    for orden in kscreen-doctor restic flac fusermount3 bwrap pasta dbus-daemon kwin_wayland Xwayland auditctl nft ip ldd; do
        command -v "${orden}" >/dev/null
    done
    for modulo in org/kde/pipewire org/kde/plasma/workspace/dbus QtQuick/Dialogs; do
        compgen -G "/usr/lib*/qt6/qml/${modulo}/qmldir" >/dev/null
    done
    # La Cuarentena arranca con el núcleo de esta misma imagen: que traiga lo que necesita.
    nucleo="$(find /usr/lib/modules -mindepth 2 -maxdepth 2 -name vmlinuz | head -1)"
    for modulo in 9p 9pnet_virtio fuse dummy nft_redir nft_chain_nat nft_ct; do
        if ! grep -qE "/${modulo}\\.ko" "${nucleo%/vmlinuz}/modules.dep" "${nucleo%/vmlinuz}/modules.builtin"; then
            echo "::error::Al núcleo le falta el módulo ${modulo} que usa la Cuarentena"
            exit 1
        fi
    done
    [[ "$(HOME="$(mktemp -d)" XDG_RUNTIME_DIR="$(mktemp -d)" andromeda-cuarentena reportes --json | jq -c '.faltan')" == '[]' ]]
    # El demonio de auditoría de Andromeda no existe: la auditoría solo se usa dentro de la máquina.
    [[ "$(systemctl is-enabled auditd.service 2>/dev/null || true)" != "enabled" ]] || echo "auditd viene encendido de la base"
fi

# ¿Por qué no suena?: el servicio que D-Bus enciende al abrir la ventana, su sonido de prueba y lo que usa.
grep -qx 'Exec=/usr/bin/andromeda-suena servir' "${ROOT}/usr/share/dbus-1/services/org.andromedalinux.Suena.service"
[[ -s "${ROOT}/usr/share/andromeda/suena/prueba.oga" ]]
if [[ -z "${ROOT}" ]]; then
    for orden in pw-dump pw-record pw-play pw-link wpctl pactl kstart; do
        command -v "${orden}" >/dev/null
    done
    # Sin sonido encendido (como aquí) también contesta, y dice qué falta.
    [[ "$(HOME="$(mktemp -d)" XDG_RUNTIME_DIR="$(mktemp -d)" andromeda-suena --json | jq -r '.corte.arreglo[0]')" == reiniciar ]]
fi

# Sistema afinado: su programa, su rueda con todas sus imágenes, y que oiga y toque de verdad.
[[ -x "${ROOT}/usr/bin/andromeda-afinado" ]]
for archivo in /usr/bin/andromeda-afinado /usr/share/andromeda/python/andromeda/{afinado,afinado_servicio,oido,sonidos}.py; do
    python3 -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "${ROOT}${archivo}"
done
rueda=/usr/share/plasma/plasmoids/org.andromeda.tono
[[ -s "${ROOT}${rueda}/contents/ui/Rueda.qml" && -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-afinado.svg" ]]
for imagen in sombra rueda nombres-es nombres-en luz-fija aro remache chinche destello sostenido bemol; do
    [[ -s "${ROOT}${rueda}/contents/images/${imagen}.png" ]]
done
if [[ -z "${ROOT}" ]]; then
    prueba="$(mktemp -d)"
    [[ "$(HOME="${prueba}" XDG_RUNTIME_DIR="${prueba}" andromeda-afinado --json | jq -c .)" == '{"activo":false}' ]]
    HOME="${prueba}" python3 -B -c 'import sys; sys.path.insert(0, "/usr/share/andromeda/python"); from andromeda import afinado, sonidos; sonidos.escribir_tema("cosmico", sys.argv[1], afinado.leer_tono("Fa# menor"))' "${prueba}"
    [[ -s "${prueba}/andromeda-cosmico/stereo/message-new-instant.oga" ]]
    rm -rf "${prueba}"
fi

# Modo Escenario: su programa, su camerino con todas sus imágenes, los tres visuales y lo que calla.
[[ -x "${ROOT}/usr/bin/andromeda-escenario" ]]
for archivo in /usr/bin/andromeda-escenario /usr/libexec/andromeda-letra /usr/share/andromeda/python/andromeda/{escenario,escenario_servicio,letras,prestado,pulso}.py; do
    python3 -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "${ROOT}${archivo}"
done
camerino=/usr/share/plasma/plasmoids/org.andromeda.escenario
[[ "$(jq -r '.KPlugin.Id, .NoDisplay' "${ROOT}${camerino}/metadata.json" | paste -sd ' ')" == "org.andromeda.escenario true" ]]
for archivo in main Camerino Atril Telon Reproductor; do
    [[ -s "${ROOT}${camerino}/contents/ui/${archivo}.qml" ]]
done
for visual in galaxia luces surcos; do
    [[ -s "${ROOT}${camerino}/contents/shaders/${visual}.frag.qsb" ]]
done
while read -r imagen; do
    if [[ ! -s "${ROOT}${camerino}/contents/images/${imagen}" ]]; then
        echo "::error::Al camerino del Modo Escenario le falta la imagen ${imagen}" >&2
        exit 1
    fi
done < <(grep -oE 'img\("[a-z-]+\.(png|webp)"' "${ROOT}${camerino}/contents/ui/Camerino.qml" | cut -d'"' -f2 | sort -u
    printf 'gobo-%s.png\n' {galaxia,luces,surcos}{,-luz})
[[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-escenario.svg" ]]
[[ -s "${ROOT}/usr/share/fonts/andromeda/PermanentMarker-Regular.ttf" && -s "${ROOT}/usr/share/licenses/andromeda-fonts/PermanentMarker-LICENSE.txt" ]]
grep -qx 'Exec=/usr/bin/andromeda-escenario pulso' "${ROOT}/usr/share/dbus-1/services/org.andromedalinux.Pulso.service"
for unidad in uupd rpm-ostreed-automatic bootc-fetch-apply-updates; do
    grep -qx 'ConditionPathExistsGlob=!/run/user/\*/andromeda-escenario/activo' "${ROOT}/usr/lib/systemd/system/${unidad}.service.d/20-andromeda-estudio.conf"
done
if [[ -z "${ROOT}" ]]; then
    compgen -G "/usr/lib*/qt6/plugins/imageformats/libqwebp.so" >/dev/null
    compgen -G "/usr/lib*/qt6/qml/org/kde/plasma/private/mpris/qmldir" >/dev/null
    [[ "$(HOME="$(mktemp -d)" XDG_RUNTIME_DIR="$(mktemp -d)" andromeda-escenario estado --json | jq -c .)" == '{"activo":false}' ]]
fi

# Los Modos: su programa, su tablero con todas sus piezas, su atajo y su lugar en la barra. Vienen en Normal.
for archivo in /usr/bin/andromeda-{modo,3d,equilibrio} /usr/share/andromeda/python/andromeda/{modo,modo_servicio,pantallas,prestado,ia,fusible,grafica,creacion,creadores,traspaso,descarga_3d,partidas,equilibrio,pesos}.py; do
    python3 -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "${ROOT}${archivo}"
done
for herramienta in modo 3d equilibrio; do
    [[ -x "${ROOT}/usr/bin/andromeda-${herramienta}" ]]
done
creadores=/usr/share/plasma/plasmoids/org.andromeda.creadores
jq -e '.KPlugin.Id == "org.andromeda.creadores" and .NoDisplay' "${ROOT}${creadores}/metadata.json" >/dev/null
for archivo in main Taller; do
    [[ -s "${ROOT}${creadores}/contents/ui/${archivo}.qml" ]]
done
[[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-creadores.svg" ]]
for archivo in prisma/{panel.py,archivos.json} engine/{plugin.cfg,plugin.gd} traspaso/{exportar.py,andromeda_traspaso.py}; do
    [[ -s "${ROOT}/usr/share/andromeda/creadores/${archivo}" ]]
done
tablero=/usr/share/plasma/plasmoids/org.andromeda.modos
[[ "$(jq -r '.KPlugin.Id' "${ROOT}${tablero}/metadata.json")" == org.andromeda.modos ]]
for archivo in main.qml Tablero.qml Camino.qml Reloj.qml Perilla.qml Testigos.qml Guantera.qml Consola.qml Cartilla.qml Tecla.qml Escrito.qml lecturas.js; do
    [[ -s "${ROOT}${tablero}/contents/ui/${archivo}" ]]
done
while read -r imagen; do
    if [[ ! -s "${ROOT}${tablero}/contents/images/${imagen}" ]]; then
        echo "::error::Al tablero de los Modos le falta la imagen ${imagen}" >&2
        exit 1
    fi
done < <(grep -hoE '(imagen\("|images/)[a-z-]+[a-z](\.(png|webp))?"' "${ROOT}${tablero}"/contents/ui/*.qml | sed -E 's/^(imagen\("|images\/)//; s/"$//; /\./!s/$/.png/' | grep -vE -- '-\.png$' | sort -u
    printf 'foco-%s.png\ncaratula-%s.png\ncuero-%s.webp\n' {normal,eco,ia,juegos,estudio}{,,}
    printf 'barra-luz-%s.png\n' eco ia juegos estudio
    printf 'camino-%s\n' {normal,eco,ia,estudio}.webp juegos.png
    printf '%s.svg\n' camino-3d foco-creacion foco-equilibrio
    echo vista.jpg)
[[ -s "${ROOT}${tablero}/contents/sounds/clac.oga" ]]
[[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-modos.svg" ]]
grep -q '^Exec=/usr/libexec/andromeda-ventana modos' "${ROOT}/usr/share/applications/andromeda-modos.desktop"
grep -q '^Exec=/usr/bin/andromeda-modo siguiente --aviso' "${ROOT}/usr/share/kglobalaccel/org.andromeda.modos.desktop"
grep -q 'addWidget("org.andromeda.modos")' "${ROOT}${lnf}/contents/layouts/org.kde.plasma.desktop-layout.js"
estado="$(systemctl --root="${ROOT:-/}" --global is-enabled andromeda-modo.service 2>/dev/null || true)"
if [[ "${estado}" =~ ^(enabled|enabled-runtime|linked)$ ]]; then
    echo "andromeda-modo.service quedó encendido: siempre se empieza en Normal" >&2
    exit 1
fi
for unidad in uupd rpm-ostreed-automatic bootc-fetch-apply-updates; do
    grep -qx 'ConditionPathExistsGlob=!/run/user/\*/andromeda-modo/activo' "${ROOT}/usr/lib/systemd/system/${unidad}.service.d/20-andromeda-estudio.conf"
done
if [[ -z "${ROOT}" ]]; then
    command -v kscreen-doctor pw-play >/dev/null
    [[ "$(HOME="$(mktemp -d)" XDG_RUNTIME_DIR="$(mktemp -d)" andromeda-modo estado --json | jq -r .modo)" == normal ]]
fi

# La memoria (paso 82): los globos de la barra, Steam callado, y lo que solo le sirve a algunos equipos, a pedido.
globos="${ROOT}/usr/lib64/qt6/qml/org/andromeda/estilo"
[[ -s "${globos}/Globo.qml" ]]
grep -qx 'Globo 1.0 Globo.qml' "${globos}/qmldir"
for programa in steam-callado dos-graficas despierta; do
    [[ -x "${ROOT}/usr/libexec/andromeda-${programa}" ]]
    bash -n "${ROOT}/usr/libexec/andromeda-${programa}"
done
if [[ -f "${ROOT}/etc/skel/.config/autostart/steam.desktop" ]]; then
    grep -qx 'Hidden=true' "${ROOT}/etc/skel/.config/autostart/steam.desktop"
fi
al_conectar=("${ROOT}/usr/lib/udev/rules.d/72-andromeda-al-conectar.rules")
for servicio in input-remapper ds-inhibit; do
    if unit_file_exists system "${servicio}.service" &&
        [[ "$(systemctl --root="${ROOT:-/}" is-enabled "${servicio}.service" 2>/dev/null)" == enabled ]]; then
        echo "::error::${servicio} arranca con todos los equipos: el paso 82 lo dejaba para cuando hiciera falta" >&2
        exit 1
    fi
done
if unit_file_exists system input-remapper.service; then
    al_conectar+=("${ROOT}/usr/lib/udev/rules.d/99-input-remapper.rules")
    if [[ -z "${ROOT}" ]] && command -v xmllint >/dev/null; then
        xmllint --noout --nonet --nowarning /usr/share/dbus-1/system.d/inputremapper.Control.conf
    fi
fi
if unit_file_exists system cardwired.service; then
    grep -qx 'ExecCondition=/usr/libexec/andromeda-dos-graficas' "${ROOT}/usr/lib/systemd/system/cardwired.service.d/10-andromeda.conf"
fi
if [[ -z "${ROOT}" ]]; then
    udevadm verify --no-style --resolve-names=never "${al_conectar[@]}"
fi

# Si la memoria se acaba: primero los modelos, y al final el escritorio, el sonido y quien vigila. Una unidad que cambie
# de nombre se quedaría sin su protección sin que nadie lo notara.
for unidad in plasma-kwin_wayland plasma-plasmashell pipewire pipewire-pulse wireplumber; do
    if ! unit_file_exists user "${unidad}.service"; then
        echo "::error::Ya no existe ${unidad}.service: su protección contra la falta de memoria no le llega a nadie" >&2
        exit 1
    fi
    grep -qx 'OOMScoreAdjust=100' "${ROOT}/usr/lib/systemd/user/${unidad}.service.d/10-andromeda.conf"
done
for modelos in system/ollama user/ollama user/homebrew.ollama; do
    grep -qx 'OOMScoreAdjust=1000' "${ROOT}/usr/lib/systemd/${modelos}.service.d/10-andromeda.conf"
done

# Modo Estudio: su programa, su rack, sus permisos de tiempo real y los programas de audio.
[[ -x "${ROOT}/usr/bin/andromeda-gpu" && -s "${ROOT}/usr/share/plasma/plasmoids/org.andromeda.radeon/contents/ui/main.qml" ]]
if [[ -z "${ROOT}" && "$(uname -m)" == x86_64 ]]; then
    [[ -x /usr/libexec/andromeda-fp32 && -s /usr/share/andromeda/fp32.spv ]]
    /usr/libexec/andromeda-fp32 --autoprueba
fi
[[ -x "${ROOT}/usr/bin/andromeda-preparar" ]]
preparar=/usr/share/plasma/plasmoids/org.andromeda.preparar
[[ -s "${ROOT}${preparar}/contents/ui/main.qml" ]]
jq -e '.KPlugin.Id == "org.andromeda.preparar"' "${ROOT}${preparar}/metadata.json" >/dev/null
[[ -x "${ROOT}/usr/bin/andromeda-estudio" ]]
for archivo in /usr/bin/andromeda-estudio /usr/share/andromeda/python/andromeda/estudio{,_servicio,_prueba,_latencia}.py; do
    python3 -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "${ROOT}${archivo}"
done
rack=/usr/share/plasma/plasmoids/org.andromeda.estudio
[[ "$(jq -r '.KPlugin.Id' "${ROOT}${rack}/metadata.json")" == org.andromeda.estudio ]]
for archivo in main Rack Rueda Pantalla Tecla; do
    [[ -s "${ROOT}${rack}/contents/ui/${archivo}.qml" ]]
done
# Todas las imágenes que nombra el rack están (y las que se arman con un nombre).
while read -r imagen; do
    if [[ ! -s "${ROOT}${rack}/contents/images/${imagen}.png" ]]; then
        echo "::error::Al rack del Modo Estudio le falta la imagen ${imagen}.png" >&2
        exit 1
    fi
done < <(grep -hoE '(imagen\("|images/)[a-z-]+' "${ROOT}${rack}"/contents/ui/*.qml | sed -E 's/^(imagen\("|images\/)//' | sort -u
    printf '%s\n' luz-verde luz-ambar luz-roja luz-apagada joya-encendida palanca-arriba probar-encendido rueda-segundos)
[[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-estudio.svg" ]]
grep -q '^Exec=/usr/libexec/andromeda-ventana estudio' "${ROOT}/usr/share/applications/andromeda-estudio.desktop"
grep -q '^Exec=/usr/bin/andromeda-estudio alternar --aviso' "${ROOT}/usr/share/kglobalaccel/org.andromeda.estudio.desktop"
for plano in "${fondo}" "${lluvia}"; do
    [[ -s "${ROOT}${plano}/contents/ui/Estudio.qml" ]]
    grep -q '<entry name="PausarEnEstudio" type="Bool">' "${ROOT}${plano}/contents/config/main.xml"
done
# El modo lo enciende la persona: su servicio viene apagado.
estado="$(systemctl --root="${ROOT:-/}" --global is-enabled andromeda-estudio.service 2>/dev/null || true)"
if [[ "${estado}" =~ ^(enabled|enabled-runtime|linked)$ ]]; then
    echo "andromeda-estudio.service quedó encendido y debe venir apagado" >&2
    exit 1
fi
# La baja latencia de fábrica: el arranque, los permisos y que las actualizaciones esperen.
python3 -c 'import sys, tomllib; d = tomllib.load(open(sys.argv[1], "rb")); assert d["kargs"] == ["preempt=full", "threadirqs"] and d["match-architectures"] == ["x86_64"]' \
    "${ROOT}/usr/lib/bootc/kargs.d/20-andromeda-estudio.toml"
grep -Eq '^1000:60000\s+-\s+rtprio\s+70$' "${ROOT}/etc/security/limits.d/26-andromeda-estudio.conf"
grep -q 'cpu_dma_latency.*uaccess' "${ROOT}/usr/lib/udev/rules.d/70-andromeda-estudio.rules"
for unidad in uupd rpm-ostreed-automatic bootc-fetch-apply-updates; do
    grep -qx 'ConditionPathExistsGlob=!/run/user/\*/andromeda-estudio/activo' "${ROOT}/usr/lib/systemd/system/${unidad}.service.d/20-andromeda-estudio.conf"
done
if [[ -z "${ROOT}" ]]; then
    for orden in ardour9 guitarix qpwgraph cyclictest pw-top pw-dump pw-metadata pipewire stdbuf kstart tuned-ppd; do
        command -v "${orden}" >/dev/null || [[ -x "/usr/sbin/${orden}" ]]
    done
    # Lo que abren las teclas del rack.
    for programa in ardour9 guitarix org.rncbc.qpwgraph; do
        [[ -s "/usr/share/applications/${programa}.desktop" ]]
    done
    # Guitarix encuentra sus sonidos de fábrica donde los archivos sí tienen fecha (paso 80).
    [[ "$(readlink /usr/share/gx_head/factorysettings)" == /etc/gx_head/factorysettings && -s /etc/gx_head/factorysettings/dirlist.js ]]
    [[ -s /usr/share/user-tmpfiles.d/andromeda-guitarix.conf ]]
    # Los programas de audio encuentran el JACK de PipeWire, no otro.
    jack="$(ldconfig -p | awk '/libjack\.so\.0 \(libc6,(x86-64|AArch64)\)/ && !camino { camino = $NF } END { print camino }')"
    [[ "${jack}" == */pipewire-*/jack/* ]]
    # El núcleo acepta los argumentos de arranque (solo se ponen en x86_64).
    if [[ "$(uname -m)" == x86_64 && -s "${nucleo%/vmlinuz}/config" ]]; then
        grep -qx 'CONFIG_PREEMPT_DYNAMIC=y' "${nucleo%/vmlinuz}/config"
        grep -qx 'CONFIG_IRQ_FORCED_THREADING=y' "${nucleo%/vmlinuz}/config"
    fi
fi

# Ambiente y música: su programa, lo que lo enciende al entrar, el caracol y la cajita con todas sus
# piezas, y cada sonido que nombran las partituras. Vienen apagados.
[[ -x "${ROOT}/usr/bin/andromeda-ambiente" ]]
for archivo in /usr/bin/andromeda-ambiente /usr/share/andromeda/python/andromeda/{ambiente,ambiente_servicio,grafo_vivo}.py; do
    python3 -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "${ROOT}${archivo}"
done
unidades=/usr/lib/systemd/user
[[ -s "${ROOT}${unidades}/andromeda-ambiente.service" && -e "${ROOT}${unidades}/graphical-session.target.wants/andromeda-ambiente.path" ]]
grep -qx 'PathExists=%S/andromeda/ambiente-encendido' "${ROOT}${unidades}/andromeda-ambiente.path"
grep -qx 'RestrictAddressFamilies=AF_UNIX' "${ROOT}${unidades}/andromeda-ambiente.service"
grep -qx 'SystemdService=andromeda-ambiente.service' "${ROOT}/usr/share/dbus-1/services/org.andromedalinux.Ambiente.service"
repisa=/usr/share/plasma/plasmoids/org.andromeda.ambiente
[[ "$(jq -r '.KPlugin.Id' "${ROOT}${repisa}/metadata.json")" == org.andromeda.ambiente ]]
for archivo in main Caracol Cajita Ficha medidas; do
    compgen -G "${ROOT}${repisa}/contents/ui/${archivo}.*" >/dev/null
done
for imagen in caracol.webp resplandor.webp vista.jpg barra-{caracol,cajita}-{si,no}.webp luz/{00..20}.webp cajita/{00..22}.webp; do
    if [[ ! -s "${ROOT}${repisa}/contents/images/${imagen}" ]]; then
        echo "::error::Al ambiente le falta la imagen ${imagen}" >&2
        exit 1
    fi
done
[[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-ambiente.svg" ]]
grep -q 'addWidget("org.andromeda.ambiente")' "${ROOT}${lnf}/contents/layouts/org.kde.plasma.desktop-layout.js"
sonidos="${ROOT}/usr/share/andromeda/ambiente"
for tema in "${ROOT}"/usr/share/andromeda/temas/*.json; do
    tema="$(basename "${tema}" .json)"
    [[ -s "${sonidos}/${tema}.json" ]]
    while read -r sonido; do
        if [[ ! -s "${sonidos}/${sonido}" ]]; then
            echo "::error::Al ambiente de ${tema} le falta ${sonido}" >&2
            exit 1
        fi
    done < <(jq -r '.camas[].archivo, .sucesos[].archivos[][0], .musica.archivos[]' "${sonidos}/${tema}.json")
done
if [[ -z "${ROOT}" ]]; then
    for orden in pw-cat pw-dump; do command -v "${orden}" >/dev/null; done
    [[ "$(HOME="$(mktemp -d)" XDG_CONFIG_HOME='' XDG_STATE_HOME='' andromeda-ambiente --json | jq -c '[.ambiente.encendido, .musica.encendido]')" == '[false,false]' ]]
fi

# Actualizar ahora: el motor, su servicio, el permiso para encenderlo sin contraseña, la ventana
# con todas sus imágenes y lo que se cuenta de cada versión.
for archivo in /usr/bin/andromeda-actualizar /usr/libexec/andromeda-actualizar; do
    [[ -x "${ROOT}${archivo}" ]]
done
for archivo in /usr/bin/andromeda-actualizar /usr/libexec/andromeda-actualizar /usr/share/andromeda/python/andromeda/actualizar.py; do
    python3 -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "${ROOT}${archivo}"
done
[[ -s "${ROOT}/usr/lib/systemd/system/andromeda-actualizar.service" ]]
grep -qx 'd /run/andromeda 0755 root root -' "${ROOT}/usr/lib/tmpfiles.d/andromeda.conf"
# El permiso es de una sola unidad, y solo para quien está frente al equipo.
regla="${ROOT}/usr/share/polkit-1/rules.d/60-andromeda-actualizar.rules"
[[ "$(grep -c 'polkit.Result.YES' "${regla}")" -eq 1 && "$(grep -c 'polkit.addRule' "${regla}")" -eq 1 ]]
grep -q 'action.lookup("unit") == "andromeda-actualizar.service"' "${regla}"
grep -q 'subject.active && subject.local' "${regla}"
jq -e 'length > 0 and all(.[]; (.id | test("^[a-z0-9-]+$")) and (.es | length > 5 and length < 160) and (.en | length > 5 and length < 160)) and ([.[].id] | unique | length) == length' \
    "${ROOT}/usr/share/andromeda/novedades.json" >/dev/null
correo=/usr/share/plasma/plasmoids/org.andromeda.actualizar
[[ "$(jq -r '.KPlugin.Id' "${ROOT}${correo}/metadata.json")" == org.andromeda.actualizar ]]
for archivo in main Correo Botonazo; do
    [[ -s "${ROOT}${correo}/contents/ui/${archivo}.qml" ]]
done
while read -r imagen; do
    if [[ ! -s "${ROOT}${correo}/contents/images/${imagen}.png" && ! -s "${ROOT}${correo}/contents/images/${imagen}.webp" ]]; then
        echo "::error::A «Actualizar ahora» le falta la imagen ${imagen}" >&2
        exit 1
    fi
done < <(grep -hoE '(imagen: "|images/)[a-z-]*[a-z]"?(\.png|\.webp)?' "${ROOT}${correo}"/contents/ui/*.qml | sed -E 's/^(imagen: "|images\/)//; s/"$//; s/\.(png|webp)$//' | grep -vE '^(foco|sello|sudo-.*)$' | sort -u
    printf '%s\n' foco-{rojo,verde,cian,ambar} sello-{nueva,lista,al-dia}-{es,en})
[[ -s "${ROOT}/usr/share/plasma/plasmoids/org.andromeda.despegue/contents/images/sudo-piloto-saluda.png" ]]
[[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-actualizar.svg" ]]
[[ -s "${ROOT}/usr/share/fonts/andromeda/CourierPrime-Bold.ttf" && -s "${ROOT}/usr/share/licenses/andromeda-fonts/CourierPrime-OFL.txt" ]]
grep -q 'addWidget("org.andromeda.actualizar")' "${ROOT}${lnf}/contents/layouts/org.kde.plasma.desktop-layout.js"
# El de Bazzite no sale en el menú: ofrece pasarse a imágenes sin Andromeda.
otro="${ROOT}/usr/share/applications/io.github.rfrench3.bazzite-updater.desktop"
[[ ! -e "${otro}" ]] || grep -qx 'NoDisplay=true' "${otro}"
# Lo enciende la persona o nadie: no viene encendido de fábrica.
[[ "$(systemctl --root="${ROOT:-/}" is-enabled andromeda-actualizar.service 2>/dev/null || true)" == static ]]
if [[ -z "${ROOT}" ]]; then
    systemd-analyze verify /usr/lib/systemd/system/andromeda-actualizar.service 2>&1 | tee /tmp/unidad-actualizar
    if grep -q 'andromeda-actualizar' /tmp/unidad-actualizar; then
        exit 1
    fi
    rm -f /tmp/unidad-actualizar
    [[ "$(andromeda-actualizar estado --json | jq -c '[.espera, .avance]')" == '[null,{}]' ]]
    # bootc cuenta su avance por un canal: de ahí salen el porcentaje y la velocidad.
    bootc upgrade --progress-fd=3 --help 3>/dev/null >/dev/null
fi

# Agujero Negro: el filtro, sus listas (que no tapen nada de lo que el sistema necesita), el
# interruptor con contraseña, y la ventana y el widget con todas sus imágenes. Viene apagado.
for archivo in /usr/bin/andromeda-agujero /usr/libexec/andromeda-agujero /usr/libexec/andromeda-agujero-interruptor; do
    [[ -x "${ROOT}${archivo}" ]]
    python3 -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "${ROOT}${archivo}"
done
for lista in suave normal estricta malware adultos apuestas social; do
    [[ -s "${ROOT}/usr/share/andromeda/agujero/${lista}.bin" ]]
done
[[ -s "${ROOT}/usr/share/licenses/hagezi-dns-blocklists/LICENSE" ]]
ANDROMEDA_AGUJERO_LISTAS="${ROOT}/usr/share/andromeda/agujero" PYTHONPATH="${ROOT}/usr/share/andromeda/python:${CTX:-/ctx}" python3 -B - <<'FIN'
import json
from andromeda import agujero
import listas

ficha = json.loads((agujero.LISTAS / "listas.json").read_text())
print(f"Listas de Agujero Negro: {ficha['version']}, {ficha['cuantas']}")
todo = agujero.Filtro({**agujero.DE_FABRICA, "nivel": "estricta", "categorias": dict.fromkeys(agujero.CATEGORIAS, True)})
tapados = [n for n in listas.NUNCA if todo.decide(n)]
assert not tapados, f"Las listas tapan lo que el sistema necesita: {tapados}"
fabrica = agujero.Filtro(agujero.DE_FABRICA)
assert [fabrica.decide(n) for n in ("www.google-analytics.com", "pagead2.googlesyndication.com", agujero.CANARIO)] == ["anuncios", "anuncios", "canario"]
assert not [n for n in listas.CONOCIDOS if fabrica.decide(n)]
FIN
unidad="${ROOT}/usr/lib/systemd/system/andromeda-agujero.service"
for renglon in PrivateNetwork=yes CapabilityBoundingSet= NoNewPrivileges=yes ProtectHome=yes RestrictAddressFamilies=AF_UNIX; do
    grep -qx "${renglon}" "${unidad}"
done
[[ "$(systemctl --root="${ROOT:-/}" is-enabled andromeda-agujero.service 2>/dev/null || true)" == disabled ]]
grep -q '<allow_active>auth_admin</allow_active>' "${ROOT}/usr/share/polkit-1/actions/org.andromedalinux.agujero.policy"
grep -q '>/usr/libexec/andromeda-agujero-interruptor</annotate>' "${ROOT}/usr/share/polkit-1/actions/org.andromedalinux.agujero.policy"
hoyo=/usr/share/plasma/plasmoids/org.andromeda.agujero
[[ "$(jq -r '.KPlugin.Id' "${ROOT}${hoyo}/metadata.json")" == org.andromeda.agujero ]]
for archivo in main Ventana Widget Hoyo Placa Hueco Chapa Categoria Pesas Semana; do
    [[ -s "${ROOT}${hoyo}/contents/ui/${archivo}.qml" ]]
done
for imagen in cielo.webp gas.webp caidos-{es,en}.webp placa.webp caras.webp hueco.webp chapa.webp luna.png quieto-{dormido,encendido,pausado}.webp \
    tipo-{anuncios,malware,adultos,apuestas,social}.png pesa-{suave,normal,estricta}.png; do
    [[ -s "${ROOT}${hoyo}/contents/images/${imagen}" ]]
done
for sombra in agujero placa; do
    [[ "$(head -c 4 "${ROOT}${hoyo}/contents/shaders/${sombra}.frag.qsb" | wc -c)" -eq 4 ]]
done
[[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-agujero.svg" ]]
if [[ -z "${ROOT}" ]]; then
    # Resolved tiene que saber preguntar antes de buscar (io.systemd.Resolve.Hook).
    grep -q 'io\.systemd\.Resolve\.Hook' /usr/lib/systemd/systemd-resolved
    systemd-analyze verify /usr/lib/systemd/system/andromeda-agujero.service 2>&1 | tee /tmp/unidad-agujero
    if grep -q 'andromeda-agujero' /tmp/unidad-agujero; then
        exit 1
    fi
    rm -f /tmp/unidad-agujero
    [[ "$(andromeda-agujero estado --json | jq -c '[.encendido, .nivel, .navegador]')" == '[false,"normal",false]' ]]
fi

# Los temas de sonido traen todos sus sonidos (y los enlaces apuntan a archivos reales).
for tema in cosmico cristal metal papel lino consola mercury mercuryclaro; do
    [[ -s "${ROOT}/usr/share/sounds/andromeda-${tema}/index.theme" ]]
    sonidos="$(find -L "${ROOT}/usr/share/sounds/andromeda-${tema}/stereo" -name '*.oga' -size +1k | wc -l)"
    ((sonidos >= 20))
done
if [[ -z "${ROOT}" ]] && command -v fc-list >/dev/null; then
    # A un archivo primero: con «| grep -q» fc-list podría morir por la tubería cerrada.
    familias="$(mktemp)"
    fc-list : family >"${familias}"
    grep -qx 'Syncopate' "${familias}"
    grep -q 'Tomorrow' "${familias}"
    grep -qx 'Permanent Marker' "${familias}"
    grep -qx 'Courier Prime' "${familias}"
    grep -qx 'IM FELL English SC' "${familias}"
    grep -qx 'La Belle Aurore' "${familias}"
    grep -qx 'Marcellus SC' "${familias}"
    grep -q 'Alegreya Sans Andromeda' "${familias}"
    rm -f "${familias}"
fi
if command -v kreadconfig6 >/dev/null; then
    [[ "$(kreadconfig6 --file "${ROOT}/etc/xdg/kdeglobals" --group KDE --key LookAndFeelPackage)" == org.andromeda.cosmico.desktop ]]
    for momento in Light Dark; do
        [[ -s "${ROOT}/usr/share/plasma/look-and-feel/$(kreadconfig6 --file "${ROOT}/etc/xdg/kdeglobals" --group KDE --key "Default${momento}LookAndFeel")/metadata.json" ]]
    done
    # Los colores de fábrica son los del esquema del tema, no una copia vieja.
    [[ -n "$(kreadconfig6 --file "${ROOT}/etc/xdg/kdeglobals" --group Colors:Window --key BackgroundNormal)" ]]
    [[ "$(kreadconfig6 --file "${ROOT}/etc/xdg/kdeglobals" --group Colors:Window --key BackgroundNormal)" \
        == "$(kreadconfig6 --file "${ROOT}/usr/share/color-schemes/AndromedaCosmico.colors" --group Colors:Window --key BackgroundNormal)" ]]
    [[ "$(kreadconfig6 --file "${ROOT}/etc/xdg/kdeglobals" --group General --key font)" == Tomorrow,* ]]
fi

# Modo Phantom: sus piezas están, su sintaxis es válida y nada queda encendido.
for script in /usr/bin/andromeda-phantom /usr/bin/andromeda-phantom-browser \
    /usr/libexec/andromeda-phantom-root /usr/libexec/andromeda-phantom-net; do
    [[ -x "${ROOT}${script}" ]]
    bash -n "${ROOT}${script}"
done
[[ -s "${ROOT}/usr/share/andromeda/phantom/phantom.nft" ]]
[[ -s "${ROOT}/usr/share/andromeda/phantom/tor-browser-developers.asc" ]]
[[ -s "${ROOT}/etc/tor/andromeda-phantom.torrc" ]]
grep -q '^d /var/lib/tor ' "${ROOT}/usr/lib/tmpfiles.d/andromeda.conf"
# Con NoNewPrivileges, SELinux no deja a Tor entrar en su dominio y no arranca.
if grep -Eq '^\s*NoNewPrivileges\s*=\s*(yes|true|on|1)' "${ROOT}/usr/lib/systemd/system/andromeda-phantom-tor.service"; then
    echo "andromeda-phantom-tor.service no puede usar NoNewPrivileges (SELinux)" >&2
    exit 1
fi
[[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-phantom.svg" ]]
[[ -s "${ROOT}/usr/share/icons/hicolor/scalable/apps/andromeda-phantom-browser.svg" ]]
for unit in tor.service andromeda-phantom.service andromeda-phantom-tor.service; do
    state="$(systemctl --root="${ROOT:-/}" is-enabled "${unit}" 2>/dev/null || true)"
    if [[ "${state}" =~ ^(enabled|enabled-runtime|linked)$ ]]; then
        echo "${unit} quedó encendido y debe venir apagado" >&2
        exit 1
    fi
done
if [[ -z "${ROOT}" ]]; then
    command -v tor >/dev/null
    command -v nft >/dev/null
    command -v gpg >/dev/null
    # La llave del Navegador Phantom es la del Proyecto Tor (misma huella que usa el guion).
    # (gpg necesita una carpeta propia; durante la compilación no existe la de root)
    huella="$(gpg --homedir "$(mktemp -d)" --batch --show-keys --with-colons \
        /usr/share/andromeda/phantom/tor-browser-developers.asc |
        awk -F: '$1 == "fpr" {print $10; exit}')"
    [[ "${huella}" == "EF6E286DDA85EA2A4BA7DE684E2C6E8793298290" ]]
    grep -q "KEY_FINGERPRINT=\"${huella}\"" /usr/bin/andromeda-phantom-browser
    # Informativo: versión de Tor y si acepta la configuración del Modo Phantom.
    tor --version | head -n 1
    datos_de_prueba="$(mktemp -d)"
    chown toranon:toranon "${datos_de_prueba}" 2>/dev/null || true
    tor --verify-config -f /etc/tor/andromeda-phantom.torrc --DataDirectory "${datos_de_prueba}" || true
    getent passwd toranon || grep -rs toranon /usr/lib/sysusers.d/
fi

# La Mac con chip T2 (paso 81): va en la variante andromeda, y en las otras no queda ni rastro.
if [[ "${IMAGE_NAME:-andromeda}" == andromeda ]]; then
    for programa in bin/andromeda-mac libexec/andromeda-mac-raiz; do
        [[ -x "${ROOT}/usr/${programa}" ]]
        python3 -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "${ROOT}/usr/${programa}"
    done
    [[ -x "${ROOT}/usr/libexec/andromeda-mac-controladores" ]]
    bash -n "${ROOT}/usr/libexec/andromeda-mac-controladores"
    grep -q '<allow_active>auth_admin</allow_active>' "${ROOT}/usr/share/polkit-1/actions/org.andromedalinux.mac.policy"
    [[ -s "${ROOT}/usr/share/licenses/andromeda-mac/LICENSING.md" ]]
    if [[ -z "${ROOT}" ]]; then
        systemd-analyze verify /usr/lib/systemd/system/andromeda-mac{,-temprano,-firmware}.service
        command -v 7z >/dev/null
        for plugin in bankstown lsp-plugins; do
            compgen -G "/usr/lib64/lv2/${plugin}.lv2" >/dev/null
        done
    fi
else
    [[ ! -e "${ROOT}/usr/bin/andromeda-mac" ]]
fi
