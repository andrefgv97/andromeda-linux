/*
    La utilería: todo lo que hay en el foro, cada cosa en su lugar. Se dibuja dos veces, y no se ve
    ninguna: una es el color de cada cosa y la otra su relieve. Con las dos, noche.frag las alumbra. Solo
    se vuelve a dibujar cuando algo cambia; por eso Sudo, que no se está quieto, no va aquí.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: utileria

    required property var f                      // dónde va cada cosa y cómo está (main.qml)
    required property bool relieve
    required property var hilos
    required property var letras
    required property var grano

    ShaderEffect {
        width: utileria.f.ala
        height: utileria.f.piso
        property var hilos: utileria.hilos
        property real relieve: utileria.relieve ? 1 : 0
        property real bulto: utileria.f.nitidez < 1 ? 0 : 1
        property size medida: Qt.size(width, height)
        fragmentShader: "sombras/bordado.frag.qsb"
    }

    Pieza { cual: "mirilla"; relieve: utileria.relieve; x: utileria.f.mirillaX - 60; y: utileria.f.mirillaY - 60; width: 120; height: 120 }

    // ── La puerta, con sus cuatro cerrojos ───────────────────────────────────
    Pieza { cual: "puerta"; relieve: utileria.relieve; x: utileria.f.puertaX - 185; y: utileria.f.piso - 700; width: 370; height: 740 }
    Pieza { cual: "letrero"; relieve: utileria.relieve; x: utileria.f.puertaX - 140; y: utileria.f.letreroY - 68; width: 280; height: 110 }
    Repeater {
        model: utileria.f.cerrojos

        Item {
            id: cerrojo
            required property var modelData
            required property int index
            readonly property string esta: utileria.f.como[index]
            y: utileria.f.cerrojoY[index]

            Item {
                readonly property int cuadro: Math.round(cerrojo.tapa * 7)
                x: utileria.f.cerrojoX - 53 + 12
                y: -53
                width: 106
                height: 106
                clip: true
                Pieza { cual: "cerrojos"; relieve: utileria.relieve; x: -parent.cuadro * 106; width: 848; height: 106 }
            }
            // La tapa cae de golpe y se abre despacio.
            property real tapa: esta === "abierto" || esta === "no" ? 1 : 0
            Behavior on tapa { NumberAnimation { duration: utileria.f.quieto ? 0 : cerrojo.tapa > 0.5 ? 190 : 340; easing.type: cerrojo.tapa > 0.5 ? Easing.InQuad : Easing.InOutSine } }

            Column {
                visible: !utileria.relieve
                x: utileria.f.cerrojoX + 44
                anchors.verticalCenter: parent.top
                spacing: -4
                Text {
                    text: cerrojo.modelData.nombre
                    color: "#e2d6b4"
                    font { family: "IM FELL English"; italic: true; pixelSize: 30 }
                }
                Text {
                    text: cerrojo.modelData.estados[cerrojo.esta]
                    color: cerrojo.esta === "no" ? "#ffa08c" : cerrojo.esta === "abierto" ? "#ffcb7d" : "#b3a988"
                    font { family: "IM FELL English SC"; pixelSize: 22 }
                }
            }
        }
    }

    // ── El cordón, los cristales y el dado ─────────────────────────────────────
    Pieza { cual: "borla"; relieve: utileria.relieve; x: utileria.f.cordonX - 33; y: utileria.f.cordonY - 426 + utileria.f.jalon; width: 66; height: 440 }
    Repeater {
        model: utileria.f.cristales

        Pieza {
            required property var modelData
            required property int index
            readonly property bool puesto: utileria.f.tinte === modelData.id
            cual: "cristal-" + modelData.id
            relieve: utileria.relieve
            x: utileria.f.cristalX + index * 98 - 45
            y: utileria.f.cristalY - 50 - (puesto ? 22 : 0)
            width: 90
            height: 100
            opacity: puesto ? 0 : 1
            Behavior on opacity { NumberAnimation { duration: 220 } }
            Behavior on y { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        }
    }
    Pieza { cual: "dado"; relieve: utileria.relieve; x: utileria.f.dadoX - 62; y: utileria.f.dadoY - 62; width: 124; height: 124 }

    Pieza { cual: "lampara"; relieve: utileria.relieve; x: utileria.f.lamparaX - 75; y: utileria.f.piso + 88 - 565; width: 150; height: 565 }

    // ── La pizarra, que se acerca para escribir ──────────────────────────────
    Item {
        x: utileria.f.pizarraX - 185
        y: utileria.f.pizarraY - 323
        width: 370
        height: 590
        scale: utileria.f.pizarraS
        transformOrigin: Item.Center

        Pieza { cual: "pizarra"; relieve: utileria.relieve; anchors.fill: parent }
        ShaderEffect {
            visible: !utileria.relieve
            x: 45
            y: 128
            width: 280
            height: 386
            property var letras: utileria.letras
            property var grano: utileria.grano
            property real polvo: utileria.f.polvo
            property size medida: Qt.size(width, height)
            fragmentShader: "sombras/gis.frag.qsb"
        }
    }
}
