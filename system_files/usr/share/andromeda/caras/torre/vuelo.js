.pragma library

/*
    Los vuelos de Cabinas: por dónde va cada nave y a qué hora. Todo en metros y segundos, con la estación en el
    origen y el piso del muelle a la altura cero: x a la derecha, y hacia arriba, z hacia el fondo (lo mismo que
    sombras/orbita.frag y sombras/naves.frag).

    Una cabina es una nave en su lugar del muelle. Cuando le toca un encargo se suelta y flota encima, con los
    motores tibios: ahí espera a que su agente lo lea. Entonces sale y da vueltas frente al planeta mientras
    trabaja. Al entregarlo regresa, se voltea para frenar con los motores y se posa donde estaba.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

// El muelle: la primera nave va un poco a la izquierda del centro: así ninguna queda detrás del parteluz, y Sudo
// no tapa a la última. ORILLA, hasta dónde llega el piso; ahí hay postes y tanques: se pasa por encima.
const PUERTAS = 6, PRIMERA = -16, SEPARA = 32, FONDO = 238, ORILLA = 292;
const PARADO = 4.1, FLOTA = 10.5, LIBRA = 21;          // la altura del centro de una nave: posada, suelta y para pasar por la orilla
// Dan vueltas en un aro ladeado, con el planeta detrás.
const VUELTA = { x: -90, y: 74, z: 1210, radio: 250, ladeo: 0.36, cada: 3, va: 56 };
const VOLTEA = 3.4;                                    // segundos en darse la vuelta para frenar

function puerta(i) {
    return PRIMERA + SEPARA * i;
}

// Corta las esquinas de un camino, sin mover sus puntas. Cada punto lleva también la velocidad ahí.
function redondear(p, veces) {
    for (let k = 0; k < veces; k++) {
        const q = [p[0]];
        for (let i = 0; i < p.length - 1; i++) {
            const mezcla = (f) => p[i].map((v, j) => v + (p[i + 1][j] - v) * f);
            if (i > 0) {
                q.push(mezcla(0.25));
            }
            if (i < p.length - 2) {
                q.push(mezcla(0.75));
            }
        }
        q.push(p[p.length - 1]);
        p = q;
    }
    return p;
}

// Un camino con su horario: en qué segundo pasa por cada punto.
function itinerario(puntos) {
    const p = redondear(puntos, 4), t = [0];
    for (let i = 1; i < p.length; i++) {
        const tramo = Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1], p[i][2] - p[i - 1][2]);
        t.push(t[i - 1] + tramo / Math.max(1.2, (p[i][3] + p[i - 1][3]) / 2));
    }
    return { p: p, t: t, dura: t[t.length - 1] };
}

function punto(r, t) {
    t = Math.max(0, Math.min(r.dura, t));
    let a = 0, b = r.t.length - 1;
    while (b - a > 1) {
        const m = (a + b) >> 1;
        if (r.t[m] <= t) {
            a = m;
        } else {
            b = m;
        }
    }
    const f = (t - r.t[a]) / Math.max(1e-6, r.t[b] - r.t[a]);
    return r.p[a].map((v, j) => v + (r.p[b][j] - v) * f);
}

// Hacia dónde apunta la nariz, de una vuelta completa a la más corta.
function giro(de, a) {
    return Math.atan2(Math.sin(a - de), Math.cos(a - de));
}

function suave(a, b, x) {
    x = Math.max(0, Math.min(1, (x - a) / (b - a)));
    return x * x * (3 - 2 * x);
}

// Dónde va en ese momento del camino y cómo se inclina.
function en(r, t) {
    const antes = punto(r, t - 0.35), ahora = punto(r, t), luego = punto(r, t + 0.35), mas = punto(r, t + 1.05);
    const dx = luego[0] - antes[0], dy = luego[1] - antes[1], dz = luego[2] - antes[2], plano = Math.hypot(dx, dz);
    const rumbo = plano > 0.05 ? Math.atan2(dx, dz) : 0;
    const vira = plano > 0.05 && Math.hypot(mas[0] - luego[0], mas[2] - luego[2]) > 0.05 ? giro(rumbo, Math.atan2(mas[0] - luego[0], mas[2] - luego[2])) : 0;
    const libre = suave(0.05, 6, plano);                 // de subida, derechita: no apunta al techo
    return { x: ahora[0], y: ahora[1], z: ahora[2], rumbo: rumbo * suave(0.05, 0.6, plano), cabeceo: Math.atan2(dy, Math.max(plano, 0.05)) * 0.8 * libre,
        alabeo: Math.max(-0.6, Math.min(0.6, vira * 2.0)) * libre };
}

const guardados = {};
function guardado(cual, i, hacer) {
    const clave = cual + i;
    if (!guardados[clave]) {
        guardados[clave] = itinerario(hacer());
    }
    return guardados[clave];
}

// Se suelta y flota encima de su lugar.
function ida(i) {
    const x = puerta(i);
    return guardado("ida", i, () => [[x, PARADO, FONDO, 0], [x, PARADO + 2.4, FONDO, 3], [x, FLOTA, FONDO, 0]]);
}

// Sube, pasa por encima de la orilla, se aleja y se une a las que dan vueltas.
function sube(i) {
    const x = puerta(i), aro = espera(i, 0);
    return guardado("sube", i, () => [[x, FLOTA, FONDO, 0], [x, LIBRA - 2, FONDO + 3, 7], [x, LIBRA + 1, FONDO + 30, 20], [x + 2, LIBRA + 3, ORILLA + 50, 40], [x * 0.8 + 40, 34, 500, 80], [x * 0.4 + 170, 58, 800, 130],
        [330, 96, 1130, 150], [300, 140, 1370, 130], [aro.x + 150, aro.y, aro.z + 12, 90], [aro.x, aro.y, aro.z, VUELTA.va]]);
}

// Dando vueltas, contra el reloj visto desde arriba. A los cero segundos va por el fondo, hacia la izquierda.
function espera(i, t) {
    const a = t * VUELTA.va / VUELTA.radio, s = Math.sin(a), c = Math.cos(a), hondo = Math.cos(VUELTA.ladeo), alto = Math.sin(VUELTA.ladeo);
    return { x: VUELTA.x - s * VUELTA.radio, y: VUELTA.y + VUELTA.cada * i + c * VUELTA.radio * alto, z: VUELTA.z + c * VUELTA.radio * hondo,
        rumbo: Math.atan2(-c, -s * hondo), cabeceo: Math.asin(-s * alto) * 0.9, alabeo: -0.42 };
}

// Lo que falta para volver a pasar por donde se sale del aro: el frente, hacia la derecha.
function para_salir(t) {
    const vuelta = 2 * Math.PI * VUELTA.radio / VUELTA.va, salida = vuelta / 2;
    return ((salida - t % vuelta) + vuelta) % vuelta;
}

// Sale del aro, viene de regreso, se voltea a medio camino para frenar con los motores, y baja a su lugar.
function baja(i) {
    const x = puerta(i), aro = espera(i, Math.PI * VUELTA.radio / VUELTA.va);
    const r = guardado("baja", i, () => [[aro.x, aro.y, aro.z, VUELTA.va], [aro.x + 150, aro.y + 8, aro.z - 6, 80], [250, 44, 985, 95], [x * 0.5 + 330, 52, 930, 95], [x * 0.7 + 300, 54, 790, 85], [x + 90, 48, 660, 70],
        [x + 14, 40, 520, 52], [x, 30, 400, 34], [x, LIBRA + 3, ORILLA + 18, 20], [x, LIBRA, FONDO + 14, 9], [x, LIBRA - 6, FONDO, 6], [x, PARADO + 2, FONDO, 3], [x, PARADO, FONDO, 0]]);
    if (r.voltea === undefined) {
        r.voltea = r.t[r.p.findIndex((p) => p[2] < 780 && p[0] < x * 0.7 + 299)];
    }
    return r;
}

// Se arrepintió antes de salir: de vuelta a su lugar.
function regresa(i) {
    const x = puerta(i);
    return guardado("regresa", i, () => [[x, FLOTA, FONDO, 0], [x, PARADO + 2.4, FONDO, 3], [x, PARADO, FONDO, 0]]);
}

/*
    La nave de una cabina, paso a paso. «quiere» es lo que dice su tira: "puerta" (no tiene), "listo" (nadie la ha
    leído), "aire" (alguien trabaja). Cada paso termina antes de empezar el otro, así que nunca brinca.
*/
function nuevo(i, quiere) {
    return { i: i, paso: quiere, t: quiere === "aire" ? 4.7 * i : 0 };
}

function avanza(a, quiere, dt) {
    // Si ya la llaman, se apura mientras anda lejos: lo bonito es verla llegar.
    dt *= (a.paso === "aire" && quiere !== "aire") || (a.paso === "baja" && a.t < baja(a.i).voltea - 2) ? 2 : 1;
    a.t += dt;
    const llega = (ruta, sigue) => {
        if (a.t >= ruta.dura) {
            a.paso = sigue;
            a.t -= ruta.dura;
        }
    };
    if (a.paso === "puerta" && quiere !== "puerta") {
        a.paso = "ida";
        a.t = 0;
    } else if (a.paso === "ida") {
        llega(ida(a.i), "listo");
    } else if (a.paso === "listo" && quiere !== "listo") {
        a.paso = quiere === "aire" ? "sube" : "regresa";
        a.t = 0;
    } else if (a.paso === "regresa") {
        llega(regresa(a.i), "puerta");
    } else if (a.paso === "sube") {
        llega(sube(a.i), "aire");
    } else if (a.paso === "aire" && quiere !== "aire" && para_salir(a.t) <= dt) {
        a.t = dt - para_salir(a.t);
        a.paso = "baja";
    } else if (a.paso === "baja") {
        llega(baja(a.i), "puerta");
    }
    return a;
}

// Dónde está, hacia dónde apunta, cuánto empujan sus motores y si trae las patas afuera (las dos, de 0 a 1).
function pose(a) {
    let p, r;
    switch (a.paso) {
    case "ida":
        r = ida(a.i);
        p = en(r, a.t);
        p.motor = 0.22 * suave(0, 1.2, a.t);
        p.patas = 1;
        break;
    case "listo":
        p = en(ida(a.i), ida(a.i).dura);
        p.motor = 0.22;
        p.patas = 1;
        break;
    case "sube":
        p = en(sube(a.i), a.t);
        p.motor = 0.22 + 0.78 * suave(0.6, 3.2, a.t) - 0.42 * suave(sube(a.i).dura - 5, sube(a.i).dura, a.t);
        p.patas = 1 - suave(FONDO + 20, ORILLA + 30, p.z);
        break;
    case "aire":
        p = espera(a.i, a.t);
        p.motor = 0.58;
        p.patas = 0;
        break;
    case "baja": {
        r = baja(a.i);
        p = en(r, a.t);
        const k = suave(r.voltea, r.voltea + VOLTEA, a.t);
        p.rumbo += giro(p.rumbo, 0) * k;
        p.cabeceo *= 1 - k;
        p.alabeo = p.alabeo * (1 - k) + 0.5 * Math.sin(Math.PI * k);
        p.motor = 0.58 * (1 - suave(r.voltea - 1, r.voltea, a.t)) + (0.95 - 0.70 * suave(520, 270, p.z)) * suave(r.voltea + VOLTEA - 0.4, r.voltea + VOLTEA + 0.8, a.t) * suave(r.dura, r.dura - 1.4, a.t);
        p.patas = suave(460, 330, p.z);
        break;
    }
    case "regresa":
        r = regresa(a.i);
        p = en(r, a.t);
        p.motor = 0.22 * suave(r.dura, r.dura - 1.2, a.t);
        p.patas = 1;
        break;
    default:
        p = { x: puerta(a.i), y: PARADO, z: FONDO, rumbo: 0, cabeceo: 0, alabeo: 0, motor: 0, patas: 1 };
    }
    return p;
}
