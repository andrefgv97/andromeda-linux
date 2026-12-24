/*
    Algo sobre la mesa que se puede tocar: se levanta un poco al acercar el puntero, y debajo va
    escrito para qué sirve. Con el teclado se llega con Tab y se usa con Espacio.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: objeto

    property string dice: ""
    property real u: 1
    property bool activo: false
    property bool conLetrero: true
    property real baja: 6                        // cuánto se aparta el letrero
    readonly property bool encima: toque.containsMouse || activeFocus
    default property alias contenido: cuerpo.data

    signal tocado()

    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: dice
    Accessible.onPressAction: tocado()
    Keys.onSpacePressed: tocado()
    Keys.onReturnPressed: tocado()
    Keys.onEnterPressed: tocado()

    Item {
        id: cuerpo
        anchors.fill: parent
        y: objeto.encima ? -4 * objeto.u : 0
        scale: toque.pressed ? 0.985 : objeto.encima ? 1.025 : 1
        Behavior on scale { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
        Behavior on y { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
    }

    // El foco del teclado, como un trazo de lápiz alrededor.
    Rectangle {
        anchors.fill: parent
        anchors.margins: -6 * objeto.u
        visible: objeto.activeFocus
        color: "transparent"
        radius: 14 * objeto.u
        border.color: "#fff3d8"
        border.width: 2
    }

    Text {
        visible: objeto.conLetrero
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.bottom
        anchors.topMargin: objeto.baja * objeto.u
        text: objeto.dice
        color: "#f8ecd2"
        style: Text.Raised
        styleColor: Qt.rgba(0.07, 0.02, 0, 0.8)
        font.family: "Newsreader"
        font.pixelSize: Math.round(17 * objeto.u)
        font.weight: Font.DemiBold
        horizontalAlignment: Text.AlignHCenter
        textFormat: Text.PlainText
    }

    MouseArea {
        id: toque
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: objeto.tocado()
    }
}
