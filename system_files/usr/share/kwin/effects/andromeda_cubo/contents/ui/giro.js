.pragma library
/*
    Cómo gira el Cubo: seis posturas derechas, un resorte que lo lleva a la que toca, el empujón de quien lo
    arrastra y la tirada, como dado. No sabe nada de ventanas ni de dibujo: solo números, y así se puede probar.

    Las caras van como en un dado: las opuestas suman siete. Aquí se cuentan desde cero.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

const X = [1, 0, 0], Y = [0, 1, 0];
const FUERZA = 62, FRENO = 11.6;                                        // del resorte
const LADEO = 0.36, VUELTA = -0.52;                                     // cómo se ve de lejos: un poco de arriba y de lado
const TAN = Math.tan(Math.PI / 12);                                     // la mitad de lo que abarca la cámara, igual que en cubo.frag
const REBOTES = [[0, 0.52, 0.62], [0.52, 0.84, 0.20], [0.84, 1.02, 0.06]];   // de cuándo a cuándo, y qué tan alto

// ── Cuaterniones: [x, y, z, w] ──
function eje(v, a) {
    const s = Math.sin(a / 2);
    return [v[0] * s, v[1] * s, v[2] * s, Math.cos(a / 2)];
}
function por(a, b) {
    return [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
            a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
}
function inverso(a) {
    return [-a[0], -a[1], -a[2], a[3]];
}
function parejo(a) {
    const l = Math.hypot(a[0], a[1], a[2], a[3]) || 1;
    return a.map((n) => n / l);
}
function lleva(q, v) {
    const p = por(por(q, [v[0], v[1], v[2], 0]), inverso(q));
    return [p[0], p[1], p[2]];
}

// ── Las seis posturas ──
const PONE = [eje(Y, 0), eje(Y, Math.PI / 2), eje(X, -Math.PI / 2), eje(X, Math.PI / 2), eje(Y, -Math.PI / 2), eje(Y, Math.PI)];
const VER = PONE.map(inverso);                                          // cómo girarlo para ver esa cara derecha
const NORMAL = PONE.map((q) => lleva(q, [0, 0, 1]));

function nuevo(cara) {
    return { q: VER[cara].slice(), w: [0, 0, 0], cara: cara, tomado: false, dado: null, acerca: 0, alto: 0 };
}
function ladeo(e) {
    const k = 1 - e.acerca;
    return por(eje(X, LADEO * k), eje(Y, VUELTA * k));
}
// Gira lo que se ve en la pantalla: el eje es del mundo, no del Cubo.
function girar(e, v, a) {
    const l = ladeo(e);
    e.q = parejo(por(por(por(inverso(l), eje(v, a)), l), e.q));
}
function deFrente(q) {
    let mayor = -9, cual = 0;
    NORMAL.forEach((n, i) => {
        const z = lleva(q, n)[2];
        if (z > mayor) {
            mayor = z;
            cual = i;
        }
    });
    return cual;
}
function ver(e, cara, ya) {
    e.cara = cara;
    if (ya) {
        e.q = VER[cara].slice();
        e.w = [0, 0, 0];
    }
}
// La que queda hacia ese lado: x a la derecha, y hacia arriba.
function vecina(e, x, y) {
    let mayor = 0.5, cual = e.cara;
    NORMAL.forEach((n, i) => {
        const v = lleva(VER[e.cara], n), hacia = v[0] * x + v[1] * y;
        if (hacia > mayor) {
            mayor = hacia;
            cual = i;
        }
    });
    return cual;
}

// ── Con la mano ──
function tomar(e) {
    e.tomado = true;
    e.dado = null;
    e.w = [0, 0, 0];
}
function mover(e, dx, dy, dt, lado) {
    const l = Math.hypot(dx, dy), a = l / Math.max(90, lado * 0.62);
    if (a < 1e-5) {
        return;
    }
    const v = [dy / l, dx / l, 0], f = Math.min(1, dt / 0.05), rapido = Math.min(13, a / Math.max(0.008, dt));
    girar(e, v, a);
    e.w = e.w.map((n, i) => n + (v[i] * rapido - n) * (0.35 + 0.4 * f));
}
// Al soltarlo sigue un poco, y cae en la cara que iba a quedar de frente.
function soltar(e, quieto) {
    e.tomado = false;
    if (quieto) {
        e.w = [0, 0, 0];
    }
    const s = Math.hypot(...e.w), l = ladeo(e);
    let q = e.q;
    if (s > 0.01) {
        q = por(por(por(inverso(l), eje(e.w.map((n) => n / s), Math.min(2.4, s * 0.21))), l), q);
    }
    e.cara = deFrente(q);
    return e.cara;
}
function tirar(e, cara, suerte) {
    e.dado = { t: 0, cara: cara, golpes: 0 };
    e.tomado = false;
    e.w = [8 + suerte[0] * 7, (suerte[1] < 0.5 ? -1 : 1) * (9 + suerte[2] * 6), (suerte[3] - 0.5) * 9];
}

// ── En la repisa ──
// Ahí el Cubo está de pie: solo da vueltas sobre su base. `a` es cuánto ha girado.
const DE_PIE = [0, 1, 5, 4];
function anguloDe(cara) {
    return -Math.max(0, DE_PIE.indexOf(cara)) * Math.PI / 2;
}
function caraDePie(a) {
    return DE_PIE[((Math.round(-a / (Math.PI / 2)) % 4) + 4) % 4];
}
function dePie(a) {
    return { q: eje(Y, a), acerca: 0 };
}
// Las cuatro esquinas de abajo, en pixeles desde su centro: ahí van su sombra y la luz que cae en la tabla.
function huella(a, lado, alta) {
    const D = alta / (lado * TAN), q = por(ladeo({ acerca: 0 }), eje(Y, a));
    return [[-1, 1], [1, 1], [1, -1], [-1, -1]].map(([x, z]) => {
        const p = lleva(q, [x * 0.97, -0.99, z * 0.97]), k = D / (D + 1 - p[2]) * lado / 2;
        return [p[0] * k, -p[1] * k];
    });
}

// Avanza el tiempo. Regresa lo que pasó: { golpe: 1 o 2 } cuando pega, { cayo: true } al caer.
function paso(e, dt) {
    const sale = {};
    if (e.dado) {
        const d = e.dado, s = Math.hypot(...e.w);
        d.t += dt;
        if (s > 0.001) {
            girar(e, e.w.map((n) => n / s), s * dt);
        }
        e.w = e.w.map((n) => n * Math.pow(0.42, dt));
        e.alto = 0;
        REBOTES.forEach(([a, b, h], i) => {
            if (d.t >= a && d.t < b) {
                const u = (d.t - a) / (b - a);
                e.alto = 4 * h * u * (1 - u);
                if (i > d.golpes) {
                    d.golpes = i;
                    sale.golpe = i;
                }
            }
        });
        if (d.t >= REBOTES[REBOTES.length - 1][1]) {
            e.dado = null;
            e.alto = 0;
            e.cara = d.cara;
            sale.cayo = true;
        }
    } else if (!e.tomado) {
        for (let r = dt; r > 0; r -= 1 / 120) {
            const h = Math.min(r, 1 / 120), l = ladeo(e);
            let f = por(por(por(l, VER[e.cara]), inverso(e.q)), inverso(l));      // lo que falta para llegar
            if (f[3] < 0) {
                f = f.map((n) => -n);
            }
            const a = 2 * Math.acos(Math.min(1, f[3])), s = Math.sqrt(Math.max(0, 1 - f[3] * f[3])) || 1;
            e.w = e.w.map((n, i) => (n + (s > 1e-6 ? f[i] / s * a : 0) * FUERZA * h) * Math.exp(-FRENO * h));
            const m = Math.hypot(...e.w);
            if (m > 1e-5) {
                girar(e, e.w.map((n) => n / m), m * h);
            }
        }
    }
    return sale;
}
function falta(e) {
    const p = por(VER[e.cara], inverso(e.q));
    return 2 * Math.acos(Math.min(1, Math.abs(p[3])));
}
function quieto(e) {
    return !e.tomado && !e.dado && Math.hypot(...e.w) < 0.004 && falta(e) < 0.002;
}

// ── Para dibujarlo ──
// Por renglones, como los pide Qt.matrix4x4: del Cubo al mundo.
function matriz(e) {
    const [x, y, z, w] = parejo(por(ladeo(e), e.q));
    return [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0,
            2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0,
            2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0,
            0, 0, 0, 1];
}
// La mitad del alto de lo que se ve en cada pantalla. De lejos, lo que mide el hueco; de cerca, lo justo para que
// quede del tamaño exacto de la pantalla de verdad.
function alto(acerca, lado, alta) {
    const lejos = alta / (lado * TAN);
    return 0.775 + (alta / (lado * lejos / (lejos + 0.05)) - 0.775) * acerca;
}
// El lado que llena la pantalla, y cómo se llega: por proporción, para que se acerque parejo.
function lado(acerca, reposo, ancha, alta) {
    return reposo * Math.pow(1.05 * Math.max(ancha, alta) / 0.775 / reposo, acerca);
}
// Qué cara hay debajo de ese punto, o -1.
function golpea(e, px, py, v) {
    const D = v.alta / (v.lado * TAN), R = inverso(parejo(por(ladeo(e), e.q)));
    const o = lleva(R, [0, 0, 1 + D]), d = lleva(R, [(px - v.x) * 2 / v.lado, (v.y - py) * 2 / v.lado, -D]);
    let entra = -1e9, sale = 1e9, cual = -1;
    for (let i = 0; i < 3; ++i) {
        if (Math.abs(d[i]) < 1e-9) {
            if (Math.abs(o[i]) > 1) {
                return -1;
            }
            continue;
        }
        const a = (-1 - o[i]) / d[i], b = (1 - o[i]) / d[i];
        if (Math.min(a, b) > entra) {
            entra = Math.min(a, b);
            cual = i;
        }
        sale = Math.min(sale, Math.max(a, b));
    }
    if (entra > sale || cual < 0) {
        return -1;
    }
    const lado_ = o[cual] + d[cual] * entra > 0 ? 1 : -1;
    return NORMAL.findIndex((n) => Math.abs(n[cual] - lado_) < 0.01);
}
function suave(t) {
    return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}
