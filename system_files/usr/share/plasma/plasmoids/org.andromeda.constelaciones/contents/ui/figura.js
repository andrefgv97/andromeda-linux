// La figura de cada constelación: siempre la misma para la misma canción. Sus estrellas se
// reparten separadas, y una nueva no mueve a las que ya estaban.
//
// SPDX-FileCopyrightText: 2026 Andromeda Linux
// SPDX-License-Identifier: GPL-2.0-or-later
.pragma library

const GRIEGAS = "αβγδεζηθικλμνξοπρστυφχψω";

function dado(texto) {
    let h = 2166136261;
    for (let i = 0; i < texto.length; i++) {
        h = Math.imul(h ^ texto.charCodeAt(i), 16777619);
    }
    return () => {
        h = Math.imul(h ^ (h >>> 15), 2246822507) + 0x6D2B79F5 | 0;
        let t = Math.imul(h ^ (h >>> 13), 3266489909);
        t ^= t >>> 16;
        return (t >>> 0) / 4294967296;
    };
}

// n estrellas dentro de un círculo de radio 1. Cada una queda lo más lejos que se pueda de las anteriores.
function puntos(nombre, n) {
    const azar = dado(nombre), salida = [];
    for (let k = 0; k < n; k++) {
        let mejor = null;
        for (let i = 0; i < 18; i++) {
            const r = Math.sqrt(azar()) * 0.92, a = azar() * 2 * Math.PI;
            const p = { x: r * Math.cos(a) * 0.96, y: r * Math.sin(a) * 0.86 };
            p.lejos = salida.reduce((m, q) => Math.min(m, Math.hypot(p.x - q.x, (p.y - q.y) * 1.25)), k === 0 ? 1 - Math.hypot(p.x + 0.45, p.y + 0.3) : 9);
            if (!mejor || p.lejos > mejor.lejos) {
                mejor = p;
            }
        }
        salida.push({ x: mejor.x, y: mejor.y });
    }
    return salida;
}

// Los trazos que las unen: el camino más corto que las toca a todas y, si son varias, uno más que cierra una vuelta.
function trazos(estrellas, cuales) {
    const usa = (cuales || estrellas.map((_, i) => i)).filter((i) => estrellas[i]), salida = [];
    if (usa.length < 2) {
        return salida;
    }
    const lejos = (a, b) => Math.hypot(estrellas[a].x - estrellas[b].x, estrellas[a].y - estrellas[b].y);
    const dentro = [usa[0]], fuera = usa.slice(1);
    while (fuera.length) {
        let mejor = null;
        for (const a of dentro) {
            for (const b of fuera) {
                if (!mejor || lejos(a, b) < mejor.d) {
                    mejor = { a: a, b: b, d: lejos(a, b) };
                }
            }
        }
        salida.push([mejor.a, mejor.b]);
        dentro.push(mejor.b);
        fuera.splice(fuera.indexOf(mejor.b), 1);
    }
    if (usa.length >= 5) {
        const grado = (i) => salida.filter((t) => t.includes(i)).length;
        const puntas = usa.filter((i) => grado(i) === 1);
        let mejor = null;
        for (const a of puntas) {
            for (const b of usa) {
                if (a !== b && !salida.some((t) => t.includes(a) && t.includes(b)) && (!mejor || lejos(a, b) < mejor.d)) {
                    mejor = { a: a, b: b, d: lejos(a, b) };
                }
            }
        }
        if (mejor && mejor.d < 1.05) {
            salida.push([mejor.a, mejor.b]);
        }
    }
    return salida;
}

// De qué lado de su estrella va cada letrero (1 abajo, −1 arriba) para que no se encimen: se prueba
// cada uno contra los que ya están puestos, las otras estrellas y la orilla de la lente.
function lados(estrellas, tamanos, lente) {
    const r = lente * 0.80, puestos = [], salida = [];
    const encima = (a, b) => Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
    for (let i = 0; i < Math.min(tamanos.length, estrellas.length); i++) {
        const w = tamanos[i][0], h = tamanos[i][1], cx = estrellas[i].x * r, cy = estrellas[i].y * r;
        let mejor = null;
        for (const lado of [1, -1]) {
            const y = lado > 0 ? cy + 12 : cy - 12 - h, borde = Math.max(Math.abs(y), Math.abs(y + h));
            const tope = Math.sqrt(Math.max(400, (lente - 8) * (lente - 8) - borde * borde)), x = Math.max(-tope, Math.min(tope - w, cx - w / 2));
            const caja = [x, y, x + w, y + h];
            let malo = lado < 0 ? 30 : 0;
            malo += puestos.reduce((s, otra) => s + encima(caja, otra) * 3, 0);
            malo += estrellas.slice(0, tamanos.length).reduce((s, e, j) => s + (j === i ? 0 : encima(caja, [e.x * r - 11, e.y * r - 11, e.x * r + 11, e.y * r + 11])), 0);
            malo += borde > lente - 8 ? 4000 : Math.max(0, w - 2 * tope) * 40;
            if (!mejor || malo < mejor.malo) {
                mejor = { malo: malo, lado: lado, caja: caja };
            }
        }
        salida.push(mejor.lado);
        if (w > 0) {
            puestos.push(mejor.caja);
        }
    }
    return salida;
}
