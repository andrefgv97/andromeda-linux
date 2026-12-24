.pragma library

/*
    Los vuelos de la torre de Cabinas: por dónde va cada avión y a qué hora. Todo en metros y segundos, con la
    torre en el origen: x a la derecha, y hacia arriba, z hacia el fondo (lo mismo que sombras/campo.frag).

    Una cabina es un avión en su puerta. Cuando le toca un encargo se asoma, con los motores encendidos, y ahí
    espera a que su agente lo lea; entonces rueda, despega y da vueltas mientras trabaja. Al entregarlo,
    aterriza y vuelve a su puerta.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

// La pista: dónde empieza su eje, hacia dónde va y cuánto mide.
const PISTA = { x: -215, z: 330, ux: 0.5736, uz: 0.8192, largo: 1500 };
// La plataforma: su orilla de cerca, la de lejos y la izquierda. La primera puerta va un poco a la izquierda
// del centro: así ningún avión queda detrás del parteluz, y Sudo no tapa a la última.
const PLATAFORMA = { cerca: 186, lejos: 292, izquierda: -86 };
const PUERTAS = 6, PRIMERA = -16, SEPARA = 32, FONDO = 238, PARADO = 4.1;       // la altura del centro de un avión en tierra
const FRENTE = PLATAFORMA.lejos - 14, ENTRADA = PLATAFORMA.cerca + 13, SALE = 17;
const VUELTA = { x: -270, z: 1850, radio: 350, alto: 100, cada: 14, va: 78 };         // a esa altura caben todos en el vidrio

function eje(s, y, v) {
    return [PISTA.x + PISTA.ux * s, y === undefined ? PARADO : y, PISTA.z + PISTA.uz * s, v];
}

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
    const p = redondear(puntos, 4), t = [0], d = [0];
    for (let i = 1; i < p.length; i++) {
        const tramo = Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1], p[i][2] - p[i - 1][2]);
        d.push(d[i - 1] + tramo);
        t.push(t[i - 1] + tramo / Math.max(1.5, (p[i][3] + p[i - 1][3]) / 2));
    }
    return { p: p, t: t, d: d, dura: t[t.length - 1] };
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
    const rumbo = r.reversa ? 0 : plano > 1e-4 ? Math.atan2(dx, dz) : 0;
    const vira = Math.hypot(mas[0] - luego[0], mas[2] - luego[2]) > 1e-4 ? giro(rumbo, Math.atan2(mas[0] - luego[0], mas[2] - luego[2])) : 0;
    const aire = suave(PARADO + 2, PARADO + 60, ahora[1]);
    return { x: ahora[0], y: ahora[1], z: ahora[2], rumbo: rumbo, cabeceo: plano > 1e-4 ? Math.atan2(dy, plano) * 0.9 : 0, alabeo: Math.max(-0.52, Math.min(0.52, vira * 2.2)) * aire,
        tren: 1 - suave(PARADO + 14, PARADO + 70, ahora[1]) };
}

const guardados = {};
function guardado(cual, i, hacer) {
    const clave = cual + i;
    if (!guardados[clave]) {
        guardados[clave] = itinerario(hacer());
    }
    return guardados[clave];
}

// Se asoma de su puerta.
function ida(i) {
    const x = puerta(i);
    return guardado("ida", i, () => [[x, PARADO, FONDO, 0], [x, PARADO, FONDO + 8, 7], [x, PARADO, FONDO + SALE, 0]]);
}

// Rueda a la pista, despega, se aleja y se une a los que dan vueltas.
function sube(i) {
    const x = puerta(i), llega = espera(i, 0), hasta = (y) => Math.min(y, llega.y);
    return guardado("sube", i, () => [[x, PARADO, FONDO + SALE, 0], [x, PARADO, FONDO + SALE + 6, 14], [x, PARADO, FRENTE, 26], [x - 26, PARADO, FRENTE, 42], [PLATAFORMA.izquierda + 34, PARADO, FRENTE, 54],
        eje(6, PARADO, 34), eje(50, PARADO, 26), eje(110, PARADO, 40), eje(240, PARADO, 66), eje(430, PARADO, 92), eje(560, PARADO + 1, 104), eje(760, 32, 118), eje(1100, hasta(92), 145), eje(1560, hasta(160), 185),
        [760, llega.y, 2160, 200], [420, llega.y, 2400, 185], [VUELTA.x + 330, llega.y, VUELTA.z + VUELTA.radio + 70, 150], [VUELTA.x + 170, llega.y, VUELTA.z + VUELTA.radio, 100], [VUELTA.x, llega.y, VUELTA.z + VUELTA.radio, VUELTA.va]]);
}

// Dando vueltas, contra el reloj visto desde arriba. A los cero segundos va por el fondo, hacia la izquierda.
function espera(i, t) {
    const a = t * VUELTA.va / VUELTA.radio, y = VUELTA.alto + VUELTA.cada * i;
    const x = VUELTA.x - Math.sin(a) * VUELTA.radio, z = VUELTA.z + Math.cos(a) * VUELTA.radio;
    return { x: x, y: y, z: z, rumbo: Math.atan2(-Math.cos(a), -Math.sin(a)), cabeceo: 0, alabeo: -0.36, tren: 0 };
}

// Lo que falta para volver a pasar por donde se sale de las vueltas: el frente, hacia la derecha.
function para_salir(t) {
    const vuelta = 2 * Math.PI * VUELTA.radio / VUELTA.va, salida = vuelta / 2;
    return ((salida - t % vuelta) + vuelta) % vuelta;
}

// Sale de las vueltas, se forma, aterriza y rueda a su puerta.
function baja(i) {
    const x = puerta(i), y = VUELTA.alto + VUELTA.cada * i, desde = (alto) => Math.min(y, alto);
    return guardado("baja", i, () => [[VUELTA.x, y, VUELTA.z - VUELTA.radio, VUELTA.va], [VUELTA.x + 230, y, VUELTA.z - VUELTA.radio, 130], [700, desde(205), 1640, 250], [1650, desde(200), 1980, 280], [2380, desde(196), 2520, 230], [2520, desde(188), 3160, 200], eje(3700, desde(172), 190), eje(2850, desde(112), 190), eje(2000, 62, 150),
        eje(1450, 34, 118), eje(1010, 12, 96), eje(860, PARADO + 0.6, 90), eje(780, PARADO, 84), eje(520, PARADO, 62), eje(300, PARADO, 44), eje(120, PARADO, 32), eje(34, PARADO, 26), ...a_la_puerta(x)]);
}

function a_la_puerta(x) {
    return [[PLATAFORMA.izquierda + 22, PARADO, FRENTE + 6, 40], [PLATAFORMA.izquierda + 26, PARADO, ENTRADA + 22, 34], [PLATAFORMA.izquierda + 48, PARADO, ENTRADA, 34], [Math.max(PLATAFORMA.izquierda + 60, x - 26), PARADO, ENTRADA, 30], [x, PARADO, ENTRADA + 2, 16],
        [x, PARADO, ENTRADA + 22, 11], [x, PARADO, FONDO, 0]];
}

// Se arrepintió antes de rodar: de vuelta a su puerta, en reversa.
function regresa(i) {
    const x = puerta(i), r = guardado("regresa", i, () => [[x, PARADO, FONDO + SALE, 0], [x, PARADO, FONDO + 8, 5], [x, PARADO, FONDO, 0]]);
    r.reversa = true;
    return r;
}

function en_puerta(i) {
    return { x: puerta(i), y: PARADO, z: FONDO, rumbo: 0, cabeceo: 0, alabeo: 0, tren: 1 };
}

/*
    El avión de una cabina, paso a paso. «quiere» es lo que dice su tira: "puerta" (no tiene), "listo" (nadie la ha
    leído), "aire" (alguien trabaja). Cada paso termina antes de empezar el otro, así que nunca brinca.
*/
function nuevo(i, quiere) {
    return { i: i, paso: quiere, t: quiere === "aire" ? 7 * i : 0 };
}

function avanza(a, quiere, dt) {
    // Si ya lo llaman a aterrizar, se apura mientras anda lejos: lo bonito es verlo llegar.
    dt *= (a.paso === "aire" && quiere !== "aire") || (a.paso === "baja" && a.t < 17) ? 2 : 1;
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

function pose(a) {
    let p;
    switch (a.paso) {
    case "ida":
        p = en(ida(a.i), a.t);
        break;
    case "listo":
        p = en(ida(a.i), ida(a.i).dura);
        break;
    case "sube":
        p = en(sube(a.i), a.t);
        break;
    case "aire":
        p = espera(a.i, a.t);
        break;
    case "baja":
        p = en(baja(a.i), a.t);
        break;
    case "regresa":
        p = en(regresa(a.i), a.t);
        break;
    default:
        p = en_puerta(a.i);
    }
    // Los faros: para rodar, bajitos; para despegar y aterrizar, completos.
    const lejos = Math.hypot(p.x, p.z);
    p.faros = a.paso === "puerta" ? 0 : a.paso === "aire" ? 0 : a.paso === "sube" ? (a.t < 1 ? 0.35 : 1) * (1 - suave(120, 260, p.y)) : a.paso === "baja" ? (p.y > PARADO + 1 ? suave(4100, 3000, lejos) : 0.6) : a.paso === "listo" ? 0.35 : 0.45;
    return p;
}
