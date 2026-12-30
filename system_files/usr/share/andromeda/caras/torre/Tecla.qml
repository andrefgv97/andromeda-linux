/*
    Una tecla del tablero, de las de una cabina de mando: negra, y con las letras que se encienden.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: tecla

    required property QtObject luz
    required property string texto
    property string dice: ""
    property color tono: "#cfe9dc"
    property bool prendida: false
    property bool puede: true
    property vector2d donde: Qt.vector2d(x, y)
    readonly property bool encima: dedo.containsMouse || activeFocus
    readonly property bool abajo: dedo.pressed && puede
    signal tocada()

    width: 92
    height: 58
    activeFocusOnTab: puede

    Pieza { anchors.fill: parent; cual: tecla.abajo ? "korry1" : "korry0"; luz: tecla.luz; donde: tecla.donde; corte: Qt.vector4d(14, 14, 14, 14); escala: 0.84; sombra: 0.28; visible: !tecla.abajo || true }

    Rectangle {
        anchors { fill: parent; margins: 9 }
        radius: 4
        color: tecla.tono
        opacity: tecla.prendida ? 0.30 : 0
        Behavior on opacity { NumberAnimation { duration: 90 } }
    }
    Text {
        anchors { centerIn: parent; verticalCenterOffset: tecla.abajo ? 1 : 0 }
        width: parent.width - 20
        horizontalAlignment: Text.AlignHCenter
        text: tecla.texto
        wrapMode: Text.WordWrap
        lineHeight: 0.95
        opacity: tecla.puede ? 1 : 0.45          // apagadas, sus letras; la tecla no se vuelve transparente
        color: tecla.prendida ? Qt.lighter(tecla.tono, 1.25) : tecla.encima ? "#ffffff" : Qt.rgba(0.80, 0.86, 0.83, 0.86)
        font { family: "B612"; pixelSize: 12; bold: true }
    }
    Rectangle { anchors { fill: parent; margins: -2 } visible: tecla.activeFocus; radius: 8; color: "transparent"; border { width: 2; color: "#ffffff" } }

    MouseArea {
        id: dedo
        anchors.fill: parent
        hoverEnabled: true
        enabled: tecla.puede
        cursorShape: Qt.PointingHandCursor
        onClicked: tecla.tocada()
    }
    Keys.onReturnPressed: tecla.tocada()
    Keys.onSpacePressed: tecla.tocada()
    Accessible.role: Accessible.Button
    Accessible.name: texto.replace("\n", " ")
    Accessible.description: dice
    Accessible.onPressAction: tocada()
}
