/*
    El fondo de Despegue: el mismo cielo y la misma galaxia del escritorio cósmico.
    En la intro la galaxia queda al centro, detrás de Sudo; en el recorrido se va abajo
    a la izquierda, para que Sudo siga parado frente a ella y la tarjeta tenga cielo
    oscuro detrás. Usa las imágenes del fondo org.andromeda.cosmos, sin copiarlas.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: fondo

    // Sin aceleración gráfica o sin animaciones: la galaxia no gira ni titilan las estrellas.
    property bool quieto: false
    // 0: la intro (galaxia al centro); 1: el recorrido (abajo a la izquierda).
    property real recorrido: 0
    property real angulo: 0
    property real fase: 0
    readonly property string imagenes: "file:///usr/share/plasma/wallpapers/org.andromeda.cosmos/contents/images/"

    Behavior on recorrido {
        NumberAnimation { duration: fondo.quieto ? 0 : 1300; easing.type: Easing.InOutCubic }
    }

    Rectangle {
        anchors.fill: parent
        color: Estilo.noche
    }

    Image {
        anchors.fill: parent
        source: fondo.imagenes + "cielo.jpg"
        // La ventana mide unos 1080 × 700: con 2160 sobra, aun en pantallas de alta densidad.
        sourceSize.width: 2160
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }

    Image {
        anchors.fill: parent
        source: fondo.imagenes + "estrellas-a.png"
        fillMode: Image.Tile
        opacity: 0.3 + 0.55 * (0.5 + 0.5 * Math.sin(fondo.fase * 1.7))
        asynchronous: true
    }

    Image {
        anchors.fill: parent
        source: fondo.imagenes + "estrellas-b.png"
        fillMode: Image.Tile
        horizontalAlignment: Image.AlignRight
        verticalAlignment: Image.AlignBottom
        opacity: 0.3 + 0.55 * (0.5 + 0.5 * Math.sin(fondo.fase * 1.3 + 2.1))
        asynchronous: true
    }

    // La galaxia, inclinada como en el escritorio; el disco gira dentro.
    Item {
        id: galaxia

        readonly property real diametro: fondo.height * (1.0 - 0.18 * fondo.recorrido)
        width: diametro / 0.82
        height: width
        x: fondo.width * (0.5 - 0.36 * fondo.recorrido) - width / 2
        y: fondo.height * (0.54 + 0.24 * fondo.recorrido) - height / 2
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
            source: fondo.imagenes + "disco.png"
            sourceSize.width: 1600
            rotation: fondo.angulo
            smooth: true
            mipmap: true
            asynchronous: true
        }
    }

    // Un velo que oscurece abajo (donde van los botones) y un poco los bordes.
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.rgba(0.04, 0.04, 0.12, 0.35) }
            GradientStop { position: 0.45; color: Qt.rgba(0.04, 0.04, 0.12, 0.05) }
            GradientStop { position: 1; color: Qt.rgba(0.04, 0.04, 0.12, 0.55) }
        }
    }

    Timer {
        interval: 50
        repeat: true
        running: !fondo.quieto && fondo.visible
        onTriggered: {
            fondo.angulo = (fondo.angulo - 0.08) % 360;
            fondo.fase = fondo.fase + 0.05;
        }
    }
}
