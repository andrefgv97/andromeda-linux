// Los aviones de la torre de Cabinas: que cada paso empiece donde acabó el otro, sin brincos ni aviones bajo tierra.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const RAIZ = process.env.ANDROMEDA_RAIZ ?? new URL("../../system_files", import.meta.url).pathname;
const CODIGO = readFileSync(`${RAIZ}/usr/share/andromeda/caras/torre/vuelo.js`, "utf8").replace(/^\.pragma.*$/m, "");
const V = vm.createContext({ Math });
vm.runInContext(`${CODIGO}\nthis.V = { nuevo, avanza, pose, ida, sube, baja, regresa, espera, PARADO, PUERTAS };`, V);
const { nuevo, avanza, pose, ida, sube, baja, regresa, espera, PARADO, PUERTAS } = V.V;

const lejos = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const vira = (a, b) => Math.abs(Math.atan2(Math.sin(b.rumbo - a.rumbo), Math.cos(b.rumbo - a.rumbo)));

function vuela(a, quiere, hasta, cada = 1 / 30) {
    let antes = pose(a), t = 0;
    while (a.paso !== hasta) {
        avanza(a, quiere, cada);
        const p = pose(a);
        for (const [clave, v] of Object.entries(p)) assert.ok(Number.isFinite(v), `${clave} en ${a.paso}`);
        assert.ok(lejos(antes, p) < 600 * cada + 0.5, `brincó ${lejos(antes, p).toFixed(1)} m en ${a.paso} (${a.t.toFixed(1)} s)`);
        assert.ok(vira(antes, p) < 0.16, `giró ${vira(antes, p).toFixed(2)} de golpe en ${a.paso} (${a.t.toFixed(1)} s)`);
        assert.ok(p.y >= PARADO - 1e-6, `bajo tierra en ${a.paso}`);
        assert.ok(p.faros >= 0 && p.faros <= 1 && p.tren >= 0 && p.tren <= 1);
        antes = p;
        assert.ok((t += cada) < 200, `se quedó en ${a.paso}`);
    }
    return t;
}

for (let i = 0; i < PUERTAS; i++) {
    test(`la puerta ${i + 1}: se asoma, despega, da vueltas y regresa`, () => {
        const a = nuevo(i, "puerta"), casa = pose(a);
        assert.ok(vuela(a, "listo", "listo") < 8);
        for (let k = 0; k < 50; k++) avanza(a, "listo", 0.1);
        assert.equal(a.paso, "listo", "sin quien lo lea, no despega");
        assert.ok(vuela(a, "aire", "aire") < 60);
        for (let k = 0; k < 900; k++) avanza(a, "aire", 0.1);
        assert.equal(a.paso, "aire");
        vuela(a, "puerta", "baja");
        const aterriza = vuela(a, "puerta", "puerta");
        assert.ok(aterriza < 70, `tarda ${aterriza.toFixed(0)} s en aterrizar`);
        assert.ok(lejos(casa, pose(a)) < 0.01);
    });
}

test("si se arrepiente antes de rodar, regresa a su puerta", () => {
    const a = nuevo(3, "listo");
    vuela(a, "puerta", "puerta");
});

test("al abrir la torre, cada quien ya está donde debe", () => {
    assert.equal(nuevo(2, "aire").paso, "aire");
    assert.ok(pose(nuevo(2, "aire")).y > 90);
    assert.equal(pose(nuevo(2, "puerta")).y, PARADO);
});

test("dando vueltas, siempre se le ve por el ventanal", () => {
    // Como lo pone Ventanal.qml en una pantalla de 1920 × 1080, que es donde el vidrio es más bajo.
    for (let i = 0; i < PUERTAS; i++) {
        for (let t = 0; t < 40; t += 0.5) {
            const p = espera(i, t), x = 960 + 1251 * p.x / p.z, y = 141 + 1251 * (34 - p.y) / p.z;
            assert.ok(x > 40 && x < 1880 && y > 20 && y < 120, `la puerta ${i + 1} se sale: ${x.toFixed(0)}, ${y.toFixed(0)}`);
        }
    }
});

test("aterriza en la pista, no antes", () => {
    const r = baja(0), toca = r.p.find((p) => p[1] <= PARADO + 0.01);
    const s = (toca[0] + 215) * 0.5736 + (toca[2] - 330) * 0.8192;
    assert.ok(s > 100 && s < 1400, `tocó a los ${s.toFixed(0)} m`);
    assert.ok(ida(5).dura > 2 && sube(0).dura > 20 && regresa(0).dura > 2);
});
