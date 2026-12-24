/*
    Una página en el monitor grande: para abrir una cabina o escoger quién la atiende. Letra verde sobre
    negro, como la de un equipo de a bordo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Rectangle {
    id: pagina

    property string titulo: ""
    property string dice: ""
    property bool abierta: false
    default property alias dentro: cuerpo.data
    readonly property color verde: "#9ff0c6"
    readonly property color claro: "#e6f6ee"
    signal cerrada()

    visible: abierta
    color: "#f2060d0c"

    MouseArea { anchors.fill: parent; hoverEnabled: true }

    Flickable {
        id: rollo
        anchors { fill: parent; margins: 30 }
        contentHeight: cuerpo.implicitHeight
        boundsBehavior: Flickable.StopAtBounds
        clip: true

        Column {
            id: cuerpo
            width: Math.min(rollo.width, 640)
            spacing: 16

            Text { width: parent.width - 60; text: pagina.titulo; wrapMode: Text.WordWrap; color: pagina.claro; font { family: "B612"; pixelSize: 24; bold: true } }
            Text { width: parent.width; visible: text !== ""; text: pagina.dice; wrapMode: Text.WordWrap; lineHeight: 1.15; color: Qt.alpha(pagina.claro, 0.8); font { family: "B612"; pixelSize: 15 } }
        }
    }
    Item {
        anchors { right: parent.right; top: parent.top; margins: 14 }
        width: 44
        height: 44
        activeFocusOnTab: true
        Text { anchors.centerIn: parent; text: "×"; color: cierra.containsMouse || parent.activeFocus ? "#ffffff" : pagina.verde; font { family: "B612"; pixelSize: 30 } }
        MouseArea { id: cierra; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pagina.cerrada() }
        Keys.onReturnPressed: pagina.cerrada()
        Accessible.role: Accessible.Button
        Accessible.name: Estilo.t("Cerrar", "Close")
        Accessible.onPressAction: pagina.cerrada()
    }
    Keys.onEscapePressed: cerrada()
}
