/*
    El cursor de un agente, con su nombre en una etiqueta de su color. Cada clic deja una
    onda. Lo dibuja la ventana, encima de la imagen en vivo, para que el nombre se lea aunque
    la cabina se vea en chico.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Shapes
import org.andromeda.estilo

Item {
    id: cursor

    property string nombre: ""
    property color tono: Estilo.violeta
    property bool calma: false
    property bool chico: false
    width: 1
    height: 1

    function pulsar() {
        if (!calma) {
            onda.restart();
        }
    }

    Rectangle {
        id: circulo
        anchors.centerIn: parent
        width: 14
        height: 14
        radius: width / 2
        color: "transparent"
        border.width: 2.5
        border.color: cursor.tono
        opacity: 0
    }

    ParallelAnimation {
        id: onda
        NumberAnimation { target: circulo; property: "scale"; from: 0.5; to: cursor.chico ? 2.2 : 4; duration: 420; easing.type: Easing.OutCubic }
        NumberAnimation { target: circulo; property: "opacity"; from: 0.95; to: 0; duration: 420 }
    }

    Shape {
        scale: cursor.chico ? 0.62 : 1
        transformOrigin: Item.TopLeft
        preferredRendererType: Shape.CurveRenderer

        // La sombra y luego la flecha, con la punta en el origen.
        ShapePath {
            strokeWidth: -1
            fillColor: Qt.rgba(0.02, 0.01, 0.08, 0.42)
            startX: 2; startY: 3
            PathLine { x: 2; y: 22 }
            PathLine { x: 6.6; y: 18 }
            PathLine { x: 9.6; y: 25 }
            PathLine { x: 13.2; y: 23.4 }
            PathLine { x: 10.2; y: 16.6 }
            PathLine { x: 16.4; y: 16.2 }
            PathLine { x: 2; y: 3 }
        }

        ShapePath {
            strokeColor: "#FFFFFF"
            strokeWidth: 1.6
            joinStyle: ShapePath.RoundJoin
            fillColor: cursor.tono
            startX: 0; startY: 0
            PathLine { x: 0; y: 19 }
            PathLine { x: 4.6; y: 15 }
            PathLine { x: 7.6; y: 22 }
            PathLine { x: 11.2; y: 20.4 }
            PathLine { x: 8.2; y: 13.6 }
            PathLine { x: 14.4; y: 13.2 }
            PathLine { x: 0; y: 0 }
        }
    }

    Rectangle {
        visible: cursor.nombre !== "" && !cursor.chico
        x: 13
        y: 19
        width: letras.implicitWidth + 16
        height: 20
        radius: 7
        color: cursor.tono
        border.width: 1
        border.color: Qt.rgba(1, 1, 1, 0.85)

        Text {
            id: letras
            anchors.centerIn: parent
            text: cursor.nombre
            textFormat: Text.PlainText
            color: cursor.tono.hslLightness > 0.6 && cursor.tono.r + cursor.tono.g > 0.9 || cursor.tono.g > 0.7 ? "#120E2E" : "#FFFFFF"
            font.family: Estilo.letra
            font.pixelSize: 12
            font.weight: Font.DemiBold
        }
    }
}
