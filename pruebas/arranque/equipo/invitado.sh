#!/usr/bin/bash
# Andromeda Linux — lo que hace por dentro la máquina virtual de pruebas/arranque/probar.py.
#
# Corre como root en cada arranque. Va por fases, apuntadas en /var/lib/andromeda-prueba/fase:
#
#   vieja      lo publicado, recién instalado: carga el escritorio, se actualiza y se reinicia
#   nueva      lo que se quiere publicar: aquí van todas las revisiones
#   mac        la misma, creyendo que está en una Mac con chip T2: con sus controladores
#   regreso    de vuelta a la versión anterior, que tiene que seguir funcionando
#
# (Sin versión anterior de la cual actualizar, empieza y termina en «nueva».)
# Habla con quien la enciende por el puerto serie, un renglón a la vez:
#
#   ANDROMEDA dato CLAVE VALOR      lo que encontró (probar.py decide si está bien)
#   ANDROMEDA foto NOMBRE           pide un retrato de la pantalla
#   ANDROMEDA perilla               pide un clic en la perilla de los Modos, en la barra
#   ANDROMEDA modo NOMBRE           pide un clic en el nombre de un modo, en su tablero, que tiene que estar abierto
#   ANDROMEDA tecla NOMBRE          pide un clic en una tecla del rack, que tiene que estar abierto
#   ANDROMEDA caracol               pide un clic en el caracol del ambiente, en la barra
#   ANDROMEDA clic X Y              pide un clic ahí
#   ANDROMEDA pulsa TECLA…          pide que se aprieten esas teclas, una por una
#   ANDROMEDA memoria mete|saca     pide que se conecte o se quite una memoria USB
#   ANDROMEDA publica               pide que el canal tenga una versión más nueva (inventada)
#   ANDROMEDA intrusa               pide que el canal tenga una versión que nadie firmó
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
# En qué escritorio del Cubo está, y con qué tema.
actividades() { como busctl --user --no-pager call org.kde.ActivityManager /ActivityManager/Activities org.kde.ActivityManager.Activities "$@" 2>/dev/null; }
propia() {
    local cual
    cual="$(actividades CurrentActivity | cut -d'"' -f2)"
    echo "cara=$(como andromeda-cubo --json 2>/dev/null | jq -r '.cara')" \
        "en=$(jq -r --arg a "${cual}" '[.[] | select(.actividad == $a) | .nombre] | join(",")' "/var/home/${quien}/.config/andromeda/caras.json" 2>/dev/null)" \
        "tema=$(como env PYTHONPATH=/usr/share/andromeda/python python3 -B -c 'from andromeda import temas; print(temas.puesto())' 2>/dev/null)" \
        "actividades=$(actividades ListActivities | cut -d' ' -f2)"
}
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

# Aquí pasan ratos largos sin que nadie toque el ratón: que la pantalla no se bloquee ni se apague a
# media prueba. Se guarda para el arranque que sigue, y además se le avisa a la sesión de ahora.
como kwriteconfig6 --file kscreenlockerrc --group Daemon --key Autolock false
for corriente in AC Battery LowBattery; do
    como kwriteconfig6 --file powerdevilrc --group "${corriente}" --group Display --key TurnOffDisplayWhenIdle false
    como kwriteconfig6 --file powerdevilrc --group "${corriente}" --group Display --key DimDisplayWhenIdle false
done
como busctl --user call org.freedesktop.ScreenSaver /ScreenSaver org.kde.screensaver configure >/dev/null 2>&1
como busctl --user call org.kde.Solid.PowerManagement /org/kde/Solid/PowerManagement org.kde.Solid.PowerManagement refreshStatus >/dev/null 2>&1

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

# De vuelta a la versión anterior, si la hay; si no, hasta aquí.
atras() {
    if [[ -e ${casa}/actualizada ]]; then
        rpm-ostree cleanup -p >/dev/null 2>&1     # lo que dejó pendiente «arreglar», si no lo quitó ya la prueba de la Mac
        dato volver "$(bootc rollback 2>&1 | tail -n 1)"
        seguir_en regreso
    fi
    terminar
}

# ── Como si fuera una Mac con chip T2 ────────────────────────────────────────
# Aquí no hay T2, así que nadie estrena los controladores; pero tienen que abrir todos en este
# núcleo, los del teclado desde el initramfs, y no estorbarle a nada.
AJUSTE_MAC=/etc/pipewire/pipewire.conf.d/51-t2-dsp.conf
if [[ ${fase} == mac ]]; then
    sleep 15
    dato repisa_reinicio "$(propia) recuerda=$(jq -c '[.[].app]' "/var/home/${quien}/.local/share/andromeda/cubo/mia-1.json" 2>&1)"
    dato repisa_reinicio_dice "$(como journalctl --user -b --no-pager -o cat -u andromeda-cubo-pendiente.service 2>/dev/null | tail -n 3 | tr '\n' ' ' | head -c 300)"
    como andromeda-cubo quitar 2 --si >/dev/null 2>&1
    nuestros="$(awk '{ print $2 }' "/usr/lib/modules/$(uname -r)/andromeda-mac/orden" | tr - _ | sort)"
    puestos="$(cut -d' ' -f1 /proc/modules | sort)"
    dato mac_modulos "faltan=[$(comm -23 <(echo "${nuestros}") <(echo "${puestos}") | paste -sd' ')] temprano=$(journalctl -b -q --no-pager -o cat -u andromeda-mac-temprano.service | grep -cE '^(t2|apple)') $(systemctl show -P ActiveState andromeda-mac.service)"
    dato mac_quejas "$(journalctl -b -k -q --no-pager -o cat --grep='Unknown symbol|disagrees about version|BUG:|Oops' 2>/dev/null | head -n 4 | tr '\n' ' ')"
    dato mac_negados "$(journalctl -b -q --no-pager -o cat --grep='avc:.*denied' 2>/dev/null | grep -E 'module_load|andromeda-mac|firmware_class|51-t2' | head -n 2 | tr '\n' ' ')"
    # El sonido de una MacBook Pro de 16 pulgadas: PipeWire tiene que encontrar sus plugins y armarlo.
    dato mac_sonido "$(como pw-dump 2>/dev/null | jq -r '[.[].info.props // {} | select((."node.name" // "") | test("t2-161")) | ."node.name"] | unique | join(" ")')"
    # Un firmware inventado, como el que deja el guion de macOS en la partición EFI. Aquí no está
    # montada: hay que saber encontrarla.
    efi="$(lsblk -rno PATH,PARTTYPE | awk '$2 == "c12a7328-f81f-11d2-ba4b-00a0c93ec93b" { print $1; exit }')"
    mkdir -p /run/fw/wifi/C-4364__s-B3 /run/efi
    printf radio >/run/fw/wifi/C-4364__s-B3/bali.trx
    printf 'a=1\n' >/run/fw/wifi/C-4364__s-B3/P-bali_M-HRPN_V-u__m-7.7.txt
    mount "${efi}" /run/efi && tar -czf /run/efi/andromeda-firmware.tar.gz -C /run/fw wifi
    umount /run/efi
    systemctl start andromeda-mac-firmware.service
    dato mac_firmware_dice "${efi} $(journalctl -b -q --no-pager -o cat -u andromeda-mac-firmware.service | tail -n 3 | tr '\n' ' ')"
    dato mac_firmware "$(find /etc/andromeda/mac/firmware/brcm -type f -printf '%f ' | tr ' ' '\n' | sort | paste -sd' ') $(cat /sys/module/firmware_class/parameters/path)"
    dato mac_dice "$(como andromeda-mac 2>&1 | sed 's/\x1b\[[0-9;]*m//g' | tr -s ' \n' ' ')"
    dato mac_argumentos "$(/usr/libexec/andromeda-mac-raiz argumentos | wc -l)"
    mount "${efi}" /run/efi && rm -f /run/efi/andromeda-firmware.tar.gz
    umount /run/efi
    rm -f "${AJUSTE_MAC}"
    atras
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

# ── Cuánto tardó en llegar a la pantalla de entrada ──────────────────────────
# Y si alguien volvió a hacerla esperar (paso 83): si despertó el que reparte usuarios de prestado, si se repitió
# la mudanza del Wi-Fi, y a quién espera la configuración del equipo.
dato entrada "$(systemd-analyze time 2>/dev/null | sed -n '1s/^Startup finished in //p') cuentas=$(systemctl show -P InactiveExitTimestampMonotonic systemd-nsresourced.service) mudanza=$(systemctl show -P ConditionResult bazzite-iwd-migration.service) espera=$(systemctl show -P After bazzite-hardware-setup.service | grep -c 'tuned\.service')"

# ── Cuánta memoria gasta sin hacer nada ──────────────────────────────────────
# Lo ocupado, cuando el inicio de sesión ya se acomodó: tres lecturas seguidas parecidas y el procesador
# tranquilo. Y quién gasta más, para saber a quién preguntarle si un día sube.
ocupada() { awk '/^MemTotal/ { t = $2 } /^MemAvailable/ { print int((t - $2) / 1024) }' /proc/meminfo; }
quien_gasta() {
    local p
    for p in /proc/[0-9]*; do
        printf '%s %s\n' "$(awk '/^Pss:/ { print $2 }' "${p}/smaps_rollup" 2>/dev/null)" "$(tr ' ' _ 2>/dev/null <"${p}/comm")"
    done | awk 'NF == 2 { s[$2] += $1 } END { for (c in s) printf "%d %s\n", s[c] / 1024, c }' | sort -rn | head -n 12 | paste -sd, | sed 's/,/, /g'
}
parecidas=0
anterior=0
for _ in $(seq 18); do
    sleep 10
    ahora="$(ocupada)"
    if ((ahora - anterior < 8 && anterior - ahora < 8)) && awk '{ exit !($1 < 0.7) }' /proc/loadavg; then
        ((++parecidas >= 3)) && break
    else
        parecidas=0
    fi
    anterior="${ahora}"
done
dato reposo "${ahora} MB, a los $(cut -d. -f1 /proc/uptime) s de encendido: $(quien_gasta)"
# Steam no se abre solo, tampoco en una cuenta que venía de antes.
dato steam "corre=$(pgrep -u "${quien}" -c -f 'ubuntu12_32/steam|bazzite-steam') $(grep -m 2 -E '^(Hidden|X-Andromeda-Callado)=' "/var/home/${quien}/.config/autostart/steam.desktop" | paste -sd' ')"
# Lo que solo le sirve a algunos equipos no está corriendo, y despierta cuando alguien lo usa.
corren() { systemctl is-active input-remapper.service cardwired.service ds-inhibit.service | paste -sd,; }
dato a_pedido_antes "$(corren)"
dato a_pedido_steam "$(como cardwire list --json 2>&1 | tail -c 90) · $(corren)"                 # lo que pregunta Steam al abrirse
dato a_pedido_teclas "$(como timeout 20 input-remapper-control --command hello 2>&1 | grep -c 'Daemon answered') $(corren) $(test -d /run/input-remapper && echo carpeta)"
dato a_pedido_graficas "$(como systemd-run --user --quiet --collect --wait --pipe /usr/libexec/andromeda-despierta cardwired.service cardwire list --json 2>/dev/null | jq length 2>/dev/null) $(corren)"
systemctl stop input-remapper.service cardwired.service
python3 -B "${casa}/mando.py" 12 >/run/mando 2>&1 &
sleep 8
dato mando_con "$(corren) · $(paste -sd' ' /run/mando)"
wait $!
sleep 3
dato mando_luego "$(corren)"

# ── La perilla de la barra: abre el tablero, y ahí se gira a Estudio ─────────
di perilla
sleep 9
di modo estudio
if espera 40 encendido; then dato clic si; else dato clic no; fi
sleep 5
dato encendido "$(modo)"
dato con_modo "$(puesto)"
foto 2-encendido
encendido || como andromeda-estudio on >/dev/null 2>&1
# Su rack, en su ventana: se queda abierto para lo que sigue.
en_sesion /usr/libexec/andromeda-ventana estudio
sleep 12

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

# ── Los Modos ────────────────────────────────────────────────────────────────
# Cada uno dice qué puso, y aparte se le pregunta al sistema. Al final todo tiene que estar como antes.
servicios=(app-org.kde.kdeconnect.daemon@autostart.service kunifiedpush-distributor.service kde-baloo.service andromeda-ambiente.path)
en_modo() { # en_modo CLAVE
    local activos vivos libre programa
    activos="$(como systemctl --user is-active "${servicios[@]}" 2>/dev/null | paste -sd,)"
    vivos="$(for programa in kdeconnectd kunifiedpush-distributor baloo_file; do pgrep -u "${quien}" -c -f "(^|/)${programa}( |$)"; done | paste -sd,)"
    libre="$(awk '/^MemAvailable/ { print int($2 / 1024) }' /proc/meminfo)"
    dato "modo_$1" "$(puesto) modo=$(como andromeda-modo estado --json 2>/dev/null | jq -r .modo) servicios=${activos} vivos=${vivos} libre=${libre}"
}
gira() { # gira MODO [SEGUNDOS]
    local desde
    desde="$(date +%s%3N)"
    dato "gira_$1" "$(como andromeda-modo "$1" --json 2>&1 | jq -c '{modo, error, texto, detalle, luces: ([.luces[] | select(.como != "no") | {(.clave): .como}] | add)}' 2>/dev/null) ms=$(($(date +%s%3N) - desde))"
    sleep "${2:-4}"
}
dato modos_servicios "$(como systemctl --user show -P LoadState "${servicios[@]}" 2>&1 | paste -sd' ')"
en_modo antes
gira eco
en_modo eco
gira ia 15                               # con tiempo para que algo quisiera revivir lo que se pausó
en_modo ia
# El fusible: el escritorio y el sonido, al final de la lista de lo que el núcleo cerraría si se acaba la memoria.
dato puntajes "$(for programa in kwin_wayland plasmashell pipewire pipewire-pulse wireplumber andromeda-modo; do
    echo "${programa}=$(cat "/proc/$(pgrep -u "${quien}" -o -f "(^|/)${programa}( |$)")/oom_score_adj" 2>/dev/null)"
done | paste -sd' ')"
# Y la memoria de la gráfica: aquí no hay una integrada de AMD, así que ni la ofrece ni la toca.
dato grafica "$(como andromeda-modo memoria grafica 21 --json 2>&1 | jq -c '{aplica, error}' 2>/dev/null) $(grep -c ttm.pages_limit /proc/cmdline)"
dato ia_cuentas "$(como andromeda-modo memoria estado --json --apps 2>&1 | jq -c '{memoria, reserva, tope, equivale, grafica, apps: [.apps[]?.nombre]}' 2>/dev/null)"
en_sesion /usr/libexec/andromeda-ventana modos
sleep 14
foto 2b-modo-ia
pkill -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/andromeda-modos'
como systemctl --user kill --signal=KILL andromeda-modo.service
sleep 6
en_modo golpe
gira juegos 9                            # Plasma espera cinco segundos antes de hacerle caso a quien pide no dormir
en_modo juegos
gira normal
en_modo normal
dato modos_quejas "$(como journalctl --user -b -q --no-pager -o cat -u andromeda-modo.service 2>/dev/null | grep -iE 'traceback|error|fail' | grep -v "result 'signal'" | sort | uniq -c | sort -rn | head -n 4 | tr '\n' ' ')"

# ── Los programas del estudio ────────────────────────────────────────────────
# Con un clic en las teclas del rack, que sigue abierto.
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
en_sesion /usr/libexec/andromeda-ventana estudio      # al frente otra vez
sleep 6
di tecla ardour
sleep 40
dato ardour "$(pgrep -u "${quien}" -f ardour | wc -l)"
foto 5-ardour
pkill -u "${quien}" -f ardour
pkill -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/andromeda-estudio'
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
# shellcheck disable=SC2329  # la llama espera
en_escena() { [[ "$(escenario estado | jq -r '.activo and (.esperando | length == 0)' 2>/dev/null)" == "$1" ]]; }
# El silencio de los sonidos de aviso, como lo tiene PipeWire. Con la máquina ocupada, a veces
# pw-metadata se despide antes de que le contesten: se le pregunta otra vez.
callado() {
    local dice="" intento
    for intento in 1 2 3 4 5 6; do
        dice="$(como pw-metadata -n route-settings 0 'restore.stream.Output/Audio.media.role:Notification' 2>/dev/null | sed -n 's/.*"mute": *\([a-z]*\).*/\1/p')"
        [[ -n "${dice}" ]] && break
        sleep "${intento}"
    done
    printf '%s' "${dice}"
}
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
# (Desde la sesión: la pantalla de KWin puede llamarse wayland-1, y «como» siempre busca wayland-0.)
pantalla="$(en_sesion --pipe --wait kscreen-doctor --json 2>/dev/null | jq -r '[.outputs[] | select(.enabled)][0].name')"
dato escenario_pantalla "${pantalla}"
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

# ── Los temas: a Lino y cuero, y de regreso sin dejar rastro ─────────────────
# Con las carpetas de ajustes de la sesión: lo que pone un tema global vive en ~/.config/kdedefaults.
carpetas="$(como systemctl --user show-environment | sed -n 's/^XDG_CONFIG_DIRS=//p')"
ajuste() { como env XDG_CONFIG_DIRS="${carpetas:-/var/home/${quien}/.config/kdedefaults:/etc/xdg}" kreadconfig6 --file "$1" --group "$2" --key "$3"; }
paneles() { como busctl --user --no-pager --json=short call org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell evaluateScript s 'panels().forEach(p => print(p.location + "=" + p.height + " "))' | jq -r '.data[0]' | tr -d '\n'; }
fondo() { como busctl --user --no-pager --json=short call org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell wallpaper u 0 | jq -r '.data[0] | [.wallpaperPlugin.data, .Escena.data // empty] | join(":")'; }
vestido() { printf '%s|' "$(ajuste kdeglobals General font | cut -d, -f1)" "$(ajuste kdeglobals General ColorScheme)" "$(ajuste kdeglobals Icons Theme)" "$(ajuste kdeglobals KDE widgetStyle | sed 's/-dark//')" "$(ajuste kdeglobals Sounds Theme)" \
    "$(ajuste plasmarc Theme name)" "$(ajuste kwinrc org.kde.kdecoration2 theme)" "$(ajuste konsolerc 'Desktop Entry' DefaultProfile)" "$(fondo)" "$(paneles)"; }
# Los demás fondos vivos de un tema, uno por uno: que se pongan y que Plasma no se queje de ninguno.
sus_fondos() {
    local escena
    for escena in $(como env PYTHONPATH=/usr/share/andromeda/python python3 -B -c 'import sys; from andromeda import fondos; print(*[f["id"] for f in fondos.del_tema(sys.argv[1])[1:]])' "$1"); do
        como systemd-run --user --quiet --collect --wait --pipe --slice=app.slice --setenv=LANG=es_MX.UTF-8 andromeda tema fondo "${escena}" >/run/fondo.txt 2>&1
        sleep 3
        dato fondo_puesto "${escena}=$(fondo)"
        foto "8k-fondo-${escena}"
    done
}
en_sesion dolphin "/var/home/${quien}"
sleep 8
dato tema_antes "$(vestido)"
desde="$(date +%s%3N)"
# Desde adentro de la sesión, como quien lo escribe en su terminal.
como systemd-run --user --quiet --collect --wait --pipe --slice=app.slice --setenv=LANG=es_MX.UTF-8 andromeda tema lino >/run/tema.txt 2>&1
dato tema_lino "$(($(date +%s%3N) - desde)) ms: $(sed 's/\x1b\[[0-9;]*m//g' /run/tema.txt | head -c 500)"
sleep 8
dato tema_con "$(vestido)"
# La tela de sus carpetas la pone un complemento: que Archivos lo haya abierto.
dato tema_forro "$(find /usr/lib64/qt6/plugins/kf6/overlayicon -name andromeda_forro.so | wc -l) $(grep -c andromeda_forro "/proc/$(pgrep -u "${quien}" -x dolphin | head -n 1)/maps")"
foto 8i-tema-lino
sus_fondos lino
for otro in $(jq -r .id /usr/share/andromeda/temas/*.json | grep -vxE 'cosmico|lino'); do
    como systemd-run --user --quiet --collect --wait --pipe --slice=app.slice --setenv=LANG=es_MX.UTF-8 andromeda tema "${otro}" >/run/tema.txt 2>&1
    sleep 8
    dato tema_otro "${otro}|$(vestido)"
    foto "8i-tema-${otro}"
    sus_fondos "${otro}"
done
# Como lo hace Ajustes: Plasma cambia lo suyo, y lo demás se da cuenta solo.
como systemd-run --user --quiet --collect --wait --slice=app.slice plasma-apply-lookandfeel --apply org.andromeda.cosmico.desktop >/dev/null 2>&1
espera 30 bash -c "grep -q cosmico /var/home/${quien}/.local/state/andromeda/tema-puesto.json"
sleep 8
dato tema_luego "$(vestido)"
# shellcheck disable=SC2016  # «[$d]» va así: es la marca de KConfig
dato tema_marcas "$(grep -c '\[\$d\]' "/var/home/${quien}/.config/kdeglobals" "/var/home/${quien}/.config/kwinrc" | tr '\n' ' ')"
foto 8j-tema-cosmico
sus_fondos cosmico
# Uno de los que son de pura luz, moviéndose de verdad: aquí no hay tarjeta gráfica y lo dibuja el procesador.
como andromeda tema fondo lluvia >/dev/null 2>&1
como andromeda tema animacion on >/dev/null 2>&1
sleep 12
foto 8l-lluvia-viva-1
sleep 2
foto 8l-lluvia-viva-2
como andromeda tema animacion auto >/dev/null 2>&1
como andromeda tema fondo galaxia >/dev/null 2>&1
dato fondos_quejas "$(journalctl -b --no-pager -o cat _UID="${uid}" 2>/dev/null | grep -E 'org\.andromeda\.vivos.*(Error|error|not defined|Cannot|Unable|failed)' | sort -u | head -c 700 | tr '\n' ' ')"
pkill -u "${quien}" -x dolphin

# ── Ambiente y música: tocan, se callan con otro programa y no dejan nada corriendo ──
amb() { como andromeda-ambiente "$@" --json 2>/dev/null; }
# shellcheck disable=SC2329  # las llama espera
tocando() { [[ "$(como pw-dump | jq -r '[.[] | select(.info.props["node.name"]? == "andromeda-ambiente") | .info.state] | first // "no"' 2>/dev/null)" == running ]]; }
# shellcheck disable=SC2329
callado_por() { [[ "$(amb | jq -r '.callado.quien // "nadie"')" == "$1" ]]; }
# shellcheck disable=SC2329
sin_ambiente() { ! pgrep -u "${quien}" -f 'andromeda-ambiente servir' >/dev/null; }
# shellcheck disable=SC2329
con_ambiente() { ! sin_ambiente; }
dato ambiente_antes "$(amb | jq -c '[.ambiente.encendido, .musica.encendido]') servicio=$(pgrep -u "${quien}" -fc 'andromeda-ambiente servir')"
di caracol
sleep 5
foto 8m-ambiente
di caracol
amb ambiente on >/dev/null
amb musica on >/dev/null
dato ambiente_toca "$(espera 25 tocando && echo si || echo no) $(amb | jq -c '[.callado, .error, .ambiente.nombre, .musica.nombre]')"
sleep 3
gasta() { awk '{print $14 + $15}' "/proc/$(pgrep -u "${quien}" -f 'andromeda-ambiente servir' | head -n 1)/stat"; }
desde="$(gasta)"
sleep 10
dato ambiente_gasto "$(($(gasta) - desde))"
como python3 -c 'import array, math, wave
w = wave.open("/tmp/corto.wav", "wb"); w.setparams((1, 2, 8000, 0, "NONE", ""))
w.writeframes(array.array("h", (int(9000 * math.sin(i * 0.3456)) for i in range(8000 * 9))).tobytes())'
en_sesion pw-play -P '{ application.name=Reproductor }' /tmp/corto.wav
dato ambiente_calla "$(espera 8 callado_por Reproductor && echo si || echo no)"
dato ambiente_vuelve "$(espera 40 callado_por nadie && echo si || echo no) $(espera 15 tocando && echo si || echo no)"
# Si se cae, regresa solo; y al apagar los dos, se va.
pkill -9 -u "${quien}" -f 'andromeda-ambiente servir'
sleep 1
dato ambiente_golpe "$(espera 25 con_ambiente && espera 15 tocando && echo si || echo no)"
amb ambiente off >/dev/null
amb musica off >/dev/null
dato ambiente_luego "$(espera 80 sin_ambiente && echo si || echo no) marca=$(como bash -c 'ls ~/.local/state/andromeda/ambiente-encendido 2>/dev/null | wc -l')"

# ── Agujero Negro: el filtro de nombres, con SELinux puesto ──────────────────
# Aquí no hay internet: un nombre que se deja pasar no llega a ningún lado, y uno tragado «no existe».
agujero() { como andromeda-agujero "$@" --json 2>/dev/null; }
nombre() { if [[ "$(LC_ALL=C timeout 15 resolvectl query "$1" 2>&1)" == *'not found' ]]; then echo tragado; else echo pasa; fi; }
nombres() { printf '%s %s %s' "$(nombre www.google-analytics.com)" "$(nombre pagead2.googlesyndication.com)" "$(nombre ejemplo.com)"; }
dato agujero_apagado "$(nombres) $(agujero estado | jq -c .encendido)"
andromeda-agujero on --json >/run/agujero.txt 2>&1      # quien lo enciende desde la ventana da su contraseña
sleep 2
dato agujero_encendido "$(nombres) $(agujero estado | jq -c '[.encendido, .nivel, (.tragadas >= 2), (.listas.cuantas > 300000)]')"
dato agujero_servicio "$(systemctl is-active andromeda-agujero.service) $(ps -o label= -p "$(systemctl show -P MainPID andromeda-agujero.service)") $(cat /run/agujero.txt | head -c 500)"
# Por el camino de los programas de siempre: la biblioteca del sistema, y el DNS en 127.0.0.53.
dato agujero_programas "$(como python3 - <<'FIN'
import socket, struct
def biblioteca(n):
    try:
        socket.getaddrinfo(n, 443)
        return "pasa"
    except socket.gaierror as e:
        return "tragado" if e.errno == socket.EAI_NONAME else "pasa"
def directo(n):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(12)
        s.sendto(struct.pack(">6H", 7, 0x100, 1, 0, 0, 0) + b"".join(bytes([len(p)]) + p.encode() for p in n.split(".")) + b"\0\0\1\0\1", ("127.0.0.53", 53))
        try:
            return "tragado" if s.recv(4096)[3] & 15 == 3 else "pasa"
        except TimeoutError:
            return "pasa"
print(biblioteca("www.google-analytics.com"), directo("www.google-analytics.com"), directo("ejemplo.com"))
FIN
)"
dato agujero_ajeno "$(runuser -u nobody -- env LANG=es_MX.UTF-8 andromeda-agujero pausa --json 2>/dev/null | jq -r .error) $(runuser -u nobody -- env LANG=es_MX.UTF-8 timeout 5 andromeda-agujero mirar --json 2>/dev/null | jq -r .error)"
dato agujero_pausa "$(agujero pausa 5 | jq -c '.pausa_hasta > 0') $(nombre www.google-analytics.com) $(agujero seguir | jq -c .pausa_hasta) $(nombre www.google-analytics.com)"
dato agujero_permite "$(agujero permitir https://www.google-analytics.com/algo | jq -c .permitidos) $(nombre www.google-analytics.com) $(agujero quitar www.google-analytics.com | jq -c .permitidos)"
en_sesion /usr/libexec/andromeda-ventana agujero
sleep 14
foto 8f-agujero
pkill -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/andromeda-agujero'
sleep 2
en_sesion /usr/libexec/andromeda-ventana agujero pasa
sleep 12
agujero permitir bandcamp.com >/dev/null
for anuncio in stats.g.doubleclick.net static.hotjar.com cdn.taboola.com bat.bing.com www.google-analytics.com pagead2.googlesyndication.com www.google-analytics.com; do nombre "${anuncio}" >/dev/null; done
sleep 5
foto 8g-agujero-pasa
dato agujero_senal "$(find /run/andromeda -name 'agujero.*' -printf '%f ') $(agujero estado | jq -c '[.tragadas, .preguntas]')"
pkill -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/andromeda-agujero'
sleep 2
dato agujero_oidos "$(pgrep -u "${quien}" -fc 'andromeda-agujero mirar')"
# Si se muere de golpe, internet sigue; y vuelve solo.
systemctl kill --signal=KILL andromeda-agujero.service
dato agujero_golpe "$(nombre ejemplo.com) $(espera 20 systemctl is-active --quiet andromeda-agujero.service && sleep 2; nombre www.google-analytics.com)"
andromeda-agujero off --json >/dev/null 2>&1
dato agujero_luego "$(nombres) $(systemctl is-enabled andromeda-agujero.service) $(find /run/andromeda /run/systemd/resolve.hook -name '*gujero*' | wc -l)"

# ── Ecos, cada hora: una toma borrada vuelve en un segundo ───────────────────
toma="/var/home/${quien}/Música/Toma/voz.flac"
como sh -c 'mkdir -p "$(dirname "$1")" && head -c 4000000 /dev/urandom > "$1"' sh "${toma}"
huella="$(sha256sum "${toma}" | cut -c1-12)"
/usr/libexec/andromeda-ecos-horas encender >/run/horas.txt 2>&1
dato horas_encender "codigo=$? $(systemctl is-active andromeda-ecos-horas.timer) copias=$(find /var/home/.ecos -mindepth 1 -maxdepth 1 -name '2*' | wc -l) $(head -c 200 /run/horas.txt)"
como rm -f "${toma}"
desde="$(date +%s%3N)"
como andromeda-ecos recuperar "${toma}" --json >/run/vuelve.txt 2>&1
dato horas_vuelve "$(($(date +%s%3N) - desde)) ms ${huella} $(find "$(dirname "${toma}")" -type f -exec sha256sum {} + | cut -c1-12 | tr '\n' ' ') $(head -c 300 /run/vuelve.txt)"
dato horas_ajeno "$(runuser -u nobody -- find /var/home/.ecos -name voz.flac 2>/dev/null | wc -l) $(como env LC_ALL=C touch "$(find /var/home/.ecos -mindepth 1 -maxdepth 1 -name '2*' | head -n 1)/${quien}/nuevo" 2>&1 | grep -c 'Read-only')"
/usr/libexec/andromeda-ecos-horas apagar >/dev/null 2>&1
dato horas_apagar "$(systemctl is-enabled andromeda-ecos-horas.timer 2>/dev/null) copias=$(find /var/home/.ecos -mindepth 1 -maxdepth 1 -name '2*' 2>/dev/null | wc -l)"

# ── Una cabina y su fader ────────────────────────────────────────────────────
como timeout 90 andromeda-cabina nueva prueba --sin-internet >/run/cabina.txt 2>&1
dato cabina_nueva "$(como andromeda-cabina lista --json 2>/dev/null | head -c 400) $(tail -n 2 /run/cabina.txt | head -c 500)"
# shellcheck disable=SC2016  # lo de adentro lo expande la cabina
como timeout 60 andromeda-cabina abrir prueba sh -c 'for i in 1 2 3 4 5 6; do (while :; do :; done) & done; wait' >/dev/null 2>&1
gasto() { # gasto SEGUNDOS: qué parte de todo el procesador usan las apps de la cabina
    local sitio antes
    sitio="/sys/fs/cgroup$(como systemctl --user show -P ControlGroup andromeda-cabina-prueba-apps.scope)/cpu.stat"
    antes="$(sed -n 's/^usage_usec //p' "${sitio}")"
    sleep "$1"
    echo $((($(sed -n 's/^usage_usec //p' "${sitio}") - ${antes:-0}) / ($1 * 10000 * $(nproc))))
}
sleep 3
libre="$(gasto 5)"
como andromeda-cabina fuerza prueba 20 >/dev/null 2>&1
sleep 1
dato cabina_fader "sin tope: ${libre} %, con el fader a 20: $(gasto 5) %"
en_sesion /usr/libexec/andromeda-ventana cabinas
sleep 12
foto 8h-cabina
pkill -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/andromeda-cabinas'
como andromeda-cabina cerrar prueba --json >/dev/null 2>&1
como andromeda-cabina borrar prueba --json >/dev/null 2>&1

# ── Una cabina en tomas: la carpeta no se toca hasta circular una ────────────
cancion="/var/home/${quien}/Música/Ensayo"
como mkdir -p "${cancion}"
como sh -c 'echo original >"$1"/letra.txt' - "${cancion}"
letra() { echo "$(cat "${cancion}/letra.txt") $(find "${cancion}" -type f | wc -l)"; }
{
    como timeout 90 andromeda-cabina nueva ensayo --en-tomas "${cancion}" --sin-internet
    como timeout 30 andromeda-cabina abrir ensayo sh -c 'echo uno >~/Ensayo/letra.txt'
    sleep 2
    como timeout 30 andromeda-cabina hacer ensayo '{"hacer": "toma", "nota": "Coro luminoso, con la letra de la primera idea"}'
    como timeout 30 andromeda-cabina abrir ensayo sh -c 'echo dos >~/Ensayo/letra.txt; echo coro >~/Ensayo/coro.txt'
    como timeout 30 andromeda-cabina abrir ensayo konsole
    sleep 6
    como timeout 30 andromeda-cabina hacer ensayo '{"hacer": "nota", "nota": "Coro oscuro y más lento, en su propio archivo"}'
} >/run/cabina.txt 2>&1
pasos="$(letra)"
for cual in "elegir ensayo 2" "elegir ensayo 1" "deshacer ensayo --tomas" "elegir ensayo 2"; do
    # shellcheck disable=SC2086  # son varias palabras a propósito
    como timeout 60 andromeda-cabina ${cual} --json >>/run/cabina.txt 2>&1
    pasos+=" · $(letra)"
done
dato cabina_tomas "${pasos}"
dato cabina_tomas_dice "$(tail -c 900 /run/cabina.txt | tr '\n' ' ')"
en_sesion /usr/libexec/andromeda-ventana cabinas ensayo:tomas
sleep 12
foto 8h-tomas
pkill -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/andromeda-cabinas'
como andromeda-cabina cerrar ensayo --json >/dev/null 2>&1
como andromeda-cabina borrar ensayo --json >/dev/null 2>&1
dato cabina_luego "$(como andromeda-cabina lista --json 2>/dev/null | head -c 100) $(pgrep -u "${quien}" -fc 'while :; do :; done')"

# ── La terminal de una cabina: órdenes, programas propios, el tope de memoria y el desvelo ──
corre() { # corre ORDEN: lo que contesta, en un renglón, y con qué código
    como timeout 90 andromeda-cabina correr taller "$1" 2>&1 | tr '\n' ' '
    echo "codigo=${PIPESTATUS[0]}"
}
suspension() { como busctl --user --no-pager call org.freedesktop.PowerManagement.Inhibit /org/freedesktop/PowerManagement/Inhibit org.freedesktop.PowerManagement.Inhibit HasInhibit 2>/dev/null | cut -d' ' -f2; }
# shellcheck disable=SC2329  # la llama espera
con_desvelo() { [[ "$(suspension)" == "$1" ]]; }
desvelo="antes=$(suspension)"
como timeout 90 andromeda-cabina nueva taller --sin-internet >/run/taller.txt 2>&1
dato taller_orden "$(corre 'cd Documentos; pwd; id -un; exit 3')"
espera 15 con_desvelo true
desvelo+=" trabaja=$(suspension)"
# Lo del sistema no se cambia, no hay administrador, las carpetas de la persona no se ven y /tmp está en el disco.
dato taller_adentro "$(corre 'touch /usr/x 2>/dev/null || echo cerrado; sudo -n true 2>&1 | grep -o "no hay administrador"; ls -A /var/home 2>/dev/null | wc -l; stat -f -c %T /tmp')"
# Su Homebrew sale del paquete de Bazzite, sin internet, y no es el del equipo.
dato taller_brew "$(corre 'brew --version; hash -r; command -v brew') $([[ -x "/var/home/${quien}/.cache/andromeda/cabinas/taller/herramientas/.linuxbrew/bin/brew" ]] && echo suyo)"
como timeout 30 andromeda-cabina memoria taller 1 >>/run/taller.txt 2>&1
dato taller_tope "$(como systemctl --user show -p MemoryMax,MemorySwapMax,OOMPolicy andromeda-cabina-taller-apps.scope | sort | tr '\n' ' ')"
# Un programa que pide memoria sin parar: se cierra él, y la cabina sigue como si nada.
corre "printf 'x = []\nwhile True:\n    x.append(bytearray(b\"x\" * 50_000_000))\n' >~/traga.py" >>/run/taller.txt
como timeout 100 python3 "${casa}/agente.py" taller "corre=python3 ~/traga.py" "corre=echo sigo aquí" >/run/agente.txt 2>&1
dato taller_sin_memoria "$(tr '\n' ' ' </run/agente.txt | head -c 900)"
como andromeda-cabina pausa taller >>/run/taller.txt 2>&1
espera 15 con_desvelo false
desvelo+=" pausa=$(suspension)"
como andromeda-cabina seguir taller >>/run/taller.txt 2>&1
espera 15 con_desvelo true
desvelo+=" sigue=$(suspension)"
# shellcheck disable=SC2016  # lo de adentro lo expande la cabina
como andromeda-cabina hacer taller '{"hacer": "terminal", "segundos": 1, "orden": "echo Midiendo la canción…; for i in $(seq 1 220); do printf \"compás %3d   %d BPM   −%d.%d LUFS\\n\" $i $((118 + i % 5)) $((12 + i % 3)) $((i % 10)); sleep 0.3; done"}' >>/run/taller.txt 2>&1
en_sesion /usr/libexec/andromeda-ventana cabinas taller
sleep 14
foto 8j-terminal
taller() { como andromeda-cabina lista --json | jq -c '.cabinas[0].estado | [.terminal.sigue, .corren, .despierto, .ventanas]'; }
apuntado="$(taller)"
# Una ventana abierta desde la terminal también cuenta: el papel se hace a un lado.
como andromeda-cabina hacer taller '{"hacer": "terminal", "segundos": 14, "orden": "kwrite >/dev/null 2>&1 & sleep 12; echo abierto"}' >>/run/taller.txt 2>&1
apuntado+=" $(taller)"
foto 8k-terminal-ventana
pkill -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/andromeda-cabinas'
dato taller_apuntado "$(como andromeda-cabina comandos taller --json | jq -c '[.comandos[] | .codigo] | tostring') ${apuntado}"
como andromeda-cabina borrar taller --json >>/run/taller.txt 2>&1
espera 15 con_desvelo false
dato taller_desvelo "${desvelo} luego=$(suspension)"
dato taller_luego "$([[ -e "/var/home/${quien}/.cache/andromeda/cabinas/taller" ]] && echo queda || echo nada) $(pgrep -u "${quien}" -fc 'Midiendo la canción')"
dato taller_dice "$(tail -c 500 /run/taller.txt | tr '\n' ' ') · $(como journalctl --user --no-pager -o cat -u 'andromeda-cabina@taller.service' 2>/dev/null | tail -n 5 | tr '\n' ' ' | head -c 500)"

# ── Levantar la mano: la persona contesta desde el aviso de Plasma, o toma el control y el agente deja de ver ──
mano() { como andromeda-cabina lista --json 2>/dev/null | jq -r '.cabinas[0].estado | "\(.mano.pregunta // "abajo") · \(.control)"'; }
# shellcheck disable=SC2329  # la llama espera
con_mano() { [[ "$(mano)" == "$1"* ]]; }
aviso() { # dónde está el aviso que se ve: X Y ANCHO ALTO
    como env PYTHONPATH=/usr/share/andromeda/python python3 -B -c '
from andromeda.ventanas import Ventanas
suyos = Ventanas()._pedir("decir(workspace.windowList().filter((w) => w.notification || w.criticalNotification).map((w) => ficha(w).geo));")
print(*(suyos[-1] if suyos else []))' 2>/dev/null
}
toca_aviso() { # toca_aviso DESDE_LA_DERECHA: un clic en su renglón de botones
    local x y ancho alto
    read -r x y ancho alto <<<"$(aviso)"
    [[ -n "${alto}" ]] && di clic $((x + ancho - $1)) $((y + alto - 28))
}
como timeout 90 andromeda-cabina nueva portada --sin-internet >/run/mano.txt 2>&1
como timeout 400 python3 "${casa}/agente.py" portada "tropiezo=No hay con qué recortar un audio|Que venga ffmpeg" "pregunta=¿Cuál portada sigo?|La del faro|La de la marea" \
    "pregunta=¿Cómo se llama la canción?" "pantalla=Inicia sesión en Bandcamp para subir el disco." mira >/run/agente.txt 2>&1 &
suyo=$!
espera 60 con_mano "¿Cuál"
sleep 5
donde="$(aviso)"
foto 8l-mano-opciones
toca_aviso 60                             # la última opción, pegada a la derecha
espera 15 con_mano "¿Cómo" || como andromeda-cabina contestar portada "por la terminal" >>/run/mano.txt 2>&1
espera 15 con_mano "¿Cómo"
sleep 5
donde+=" / $(aviso)"
foto 8m-mano-escribir
toca_aviso 260                            # el renglón para escribir
sleep 1
di pulsa m a r e a
sleep 2
foto 8n-mano-escrita
di pulsa ret
espera 15 con_mano "Inicia" || como andromeda-cabina contestar portada "por la terminal" >>/run/mano.txt 2>&1
espera 15 con_mano "Inicia"
sleep 5
donde+=" / $(aviso)"
foto 8o-mano-pantalla
toca_aviso 180                            # «Tomar el control», a la izquierda de «Ahora no»
espera 30 con_mano "Inicia sesión en Bandcamp para subir el disco. · persona"
al_mando="$(mano)"
sleep 6
foto 8p-mano-al-mando
dato mano_al_mando "${al_mando} · $(como andromeda-cabina hacer portada '{"hacer": "ver"}' 2>&1 | jq -r '.error // "ve"') · aviso=$(aviso)"
di pulsa ctrl+alt+esc                     # lo devuelve, y con eso queda contestada
espera 20 con_mano "abajo · agente" || como busctl --user call org.andromedalinux.Cabina.c_portada /org/andromedalinux/Cabina org.andromedalinux.Cabina TomarControl b false >>/run/mano.txt 2>&1
espera 20 con_mano "abajo" || como andromeda-cabina contestar portada --no >>/run/mano.txt 2>&1
wait "${suyo}"
dato mano_agente "$(tr '\n' ' ' </run/agente.txt) · $(mano)"
dato mano_donde "${donde}"
dato mano_libreta "$(como andromeda-cabina libreta --json 2>/dev/null | jq -c '[.notas[] | [.que, .ayudaria, .veces, .agente]]')"
# La nota de la casa, donde la buscan los agentes: en el equipo y adentro de la cabina.
dato nota "$(como andromeda nota --json | jq -r '[.archivos[]] | join(" ")') $(como andromeda-cabina correr portada 'grep -c "^- " /etc/claude-code/CLAUDE.md /etc/codex/config.toml' 2>/dev/null | tr '\n' ' ')"
pkill -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/andromeda-cabinas'
como andromeda-cabina libreta tachar todo >>/run/mano.txt 2>&1
como andromeda-cabina borrar portada --json >>/run/mano.txt 2>&1
dato mano_dice "$(tail -c 400 /run/mano.txt | tr '\n' ' ') · $(como journalctl --user --no-pager -o cat -u 'andromeda-cabina@portada.service' 2>/dev/null | tail -n 5 | tr '\n' ' ' | head -c 500)"

# ── Constelaciones: dejar una canción y que vuelva como estaba ───────────────
como sh -c 'echo "Am F C G" >"$1"/acordes.txt' - "${cancion}"
donde() { # donde: el lugar de cada ventana de la canción, con el nombre de su archivo
    como env PYTHONPATH=/usr/share/andromeda/python python3 -B -c '
from andromeda.ventanas import Ventanas
print(" ".join(sorted("%s:%s" % (v["titulo"].split(" ")[0], ",".join(map(str, v["geo"]))) for v in Ventanas().lista() if ".txt" in v["titulo"] or "Ensayo" in v["titulo"])))' 2>&1 | tail -n 1 | head -c 400
}
# shellcheck disable=SC2329  # las llama espera
las_tres() { [[ "$(donde)" == Ensayo:*acordes.txt:*letra.txt:* ]]; }
# shellcheck disable=SC2329
ninguna() { [[ -z "$(donde)" ]]; }
# shellcheck disable=SC2329
ya_volvio() { como andromeda-constelacion --json 2>/dev/null | jq -e '.abierta.momento == "lista"' >/dev/null; }
en_sesion kwrite "${cancion}/letra.txt"
en_sesion kwrite "${cancion}/acordes.txt"
en_sesion dolphin --new-window "${cancion}"
espera 40 las_tres
como env PYTHONPATH=/usr/share/andromeda/python python3 -B -c '
from andromeda.ventanas import Ventanas
ojo, lugares = Ventanas(), {"letra.txt": [60, 60, 640, 420], "acordes.txt": [720, 60, 520, 420], "Ensayo": [300, 500, 700, 300]}
ojo.acomodar([{**v, "max": 0, "geo": g} for v in ojo.lista() for n, g in lugares.items() if n in v["titulo"]])' >/dev/null 2>&1
sleep 2
antes="$(donde)"
como timeout 40 andromeda-constelacion nueva Ensayo "${cancion}" >/run/constelacion.txt 2>&1
dato constelacion_nueva "$(como andromeda-constelacion --json 2>/dev/null | jq -c '[.constelaciones[0].titulo, (.constelaciones[0].estrellas | length), .abierta.momento]')"
como timeout 40 andromeda-constelacion dejar "Falta el coro" >>/run/constelacion.txt 2>&1
espera 20 ninguna
sleep 2
dato constelacion_dejada "ventanas=[$(donde)] servicio=$(como systemctl --user is-active andromeda-constelacion.service)"
en_sesion /usr/libexec/andromeda-ventana constelaciones
sleep 12
foto 8k-constelaciones
desde="$(date +%s%3N)"
como timeout 40 andromeda-constelacion abrir ensayo >>/run/constelacion.txt 2>&1
espera 60 ya_volvio
tardo="$(($(date +%s%3N) - desde))"
sleep 4
foto 8l-constelacion-abierta
dato constelacion_abierta "${tardo} ms $([[ "$(donde)" == "${antes}" ]] && echo iguales || echo "distintas: ${antes} | $(donde)") $(como andromeda-constelacion --json 2>/dev/null | jq -c '[.abierta.nota, [.abierta.estrellas[].como]]')"
dato constelacion_dice "$(tail -c 700 /run/constelacion.txt | tr '\n' ' ')"
como timeout 40 andromeda-constelacion dejar "" >/dev/null 2>&1
sleep 3
pkill -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/andromeda-constelaciones'
como andromeda-constelacion quitar ensayo --json >/dev/null 2>&1

# ── Papel: al entrar se van los avisos y el internet, y al salir regresan ────
hojas="/var/home/${quien}/Documentos/Hojas"
como mkdir -p "${hojas}" "/var/home/${quien}/.config/andromeda"
# shellcheck disable=SC2016
como sh -c 'cat >"$1/Órbita lenta.txt"' - "${hojas}" <<'HOJA'
La noche es un vinilo que da vueltas,
la aguja es una luz que no se apaga,
con todas mis preguntas casi sueltas
me quedo en el silencio que me traga.

Y gira, gira lento,
que el mundo cabe aquí,
en este surco viejo
que suena para ti y para nadie más.
HOJA
como sh -c 'printf "{\"papel\": {\"abierta\": \"Órbita lenta\", \"cafe\": %s.0}}" "$(($(date +%s) - 300))" >~/.config/andromeda/cubo.json'
# ¿Sale a internet un programa? «no» es que el cortafuegos lo devolvió; sin respuesta, es que afuera no hay nadie.
# (Aquí no hay a dónde salir, y sin camino ni siquiera se intenta: se inventa uno, por un cable que no llega a nadie.)
ip link add afuera arp off type veth peer name nadie && ip link set nadie up && ip link set afuera up && ip route replace 1.1.1.1/32 dev afuera
sale() {
    timeout 6 python3 -c '
import socket
try:
    socket.create_connection(("1.1.1.1", 443), 4).close()
    print("si")
except TimeoutError:
    print("si")
except OSError as error:
    print("no" if error.errno in (104, 111, 113) else error)'
}
# Si salen los programas de la persona y los del sistema, si los avisos están en silencio y si la conexión sigue.
papel() {
    echo "tuyos=$(como "$(command -v bash)" -c "$(declare -f sale); sale") sistema=$(sale)" \
        "avisos=$(como busctl --user --no-pager get-property org.freedesktop.Notifications /org/freedesktop/Notifications org.freedesktop.Notifications Inhibited 2>/dev/null | cut -d' ' -f2)" \
        "red=$(nmcli -t -f DEVICE,STATE device | grep -c ':connected$')" \
        "cara=$(como andromeda-cubo --json 2>/dev/null | jq -r '.cara')"
}
# shellcheck disable=SC2329  # las llama espera
en_papel() { [[ "$(como andromeda-cubo --json 2>/dev/null | jq -r '.cara')" == papel ]]; }
# shellcheck disable=SC2329
de_vuelta() { ! en_papel; }
# shellcheck disable=SC2329
sin_regla() { ! nft list table inet andromeda_cerrojos >/dev/null 2>&1; }
dato papel_antes "$(papel)"
en_sesion /usr/libexec/andromeda-cara papel
espera 40 en_papel
sleep 12
dato papel_dentro "$(papel)"
dato papel_puesto "$(como andromeda-cubo --json 2>/dev/null | jq -c '.puesto')"
foto 8m-papel
# Salir como sale la ventana; y otra vez, cerrándola de golpe.
como andromeda-cubo salir >/dev/null 2>&1
espera 10 de_vuelta
sleep 2
dato papel_salir "$(papel)"
pkill -u "${quien}" -f '^/usr/libexec/andromeda-cara'
sleep 2
en_sesion /usr/libexec/andromeda-cara papel
espera 40 en_papel
sleep 5
pkill -KILL -u "${quien}" -f '^/usr/libexec/andromeda-cara'
antes="$(date +%s%3N)"
espera 10 sin_regla
dato papel_tarda "$(($(date +%s%3N) - antes)) ms"
espera 10 de_vuelta
dato papel_golpe "$(papel)"
# El servicio de los cerrojos se va a dormir solo; la próxima vez tiene que volver a contestar.
# shellcheck disable=SC2329
dormido() { ! systemctl is-active --quiet andromeda-cerrojos.service; }
espera 60 dormido
en_sesion /usr/libexec/andromeda-cara papel
espera 40 en_papel
sleep 5
dato papel_despierta "$(papel)"
como andromeda-cubo salir >/dev/null 2>&1
espera 10 de_vuelta
sleep 2
pkill -u "${quien}" -f '^/usr/libexec/andromeda-cara'
ip link del afuera
dato papel_cerrojos "$(systemctl is-active andromeda-cerrojos.socket) · $(journalctl -b -q --no-pager -o cat -u andromeda-cerrojos.service | tail -n 4 | tr '\n' ' ' | head -c 500)"
dato papel_diario "$(como journalctl --user --no-pager -o cat -u andromeda-cubo.service 2>/dev/null | tail -n 4 | tr '\n' ' ' | head -c 500)"

# ── Estudio: una consola que suena, con el Modo Estudio encendido mientras estás ─
consola() {
    echo "cara=$(como andromeda-cubo --json 2>/dev/null | jq -r '.cara') estudio=$(modo | jq -r '.activo')" \
        "$(como andromeda-cubo consola estado 2>/dev/null | jq -r '"suena=\(.suena) donde=\(.donde)"')" \
        "ventanas=$(pgrep -u "${quien}" -fc '^/usr/libexec/andromeda-cara consola')"
}
# shellcheck disable=SC2329  # la llama espera
en_consola() { [[ "$(como andromeda-cubo --json 2>/dev/null | jq -r '.cara')" == consola ]]; }
dato consola_antes "$(consola)"
en_sesion /usr/libexec/andromeda-cara consola
espera 40 en_consola
sleep 10
como andromeda-cubo consola tocar >/dev/null 2>&1
sleep 4
dato consola_dentro "$(consola)"
# Lo que llega a la salida, en decibeles: el pico de tres segundos.
# shellcheck disable=SC2016
dato consola_oido "$(como sh -c 'timeout 4 pw-record -P "{ stream.capture.sink=true }" --rate 48000 --channels 2 --format s16 /tmp/oido.wav; python3 -c "
import array, math
d = open(\"/tmp/oido.wav\", \"rb\").read()[100:]
x = array.array(\"h\", d[:len(d) // 2 * 2])
p = max(map(abs, x), default=0)
print(round(20 * math.log10(p / 32768)) if p else -120, \"dB en\", round(len(x) / 96000, 1), \"s\")"' 2>&1 | tail -n 1)"
foto 8n-consola
dato consola_idea "$(como andromeda-cubo consola guardar 2>&1 | while read -r archivo; do echo "${archivo##*.}=$(stat -c %s "${archivo}" 2>/dev/null)"; done | tr '\n' ' ')"
# De una cara a la otra: el ritmo te sigue, el Modo Estudio no.
en_sesion /usr/libexec/andromeda-cara papel
espera 40 en_papel
sleep 6
dato consola_papel "$(consola)"
como andromeda-cubo salir >/dev/null 2>&1
sleep 5
dato consola_salir "$(consola)"
dato consola_diario "$(como journalctl --user --no-pager -o cat 2>/dev/null | grep -iE 'andromeda-(consola|cubo|cara)|consola' | tail -n 5 | tr '\n' ' ' | head -c 600)"

# ── Juegos: la pared de teles, movida con un control que el kernel cree de verdad ─
como mkdir -p "/var/home/${quien}/.local/share/applications" "/var/home/${quien}/.local/share/Steam/steamapps"
como sh -c 'cat >~/.local/share/applications/prueba-titanes.desktop' <<'ACCESO'
[Desktop Entry]
Type=Application
Name=Titanes de prueba
Exec=kdialog --title Titanes --msgbox "Aquí iría el juego"
Icon=applications-games
Categories=Game;
ACCESO
como sh -c 'cat >~/.local/share/Steam/steamapps/appmanifest_10.acf' <<'JUEGO'
"AppState"
{
	"appid"		"10"
	"name"		"Faro de Sal"
	"StateFlags"		"4"
	"LastPlayed"		"1700000000"
}
JUEGO
como kbuildsycoca6 >/dev/null 2>&1
juegos() {
    echo "cara=$(como andromeda-cubo --json 2>/dev/null | jq -r '.cara')" \
        "avisos=$(como busctl --user --no-pager get-property org.freedesktop.Notifications /org/freedesktop/Notifications org.freedesktop.Notifications Inhibited 2>/dev/null | cut -d' ' -f2)" \
        "ventanas=$(pgrep -u "${quien}" -fc '^/usr/libexec/andromeda-cara juegos') juego=$(pgrep -u "${quien}" -fc '^kdialog --title Titanes|/kdialog --title Titanes')"
}
# shellcheck disable=SC2329  # la llama espera
en_juegos() { [[ "$(como andromeda-cubo --json 2>/dev/null | jq -r '.cara')" == juegos ]]; }
en_sesion /usr/libexec/andromeda-cara juegos
espera 40 en_juegos
sleep 14
dato juegos_dentro "$(juegos)"
foto 8o-juegos 6
modprobe uinput 2>/dev/null
# En la grande va el de Steam, que es el último jugado; a su derecha, el inventado. Derecha y A: se abre.
dato juegos_control "$(python3 "${casa}/control.py" derecha a 2>&1 | tail -n 1)"
sleep 5
dato juegos_abierto "$(juegos)"
foto 8p-juegos-abre 3
pkill -u "${quien}" -f 'kdialog --title Titanes'
sleep 5
dato juegos_regreso "$(juegos) jugado=$(como jq -r '.juegos.jugados | keys[0]' "/var/home/${quien}/.config/andromeda/cubo.json" 2>&1)"
# Y uno de los que ya vienen, jugado con el botón A.
en_sesion /usr/libexec/andromeda-cara juegos marea
python3 "${casa}/control.py" a a a >/dev/null 2>&1
foto 8q-juegos-marea 3
como andromeda-cubo salir >/dev/null 2>&1
sleep 4
dato juegos_salir "$(juegos)"
dato juegos_diario "$(como journalctl --user --no-pager -o cat 2>/dev/null | grep -iE 'andromeda-(cubo|cara)|caras/juegos' | tail -n 5 | tr '\n' ' ' | head -c 600)"

# ── Phantom: a oscuras, con el micrófono, la cámara y las memorias cerrados mientras estás ─
# La cámara es la virtual que trae Bazzite para OBS; la memoria se mete cuando ya está cerrado.
modprobe v4l2loopback card_label=Camara 2>/dev/null || modprobe vivid 2>/dev/null
sleep 2
# Si el micrófono está callado, si la persona puede abrir la cámara y cuántas memorias ve el equipo.
cerrojos() {
    local nodo camara=ninguna microfono=si
    [[ "$(como wpctl get-volume @DEFAULT_AUDIO_SOURCE@ 2>&1)" == *MUTED* ]] && microfono=no
    for nodo in /dev/video*; do
        [[ -c ${nodo} ]] || continue
        if como test -r "${nodo}"; then camara=si; else camara=no; fi
    done
    echo "microfono=${microfono} camara=${camara} memorias=$(find /sys/block -maxdepth 1 -name 'sd*' | wc -l)" \
        "avisos=$(como busctl --user --no-pager get-property org.freedesktop.Notifications /org/freedesktop/Notifications org.freedesktop.Notifications Inhibited 2>/dev/null | cut -d' ' -f2)" \
        "cara=$(como andromeda-cubo --json 2>/dev/null | jq -r '.cara')"
}
# shellcheck disable=SC2329  # las llama espera
en_fantasma() { [[ "$(como andromeda-cubo --json 2>/dev/null | jq -r '.cara')" == fantasma ]]; }
# shellcheck disable=SC2329
abiertos() { [[ ! -e /run/udev/rules.d/72-andromeda-cerrojos.rules && "$(cerrojos)" =~ ^microfono=si\ camara=(si|ninguna)\ memorias=1 ]]; }
dato fantasma_antes "$(cerrojos)"
en_sesion /usr/libexec/andromeda-cara fantasma
espera 40 en_fantasma
sleep 12
di memoria mete
sleep 8
dato fantasma_dentro "$(cerrojos)"
dato fantasma_puesto "$(como andromeda-cubo --json 2>/dev/null | jq -c '.puesto')"
dato fantasma_usb "$(for i in /sys/bus/usb/devices/*:*; do [[ "$(cat "${i}/bInterfaceClass" 2>/dev/null)" == 08 ]] && echo "${i##*/}=$(cat "${i}/authorized")"; done | paste -sd' ')"
di clic 640 560
foto 8r-fantasma 8
di clic 1132 530                         # la lámpara del foro
foto 8s-fantasma-luz 8
# De golpe: tiene que regresar todo, y la memoria que estaba esperando, entrar.
pkill -KILL -u "${quien}" -f '^/usr/libexec/andromeda-cara'
antes="$(date +%s%3N)"
espera 20 abiertos
dato fantasma_tarda "$(($(date +%s%3N) - antes)) ms"
sleep 2
dato fantasma_golpe "$(cerrojos)"
# Otra vez, con la memoria ya puesta: esa sigue.
en_sesion /usr/libexec/andromeda-cara fantasma
espera 40 en_fantasma
sleep 6
dato fantasma_memoria "$(cerrojos)"
# Y el Tor del equipo, por su ventanilla (aquí no hay internet: contesta, pero no llega a ningún lado).
setsebool tor_bind_all_unreserved_ports on                        # el Modo Phantom también lo enciende antes de arrancarlo
systemctl start andromeda-phantom-tor.service
espera 30 test -S /var/lib/tor/andromeda-phantom/ventanilla       # Tor la abre un poco después de decir que está listo
dato fantasma_tor "$(como python3 -c '
import json, socket
s = socket.socket(socket.AF_UNIX)
s.settimeout(10)
s.connect("/run/andromeda-cerrojos/ventanilla")
s.sendall(b"camino\n")
d = json.loads(s.makefile().readline())
print(d["tor"], d["paises"], d.get("error", ""))' 2>&1 | tail -n 1)"
systemctl stop andromeda-phantom-tor.service
setsebool tor_bind_all_unreserved_ports off
como andromeda-cubo salir >/dev/null 2>&1
espera 20 abiertos
di memoria saca
sleep 4
dato fantasma_salir "$(cerrojos)"
dato fantasma_camara "$(for i in /dev/video*; do echo "${i##*/} $(stat -c '%A %U' "${i}") $(udevadm info -q property --property=ID_V4L_CAPABILITIES --value "${i}" 2>/dev/null)"; done | paste -sd' ')"
dato fantasma_diario "$(journalctl -b -q --no-pager -o cat -u andromeda-cerrojos.service | grep -vE '^(Started|Deactivated)|Deactivated successfully' | tail -n 4 | tr '\n' ' ' | head -c 400) · $(como journalctl --user --no-pager -o cat 2>/dev/null | grep -iE 'andromeda-(cubo|cara)|caras/fantasma' | tail -n 5 | tr '\n' ' ' | head -c 600)"

# ── Cabinas: la torre, con dos cabinas, un encargo de principio a fin y el botón rojo ──
# El agente es de mentira (agente.py), pero habla con su cabina como uno de verdad.
como timeout 90 andromeda-cabina nueva verso --sin-internet >/run/torre.txt 2>&1
como timeout 90 andromeda-cabina nueva portada --sin-internet >>/run/torre.txt 2>&1
torre() {
    echo "cara=$(como andromeda-cubo --json 2>/dev/null | jq -r '.cara')" \
        "avisos=$(como busctl --user --no-pager get-property org.freedesktop.Notifications /org/freedesktop/Notifications org.freedesktop.Notifications Inhibited 2>/dev/null | cut -d' ' -f2)" \
        "abiertas=$(como andromeda-cabina lista --json 2>/dev/null | jq '[.cabinas[] | select(.abierta)] | length')"
}
# Cada tira, con su cabina y en qué va: 1:verso:vuela
tiras() { como andromeda-cabina encargos --json 2>/dev/null | jq -r '[.encargos[] | "\(.numero):\(.cabina):\(.estado)"] | join(" ")'; }
pausadas() { como andromeda-cabina lista --json 2>/dev/null | jq -r '[.cabinas[] | .estado.pausa] | join(",")'; }
# shellcheck disable=SC2329  # las llama espera
{
    en_torre() { [[ "$(torre)" == cara=torre* ]]; }
    impresa() { [[ -n "$(tiras)" ]]; }
    aterrizo() { [[ "$(tiras)" == *":$1:llego"* ]]; }
    paradas() { [[ "$(pausadas)" == "$1" ]]; }
}
dato torre_antes "$(torre)"
en_sesion /usr/libexec/andromeda-cara torre
espera 40 en_torre
sleep 20
dato torre_dentro "$(torre)"
# La impresora ya trae el teclado: se escribe, y con Entrar sale la tira.
di pulsa r i m a s ret
espera 20 impresa
dato torre_escrita "$(tiras) $(como andromeda-cabina encargos --json 2>/dev/null | jq -r '.encargos[0].texto')"
como andromeda-cabina mandar 1 verso >>/run/torre.txt 2>&1
como andromeda-cabina encargo "Tres bocetos de portada" >>/run/torre.txt 2>&1
como timeout 400 python3 "${casa}/agente.py" verso lee "avance=Voy en la quinta: silenciosa, borrosa, mariposa" duerme=45 "tropiezo=No hay con qué oír el coro en otro tono|Un afinador en la cabina" \
    "tropiezo=El editor de texto no abre archivos .docx" "pregunta=¿Con cuál tono sigo? El coro queda alto en Lam.|Lam|Solm|Fa#m" "entrega=Van doce rimas para «nebulosa», de la más clara a la más rara." >/run/agente.txt 2>&1 &
suyo=$!
sleep 26
# shellcheck disable=SC2016  # lo de adentro lo expande la cabina
como timeout 30 andromeda-cabina correr portada 'for i in nebulosa faro marea; do echo "Boceto: $i"; done' >>/run/torre.txt 2>&1
sleep 6
dato torre_vuela "$(tiras)"
foto 8t-torre 6
# En la torre no hay avisos: el cartón sale en el monitor, y se contesta arrancando una pestaña.
de_verso() { como andromeda-cabina lista --json 2>/dev/null | jq -r '.cabinas[] | select(.nombre == "verso") | .estado.mano.pregunta // "abajo"'; }
# shellcheck disable=SC2329  # la llama espera
en_verso() { [[ "$(de_verso)" == "$1"* ]]; }
espera 60 en_verso "¿Con cuál"
sleep 3
di clic 1776 498                          # su monitor, en la pared: pasa al grande
sleep 4
foto 8t2-torre-mano
di clic 760 778                           # la pestaña de «Lam»
espera 15 en_verso abajo || como andromeda-cabina contestar verso "por la terminal" >>/run/torre.txt 2>&1
wait "${suyo}"
espera 20 aterrizo verso
dato torre_llego "$(tiras) · $(tr '\n' ' ' </run/agente.txt)"
di clic 115 285                           # la libreta, en la repisa
sleep 4
foto 8t3-torre-libreta
di pulsa esc                              # la cierra, sin salir de la torre
sleep 2
dato torre_libreta "$(como andromeda-cabina libreta --json 2>/dev/null | jq -c '[.notas[] | [.titulo, .visto]]') $(torre)"
como andromeda-cabina libreta tachar todo >>/run/torre.txt 2>&1
sleep 6
di clic 330 905                          # la tira que aterrizó
sleep 3
foto 8u-torre-entrega 5
di pulsa esc
sleep 3
di clic 1530 985                         # el botón rojo
espera 20 paradas persona,persona
dato torre_alto "$(pausadas)"
di clic 1530 985
espera 20 paradas ,
dato torre_sigue "$(pausadas)"
# Nadie trabaja solo si no lo pediste. Con piloto, el encargo lo despierta y al entregar se va.
dato torre_solo "$(como systemctl --user list-units --no-legend --plain 'andromeda-piloto@*' | wc -l)"
install -D -o "${quien}" -g "${quien}" -m 0755 "${casa}/agente.py" "/var/home/${quien}/.local/bin/claude"
restorecon -R "/var/home/${quien}/.local" 2>/dev/null
como andromeda-cabina piloto portada claude >>/run/torre.txt 2>&1
como andromeda-cabina mandar 2 portada >>/run/torre.txt 2>&1
espera 40 aterrizo portada
sleep 3
dato torre_piloto "$(tiras) quedan=$(como systemctl --user list-units --no-legend --plain --state=active 'andromeda-piloto@*' | wc -l)"
como andromeda-cabina quedarme 1 >>/run/torre.txt 2>&1
como andromeda-cabina no-sirve 2 >>/run/torre.txt 2>&1
# El examen, con un alumno que sí sabe (alumno.py): que se pueda hacer dentro de una cabina de verdad y que se califique
# bien. «El letrero» no va: aquí no hay internet.
install -o "${quien}" -g "${quien}" -m 0644 "${casa}/alumno.py" "/var/home/${quien}/.local/bin/alumno.py"
restorecon -R "/var/home/${quien}/.local" 2>/dev/null
# shellcheck disable=SC2329  # la llama espera
{
    va_en() { como andromeda-cabina encargos --json 2>/dev/null | jq -e --arg c "$1" '[.encargos[] | select(.cabina == "examen" and (.texto | contains($c)))] | length > 0' >/dev/null; }
}
como timeout 600 andromeda-cabina examen claude --si --sin-internet --minutos 3 --json >/run/examen.txt 2>&1 &
suyo=$!
espera 300 va_en "«Recado»"
sleep 13
foto 8u2-examen-recado 5
espera 60 va_en "«Mesa»"
sleep 9
foto 8u3-examen-mesa 5
wait "${suyo}"
dato examen "$(tail -n 1 /run/examen.txt | jq -r '[.tareas[] | "\(.clave):\(if .bien then "bien" else .motivo end):\(.pasos):\(.tropezones)"] | join(" ")' 2>&1)"
dato examen_luego "$(como andromeda-cabina examen --json 2>/dev/null | jq -r '.examenes[0] | "\(.numero) \(.piloto) \(.version) \(.modelo) \(.sistema != "")"') $(tiras) $(find /var/tmp -maxdepth 1 -name 'andromeda-examen-*' | wc -l) $(como andromeda-cabina lista --json 2>/dev/null | jq '.cabinas | length')"
dato examen_dice "$(tail -c 500 /run/examen.txt | tr '\n' ' ')"
# La boleta, en la repisa, ya trae ese. Desde ahí se pide otro, y al pararlo a la mitad no deja nada.
# shellcheck disable=SC2329  # la llama espera
sin_examen() { [[ "$(como systemctl --user is-active 'andromeda-examen@claude.service' 2>/dev/null)" =~ ^(inactive|failed)$ ]]; }
di clic 270 300                           # la tabla de los exámenes, junto a la libreta
sleep 4
foto 8u4-examen-boleta 3
di clic 890 859                           # el sello de «Examen a Claude»
sleep 2
di clic 874 859                           # «Empezar»
espera 90 va_en "«Exportar»"
sleep 6
foto 8u5-examen-va 3
di clic 890 859                           # «Pararlo»
sleep 2
espera 60 sin_examen
sleep 2
dato examen_parado "$(como systemctl --user show -P Result 'andromeda-examen@claude.service' 2>/dev/null) $(tiras) $(find /var/tmp -maxdepth 1 -name 'andromeda-examen-*' | wc -l) $(como andromeda-cabina lista --json 2>/dev/null | jq '.cabinas | length') $(como andromeda-cabina examen --json 2>/dev/null | jq '.examenes | length') $(torre)"
di pulsa esc                              # cierra la boleta, sin salir de la torre
sleep 1
# Escribir en una ventana con el procesador ocupado: las letras no se adelantan a los saltos de línea.
a_verso() { como timeout 60 andromeda-cabina hacer verso "$1" >>/run/torre.txt 2>&1; }
a_verso '{"hacer": "abrir", "programa": "kwrite"}'
sleep 8
a_verso '{"hacer": "tecla", "tecla": "ctrl+n"}'
sleep 2
ocupan=()
for _ in {1..8}; do
    timeout 90 bash -c 'while :; do :; done' &
    ocupan+=($!)
done
a_verso "$(jq -nc --arg t "$(printf 'Renglón %d: el güiro, la jarana y ¡olé!\n' {1..12})" '{hacer: "escribir", texto: $t}')"
a_verso '{"hacer": "tecla", "tecla": "ctrl+s"}'
sleep 5
a_verso '{"hacer": "tecla", "tecla": "ctrl+a"}'
a_verso '{"hacer": "escribir", "texto": "/home/cabina/letras.txt"}'
a_verso '{"hacer": "tecla", "tecla": "return"}'
sleep 3
kill "${ocupan[@]}"
wait "${ocupan[@]}" 2>/dev/null
dato letras "$(como timeout 30 andromeda-cabina correr verso 'paste -sd "|" ~/letras.txt' 2>&1)"
# Con el control en la mano, la cabina escribe con el teclado de la persona: teclas de verdad, de la torre a la app.
# Al soltarlo, el agente vuelve al suyo: en el de la persona, su «mayús+;» sería una Ñ.
de_quien() { como andromeda-cabina lista --json 2>/dev/null | jq -r '.cabinas[] | select(.nombre == "verso") | .estado.control'; }
# shellcheck disable=SC2329  # la llama espera
la_tiene() { [[ "$(de_quien)" == "$1" ]]; }
como kwriteconfig6 --notify --file kxkbrc --group Layout --key LayoutList latam
di pulsa num_lock
a_verso '{"hacer": "tecla", "tecla": "ctrl+end"}'
sleep 2
luz="$(cat /sys/class/leds/*::numlock/brightness 2>/dev/null | paste -sd,)"
di clic 1094 965                          # «Tomar el control»
espera 15 la_tiene persona
al_mando="$(de_quien)"
di pulsa semicolon alt_r+q bracket_left a shift+bracket_left u equal shift+equal shift+minus kp_1 kp_2 kp_3 shift+semicolon
foto 8u6-torre-teclado 9
di pulsa ctrl+s ctrl+alt+esc
espera 15 la_tiene agente
a_verso '{"hacer": "tecla", "tecla": "shift+;"}'
a_verso '{"hacer": "escribir", "texto": "ñandú"}'
a_verso '{"hacer": "tecla", "tecla": "ctrl+s"}'
sleep 3
dato teclado "$(como timeout 30 andromeda-cabina correr verso 'tail -n 1 ~/letras.txt' 2>&1) · ${al_mando} $(de_quien) · luz=${luz}"
dato teclado_dice "de fábrica=$(como systemctl --user show-environment | sed -n 's/^XKB_DEFAULT_LAYOUT=//p') · $(como journalctl --user --no-pager -o cat -u 'andromeda-cabina@verso.service' 2>/dev/null | grep teclado | tail -n 3 | tr '\n' ' ')"
di pulsa num_lock
como kwriteconfig6 --notify --file kxkbrc --group Layout --key LayoutList --delete ""
como andromeda-cubo salir >/dev/null 2>&1
pkill -u "${quien}" -f '^/usr/libexec/andromeda-cara'
for cual in verso portada; do
    como andromeda-cabina cerrar "${cual}" --json >/dev/null 2>&1
    como andromeda-cabina borrar "${cual}" --json >/dev/null 2>&1
done
sleep 3
dato torre_salir "$(torre) tiras=$(tiras)"
dato torre_diario "$(tail -n 6 /run/torre.txt | tr '\n' ' ' | head -c 400) · $(como journalctl --user --no-pager -o cat 2>/dev/null | grep -iE 'andromeda-(cubo|cara|cabina|piloto)|caras/torre' | tail -n 5 | tr '\n' ' ' | head -c 600)"

# ── El Cubo que gira: se abre encima de todo, se escoge una cara, se entra y se vuelve ──
gira() {
    echo "cargado=$(como busctl --user --no-pager call org.kde.KWin /Effects org.kde.kwin.Effects isEffectLoaded s andromeda_cubo 2>/dev/null | cut -d' ' -f2)" \
        "encima=$(encima)" "cara=$(como andromeda-cubo --json 2>/dev/null | jq -r '.cara')" \
        "ventanas=$(pgrep -u "${quien}" -fc '^/usr/libexec/andromeda-cara')"
}
encima() { como busctl --user --no-pager get-property org.kde.KWin /Effects org.kde.kwin.Effects activeEffects 2>/dev/null | grep -c andromeda_cubo; }
# shellcheck disable=SC2329  # las llama espera
{
    se_quito() { [[ "$(encima)" == 0 ]]; }
    se_puso() { [[ "$(encima)" == 1 ]]; }
}
dato gira_antes "$(gira) botones=$(grep -c '^plugin=org.andromeda.cubo' "/var/home/${quien}/.config/plasma-org.kde.plasma.desktop-appletsrc")"
di clic 50 16                            # el cubito de la barra
espera 20 se_puso
sleep 12
dato gira_abierto "$(gira)"
foto 8v-cubo 3
di pulsa right
sleep 6
foto 8w-cubo-estudio 3
di pulsa p
sleep 6
foto 8x-cubo-taller 3
di pulsa p
sleep 3
di pulsa ret
espera 60 se_quito
sleep 4
dato gira_entra "$(gira)"
di pulsa esc                             # el Cubo otra vez, con esta cara al frente y su retrato guardado
espera 20 se_puso
sleep 10
dato gira_regresa "$(gira) retrato=$([[ -s "/var/home/${quien}/.cache/andromeda/cubo/consola.jpg" ]] && echo si)"
foto 8y-cubo-regreso 3
di pulsa 1
sleep 5
di pulsa ret
espera 40 se_quito
sleep 5
dato gira_salir "$(gira)"
# Con la pantalla bloqueada no enseña nada: se quita solo, y no se deja abrir.
como andromeda-cubo girar >/dev/null 2>&1
espera 20 se_puso
sleep 4
sesion="$(loginctl list-sessions --no-legend | awk -v q="${quien}" '$3 == q && $4 != "-" {print $1; exit}')"
loginctl lock-session "${sesion}"
espera 20 se_quito
sleep 3
como andromeda-cubo girar >/dev/null 2>&1
sleep 3
dato gira_bloqueo "$(gira)"
loginctl unlock-session "${sesion}"
sleep 4

# ── De todas se sale: con Esc se abre el Cubo, y con Alt + F4 se cierran solas ──
# Nadie las ayuda con pkill antes de contar: así se nos pasó una de la que no había cómo salir.
# shellcheck disable=SC2329  # las llama espera
{
    en_cara() { [[ "$(como andromeda-cubo --json 2>/dev/null | jq -r '.cara')" == "$1" ]]; }
    sin_ventanas() { ! pgrep -u "${quien}" -f '^/usr/libexec/andromeda-cara' >/dev/null; }
}
salidas=()
for cual in consola torre fantasma papel juegos; do
    en_sesion /usr/libexec/andromeda-cara "${cual}"
    espera 40 en_cara "${cual}"
    sleep 9
    di pulsa esc
    abre=no
    espera 20 se_puso && abre=si
    sleep 9
    di pulsa esc
    espera 20 se_quito
    sleep 4
    di pulsa alt+f4
    cierra=no
    espera 7 sin_ventanas && cierra=si
    salidas+=("${cual}=${abre},${cierra}")
    pkill -KILL -u "${quien}" -f '^/usr/libexec/andromeda-cara'
    espera 20 en_cara escritorio
    sleep 2
done
dato salidas "${salidas[*]}"

# ── La repisa: un cubo más con un escritorio propio. Lo que se deje abierto ahí, ahí se queda ──
suyas() { # las ventanas del escritorio donde estás, y dónde está cada una
    como env PYTHONPATH=/usr/share/andromeda/python python3 -B -c '
from andromeda.mudanza import Actividades
from andromeda.ventanas import Ventanas
aqui = Actividades().actual()
print(" ".join(sorted("%s:%s" % (v["titulo"].split(" ")[0], ",".join(map(str, v["geo"]))) for v in Ventanas().lista() if aqui in v["actividades"])))' 2>&1 | tail -n 1 | head -c 300
}
# shellcheck disable=SC2329  # la llama espera
abierta() { [[ "$(suyas)" == orbita.txt:* ]]; }
dato repisa_antes "$(propia)"
# Algo cambiado a mano sobre el tema: al volver de un escritorio con otro, tiene que seguir ahí.
cursor() { sed -n 's/^cursorTheme=//p' "/var/home/${quien}/.config/kcminputrc" 2>/dev/null; }
como kwriteconfig6 --file kcminputrc --group Mouse --key cursorTheme Breeze_Light
retoques="antes=$(cursor)"
{
    como andromeda-cubo agregar Canciones
    como andromeda-cubo estrenar Canciones 1 "nombre=Órbita lenta" tema=lino marco=maple "luz=#22d3ee"
    como andromeda-cubo estrenar Canciones 2 nombre=Ideas tema=papel marco=laton fondo=mirador
} >/run/repisa.txt 2>&1
como andromeda-cubo girar >/dev/null 2>&1
espera 20 se_puso
sleep 8
di pulsa m
sleep 9
di pulsa right
sleep 2
foto 8z-repisa 3
di pulsa ret                             # baja el de las canciones…
sleep 7
foto 8z1-cubo-canciones 3
di pulsa ret                             # …y se entra en su primera cara
espera 60 se_quito
sleep 3
dato repisa_entra "$(propia) fondo=$(fondo)"
como sh -c 'echo "Am F C G" >"$1"/orbita.txt' - "/var/home/${quien}"
en_sesion kwrite "/var/home/${quien}/orbita.txt"
espera 40 abierta
como env PYTHONPATH=/usr/share/andromeda/python python3 -B -c '
from andromeda.ventanas import Ventanas
ojo = Ventanas()
ojo.acomodar([{**v, "max": 0, "geo": [180, 140, 760, 480]} for v in ojo.lista() if "orbita.txt" in v["titulo"]])' >/dev/null 2>&1
sleep 3
suya="$(suyas)"
retoques+=" adentro=$(cursor)"
foto 8z2-orbita-lenta 4
como andromeda-cubo salir >/dev/null 2>&1
sleep 8
dato repisa_sale "$(propia) ventanas=[$(suyas)]"
dato repisa_retoques "${retoques} despues=$(cursor) guardado=$(como jq -c 'map_values([(.ajustes | map(.[2])), (.colores | length), (.fabrica | length)])' "/var/home/${quien}/.local/state/andromeda/cubo-retoques.json" 2>&1 | head -c 300)"
# La herramienta de KDE con la que se devuelve, desde la sesión: si ya está puesto, lo dice.
dato repisa_puntero "$(como systemd-run --user --quiet --collect --wait --pipe --slice=app.slice --setenv=LANG=en_US.UTF-8 plasma-apply-cursortheme Breeze_Light 2>&1 | tail -n 1 | head -c 200)"
pkill -u "${quien}" -x kwrite            # como si se hubiera apagado el equipo
sleep 2
como andromeda-cubo "orbita lenta" >>/run/repisa.txt 2>&1
espera 60 abierta
sleep 5
dato repisa_regresa "$(propia) $([[ -n "${suya}" && "$(suyas)" == "${suya}" ]] && echo iguales || echo "distintas: ${suya} | $(suyas)")"
como systemctl --user kill -s KILL andromeda-cubo.service
sleep 10
dato repisa_golpe "$(propia)"
pkill -u "${quien}" -x kwrite
{ # quitar un cubo estando en uno de sus escritorios: te regresa, y se lleva su Actividad
    como andromeda-cubo agregar Clientes
    como andromeda-cubo estrenar Clientes 1 "nombre=Café Luna" tema=cristal marco=aluminio
    como andromeda-cubo "cafe luna"
} >>/run/repisa.txt 2>&1
sleep 12
dato repisa_otra "$(propia)"
como andromeda-cubo quitar Clientes --si >>/run/repisa.txt 2>&1
sleep 10
dato repisa_quitar "$(propia)"
dato repisa_dice "$(tail -c 400 /run/repisa.txt | tr '\n' ' ')"
dato gira_quejas "$(como journalctl --user --no-pager -o cat 2>/dev/null | grep -i 'andromeda_cubo' | sort -u | head -n 6 | tr '\n' ' ' | head -c 700)"

# ── Actualizar ahora: el botón grande, con una versión inventada en el canal ─
boton() { como andromeda-actualizar "$@" --json 2>/dev/null; }
# shellcheck disable=SC2329  # las llama espera
fase_va() { jq -r '.fase' /run/andromeda/actualizar.json 2>/dev/null; }
# shellcheck disable=SC2329
va_en() { [[ "$(fase_va)" =~ ^($1)$ ]]; }
# Quien no está frente al equipo (aquí, otra cuenta sin sesión en pantalla) no lo puede encender.
dato boton_ajeno "$(runuser -u nobody -- env LANG=es_MX.UTF-8 andromeda-actualizar ya --json 2>/dev/null | jq -r '.motivo')"
# Una versión que nadie firmó: no entra, y se dice por qué.
if [[ -e /var/lib/andromeda-prueba/con-firma ]]; then
    di intrusa
    sleep 4
    en_sesion /usr/libexec/andromeda-ventana actualizar
    sleep 14
    di pulsa ret
    espera 180 va_en 'lista|fallo|al-dia'
    sleep 3
    foto 8a0-actualizar-sin-firma
    pide_firma="$(jq -r '[.transports.docker | to_entries[] | select(.key | endswith("/andromeda")) | .value[0].type] | join(",")' /etc/containers/policy.json)"
    dato firma "${pide_firma} $(jq -c '[.fase, .motivo]' /run/andromeda/actualizar.json) $(versiones | jq -r '.[1]')"
    dato firma_registro "$(journalctl -b -q --no-pager -o cat -u andromeda-actualizar.service | tail -n 4 | tr '\n' ' ' | head -c 700)"
    pkill -u "${quien}" -f '^/usr/libexec/andromeda-ventanas/andromeda-actualizar'
    sleep 2
    rm -f /run/andromeda/actualizar.json # como recién encendido: lo que sigue espera su propia fase
fi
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
dato bloqueada "$(loginctl list-sessions --no-legend 2>/dev/null | awk -v u="${quien}" '$3 == u { print $1 }' | xargs -rn1 loginctl show-session -P LockedHint 2>/dev/null | sort -u | paste -sd' ')"
# Lo que falta son las apps, y aquí no hay internet: no hace falta esperarlas.
systemctl stop andromeda-actualizar.service
rpm-ostree cleanup -p >/dev/null 2>&1
dato boton_limpio "$(versiones)"

# «Arreglar» pone en el arranque lo que falte (aquí, un argumento inventado) y no lo ofrece dos veces.
echo 'kargs = ["andromeda.prueba=1"]' >/run/falta.toml
arreglo="$(ANDROMEDA_KARGS=/run/falta.toml timeout 300 andromeda-estudio arreglar --json 2>&1)"
dato arreglar "${arreglo} · $(rpm-ostree kargs 2>/dev/null | tr ' ' '\n' | grep -c '^andromeda.prueba=1$') · $(ANDROMEDA_KARGS=/run/falta.toml andromeda-estudio revisar --json 2>/dev/null | jq -r '.puntos[0] | .texto + " [" + .arreglo + "]"')"

# («is not an Item» lo dice Plasma de los botones de la barra que abren nuestro globo, a propósito: ver Globo.qml.)
journalctl -b -q --no-pager _UID="${uid}" -o cat 2>/dev/null | grep -E 'org\.andromeda\.(estudio|suena|escenario|tono|actualizar|agujero|ecos|cabinas)|andromeda-(estudio|suena|escenario|afinado|actualizar|agujero|ecos|cabina|cubo|cara|consola)|caras/|(estudio|escenario)\.json|(suena|pulso|prestado).*\.py' |
    grep -vE '^(Starting|Started|Stopping|Stopped|Deactivated) |SIGKILL|status=9/KILL|Failed with result .signal|fullRepresentation of .* is not an Item' | sort | uniq -c | head -n 20 | while read -r renglon; do dato registro "${renglon}"; done
dato avc "$(journalctl -b -q --no-pager -o cat --grep='avc:.*denied' 2>/dev/null | grep -E 'comm="(andromeda|bootc|ostree|skopeo|pipewire|wireplumber|pw-|guitarix|ardour|cyclictest)|cpu_dma_latency' | head -n 3 | tr '\n' ' ')"
# Todo lo que SELinux detuvo en este arranque, junto por programa, para revisarlo a mano.
journalctl -b -q --no-pager -o cat --grep='avc: +denied' 2>/dev/null |
    sed -nE 's/.*denied +\{ ([^}]+) \} for +(pid=[0-9]+ )?(.*) scontext=[^:]*:[^:]*:([^: ]+)[^ ]* tcontext=[^:]*:[^:]*:([^: ]+)[^ ]* tclass=([a-z0-9_]+)( permissive=([01]))?.*/{ \1 } \4 → \5 : \6 \8 | \3/p' |
    sed -E 's/ (ino|dev)=[^ ]+//g; s/(audit\([^)]*\)|pid=[0-9]+)//g' | sort | uniq -c | sort -rn | head -n 40 | while read -r renglon; do dato selinux "${renglon:0:330}"; done

# En un equipo que no es una Mac, sus controladores ni se asoman.
dato sin_mac "$(systemctl show -P ConditionResult andromeda-mac.service) $(cut -d' ' -f1 /proc/modules | grep -cE '^(t2|apple_t2|snd_apple_t2)')"
if [[ -x /usr/libexec/andromeda-mac-controladores ]]; then
    # Con una palabra más en la entrada con la que arrancó, y sin versión nueva de por medio, para que
    # después se pueda volver atrás.
    # Primero se quita lo que dejó pendiente «arreglar»: si no, el equipo arrancaría con eso.
    rpm-ostree cleanup -p >/dev/null 2>&1
    con="$(grep -o 'ostree=[^ ]*' /proc/cmdline)"
    mount -o remount,rw /boot 2>/dev/null
    grep -l -- "${con}" /boot/loader/entries/*.conf | xargs -r sed -i '/^options /s/$/ andromeda.mac=1/'
    mkdir -p "${AJUSTE_MAC%/*}"
    ln -sfn /usr/share/t2-dsp/pipewire/16_1.conf "${AJUSTE_MAC}"
    # Y de paso, que el equipo se apague estando en un escritorio propio con algo abierto.
    como andromeda-cubo "orbita lenta" >/dev/null 2>&1
    espera 60 abierta
    sleep 5
    dato repisa_apaga "$(propia) $(suyas)"
    seguir_en mac
fi

# ── Y se puede volver atrás ──────────────────────────────────────────────────
atras
