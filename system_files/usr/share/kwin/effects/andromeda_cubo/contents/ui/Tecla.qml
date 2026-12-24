/*
    Una tecla de vidrio. La luz y el volumen los pone sombras/tecla.frag.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: tecla

    property string texto: ""
    property string icono: ""
    property color color: "#8b5cf6"
    property bool principal: false
    property real u: 1
    property bool escogida: false
    readonly property bool clara: 0.30 * color.r + 0.59 * color.g + 0.11 * color.b > 0.62
    readonly property bool prendida: principal || escogida
    readonly property color tinta: prendida && clara ? "#17102a" : "#ffffff"
    readonly property bool encima: toque.containsMouse || activeFocus
    signal tocada()

    implicitWidth: Math.max(implicitHeight, renglon.implicitWidth + (texto === "" ? 0 : 52 * u))
    implicitHeight: Math.max(44, 54 * u)
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: texto
    Accessible.onPressAction: tocada()
    Keys.onReturnPressed: tocada()
    Keys.onSpacePressed: tocada()

    ShaderEffect {
        readonly property real orilla: 22 * tecla.u
        readonly property vector2d medida: Qt.vector2d(width, height)
        readonly property real radio: Math.min(tecla.height / 2, 18 * tecla.u)
        readonly property real bisel: Math.max(2, 3 * tecla.u)
        readonly property color de: tecla.prendida ? tecla.color : Qt.tint("#2c2350", Qt.alpha(tecla.color, 0.22))
        readonly property vector4d color: Qt.vector4d(Math.pow(de.r, 2.2), Math.pow(de.g, 2.2), Math.pow(de.b, 2.2), tecla.prendida ? 1 : 0.35)
        property real baja: toque.pressed ? 1 : 0
        property real encima: tecla.encima ? 1 : 0

        anchors { fill: parent; margins: -orilla }
        vertexShader: "sombras/pasa.vert.qsb"
        fragmentShader: "sombras/tecla.frag.qsb"
        Behavior on baja { NumberAnimation { duration: 90 } }
        Behavior on encima { NumberAnimation { duration: 160 } }
    }
    Rectangle {
        anchors { fill: parent; margins: -5 * tecla.u }
        visible: tecla.activeFocus
        radius: 22 * tecla.u
        color: "transparent"
        border { width: 2; color: "#ffffff" }
    }
    Row {
        id: renglon
        anchors { centerIn: parent; verticalCenterOffset: toque.pressed ? 2 : 0 }
        spacing: 11 * tecla.u
        Icono { anchors.verticalCenter: parent.verticalCenter; visible: tecla.icono !== ""; width: 22 * tecla.u; height: width; cual: tecla.icono; color: tecla.tinta }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            visible: text !== ""
            text: tecla.texto
            color: tecla.tinta
            style: tecla.prendida && tecla.clara ? Text.Normal : Text.Raised
            styleColor: Qt.rgba(0, 0, 0, 0.55)
            font { family: "Tomorrow"; pixelSize: Math.max(14, Math.round(18 * tecla.u)); weight: tecla.prendida ? Font.DemiBold : Font.Medium }
        }
    }
    MouseArea {
        id: toque
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: tecla.tocada()
    }
}
