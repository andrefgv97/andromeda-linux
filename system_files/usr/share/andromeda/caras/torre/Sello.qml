/*
    Un sello de goma, como queda su marca en el papel.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: sello

    required property string texto
    property color tinta: "black"
    property real giro: 0
    property string dice: ""
    readonly property bool encima: dedo.containsMouse || activeFocus
    signal tocado()

    width: 154
    height: 62
    activeFocusOnTab: true

    Rectangle {
        anchors { fill: parent; margins: 3 }
        rotation: sello.giro
        antialiasing: true
        radius: 8
        color: Qt.alpha(sello.tinta, sello.encima ? 0.16 : 0.05)
        border { width: sello.encima ? 4 : 3; color: Qt.alpha(sello.tinta, sello.encima ? 1 : 0.8) }
        scale: dedo.pressed ? 0.95 : 1
        Text { anchors.centerIn: parent; text: sello.texto; color: sello.tinta; opacity: sello.encima ? 1 : 0.88; font { family: "B612"; pixelSize: 15; bold: true; letterSpacing: 0.6 } }
    }
    MouseArea { id: dedo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: sello.tocado() }
    Keys.onReturnPressed: tocado()
    Keys.onSpacePressed: tocado()
    Accessible.role: Accessible.Button
    Accessible.name: texto
    Accessible.description: dice
    Accessible.onPressAction: tocado()
}
