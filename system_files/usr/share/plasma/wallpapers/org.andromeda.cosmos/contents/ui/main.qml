/*
    Andromeda cósmico: fondo animado de Andromeda Linux.

    La galaxia de Andrómeda gira despacio, como un disco, y las estrellas titilan. De noche
    cae alguna fugaz (ver Fugaces.qml).
    Para gastar poco dibuja a 20 cuadros por segundo, y se pausa sola cuando una
    ventana maximizada o un juego tapa el escritorio, con batería baja, con el Modo
    Estudio encendido o si el escritorio se dibuja sin aceleración gráfica (máquinas
    virtuales).
    Las medidas son las mismas del fondo fijo (assets/tema/componer.py).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: fondo

    readonly property real centroX: 0.58
    readonly property real centroY: 0.47
    readonly property real diametro: height * 0.78
    // El disco ocupa el 82 % de su imagen; el resto es el brillo de alrededor.
    readonly property real ladoDisco: diametro / 0.82

    readonly property bool tapado: configuration.PausarTapado
        && vigia.status === Loader.Ready && vigia.item.tapado
    readonly property bool bateriaBaja: configuration.PausarConBateria
        && bateria.status === Loader.Ready && bateria.item.baja
    readonly property bool sinAceleracion: configuration.PausarSinAceleracion
        && aceleracion.status === Loader.Ready && aceleracion.item.sinAceleracion
    readonly property bool grabando: configuration.PausarEnEstudio
        && estudio.status === Loader.Ready && estudio.item.encendido
    readonly property bool animando: configuration.Animacion && !tapado && !bateriaBaja
        && !sinAceleracion && !grabando

    property real angulo: 0
    property real fase: 0

    accentColor: "#8B5CF6"

    Rectangle {
        anchors.fill: parent
        color: "#0B0B1E"
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/cielo.jpg")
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
            source: Qt.resolvedUrl("../images/disco.png")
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
        active: fondo.animando && fondo.configuration.Fugaces
        source: "Fugaces.qml"
    }

    // Una vuelta cada cinco minutos, a 20 cuadros por segundo.
    Timer {
        interval: 50
        repeat: true
        running: fondo.animando
        onTriggered: {
            fondo.angulo = (fondo.angulo - 0.06) % 360;
            fondo.fase = fondo.fase + 0.05;
        }
    }

    // Vigías opcionales: si alguno no carga, el fondo sigue funcionando.
    Loader {
        id: vigia
        active: fondo.configuration.PausarTapado
        source: "Vigia.qml"
    }

    Loader {
        id: bateria
        active: fondo.configuration.PausarConBateria
        source: "Bateria.qml"
    }

    Loader {
        id: aceleracion
        active: fondo.configuration.PausarSinAceleracion
        source: "Aceleracion.qml"
    }

    Loader {
        id: estudio
        active: fondo.configuration.PausarEnEstudio
        source: "Estudio.qml"
    }

    // Los nombres de tus archivos, con la letra del tema.
    Loader {
        source: "Letra.qml"
    }
}
