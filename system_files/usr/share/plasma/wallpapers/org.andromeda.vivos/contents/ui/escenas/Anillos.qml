/*
    Anillos de neón: cada arco gira a su paso sobre el panal. Ver assets/fondos/anillos.frag.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    Image {
        id: elPanal
        source: Qt.resolvedUrl("../../../../org.andromeda.capas/contents/images/consola.jpg")
        smooth: true
        visible: false
    }

    ShaderEffect {
        anchors.fill: parent
        property real reloj: escena.reloj
        property real proporcion: escena.proporcion
        property vector2d puntero: Qt.vector2d(escena.px, escena.py)
        property vector2d centro: Qt.vector2d(0.66, 0.45)
        property color lima: "#A3E635"
        property color honda: "#86C923"
        property color menta: "#4ADE80"
        property var panal: elPanal
        fragmentShader: Qt.resolvedUrl("../../sombras/anillos.frag.qsb")

        layer.enabled: true
        layer.format: ShaderEffectSource.RGBA16F
        layer.mipmap: true
        layer.smooth: true
        layer.textureSize: escena.puntos
        layer.effect: ShaderEffect {
            property real exposicion: 1.5
            property real resplandor: 0.55
            property real viveza: 1.08
            fragmentShader: Qt.resolvedUrl("../../sombras/revelado.frag.qsb")
        }
    }
}
