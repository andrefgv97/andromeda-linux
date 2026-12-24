/*
    La plaquita de latón con el nombre del canal, atornillada a la repisa.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: placa

    property string dice: ""
    property real u: 1
    property real tope: 250 * u
    property bool elegida: false
    readonly property real k: 0.36 * u

    width: Math.min(tope, rotulo.implicitWidth + 42 * u)
    height: 24 * u

    // Un tubo de neón debajo: aquí estás.
    Item {
        visible: opacity > 0
        opacity: placa.elegida ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 140 } }
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height + 6 * placa.u
        width: Math.max(parent.width, 120 * placa.u)
        height: 5 * placa.u
        Image { anchors.centerIn: parent; width: parent.width * 1.5; height: 66 * placa.u; source: "imagenes/rosa.webp"; opacity: 0.85 }
        Rectangle { anchors.fill: parent; radius: height / 2; color: "#ff4d6d" }
        Rectangle { anchors.fill: parent; anchors.margins: parent.height * 0.28; radius: height / 2; color: "#ffeef0" }
    }
    BorderImage {
        x: -14 * placa.k
        y: -14 * placa.k
        width: parent.width / placa.k + 28
        height: parent.height / placa.k + 28
        scale: placa.k
        transformOrigin: Item.TopLeft
        source: "imagenes/letrero.webp"
        border { left: 44; right: 44; top: 24; bottom: 24 }
    }
    Text {
        id: rotulo
        anchors.centerIn: parent
        width: Math.min(implicitWidth, placa.width - 38 * placa.u)
        text: placa.dice
        color: "#2a1a06"
        style: Text.Raised
        styleColor: Qt.rgba(1, 0.92, 0.72, 0.55)
        font.family: "B612"
        font.weight: Font.Bold
        font.pixelSize: Math.round(13.5 * placa.u)
        elide: Text.ElideRight
        textFormat: Text.PlainText
    }
}
