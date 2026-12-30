/*
    Una tecla ancha del rack: abre un programa. Se hunde al apretarla.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

Item {
    id: tecla

    property url fondo
    property string nombre: ""
    property string detalle: ""
    property string icono: ""
    signal clicked()

    width: 196
    height: 44
    activeFocusOnTab: true

    BorderImage {
        // La imagen va al doble: se dibuja en su tamaño y se reduce.
        width: parent.width * 2
        height: parent.height * 2
        scale: 0.5
        transformOrigin: Item.TopLeft
        source: tecla.fondo
        border { left: 24; top: 24; right: 24; bottom: 24 }
    }

    Rectangle {
        anchors { fill: parent; margins: 4; bottomMargin: 6 }
        radius: 6
        color: Qt.rgba(1, 1, 1, area.pressed ? 0 : area.containsMouse ? 0.10 : 0)
        border.width: tecla.activeFocus ? 2 : 0
        border.color: Estilo.cian
    }

    Row {
        x: 10
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: area.pressed ? 0 : -1.5
        spacing: 6

        Kirigami.Icon { width: 24; height: 24; anchors.verticalCenter: parent.verticalCenter; source: tecla.icono; fallback: "audio-x-generic" }

        Column {
            anchors.verticalCenter: parent.verticalCenter
            Text { width: tecla.width - 49; elide: Text.ElideRight; text: tecla.nombre; color: "#FFFFFF"; font { family: Estilo.letra; pixelSize: 14; weight: Font.DemiBold } }
            Text { width: tecla.width - 49; elide: Text.ElideRight; text: tecla.detalle; color: "#E3DDF8"; font { family: Estilo.letra; pixelSize: 11 } }
        }
    }

    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: tecla.clicked()
    }

    Keys.onSpacePressed: clicked()
    Keys.onReturnPressed: clicked()
    Accessible.role: Accessible.Button
    Accessible.name: nombre + ": " + detalle
    Accessible.onPressAction: clicked()
}
