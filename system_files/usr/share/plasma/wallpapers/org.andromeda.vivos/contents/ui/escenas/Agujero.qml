/*
    El agujero negro, con su disco girando y la galaxia doblada por la gravedad. El puntero mueve un poquito
    desde dónde se ve. Ver assets/fondos/agujero.frag.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    readonly property string imagenes: "../../images/"

    Image {
        id: losRayos
        visible: false
        smooth: false
        source: Qt.resolvedUrl(escena.imagenes + "agujero/rayos.png")
    }
    Image {
        id: elGas
        visible: false
        mipmap: true
        source: Qt.resolvedUrl(escena.imagenes + "agujero/gas.webp")
    }
    Image {
        id: laNiebla
        visible: false
        source: Qt.resolvedUrl(escena.imagenes + "agujero/niebla.webp")
    }
    Image {
        id: elCielo
        visible: false
        mipmap: true
        source: Qt.resolvedUrl("../../../../../../wallpapers/AndromedaCosmico/contents/images/3840x2160.jpg")
    }

    Revelado {
        anchors.fill: parent
        puntos: escena.puntos
        exposicion: 1.18
        resplandor: 0.17
        gama: 1.9
        conserva: 0.62

        ShaderEffect {
            property real reloj: escena.reloj
            property vector2d lienzo: Qt.vector2d(width, height)
            property vector2d centro: Qt.vector2d(0.61, 0.50)
            property real escala: 0.048
            property real altura: 0.18 + 0.05 * escena.py + 0.012 * Math.sin(escena.reloj * 0.071)
            property real ladeo: 0.24 + 0.03 * escena.px + 0.010 * Math.sin(escena.reloj * 0.053)
            property real brillo: 0.34
            property vector2d corre: Qt.vector2d(0.496 - 0.012 * escena.px + 0.030 * Math.sin(escena.reloj * 0.021), 0.13 - 0.010 * escena.py + 0.020 * Math.sin(escena.reloj * 0.017))
            property var rayos: losRayos
            property var gas: elGas
            property var niebla: laNiebla
            property var cielo: elCielo
            anchors.fill: parent
            blending: false
            fragmentShader: Qt.resolvedUrl("../../sombras/agujero.frag.qsb")
        }
    }
}
