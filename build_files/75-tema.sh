#!/usr/bin/env bash
# Paso 75 — tema «Andromeda cósmico» de fábrica para todos los usuarios: letras
# (Syncopate y Tomorrow), colores, fondo animado, sonidos y las pantallas de
# bienvenida, inicio de sesión y bloqueo. Los archivos ya los copió el paso 10; aquí
# se dejan como valores de sistema. Las cuentas que ya existían lo reciben una vez al
# iniciar sesión (/usr/libexec/andromeda-tema-usuario). También, lo que les falta a los
# demás temas (/usr/share/andromeda/temas), que cada quien elige cuando quiera.
set -xeuo pipefail

ROOT="${ROOT:-}"

LNF="org.andromeda.cosmico.desktop"
ESQUEMA="${ROOT}/usr/share/color-schemes/AndromedaCosmico.colors"
# Formato de letra de Qt 6: familia, puntos, píxeles, estilo, peso (400 normal, 600 seminegrita)…
letra() { printf '%s,%s,-1,5,%s,0,0,0,0,0,0,0,0,0,0,1' "$1" "$2" "$3"; }

XDG_CONFIG_HOME="$(mktemp -d)"
export XDG_CONFIG_HOME
kw() { kwriteconfig6 --file "$@"; }

chmod 0755 "${ROOT}/usr/libexec/andromeda-tema-usuario" "${ROOT}/usr/libexec/andromeda-tema" \
    "${ROOT}/usr/libexec/andromeda-aceleracion-grafica" "${ROOT}/usr/libexec/andromeda-metronomo"

# Los valores de sistema van a /etc/xdg y, si existe, al perfil de kde-settings de
# Fedora, que en algunas bases se lee antes que /etc/xdg.
destinos=("${ROOT}/etc/xdg")
perfil="${ROOT}/usr/share/kde-settings/kde-profile/default/xdg"
if [[ -d "${perfil}" ]]; then
    destinos+=("${perfil}")
fi

for dir in "${destinos[@]}"; do
    globales="${dir}/kdeglobals"
    kw "${globales}" --group KDE --key LookAndFeelPackage "${LNF}"
    # Con el cambio automático de Plasma (apagado de fábrica): el claro de día y el oscuro de noche.
    kw "${globales}" --group KDE --key DefaultLightLookAndFeel org.andromeda.metal.desktop
    kw "${globales}" --group KDE --key DefaultDarkLookAndFeel "${LNF}"
    kw "${globales}" --group KDE --key widgetStyle Breeze
    kw "${globales}" --group General --key ColorScheme AndromedaCosmico
    kw "${globales}" --group General --key font "$(letra Tomorrow 10 400)"
    kw "${globales}" --group General --key menuFont "$(letra Tomorrow 10 400)"
    kw "${globales}" --group General --key toolBarFont "$(letra Tomorrow 9 400)"
    kw "${globales}" --group General --key smallestReadableFont "$(letra Tomorrow 8 400)"
    kw "${globales}" --group WM --key activeFont "$(letra Tomorrow 10 600)"
    kw "${globales}" --group Icons --key Theme breeze-dark
    kw "${globales}" --group Sounds --key Theme andromeda-cosmico

    # Los colores del esquema, copiados tal cual: así las apps los ven desde la
    # primera sesión, sin tener que aplicar el esquema a mano.
    grupos=()
    while IFS= read -r linea || [[ -n "${linea}" ]]; do
        linea="${linea%$'\r'}"
        if [[ "${linea}" =~ ^\[(.*)\]$ ]]; then
            # [Colors:Header][Inactive] → grupos anidados «Colors:Header» e «Inactive»
            interior="${BASH_REMATCH[1]}"
            grupos=()
            while [[ "${interior}" == *"]["* ]]; do
                grupos+=("${interior%%][*}")
                interior="${interior#*][}"
            done
            grupos+=("${interior}")
            continue
        fi
        [[ "${linea}" == *=* && ${#grupos[@]} -gt 0 ]] || continue
        case "${grupos[0]}" in
        General | KDE) continue ;; # el nombre y el contraste ya van arriba
        esac
        argumentos=()
        for g in "${grupos[@]}"; do
            argumentos+=(--group "${g}")
        done
        kw "${globales}" "${argumentos[@]}" --key "${linea%%=*}" "${linea#*=}"
    done <"${ESQUEMA}"

    kw "${dir}/plasmarc" --group Theme --key name default
    kw "${dir}/ksplashrc" --group KSplash --key Engine KSplashQML
    kw "${dir}/ksplashrc" --group KSplash --key Theme "${LNF}"
done

# De Kvantum solo se usa el motor. Sus treinta temas llenarían de esquemas de color ajenos la lista
# de Ajustes, y su app de configuración sale sobrando: aquí el estilo lo elige cada tema.
find "${ROOT}/usr/share/Kvantum" "${ROOT}/usr/share/color-schemes" -mindepth 1 -maxdepth 1 -name 'Kv*' \
    -exec rm -rf {} + 2>/dev/null || true
if [[ -f "${ROOT}/usr/share/applications/kvantummanager.desktop" ]]; then
    sed -i -e '/^NoDisplay=/d' -e 's/^\[Desktop Entry\]$/&\nNoDisplay=true/' \
        "${ROOT}/usr/share/applications/kvantummanager.desktop"
fi

# Las carpetas de cada tema son de su material, también en chico. Pero a los íconos de una sola tinta
# («folder-music-symbolic», los de botones y menús) KDE les quita el apellido si el tema no los
# tiene, y saldría una silueta de carpeta: aquí van enlaces a los de Breeze.
for tema in "${ROOT}"/usr/share/icons/Andromeda-*; do
    breeze="$(sed -n 's/^Inherits=\([a-z-]*\).*/\1/p' "${tema}/index.theme")"
    for tam in 16:16 22:22 24:24 32:16 22@2x:22 48:24; do
        for carpeta in "${tema}"/places/64/*.png; do
            nombre="$(basename "${carpeta}" .png)-symbolic.svg"
            # La papelera del dock también se pide así: ahí sí va la del tema.
            [[ "${nombre}" == user-trash* ]] && continue
            if [[ -e "${ROOT}/usr/share/icons/${breeze}/places/${tam#*:}/${nombre}" ]]; then
                ln -sfn "/usr/share/icons/${breeze}/places/${tam#*:}/${nombre}" "${tema}/places/${tam%:*}/${nombre}"
            fi
        done
    done
done

# Caché de letras, para que las apps encuentren las de los temas desde el primer arranque.
if command -v fc-cache >/dev/null; then
    fc-cache -f "${ROOT}/usr/share/fonts/andromeda" || true
fi

rm -rf "${XDG_CONFIG_HOME}"
