#!/usr/bin/bash
# Andromeda Linux — comprobaciones con red dentro del sistema instalado (fase «con-red»
# de iso/test/run-qemu-test.sh). Corre como root en la máquina virtual de prueba y
# escribe su informe por la consola, una línea «phantom: clave=valor» por dato.
#
# Prueba el Modo Phantom de verdad: que viene apagado; que el Navegador Phantom se
# descarga con su firma comprobada; que al activar el modo todo sale por Tor (también
# lo de un usuario normal y los nombres de dominio); que lo que no puede ir por Tor
# queda bloqueado; que sin Tor no sale nada; que pausa las actualizaciones; que el
# navegador abre páginas por el Tor del sistema; y que al apagarlo todo vuelve.
p() { echo "phantom: $*"; }
consulta() { curl -fsS --max-time "${1:-20}" https://check.torproject.org/api/ip 2>/dev/null; }
como_usuario() { runuser -u prueba -- env HOME=/var/home/prueba LANG=es_MX.UTF-8 "$@"; }

# Espera a que la conexión salga por Tor. $1: intentos (de unos 13 s cada uno).
espera_tor() {
    local respuesta=""
    for _ in $(seq 1 "$1"); do
        respuesta="$(consulta 8)"
        grep -q '"IsTor":true' <<<"${respuesta}" && break
        sleep 5
    done
    printf '%s' "${respuesta}"
}

diagnostico() {
    systemctl status --no-pager -l andromeda-phantom.service andromeda-phantom-tor.service 2>&1 |
        tail -n 30 | sed 's/^/phantom: estado: /'
    ss -lntu 2>/dev/null | grep -E ':(9040|9050|9053)\b' | sed 's/^/phantom: puertos: /'
    stat -c '%A %U:%G %C %n' /var/lib/tor /var/lib/tor/andromeda-phantom 2>&1 | sed 's/^/phantom: carpeta: /'
    nft list table inet andromeda_phantom 2>&1 | sed 's/^/phantom: nft: /'
}

echo "=== ANDROMEDA-PRUEBA PHANTOM INICIO ==="
if ! command -v andromeda-phantom >/dev/null; then
    p "instalado=no"
    echo "=== ANDROMEDA-PRUEBA PHANTOM FIN ==="
    exit 0
fi
p "instalado=si"
p "tor_version=$(tor --version 2>/dev/null | head -n 1)"
p "encendido_de_fabrica=$(systemctl is-enabled andromeda-phantom.service 2>/dev/null)"
p "tor_normal=$(systemctl is-enabled tor.service 2>/dev/null)"

# Sin internet no hay nada que probar (la red puede tardar unos segundos en subir).
antes=""
for _ in 1 2 3 4 5 6; do
    antes="$(consulta 20)"
    [[ -n ${antes} ]] && break
    sleep 10
done
p "antes=${antes}"
if [[ -z ${antes} ]]; then
    ip -brief address 2>&1 | sed 's/^/phantom: red: /'
    echo "=== ANDROMEDA-PRUEBA PHANTOM FIN ==="
    exit 0
fi

# Navegador Phantom: descarga, firma e instalación (antes de activar el modo, para
# que la descarga vaya directa y rápida).
como_usuario andromeda-phantom-browser --instalar 2>&1 | sed 's/^/phantom: navegador: /'
p "navegador_version=$(como_usuario andromeda-phantom-browser --version 2>/dev/null)"

# Modo Phantom para todo el sistema.
/usr/libexec/andromeda-phantom-root on 2>&1 | sed 's/^/phantom: activar: /'
p "marca=$([[ -e /run/andromeda-phantom/activo ]] && echo si || echo no)"
p "selinux_tor=$(getsebool tor_bind_all_unreserved_ports 2>/dev/null)"
con_tor="$(espera_tor 36)"
p "con_tor=${con_tor}"
p "servicio=$(systemctl is-active andromeda-phantom.service)"
p "tor_servicio=$(systemctl is-active andromeda-phantom-tor.service)"
p "tor_dominio=$(ps -eo label=,comm= 2>/dev/null | awk '$2 == "tor" {print $1; exit}')"
p "reglas=$(nft list table inet andromeda_phantom 2>/dev/null | grep -c redirect)"
journalctl -b -q --no-pager -u andromeda-phantom-tor.service 2>/dev/null |
    grep -E 'Bootstrapped (10|50|100)%|\[warn\]|\[err\]|Could not bind|Permission denied' |
    tail -n 12 | sed 's/^/phantom: tor: /'
grep -q '"IsTor":true' <<<"${con_tor}" || diagnostico
p "usuario_con_tor=$(como_usuario curl -fsS --max-time 30 https://check.torproject.org/api/ip 2>/dev/null)"
p "nombres=$(getent hosts www.torproject.org | head -n 1)"

# Lo que no puede ir por Tor tiene que quedar bloqueado.
if timeout 8 ping -c 1 -W 3 1.1.1.1 >/dev/null 2>&1; then p "ping=PASA"; else p "ping=bloqueado"; fi
if timeout 6 bash -c 'echo x >/dev/udp/1.1.1.1/123' 2>/dev/null; then p "udp=PASA"; else p "udp=bloqueado"; fi

# Las actualizaciones automáticas no arrancan mientras el modo esté activo.
if systemctl cat uupd.service >/dev/null 2>&1; then
    systemctl start --no-block uupd.service 2>/dev/null
    sleep 3
    p "actualizaciones=$(systemctl show -p ConditionResult --value uupd.service) $(systemctl is-active uupd.service)"
    systemctl stop --no-block uupd.service 2>/dev/null || true
fi

# Sin Tor no sale nada: con el modo activo y Tor detenido, las conexiones fallan en
# lugar de salir con la dirección IP real.
systemctl stop andromeda-phantom-tor.service
if curl -fsS --max-time 15 -o /dev/null https://check.torproject.org/api/ip 2>/dev/null; then
    p "sin_tor=PASA"
else
    p "sin_tor=bloqueado"
fi
systemctl start andromeda-phantom-tor.service
p "de_nuevo=$(espera_tor 24)"

# El Navegador Phantom, sin ventana, usando el Tor del sistema (como lo abre
# andromeda-phantom-browser con el modo activo): captura de la página del Proyecto
# Tor que dice si el navegador usa Tor.
navegador=/var/home/prueba/.local/share/andromeda-phantom/tor-browser/Browser/start-tor-browser
if [[ -x ${navegador} ]]; then
    rm -f /tmp/phantom-navegador.png
    como_usuario env TOR_PROVIDER=none TOR_SKIP_LAUNCH=1 TOR_SOCKS_HOST=127.0.0.1 TOR_SOCKS_PORT=9050 \
        timeout 180 "${navegador}" --headless --window-size=1000,700 \
        --screenshot /tmp/phantom-navegador.png https://check.torproject.org/ >/dev/null 2>&1
    if [[ -s /tmp/phantom-navegador.png ]]; then
        p "navegador_captura=$(stat -c %s /tmp/phantom-navegador.png)"
        echo "CAPTURA-INVITADO-INICIO 06-navegador-phantom.png"
        base64 -w 120 /tmp/phantom-navegador.png
        echo "CAPTURA-INVITADO-FIN"
    else
        p "navegador_captura=ninguna"
    fi
fi

# Apagado: sin reglas, sin el Tor del modo y con la conexión normal de vuelta.
/usr/libexec/andromeda-phantom-root off 2>&1 | sed 's/^/phantom: apagar: /'
p "reglas_despues=$(nft list tables 2>/dev/null | grep -c andromeda_phantom)"
p "tor_despues=$(systemctl is-active andromeda-phantom-tor.service)"
p "marca_despues=$([[ -e /run/andromeda-phantom/activo ]] && echo si || echo no)"
despues=""
for _ in $(seq 1 6); do
    despues="$(consulta 10)"
    [[ -n ${despues} ]] && break
    sleep 5
done
p "despues=${despues}"
# Avisos de SELinux del Modo Phantom (solo los del registro de auditoría).
journalctl -b -q --no-pager _TRANSPORT=audit -o cat --grep='avc:.*denied' 2>/dev/null |
    grep -E 'tor_|comm="(tor|nft|setsebool|restorecon|install|andromeda-phantom[^"]*)"' |
    tail -n 8 | sed 's/^/phantom: avc: /'
echo "=== ANDROMEDA-PRUEBA PHANTOM FIN ==="
