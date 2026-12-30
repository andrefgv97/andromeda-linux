/*
    Pantalla de bienvenida de Andromeda: el tocadiscos del arranque ya está girando; el brazo se
    levanta, cruza y baja sobre el disco, la cámara se acerca y aparecen frases mientras Plasma arranca.

    Es el mismo modelo que se ve al encender (assets/arranque/tocadiscos.py), en capas: aquí solo se
    mueven, con la perspectiva de su cámara. En una pantalla de 1080 empieza en el mismo lugar.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import "file:///usr/lib64/qt6/qml/org/andromeda/estilo/frases.js" as Frases
import "medidas.js" as Medidas
import "perspectiva.js" as Perspectiva

Rectangle {
    id: raiz
    color: "#0B0B1E"

    property int stage

    readonly property bool es: Qt.locale().name.startsWith("es")
    // La primera mira la hora, el día y el cielo; las demás, al azar.
    readonly property var frases: Frases.elegir(new Date(), es)
    property int frase: 0

    // Cuánto mide un punto del lienzo del modelo
    readonly property real k: Medidas.CHICO * Math.min(height / 1080, width / 1100)

    // La cámara: empieza donde se quedó el arranque y se acerca mientras el brazo cruza. El cielo, de tan lejos, no crece.
    property real cerca: 1

    // El brazo: dónde va, cuánto está levantado y cuánto le falta para llegar al disco (de 0 a 1)
    property real giro: Medidas.DESCANSA
    property real alza: 0
    readonly property real camino: (giro - Medidas.DESCANSA) / (Medidas.TOCA - Medidas.DESCANSA)

    function matriz(m) {
        return Qt.matrix4x4(...Perspectiva.enCuatro(m));
    }

    // Lo que va con el brazo a la altura z y se fotografió con él en ese ángulo, a donde está ahora
    function conElBrazo(pieza, z, angulo, levantado) {
        return matriz(Perspectiva.mueve(Medidas.PIEZAS[pieza], Perspectiva.plano(Medidas.CAMARA, Medidas.PIVOTE, z, angulo, 0), Perspectiva.plano(Medidas.CAMARA, Medidas.PIVOTE, z, giro, levantado)));
    }

    onStageChanged: {
        if (stage == 2) {
            entrada.start();
            acercarse.start();
            ponerAguja.start();
        }
    }

    // Una capa del tocadiscos, en su lugar del lienzo
    component Capa: Image {
        required property string pieza
        readonly property var caja: Medidas.PIEZAS[pieza]
        x: caja[0]
        y: caja[1]
        width: caja[2]
        height: caja[3]
        source: "images/" + pieza + ".webp"
        smooth: true
        mipmap: true
    }

    Image {
        anchors.fill: parent
        source: "images/cielo.jpg"
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }

    Item {
        id: contenido
        anchors.fill: parent
        opacity: 0
        transform: Scale {
            origin.x: raiz.width / 2
            origin.y: raiz.height * Medidas.MIRA
            xScale: raiz.cerca
            yScale: raiz.cerca
        }

        Item {
            id: tocadiscos
            x: raiz.width / 2 + Medidas.ORIGEN[0] * raiz.k
            y: raiz.height / 2 + Medidas.ORIGEN[1] * raiz.k
            transformOrigin: Item.TopLeft
            scale: raiz.k

            Capa {
                pieza: "mueble"
            }

            // Lo que está acostado en el disco: la cara gira a 33⅓, en el sentido de las manecillas;
            // el surco que enciende la aguja se queda donde ella.
            Item {
                width: Medidas.LADO
                height: Medidas.LADO
                transform: Matrix4x4 {
                    matrix: raiz.matriz(Medidas.CARA)
                }

                Image {
                    anchors.fill: parent
                    anchors.margins: -Medidas.AIRE
                    source: "images/cara.webp"
                    smooth: true
                    mipmap: true

                    RotationAnimator on rotation {
                        from: 0
                        to: 360
                        duration: 1800
                        loops: Animation.Infinite
                        running: raiz.visible
                    }
                }

                Image {
                    id: surco
                    anchors.fill: parent
                    source: "images/surco.webp"
                    smooth: true
                    mipmap: true
                    opacity: 0
                }
            }

            // La luz del vinilo y el eje no giran con él.
            Capa {
                pieza: "brillo"
            }

            // La sombra y el reflejo del brazo: los de dormido se van al moverse, y los otros llegan con la aguja.
            Capa {
                pieza: "sombra"
                opacity: Math.max(0, 1 - 3 * raiz.camino)
                visible: opacity > 0
                transform: Matrix4x4 {
                    matrix: raiz.conElBrazo("sombra", 0, Medidas.DESCANSA, 0)
                }
            }

            Capa {
                pieza: "sonando"
                opacity: Math.max(0, 3 * raiz.camino - 2)
                visible: opacity > 0
                transform: Matrix4x4 {
                    matrix: raiz.conElBrazo("sonando", 0, Medidas.TOCA, 0)
                }
            }

            Capa {
                pieza: "brazo"
                transform: Matrix4x4 {
                    matrix: raiz.conElBrazo("brazo", Medidas.PIVOTE[2], Medidas.DESCANSA, raiz.alza)
                }
            }
        }

        Item {
            id: renglon
            y: raiz.height / 2 + Medidas.NOMBRE * raiz.k
        }

        Row {
            id: marca
            anchors.horizontalCenter: parent.horizontalCenter
            y: renglon.y - linux.baselineOffset
            spacing: raiz.k * 5.1

            Text {
                text: "Andromeda"
                color: "#F4F2FF"
                font.family: "Syncopate"
                font.weight: Font.Bold
                font.pixelSize: raiz.k * 42.2
                font.letterSpacing: raiz.k * 8.44
                anchors.baseline: linux.baseline
            }

            Text {
                id: linux
                text: "Linux"
                color: "#C4B5FD"
                font.family: "Tomorrow"
                font.weight: Font.Light
                font.pixelSize: raiz.k * 42.2
            }
        }

        Text {
            id: textoFrase
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: marca.bottom
            anchors.topMargin: raiz.height * 0.02
            text: raiz.frases[raiz.frase]
            color: "#E8E6FF"
            opacity: 0.85
            font.family: "Tomorrow"
            font.pixelSize: raiz.height * 0.016

            Behavior on text {
                SequentialAnimation {
                    NumberAnimation { target: textoFrase; property: "opacity"; to: 0; duration: 220 }
                    PropertyAction { target: textoFrase; property: "text" }
                    NumberAnimation { target: textoFrase; property: "opacity"; to: 0.85; duration: 320 }
                }
            }
        }
    }

    Timer {
        interval: 2100
        repeat: true
        running: raiz.stage >= 2
        onTriggered: raiz.frase = (raiz.frase + 1) % raiz.frases.length
    }

    OpacityAnimator {
        id: entrada
        target: contenido
        from: 0
        to: 1
        duration: 700
        easing.type: Easing.InOutQuad
    }

    NumberAnimation {
        id: acercarse
        target: raiz
        property: "cerca"
        to: Medidas.CERCA
        duration: 2200
        easing.type: Easing.InOutCubic
    }

    SequentialAnimation {
        id: ponerAguja

        PauseAnimation { duration: 260 }
        NumberAnimation { target: raiz; property: "alza"; to: Medidas.ALZA; duration: 260; easing.type: Easing.OutQuad }
        NumberAnimation { target: raiz; property: "giro"; to: Medidas.TOCA; duration: 720; easing.type: Easing.InOutQuad }
        NumberAnimation { target: raiz; property: "alza"; to: 0; duration: 300; easing.type: Easing.InQuad }
        NumberAnimation { target: surco; property: "opacity"; to: 1; duration: 700; easing.type: Easing.OutQuad }
    }
}
