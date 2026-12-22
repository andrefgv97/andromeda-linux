/*
    Una rueda del contador de cinta. La tira trae del 0 al 9 y otra vez el 0, para que al
    pasar del 9 la rueda siga girando hacia el mismo lado.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: rueda

    property url tira
    property url curva
    property int cifra: 0
    property bool calma: false
    property real giro: 0

    width: 32
    height: 44
    clip: true

    onCifraChanged: {
        vuelta.stop();
        if (calma) {
            giro = cifra;
            return;
        }
        if (giro > 9.5) {
            giro = 0;
        }
        // Del 9 al 0 se avanza hasta el segundo 0 de la tira.
        vuelta.to = cifra === 0 && giro > 8.5 ? 10 : cifra;
        vuelta.start();
    }

    NumberAnimation {
        id: vuelta
        target: rueda
        property: "giro"
        duration: 320
        easing.type: Easing.OutBack
        easing.overshoot: 0.8
        onFinished: if (rueda.giro > 9.5) rueda.giro = 0
    }

    Image {
        width: 32
        height: 484
        y: -44 * rueda.giro
        source: rueda.tira
    }

    Image { anchors.fill: parent; source: rueda.curva }
}
