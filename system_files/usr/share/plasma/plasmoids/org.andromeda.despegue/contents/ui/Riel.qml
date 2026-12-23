/*
    Un riel de cristal con varias opciones, de las que se elige una.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Hueco {
    id: riel

    property var opciones: []          // [{ clave, nombre, texto }]
    property string elegida: ""
    signal elegir(string clave)

    implicitHeight: 38
    radius: 11

    Row {
        id: fila
        anchors.fill: parent
        anchors.margins: 4
        spacing: 4

        Repeater {
            model: riel.opciones

            Rectangle {
                id: segmento
                required property var modelData
                readonly property bool esta: riel.elegida === modelData.clave
                width: (fila.width - fila.spacing * (riel.opciones.length - 1)) / Math.max(1, riel.opciones.length)
                height: fila.height
                radius: 8
                activeFocusOnTab: true
                color: esta ? Qt.rgba(0.545, 0.361, 0.965, 0.8) : Qt.rgba(1, 1, 1, zona.containsMouse ? 0.08 : 0)
                border.width: activeFocus ? 2 : (esta ? 1 : 0)
                border.color: activeFocus ? Estilo.cian : Qt.rgba(1, 1, 1, 0.3)

                function toma() {
                    if (!esta) {
                        riel.elegir(modelData.clave);
                    }
                }

                Rectangle {
                    visible: segmento.esta
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 2 }
                    height: parent.height / 2 - 2
                    radius: 6
                    gradient: Gradient {
                        GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.3) }
                        GradientStop { position: 1; color: Qt.rgba(1, 1, 1, 0.02) }
                    }
                }

                Text {
                    anchors.centerIn: parent
                    width: Math.min(implicitWidth, parent.width - 8)
                    text: segmento.modelData.nombre
                    color: segmento.esta ? Estilo.texto : Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    font.weight: segmento.esta ? Font.DemiBold : Font.Normal
                    elide: Text.ElideRight
                }

                MouseArea {
                    id: zona
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: segmento.toma()
                }

                Keys.onSpacePressed: toma()
                Keys.onReturnPressed: toma()
                Accessible.role: Accessible.RadioButton
                Accessible.name: modelData.nombre + (modelData.texto ? ". " + modelData.texto : "")
                Accessible.checkable: true
                Accessible.checked: esta
                Accessible.onPressAction: toma()
            }
        }
    }
}
