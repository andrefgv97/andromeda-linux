/*
    La cápsula de contención: el programa flota entre la lámina de atrás y el vidrio de
    enfrente, y la luz de adentro dice cómo va. Cian: mirando. Rosa: peligroso. Ámbar:
    sospechoso.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Shapes
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

Item {
    id: capsula

    property string como: "vacia"      // vacia, observando o un veredicto
    property string icono: ""
    property bool calma: false
    property bool encima: false        // hay un archivo en el aire, sobre la ventana
    readonly property real e: width / 560
    readonly property color luz: ({ "peligroso": "#FF4D7A", "sospechoso": "#F5A524", "nada-raro": "#38BDF8",
                                    "sin-probar": "#A9A3C9", "observando": "#22D3EE" })[como] || (encima ? "#22D3EE" : "#8B5CF6")
    property real fase: 0

    implicitWidth: 264
    implicitHeight: width * 900 / 560

    Timer {
        interval: 40
        repeat: true
        running: !capsula.calma && capsula.visible
        onTriggered: capsula.fase = (capsula.fase + 0.04) % 6283.1853
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/capsula-atras.png")
        mipmap: true
    }

    // La luz de adentro: respira mientras observa.
    Shape {
        id: resplandor
        anchors.fill: parent
        opacity: capsula.como === "vacia" && !capsula.encima ? 0.35 : 0.72 + 0.2 * Math.sin(capsula.fase * (capsula.como === "peligroso" ? 3.2 : 1.3))

        ShapePath {
            strokeWidth: -1
            fillGradient: RadialGradient {
                centerX: capsula.width / 2; centerY: 460 * capsula.e
                focalX: centerX; focalY: centerY
                centerRadius: 290 * capsula.e
                GradientStop { position: 0; color: Qt.rgba(capsula.luz.r, capsula.luz.g, capsula.luz.b, 0.62) }
                GradientStop { position: 0.55; color: Qt.rgba(capsula.luz.r, capsula.luz.g, capsula.luz.b, 0.20) }
                GradientStop { position: 1; color: Qt.rgba(capsula.luz.r, capsula.luz.g, capsula.luz.b, 0) }
            }
            startX: 74 * capsula.e; startY: 160 * capsula.e
            PathLine { x: 486 * capsula.e; y: 160 * capsula.e }
            PathLine { x: 486 * capsula.e; y: 772 * capsula.e }
            PathArc { x: 74 * capsula.e; y: 772 * capsula.e; radiusX: 206 * capsula.e; radiusY: 40 * capsula.e }
        }
    }

    // Burbujas que suben: el líquido está vivo mientras hay algo adentro.
    Repeater {
        model: capsula.calma || capsula.como === "vacia" ? 0 : 11

        Rectangle {
            required property int index
            readonly property real vuelta: (capsula.fase * (0.10 + 0.017 * index) + index * 0.37) % 1
            width: (6 + (index * 7) % 11) * capsula.e * 1.4
            height: width
            radius: width / 2
            x: (130 + (index * 97) % 300 + 10 * Math.sin(capsula.fase + index)) * capsula.e
            y: (760 - 580 * vuelta) * capsula.e
            opacity: 0.55 * Math.min(1, vuelta * 6, (1 - vuelta) * 5)
            color: Qt.rgba(1, 1, 1, 0.10)
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, 0.75)
        }
    }

    Kirigami.Icon {
        id: especimen
        visible: capsula.icono !== ""
        source: capsula.icono
        fallback: "application-x-executable"
        width: 190 * capsula.e
        height: width
        x: (capsula.width - width) / 2 + (capsula.como === "peligroso" ? 3 * capsula.e * Math.sin(capsula.fase * 17) : 0)
        y: 360 * capsula.e + 14 * capsula.e * Math.sin(capsula.fase * 1.1)
        rotation: 5 * Math.sin(capsula.fase * 0.7)
        opacity: 0.95
    }

    // Vacía: por dónde entra.
    Text {
        visible: capsula.como === "vacia" && (capsula.icono === "" || capsula.encima)
        anchors.horizontalCenter: parent.horizontalCenter
        y: 370 * capsula.e
        width: 340 * capsula.e
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: capsula.encima ? Estilo.t("Suéltalo", "Drop it") : Estilo.t("Arrastra aquí un programa", "Drag a program here")
        color: Estilo.texto
        font.family: Estilo.letra
        font.pixelSize: 17
        font.weight: Font.Medium
        lineHeight: 1.15
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/capsula-frente.png")
        mipmap: true
    }
}
