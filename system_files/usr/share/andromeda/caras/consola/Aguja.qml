/*
    Un medidor de aguja. La carátula se enciende cuando suena algo, como un foco: no de golpe.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: medidor

    property real valor: 0                       // 1 es 0 VU
    property bool prendido: false
    property bool quieto: false
    readonly property real k: width / 840

    height: width * 580 / 840

    Image { x: 60 * medidor.k; y: 60 * medidor.k; width: 720 * medidor.k; height: 460 * medidor.k; source: "imagenes/vu-apagado.webp"; mipmap: true }
    Image {
        x: 60 * medidor.k
        y: 60 * medidor.k
        width: 720 * medidor.k
        height: 460 * medidor.k
        source: "imagenes/vu.webp"
        mipmap: true
        opacity: medidor.prendido ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { enabled: !medidor.quieto; NumberAnimation { duration: medidor.prendido ? 420 : 900; easing.type: Easing.InOutQuad } }
    }

    // La aguja nace debajo de la tapa, en 420, 534.
    component Palito: Rectangle {
        property real corre: 0
        x: (420 + corre) * medidor.k - width / 2
        y: (534 + corre) * medidor.k - height
        width: Math.max(1.2, 5 * medidor.k)
        height: 356 * medidor.k
        transformOrigin: Item.Bottom
        rotation: -46 + 92 * Math.min(1.04, medidor.valor / 1.4125)
        antialiasing: true
        Behavior on rotation { enabled: !medidor.quieto; NumberAnimation { duration: 50 } }
    }
    Palito { corre: 9; color: "#000000"; opacity: 0.28 }
    Palito { color: "#17100b" }

    Image { anchors.fill: parent; source: "imagenes/vu-marco.webp"; mipmap: true }
    Image { x: 60 * medidor.k; y: 60 * medidor.k; width: 720 * medidor.k; height: 460 * medidor.k; source: "imagenes/vidrio.webp"; mipmap: true }
}
