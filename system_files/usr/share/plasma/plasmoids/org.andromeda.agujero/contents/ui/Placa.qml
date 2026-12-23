/*
    La rebanada de meteorito donde van los controles. Sus láminas brillan según desde dónde les
    llega la luz («mira», un ángulo) y recogen la del disco por la izquierda (placa.frag).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: losa

    property real brillo: 0
    property real frio: 0
    property real mira: 0.5
    property point centro: Qt.point(-300, height / 2)      // el agujero, visto desde su esquina
    readonly property real parteAlto: Math.min(1, height / 1080)

    width: 465

    // La sombra que deja sobre el cielo.
    Rectangle {
        width: 70
        anchors { top: parent.top; bottom: parent.bottom; right: parent.left; rightMargin: -34 }
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "transparent" }
            GradientStop { position: 0.55; color: Qt.rgba(0, 0, 0.02, 0.22) }
            GradientStop { position: 1; color: Qt.rgba(0, 0, 0.02, 0.62) }
        }
    }

    Image { id: foto; source: Qt.resolvedUrl("../images/placa.webp"); visible: false; mipmap: true }
    Image { id: familias; source: Qt.resolvedUrl("../images/caras.webp"); visible: false; mipmap: true }

    Loader {
        anchors.fill: parent
        sourceComponent: GraphicsInfo.api === GraphicsInfo.Software ? fija : viva
    }

    Component {
        id: viva
        ShaderEffect {
            fragmentShader: Qt.resolvedUrl("../shaders/placa.frag.qsb")
            property real brillo: losa.brillo
            property real frio: losa.frio
            property real mira: losa.mira
            property vector2d medida: Qt.vector2d(width, height)
            property vector2d centro: Qt.vector2d(losa.centro.x, losa.centro.y)
            property vector2d parte: Qt.vector2d(1, losa.parteAlto)
            property variant placa: foto
            property variant caras: familias
        }
    }

    Component {
        id: fija
        Image {
            source: Qt.resolvedUrl("../images/placa.webp")
            sourceClipRect: Qt.rect(0, 0, 744, Math.round(1728 * losa.parteAlto))
        }
    }
}
