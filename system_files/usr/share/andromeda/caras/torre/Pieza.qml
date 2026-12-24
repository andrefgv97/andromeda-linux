/*
    Una pieza del tablero, en volumen: su color y su relieve los sacó assets/cubo/generar.py, y la luz de esta
    hora se la pone sombras/pieza.frag. Se puede estirar sin que se deformen sus orillas.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: pieza

    required property string cual
    required property QtObject luz
    property vector2d donde: Qt.vector2d(x, y)               // su esquina, en el cuarto
    property real escala: 1                                  // de su imagen, que viene al doble
    property vector4d corte: Qt.vector4d(0, 0, 0, 0)         // lo que no se estira, ya a su tamaño
    property color tinte: "white"
    property real pinta: 0
    property color prende: "black"
    property real fuerza: 0
    property real sombra: 0.55
    property real despega: 0
    readonly property vector2d fuente: Qt.vector2d(Math.max(1, color.implicitWidth) * escala / 2, Math.max(1, color.implicitHeight) * escala / 2)

    // Su color, como lo entiende la luz: sin la curva de la pantalla.
    function lineal(c, a) {
        return Qt.vector4d(Math.pow(c.r, 2.2), Math.pow(c.g, 2.2), Math.pow(c.b, 2.2), a);
    }

    Image { id: color; visible: false; source: "imagenes/" + pieza.cual + ".webp"; mipmap: true }
    Image { id: relieve; visible: false; source: "imagenes/" + pieza.cual + "-r.webp"; mipmap: true }

    ShaderEffect {
        readonly property real margen: pieza.sombra > 0 ? 34 + 60 * pieza.despega : 0
        readonly property vector2d medida: Qt.vector2d(pieza.width, pieza.height)
        readonly property vector2d fuente: pieza.fuente
        readonly property vector2d donde: pieza.donde
        readonly property vector4d corte: pieza.corte
        readonly property vector4d tinte: pieza.lineal(pieza.tinte, pieza.pinta)
        readonly property vector4d prende: pieza.lineal(pieza.prende, pieza.fuerza)
        readonly property real sombra: pieza.sombra
        readonly property real despega: pieza.despega
        readonly property real repisa: pieza.luz.repisa
        readonly property real inclina: pieza.luz.inclina
        readonly property vector4d ventana: pieza.luz.ventana
        readonly property vector4d foco1: pieza.luz.foco1
        readonly property vector4d foco2: pieza.luz.foco2
        readonly property vector4d pantalla: pieza.luz.pantalla
        readonly property vector4d resplandor: pieza.luz.resplandor
        readonly property var color: color
        readonly property var relieve: relieve

        anchors { fill: parent; margins: -margen }
        visible: color.status === Image.Ready && relieve.status === Image.Ready
        fragmentShader: "sombras/pieza.frag.qsb"
    }
}
