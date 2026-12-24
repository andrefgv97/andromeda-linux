/*
    Un botón chico de papel engomado, para lo que se le hace a una hoja.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: etiqueta

    property string dice: ""
    property real u: 1
    property bool seria: false
    readonly property bool encima: toque.containsMouse

    signal tocada()

    implicitWidth: texto.implicitWidth + 22 * u
    implicitHeight: Math.max(26 * u, 24)

    Image {
        anchors.fill: parent
        source: "imagenes/papel-crema.webp"
        fillMode: Image.Tile
    }
    Rectangle {
        anchors.fill: parent
        color: etiqueta.seria ? Qt.rgba(0.70, 0.13, 0.10, toque.pressed ? 0.95 : 0.85) : Qt.rgba(0.36, 0.20, 0.09, toque.pressed ? 0.35 : etiqueta.encima ? 0.22 : 0.10)
        border.color: Qt.rgba(0.30, 0.16, 0.06, 0.55)
        border.width: 1
    }
    Text {
        id: texto
        anchors.centerIn: parent
        text: etiqueta.dice
        color: etiqueta.seria ? "#fff4e6" : "#3a2412"
        font.family: "Newsreader"
        font.weight: Font.DemiBold
        font.pixelSize: Math.round(13.5 * etiqueta.u)
        textFormat: Text.PlainText
    }
    MouseArea {
        id: toque
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: etiqueta.tocada()
        Accessible.role: Accessible.Button
        Accessible.name: etiqueta.dice
        Accessible.onPressAction: etiqueta.tocada()
    }
}
