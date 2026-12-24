/*
    Algo que se puede tocar, con el ratón o con el teclado. Lo que se ve lo dibuja Utileria.qml; cuando
    le toca el turno con Tab, la luz va hacia él.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

MouseArea {
    id: toque

    required property string nombre
    property string dice: ""                     // lo que explica el letrero de abajo
    property real redondo: 14
    signal tocado()
    signal mirado(bool si)

    hoverEnabled: true
    cursorShape: Qt.PointingHandCursor
    activeFocusOnTab: true
    onClicked: tocado()
    onContainsMouseChanged: mirado(containsMouse)
    onActiveFocusChanged: mirado(activeFocus)
    Keys.onReturnPressed: tocado()
    Keys.onEnterPressed: tocado()
    Keys.onSpacePressed: tocado()
    Accessible.role: Accessible.Button
    Accessible.name: nombre
    Accessible.description: dice
    Accessible.onPressAction: tocado()

    Rectangle {
        anchors { fill: parent; margins: -5 }
        visible: toque.activeFocus
        radius: toque.redondo
        color: "transparent"
        border { width: 2; color: "#cfc7ff" }
        opacity: 0.85
    }
}
