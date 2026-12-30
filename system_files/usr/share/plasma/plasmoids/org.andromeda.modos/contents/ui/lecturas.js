/*
    Lo que marca el reloj del tablero. Cada modo mide lo suyo:

      normal    el procesador, y su temperatura
      eco       cuánto gasta el equipo (con batería), o el procesador si trae su medidor; si no hay ninguno, a qué
                velocidad va
      ia        la memoria libre, como el tanque de la gasolina
      juegos    la gráfica, y su temperatura
      estudio   la carga de audio, la misma del rack

    orden(modo) es lo que hay que leer del núcleo: puros archivos de /proc y /sys, sin abrir un programa por cada uno
    (solo NVIDIA necesita el suyo). leer() lo convierte en lo que enseña el reloj:

      { valor: de 0 a 1, cifra, unidad, rotulo: [es, en], pie: [es, en], escala: [números], memoria: para la próxima vez }

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

.pragma library

const GIB = 1048576;                             // en kB, como lo dice /proc/meminfo

const PROCESADOR = 'read -r x < /proc/stat; echo "$x"; '
    + 'for h in /sys/class/hwmon/hwmon*; do read -r n < "$h/name" || continue; case "$n" in k10temp|zenpower|coretemp|cpu_thermal|cpu-thermal|soc_thermal) read -r g < "$h/temp1_input" && echo "grados $g"; break;; esac; done; ';

const ORDENES = {
    normal: PROCESADOR,
    eco: 'read -r x < /proc/stat; echo "$x"; '
        + 'for b in /sys/class/power_supply/*; do read -r n < "$b/type" && [ "$n" = Battery ] || continue; s=; [ -r "$b/scope" ] && read -r s < "$b/scope"; [ "$s" = Device ] && continue; '
        + 'for c in status power_now current_now voltage_now energy_now charge_now; do [ -r "$b/$c" ] && read -r n < "$b/$c" && echo "bateria_$c $n"; done; break; done; '
        + 'for h in /sys/class/hwmon/hwmon*; do read -r n < "$h/name" || continue; [ "$n" = amdgpu ] || continue; s=; for l in "$h"/in*_label; do [ -r "$l" ] && read -r n < "$l" && [ "$n" = vddnb ] && s=si; done; [ "$s" ] || continue; '
        + 'for c in power1_average power1_input; do [ -r "$h/$c" ] && read -r n < "$h/$c" && echo "chip $n" && break; done; break; done; '
        + 'for p in /sys/devices/system/cpu/cpufreq/policy*; do read -r n < "$p/scaling_cur_freq" && read -r s < "$p/cpuinfo_max_freq" && echo "velocidad $n $s"; done; ',
    ia: 'while read -r n v _; do case "$n" in MemTotal:|MemAvailable:|GPUReclaim:) echo "$n $v";; esac; done < /proc/meminfo; ',
    juegos: 'for d in /sys/class/drm/card[0-9]*/device; do [ -r "$d/gpu_busy_percent" ] && read -r n < "$d/gpu_busy_percent" || continue; g=; for h in "$d"/hwmon/hwmon*; do [ -r "$h/temp1_input" ] && read -r g < "$h/temp1_input"; done; echo "grafica $n $g"; done; '
        + '[ -e /proc/driver/nvidia/version ] && nvidia-smi --query-gpu=utilization.gpu,temperature.gpu --format=csv,noheader,nounits | while IFS=", " read -r n g _; do echo "grafica $n ${g}000"; done; ' + PROCESADOR,
    estudio: 'cat "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/andromeda/estudio.json"; ',
};

// El último «true»: que falte un archivo no es una falla.
function orden(modo) {
    return "{ " + ORDENES[modo] + "true; } 2>/dev/null";
}

const CIEN = [0, 20, 40, 60, 80, 100];

function partes(salida) {
    const datos = {};
    for (const renglon of String(salida || "").split("\n")) {
        const [clave, ...valores] = renglon.trim().split(/\s+/);
        if (clave) {
            (datos[clave] = datos[clave] || []).push(valores);
        }
    }
    return datos;
}

function numero(datos, clave) {
    const n = datos[clave] ? Number(datos[clave][0][0]) : NaN;
    return Number.isFinite(n) ? n : 0;
}

function entre(x, a, b) {
    return Math.max(a, Math.min(b, x));
}

// El trabajo del procesador entre una lectura y otra. La primera vez no hay con qué comparar.
function procesador(datos, memoria) {
    if (!datos.cpu) {
        return null;
    }
    const n = datos.cpu[0].slice(0, 8).map(Number);              // user nice system idle iowait irq softirq steal
    const total = n.reduce((a, b) => a + b, 0), quieto = n[3] + n[4];
    const antes = memoria.cpu;
    memoria.cpu = { total: total, quieto: quieto };
    if (!antes || total <= antes.total) {
        return memoria.uso === undefined ? 0 : memoria.uso;
    }
    memoria.uso = entre(1 - (quieto - antes.quieto) / (total - antes.total), 0, 1);
    return memoria.uso;
}

function grados(miligrados) {
    return miligrados > 1000 ? Math.round(miligrados / 1000) + " °C" : "";
}

function deProcesador(datos, memoria) {
    const uso = procesador(datos, memoria) || 0, calor = grados(numero(datos, "grados"));
    return { valor: uso, cifra: String(Math.round(100 * uso)), unidad: "%", rotulo: ["PROCESADOR", "PROCESSOR"], pie: [calor, calor], escala: CIEN };
}

// La escala crece cuando hace falta y no se encoge a cada momento: la aguja saltaría sin que nada haya cambiado.
function tope(lista, valor, memoria) {
    const hace = lista.find((t) => valor <= t * 0.94) || lista[lista.length - 1];
    memoria.tope = Math.max(memoria.tope || 0, hace);
    return memoria.tope;
}

function cuartos(maximo) {
    return [0, 1, 2, 3, 4].map((i) => Math.round(maximo * i / 4 * 10) / 10);
}

function deGasto(vatios, rotulo, pie, memoria) {
    const maximo = tope([20, 40, 80, 120, 200, 400, 800], vatios, memoria);
    return { valor: entre(vatios / maximo, 0, 1), cifra: vatios < 10 ? vatios.toFixed(1) : String(Math.round(vatios)), unidad: "W", rotulo: rotulo, pie: pie, escala: cuartos(maximo) };
}

function deEco(datos, memoria) {
    const uso = procesador(datos, memoria) || 0;
    const estado = datos.bateria_status ? datos.bateria_status[0][0] : "";
    const voltios = numero(datos, "bateria_voltage_now") / 1e6;
    const vatios = Math.abs(numero(datos, "bateria_power_now") / 1e6 || numero(datos, "bateria_current_now") / 1e6 * voltios);
    if (estado === "Discharging" && vatios > 0.2) {
        const quedan = numero(datos, "bateria_energy_now") / 1e6 || numero(datos, "bateria_charge_now") / 1e6 * voltios;
        const minutos = Math.round(60 * quedan / vatios);
        const dura = minutos > 0 && minutos < 6000 ? (minutos >= 60 ? Math.floor(minutos / 60) + " h " + (minutos % 60) + " min" : minutos + " min") : "";
        return deGasto(vatios, ["CONSUMO", "POWER USE"], [dura && "quedan " + dura, dura && dura + " left"], memoria);
    }
    const chip = numero(datos, "chip") / 1e6;
    if (chip > 0) {
        return deGasto(chip, ["CONSUMO DEL CHIP", "CHIP POWER"], ["", ""], memoria);
    }
    if (datos.velocidad) {
        const giga = datos.velocidad.map((v) => v.map((n) => Number(n) / 1e6));
        const va = giga.reduce((a, v) => a + v[0], 0) / giga.length, puede = Math.max(...giga.map((v) => v[1]));
        const maximo = [2, 4, 6, 8].find((t) => puede <= t) || 8;
        return { valor: entre(va / maximo, 0, 1), cifra: va.toFixed(1), unidad: "GHz", rotulo: ["VELOCIDAD", "CLOCK SPEED"], pie: ["", ""], escala: cuartos(maximo) };
    }
    return { valor: uso, cifra: String(Math.round(100 * uso)), unidad: "%", rotulo: ["PROCESADOR", "PROCESSOR"], pie: ["", ""], escala: [0, 25, 50, 75, 100] };
}

function deMemoria(datos) {
    // GPUReclaim: lo que la gráfica integrada acaba de soltar. El núcleo lo devuelve en cuanto hace falta.
    const total = numero(datos, "MemTotal:") / GIB, libre = (numero(datos, "MemAvailable:") + numero(datos, "GPUReclaim:")) / GIB;
    const tanque = Math.max(4, Math.ceil(total / 4) * 4);
    return { valor: entre(libre / tanque, 0, 1), cifra: libre.toFixed(1), unidad: "GB", rotulo: ["MEMORIA LIBRE", "FREE MEMORY"], pie: total ? ["de " + total.toFixed(1), "of " + total.toFixed(1)] : ["", ""], escala: cuartos(tanque) };
}

function deGrafica(datos, memoria) {
    const lista = (datos.grafica || []).map((v) => ({ uso: Number(v[0]), calor: Number(v[1]) || 0 })).filter((g) => Number.isFinite(g.uso));
    if (!lista.length) {
        return deProcesador(datos, memoria);                     // las de Intel no dicen cuánto trabajan
    }
    procesador(datos, memoria);
    const g = lista.reduce((a, b) => b.uso > a.uso ? b : a), calor = grados(g.calor);
    return { valor: entre(g.uso / 100, 0, 1), cifra: String(Math.round(g.uso)), unidad: "%", rotulo: ["GRÁFICA", "GRAPHICS"], pie: [calor, calor], escala: CIEN };
}

function deAudio(salida) {
    let e = {};
    try {
        e = JSON.parse(salida) || {};
    } catch (error) {
        // Se está encendiendo, o el archivo se leyó a medias.
    }
    const carga = entre(Number(e.carga) || 0, 0, 100), cortes = Number(e.cortes) || 0;
    return { valor: carga / 100, cifra: String(Math.round(carga)), unidad: "%", rotulo: ["CARGA DE AUDIO", "AUDIO LOAD"], pie: cortes === 0 ? ["sin cortes", "no dropouts"] : cortes === 1 ? ["1 corte", "1 dropout"] : [cortes + " cortes", cortes + " dropouts"], escala: CIEN };
}

function leer(modo, salida, antes) {
    const memoria = Object.assign({}, antes || {});
    const datos = partes(salida);
    const l = modo === "eco" ? deEco(datos, memoria) : modo === "ia" ? deMemoria(datos) : modo === "juegos" ? deGrafica(datos, memoria) : modo === "estudio" ? deAudio(salida) : deProcesador(datos, memoria);
    l.memoria = memoria;
    return l;
}

// El perfil de render comparte posición con Edición. Los cinco primeros focos y las marcas de
// sus topes están grabados en el tablero. Los dos nuevos se quedan por encima de los testigos.
const POSICIONES = ["normal", "eco", "ia", "juegos", "estudio", "creacion", "equilibrio"];
const GRADOS = [-80, -40, 0, 40, 80, 112, 144];

function modos() {
    return POSICIONES;
}

function posicion(modo) {
    return modo === "render" ? "creacion" : modo;
}

function gradosDe(indice) {
    return GRADOS[indice];
}

// Posición continua de la mano. Los tramos finales son de 32 grados.
function giro(grados) {
    const ultimo = GRADOS.length - 1;
    const g = entre(grados, GRADOS[0], GRADOS[ultimo]);
    const i = Math.max(1, GRADOS.findIndex((limite) => g <= limite));
    const paso = GRADOS[i] - GRADOS[i - 1], d = (g - GRADOS[i - 1]) / paso;
    const cerca = d >= 0.5 ? i : i - 1;
    const resto = d >= 0.5 ? d - 1 : d;
    return { tope: cerca, angulo: GRADOS[cerca] + paso * 0.5 * Math.sign(resto) * Math.pow(Math.abs(2 * resto), 1.9) };
}

function tareasConCambio(tareas, clave) {
    const orden = ["ia", "3d", "musica", "juegos"];
    const nuevas = orden.filter((t) => tareas.includes(t) !== (t === clave));
    return nuevas.length && orden.includes(clave) ? nuevas : null;
}

// La CLI entrega bytes. La GTT comparte memoria del sistema y nunca se suma a la RAM.
function medida(cantidad, total) {
    if (!Number.isSafeInteger(total) || total <= 0 || !Number.isSafeInteger(cantidad) || cantidad < 0 || cantidad > total) {
        return null;
    }
    return { cantidad: cantidad / 1073741824, total: total / 1073741824, fraccion: cantidad / total };
}

function disponible(datos) {
    const ram = medida(datos.disponible, datos.total);
    if (!ram) {
        return null;
    }
    const tope = Math.ceil(ram.total / 4) * 4;
    return { valor: ram.cantidad / tope, cifra: ram.cantidad.toFixed(1), unidad: "GiB",
        rotulo: ["RAM DISPONIBLE", "AVAILABLE RAM"], pie: ["de " + ram.total.toFixed(1), "of " + ram.total.toFixed(1)], escala: cuartos(tope) };
}
