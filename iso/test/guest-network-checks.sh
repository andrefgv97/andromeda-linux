#!/usr/bin/bash
# Andromeda Linux — comprobaciones con red dentro del sistema instalado (fase «con-red»
# de iso/test/run-qemu-test.sh). Corre como root en la máquina virtual de prueba y
# escribe su informe por la consola. Hoy prueba el Modo Phantom de verdad: que Tor
# conecte, que todo salga por Tor, que lo demás se bloquee y que el Navegador Phantom
# se instale con su firma comprobada.
p() { echo "phantom: $*"; }
consulta() { curl -fsS --max-time "${1:-20}" https://check.torproject.org/api/ip 2>/dev/null; }
como_usuario() { runuser -u prueba -- env HOME=/var/home/prueba LANG=es_MX.UTF-8 "$@"; }

echo "=== ANDROMEDA-PRUEBA PHANTOM INICIO ==="
if ! command -v andromeda-phantom >/dev/null; then
    p "instalado=no"
    echo "=== ANDROMEDA-PRUEBA PHANTOM FIN ==="
    exit 0
fi
p "instalado=si"
p "tor=$(tor --version 2>/dev/null | head -n 1)"
p "encendido_de_fabrica=$(systemctl is-enabled andromeda-phantom.service 2>/dev/null) tor_normal=$(systemctl is-enabled tor.service 2>/dev/null)"
p "antes=$(consulta)"

# Navegador Phantom: descarga, firma e instalación (antes de activar el modo, para
# que la descarga vaya directa y rápida).
if como_usuario andromeda-phantom-browser --instalar 2>&1 | sed 's/^/phantom: navegador: /'; then
    p "navegador_version=$(como_usuario andromeda-phantom-browser --version 2>/dev/null)"
fi

# Modo Phantom del sistema.
/usr/libexec/andromeda-phantom-root on 2>&1 | sed 's/^/phantom: activar: /'
p "servicio=$(systemctl is-active andromeda-phantom.service) tor_servicio=$(systemctl is-active andromeda-phantom-tor.service)"
p "reglas=$(nft list table inet andromeda_phantom 2>/dev/null | grep -c redirect)"
p "marca=$([[ -e /run/andromeda-phantom/activo ]] && echo si || echo no)"
respuesta=""
for _ in $(seq 1 36); do
    respuesta="$(consulta 8)"
    if grep -q '"IsTor":true' <<<"${respuesta}"; then
        break
    fi
    sleep 5
done
p "con_tor=${respuesta}"
journalctl -b -q --no-pager -u andromeda-phantom-tor.service 2>/dev/null |
    grep -E 'Bootstrapped (10|50|100)%|\[warn\]|\[err\]|Opening|Could not bind|Permission denied' | tail -n 12 | sed 's/^/phantom: tor: /'
p "usuario_con_tor=$(como_usuario curl -fsS --max-time 30 https://check.torproject.org/api/ip 2>/dev/null)"
p "nombres=$(getent hosts www.torproject.org | head -n 1)"

# Lo que no puede ir por Tor tiene que quedar bloqueado.
if timeout 8 ping -c 1 -W 3 1.1.1.1 >/dev/null 2>&1; then p "ping=PASA"; else p "ping=bloqueado"; fi
if timeout 6 bash -c 'echo x >/dev/udp/1.1.1.1/123' 2>/dev/null; then p "udp=PASA"; else p "udp=bloqueado"; fi
p "actualizaciones=$(systemctl show -p ConditionResult --value uupd.service rpm-ostreed-automatic.service 2>/dev/null | tr '\n' ' ')"

# El Navegador Phantom, sin ventana, usando el Tor del sistema: captura de la página
# del Proyecto Tor que dice si se está usando Tor.
navegador=/var/home/prueba/.local/share/andromeda-phantom/tor-browser/Browser/start-tor-browser
if [[ -x "${navegador}" ]]; then
    rm -f /tmp/phantom-navegador.png
    como_usuario env TOR_PROVIDER=none TOR_SKIP_LAUNCH=1 TOR_SOCKS_HOST=127.0.0.1 TOR_SOCKS_PORT=9050 \
        timeout 150 "${navegador}" --headless --window-size=1000,700 \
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

/usr/libexec/andromeda-phantom-root off 2>&1 | sed 's/^/phantom: apagar: /'
p "reglas_despues=$(nft list tables 2>/dev/null | grep -c andromeda_phantom)"
despues=""
for _ in $(seq 1 6); do
    despues="$(consulta 10)"
    [[ -n "${despues}" ]] && break
    sleep 5
done
p "despues=${despues}"
journalctl -b -q --no-pager --grep='avc:.*denied' 2>/dev/null | grep -E 'tor|nft|setsebool|andromeda' | tail -n 8 | sed 's/^/phantom: avc: /'
echo "=== ANDROMEDA-PRUEBA PHANTOM FIN ==="
