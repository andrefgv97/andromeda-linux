// La bienvenida mueve las capas del tocadiscos con la cámara del modelo: que el brazo salga de donde duerme,
// que la aguja caiga en el disco y que no falte ninguna capa.
import assert from "node:assert/strict";
import { readFileSync, readdirSync, statSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const RAIZ = process.env.ANDROMEDA_RAIZ ?? new URL("../../system_files", import.meta.url).pathname;
const SPLASH = `${RAIZ}/usr/share/plasma/look-and-feel/org.andromeda.cosmico.desktop/contents/splash`;
const V = vm.createContext({ Math });
const lee = (n) => readFileSync(`${SPLASH}/${n}`, "utf8").replace(/^\.pragma.*$/m, "");
vm.runInContext(`${lee("perspectiva.js")}\n${lee("medidas.js")}\nthis.P = { por, inversa, plano, mueve, enCuatro };
this.M = { CHICO, CERCA, MIRA, ORIGEN, NOMBRE, PIEZAS, LADO, CARA, CAMARA, PIVOTE, AGUJA, DISCO, DESCANSA, TOCA, ALZA };`, V);
const { P, M } = V;

const cerca = (a, b, tope = 1e-6) => assert.ok(Math.abs(a - b) < tope, `${a} no es ${b}`);
const lleva = (m, x, y) => {
    const w = m[6] * x + m[7] * y + m[8];
    return [(m[0] * x + m[1] * y + m[2]) / w, (m[3] * x + m[4] * y + m[5]) / w];
};
const brazo = (giro, alza = 0) => P.plano(M.CAMARA, M.PIVOTE, M.PIVOTE[2], giro, alza);

test("una matriz por su inversa no mueve nada", () => {
    const uno = P.por(M.CARA, P.inversa(M.CARA));
    uno.forEach((v, i) => cerca(v, i % 4 ? 0 : 1, 1e-9));
});

test("dormido, el brazo se queda donde se dibujó", () => {
    const [x, y] = lleva(P.mueve(M.PIEZAS.brazo, brazo(M.DESCANSA), brazo(M.DESCANSA)), 40, 200);
    cerca(x, 40);
    cerca(y, 200);
});

test("gira sobre su pivote, que no se mueve, y al levantarse la punta sube en la pantalla", () => {
    const pivote = lleva(brazo(M.DESCANSA), 0, 0);
    for (const [giro, alza] of [[M.TOCA, 0], [M.TOCA, M.ALZA], [M.DESCANSA, M.ALZA]])
        lleva(brazo(giro, alza), 0, 0).forEach((v, i) => cerca(v, pivote[i]));
    const punta = (alza) => lleva(brazo(M.DESCANSA, alza), M.AGUJA[0], -M.AGUJA[1])[1];
    assert.ok(punta(M.ALZA) < punta(0) - 5, "no se levanta");
});

test("la aguja cae en el primer surco del disco, y dormida queda fuera del plato", () => {
    const lejos = (giro) => {
        const c = Math.cos(giro), s = Math.sin(giro), [lado, frente] = M.AGUJA, [cx, cy, r] = M.DISCO;
        return Math.hypot(M.PIVOTE[0] + lado * c - frente * s - cx, M.PIVOTE[1] - lado * s - frente * c - cy) / r;
    };
    assert.ok(lejos(M.TOCA) > 0.90 && lejos(M.TOCA) < 0.96, `toca a ${lejos(M.TOCA)} del radio`);
    assert.ok(lejos(M.DESCANSA) > 1.12, `duerme a ${lejos(M.DESCANSA)} del radio`);
});

test("la cara del disco cae dentro del mueble y más ancha que alta, como se ve de lado", () => {
    const [x0, y0, ancho, alto] = M.PIEZAS.mueble, m = M.LADO / 2;
    const [izq, der, arriba, abajo] = [lleva(M.CARA, 0, m), lleva(M.CARA, M.LADO, m), lleva(M.CARA, m, 0), lleva(M.CARA, m, M.LADO)];
    for (const [x, y] of [izq, der, arriba, abajo]) assert.ok(x > x0 && x < x0 + ancho && y > y0 && y < y0 + alto);
    const aspecto = (abajo[1] - arriba[1]) / (der[0] - izq[0]);
    assert.ok(aspecto > 0.7 && aspecto < 0.9, `aspecto ${aspecto}`);
});

test("están todas las capas y ninguna de más, y juntas pesan menos que las de antes", () => {
    const piden = [...readFileSync(`${SPLASH}/Splash.qml`, "utf8").matchAll(/pieza: "(\w+)"|"images\/([\w.]+\.\w+)"/g)].map((m) => m[1] ? `${m[1]}.webp` : m[2]).sort();
    const hay = readdirSync(`${SPLASH}/images`).sort();
    assert.deepEqual(hay, piden);
    for (const n of Object.keys(M.PIEZAS)) assert.ok(hay.includes(`${n}.webp`), n);
    const pesa = hay.reduce((s, n) => s + statSync(`${SPLASH}/images/${n}`).size, 0);
    assert.ok(pesa < 1.6e6, `pesan ${pesa}`);
});

test("cabe en cualquier pantalla, también de cerca: ni el mueble ni el nombre se salen", () => {
    // El resplandor del mueble (sus últimos 40 puntos) sí puede tocar la orilla.
    const [x0, y0, ancho] = M.PIEZAS.mueble, aire = 40;
    for (const [w, h] of [[1920, 1080], [1366, 768], [1280, 800], [1024, 768], [800, 600], [3440, 1440], [1080, 1920]]) {
        const k = M.CHICO * Math.min(h / 1080, w / 1100);
        for (const cerca of [1, M.CERCA]) {
            const x = (v) => w / 2 + (M.ORIGEN[0] + v) * k * cerca, y = (v) => h * M.MIRA + (h / 2 + v * k - h * M.MIRA) * cerca;
            assert.ok(x(x0 + aire) >= 0 && x(x0 + ancho - aire) <= w, `${w} × ${h} a los lados, ${cerca}`);
            assert.ok(y(M.ORIGEN[1] + y0 + aire) >= 0 && y(M.NOMBRE) < h * 0.88, `${w} × ${h} arriba o abajo, ${cerca}`);
        }
    }
});
