/*
    La tabla de los exámenes, recargada en el ventanal: de lejos se ven las palomas y los taches del último, o del que
    va. Al tocarla se abre la boleta.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: tablilla

    required property QtObject luz
    property var marcas: []                      // verdadero, bien; falso, mal
    property bool va: false
    property bool quieto: false
    readonly property bool encima: dedo.containsMouse || activeFocus
    readonly property color letra: luz.tinta(Qt.rgba(0.13, 0.17, 0.20, 1))
    signal tocada()

    width: 120
    height: 149
    rotation: encima ? 1.5 : 4
    transformOrigin: Item.BottomRight
    activeFocusOnTab: true
    Behavior on rotation { enabled: !tablilla.quieto; NumberAnimation { duration: 120 } }

    Pieza { anchors.fill: parent; cual: "tablilla"; luz: tablilla.luz; donde: Qt.vector2d(tablilla.x, tablilla.y); escala: 0.8; sombra: 0 }
    Text { x: 21; y: 30; text: Estilo.t("Examen", "Exam"); color: tablilla.letra; font { family: "B612"; pixelSize: 13; bold: true } }
    Grid {
        x: 20
        y: 51
        rows: 5
        flow: Grid.TopToBottom
        columnSpacing: 6
        Repeater {
            model: 10
            Item {
                id: celda
                required property int index
                readonly property bool hecha: index < tablilla.marcas.length
                readonly property bool bien: hecha && tablilla.marcas[index]
                readonly property color tinta: tablilla.luz.tinta(bien ? Qt.rgba(0.08, 0.43, 0.25, 1) : Qt.rgba(0.69, 0.10, 0.08, 1))
                component Trazo: Rectangle { height: 2.6; radius: 1.3; antialiasing: true; color: celda.tinta }
                width: 37
                height: 16.5
                Rectangle { x: 18; y: 9; width: 19; height: 1.6; antialiasing: true; color: tablilla.letra; opacity: 0.38 }
                // La que está haciendo.
                Rectangle {
                    anchors { fill: parent; margins: -1; bottomMargin: 1 }
                    visible: tablilla.va && celda.index === tablilla.marcas.length
                    color: "#b0ffd21f"
                    SequentialAnimation on opacity { running: tablilla.va && !tablilla.quieto; loops: Animation.Infinite; NumberAnimation { to: 0.35; duration: 900 } NumberAnimation { to: 1; duration: 900 } }
                }
                Trazo { visible: celda.bien; x: 0; y: 9; width: 7; rotation: 50 }
                Trazo { visible: celda.bien; x: 3; y: 7; width: 13; rotation: -57 }
                Trazo { visible: celda.hecha && !celda.bien; x: 1; y: 8; width: 13; rotation: 47 }
                Trazo { visible: celda.hecha && !celda.bien; x: 1; y: 8; width: 13; rotation: -52 }
            }
        }
    }
    Rectangle { anchors { fill: parent; margins: -3 } visible: tablilla.activeFocus; radius: 6; color: "transparent"; border { width: 3; color: "#ffffff" } }
    MouseArea { id: dedo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: tablilla.tocada() }
    Keys.onReturnPressed: tocada()
    Keys.onSpacePressed: tocada()
    Accessible.role: Accessible.Button
    Accessible.name: Estilo.t("Examen para agentes", "Exam for agents")
    Accessible.description: va ? Estilo.t("En curso", "In progress") : marcas.length ? Estilo.t("El último: %1 de %2 bien", "The last one: %1 of %2 right").arg(marcas.filter((m) => m).length).arg(marcas.length) : ""
    Accessible.onPressAction: tocada()
}
