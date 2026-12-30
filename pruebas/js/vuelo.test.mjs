// Las naves de Cabinas: que cada paso empiece donde acabó el otro, sin brincos, sin atravesar el muelle ni sus postes.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const RAIZ = process.env.ANDROMEDA_RAIZ ?? new URL("../../system_files", import.meta.url).pathname;
const CODIGO = readFileSync(`${RAIZ}/usr/share/andromeda/caras/torre/vuelo.js`, "utf8").replace(/^\.pragma.*$/m, "");
const V = vm.createContext({ Math });
vm.runInContext(`${CODIGO}\nthis.V = { nuevo, avanza, pose, ida, sube, baja, regresa, espera, puerta, PARADO, PUERTAS, PRIMERA, SEPARA, FONDO, ORILLA, VOLTEA };`, V);
const { nuevo, avanza, pose, ida, sube, baja, regresa, espera, puerta, PARADO, PUERTAS, PRIMERA, SEPARA, FONDO, ORILLA, VOLTEA } = V.V;

const lejos = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const vira = (a, b) => Math.abs(Math.atan2(Math.sin(b.rumbo - a.rumbo), Math.cos(b.rumbo - a.rumbo)));

function vuela(a, quiere, hasta, cada = 1 / 30) {
    let antes = pose(a), t = 0;
    while (a.paso !== hasta) {
        avanza(a, quiere, cada);
        const p = pose(a);
        for (const [clave, v] of Object.entries(p)) assert.ok(Number.isFinite(v), `${clave} en ${a.paso}`);
        assert.ok(lejos(antes, p) < 400 * cada + 0.2, `brincó ${lejos(antes, p).toFixed(1)} m en ${a.paso} (${a.t.toFixed(1)} s)`);
        assert.ok(vira(antes, p) < 0.16, `giró ${vira(antes, p).toFixed(2)} de golpe en ${a.paso} (${a.t.toFixed(1)} s)`);
        assert.ok(Math.abs(p.motor - antes.motor) < 0.12 && Math.abs(p.patas - antes.patas) < 0.12, `el motor o las patas, de golpe en ${a.paso} (${a.t.toFixed(1)} s)`);
        assert.ok(p.motor >= 0 && p.motor <= 1 && p.patas >= 0 && p.patas <= 1);
        if (p.z < ORILLA + 14) assert.ok(p.y >= PARADO - 1e-6, `atravesó el piso en ${a.paso}`);        // más allá ya no hay piso
        // En la orilla hay postes de catorce metros, y tanques: se pasa por encima. Y al llegar a su lugar ya va derecha.
        if (p.z > ORILLA - 14 && p.z < ORILLA + 6) assert.ok(p.y > 18, `rozó los postes en ${a.paso}: ${p.y.toFixed(1)} m`);
        if (p.z < ORILLA && p.y < 12) assert.ok(Math.abs(p.x - puerta(a.i)) < 1.5 && vira(p, { rumbo: 0 }) < 0.12, `se metió al lugar de otra en ${a.paso}`);
        antes = p;
        assert.ok((t += cada) < 200, `se quedó en ${a.paso}`);
    }
    return t;
}

for (let i = 0; i < PUERTAS; i++) {
    test(`la nave ${i + 1}: se suelta, sale, da vueltas y regresa`, () => {
        const a = nuevo(i, "puerta"), casa = pose(a);
        assert.ok(vuela(a, "listo", "listo") < 8);
        for (let k = 0; k < 50; k++) avanza(a, "listo", 0.1);
        assert.equal(a.paso, "listo", "sin quien lo lea, no sale");
        assert.ok(vuela(a, "aire", "aire") < 40);
        for (let k = 0; k < 900; k++) avanza(a, "aire", 0.1);
        assert.equal(a.paso, "aire");
        assert.ok(vuela(a, "puerta", "baja") < 16);
        const llega = vuela(a, "puerta", "puerta");
        assert.ok(llega < 40, `tarda ${llega.toFixed(0)} s en llegar`);
        assert.ok(lejos(casa, pose(a)) < 0.01);
    });
}

test("si se arrepiente antes de salir, regresa a su lugar", () => {
    const a = nuevo(3, "listo");
    vuela(a, "puerta", "puerta");
});

test("al abrir Cabinas, cada quien ya está donde debe", () => {
    assert.equal(nuevo(2, "aire").paso, "aire");
    assert.ok(pose(nuevo(2, "aire")).z > 900);
    assert.equal(pose(nuevo(2, "puerta")).y, PARADO);
    assert.equal(pose(nuevo(2, "puerta")).motor, 0);
});

test("en su lugar, dando vueltas y de camino, siempre se le ve por el ventanal", () => {
    // Como lo pone Ventanal.qml en una pantalla de 1920 × 1080, que es donde el vidrio es más bajo. El letrero cabe arriba o abajo.
    const ve = (p) => [960 + 1251 * p.x / p.z, 152 + 1251 * (34 - p.y) / p.z];
    for (let i = 0; i < PUERTAS; i++) {
        const [x0, y0] = ve(pose(nuevo(i, "puerta")));
        assert.ok(y0 > 280 && y0 < 330 && x0 > 760 && x0 < 1760, `el lugar ${i + 1} queda fuera: ${x0.toFixed(0)}, ${y0.toFixed(0)}`);
        assert.ok(Math.abs(x0 - 1920 * 0.765) > 60 && Math.abs(x0 - 1920 * 0.235) > 60, `un parteluz tapa el lugar ${i + 1}`);
        for (let t = 0; t < 40; t += 0.5) {
            const [x, y] = ve(espera(i, t));
            assert.ok(x > 40 && x < 1880 && y > 4 && y < 250, `dando vueltas, la nave ${i + 1} se sale: ${x.toFixed(0)}, ${y.toFixed(0)}`);
        }
        for (const [paso, r] of [["sube", sube(i)], ["baja", baja(i)]]) {
            for (let t = 0; t < r.dura; t += 0.25) {
                const [x, y] = ve(pose({ i, paso, t }));
                assert.ok(x > 40 && x < 1880 && y > 0 && y < 330, `en ${paso}, la nave ${i + 1} se sale a los ${t} s: ${x.toFixed(0)}, ${y.toFixed(0)}`);
            }
        }
    }
});

test("frena de cola: se voltea lejos y llega con los motores hacia el muelle", () => {
    for (let i = 0; i < PUERTAS; i++) {
        const r = baja(i), mitad = pose({ i, paso: "baja", t: r.voltea + VOLTEA / 2 }), luego = pose({ i, paso: "baja", t: r.voltea + VOLTEA + 1 });
        assert.ok(r.voltea > 3 && r.voltea < r.dura - 12, `la ${i + 1} se voltea a los ${r.voltea}`);
        assert.ok(mitad.z > 450, "se voltea encima del muelle");
        assert.ok(Math.abs(luego.rumbo) < 0.02 && luego.motor > 0.5, "ya volteada, no frena");
    }
    assert.ok(ida(5).dura > 2 && sube(0).dura > 15 && regresa(0).dura > 2);
    assert.ok(PRIMERA + SEPARA * 5 < 160 && FONDO < ORILLA);
});
