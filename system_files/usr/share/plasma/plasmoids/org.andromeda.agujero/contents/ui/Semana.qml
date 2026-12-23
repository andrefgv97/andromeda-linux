/*
    La curva de luz de los últimos siete días: un agujero negro se estudia así, por cuánto brilla
    lo que le va cayendo. Al pasar el puntero, cada día dice cuántas se tragó.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Row {
    id: semana

    property var dias: []                        // [["2026-12-23", tragadas, preguntas], …]
    property int hoy: 0                          // lo de hoy, al momento
    readonly property int tope: Math.max(20, ...dias.map((d, i) => i === dias.length - 1 ? hoy : d[1]))
    property int senalado: -1

    spacing: 0

    Repeater {
        model: semana.dias

        Item {
            id: dia
            required property var modelData
            required property int index
            readonly property bool esHoy: index === semana.dias.length - 1
            readonly property int cuantas: esHoy ? semana.hoy : modelData[1]
            readonly property var fecha: new Date(modelData[0] + "T12:00:00")
            width: semana.width / 7
            height: semana.height

            Accessible.role: Accessible.StaticText
            Accessible.name: fecha.toLocaleDateString(Qt.locale(), "dddd") + ": " + cuantas

            // El resplandor, y encima el filamento.
            Rectangle {
                anchors { horizontalCenter: parent.horizontalCenter; bottom: base.top }
                width: 20
                height: filamento.height + 8
                radius: 10
                visible: dia.cuantas > 0
                gradient: Gradient {
                    GradientStop { position: 0; color: Qt.rgba(0.957, 0.447, 0.714, dia.esHoy ? 0.30 : 0.13) }
                    GradientStop { position: 1; color: Qt.rgba(0.545, 0.361, 0.965, 0) }
                }
            }
            Rectangle {
                id: filamento
                anchors { horizontalCenter: parent.horizontalCenter; bottom: base.top }
                width: dia.esHoy ? 6 : 4
                height: Math.max(2, (semana.height - 26) * Math.sqrt(dia.cuantas / semana.tope))
                radius: width / 2
                opacity: dia.esHoy || semana.senalado === dia.index ? 1 : 0.72
                gradient: Gradient {
                    GradientStop { position: 0; color: "#FFF1F7" }
                    GradientStop { position: 0.35; color: "#F9A8D4" }
                    GradientStop { position: 1; color: "#7C4DF0" }
                }
                Behavior on height { NumberAnimation { duration: 500; easing.type: Easing.OutCubic } }
            }
            Rectangle {
                id: base
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom; bottomMargin: 18 }
                height: 1
                color: Qt.rgba(0.91, 0.90, 1, 0.22)
            }
            Text {
                anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
                text: dia.fecha.toLocaleDateString(Qt.locale(), "ddd").charAt(0).toUpperCase()
                color: dia.esHoy ? "#FFFFFF" : Qt.rgba(0.91, 0.90, 1, 0.70)
                font.family: Estilo.letra
                font.pixelSize: 11
                font.weight: dia.esHoy ? Font.Bold : Font.Normal
            }

            HoverHandler { onHoveredChanged: semana.senalado = hovered ? dia.index : semana.senalado === dia.index ? -1 : semana.senalado }
        }
    }
}
