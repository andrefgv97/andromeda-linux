/*
    El Cubo desdoblado, en cruz: para ver las seis de un vistazo y saltar a cualquiera.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: red

    property real u: 1
    property var caras: []
    property var retratos: null
    property int mirada: 0
    property bool numeros: false
    readonly property real celda: 74 * u
    readonly property var cruz: [[1, 1], [1, 2], [0, 1], [2, 1], [1, 0], [1, 3]]              // renglón y columna de cada lugar del dado
    property int encima: -1
    signal tocada(int i)

    width: 4 * celda
    height: 3 * celda

    Repeater {
        model: 6
        Item {
            id: una
            required property int index
            readonly property var cara: red.caras[index] || null
            readonly property bool esta: index === red.mirada

            x: red.cruz[index][1] * red.celda
            y: red.cruz[index][0] * red.celda
            width: red.celda
            height: red.celda
            z: esta ? 1 : 0
            scale: esta ? 1.07 : toque.containsMouse ? 1.03 : 1
            activeFocusOnTab: true
            Accessible.role: Accessible.Button
            Accessible.name: (index + 1) + ". " + (cara ? cara.nombre : "")
            Accessible.onPressAction: red.tocada(index)
            Keys.onReturnPressed: red.tocada(index)
            Keys.onSpacePressed: red.tocada(index)
            Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }

            ShaderEffect {
                anchors { fill: parent; margins: -2 }
                readonly property vector2d medida: Qt.vector2d(width, height)
                readonly property real cual: una.index
                readonly property real proporcion: red.retratos ? red.retratos.textureSize.width / 3 / Math.max(1, red.retratos.textureSize.height / 2) : 1.78
                readonly property color de: una.cara ? una.cara.luz : "#8b5cf6"
                readonly property vector4d luz: Qt.vector4d(de.r, de.g, de.b, 1)
                property real viva: una.esta ? 1 : 0
                property real encima: toque.containsMouse || una.activeFocus ? 1 : 0
                readonly property var caras: red.retratos
                visible: red.retratos !== null
                vertexShader: "sombras/pasa.vert.qsb"
                fragmentShader: "sombras/mini.frag.qsb"
                Behavior on viva { NumberAnimation { duration: 220 } }
                Behavior on encima { NumberAnimation { duration: 140 } }
            }
            MouseArea {
                id: toque
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: red.tocada(una.index)
                onContainsMouseChanged: red.encima = containsMouse ? una.index : red.encima === una.index ? -1 : red.encima
            }
        }
    }
    // El nombre de la que señalas, en el hueco de la cruz.
    Text {
        x: 2 * red.celda + 12 * red.u
        y: 2 * red.celda + 12 * red.u
        width: 2 * red.celda
        visible: red.encima >= 0
        text: red.encima >= 0 && red.caras[red.encima] ? (red.encima + 1) + "  " + red.caras[red.encima].nombre : ""
        textFormat: Text.PlainText
        elide: Text.ElideRight
        color: "#e2dbf6"
        font { family: "Tomorrow"; pixelSize: Math.max(13, Math.round(16 * red.u)) }
    }
}
