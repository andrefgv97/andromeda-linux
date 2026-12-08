/*
    El avance del recorrido como una constelación: cada estación es una estrella.
    Las visitadas brillan en violeta y se puede volver a ellas; la actual es cian y
    late; las que faltan son puntos tenues, unidos por una línea punteada que se
    vuelve trazo de luz conforme avanzas.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Shapes
import org.andromeda.estilo

Item {
    id: constelacion

    property var estaciones: []
    property int actual: 0
    property bool quieto: false
    signal elegida(int indice)

    readonly property int cuantas: estaciones.length
    readonly property real margen: 64
    readonly property real altura: 24

    function posicion(i) {
        return margen + i * (width - 2 * margen) / Math.max(1, cuantas - 1);
    }

    // Una estrella de cuatro puntas de radio r, centrada en (r, r).
    function estrella(r) {
        const c = r, k = r * 0.16;
        return "M " + c + " 0 C " + (c + k) + " " + (c - k) + " " + (c + k) + " " + (c - k) + " " + (2 * r) + " " + c
            + " C " + (c + k) + " " + (c + k) + " " + (c + k) + " " + (c + k) + " " + c + " " + (2 * r)
            + " C " + (c - k) + " " + (c + k) + " " + (c - k) + " " + (c + k) + " 0 " + c
            + " C " + (c - k) + " " + (c - k) + " " + (c - k) + " " + (c - k) + " " + c + " 0 Z";
    }

    // Las líneas entre estrellas.
    Repeater {
        model: Math.max(0, constelacion.cuantas - 1)

        Item {
            id: tramo
            required property int index
            readonly property real desde: constelacion.posicion(index)
            readonly property real hasta: constelacion.posicion(index + 1)
            readonly property bool hecho: index < constelacion.actual
            x: desde
            y: constelacion.altura - 1
            width: hasta - desde
            height: 2

            // Puntos tenues: el camino que falta.
            Repeater {
                model: Math.max(0, Math.floor(tramo.width / 9))

                Rectangle {
                    required property int index
                    x: 4 + index * 9
                    y: 0
                    width: 2
                    height: 2
                    radius: 1
                    color: Estilo.textoTenue
                    opacity: 0.6
                }
            }

            // El trazo de luz: crece hacia la siguiente estrella al avanzar.
            Rectangle {
                height: 2
                radius: 1
                width: tramo.hecho ? tramo.width : 0
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: Estilo.violeta }
                    GradientStop { position: 1; color: "#9F8BFF" }
                }

                Behavior on width {
                    NumberAnimation { duration: constelacion.quieto ? 0 : 520; easing.type: Easing.OutCubic }
                }
            }
        }
    }

    Repeater {
        model: constelacion.estaciones

        Item {
            id: nodo
            required property int index
            required property var modelData
            readonly property bool visitada: index < constelacion.actual
            readonly property bool esActual: index === constelacion.actual
            width: 120
            height: constelacion.height
            x: constelacion.posicion(index) - width / 2

            // El brillo detrás de la estrella.
            Image {
                width: nodo.esActual ? 72 : 40
                height: width
                x: (nodo.width - width) / 2
                y: constelacion.altura - height / 2
                source: Qt.resolvedUrl("../images/" + (nodo.esActual ? "brillo-cian.png" : "brillo-violeta.png"))
                visible: nodo.visitada || nodo.esActual
                scale: nodo.esActual ? latido.valor : (zona.containsMouse ? 1.25 : 1)

                Behavior on width { NumberAnimation { duration: 300 } }
            }

            // Anillo de la estación actual.
            Rectangle {
                visible: nodo.esActual
                width: 34
                height: 34
                radius: 17
                x: (nodo.width - width) / 2
                y: constelacion.altura - height / 2
                color: "transparent"
                border.width: 1.5
                border.color: Qt.rgba(0.55, 0.91, 0.98, 0.6)
            }

            // La estrella (o, si falta, un punto con borde).
            Shape {
                readonly property real radio: nodo.esActual ? 13 : 9
                visible: nodo.visitada || nodo.esActual
                width: radio * 2
                height: radio * 2
                x: (nodo.width - width) / 2
                y: constelacion.altura - height / 2
                preferredRendererType: Shape.CurveRenderer
                scale: zona.containsMouse && nodo.visitada ? 1.2 : 1

                Behavior on scale { NumberAnimation { duration: 140 } }

                ShapePath {
                    strokeWidth: 0
                    strokeColor: "transparent"
                    fillGradient: LinearGradient {
                        x1: 0; y1: 0; x2: 0; y2: 26
                        GradientStop { position: 0; color: "#FFFFFF" }
                        GradientStop { position: 1; color: nodo.esActual ? Estilo.cian : "#B9A6FF" }
                    }
                    PathSvg { path: constelacion.estrella(nodo.esActual ? 13 : 9) }
                }
            }

            Rectangle {
                visible: !nodo.visitada && !nodo.esActual
                width: 10
                height: 10
                radius: 5
                x: (nodo.width - width) / 2
                y: constelacion.altura - height / 2
                color: Qt.rgba(0.04, 0.04, 0.12, 0.8)
                border.width: 1.5
                border.color: Estilo.textoTenue
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                y: constelacion.altura + 20
                text: Estilo.t(nodo.modelData.es, nodo.modelData.en)
                color: nodo.esActual ? Estilo.texto : (nodo.visitada ? Estilo.textoSuave : Estilo.textoTenue)
                font.family: Estilo.letra
                font.pixelSize: 13
                font.weight: nodo.esActual ? Font.DemiBold : Font.Normal
            }

            MouseArea {
                id: zona
                anchors.fill: parent
                enabled: nodo.visitada
                hoverEnabled: true
                cursorShape: nodo.visitada ? Qt.PointingHandCursor : Qt.ArrowCursor
                onClicked: constelacion.elegida(nodo.index)
            }

            Accessible.role: nodo.visitada ? Accessible.Button : Accessible.StaticText
            Accessible.name: Estilo.t(nodo.modelData.es, nodo.modelData.en)
                + (nodo.esActual ? Estilo.t(" (estás aquí)", " (you are here)") : "")
            Accessible.onPressAction: if (nodo.visitada) constelacion.elegida(nodo.index)
        }
    }

    // El latido de la estación actual.
    QtObject {
        id: latido
        property real valor: 1
    }

    SequentialAnimation {
        running: !constelacion.quieto && constelacion.visible
        loops: Animation.Infinite
        NumberAnimation { target: latido; property: "valor"; to: 1.18; duration: 1100; easing.type: Easing.InOutSine }
        NumberAnimation { target: latido; property: "valor"; to: 0.9; duration: 1100; easing.type: Easing.InOutSine }
    }
}
