/*
    Cuentas del cielo para «Cielo de esta noche», las estrellas fugaces del fondo y las
    frases del arranque: dónde están Andrómeda, el Sol y la Luna a una hora dada, vistos
    desde una latitud y longitud. Fórmulas de baja precisión (del Almanaque Astronómico y de
    Meeus): sobra para un mapa de 130 px.
    Ángulos en grados; azimut desde el norte hacia el este.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

.pragma library

const RAD = Math.PI / 180;

// Andrómeda (M31) y las estrellas para encontrarla (J2000; magnitud).
var M31 = { ar: 10.6847, dec: 41.2692 };
var ESTRELLAS = {
    alpheratz: { ar: 2.0965, dec: 29.0904, mag: 2.06 },
    delta_and: { ar: 9.8320, dec: 30.8610, mag: 3.27 },
    mirach: { ar: 17.4330, dec: 35.6206, mag: 2.05 },
    almach: { ar: 30.9748, dec: 42.3297, mag: 2.10 },
    mu_and: { ar: 14.1884, dec: 38.4993, mag: 3.87 },
    nu_and: { ar: 12.4535, dec: 41.0789, mag: 4.53 },
    markab: { ar: 346.1902, dec: 15.2053, mag: 2.48 },
    scheat: { ar: 345.9436, dec: 28.0828, mag: 2.42 },
    algenib: { ar: 3.3090, dec: 15.1836, mag: 2.83 },
    caph: { ar: 2.2945, dec: 59.1498, mag: 2.27 },
    schedar: { ar: 10.1268, dec: 56.5373, mag: 2.24 },
    gamma_cas: { ar: 14.1772, dec: 60.7167, mag: 2.15 },
    ruchbah: { ar: 21.4540, dec: 60.2353, mag: 2.68 },
    segin: { ar: 28.5989, dec: 63.6701, mag: 3.37 },
    polaris: { ar: 37.9546, dec: 89.2641, mag: 1.98 }
};
// Líneas: Andrómeda, el Gran Cuadrado de Pegaso y la W de Casiopea.
var LINEAS = [
    ["alpheratz", "delta_and"], ["delta_and", "mirach"], ["mirach", "almach"],
    ["markab", "scheat"], ["scheat", "alpheratz"], ["alpheratz", "algenib"], ["algenib", "markab"],
    ["caph", "schedar"], ["schedar", "gamma_cas"], ["gamma_cas", "ruchbah"], ["ruchbah", "segin"]
];
// El salto de estrella en estrella hasta la galaxia: Mirach → μ → ν → M31.
var SALTO = ["mirach", "mu_and", "nu_and"];

function normal(grados) {
    return ((grados % 360) + 360) % 360;
}

function juliano(fecha) {
    return fecha.getTime() / 86400000 + 2440587.5;
}

// Tiempo sidéreo de Greenwich, en grados.
function sidereo(jd) {
    const d = jd - 2451545.0;
    const t = d / 36525;
    return normal(280.46061837 + 360.98564736629 * d + 0.000387933 * t * t - t * t * t / 38710000);
}

// Altura y azimut de un punto de ascensión recta y declinación dadas.
function horizonte(ar, dec, fecha, lat, lon) {
    const h = (sidereo(juliano(fecha)) + lon - ar) * RAD;
    const fi = lat * RAD;
    const de = dec * RAD;
    const senAlt = Math.sin(fi) * Math.sin(de) + Math.cos(fi) * Math.cos(de) * Math.cos(h);
    const alt = Math.asin(Math.max(-1, Math.min(1, senAlt)));
    const x = -Math.cos(de) * Math.sin(h);
    const y = Math.sin(de) * Math.cos(fi) - Math.cos(de) * Math.cos(h) * Math.sin(fi);
    return { alt: alt / RAD, az: normal(Math.atan2(x, y) / RAD) };
}

function oblicuidad(jd) {
    return 23.439 - 0.0000004 * (jd - 2451545.0);
}

function eclipticaAEcuador(lambda, beta, jd) {
    const e = oblicuidad(jd) * RAD;
    const l = lambda * RAD;
    const b = beta * RAD;
    const ar = Math.atan2(Math.sin(l) * Math.cos(e) - Math.tan(b) * Math.sin(e), Math.cos(l));
    const dec = Math.asin(Math.sin(b) * Math.cos(e) + Math.cos(b) * Math.sin(e) * Math.sin(l));
    return { ar: normal(ar / RAD), dec: dec / RAD };
}

function sol(fecha) {
    const jd = juliano(fecha);
    const n = jd - 2451545.0;
    const l = normal(280.460 + 0.9856474 * n);
    const g = normal(357.528 + 0.9856003 * n) * RAD;
    const lambda = l + 1.915 * Math.sin(g) + 0.020 * Math.sin(2 * g);
    const pos = eclipticaAEcuador(lambda, 0, jd);
    pos.lambda = lambda;
    return pos;
}

// La Luna con sus términos principales (error de un grado o dos).
function luna(fecha) {
    const jd = juliano(fecha);
    const d = jd - 2451545.0;
    const l = 218.316 + 13.176396 * d;
    const m = (134.963 + 13.064993 * d) * RAD;
    const f = (93.272 + 13.229350 * d) * RAD;
    const dd = (297.850 + 12.190749 * d) * RAD;
    const ms = (357.529 + 0.98560028 * d) * RAD;
    const lambda = l + 6.289 * Math.sin(m) + 1.274 * Math.sin(2 * dd - m) + 0.658 * Math.sin(2 * dd)
        + 0.214 * Math.sin(2 * m) - 0.186 * Math.sin(ms) - 0.114 * Math.sin(2 * f);
    const beta = 5.128 * Math.sin(f);
    const pos = eclipticaAEcuador(normal(lambda), beta, jd);
    // Fracción iluminada por la elongación (distancia angular al Sol).
    const s = sol(fecha);
    const cosE = Math.cos(beta * RAD) * Math.cos((normal(lambda) - s.lambda) * RAD);
    pos.luz = (1 - cosE) / 2;
    pos.creciente = normal(normal(lambda) - s.lambda) < 180;
    return pos;
}

/*
    La noche que viene (o la de ahora): cada diez minutos de las 12:00 de hoy a las
    12:00 de mañana, hora local. Oscuro es con el Sol a más de 12° bajo el horizonte.
*/
function noche(fecha, lat, lon) {
    const inicio = new Date(fecha.getFullYear(), fecha.getMonth(), fecha.getDate(), fecha.getHours() < 12 ? -12 : 12, 0, 0);
    const muestras = [];
    for (let i = 0; i <= 144; ++i) {
        const t = new Date(inicio.getTime() + i * 600000);
        const s = sol(t);
        const hs = horizonte(s.ar, s.dec, t, lat, lon);
        const hg = horizonte(M31.ar, M31.dec, t, lat, lon);
        muestras.push({ t: t, sol: hs.alt, alt: hg.alt, az: hg.az });
    }
    const oscuras = muestras.filter(m => m.sol < -12);
    const resultado = { muestras: muestras, oscuro: oscuras.length > 0 };
    if (oscuras.length > 0) {
        resultado.anochecer = oscuras[0].t;
        resultado.amanecer = oscuras[oscuras.length - 1].t;
        let mejor = oscuras[0];
        for (const m of oscuras) {
            if (m.alt > mejor.alt) {
                mejor = m;
            }
        }
        resultado.mejor = mejor;
        resultado.visible = oscuras.filter(m => m.alt > 15);
    } else {
        resultado.visible = [];
    }
    return resultado;
}

// La primera noche (hasta un año) en que Andrómeda pasa de 15° ya oscuro.
function proximaNoche(fecha, lat, lon) {
    for (let dias = 7; dias <= 371; dias += 7) {
        const otra = new Date(fecha.getTime() + dias * 86400000);
        if (noche(otra, lat, lon).visible.length > 0) {
            return otra;
        }
    }
    return null;
}

// Lo más alto que sube Andrómeda desde esta latitud, sea de día o de noche.
function alturaMaxima(lat) {
    return 90 - Math.abs(lat - M31.dec);
}

function direccion(az, espanol) {
    const es = ["el norte", "el noreste", "el este", "el sureste", "el sur", "el suroeste", "el oeste", "el noroeste"];
    const en = ["the north", "the northeast", "the east", "the southeast", "the south", "the southwest", "the west", "the northwest"];
    const i = Math.round(normal(az) / 45) % 8;
    return espanol ? es[i] : en[i];
}
