#!/usr/bin/bash
# Andromeda Linux — lo que hace por dentro la máquina virtual de pruebas/arranque/probar.py.
#
# Corre como root en cada arranque. Va por fases, apuntadas en /var/lib/andromeda-prueba/fase:
#
#   vieja      lo publicado, recién instalado: carga el escritorio, se actualiza y se reinicia
#   nueva      lo que se quiere publicar: aquí van todas las revisiones
#   regreso    de vuelta a la versión anterior, que tiene que seguir funcionando
#
# (Sin versión anterior de la cual actualizar, empieza y termina en «nueva».)
# Habla con quien la enciende por el puerto serie, un renglón a la vez:
#
#   ANDROMEDA dato CLAVE VALOR      lo que encontró (probar.py decide si está bien)
#   ANDROMEDA foto NOMBRE           pide un retrato de la pantalla
#   ANDROMEDA luz                   pide un clic en la luz del Modo Estudio, en la barra
#   ANDROMEDA tecla NOMBRE          pide un clic en una tecla del rack, que tiene que estar abierto
#   ANDROMEDA clic X Y              pide un clic ahí
#   ANDROMEDA pulsa TECLA…          pide que se aprieten esas teclas, una por una
#   ANDROMEDA publica               pide que el canal tenga una versión más nueva (inventada)
#   ANDROMEDA fase NOMBRE           se reinicia para seguir con la fase NOMBRE
#   ANDROMEDA fin                   terminó
set -uo pipefail

casa=/var/lib/andromeda-prueba
fase="$(cat "${casa}/fase" 2>/dev/null || echo nueva)"

di() { printf 'ANDROMEDA %s\n' "$*"; }
dato() { di "dato $1 $(tr -d '\n' <<<"${2:-}")"; }
foto() {
    di "foto $1"
    sleep "${2:-4}"
}

seguir_en() { # seguir_en FASE: la apunta y reinicia
    echo "$1" >"${casa}/fase"
    sync
    di "fase $1"
    sleep 2
    systemctl reboot
    exit 0
}
terminar() {
    di fin
    sleep 5
    systemctl poweroff
    exit 0
}

# Bazzite se reinicia solo la primera vez, para fijar sus argumentos de arranque.
estado="$(timeout 600 systemctl is-system-running --wait 2>/dev/null)" || true
if [[ ${estado} == stopping || "$(systemctl list-jobs --no-legend 2>/dev/null)" =~ (reboot|poweroff|halt|shutdown)\.target ]]; then
    di "reinicio"
    exit 0
fi
dato "${fase}_estado" "${estado:-desconocido}"
[[ ${fase} == nueva ]] && systemctl --failed --no-legend --plain 2>/dev/null | awk '{print $1}' | while read -r unidad; do
    dato falla "${unidad} $(journalctl -b -q --no-pager -u "${unidad}" -o cat 2>/dev/null | tail -n 2 | tr '\n' ' ')"
done

quien=prueba
uid="$(id -u "${quien}")"
como() {
    runuser -u "${quien}" -- env HOME="/var/home/${quien}" XDG_RUNTIME_DIR="/run/user/${uid}" WAYLAND_DISPLAY=wayland-0 \
        DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/${uid}/bus" XDG_CURRENT_DESKTOP=KDE XDG_SESSION_TYPE=wayland \
        LANG=es_MX.UTF-8 PATH=/usr/bin:/usr/sbin "$@"
}
en_sesion() { como systemd-run --user --quiet --collect --slice=app.slice "$@"; }
modo() { como andromeda-estudio estado --json 2>/dev/null; }
espera() { # espera SEGUNDOS ORDEN…
    local limite=$((SECONDS + $1))
    shift
    until "$@"; do
        ((SECONDS < limite)) || return 1
        sleep 1
    done
}
encendido() { [[ "$(modo | jq -r '.activo and (.esperando | length == 0)' 2>/dev/null)" == true ]]; }
# shellcheck disable=SC2329  # la llama espera
apagado() { [[ "$(modo | jq -r '.activo' 2>/dev/null)" == false ]]; }
cuadro_forzado() { como pw-metadata -n settings 0 clock.force-quantum 2>/dev/null | sed -n "s/.*value:'\([0-9]*\)'.*/\1/p"; }

# Lo que se pide de verdad a Plasma y al sistema, preguntado a cada uno.
puesto() {
    local avisos suspension perfil
    avisos="$(como busctl --user --no-pager get-property org.freedesktop.Notifications /org/freedesktop/Notifications org.freedesktop.Notifications Inhibited 2>/dev/null)"
    suspension="$(como busctl --user --no-pager call org.freedesktop.PowerManagement.Inhibit /org/freedesktop/PowerManagement/Inhibit org.freedesktop.PowerManagement.Inhibit HasInhibit 2>/dev/null)"
    perfil="$(tuned-adm active 2>/dev/null | sed -n 's/^Current active profile: //p')"
    printf 'cuadro=%s avisos=%s suspension=%s perfil=%s marca=%s' "$(cuadro_forzado)" "${avisos#b }" "${suspension#b }" "${perfil}" \
        "$([[ -e /run/user/${uid}/andromeda-estudio/activo ]] && echo si || echo no)"
}

# ── El escritorio ────────────────────────────────────────────────────────────
espera 240 pgrep -u "${quien}" -x plasmashell >/dev/null || {
    dato "${fase}_escritorio" no
    foto "sin-escritorio-${fase}"
    terminar
}
dato "${fase}_escritorio" si

# Qué versión está encendida, cuál espera al reinicio y cuál queda para volver.
versiones() { bootc status --json 2>/dev/null | jq -c '.status | [.booted, .staged, .rollback] | map(.image.imageDigest // "")'; }
bajado() { cat /sys/class/net/e*/statistics/rx_bytes | awk '{ total += $1 } END { print total }'; }

# ── La versión publicada: actualizarla como lo haría cualquiera ──────────────
if [[ ${fase} == vieja ]]; then
    sleep 20
    foto 0-antes
    dato vieja_versiones "$(versiones)"
    antes="$(bajado)"
    desde="${SECONDS}"
    LANG=es_MX.UTF-8 timeout 1500 andromeda actualizar >/run/actualizar.txt 2>&1
    dato actualizar "codigo=$? segundos=$((SECONDS - desde)) bytes=$(($(bajado) - antes))"
    dato actualizar_dice "$(sed 's/\x1b\[[0-9;]*[mK]//g' /run/actualizar.txt | grep -E 'Lista\.|más reciente|no terminó|^No ' | tail -n 1)"
    tail -n 25 /run/actualizar.txt | while read -r renglon; do dato actualizar_registro "${renglon:0:300}"; done
    dato vieja_despues "$(versiones)"
    touch "${casa}/actualizada"
    seguir_en nueva
fi

# ── De vuelta en la versión anterior ─────────────────────────────────────────
if [[ ${fase} == regreso ]]; then
    sleep 20
    dato regreso_versiones "$(versiones)"
    foto 9-regreso
    terminar
fi

sleep 45
pkill -u "${quien}" -i -f 'steam|yafti|plasma-welcome|org.andromeda.despegue' 2>/dev/null
sleep 5

# Si la versión anterior necesitó el puente (ver preparar_equipo en probar.py), aquí se quita: desde
# ahora protege a /boot lo que trae la imagen.
if [[ -L /etc/systemd/system/boot.automount ]]; then
    rm -f /etc/systemd/system/boot.automount
    systemctl daemon-reload
fi
dato automontaje "$(systemctl show -P LoadState boot.automount) $(systemctl show -P FragmentPath boot.automount)"

# Cómo le fue a ostree al guardar esta versión, en el apagado anterior: ahí es donde puede fallar
# una actualización que ya decía «Lista».
dato cierre "$(journalctl -b -1 -q --no-pager -o cat -u ostree-finalize-staged.service 2>/dev/null | grep -vE '^(Starting|Started|Stopping|Stopped|Finished) ' | tail -n 4 | tr '\n' ' ')"
dato montado "$(findmnt -A -n -o SOURCE,FSTYPE,OPTIONS /boot | tr -s ' ' | tr '\n' ' ')"

# ── Lo de la persona sigue ahí ───────────────────────────────────────────────
dato nueva_versiones "$(versiones)"
dato conservado "cuenta=$(id -nG "${quien}" | tr ' ' ,) ajuste=$([[ "$(cat /etc/andromeda-prueba.conf)" == 'esto lo escribió la persona' ]] && echo si || echo no) idioma=$(sed -n 's/^LANG=//p' /etc/locale.conf)"

# ── Baja latencia de fábrica ─────────────────────────────────────────────────
dato arranque "$(cat /proc/cmdline)"
dato preferencia "$(uname -v) · $(cat /sys/kernel/debug/sched/preempt 2>/dev/null)"
dato interrupciones "$(pgrep -c '^irq/')"
dato limites "$(como bash -c 'ulimit -Hr; ulimit -Hl' | tr '\n' ' ')"
dato limites_sesion "$(sed -n 's/^Max realtime priority *\([0-9]*\).*/\1/p' "/proc/$(pgrep -u "${quien}" -x plasmashell | head -n 1)/limits")"
dato despierto "$(como test -w /dev/cpu_dma_latency && echo si || echo no)"
dato revision "$(como andromeda-estudio revisar --json 2>&1)"
dato antes "$(puesto)"
foto 1-escritorio

# ── Un clic en la luz de la barra ────────────────────────────────────────────
di luz
if espera 40 encendido; then dato clic si; else dato clic no; fi
sleep 5
dato encendido "$(modo)"
dato con_modo "$(puesto)"
foto 2-encendido
encendido || como andromeda-estudio on >/dev/null 2>&1

# La prueba de sonido, con los permisos de una cuenta normal (cyclictest incluido).
como andromeda-estudio probar --json --segundos 6 >/run/prueba-de-sonido.json 2>&1 &
sleep 7
foto 3-prueba 2
wait $!
dato sonido "$(jq -c 'del(.puntos)' /run/prueba-de-sonido.json 2>/dev/null || head -c 400 /run/prueba-de-sonido.json)"
# La misma, a 128 muestras: solo para saber; en una máquina virtual puede cortarse.
dato sonido_128 "$(como env ANDROMEDA_VIRTUAL=0 andromeda-estudio probar --json --segundos 6 2>&1 | jq -c '{escalones, retraso_us, titulo, error}' 2>/dev/null)"

# ── Si se muere de golpe, todo vuelve ────────────────────────────────────────
como systemctl --user kill --signal=KILL andromeda-estudio.service
espera 20 apagado
sleep 3
dato tras_golpe "$(puesto)"
como andromeda-estudio on >/dev/null 2>&1
dato otra_vez "$(puesto)"
como andromeda-estudio off >/dev/null 2>&1
sleep 3
dato al_apagar "$(puesto)"

# Al cambiar de perfil, tuned le pregunta a bootc por los argumentos de arranque. Que no tarde, y
# que no deje una versión en espera que nadie pidió.
desde="$(date +%s%3N)"
tuned-adm profile throughput-performance-bazzite >/dev/null 2>&1
dato perfil_ms "$(($(date +%s%3N) - desde))"
tuned-adm profile balanced-bazzite >/dev/null 2>&1
dato perfil_quejas "$(grep -hE ' (ERROR|WARNING) ' /var/log/tuned/tuned.log 2>/dev/null | cut -d' ' -f3- | sort | uniq -c | sort -rn | head -n 4 | tr '\n' ' ')"
dato perfil_versiones "$(versiones)"

# ── Los programas del estudio ────────────────────────────────────────────────
# Con un clic en las teclas del rack, que sigue abierto desde el primer clic.
como andromeda-estudio on >/dev/null 2>&1
sleep 2
di tecla guitarix
espera 60 bash -c "runuser -u ${quien} -- env XDG_RUNTIME_DIR=/run/user/${uid} pw-cli ls Node 2>/dev/null | grep -q gx_head"
sleep 8
dato guitarix "$(como pw-link -l 2>/dev/null | grep -c gx_head)"
# ¿Abrió con un aviso de error? KWin dice qué ventanas hay con ese nombre.
dato guitarix_aviso "$(como busctl --user --no-pager --json=short call org.kde.KWin /WindowsRunner org.kde.krunner1 Match s 'GUITARIX ERROR' 2>&1 | jq -c '[.data[0][]?[1]]' 2>/dev/null)"
foto 4-guitarix

# ── ¿Por qué no suena?, con Guitarix recién abierto ──────────────────────────
# No queda conectado a nada: la herramienta tiene que darle la entrada y luego la salida.
suena() { como andromeda-suena "$@" --json 2>/dev/null; }
resumen='{elegido, corte: .corte.lugar, arreglo: .corte.arreglo[0], arreglado, espera: (.espera != ""), luces: [.estaciones[].luz], niveles: [.estaciones[].nivel], nombres: [.estaciones[].nombre]}'
for vuelta in 1 2 3; do dato "instrumento_${vuelta}" "$(suena instrumento --arreglar | jq -c "${resumen}")"; done
dato guitarix_cables "$(como pw-link -l 2>/dev/null | grep -A3 '^gx_head_\(amp:in_0\|fx:out_\)' | grep -o 'alsa_[a-z]*' | sort | uniq -c | tr -s ' \n' ' ')"
pkill -u "${quien}" -x guitarix
sleep 2
di luz                                   # al abrir Guitarix el rack se guardó
sleep 6
di tecla ardour
sleep 40
dato ardour "$(pgrep -u "${quien}" -f ardour | wc -l)"
foto 5-ardour
pkill -u "${quien}" -f ardour
sleep 3

# ── ¿Por qué no suena?, con un programa tocando ──────────────────────────────
como python3 -c 'import array, math, wave
w = wave.open("/tmp/tono.wav", "wb"); w.setparams((1, 2, 8000, 0, "NONE", ""))
w.writeframes(array.array("h", (int(9000 * math.sin(i * 0.3456)) for i in range(8000 * 240))).tobytes())'
en_sesion pw-play -P '{ application.name=Reproductor media.name="Una prueba" }' /tmp/tono.wav
sleep 3
dato tarjeta "$(como pw-dump | jq -c '[.[] | select(.type | endswith("Device")) | select(.info.params.Route) | {nombre: .info.props["device.description"], perfil: .info.params.Profile[0].name,
    perfiles: [.info.params.EnumProfile[] | {index, name, priority, available, classes}], rutas: [.info.params.Route[] | {direction, description, available, device}]}]')"
dato suena_bien "$(suena | jq -c "${resumen}")"
como wpctl set-mute @DEFAULT_AUDIO_SINK@ 1
en_sesion /usr/libexec/andromeda-ventana suena
sleep 14
dato suena_corte "$(suena | jq -c "${resumen}")"
foto 6a-suena-cortado
dato suena_arreglo "$(suena --arreglar | jq -c "${resumen}")"
sleep 4
dato suena_luego "$(suena | jq -c "${resumen}") · $(como wpctl get-volume @DEFAULT_AUDIO_SINK@)"
foto 6b-suena-encendido
pkill -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/andromeda-suena'
sleep 4
# Al cerrar la ventana, el servicio que escuchaba se apaga solo y no deja a nadie oyendo.
dato suena_cerrado "servicio=$(pgrep -u "${quien}" -fc 'andromeda-suena servir') oidos=$(como pw-dump | jq '[.[] | select(.info.props["node.name"]? // "" | startswith("andromeda-suena"))] | length')"
como andromeda-estudio off >/dev/null 2>&1
sleep 3

# ── Modo Escenario: la letra a toda la pantalla, los visuales y nadie interrumpe ─
escenario() { como andromeda-escenario "$@" --json 2>/dev/null; }
en_escena() { [[ "$(escenario estado | jq -r '.activo and (.esperando | length == 0)' 2>/dev/null)" == "$1" ]]; }
# El silencio de los sonidos de aviso, como lo tiene PipeWire.
callado() { como pw-metadata -n route-settings 0 'restore.stream.Output/Audio.media.role:Notification' 2>/dev/null | sed -n 's/.*"mute": *\([a-z]*\).*/\1/p'; }
fuera() { printf '%s sonidos=%s' "$(puesto | sed -E 's/^cuadro=[0-9]* //; s/ marca=.*//')" "$(callado)"; }
como sh -c 'mkdir -p "$1"; printf "{title: Faro}\n{start_of_verse}\n[Am]Prende la luz del [G]faro otra vez\nque [F]vengo sin mapa, con [C]sal en los pies\n{end_of_verse}\n{start_of_chorus}\n[F]Guíame, [G]guíame\n{end_of_chorus}\n" > "$1/Faro.cho"; printf "33 vueltas\nFaro\n" > "$1/Repertorio.txt"' sh "/var/home/${quien}/Música/Letras"
como andromeda-escenario ajustes '{"nombre":"Andromeda Phantom","escena":"galaxia"}' >/dev/null
dato escenario_antes "$(fuera)"
en_sesion /usr/bin/andromeda escenario on
espera 40 en_escena true
sleep 9
dato escenario_puesto "$(escenario estado | jq -c .puesto)"
dato escenario_con "$(fuera)"
di clic 1200 640                         # con un clic avanza, y la ventana se queda con el teclado
sleep 4
di pulsa down
sleep 4
foto 6c-escenario-atril
di pulsa esc
sleep 1
di pulsa esc
espera 20 en_escena false
dato escenario_salir "$(escenario estado | jq -c .activo)"
sleep 3
dato escenario_luego "$(fuera)"
# Lo mismo, con los visuales en la pantalla; y se cierra de golpe.
pantalla="$(como kscreen-doctor --json 2>/dev/null | jq -r '[.outputs[] | select(.enabled)][0].name')"
como andromeda-escenario ajustes "{\"pantallas\":{\"${pantalla}\":\"telon\"}}" >/dev/null
en_sesion /usr/libexec/andromeda-ventana escenario escena
espera 40 en_escena true
sleep 10
dato escenario_pulso "$(como timeout 4 busctl --user --match="type='signal',interface='org.andromedalinux.Pulso'" monitor 2>/dev/null | grep -c 'Member=Cuadro')"
foto 6d-escenario-telon
pkill -KILL -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/andromeda-escenario'
espera 20 en_escena false
sleep 5
dato escenario_golpe "$(fuera) servicio=$(pgrep -u "${quien}" -fc 'andromeda-escenario (servir|pulso)') oidos=$(como pw-dump | jq '[.[] | select(.info.props["node.name"]? // "" | startswith("andromeda-pulso"))] | length')"
pkill -u "${quien}" -x pw-play

# El rack en su propia ventana.
en_sesion /usr/libexec/andromeda-ventana estudio
sleep 14
foto 6-ventana

# ── Varias ventanas propias a la vez, cada una con su ícono en el dock ───────
# La barra de tareas cuenta lo que ve por un plasmoide de prueba (org.prueba.tareas).
tareas() {
    en_sesion --pipe --wait --setenv=QT_FORCE_STDERR_LOGGING=1 --setenv=XDG_DATA_DIRS="${casa}/share:/usr/local/share:/usr/share" timeout 15 plasmawindowed org.prueba.tareas 2>&1 |
        tee /run/tareas.log | sed -n 's/.*TAREAS //p'
}
en_sesion /usr/libexec/andromeda-ventana ecos
sleep 9
en_sesion /usr/libexec/andromeda-ventana cabinas
sleep 12
dato ventanas "$(tareas)"
dato ventanas_registro "$(tail -n 5 /run/tareas.log | cut -c1-300 | tr '\n' ' ')"
foto 7-ventanas
pkill -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/'

# ── La terminal: Sudo saluda ─────────────────────────────────────────────────
en_sesion konsole
sleep 9
foto 8-terminal
dato saludo "$(como bash -lic true 2>/dev/null | tr '\n' ' ')"
pkill -u "${quien}" -x konsole

# ── Actualizar ahora: el botón grande, con una versión inventada en el canal ─
boton() { como andromeda-actualizar "$@" --json 2>/dev/null; }
# shellcheck disable=SC2329  # las llama espera
fase_va() { jq -r '.fase' /run/andromeda/actualizar.json 2>/dev/null; }
# shellcheck disable=SC2329
va_en() { [[ "$(fase_va)" =~ ^($1)$ ]]; }
# Quien no está frente al equipo (aquí, otra cuenta sin sesión en pantalla) no lo puede encender.
dato boton_ajeno "$(runuser -u nobody -- env LANG=es_MX.UTF-8 andromeda-actualizar ya --json 2>/dev/null | jq -r '.motivo')"
di publica
sleep 4
dato boton_busca "$(boton buscar | jq -c '{hay, lista, version, baja, novedades}')"
en_sesion /usr/libexec/andromeda-ventana actualizar
sleep 14
foto 8a-actualizar-nueva
desde="${SECONDS}"
di pulsa ret                             # el botón grande ya trae el teclado
espera 60 va_en 'bajando|preparando|lista|fallo|al-dia'
foto 8b-actualizar-bajando 1
espera 300 va_en 'preparando|lista|fallo|al-dia'
foto 8c-actualizar-preparando 1
espera 900 va_en 'lista|fallo|al-dia'
dato boton_tardo "$((SECONDS - desde))"
sleep 5
foto 8d-actualizar-lista
dato boton_versiones "$(versiones)"
dato boton_estado "$(boton estado | jq -c '{espera: .espera.version, novedades: .espera.novedades}')"
dato boton_fases "$(journalctl -b -q --no-pager -o cat -u andromeda-actualizar.service | sed -n 's/^fase: \([a-z-]*\).*/\1/p' | jq -R . | jq -sc .)"
journalctl -b -q --no-pager -o cat -u andromeda-actualizar.service | tail -n 12 | while read -r renglon; do dato boton_registro "${renglon:0:300}"; done
pkill -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/andromeda-actualizar'
sleep 2
foto 8e-actualizar-barra 2               # la luz de la barra, con una versión esperando
# Lo que falta son las apps, y aquí no hay internet: no hace falta esperarlas.
systemctl stop andromeda-actualizar.service
rpm-ostree cleanup -p >/dev/null 2>&1
dato boton_limpio "$(versiones)"

# «Arreglar» pone en el arranque lo que falte (aquí, un argumento inventado) y no lo ofrece dos veces.
echo 'kargs = ["andromeda.prueba=1"]' >/run/falta.toml
arreglo="$(ANDROMEDA_KARGS=/run/falta.toml timeout 300 andromeda-estudio arreglar --json 2>&1)"
dato arreglar "${arreglo} · $(rpm-ostree kargs 2>/dev/null | tr ' ' '\n' | grep -c '^andromeda.prueba=1$') · $(ANDROMEDA_KARGS=/run/falta.toml andromeda-estudio revisar --json 2>/dev/null | jq -r '.puntos[0] | .texto + " [" + .arreglo + "]"')"

journalctl -b -q --no-pager _UID="${uid}" -o cat 2>/dev/null | grep -E 'org\.andromeda\.(estudio|suena|escenario|tono|actualizar)|andromeda-(estudio|suena|escenario|afinado|actualizar)|(estudio|escenario)\.json|(suena|pulso|prestado).*\.py' |
    grep -vE '^(Starting|Started|Stopping|Stopped|Deactivated) |SIGKILL|status=9/KILL|Failed with result .signal' | sort | uniq -c | head -n 20 | while read -r renglon; do dato registro "${renglon}"; done
dato avc "$(journalctl -b -q --no-pager -o cat --grep='avc:.*denied' 2>/dev/null | grep -E 'comm="(andromeda|bootc|ostree|skopeo|pipewire|wireplumber|pw-|guitarix|ardour|cyclictest)|cpu_dma_latency' | head -n 3 | tr '\n' ' ')"
# Todo lo que SELinux detuvo en este arranque, junto por programa, para revisarlo a mano.
journalctl -b -q --no-pager -o cat --grep='avc: +denied' 2>/dev/null |
    sed -nE 's/.*denied +\{ ([^}]+) \} for +(pid=[0-9]+ )?(.*) scontext=[^:]*:[^:]*:([^: ]+)[^ ]* tcontext=[^:]*:[^:]*:([^: ]+)[^ ]* tclass=([a-z0-9_]+)( permissive=([01]))?.*/{ \1 } \4 → \5 : \6 \8 | \3/p' |
    sed -E 's/ (ino|dev)=[^ ]+//g; s/(audit\([^)]*\)|pid=[0-9]+)//g' | sort | uniq -c | sort -rn | head -n 40 | while read -r renglon; do dato selinux "${renglon:0:330}"; done

# ── Y se puede volver atrás ──────────────────────────────────────────────────
if [[ -e ${casa}/actualizada ]]; then
    rpm-ostree cleanup -p >/dev/null 2>&1     # lo que dejó pendiente «arreglar»
    dato volver "$(bootc rollback 2>&1 | tail -n 1)"
    seguir_en regreso
fi
terminar
