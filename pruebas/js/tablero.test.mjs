// El reloj del tablero de los Modos: que lea bien cada equipo (laptop, chip AMD, tarjeta aparte, NVIDIA o nada de eso) y
// que la cuenta salga. Las órdenes se corren de verdad, contra un equipo de mentira hecho de archivos.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import test from "node:test";
import vm from "node:vm";

const RAIZ = process.env.ANDROMEDA_RAIZ ?? new URL("../../system_files", import.meta.url).pathname;
const CODIGO = readFileSync(`${RAIZ}/usr/share/plasma/plasmoids/org.andromeda.modos/contents/ui/lecturas.js`, "utf8").replace(/^\.pragma.*$/m, "");
const m = vm.createContext({});
vm.runInContext(`${CODIGO}\nthis.orden = orden; this.leer = leer;`, m);
const MODOS = ["normal", "eco", "ia", "juegos", "estudio"];
const igual = (a, b) => assert.deepEqual(JSON.parse(JSON.stringify(a)), b);

/** Un equipo hecho de archivos: {"sys/class/…": "lo que dice"}. Contesta lo que daría la orden de un modo en él. */
function equipo(archivos, entorno = {}) {
    const base = mkdtempSync(join(tmpdir(), "tablero-"));
    for (const [ruta, dice] of Object.entries(archivos)) {
        mkdirSync(dirname(join(base, ruta)), { recursive: true });
        writeFileSync(join(base, ruta), `${dice}\n`);
    }
    test.after(() => rmSync(base, { recursive: true, force: true }));
    return (modo) => execFileSync("sh", ["-c", m.orden(modo).replaceAll("/sys/", `${base}/sys/`).replaceAll("/proc/", `${base}/proc/`)], { encoding: "utf8", env: { PATH: process.env.PATH, XDG_RUNTIME_DIR: `${base}/run`, ...entorno } });
}
const STAT = { "proc/stat": "cpu  100 0 100 800 0 0 0 0 0 0" };
const LEE = (dice, modo, antes) => m.leer(modo, dice(modo), antes);

test("en cualquier equipo contesta algo que el reloj puede enseñar, aunque falten todos los archivos", () => {
    for (const dice of [equipo({}), equipo(STAT)]) {
        for (const modo of MODOS) {
            const l = LEE(dice, modo);
            assert.ok(l.valor >= 0 && l.valor <= 1 && Number.isFinite(l.valor), modo);
            assert.ok(l.cifra !== "" && !/NaN|undefined|Infinity/.test(JSON.stringify(l)), `${modo}: ${JSON.stringify(l)}`);
            assert.equal(l.rotulo.length, 2);
            assert.equal(l.pie.length, 2);
            assert.ok(l.escala.every((n, i) => Number.isFinite(n) && (i === 0 || n > l.escala[i - 1])), `${modo}: ${l.escala}`);
        }
    }
});

test("el trabajo del procesador es el de entre dos lecturas, no el de toda la vida", () => {
    const uno = m.leer("normal", "cpu  100 0 100 800 0 0 0 0 0 0\ngrados 47250");
    assert.equal(uno.cifra, "0");
    igual(uno.pie, ["47 °C", "47 °C"]);
    const dos = m.leer("normal", "cpu  160 0 100 840 0 0 0 0 0 0", uno.memoria);
    assert.equal(dos.cifra, "60");
    assert.equal(m.leer("normal", "cpu  160 0 100 840 0 0 0 0 0 0", dos.memoria).cifra, "60");        // sin nada nuevo, lo de antes
});

test("la temperatura sale del sensor del procesador, no del primero que haya", () => {
    const dice = equipo({ ...STAT, "sys/class/hwmon/hwmon0/name": "nvme", "sys/class/hwmon/hwmon0/temp1_input": "31000", "sys/class/hwmon/hwmon1/name": "k10temp", "sys/class/hwmon/hwmon1/temp1_input": "52400" });
    igual(LEE(dice, "normal").pie, ["52 °C", "52 °C"]);
});

test("eco, con batería: cuánto gasta y cuánto le queda; la del ratón no cuenta", () => {
    const dice = equipo({
        ...STAT,
        "sys/class/power_supply/AC/type": "Mains",
        "sys/class/power_supply/AAA/type": "Battery", "sys/class/power_supply/AAA/scope": "Device", "sys/class/power_supply/AAA/status": "Discharging", "sys/class/power_supply/AAA/power_now": "90000000",
        "sys/class/power_supply/BAT0/type": "Battery", "sys/class/power_supply/BAT0/status": "Discharging", "sys/class/power_supply/BAT0/power_now": "7400000", "sys/class/power_supply/BAT0/energy_now": "37000000",
    });
    const l = LEE(dice, "eco");
    igual([l.cifra, l.unidad, l.pie, l.escala], ["7.4", "W", ["quedan 5 h 0 min", "5 h 0 min left"], [0, 5, 10, 15, 20]]);
    // La que solo dice corriente y voltaje.
    const otra = m.leer("eco", "cpu 1 0 0 1\nbateria_status Discharging\nbateria_current_now 1500000\nbateria_voltage_now 12000000\nbateria_charge_now 750000");
    igual([otra.cifra, otra.pie[0]], ["18", "quedan 30 min"]);
});

test("eco, enchufado: el medidor del chip AMD, y una tarjeta aparte no se hace pasar por él", () => {
    const tarjeta = { "sys/class/hwmon/hwmon2/name": "amdgpu", "sys/class/hwmon/hwmon2/in0_label": "vddgfx", "sys/class/hwmon/hwmon2/power1_average": "35000000" };
    const chip = { "sys/class/hwmon/hwmon3/name": "amdgpu", "sys/class/hwmon/hwmon3/in0_label": "vddgfx", "sys/class/hwmon/hwmon3/in1_label": "vddnb", "sys/class/hwmon/hwmon3/power1_input": "11000000" };
    const ritmo = { "sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq": "1400000", "sys/devices/system/cpu/cpufreq/policy0/cpuinfo_max_freq": "4900000", "sys/devices/system/cpu/cpufreq/policy1/scaling_cur_freq": "2000000", "sys/devices/system/cpu/cpufreq/policy1/cpuinfo_max_freq": "4900000" };
    const con = LEE(equipo({ ...STAT, ...tarjeta, ...chip, ...ritmo }), "eco");
    igual([con.cifra, con.unidad, con.rotulo[0]], ["11", "W", "CONSUMO DEL CHIP"]);
    const sin = LEE(equipo({ ...STAT, ...tarjeta, ...ritmo }), "eco");
    igual([sin.cifra, sin.unidad, sin.escala], ["1.7", "GHz", [0, 1.5, 3, 4.5, 6]]);
    assert.equal(LEE(equipo(STAT), "eco").unidad, "%");
});

test("la escala de los vatios crece cuando hace falta y no se encoge a media lectura", () => {
    const gasta = (w, antes) => m.leer("eco", `cpu 1 0 0 1\nchip ${w * 1e6}`, antes);
    const uno = gasta(12), dos = gasta(39, uno.memoria), tres = gasta(12, dos.memoria);
    igual([uno.escala.at(-1), dos.escala.at(-1), tres.escala.at(-1)], [20, 80, 80]);
    assert.ok(tres.valor < uno.valor);
});

test("ia: la memoria libre, sobre un tanque del tamaño del equipo", () => {
    const l = LEE(equipo({ "proc/meminfo": "MemTotal:       29360128 kB\nMemFree:         1000000 kB\nMemAvailable:   26214400 kB" }), "ia");
    igual([l.cifra, l.unidad, l.pie, l.escala], ["25.0", "GB", ["de 28.0", "of 28.0"], [0, 7, 14, 21, 28]]);
    // Lo que la gráfica integrada soltó y el núcleo todavía guarda aparte también está libre.
    const suelta = LEE(equipo({ "proc/meminfo": "MemTotal:       29360128 kB\nMemAvailable:   16777216 kB\nGPUActive:        102400 kB\nGPUReclaim:      9437184 kB" }), "ia");
    assert.equal(suelta.cifra, "25.0");
});

test("juegos: la gráfica que más trabaja, sea AMD o NVIDIA; sin medidor, el procesador", () => {
    const dos = LEE(equipo({ ...STAT, "sys/class/drm/card0/device/gpu_busy_percent": "3", "sys/class/drm/card1/device/gpu_busy_percent": "88", "sys/class/drm/card1/device/hwmon/hwmon5/temp1_input": "71000" }), "juegos");
    igual([dos.cifra, dos.rotulo[0], dos.pie[0]], ["88", "GRÁFICA", "71 °C"]);
    const falso = mkdtempSync(join(tmpdir(), "nvidia-"));
    writeFileSync(join(falso, "nvidia-smi"), "#!/bin/sh\necho '41, 63'\n", { mode: 0o755 });
    const nvidia = LEE(equipo({ ...STAT, "proc/driver/nvidia/version": "NVRM" }, { PATH: `${falso}:${process.env.PATH}` }), "juegos");
    rmSync(falso, { recursive: true });
    igual([nvidia.cifra, nvidia.pie[0]], ["41", "63 °C"]);
    assert.equal(LEE(equipo(STAT), "juegos").rotulo[0], "PROCESADOR");
});

test("estudio: la carga y los cortes del rack, y un archivo a medias no lo tumba", () => {
    igual(m.leer("estudio", '{"carga": 23.4, "cortes": 0}').pie, ["sin cortes", "no dropouts"]);
    igual(m.leer("estudio", '{"carga": 23.4, "cortes": 1}').pie, ["1 corte", "1 dropout"]);
    igual(m.leer("estudio", '{"carga": 140, "cortes": 3}').pie, ["3 cortes", "3 dropouts"]);
    assert.equal(m.leer("estudio", '{"carga": 14').cifra, "0");
});

test("la perilla conserva los cinco focos y ofrece dos topes nuevos sin confundir Render con Equilibrio", () => {
    igual(m.modos(), [...MODOS, "creacion", "equilibrio"]);
    assert.equal(m.posicion("render"), "creacion");
    for (const [i, modo] of m.modos().entries()) {
        assert.equal(m.posicion(modo), modo);
        const grados = m.gradosDe(i);
        if (i < 5) assert.equal(grados, -80 + i * 40);
        igual(m.giro(grados), { tope: i, angulo: grados });
    }
    igual([-150, 95, 97, 127, 129, 175].map((g) => m.giro(g).tope), [0, 4, 5, 5, 6, 6]);
    let anterior = -80;
    for (let g = -90; g < 160; g++) {
        const actual = m.giro(g).angulo;
        assert.ok(actual >= anterior && actual <= 144);
        anterior = actual;
    }
});

test("Equilibrio sustituye el conjunto al alternar cada tarea y conserva al menos una", () => {
    const inicial = ["ia", "3d", "musica"];
    const todas = m.tareasConCambio(inicial, "juegos");
    igual(todas, ["ia", "3d", "musica", "juegos"]);
    igual(m.tareasConCambio(todas, "juegos"), inicial);
    igual(m.tareasConCambio(inicial, "3d"), ["ia", "musica"]);
    igual(m.tareasConCambio(["musica"], "ia"), ["ia", "musica"]);
    assert.equal(m.tareasConCambio(["3d"], "3d"), null);
    assert.equal(m.tareasConCambio(inicial, "otra"), null);
    igual(inicial, ["ia", "3d", "musica"]);
});

test("3D y Equilibrio muestran la RAM disponible sin sumar la GTT ni inventar lecturas", () => {
    const gib = 2 ** 30;
    const datos = { total: 30 * gib, disponible: 12.5 * gib, gtt_total: 15 * gib, gtt_usada: 9 * gib };
    const l = m.disponible(datos);
    igual([l.valor, l.cifra, l.unidad, l.escala, l.pie], [12.5 / 32, "12.5", "GiB", [0, 8, 16, 24, 32], ["de 30.0", "of 30.0"]]);
    igual(m.medida(datos.gtt_usada, datos.gtt_total), { cantidad: 9, total: 15, fraccion: 0.6 });
    assert.equal(m.disponible({ total: gib, disponible: 0 }).cifra, "0.0");
    for (const [cantidad, total] of [[null, null], [null, gib], [0, 0], [1, undefined], [-1, gib], [2 * gib, gib], ["1", gib]]) {
        assert.equal(m.medida(cantidad, total), null);
        assert.equal(m.disponible({ disponible: cantidad, total }), null);
    }
});
