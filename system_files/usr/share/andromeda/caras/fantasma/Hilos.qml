/*
    Lo que va bordado en el telón: el título, el camino por Tor y el letrero del cordón. Aquí va cada
    cosa del color de su hilo; las puntadas y el volumen se los pone bordado.frag.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Shapes
import org.andromeda.estilo

Item {
    id: hilos

    required property var f

    // ── El título ────────────────────────────────────────────────────────────
    Text {
        id: titulo
        x: 92
        y: 44
        width: hilos.f.ala - 250
        height: 150
        text: hilos.f.solo ? Estilo.t("Aquí no hay nadie.", "There’s no one here.") : Estilo.t("Aquí casi no hay nadie.", "There’s almost no one here.")
        color: "#ece7ff"
        verticalAlignment: Text.AlignVCenter
        fontSizeMode: Text.HorizontalFit
        minimumPixelSize: 40
        font { family: "IM FELL English"; italic: true; pixelSize: 124 }
    }
    Text {
        x: 98
        y: 202
        width: hilos.f.ala - 330
        text: hilos.f.dice
        color: "#bdb2f2"
        wrapMode: Text.Wrap
        lineHeight: 1.02
        font { family: "IM FELL English"; italic: true; pixelSize: 33 }
    }

    // ── El camino ────────────────────────────────────────────────────────────
    Repeater {
        model: hilos.f.puntadas

        Rectangle {
            required property var modelData
            required property int index
            x: modelData.x - width / 2
            y: modelData.y - height / 2
            width: 9.5
            height: 3.6
            radius: 1.8
            rotation: modelData.r
            color: "#a99cff"
            antialiasing: true
            visible: index < hilos.f.cosidas * hilos.f.puntadas.length
        }
    }
    Repeater {
        model: hilos.f.estrellas

        Item {
            id: estrella
            required property var modelData
            required property int index
            readonly property real r: modelData.orilla ? 21 : 16
            x: modelData.x
            y: modelData.y
            visible: index <= hilos.f.cosidas * (hilos.f.estrellas.length - 1) + 0.001

            Shape {
                visible: !estrella.modelData.mirilla
                x: -estrella.r
                y: -estrella.r
                width: 2 * estrella.r
                height: width
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    readonly property real r: estrella.r
                    readonly property real c: r * 0.16
                    fillColor: "#ffffff"
                    strokeWidth: -1
                    startX: r; startY: 0
                    PathQuad { x: 2 * estrella.r; y: estrella.r; controlX: estrella.r * 1.16; controlY: estrella.r * 0.84 }
                    PathQuad { x: estrella.r; y: 2 * estrella.r; controlX: estrella.r * 1.16; controlY: estrella.r * 1.16 }
                    PathQuad { x: 0; y: estrella.r; controlX: estrella.r * 0.84; controlY: estrella.r * 1.16 }
                    PathQuad { x: estrella.r; y: 0; controlX: estrella.r * 0.84; controlY: estrella.r * 0.84 }
                }
            }
            Column {
                // Las de arriba llevan su nombre encima, para que el hilo no lo cruce.
                y: estrella.modelData.alta ? -estrella.r - 6 - height : estrella.modelData.mirilla ? 56 : estrella.r + 4
                x: estrella.modelData.lado === "iz" ? -estrella.r : estrella.modelData.lado === "de" ? 46 - width : -width / 2
                spacing: -3
                Text {
                    anchors.horizontalCenter: estrella.modelData.lado ? undefined : parent.horizontalCenter
                    text: estrella.modelData.nombre
                    color: "#ded7ff"
                    font { family: "IM FELL English"; italic: true; pixelSize: 35 }
                }
                Text {
                    anchors.horizontalCenter: estrella.modelData.lado ? undefined : parent.horizontalCenter
                    visible: text !== ""
                    text: estrella.modelData.papel
                    color: "#9d91dd"
                    font { family: "IM FELL English SC"; pixelSize: 23 }
                }
            }
        }
    }

    // ── El cordón ────────────────────────────────────────────────────────────
    Column {
        x: hilos.f.cordonX - 44 - width
        y: hilos.f.cordonY - 74
        spacing: 2
        Text {
            anchors.right: parent.right
            text: hilos.f.cordonDice
            color: "#ffdf9e"
            font { family: "IM FELL English"; italic: true; pixelSize: 31 }
        }
        Rectangle { anchors.right: parent.right; width: parent.width; height: 2.6; radius: 1.3; color: "#c89a4c"; antialiasing: true }
        Text {
            anchors.right: parent.right
            topPadding: 6
            visible: text !== ""
            text: hilos.f.apagarDice
            color: "#a99bd8"
            font { family: "IM FELL English"; italic: true; pixelSize: 24 }
        }
    }
}
