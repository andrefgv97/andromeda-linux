/*
    La mesa: el material de cada tema, a tamaño natural, bajo una lámpara que cuelga. La lámpara sigue al
    puntero y se mece apenas; en su luz flota polvo. Al caer la noche se pone más cálida.
    El lino viene del tema «Lino y cuero» de andromedaphantom.com (assets/temas/fondos.py).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Window
import ".."

Escena {
    id: escena

    readonly property var mesas: ({
        "lino": { "color": "#2C2E33", "dia": 0.03, "noche": 0.085, "polvo": "#FFE9C7", "cuanto": 0.42 },
        "metal": { "color": "#33373D", "dia": 0.02, "noche": 0.075, "polvo": "#E8F1FF", "cuanto": 0.26 },
        "papel": { "color": "#6B4728", "dia": 0.04, "noche": 0.10, "polvo": "#FFE2B0", "cuanto": 0.46 }
    })
    readonly property string material: mesas[variante] ? variante : "lino"
    readonly property var esta: mesas[material]
    readonly property string carpeta: "../../../../org.andromeda.mesa/contents/images/"

    // Dónde cae la luz: a seis décimas del camino entre el centro y el puntero, más lo que se mece el cable.
    readonly property real mece: anima ? 1 : 0
    readonly property real luzX: width / 2 * (1 + 0.6 * px) + mece * height * (0.030 * Math.sin(reloj * 0.71) + 0.012 * Math.sin(reloj * 0.43 + 2))
    readonly property real luzY: height / 2 * (1 + 0.6 * py) + mece * height * (0.016 * Math.sin(reloj * 0.71 + 1.2) + 0.010 * Math.sin(reloj * 0.37))

    Rectangle {
        anchors.fill: parent
        color: escena.esta.color
    }

    // El material va punto por punto: en pantallas de mucha resolución la fibra también es fina.
    Item {
        anchors.fill: parent
        clip: true

        Image {
            width: Math.ceil(parent.width * escena.densidad)
            height: Math.ceil(parent.height * escena.densidad)
            transformOrigin: Item.TopLeft
            scale: 1 / escena.densidad
            source: Qt.resolvedUrl(escena.carpeta + escena.material + ".jpg")
            fillMode: Image.Tile
            horizontalAlignment: Image.AlignLeft
            verticalAlignment: Image.AlignTop
            smooth: escena.densidad % 1 !== 0
            asynchronous: true
        }

        Image {
            readonly property real lado: escena.height * 6.4
            width: lado
            height: lado
            x: escena.luzX - lado / 2
            y: escena.luzY - lado / 2
            source: Qt.resolvedUrl(escena.carpeta + escena.material + "-lampara.png")
            smooth: true
            asynchronous: true
        }

        Image {
            readonly property real lado: escena.height * 2.4
            width: lado
            height: lado
            x: escena.luzX - lado / 2
            y: escena.luzY - lado / 2
            source: Qt.resolvedUrl(escena.carpeta + "luz.png")
            opacity: escena.esta.dia + (escena.esta.noche - escena.esta.dia) * escena.noche
            smooth: true
            asynchronous: true
        }

        // El polvo solo se ve donde le da la luz.
        Repeater {
            model: escena.anima ? 34 : 0

            Rectangle {
                id: mota
                required property int index
                readonly property real semilla: (index * 0.754877 + 0.13) % 1
                readonly property real otra: (index * 0.569840 + 0.41) % 1
                readonly property real t: escena.reloj * (0.35 + 0.5 * otra)
                readonly property real lejos: Math.hypot(x - escena.luzX, y - escena.luzY) / escena.height

                width: escena.height * (0.0011 + 0.0021 * semilla * semilla)
                height: width
                radius: width / 2
                antialiasing: true
                color: escena.esta.polvo
                x: ((semilla + t * 0.0045 + 0.018 * Math.sin(t * 0.31 + 6 * otra)) % 1) * escena.width
                y: ((otra + 1 - (t * 0.0032) % 1 + 0.022 * Math.sin(t * 0.23 + 9 * semilla)) % 1) * escena.height
                opacity: escena.esta.cuanto * Math.exp(-lejos * lejos * 5) * (0.45 + 0.55 * Math.sin(t * (0.6 + semilla) + index))
            }
        }
    }
}
