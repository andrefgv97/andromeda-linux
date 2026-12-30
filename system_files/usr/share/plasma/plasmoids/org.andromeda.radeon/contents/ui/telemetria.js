// SPDX-FileCopyrightText: 2026 Andromeda Linux
// SPDX-License-Identifier: GPL-2.0-or-later

// Los huecos en la lectura deben verse como huecos. Cero sí es una lectura.
function numero(valor, digitos, unidad) {
    return Number.isFinite(valor) ? valor.toFixed(digitos) + (unidad || "") : "—";
}

function memoria(usada, total) {
    const valores = [usada, total].map(n => Number.isFinite(n) && n >= 0 ? numero(n / 1073741824, 2) : "—");
    return valores.every(n => n === "—") ? "—" : valores.join(" / ") + " GiB";
}

function muestra(uso) {
    return Number.isFinite(uso) && uso >= 0 && uso <= 100 ? uso : null;
}

function resultado(prueba) {
    return !!(prueba && prueba.ok === true && prueba.verificado === true && Number.isFinite(prueba.tflops) && prueba.tflops > 0
              && Number.isFinite(prueba.mediana_ms) && prueba.mediana_ms > 0);
}

function recibir(anterior, datos, accion) {
    if (!datos || typeof datos.compatible !== "boolean") {
        return { datos: {}, carga: [], prueba: null, fallo: true };
    }
    const misma = datos.compatible && anterior.datos && anterior.datos.compatible
        && datos.modelo === anterior.datos.modelo && datos.cpu === anterior.datos.cpu && datos.pci === anterior.datos.pci;
    const carga = misma ? anterior.carga.slice(-29) : [];
    if (datos.compatible && accion === "estado") carga.push(muestra(datos.uso));
    // Una prueba fallida nunca conserva como actual el resultado previo.
    // La consulta periódica vuelve a traer del disco la última prueba válida, incluso si el intento actual falló.
    const previa = misma && accion !== "probar" ? anterior.prueba : null;
    const conservarError = previa && previa.ok === false && datos.prueba && datos.prueba.ok === true
        && !(datos.prueba.cuando > anterior.falloDesde);
    const prueba = conservarError ? previa : datos.prueba || previa;
    const falloDesde = accion === "probar" && prueba && prueba.ok === false ? Math.floor(Date.now() / 1000) : anterior.falloDesde;
    return { datos: datos, carga: carga, prueba: datos.compatible ? prueba : null, fallo: false, falloDesde: falloDesde };
}
