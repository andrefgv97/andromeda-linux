// Pruebas de las cuentas del cielo y de las frases del arranque: node --test pruebas/js/
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

// Las cuentas usan la hora del equipo: aquí, la de México, que es la del lugar de prueba.
process.env.TZ = "America/Mexico_City";

const AQUI = dirname(fileURLToPath(import.meta.url));
const ESTILO = join(AQUI, "../../system_files/usr/lib64/qt6/qml/org/andromeda/estilo");

// Las bibliotecas de QML no son módulos de JavaScript: se quitan .pragma y .import y se
// entregan sus nombres públicos.
function biblioteca(archivo, con = {}) {
    const texto = readFileSync(join(ESTILO, archivo), "utf8").replace(/^\.(pragma|import).*$/gm, "");
    const nombres = [...texto.matchAll(/^(?:function|var|const) (\w+)/gm)].map((m) => m[1]);
    return new Function(...Object.keys(con), `${texto}\nreturn { ${nombres.join(", ")} };`)(...Object.values(con));
}

const Astro = biblioteca("astronomia.js");
const Meteoros = biblioteca("meteoros.js", { Astro });
const Frases = biblioteca("frases.js", { Astro, Meteoros });
const MEXICO = [19.4, -99.15];

test("la longitud solar coincide con el calendario de la IMO", () => {
    // El máximo de las Gemínidas (262.2°) cae el 14 de diciembre de 2027; el de las
    // Perseidas (140.0°), el 13 de agosto; el de las Líridas (32.32°), el 23 de abril.
    for (const [dia, grados] of [["2027-12-14", 262.2], ["2027-08-13", 140.0], ["2027-04-23", 32.32], ["2027-01-04", 283.15]]) {
        const antes = Meteoros.longitudSolar(new Date(`${dia}T00:00:00Z`));
        const despues = Meteoros.longitudSolar(new Date(`${dia}T23:59:59Z`));
        assert.ok(antes <= grados && grados <= despues, `${dia}: ${antes} … ${despues}`);
    }
});

test("la noche de las Gemínidas caen muchas; una noche cualquiera, casi ninguna", () => {
    const suma = (f) => Meteoros.porHora(new Date(f), ...MEXICO).reduce((s, x) => s + x.n, 0);
    assert.ok(suma("2027-12-14T07:00:00Z") > 90);        // la una de la mañana en México
    assert.ok(suma("2027-03-10T07:00:00Z") < 10);
    assert.equal(suma("2027-12-14T18:00:00Z"), 0);       // a mediodía no se ve ninguna
});

test("esta noche: la mejor lluvia y su hora", () => {
    const gem = Meteoros.estaNoche(new Date("2027-12-14T01:00:00Z"), ...MEXICO);
    assert.equal(gem.lluvia.es, "Gemínidas");
    assert.ok(gem.n > 90 && gem.n <= 150);
    assert.equal(Meteoros.estaNoche(new Date("2027-03-10T01:00:00Z"), ...MEXICO), null);
    // Desde el sur las Úrsidas nunca salen.
    assert.equal(Meteoros.estaNoche(new Date("2026-12-23T01:00:00Z"), -34.6, -58.4), null);
});

test("sin saber el lugar, de noche también hay", () => {
    const noche = new Date(2027, 7, 13, 1, 0, 0);
    assert.ok(Meteoros.porHora(noche, NaN, NaN).length > 1);
    assert.deepEqual(Meteoros.porHora(new Date(2027, 7, 13, 13, 0, 0), NaN, NaN), []);
});

test("cada lluvia tiene lo que el fondo necesita", () => {
    for (const l of Meteoros.LLUVIAS) {
        assert.ok(l.es && l.en && l.v > 10 && l.v < 75 && l.r >= 2 && l.r <= 3 && l.ancho > 0, l.es);
        assert.ok(l.desde < 0 && l.hasta > 0 && ["azul", "verde", "dorada"].includes(l.color), l.es);
        assert.ok(Math.abs(l.dec) <= 90 && l.ar >= 0 && l.ar < 360 && l.max >= 0 && l.max < 360, l.es);
    }
});

test("la primera frase mira el día, el cielo y la hora", () => {
    const di = (...f) => Frases.elegir(new Date(...f), true)[0];
    assert.match(di(2027, 10, 22, 10), /Santa Cecilia/);
    assert.match(di(2026, 11, 22, 23), /Úrsidas/);
    assert.match(di(2027, 7, 13, 0), /Perseidas/);
    assert.match(di(2027, 2, 8, 9), /Lunes/);
    assert.match(di(2027, 2, 12, 21), /Viernes/);
    assert.match(di(2027, 2, 10, 3), /tarde/);
});

test("las frases no se repiten, caben y están en los dos idiomas", () => {
    for (const espanol of [true, false]) {
        const lista = Frases.elegir(new Date(2027, 2, 10, 15), espanol);
        assert.equal(new Set(lista).size, lista.length);
    }
    for (const par of [...Frases.SIEMPRE, ...Object.values(Frases.DIAS)]) {
        assert.equal(par.length, 2);
        assert.notEqual(par[0], par[1]);
        assert.ok(Math.max(...par.map((p) => p.length)) <= 92, par[0]);
    }
});
