// Los jueguitos de la pared de Juegos (la cara 6 del Cubo): que cada uno corra, solo o jugado, sin
// salirse de lo que sabe hacer el lienzo de QML, y que avise de los récords.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const RAIZ = process.env.ANDROMEDA_RAIZ ?? new URL("../../system_files", import.meta.url).pathname;
const CODIGO = readFileSync(`${RAIZ}/usr/share/andromeda/caras/juegos/canales.js`, "utf8").replace(/^\.pragma.*$/m, "");
const TODOS = ["nochebuena", "orbitas", "serpiente", "laberinto", "selenite", "automata", "marea"];

function cargar(ingles = false, records = {}, alRecord = null) {
    // El azar, siempre el mismo: una falla se puede repetir.
    let s = 7;
    const mate = Object.create(Math, { random: { value: () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646 } });
    const m = vm.createContext({ Math: mate });
    vm.runInContext(`${CODIGO}\nthis.preparar = preparar; this.CANALES = CANALES;`, m);
    m.preparar(ingles, records, alRecord, "trineo.webp");
    return m.CANALES;
}

// El Context2D de Qt: no tiene todo lo de una página, y su «ellipse» y su «roundedRect» son otros.
const HACE = "arc arcTo beginPath bezierCurveTo clearRect clip closePath drawImage ellipse fill fillRect fillText lineTo moveTo quadraticCurveTo rect restore rotate roundedRect save scale setLineDash setTransform stroke strokeRect strokeText translate".split(" ");
const TIENE = "fillStyle strokeStyle font globalAlpha globalCompositeOperation lineCap lineJoin lineWidth textAlign textBaseline".split(" ");
function lienzo() {
    const cuenta = { trazos: 0, textos: [], hondo: 0 }, tinta = { addColorStop: (en, color) => assert.ok(en >= 0 && en <= 1 && typeof color === "string") };
    const x = new Proxy({ globalAlpha: 1 }, {
        get(datos, cual) {
            if (cual === "createLinearGradient" || cual === "createRadialGradient") {
                return (...n) => (assert.ok(n.every(Number.isFinite), `${cual}(${n})`), tinta);
            }
            if (HACE.includes(cual)) {
                return (...n) => {
                    const numeros = cual === "fillText" || cual === "strokeText" ? n.slice(1) : cual === "drawImage" ? n.slice(1) : n.flat().filter((v) => typeof v !== "boolean");
                    assert.ok(numeros.every(Number.isFinite), `${cual}(${n})`);
                    assert.ok(cual !== "arc" || n[2] >= 0, `un círculo de radio ${n[2]}`);
                    cuenta.hondo += cual === "save" ? 1 : cual === "restore" ? -1 : 0;
                    cuenta.trazos += 1;
                    if (cual === "fillText") cuenta.textos.push(String(n[0]));
                };
            }
            assert.ok(TIENE.includes(cual), `el lienzo de QML no tiene «${String(cual)}»`);
            return datos[cual];
        },
        set(datos, cual, valor) {
            assert.ok(TIENE.includes(cual), `el lienzo de QML no tiene «${String(cual)}»`);
            assert.ok(valor !== undefined && !(typeof valor === "string" && /NaN|undefined/.test(valor)), `${cual} = ${valor}`);
            datos[cual] = valor;
            return true;
        }
    });
    return { x, cuenta };
}

function mudo() {
    const notas = [];
    return { notas, nota: (hz, o = {}) => (assert.ok(hz > 20 && hz < 9000 && !(o.v > 1), `nota de ${hz}`), notas.push(hz)), golpe: () => notas.push(0), voz: (hz, v) => assert.ok(Number.isFinite(hz) && Number.isFinite(v)) };
}

const nada = () => ({ x: 160, y: 120, ab: false, toca: false, a: false, dir: null });

test("están los siete, con su nombre y sus instrucciones en los dos idiomas", () => {
    const canales = cargar();
    assert.deepEqual(Object.keys(canales).sort(), [...TODOS].sort());
    for (const [id, c] of Object.entries(canales)) {
        assert.equal(c.nombre.length, 2, id);
        assert.ok(c.dice.length === 2 && c.dice[0] !== c.dice[1] && c.dice.every((t) => t.length > 10 && t.length < 130), id);
        assert.ok(["boton", "cruz", "punta"].includes(c.manejo), id);
        assert.match(c.luz, /^#[0-9a-f]{6}$/, id);
    }
});

for (const id of TODOS) {
    for (const solo of [1, 2, 0]) {
        test(`${id}: ${["jugado por alguien", "solo, en chico", "solo, en la grande"][solo]}`, () => {
            const N = mudo(), juego = cargar(solo === 2)[id].crea(N), e = nada(), { x, cuenta } = lienzo();
            for (let n = 0; n < 2400; ++n) {
                if (!solo) {
                    // Manos torpes: aprieta, suelta y mueve sin ton ni son.
                    e.toca = n % 23 === 0;
                    e.ab = n % 46 < 20;
                    e.a = n % 211 === 0;
                    e.x = 160 + 150 * Math.sin(n / 17);
                    e.y = 120 + 110 * Math.cos(n / 29);
                    e.dir = n % 13 === 0 ? [[1, 0], [0, 1], [-1, 0], [0, -1]][(n / 13) % 4] : null;
                }
                juego.paso([0.016, 0.05, 0.004][n % 3], e, solo);
                if (n % 40 === 0) {
                    juego.pinta(x, solo);
                    assert.equal(cuenta.hondo, 0, "cada save() con su restore()");
                }
            }
            assert.ok(cuenta.trazos > 300, "se ve algo");
            if (solo) {
                assert.deepEqual(N.notas, [], "en la pared, las teles no suenan");
            }
            if (juego.cierra) juego.cierra();
        });
    }
}

test("un récord se avisa una vez, y solo si es mejor", () => {
    const avisos = [], records = { marea: 3 };
    const juego = cargar(false, records, (cual, cuanto) => avisos.push([cual, cuanto])).marea.crea(mudo());
    const e = nada();
    for (let n = 0; n < 4000 && avisos.length < 1; ++n) {
        e.toca = false;
        juego.paso(0.05, e, 0);
        if (n % 60 === 59) e.toca = true;
    }
    assert.equal(avisos.length, 1);
    assert.equal(avisos[0][0], "marea");
    assert.ok(avisos[0][1] > 3 && records.marea === avisos[0][1]);
});

test("no hay direcciones de internet: nada de esto sale del equipo", () => {
    assert.doesNotMatch(CODIGO, /https?:|fetch|XMLHttp|import\(/);
});
