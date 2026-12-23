/*
    Las lluvias de estrellas del año, para que el fondo tenga fugaces las noches en que de
    verdad caen, y para que «Cielo de esta noche» avise.

    Los máximos (longitud del Sol, J2000), las tasas (THZ), los radiantes y las velocidades
    son de la lista de trabajo del calendario 2027 de la Organización Internacional de
    Meteoros (IMO). «ancho» es aproximado: los grados en que la tasa baja a la mitad.
    Falta mucho para que esto prediga un estallido; sobra para saber qué noche salir.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

.pragma library
.import "astronomia.js" as Astro

// desde y hasta: grados de longitud solar alrededor del máximo. v: kilómetros por segundo.
// r: qué tantas débiles hay por cada brillante.
var LLUVIAS = [
    { es: "Cuadrántidas", en: "Quadrantids", max: 283.15, desde: -7, hasta: 8, thz: 80, ancho: 0.25, ar: 230, dec: 49, v: 41, r: 2.1, color: "azul" },
    { es: "Líridas", en: "Lyrids", max: 32.32, desde: -9, hasta: 7, thz: 18, ancho: 1.0, ar: 271, dec: 34, v: 49, r: 2.1, color: "azul" },
    { es: "Eta Acuáridas", en: "Eta Aquariids", max: 45.5, desde: -17, hasta: 22, thz: 50, ancho: 4, ar: 338, dec: -1, v: 66, r: 2.4, color: "azul" },
    { es: "Delta Acuáridas del Sur", en: "Southern Delta Aquariids", max: 128, desde: -19, hasta: 23, thz: 25, ancho: 4, ar: 340, dec: -16, v: 41, r: 2.5, color: "azul" },
    { es: "Alfa Capricórnidas", en: "Alpha Capricornids", max: 128, desde: -28, hasta: 15, thz: 5, ancho: 4, ar: 307, dec: -10, v: 23, r: 2.5, color: "dorada" },
    { es: "Perseidas", en: "Perseids", max: 140.0, desde: -27, hasta: 11, thz: 110, ancho: 1.5, ar: 48, dec: 58, v: 59, r: 2.2, color: "verde" },
    { es: "Aurígidas", en: "Aurigids", max: 158.6, desde: -4, hasta: 4, thz: 6, ancho: 0.5, ar: 91, dec: 39, v: 66, r: 2.5, color: "azul" },
    { es: "Épsilon Perseidas", en: "Epsilon Perseids", max: 166.7, desde: -5, hasta: 11, thz: 8, ancho: 2, ar: 48, dec: 40, v: 64, r: 2.5, color: "azul" },
    { es: "Dracónidas", en: "Draconids", max: 195.4, desde: -3, hasta: 1, thz: 5, ancho: 0.25, ar: 263, dec: 56, v: 20, r: 2.6, color: "dorada" },
    { es: "Oriónidas", en: "Orionids", max: 208, desde: -20, hasta: 16, thz: 20, ancho: 3, ar: 95, dec: 16, v: 66, r: 2.5, color: "verde" },
    { es: "Táuridas del Sur", en: "Southern Taurids", max: 223, desde: -47, hasta: 14, thz: 7, ancho: 10, ar: 52, dec: 15, v: 27, r: 2.3, color: "dorada" },
    { es: "Táuridas del Norte", en: "Northern Taurids", max: 230, desde: -24, hasta: 27, thz: 5, ancho: 10, ar: 58, dec: 22, v: 29, r: 2.3, color: "dorada" },
    { es: "Leónidas", en: "Leonids", max: 235.27, desde: -12, hasta: 12, thz: 15, ancho: 1.0, ar: 152, dec: 22, v: 71, r: 2.5, color: "verde" },
    { es: "Andromédidas", en: "Andromedids", max: 254, desde: -24, hasta: 4, thz: 5, ancho: 4, ar: 25, dec: 51, v: 18, r: 3.0, color: "dorada" },
    { es: "Sigma Hídridas", en: "Sigma Hydrids", max: 257, desde: -6, hasta: 11, thz: 7, ancho: 3, ar: 125, dec: 2, v: 58, r: 3.0, color: "azul" },
    { es: "Gemínidas", en: "Geminids", max: 262.2, desde: -10, hasta: 6, thz: 150, ancho: 1.2, ar: 112, dec: 33, v: 35, r: 2.6, color: "dorada" },
    { es: "Úrsidas", en: "Ursids", max: 270.7, desde: -6, hasta: 3, thz: 10, ancho: 0.6, ar: 217, dec: 76, v: 33, r: 2.8, color: "azul" }
];

// Las que caen cualquier noche, sin pertenecer a ninguna lluvia.
var ESPORADICAS = { es: "", en: "", thz: 6, v: 40, r: 3.0, color: "azul" };

// Longitud del Sol en el equinoccio J2000, como la usa la IMO.
function longitudSolar(fecha) {
    const anos = (Astro.juliano(fecha) - 2451545.0) / 365.25;
    return Astro.normal(Astro.sol(fecha).lambda - 0.013970 * anos);
}

// La distancia más corta entre dos ángulos, con signo.
function diferencia(a, b) {
    return Astro.normal(a - b + 180) - 180;
}

// Las lluvias activas en esa fecha y su tasa si el radiante estuviera en lo más alto.
function activas(fecha) {
    const sol = longitudSolar(fecha);
    const lista = [];
    for (const lluvia of LLUVIAS) {
        const d = diferencia(sol, lluvia.max);
        if (d >= lluvia.desde && d <= lluvia.hasta) {
            lista.push({ lluvia: lluvia, thz: lluvia.thz * Math.pow(2, -Math.abs(d) / lluvia.ancho) });
        }
    }
    return lista;
}

/*
    Cuántas por hora se verían ahora con un cielo oscuro, de cada lluvia: baja cuando el
    radiante está bajo y es cero cuando no ha salido o es de día. Sin lugar, de noche es de
    las siete de la tarde a las seis de la mañana y todos los radiantes van a media altura.
*/
function porHora(fecha, lat, lon) {
    const sinLugar = isNaN(lat) || isNaN(lon);
    if (sinLugar) {
        if (fecha.getHours() >= 6 && fecha.getHours() < 19) {
            return [];
        }
    } else {
        const s = Astro.sol(fecha);
        if (Astro.horizonte(s.ar, s.dec, fecha, lat, lon).alt > -10) {
            return [];
        }
    }
    const lista = [{ lluvia: ESPORADICAS, n: ESPORADICAS.thz }];
    for (const una of activas(fecha)) {
        const altura = sinLugar ? 30 : Astro.horizonte(una.lluvia.ar, una.lluvia.dec, fecha, lat, lon).alt;
        const n = una.thz * Math.max(0, Math.sin(altura * Astro.RAD));
        if (n >= 0.2) {
            lista.push({ lluvia: una.lluvia, n: n });
        }
    }
    return lista;
}

// La mejor lluvia de esta noche: cuál, cuántas por hora y a qué hora. Nada si no vale la pena.
function estaNoche(fecha, lat, lon) {
    const n = Astro.noche(fecha, lat, lon);
    if (!n.oscuro) {
        return null;
    }
    let mejor = null;
    for (let t = n.anochecer.getTime(); t <= n.amanecer.getTime(); t += 1200000) {
        const cuando = new Date(t);
        for (const una of porHora(cuando, lat, lon)) {
            if (una.lluvia !== ESPORADICAS && (!mejor || una.n > mejor.n)) {
                mejor = { lluvia: una.lluvia, n: una.n, t: cuando };
            }
        }
    }
    return mejor && mejor.n >= 4 ? mejor : null;
}
