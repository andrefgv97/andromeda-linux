// Cómo gira el Cubo: que llegue a la cara que se pidió, que no se quede chueco y que el dedo toque lo que ve.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const RAIZ = process.env.ANDROMEDA_RAIZ ?? new URL("../../system_files", import.meta.url).pathname;
const CODIGO = readFileSync(`${RAIZ}/usr/share/kwin/effects/andromeda_cubo/contents/ui/giro.js`, "utf8").replace(/^\.pragma.*$/m, "");
const V = vm.createContext({ Math });
vm.runInContext(`${CODIGO}\nthis.G = { nuevo, ver, vecina, tomar, mover, soltar, tirar, paso, quieto, falta, matriz, alto, lado, golpea, suave, NORMAL, TAN };`, V);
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

test("de cerca, la cara mide lo mismo que la pantalla", () => {
    for (const [an, al] of [[1920, 1080], [2560, 1080], [1280, 1024], [2880, 1800]]) {
        const lado = G.lado(1, al * 0.52, an, al), lejos = al / (lado * G.TAN), porUnidad = lado / 2 * lejos / (lejos + 0.05);
        assert.ok(Math.abs(G.alto(1, lado, al) * 2 * porUnidad - al) < 1e-6);
        assert.ok(0.775 * 2 * porUnidad > an, `en ${an} × ${al} se asoma el marco`);
        assert.equal(G.alto(0, al * 0.52, al), 0.775);
    }
});
