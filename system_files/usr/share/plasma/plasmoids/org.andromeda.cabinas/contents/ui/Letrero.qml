/*
    El letrero luminoso de la cabina, como los de «AL AIRE» de un estudio. El vidrio se tiñe
    con el color de la cabina y la luz se derrama sobre la espuma.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Shapes
import org.andromeda.estilo

Item {
    id: letrero

    property string texto: ""
    property color tono: Estilo.violeta
    property bool encendido: true
    property bool calma: false

    implicitWidth: Math.max(150, rotulo.implicitWidth + 56)
    implicitHeight: 46

    // La luz que cae alrededor: un círculo aplastado, para que se apague antes de llegar a su orilla.
    Shape {
        id: luz
        readonly property real radio: letrero.width * 1.05
        anchors.centerIn: parent
        width: radio * 2
        height: radio * 2
        opacity: letrero.encendido ? 1 : 0
        transform: Scale { origin { x: luz.radio; y: luz.radio } yScale: 95 / luz.radio }

        Behavior on opacity { NumberAnimation { duration: letrero.calma ? 0 : 260 } }

        ShapePath {
            strokeWidth: -1
            fillGradient: RadialGradient {
                centerX: luz.radio; centerY: luz.radio
                focalX: centerX; focalY: centerY
                centerRadius: luz.radio
                GradientStop { position: 0; color: Qt.rgba(letrero.tono.r, letrero.tono.g, letrero.tono.b, 0.42) }
                GradientStop { position: 0.5; color: Qt.rgba(letrero.tono.r, letrero.tono.g, letrero.tono.b, 0.10) }
                GradientStop { position: 1; color: Qt.rgba(letrero.tono.r, letrero.tono.g, letrero.tono.b, 0) }
            }
            startX: 0; startY: 0
            PathLine { x: luz.width; y: 0 }
            PathLine { x: luz.width; y: luz.height }
            PathLine { x: 0; y: luz.height }
        }
    }

    BorderImage {
        width: parent.width * 2
        height: parent.height * 2
        scale: 0.5
        transformOrigin: Item.TopLeft
        source: Qt.resolvedUrl("../images/letrero.png")
        border { left: 26; top: 26; right: 26; bottom: 26 }
    }

    Rectangle {
        id: vidrio
        anchors.fill: parent
        anchors.margins: 7
        radius: 4
        gradient: Gradient {
            GradientStop { position: 0; color: letrero.encendido ? Qt.lighter(letrero.tono, 1.25) : "#2A2550" }
            GradientStop { position: 0.6; color: letrero.encendido ? letrero.tono : "#1D193D" }
            GradientStop { position: 1; color: letrero.encendido ? Qt.darker(letrero.tono, 1.35) : "#151130" }
        }

        Image {
            anchors.fill: parent
            source: Qt.resolvedUrl("../images/letrero-vidrio.png")
            opacity: letrero.encendido ? 0.9 : 0.35
            smooth: true
        }
    }

    Text {
        id: rotulo
        anchors.centerIn: parent
        anchors.horizontalCenterOffset: 1
        text: letrero.texto
        color: letrero.encendido ? "#FFFFFF" : Qt.rgba(0.91, 0.90, 1, 0.5)
        style: letrero.encendido ? Text.Outline : Text.Normal
        styleColor: Qt.rgba(0.05, 0.03, 0.14, 0.55)
        font.family: Estilo.letraTitulos
        font.pixelSize: 13
        font.weight: Font.Bold
        font.letterSpacing: 2
    }

    Accessible.role: Accessible.StaticText
    Accessible.name: texto
}
