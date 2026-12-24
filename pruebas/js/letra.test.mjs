// La letra del tema llega a lo que ya estaba dibujado en la barra y en el escritorio, y solo a eso.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const RAIZ = process.env.ANDROMEDA_RAIZ ?? new URL("../../system_files", import.meta.url).pathname;
const CODIGO = readFileSync(`${RAIZ}/usr/lib64/qt6/qml/org/andromeda/estilo/letra.js`, "utf8").replace(/^\.pragma.*$/m, "");
const V = vm.createContext({});
vm.runInContext(`${CODIGO}\nthis.poner = poner;`, V);

const pieza = (family, ...children) => ({ font: { family }, children });

test("cambia las que llevaban la letra de antes, estén donde estén", () => {
    const reloj = pieza("Tomorrow"), nombre = pieza("Noto Sans"), menu = pieza("Tomorrow", { children: [pieza("Tomorrow")] });
    const barra = { children: [{ children: [reloj] }, { fullRepresentationItem: menu, compactRepresentationItem: nombre }] };
    assert.equal(V.poner(barra, ["Tomorrow", "Noto Sans"], "Newsreader"), 4);
    assert.deepEqual([reloj, nombre, menu, menu.children[0].children[0]].map((x) => x.font.family), Array(4).fill("Newsreader"));
    assert.equal(V.poner(barra, ["Tomorrow", "Noto Sans"], "Newsreader"), 0, "la segunda vez no hay nada que hacer");
});

test("las que escogieron otra letra se quedan con la suya", () => {
    const titulo = pieza("Syncopate"), raiz = pieza("Tomorrow", titulo, { font: undefined }, {});
    assert.equal(V.poner(raiz, ["Tomorrow"], "Noto Sans"), 1);
    assert.equal(titulo.font.family, "Syncopate");
});

test("una que no se deja no detiene a las demás, ni una vuelta la deja dando vueltas", () => {
    const terca = { font: { get family() { return "Tomorrow"; }, set family(_) { throw new TypeError("de solo lectura"); } }, children: [pieza("Tomorrow")] };
    const raiz = { children: [terca, null] };
    terca.children[0].fullRepresentationItem = raiz;
    assert.equal(V.poner(raiz, ["Tomorrow"], "Noto Sans"), 1);
    assert.equal(V.poner(null, ["Tomorrow"], "Noto Sans"), 0);
});
