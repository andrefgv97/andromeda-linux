/*
    Botón de los widgets de Andromeda: texto o ícono sobre un hueco de cristal; el
    destacado va en violeta con brillo arriba.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    id: boton

    property string texto: ""
    property string icono: ""
    property string descripcion: texto
    property bool destacado: false
    property bool redondo: false
    property int letra: 13                   // el tamaño del texto; el botón crece con él
    signal clicked()
    signal pressAndHold()

    implicitWidth: redondo ? implicitHeight : Math.max(34, rotulo.implicitWidth + (icono ? 34 : 20) + (letra - 13) * 4)
    implicitHeight: 32
    radius: redondo ? height / 2 : 9
    activeFocusOnTab: true
    color: destacado ? Qt.rgba(0.545, 0.361, 0.965, area.pressed ? 0.95 : (area.containsMouse ? 0.85 : 0.75))
                     : Qt.rgba(0.91, 0.90, 1, area.pressed ? 0.2 : (area.containsMouse ? 0.13 : 0.08))
    border.width: activeFocus ? 2 : 1
    border.color: activeFocus ? Estilo.cian : Qt.rgba(1, 1, 1, destacado ? 0.3 : 0.1)

    // Brillo de gota en el botón destacado.
    Rectangle {
        visible: boton.destacado
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 2 }
        height: parent.height / 2 - 2
        radius: boton.radius - 2
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.32) }
            GradientStop { position: 1; color: Qt.rgba(1, 1, 1, 0.02) }
        }
    }

    Row {
        anchors.centerIn: parent
        spacing: 6

        Kirigami.Icon {
            visible: boton.icono !== ""
            source: boton.icono
            width: 16
            height: 16
            anchors.verticalCenter: parent.verticalCenter
            color: Estilo.texto
            isMask: true
        }

        Text {
            id: rotulo
            visible: boton.texto !== ""
            text: boton.texto
            color: Estilo.texto
            font.family: Estilo.letra
            font.pixelSize: boton.letra
            font.weight: Font.DemiBold
            anchors.verticalCenter: parent.verticalCenter
        }
    }

    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: boton.clicked()
        onPressAndHold: boton.pressAndHold()
    }

    Keys.onSpacePressed: boton.clicked()
    Keys.onReturnPressed: boton.clicked()
    Accessible.role: Accessible.Button
    Accessible.name: boton.descripcion
    Accessible.onPressAction: boton.clicked()
}
