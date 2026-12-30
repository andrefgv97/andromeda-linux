// SPDX-License-Identifier: GPL-2.0-or-later
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const raiz = process.env.ANDROMEDA_RAIZ ?? new URL("../../system_files", import.meta.url).pathname;
const ui = raiz + "/usr/share/plasma/plasmoids/org.andromeda.escenario/contents/ui";
const directo = vm.createContext({});
vm.runInContext(readFileSync(ui + "/directo.js", "utf8"), directo);

test("el público conserva su telón al desconectar el atril o cambiar la principal", () => {
    const papeles = directo.repartir([{ name: "mesa" }, { name: "sala" }], "mesa", {});
    assert.equal(directo.papel("sala", papeles, true), "telon");
    assert.equal(directo.sinTelon([{ name: "mesa" }, null], papeles), true);
    assert.equal(directo.papel("nueva", papeles, true), "negro");
    assert.equal(directo.sinTelon([{ name: "sala" }], papeles), false);
    assert.equal(directo.papel("mesa", papeles, true), "atril");
    assert.equal(directo.papel("sala", papeles, true), "telon");
});

test("respeta el uso intencionado de una sola pantalla y las pantallas desactivadas", () => {
    const pantalla = [{ name: "sala" }];
    assert.equal(directo.repartir(pantalla, "sala", {}).sala, "atril");
    assert.equal(directo.repartir(pantalla, "sala", { sala: "telon" }).sala, "telon");
    assert.equal(directo.repartir(pantalla, "sala", { sala: "nada" }).sala, "nada");
});

test("el pedal omite acotaciones y huecos pero toca compases sin letra en ambos sentidos", () => {
    const letra = [{ s: true, x: "Coro" }, { x: "uno" }, { x: "" }, { x: "", a: [[0, "F"]] }, { s: true, x: "Fin" }];
    assert.equal(directo.siguiente(letra, -1, 1), 1);
    assert.equal(directo.siguiente(letra, 1, 1), 3);
    assert.equal(directo.siguiente(letra, 3, 1), 3);
    assert.equal(directo.siguiente(letra, 3, -1), 1);
    assert.equal(directo.siguiente([], -1, 1), -1);
});

test("avisa de protecciones incompletas incluso al no tener respuesta de Plasma", () => {
    const puesto = { avisos: true, sonidos: true, bloqueo: true, suspension: true, energia: false };
    assert.equal(directo.proteccion({ puesto }), "");
    assert.equal(directo.proteccion({ puesto: { ...puesto, bloqueo: false } }), "pantalla");
    assert.equal(directo.proteccion({ puesto: { ...puesto, sonidos: false } }), "avisos");
    assert.equal(directo.proteccion({}), "avisos");
});
