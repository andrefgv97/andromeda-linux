/*
    La partitura: una pluma de ganso escribe el vals del tema Papel, nota por nota, y se moja en el tintero al
    acabar cada renglón. De día alumbra la ventana; de noche, una vela. Ver assets/fondos/partitura.frag,
    partitura.py y modelos/escritorio.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."
import "partitura.js" as Vals

Escena {
    id: escena

    // ── La cámara ── La misma de modelos/escritorio.py
    readonly property var ojo: [0.026, -0.480, 0.590]
    readonly property var frente: [0, 0.650915, -0.759150]
    readonly property var arriba: [0, 0.759150, 0.650915]
    function enFoto(x, y, z) {
        const dx = x - ojo[0], dy = y - ojo[1], dz = z - ojo[2], l = dy * frente[1] + dz * frente[2], k = 0.5 / (l * 0.44522869);
        return [0.5 + dx * k, 0.5 - (dy * arriba[1] + dz * arriba[2]) * k * 16 / 9, l];
    }
    // De la hoja (2048 × 1448) al escritorio, en metros
    function enMesa(x, y) {
        const a = (x / 2048 - 0.5) * 0.350, b = (0.5 - y / 1448) * 0.24746094, c = Math.cos(0.07853982), s = Math.sin(0.07853982);
        return [-0.040 + c * a - s * b, -0.006 + s * a + c * b];
    }

    // ── La hora ──
    readonly property real h: ((hora % 24) + 24) % 24
    function va(a, b, x) {
        const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
        return t * t * (3 - 2 * t);
    }
    readonly property real claro: va(5.7, 8.2, h) * (1 - va(17.4, 19.9, h))
    readonly property real prendida: 1 - va(7.0, 7.6, h) * (1 - va(17.2, 17.8, h))
    readonly property vector4d luzDia: {
        const t = 1 - va(0.25, 0.95, claro), c = [1 - 0.02 * t, 0.985 - 0.23 * t, 0.955 - 0.42 * t], n = [0.016, 0.026, 0.056], k = 0.98 * claro;
        return Qt.vector4d(c[0] * k + n[0], c[1] * k + n[1], c[2] * k + n[2], 1);
    }
    readonly property vector4d luzVela: Qt.vector4d(3.45 * prendida * (1 - 0.55 * claro), 3.75 * prendida * (1 - 0.55 * claro), 4.30 * prendida * (1 - 0.55 * claro), prendida)
    readonly property real soplo: Math.sin(reloj * 0.9 + 1.4 * Math.sin(reloj * 0.37)) * 0.6 + 0.4 * Math.sin(reloj * 2.3 + 1)

    // ── El vals ── Se escribe, se queda un rato y el papel se lo bebe.
    readonly property real acaba: Vals.renglones[3][1]
    readonly property real ciclo: acaba + 40
    readonly property real t: (reloj + 38) % ciclo
    readonly property int renglon: {
        let r = 0;
        while (r < 3 && t >= Vals.renglones[r + 1][0])
            ++r;
        return r;
    }
    readonly property vector4d avanza: {
        const a = Vals.renglones[renglon], d = a[1] - a[0];
        return Qt.vector4d(renglon + 1, Math.min(1.02, (t - a[0]) / d), d, va(acaba + 27, acaba + 35, t));
    }
    // Dónde anda la punta: x, y del escritorio, qué tan alta va y si está adentro del tintero.
    readonly property var tintero: [0.196, -0.0305]
    function enCamino(s) {
        const c = Vals.camino;
        let a = 0, b = c.length - 1;
        while (b - a > 1) {
            const m = (a + b) >> 1;
            if (c[m][0] <= s)
                a = m;
            else
                b = m;
        }
        const p = c[a], q = c[b], u = Math.max(0, Math.min(1, (s - p[0]) / Math.max(0.001, q[0] - p[0])));
        return [p[1] + (q[1] - p[1]) * u, p[2] + (q[2] - p[2]) * u, p[3] + (q[3] - p[3]) * u];
    }
    // Un viaje por el aire de un punto a otro, en arco
    function vuelo(a, b, u, alto) {
        const s = u * u * (3 - 2 * u);
        return [a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s + alto * Math.sin(Math.PI * s), 0];
    }
    readonly property var punta: {
        const boca = [tintero[0], tintero[1], 0.052], fondo = 0.016;
        const r = Vals.renglones[renglon], falta = t - r[1];
        if (falta <= 0) {
            const c = enCamino(t), m = enMesa(c[0], c[1]);
            return [m[0], m[1], c[2] * 0.0075, 0];
        }
        const c = enCamino(r[1] - 0.01), m = enMesa(c[0], c[1]), desde = [m[0], m[1], 0];
        const sigue = renglon < 3 ? enCamino(Vals.renglones[renglon + 1][0]) : enCamino(0), n = enMesa(sigue[0], sigue[1]), hasta = [n[0], n[1], 0];
        const espera = renglon < 3 ? 1.2 : ciclo - acaba - 3.0;                  // cuánto se queda adentro
        if (falta < 1.25)
            return vuelo(desde, boca, falta / 1.25, 0.030);
        if (falta < 1.25 + espera) {
            const u = falta - 1.25, baja = Math.min(1, u / 0.35) * Math.min(1, (espera - u) / 0.35);
            return [boca[0], boca[1], boca[2] + (fondo - boca[2]) * (baja * baja * (3 - 2 * baja)), 1];
        }
        const queda = (renglon < 3 ? Vals.renglones[renglon + 1][0] : ciclo) - r[1] - 1.25 - espera;
        return vuelo(boca, hasta, Math.min(1, (falta - 1.25 - espera) / queda), 0.034);
    }

    component Foto: Image {
        smooth: true
        mipmap: true
        visible: false
    }
    Foto { id: conSol; source: Qt.resolvedUrl("../../images/partitura/mesa-dia.webp") }
    Foto { id: conVela; source: Qt.resolvedUrl("../../images/partitura/mesa-vela.webp") }
    Foto { id: laTinta; mipmap: false; source: Qt.resolvedUrl("../../images/partitura/tinta.png") }
    Foto { id: plumaConSol; source: Qt.resolvedUrl("../../images/partitura/pluma-dia.webp") }
    Foto { id: plumaConVela; source: Qt.resolvedUrl("../../images/partitura/pluma-vela.webp") }
    Foto { id: suSombra; source: Qt.resolvedUrl("../../images/partitura/sombra.webp") }

    Revelado {
        anchors.fill: parent
        puntos: escena.puntos
        exposicion: 1.42
        resplandor: 0.16
        viveza: 1.03
        gama: 1.95
        conserva: 0.45

        ShaderEffect {
            readonly property var p: escena.punta
            readonly property var enPantalla: escena.enFoto(p[0], p[1], p[2])
            readonly property var boca: escena.enFoto(escena.tintero[0], escena.tintero[1], 0.0400)
            // La sombra se separa de la punta cuando la pluma se levanta: con la ventana, hacia acá; con la vela, al otro lado de la flama.
            readonly property var conVentana: escena.enFoto(p[0] + p[2] * 0.86, p[1] - p[2] * 1.21, 0)
            readonly property real aleja: p[2] / Math.max(0.03, 0.106 - p[2])
            readonly property var conFlama: escena.enFoto(p[0] + (p[0] - 0.292) * aleja, p[1] + (p[1] - 0.148) * aleja, 0)

            property real reloj: escena.reloj
            property real titila: 1 + 0.045 * Math.sin(reloj * 7.3 + 2 * Math.sin(reloj * 1.7)) + 0.035 * Math.sin(reloj * 12.7) - 0.05 * Math.abs(escena.soplo)
            property real mece: escena.soplo
            property vector2d lienzo: Qt.vector2d(width, height)
            property vector4d dia: escena.luzDia
            property vector4d vela: escena.luzVela
            property vector4d avanza: escena.avanza
            property vector4d pluma: Qt.vector4d(enPantalla[0], enPantalla[1], 0.7564297 / enPantalla[2], p[3] > 0 ? boca[1] : 9)
            property vector4d pisos: Qt.vector4d(conVentana[0], conVentana[1], conFlama[0], conFlama[1])
            property real ladea: 0.030 * Math.sin(reloj * 5.1) * (p[2] < 0.008 ? 1 : 0.3) + 0.020 * Math.sin(reloj * 1.3)
            property real ondea: 0.6 * Math.sin(reloj * 2.2) + 0.4 * Math.sin(reloj * 3.9 + 1)
            property var mesaDia: conSol
            property var mesaVela: conVela
            property var tinta: laTinta
            property var plumaDia: plumaConSol
            property var plumaVela: plumaConVela
            property var sombra: suSombra
            anchors.fill: parent
            blending: false
            fragmentShader: Qt.resolvedUrl("../../sombras/partitura.frag.qsb")
        }
    }
}
