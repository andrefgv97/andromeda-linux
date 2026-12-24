/*
    Uno de los fondos del tema, en la tira de «Tu look»: su foto, como un cuadro de película, y su nombre.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Hueco {
    id: foto

    property string nombre: ""
    property string vista: ""
    property bool elegida: false
    signal tocada()

    implicitHeight: 58
    radius: 10
    resaltado: elegida
    vivo: zona.containsMouse
    activeFocusOnTab: true

    Rectangle {
        id: cuadro
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom; margins: 5 }
        width: height * 16 / 9
        color: "#120E2E"
        clip: true

        Image {
            anchors.fill: parent
            source: foto.vista
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            smooth: true
            mipmap: true
        }
        Rectangle {
            anchors.fill: parent
            color: "transparent"
            border.width: foto.activeFocus ? 2 : 1
            border.color: foto.activeFocus ? Estilo.cian : Qt.rgba(1, 1, 1, 0.16)
        }
        Rectangle {
            visible: foto.elegida
            anchors { right: parent.right; bottom: parent.bottom; margins: 3 }
            width: 17
            height: 17
            radius: 8.5
            color: Estilo.cian
            border.width: 1.5
            border.color: Qt.rgba(1, 1, 1, 0.7)

            Palomita {
                anchors.centerIn: parent
                width: 9
                height: 9
                color: Estilo.noche
                grosor: 2.2
            }
        }
    }

    Text {
        anchors { left: cuadro.right; right: parent.right; verticalCenter: parent.verticalCenter; leftMargin: 10; rightMargin: 8 }
        text: foto.nombre
        color: foto.elegida ? Estilo.texto : Estilo.textoSuave
        font.family: Estilo.letra
        font.pixelSize: 13
        font.weight: foto.elegida ? Font.DemiBold : Font.Normal
        wrapMode: Text.WordWrap
        maximumLineCount: 2
        elide: Text.ElideRight
    }

    MouseArea {
        id: zona
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: foto.tocada()
    }

    Keys.onSpacePressed: tocada()
    Keys.onReturnPressed: tocada()
    Accessible.role: Accessible.RadioButton
    Accessible.name: nombre
    Accessible.checkable: true
    Accessible.checked: elegida
    Accessible.onPressAction: tocada()
}
