/*
    Un botón del atlas: una plaquita de latón con su letrero grabado.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: placa

    property string texto: ""
    signal clicked()

    implicitWidth: Math.max(120, rotulo.implicitWidth + 52)
    implicitHeight: 48
    activeFocusOnTab: true
    opacity: enabled ? 1 : 0.42

    Rectangle {
        anchors.fill: parent
        anchors.topMargin: dedo.pressed ? 2 : 4
        anchors.bottomMargin: dedo.pressed ? -1 : -4
        radius: 11
        color: Qt.rgba(0.01, 0.02, 0.06, 0.55)
    }

    Item {
        anchors.fill: parent
        anchors.topMargin: dedo.pressed ? 1.5 : 0
        anchors.bottomMargin: dedo.pressed ? -1.5 : 0

        // La imagen va al doble, para que se vea bien también en pantallas finas.
        BorderImage {
            width: parent.width * 2
            height: parent.height * 2
            scale: 0.5
            transformOrigin: Item.TopLeft
            source: Qt.resolvedUrl("../images/placa.png")
            border { left: 40; right: 40; top: 40; bottom: 40 }
        }

        Rectangle {
            anchors.fill: parent
            radius: 10
            color: dedo.pressed ? "#2A1605" : "#FFFFFF"
            opacity: dedo.pressed ? 0.18 : dedo.containsMouse ? 0.14 : 0
            Behavior on opacity { NumberAnimation { duration: 90 } }
        }

        Text {
            id: rotulo
            anchors.centerIn: parent
            anchors.verticalCenterOffset: -1
            text: placa.texto
            color: "#2E1A06"
            style: Text.Raised
            styleColor: "#A8FFE9B4"
            font.family: "IM FELL English SC"
            font.pixelSize: 21
        }
    }

    Rectangle { anchors.fill: parent; anchors.margins: -4; radius: 14; color: "transparent"; border.width: 2; border.color: "#CFE6FF"; visible: placa.activeFocus }
    MouseArea { id: dedo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: placa.clicked() }
    Keys.onReturnPressed: clicked()
    Keys.onSpacePressed: clicked()
    Accessible.role: Accessible.Button
    Accessible.name: texto
    Accessible.onPressAction: clicked()
}
