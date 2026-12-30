// SPDX-FileCopyrightText: 2026 Andromeda Linux
// SPDX-License-Identifier: GPL-2.0-or-later

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const raiz = process.env.ANDROMEDA_RAIZ ?? new URL("../../system_files", import.meta.url).pathname;
const ui = raiz + "/usr/share/plasma/plasmoids/org.andromeda.radeon/contents/ui";
const panel = vm.createContext({});
vm.runInContext(readFileSync(ui + "/telemetria.js", "utf8"), panel);

const gpu = { compatible: true, modelo: "Radeon 780M", cpu: "Ryzen 7 H 255" };
const medicion = { ok: true, verificado: true, tflops: 3.01, mediana_ms: 27, cuando: 100 };

test("un sensor ausente no se presenta como cero", () => {
    for (const dato of [null, "0", undefined, -1, 101, NaN, Infinity]) {
        assert.equal(panel.muestra(dato), null);
    }
    assert.equal(panel.muestra(0), 0);
    assert.equal(panel.muestra(100), 100);
    assert.equal(panel.numero(null, 1, " °C"), "—");
    assert.equal(panel.numero(0, 0, " MHz"), "0 MHz");
    assert.equal(panel.memoria(2 ** 30, 2 ** 34), "1.00 / 16.00 GiB");
    assert.equal(panel.memoria(0, null), "0.00 / — GiB");
    assert.equal(panel.memoria(null, null), "—");
});

test("guarda solo las treinta lecturas de esa gráfica, con huecos", () => {
    let r = {};
    for (let i = 1; i <= 80; ++i) r = panel.recibir(r, { ...gpu, uso: i === 68 ? null : i }, "estado");
    assert.equal(r.carga.length, 30);
    assert.equal(r.carga[0], 51);
    assert.equal(r.carga[17], null);
    assert.equal(r.carga[29], 80);
    assert.equal(panel.recibir(r, { ...gpu, cpu: "otra" }, "estado").carga.length, 1);
    assert.equal(panel.recibir(r, { compatible: false }, "estado").carga.length, 0);
    assert.equal(panel.recibir(r, null, "estado").fallo, true);
});

test("nunca confunde la cifra teórica con una medición válida", () => {
    assert.equal(panel.resultado(medicion), true);
    for (const mala of [null, { simple: 3.99, doble: 7.99 }, { ...medicion, ok: false },
                        { ...medicion, verificado: false }, { ...medicion, mediana_ms: 0 }, { ...medicion, tflops: NaN }]) {
        assert.equal(panel.resultado(mala), false);
    }
});

test("mantiene la última prueba entre consultas, pero no tras un fallo o al cambiar de GPU", () => {
    const r = panel.recibir({}, { ...gpu, prueba: medicion }, "probar");
    assert.equal(r.carga.length, 0);
    assert.equal(panel.recibir(r, gpu, "estado").prueba, medicion);
    assert.equal(panel.recibir(r, gpu, "auto").prueba, medicion);
    assert.equal(panel.recibir(r, { ...gpu, prueba: null }, "probar").prueba, null);
    assert.equal(panel.recibir(r, { ...gpu, modelo: "otra" }, "estado").prueba, null);
    const error = { ok: false, error: "sin Vulkan" };
    const mal = panel.recibir(r, { ...gpu, prueba: error }, "probar");
    assert.equal(mal.prueba, error);
    assert.equal(panel.recibir(mal, { ...gpu, prueba: medicion }, "estado").prueba, error);
    assert.equal(panel.recibir(mal, { ...gpu, prueba: medicion }, "probar").prueba, medicion);
});
