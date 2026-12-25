/*
    El tocadiscos: un vinilo que gira a 33 vueltas y un tercio, con Sudo bailando en el centro y un café
    recién servido. Ver assets/fondos/tocadiscos.frag y assets/fondos/modelos/tocadiscos.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    readonly property real vuelta: reloj / 1.8          // 33⅓ por minuto: una cada 1.8 segundos

    component Foto: Image {
        smooth: true
        mipmap: true
        visible: false
    }
    Foto { id: laMesa; source: Qt.resolvedUrl("../../images/tocadiscos/mesa.webp") }
    Foto { id: laLuz; source: Qt.resolvedUrl("../../images/tocadiscos/llega.webp") }
    Foto { id: loDeArriba; source: Qt.resolvedUrl("../../images/tocadiscos/encima.webp") }
    Foto { id: laGalleta; source: Qt.resolvedUrl("../../images/tocadiscos/galleta.webp") }
    Foto { id: elBailarin; source: Qt.resolvedUrl("../../images/tocadiscos/sudo.webp") }

    Revelado {
        anchors.fill: parent
        puntos: escena.puntos
        exposicion: 1.75
        resplandor: 0.12
        viveza: 1.04
        gama: 2.2

        ShaderEffect {
            property real vuelta: escena.vuelta % 1
            property real cuadro: Math.floor(vuelta * 54) % 54
            property real reloj: escena.reloj
            property vector2d lienzo: Qt.vector2d(width, height)
            property var mesa: laMesa
            property var llega: laLuz
            property var encima: loDeArriba
            property var galleta: laGalleta
            property var bailarin: elBailarin
            anchors.fill: parent
            blending: false
            fragmentShader: Qt.resolvedUrl("../../sombras/tocadiscos.frag.qsb")
        }
    }
}
