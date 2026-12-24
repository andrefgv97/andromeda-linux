/*
    El oído de la máquina: un oído interno de vidrio que flota, vivo, con cables de audio enchufados.
    Las señales entran por los cables, corren por la espiral y encienden el nervio. Es 3D de verdad:
    cada pieza es una malla (assets/fondos/oido.vert) y se voltea con el puntero.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    readonly property color vidrio: "#2BD62F"
    readonly property color viva: "#D8F000"
    readonly property vector2d centro: Qt.vector2d(0.5, 0.47)
    readonly property vector3d giro: Qt.vector3d(-0.50 + 0.20 * Math.sin(reloj * 0.107) + px * 0.24, 0.50 + 0.12 * Math.sin(reloj * 0.083 + 1) + py * 0.18, 0.08 * Math.sin(reloj * 0.061))

    Image {
        id: marcas
        source: Qt.resolvedUrl("../../images/oido/escala.webp")
        mipmap: true
        visible: false
    }

    component Pieza: ShaderEffect {
        property real pieza: 0
        property real numero: 0
        property size malla: Qt.size(64, 12)
        property real reloj: escena.reloj
        property vector2d lienzo: Qt.vector2d(width, height)
        property vector2d puntero: Qt.vector2d(escena.px, escena.py)
        property vector3d giro: escena.giro
        property real tamano: 0.208
        property vector2d centro: escena.centro
        property color vidrio: escena.vidrio
        property color viva: escena.viva
        property var escala: marcas
        anchors.fill: parent
        mesh: GridMesh { resolution: malla }
        vertexShader: Qt.resolvedUrl("../../sombras/oido.vert.qsb")
        fragmentShader: Qt.resolvedUrl("../../sombras/oido.frag.qsb")
    }

    Item {
        anchors.fill: parent
        layer.enabled: true
        layer.format: ShaderEffectSource.RGBA16F
        layer.mipmap: true
        layer.smooth: true
        layer.textureSize: escena.puntos
        layer.effect: ShaderEffect {
            property real exposicion: 1.55
            property real resplandor: 0.85
            property real viveza: 1.10
            fragmentShader: Qt.resolvedUrl("../../sombras/revelado.frag.qsb")
        }

        ShaderEffect {
            anchors.fill: parent
            blending: false
            property real reloj: escena.reloj
            property real proporcion: escena.proporcion
            property vector2d centro: escena.centro
            property vector2d puntero: Qt.vector2d(escena.px, escena.py)
            property color vidrio: escena.vidrio
            property color viva: escena.viva
            fragmentShader: Qt.resolvedUrl("../../sombras/camara.frag.qsb")
        }

        Repeater {
            model: 6
            Pieza { required property int index; pieza: 7; numero: index; malla: Qt.size(120, index < 3 ? 8 : 3) }
        }
        Repeater {
            model: 3
            Pieza { required property int index; pieza: 5; numero: index; malla: Qt.size(110, 24) }
        }
        Pieza { pieza: 2; malla: Qt.size(720, 14) }
        Pieza { pieza: 1; malla: Qt.size(560, 8) }
        Pieza { pieza: 0; malla: Qt.size(560, 22) }
        Pieza { pieza: 3; malla: Qt.size(40, 24) }
        Repeater {
            model: 3
            Pieza { required property int index; pieza: 4; numero: index; malla: Qt.size(96, 14) }
        }
        Repeater {
            model: 3
            Pieza { required property int index; pieza: 6; numero: index; malla: Qt.size(130, 24) }
        }
    }
}
