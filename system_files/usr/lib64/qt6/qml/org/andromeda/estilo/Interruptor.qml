/*
    Un interruptor de cristal: apagado es un hueco claro; encendido se llena de violeta
    a cian y la perla se corre a la derecha. En los demás temas usa el canal y la perilla de
    cada uno. Se activa con clic, Espacio o Intro.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.ksvg as KSvg

Item {
    id: interruptor

    property bool encendido: false
    property bool ocupado: false
    property string descripcion: ""
    signal cambiado(bool valor)

    implicitWidth: Estilo.vestido ? 46 : 54
    implicitHeight: Estilo.vestido ? 24 : 30
    activeFocusOnTab: true
    opacity: ocupado ? 0.6 : 1

    function alternar() {
        if (!ocupado) {
            cambiado(!encendido);
        }
    }

    KSvg.FrameSvgItem {
        anchors.fill: parent
        anchors.margins: 1
        visible: Estilo.vestido
        imagePath: Estilo.mudando ? "" : "widgets/switch"
        prefix: "inactive"
    }

    KSvg.FrameSvgItem {
        anchors.fill: parent
        anchors.margins: 1
        visible: Estilo.vestido && opacity > 0
        opacity: interruptor.encendido ? 1 : 0
        imagePath: Estilo.mudando ? "" : "widgets/switch"
        prefix: "active"
        Behavior on opacity { NumberAnimation { duration: 160 } }
    }

    KSvg.SvgItem {
        width: 22
        height: 22
        y: 1
        x: interruptor.encendido ? parent.width - width - 1 : 1
        visible: Estilo.vestido
        imagePath: "widgets/switch"
        elementId: "handle"
        Behavior on x { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
    }

    Rectangle {
        anchors.fill: parent
        anchors.margins: -2
        visible: Estilo.vestido && interruptor.activeFocus
        radius: height / 2
        color: "transparent"
        border.width: 2
        border.color: Estilo.cian
    }

    Rectangle {
        id: riel
        visible: !Estilo.vestido
        anchors.fill: parent
        radius: height / 2
        color: Qt.rgba(0.91, 0.90, 1, 0.1)
        border.width: interruptor.activeFocus ? 2 : 1
        border.color: interruptor.activeFocus ? Estilo.cian : Qt.rgba(1, 1, 1, 0.16)

        Rectangle {
            anchors.fill: parent
            anchors.margins: 1
            radius: height / 2
            opacity: interruptor.encendido ? 1 : 0
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Estilo.violeta }
                GradientStop { position: 1; color: Estilo.cian }
            }

            Behavior on opacity { NumberAnimation { duration: 160 } }
        }
    }

    // La perla: brillo arriba y sombra abajo.
    Rectangle {
        visible: !Estilo.vestido
        width: parent.height - 6
        height: width
        radius: width / 2
        y: 3
        x: interruptor.encendido ? parent.width - width - 3 : 3
        gradient: Gradient {
            GradientStop { position: 0; color: "#FFFFFF" }
            GradientStop { position: 1; color: "#CFC7F5" }
        }
        border.width: 1
        border.color: Qt.rgba(0.1, 0.08, 0.3, 0.35)

        Behavior on x { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
    }

    MouseArea {
        anchors.fill: parent
        anchors.margins: -8
        cursorShape: Qt.PointingHandCursor
        onClicked: interruptor.alternar()
    }

    Keys.onSpacePressed: interruptor.alternar()
    Keys.onReturnPressed: interruptor.alternar()
    Accessible.role: Accessible.CheckBox
    Accessible.name: interruptor.descripcion
    Accessible.checkable: true
    Accessible.checked: interruptor.encendido
    Accessible.onToggleAction: interruptor.alternar()
    Accessible.onPressAction: interruptor.alternar()
}
