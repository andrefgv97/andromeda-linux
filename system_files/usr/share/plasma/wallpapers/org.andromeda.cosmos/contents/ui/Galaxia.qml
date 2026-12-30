/*
    La galaxia de Andrómeda: el cielo, las estrellas que titilan, el disco que gira, sus dos compañeras y las
    fugaces. Las medidas son las mismas del fondo fijo (assets/tema/componer.py).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: fondo

    property real angulo: 0
    property real fase: 0
    property bool animando: true
    property bool fugaces: true

    readonly property real centroX: 0.58
    readonly property real centroY: 0.47
    readonly property real diametro: height * 0.78
    // El disco ocupa el 82 % de su imagen; el resto es el brillo de alrededor.
    readonly property real ladoDisco: diametro / 0.82
    // El cielo (3840 × 2160) y el disco (2048) se abren del tamaño en que se van a ver: en una pantalla de
    // 1080 puntos ocupan la cuarta parte de la memoria y salen iguales.
    readonly property real delCielo: Math.min(1, Math.max(width / 3840, height / 2160) * Screen.devicePixelRatio)
    readonly property int delDisco: Math.min(2048, Math.ceil(ladoDisco * Screen.devicePixelRatio))

    Rectangle {
        anchors.fill: parent
        color: "#0B0B1E"
    }

    Image {
        anchors.fill: parent
        source: fondo.delCielo > 0 ? Qt.resolvedUrl("../images/cielo.jpg") : ""
        sourceSize: Qt.size(Math.ceil(3840 * fondo.delCielo), Math.ceil(2160 * fondo.delCielo))
        retainWhileLoading: true
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        smooth: true
    }

    // Estrellas que titilan: dos mosaicos transparentes con distinto ritmo.
    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/estrellas-a.png")
        fillMode: Image.Tile
        opacity: 0.25 + 0.6 * (0.5 + 0.5 * Math.sin(fondo.fase * 1.7))
        asynchronous: true
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/estrellas-b.png")
        fillMode: Image.Tile
        horizontalAlignment: Image.AlignRight
        verticalAlignment: Image.AlignBottom
        opacity: 0.25 + 0.6 * (0.5 + 0.5 * Math.sin(fondo.fase * 1.3 + 2.1))
        asynchronous: true
    }

    // La galaxia: se aplana (inclinación) y se gira; el disco da vueltas dentro.
    Item {
        id: galaxia
        width: fondo.ladoDisco
        height: fondo.ladoDisco
        x: fondo.width * fondo.centroX - width / 2
        y: fondo.height * fondo.centroY - height / 2
        transform: [
            Scale {
                origin.x: galaxia.width / 2
                origin.y: galaxia.height / 2
                yScale: 0.44
            },
            Rotation {
                origin.x: galaxia.width / 2
                origin.y: galaxia.height / 2
                angle: -22
            }
        ]

        Image {
            anchors.fill: parent
            source: fondo.delDisco > 0 ? Qt.resolvedUrl("../images/disco.png") : ""
            sourceSize: Qt.size(fondo.delDisco, fondo.delDisco)
            retainWhileLoading: true
            rotation: fondo.angulo
            smooth: true
            mipmap: true
            asynchronous: true
        }
    }

    // M32 y M110, las galaxias compañeras. No giran con el disco.
    Image {
        readonly property real lado: fondo.diametro * 0.07
        width: lado
        height: lado
        x: fondo.width * fondo.centroX + 0.11 * fondo.diametro - lado / 2
        y: fondo.height * fondo.centroY - 0.12 * fondo.diametro - lado / 2
        source: Qt.resolvedUrl("../images/m32.png")
        smooth: true
    }

    Image {
        readonly property real lado: fondo.diametro * 0.13
        width: lado
        height: lado
        x: fondo.width * fondo.centroX - 0.30 * fondo.diametro - lado / 2
        y: fondo.height * fondo.centroY + 0.20 * fondo.diametro - lado / 2
        rotation: -38
        source: Qt.resolvedUrl("../images/m110.png")
        smooth: true
    }

    // Por delante de todo: las fugaces caen en nuestro aire, no entre las estrellas. Solo
    // existen mientras el fondo se mueve.
    Loader {
        anchors.fill: parent
        active: fondo.animando && fondo.fugaces
        source: "Fugaces.qml"
    }
}
