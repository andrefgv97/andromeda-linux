/*
    Siete gotas, una por cada metal, que ruedan al centro, se juntan en una sola y se vuelven a separar.
    De noche son de mercurio sobre laca negra; de día, de oro sobre pergamino. Ver assets/fondos/azogue.frag.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    readonly property bool dia: variante === "dia"
    readonly property var pesos: [0.054, 0.046, 0.059, 0.042, 0.050, 0.044, 0.052]
    readonly property real vuelta: 72       // salen de sus signos, 24 s; juntas, 12; se separan y pasan al signo que sigue
    readonly property real casa: 0.397
    readonly property real medio: 0.035     // el círculo de adentro queda un poco abajo del centro de la figura

    function entre(x, a, b) {
        const k = Math.max(0, Math.min(1, (x - a) / (b - a)));
        return k * k * (3 - 2 * k);
    }

    // Todo sale de la hora de su reloj: a la misma hora, la misma mesa.
    readonly property var todo: {
        const TAU = 2 * Math.PI, t = reloj % vuelta, van = Math.floor(reloj / vuelta) * 2;
        const g = [], e = [];
        let junto = 0, ex = 0, ey = 0, mx = 0, my = 0, onda = [0, 0, 9, 0], enciende = [];
        const pon = (lejos, b, r) => g.push([lejos * Math.sin(b), -lejos * Math.cos(b) + medio * (1 - lejos / casa), r]);
        const angulo = (i, mas) => TAU * (i + van + mas) / 7;
        const sale = i => 3.2 * i, dura = 4.4;

        if (t < 36) {
            for (let i = 0; i < 7; i++) {
                const a = (t - sale(i)) / dura, r = pesos[i];
                if (a > -0.2)
                    enciende.push([(i + van) % 7, entre(a, -0.15, 0.12) * (1 - entre(a, 0.35, 1.9))]);
                if (a <= 0) {           // sigue en su signo, y tiembla un poco antes de salir
                    const b = angulo(i, 0) + 0.006 * Math.sin(reloj * 0.7 + i * 2);
                    pon(casa, b, r);
                    e.push([0.02 * Math.sin(reloj * 1.3 + i), 0.02 * Math.cos(reloj * 1.1 + i * 3)]);
                    continue;
                }
                const p = Math.pow(Math.min(1, a), 2.2), lejos = casa * (1 - p), b = angulo(i, 0) + 0.95 * p;
                const toca = Math.sqrt(junto) + r;
                const m = entre(-lejos, -toca, -0.3 * toca);
                // Hacia dónde va: se estira en esa dirección mientras más corre.
                const corre = 0.10 * Math.min(1, a * 1.4) * (1 - m);
                pon(lejos, b, r * Math.sqrt(1 - m));
                const h = Math.atan2(-Math.cos(b), Math.sin(b));
                e.push([corre * Math.cos(2 * h), corre * Math.sin(2 * h)]);
                if (m > 0) {
                    // Cuándo se tocaron, para el bamboleo de la grande.
                    const cuando = sale(i) + dura * Math.pow(Math.max(0, 1 - toca / casa), 1 / 2.2), s = t - cuando;
                    if (s > 0 && i > 0) {
                        const f = 0.15 * r / 0.053 * Math.exp(-s / 1.15) * Math.cos(TAU * 1.15 * s);
                        ex += f * Math.cos(2 * h);
                        ey += f * Math.sin(2 * h);
                        const q = 0.016 * Math.exp(-s / 0.9) * Math.sin(TAU * 0.8 * s);
                        mx += q * Math.cos(h);
                        my += q * Math.sin(h);
                        if (s < onda[2])
                            onda = [toca * 0.72 * Math.cos(h), toca * 0.72 * Math.sin(h) + medio, s, 0.13 * Math.exp(-s / 1.7)];
                    }
                    junto += r * r * m;
                }
            }
        } else {
            for (let i = 0; i < 7; i++) {
                const r = pesos[i];
                // Primero le salen siete pétalos; el cuello se adelgaza, y luego se van.
                const nace = entre(t, 36, 38.2), queda = entre(t, 36.9, 39.3);
                const va = 1 - Math.pow(1 - Math.max(0, Math.min(1, (t - 37.4) / 6.4)), 3);
                const lejos = 0.045 + 0.085 * nace + (casa - 0.130) * va;
                const b = angulo(i, 1) - 0.62 * (1 - va) + TAU / 7 * entre(t, 47 + i * 0.7, 66 + i * 0.7) + 0.006 * Math.sin(reloj * 0.7 + i * 2) * va;
                pon(lejos, b, r * Math.sqrt(Math.max(0.0001, 0.62 * nace + 0.38 * queda)));
                const h = Math.atan2(-Math.cos(b), Math.sin(b)), s = t - 39.3;
                const f = s < 0 ? 0.15 * queda : 0.15 * Math.exp(-s / 1.3) * Math.cos(TAU * s), c = 0.02;
                e.push([f * Math.cos(2 * h) + c * Math.sin(reloj * 1.3 + i), f * Math.sin(2 * h) + c * Math.cos(reloj * 1.1 + i * 3)]);
                junto += r * r * (1 - 0.30 * nace) * (1 - queda);
            }
        }
        // La del centro, que las va juntando.
        const calma = 0.012;
        g.push([mx + calma * 0.2 * Math.sin(reloj * 0.6), my + medio, Math.sqrt(junto)]);
        e.push([ex + calma * Math.sin(reloj * 0.9), ey + calma * Math.cos(reloj * 0.7)]);

        // Las gotitas que quedan regadas al separarse, y que se traga la siguiente que pasa por ahí.
        const chicas = [[1, 0.0085, 0.24], [3, 0.0060, 0.17], [4, 0.0100, 0.28], [6, 0.0070, 0.20]];
        for (const [i, r, donde] of chicas) {
            const antes = t < 36, p = 1 - donde / casa;
            const b = TAU * (i + van + (antes ? 0 : 2)) / 7 + 0.95 * p + 0.02 * Math.sin(reloj * 0.21 + i);
            let hay = 1, lejos = donde;
            if (antes)
                hay = 1 - entre(t, sale(i) + dura * Math.pow(Math.max(0, p - 0.13), 1 / 2.2), sale(i) + dura * Math.pow(Math.max(0, p - 0.06), 1 / 2.2));
            else {
                hay = entre(t, 38.8, 39.4);
                lejos = 0.10 + (donde - 0.10) * (1 - Math.pow(1 - Math.max(0, Math.min(1, (t - 38.8) / 3)), 3));
            }
            pon(lejos, b, r * hay);
        }
        enciende.sort((a, b) => b[1] - a[1]);
        while (enciende.length < 2)
            enciende.push([0, 0]);
        return { "g": g, "e": e, "onda": onda, "prende": enciende };
    }

    function cuatro(d) {
        const g = todo.g.slice(d, d + 4);
        return Qt.matrix4x4(g[0][0], g[1][0], g[2][0], g[3][0], g[0][1], g[1][1], g[2][1], g[3][1], g[0][2], g[1][2], g[2][2], g[3][2], 0, 0, 0, 0);
    }

    Image {
        id: laMesa
        source: Qt.resolvedUrl("../../images/azogue/" + (escena.dia ? "pergamino" : "laca") + ".jpg")
        mipmap: true
        smooth: true
        visible: false
    }
    Image {
        id: elCuarto
        source: Qt.resolvedUrl("../../images/azogue/laboratorio-" + (escena.dia ? "dia" : "noche") + ".webp")
        mipmap: true
        smooth: true
        visible: false
    }

    Revelado {
        anchors.fill: parent
        puntos: escena.puntos
        exposicion: escena.dia ? 1.14 : 1.5
        resplandor: escena.dia ? 0.30 : 0.75
        viveza: 1.06

        ShaderEffect {
            anchors.fill: parent
            blending: false
            property real proporcion: escena.proporcion
            property real dia: escena.dia ? 1 : 0
            property real reloj: escena.reloj
            property vector2d puntero: Qt.vector2d(escena.px, escena.py)
            // La mancha de sol cruza la mesa durante el día, al revés que el sol; temprano y tarde entra más floja.
            property vector4d sol: {
                const h = Math.max(7.5, Math.min(18.5, escena.hora)), a = (13 - h) / 5.5;
                return Qt.vector4d(-0.10 - 0.52 * a, -0.04 + 0.10 * a * a, 0.47, 1 - 0.35 * a * a);
            }
            property vector4d onda: Qt.vector4d(escena.todo.onda[0], escena.todo.onda[1], escena.todo.onda[2], escena.todo.onda[3])
            property vector4d prende: Qt.vector4d(escena.todo.prende[0][0], escena.todo.prende[0][1], escena.todo.prende[1][0], escena.todo.prende[1][1])
            property matrix4x4 unas: escena.cuatro(0)
            property matrix4x4 otras: escena.cuatro(4)
            property matrix4x4 chicas: escena.cuatro(8)
            property matrix4x4 estira: {
                const e = escena.todo.e;
                return Qt.matrix4x4(e[0][0], e[2][0], e[4][0], e[6][0], e[0][1], e[2][1], e[4][1], e[6][1], e[1][0], e[3][0], e[5][0], e[7][0], e[1][1], e[3][1], e[5][1], e[7][1]);
            }
            property var mesa: laMesa
            property var cuarto: elCuarto
            fragmentShader: Qt.resolvedUrl("../../sombras/azogue.frag.qsb")
        }
    }
}
