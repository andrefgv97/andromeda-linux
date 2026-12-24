/*
    La hora que es allá afuera, y la luz que por eso entra al cuarto. La usan el campo, los aviones, el
    tablero y cada una de sus piezas.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

QtObject {
    id: luz

    property real hora: 12                       // de 0 a 24

    // El sol: sale a la izquierda y se mete a la derecha, siempre donde se alcance a ver por el ventanal.
    readonly property real sale: 6.3
    readonly property real dura: 12.2
    readonly property real dia: (hora - sale) / dura
    readonly property real sol: dia >= 0 && dia <= 1 ? 58 * Math.sin(Math.PI * dia) : -34 * Math.sin(Math.PI * ((hora - sale - dura + 24) % 24) / (24 - dura))
    readonly property real rumbo: dia >= 0 && dia <= 1 ? -0.50 + 1.0 * dia : (hora - sale - dura + 24) % 24 < (24 - dura) / 2 ? 0.50 : -0.50

    function paso(a, b, x) {
        x = Math.max(0, Math.min(1, (x - a) / (b - a)));
        return x * x * (3 - 2 * x);
    }

    // De la noche al mediodía: cinco valores y en medio, lo de en medio.
    function segun(noche, azul, ocaso, dorada, dia) {
        const mezcla = (de, b, f) => de.map((v, i) => v + (b[i] - v) * f);
        let c = mezcla(noche, azul, paso(-16, -6, sol));
        c = mezcla(c, ocaso, paso(-6, 0, sol));
        c = mezcla(c, dorada, paso(0, 9, sol));
        return mezcla(c, dia, paso(9, 28, sol));
    }

    readonly property vector4d ventana: Qt.vector4d(...segun([0.34, 0.38, 0.78, 0.26], [0.62, 0.50, 0.92, 0.42], [1.10, 0.62, 0.50, 0.74], [1.16, 0.88, 0.64, 0.98], [0.98, 1.0, 1.06, 1.12]))
    readonly property real inclina: 0.55 * Math.sin(rumbo) * paso(-6, 4, sol)
    readonly property real focos: 1 - 0.86 * paso(-4, 12, sol)
    readonly property real claro: segun([0.74], [0.80], [0.90], [0.98], [1])[0]     // qué tan claro se ve lo escrito

    // Dónde está cada cosa en el cuarto.
    property real repisa: 390
    property vector4d foco1: Qt.vector4d(300, 620, 470, 0)
    property vector4d foco2: Qt.vector4d(1620, 640, 470, 0)
    property vector4d pantalla: Qt.vector4d(0, 0, 0, 0)
    property vector4d resplandor: Qt.vector4d(0, 0, 0, 0)

    // Un color de los que no pasan por las sombras (las letras, el papel), con la luz de esta hora.
    function tinta(c, cuanto) {
        const k = 1 - (1 - claro) * (cuanto === undefined ? 1 : cuanto), frio = 1 - (1 - claro) * 0.35;
        return Qt.rgba(c.r * k * frio, c.g * k * (0.5 + 0.5 * frio), c.b * k, c.a);
    }
}
