/*
    Una llave de varias posiciones, como las de una consola: la lengüeta se desliza hasta la
    que se elige.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: selector

    property var opciones: []                    // [{ clave, texto }]
    property string puesta: ""
    property string descripcion: ""
    readonly property int lugar: Math.max(0, opciones.findIndex((o) => o.clave === puesta))
    readonly property real paso: (width - 6) / Math.max(1, opciones.length)
    signal elegida(string clave)

    implicitHeight: 40
    activeFocusOnTab: true

    function mover(cuanto) {
        elegida(opciones[Math.max(0, Math.min(opciones.length - 1, lugar + cuanto))].clave);
    }

    Rectangle {
        anchors.fill: parent
        radius: 10
        color: Qt.rgba(0, 0, 0, 0.34)
        border.width: selector.activeFocus ? 2 : 1
        border.color: selector.activeFocus ? Estilo.cian : Estilo.filo
    }

    Rectangle {
        x: 3 + selector.lugar * selector.paso
        y: 3
        width: selector.paso
        height: parent.height - 6
        radius: 8
        gradient: Gradient {
            GradientStop { position: 0; color: "#9F78FF" }
            GradientStop { position: 0.5; color: "#7A4CF0" }
            GradientStop { position: 1; color: "#5B31CC" }
        }
        border.width: 1
        border.color: Qt.rgba(1, 1, 1, 0.28)

        // Las estrías donde se apoya el dedo.
        Row {
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 3 }
            spacing: 3
            Repeater { model: 5; Rectangle { width: 1; height: 4; color: Qt.rgba(1, 1, 1, 0.4) } }
        }

        Behavior on x { NumberAnimation { duration: 170; easing.type: Easing.OutCubic } }
    }

    Repeater {
        model: selector.opciones

        Item {
            id: opcion
            required property var modelData
            required property int index
            x: 3 + index * selector.paso
            width: selector.paso
            height: selector.height

            Text {
                anchors.centerIn: parent
                anchors.verticalCenterOffset: -1
                text: opcion.modelData.texto
                color: opcion.index === selector.lugar ? "#FFFFFF" : Estilo.textoSuave
                font.family: Estilo.letra
                font.pixelSize: 14
                font.weight: opcion.index === selector.lugar ? Font.DemiBold : Font.Medium
            }

            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: selector.elegida(opcion.modelData.clave) }
            Accessible.role: Accessible.RadioButton
            Accessible.name: modelData.texto
            Accessible.checked: index === selector.lugar
            Accessible.onPressAction: selector.elegida(modelData.clave)
        }
    }

    Keys.onLeftPressed: mover(-1)
    Keys.onRightPressed: mover(1)
    Accessible.role: Accessible.Grouping
    Accessible.name: descripcion
}
