// Cómo gira el Cubo: que llegue a la cara que se pidió, que no se quede chueco y que el dedo toque lo que ve.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const RAIZ = process.env.ANDROMEDA_RAIZ ?? new URL("../../system_files", import.meta.url).pathname;
const CODIGO = readFileSync(`${RAIZ}/usr/share/kwin/effects/andromeda_cubo/contents/ui/giro.js`, "utf8").replace(/^\.pragma.*$/m, "");
const V = vm.createContext({ Math });
vm.runInContext(`${CODIGO}\nthis.G = { nuevo, ver, vecina, tomar, mover, soltar, tirar, paso, quieto, falta, matriz, alto, lado, golpea, suave, NORMAL, TAN, anguloDe, caraDePie, dePie, huella };`, V);
const G = V.G;

function espera(e, tope = 3) {
    let t = 0;
    while (!G.quieto(e)) {
        G.paso(e, 1 / 60);
        assert.ok(e.q.every(Number.isFinite), "se volvió loco");
        assert.ok((t += 1 / 60) < tope, `no llegó en ${tope} s`);
    }
    return t;
}
const vista = { x: 500, y: 550, lado: 560, alta: 1080 };

test("las caras opuestas suman siete", () => {
    for (let i = 0; i < 6; i++) assert.ok(G.NORMAL[i].every((n, k) => Math.abs(n + G.NORMAL[5 - i][k]) < 1e-9));
});

test("de cualquier cara llega a cualquier otra, y queda derecha", () => {
    for (let i = 0; i < 6; i++) for (let j = 0; j < 6; j++) {
        const e = G.nuevo(i);
        G.ver(e, j);
        assert.ok(espera(e) < 1.6);
        assert.ok(G.falta(e) < 0.002);
    }
});

test("con las flechas se va y se vuelve", () => {
    for (let i = 0; i < 6; i++) for (const [x, y] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const e = G.nuevo(i), otra = G.vecina(e, x, y);
        assert.ok(otra !== i && otra !== 5 - i, "la de junto no puede ser la de atrás");
    }
    // Cuatro a la derecha dan la vuelta completa.
    const e = G.nuevo(0), van = [];
    for (let k = 0; k < 4; k++) { G.ver(e, G.vecina(e, 1, 0)); van.push(e.cara); }
    assert.deepEqual(van, [1, 5, 4, 0]);
});

test("arrastrar despacio y soltar regresa; con fuerza, cambia", () => {
    let e = G.nuevo(0);
    G.tomar(e);
    for (let k = 0; k < 10; k++) G.mover(e, 4, 0, 1 / 60, 560);
    assert.equal(G.soltar(e, true), 0);
    espera(e);
    e = G.nuevo(0);
    G.tomar(e);
    for (let k = 0; k < 12; k++) G.mover(e, -34, 0, 1 / 60, 560);
    assert.equal(G.soltar(e, false), 1, "hacia la izquierda enseña la de la derecha");
    espera(e);
});

test("la tirada rebota dos veces y cae en la que salió", () => {
    for (let cara = 0; cara < 6; cara++) {
        const e = G.nuevo(0), golpes = [];
        let cayo = false, alto = 0;
        G.tirar(e, cara, [0.3, 0.8, 0.5, 0.2]);
        for (let t = 0; t < 1.3; t += 1 / 60) {
            const p = G.paso(e, 1 / 60);
            if (p.golpe) golpes.push(p.golpe);
            cayo ||= p.cayo === true;
            alto = Math.max(alto, e.alto);
        }
        assert.deepEqual(golpes, [1, 2]);
        assert.ok(cayo && alto > 0.5 && e.alto === 0);
        espera(e);
        assert.equal(e.cara, cara);
    }
});

test("el dedo toca la cara que ve", () => {
    const e = G.nuevo(0);
    assert.equal(G.golpea(e, 480, 560, vista), 0);
    assert.equal(G.golpea(e, 480, 330, vista), 2, "arriba está la 3");
    assert.equal(G.golpea(e, 735, 560, vista), 1, "a la derecha está la 2");
    assert.equal(G.golpea(e, 1500, 560, vista), -1);
});

test("en la repisa, cada cuarto de vuelta enseña otra de las cuatro de pie", () => {
    for (const cara of [0, 1, 4, 5]) {
        assert.equal(G.caraDePie(G.anguloDe(cara)), cara);
        // La que dice que está al frente es la que de veras mira hacia ti.
        const m = G.matriz(G.dePie(G.anguloDe(cara))), vecina = G.nuevo(cara);
        G.matriz(vecina).forEach((n, i) => assert.ok(Math.abs(n - m[i]) < 1e-9, `cara ${cara}`));
    }
    assert.deepEqual([0, 1, 2, 3, 4].map((n) => G.caraDePie(-n * Math.PI / 2)), [0, 1, 5, 4, 0]);
    assert.equal(G.caraDePie(G.anguloDe(2)), 0, "la de arriba no se puede poner al frente sin acostarlo");
});

test("su huella en la tabla cae debajo de él, más ancha que honda", () => {
    for (const a of [0, 0.4, 1.2, 2.9]) {
        const h = G.huella(a, 220, 1080), cx = h.reduce((n, p) => n + p[0] / 4, 0), cy = h.reduce((n, p) => n + p[1] / 4, 0);
        const giro = h.map(([x, y], i) => { const [p, q] = h[(i + 1) % 4]; return (x - cx) * (q - cy) - (p - cx) * (y - cy); });
        assert.ok(giro.every((n) => n > 0) || giro.every((n) => n < 0), "las esquinas van en orden");
        const an = Math.max(...h.map((p) => p[0])) - Math.min(...h.map((p) => p[0])), al = Math.max(...h.map((p) => p[1])) - Math.min(...h.map((p) => p[1]));
        assert.ok(an > al * 1.5 && an < 220 * 1.6, `${an} × ${al}`);
        assert.ok(h.every((p) => p[1] > 0), "está debajo del cubo");
    }
});

test("de cerca, la cara mide lo mismo que la pantalla", () => {
    for (const [an, al] of [[1920, 1080], [2560, 1080], [1280, 1024], [2880, 1800]]) {
        const lado = G.lado(1, al * 0.52, an, al), lejos = al / (lado * G.TAN), porUnidad = lado / 2 * lejos / (lejos + 0.05);
        assert.ok(Math.abs(G.alto(1, lado, al) * 2 * porUnidad - al) < 1e-6);
        assert.ok(0.775 * 2 * porUnidad > an, `en ${an} × ${al} se asoma el marco`);
        assert.equal(G.alto(0, al * 0.52, al), 0.775);
    }
});
