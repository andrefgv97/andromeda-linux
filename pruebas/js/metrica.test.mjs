// La métrica de Papel (la cara 5 del Cubo). Versos de dominio público, contados a mano.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const RAIZ = process.env.ANDROMEDA_RAIZ ?? new URL("../../system_files", import.meta.url).pathname;
const m = vm.createContext({});
vm.runInContext(readFileSync(`${RAIZ}/usr/share/andromeda/caras/papel/metrica.js`, "utf8").replace(/^\.pragma.*$/m, ""), m);
const cuenta = (linea) => m.medir([linea])[0].silabas;

const VERSOS = {
    // Garcilaso, Quevedo, Sor Juana, Calderón, Lope, Bécquer, Darío, Martí, Machado, Manrique, Nervo
    "En tanto que de rosa y azucena": 11,
    "se muestra la color en vuestro gesto": 11,
    "Érase un hombre a una nariz pegado": 11,
    "Hombres necios que acusáis": 8,
    "a la mujer sin razón": 8,
    "sin ver que sois la ocasión": 8,
    "de lo mismo que culpáis": 8,
    "¿Qué es la vida? Un frenesí": 8,
    "¿Qué es la vida? Una ilusión": 8,
    "Un soneto me manda hacer Violante": 11,
    "Volverán las oscuras golondrinas": 11,
    "en tu balcón sus nidos a colgar": 11,
    "Juventud, divino tesoro": 9,
    "ya te vas para no volver": 9,
    "Yo soy un hombre sincero": 8,
    "de donde crece la palma": 8,
    "Caminante, no hay camino": 8,
    "se hace camino al andar": 8,
    "Recuerde el alma dormida": 8,
    "avive el seso y despierte": 8,
    "Muy cerca de mi ocaso, yo te bendigo, vida": 14,
};

test("cuenta las sílabas como se cuentan en poesía", () => {
    for (const [verso, silabas] of Object.entries(VERSOS)) {
        assert.equal(cuenta(verso), silabas, verso);
    }
});

test("encuentra las rimas y las anota con sus letras", () => {
    const redondilla = m.medir(["Hombres necios que acusáis", "a la mujer sin razón,", "sin ver que sois la ocasión", "de lo mismo que culpáis."]);
    assert.equal(Array.from(redondilla, (v) => v.letra).join(""), "abba");
    const asonante = m.medir(["Volverán las oscuras golondrinas", "en tu balcón sus nidos a colgar,", "y otra vez con el ala a sus cristales", "jugando llamarán."]);
    assert.equal(asonante[1].grupo, asonante[3].grupo);
    assert.equal(asonante[0].letra, "");
    assert.equal(asonante[1].letra, "A");
    assert.equal(asonante[3].letra, "a", "minúscula en los versos cortos");
});

test("los renglones vacíos separan estrofas y no se cuentan", () => {
    const v = m.medir(["la luna", "", "¡!", "la cuna"]);
    assert.equal(v[1], null);
    assert.equal(v[2], null);
    assert.equal(v[0].grupo, v[3].grupo);
});

test("señala el verso que se sale de la medida", () => {
    const v = m.medir(["Yo soy un hombre sincero", "de donde crece la palma", "y antes de que me muera de verdad quiero", "echar mis versos del alma"]);
    assert.deepEqual(Array.from(v, (x) => x.raro), [false, false, true, false]);
});

test("ninguna entrada rara lo tira", () => {
    for (const raro of ["", " ", "—", "1234", "rrr", "http://x.y/z", "🎸🎶", "Q", "uy", "y", "ÁÉÍÓÚ", "a".repeat(5000)]) {
        assert.doesNotThrow(() => m.medir([raro, raro]), raro.slice(0, 20));
    }
});
