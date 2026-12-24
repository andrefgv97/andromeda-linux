/*
    Un interruptor con su letrero: la esfera se desliza y la canaleta se enciende.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: canal

    property string texto: ""
    property string detalle: ""
    property bool puesto: false
    property color luz: "#8b5cf6"
    property real u: 1
    signal tocado(bool si)

    implicitHeight: Math.max(44, letras.implicitHeight + 14 * u)
    activeFocusOnTab: true
    Accessible.role: Accessible.CheckBox
    Accessible.name: texto
    Accessible.checked: puesto
    Accessible.onToggleAction: tocado(!puesto)
    Keys.onReturnPressed: tocado(!puesto)
    Keys.onSpacePressed: tocado(!puesto)

    Column {
        id: letras
        anchors { left: parent.left; right: riel.left; rightMargin: 16 * canal.u; verticalCenter: parent.verticalCenter }
        spacing: 3 * canal.u
        Text { width: parent.width; text: canal.texto; wrapMode: Text.WordWrap; color: "#f1ecff"; font { family: "Tomorrow"; pixelSize: Math.max(14, Math.round(18 * canal.u)) } }
        Text { width: parent.width; visible: text !== ""; text: canal.detalle; wrapMode: Text.WordWrap; color: "#a79dc8"; font { family: "Tomorrow"; pixelSize: Math.max(12, Math.round(14.5 * canal.u)) } }
    }
    ShaderEffect {
        id: riel
        readonly property vector2d medida: Qt.vector2d(width, height)
        readonly property vector4d luz: Qt.vector4d(canal.luz.r, canal.luz.g, canal.luz.b, 1)
        property real puesto: canal.puesto ? 1 : 0
        property real encima: toque.containsMouse || canal.activeFocus ? 1 : 0
        anchors { right: parent.right; verticalCenter: parent.verticalCenter }
        width: Math.max(76, 88 * canal.u)
        height: Math.max(40, 46 * canal.u)
        vertexShader: "sombras/pasa.vert.qsb"
        fragmentShader: "sombras/canal.frag.qsb"
        Behavior on puesto { NumberAnimation { duration: 210; easing.type: Easing.InOutQuad } }
        Behavior on encima { NumberAnimation { duration: 140 } }
    }
    MouseArea { id: toque; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: canal.tocado(!canal.puesto) }
}
