/*
    La taza de peltre. Servirla echa a andar un reloj de 25 minutos sin números: el café va bajando.
    Con cada uno que te terminas, la mesa se queda con un aro más.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: taza

    property real nivel: 0                       // 1 llena, 0 vacía
    property bool quieta: false                  // sin animaciones
    readonly property real k: width / 760        // la imagen mide 760

    // Dónde se ve el café a esta altura: las mismas cuentas con que se dibujó la taza (objetos.c).
    readonly property real alto: 0.34 + 1.26 * Math.sqrt(Math.max(0, mostrado))
    readonly property real cerca: 8.5 / (8.5 + 1.9 - alto)
    readonly property real radio: (1 + 0.035 * alto - 0.088) * 168.9 * cerca * k
    property real mostrado: nivel

    Behavior on mostrado { enabled: !taza.quieta; NumberAnimation { duration: 1100; easing.type: Easing.InOutQuad } }

    Image {
        anchors.fill: parent
        source: "imagenes/taza.webp"
        smooth: true
        mipmap: true
    }

    Image {
        id: cafe
        visible: taza.mostrado > 0.004
        width: 2 * taza.radio
        height: width
        x: (380 - 0.62 * 168.9 * taza.cerca) * taza.k - taza.radio
        y: (380 - 0.52 * 168.9 * taza.cerca) * taza.k - taza.radio
        source: "imagenes/cafe.webp"
        smooth: true
        mipmap: true
        opacity: Math.min(1, taza.mostrado * 22)
    }

    // El vapor: dos hilos que suben, se tuercen y se pierden.
    Repeater {
        model: taza.mostrado > 0.02 && !taza.quieta ? 3 : 0
        Item {
            id: hilo
            required property int index
            property real t: 0
            NumberAnimation on t { from: 0; to: 1; duration: 5200 + 900 * hilo.index; loops: Animation.Infinite; running: taza.visible }
            Repeater {
                model: 9
                Rectangle {
                    required property int index
                    readonly property real s: (hilo.t + index / 9) % 1
                    width: (13 + 46 * s) * taza.k * 1.6
                    height: width
                    radius: width / 2
                    color: "#fff6e6"
                    opacity: 0.050 * Math.sin(Math.PI * Math.pow(s, 0.7)) * (0.35 + 0.65 * taza.mostrado)
                    x: cafe.x + cafe.width * (0.34 + 0.16 * hilo.index) + Math.sin(s * 5.5 + hilo.index * 2.1 + hilo.t * 6.283) * 26 * taza.k * (0.3 + s) - width / 2 + s * 40 * taza.k
                    y: cafe.y + cafe.height * 0.5 - s * 330 * taza.k - height / 2
                }
            }
        }
    }
}
