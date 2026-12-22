/*
    Una tecla de la consola: se hunde al apretarla y su luz dice si está puesta.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

Item {
    id: tecla

    property string texto: ""
    property string icono: ""
    property color luz: Estilo.cian
    property bool encendida: false
    property bool redonda: false       // el botón grande de laca roja
    property bool disponible: true
    signal clicked()

    implicitWidth: redonda ? 96 : 88
    implicitHeight: 106
    activeFocusOnTab: disponible
    opacity: disponible ? 1 : 0.42

    Image {
        id: cuerpo
        anchors.horizontalCenter: parent.horizontalCenter
        y: (tecla.redonda ? 0 : 8) + (toque.pressed ? 2 : 0)
        width: tecla.redonda ? 78 : 84
        height: tecla.redonda ? 78 : 59
        source: Qt.resolvedUrl(tecla.redonda ? "../images/boton-rojo.png" : "../images/tecla.png")
        scale: toque.pressed ? 0.97 : 1
        mipmap: true

        // Encima, un velo cuando el ratón pasa.
        Rectangle {
            anchors.fill: parent
            anchors.margins: tecla.redonda ? 11 : 6
            radius: tecla.redonda ? width / 2 : 8
            color: Qt.rgba(1, 1, 1, toque.containsMouse && !toque.pressed ? 0.10 : 0)
        }

        Kirigami.Icon {
            visible: tecla.icono !== ""
            anchors.centerIn: parent
            anchors.verticalCenterOffset: tecla.redonda ? -1 : -6
            width: tecla.redonda ? 30 : 24
            height: width
            source: tecla.icono
            isMask: true
            color: tecla.redonda ? "#FFF3F7" : "#EDEBFF"
        }

        Kirigami.Icon {
            visible: !tecla.redonda
            anchors.fill: parent
            source: Qt.resolvedUrl("../images/tecla-luz.png")
            isMask: true
            color: tecla.encendida ? tecla.luz : Qt.rgba(0.5, 0.47, 0.75, 0.35)
        }
    }

    // El aro del botón rojo, encendido cuando el control es tuyo.
    Rectangle {
        visible: tecla.redonda && tecla.encendida
        anchors.centerIn: cuerpo
        width: cuerpo.width - 4
        height: width
        radius: width / 2
        color: "transparent"
        border.width: 3
        border.color: tecla.luz
    }

    Text {
        anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter }
        width: parent.width + 14
        height: 28
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignTop
        text: tecla.texto
        wrapMode: Text.WordWrap
        maximumLineCount: 2
        color: Qt.rgba(0.91, 0.90, 1, 0.86)
        font.family: Estilo.letra
        font.pixelSize: 12
        font.weight: Font.Medium
        lineHeight: 0.95
    }

    Rectangle {
        anchors.fill: cuerpo
        anchors.margins: -3
        radius: tecla.redonda ? width / 2 : 12
        visible: tecla.activeFocus
        color: "transparent"
        border.width: 2
        border.color: Estilo.cian
    }

    MouseArea {
        id: toque
        anchors.fill: parent
        hoverEnabled: true
        enabled: tecla.disponible
        cursorShape: Qt.PointingHandCursor
        onClicked: tecla.clicked()
    }

    Keys.onSpacePressed: if (disponible) clicked()
    Keys.onReturnPressed: if (disponible) clicked()
    Accessible.role: Accessible.Button
    Accessible.name: texto
    Accessible.onPressAction: clicked()
}
