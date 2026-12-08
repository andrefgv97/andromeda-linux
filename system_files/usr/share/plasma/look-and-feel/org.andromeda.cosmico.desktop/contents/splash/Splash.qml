/*
    Pantalla de bienvenida de Andromeda: un disco con la galaxia gira,
    el brazo del tocadiscos baja y aparecen frases mientras Plasma arranca.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Rectangle {
    id: raiz
    color: "#0B0B1E"

    property int stage

    readonly property bool es: Qt.locale().name.startsWith("es")
    readonly property var frases: es
        ? ["Alineando constelaciones…", "Afinando el sistema a 440 Hz…", "Encendiendo el estudio…"]
        : ["Aligning constellations…", "Tuning the system to 440 Hz…", "Warming up the studio…"]
    property int frase: 0

    // Medidas del tocadiscos: el pivote del brazo está en (248, 60) de brazo.svg
    // (300 × 440) y la aguja cae cerca del borde exterior del disco.
    readonly property real lado: Math.min(width, height) * 0.36
    readonly property real radio: lado / 2
    readonly property real escalaBrazo: radio * 0.00428
    readonly property real centroX: width / 2
    readonly property real centroY: height * 0.44

    onStageChanged: {
        if (stage == 2) {
            entrada.start();
            bajarBrazo.start();
        }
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

        Image {
            x: raiz.centroX - width / 2
            y: raiz.centroY - height / 2
            width: raiz.lado
            height: raiz.lado
            source: "images/vinilo.png"
            smooth: true
            mipmap: true
        }

        Image {
            id: galaxia
            x: raiz.centroX - width / 2
            y: raiz.centroY - height / 2
            width: raiz.lado * 0.98
            height: width
            source: "images/disco.png"
            smooth: true
            mipmap: true

            RotationAnimator on rotation {
                from: 0
                to: -360
                duration: 7000
                loops: Animation.Infinite
                running: raiz.visible
            }
        }

        Image {
            id: brazo
            width: 300 * raiz.escalaBrazo
            height: 440 * raiz.escalaBrazo
            x: raiz.centroX + raiz.radio * 1.12 - 248 * raiz.escalaBrazo
            y: raiz.centroY - raiz.radio * 0.92 - 60 * raiz.escalaBrazo
            source: "images/brazo.svg"
            sourceSize.width: width
            sourceSize.height: height
            smooth: true

            transform: Rotation {
                id: giroBrazo
                origin.x: 248 * raiz.escalaBrazo
                origin.y: 60 * raiz.escalaBrazo
                angle: -26
            }
        }

        Row {
            id: marca
            anchors.horizontalCenter: parent.horizontalCenter
            y: raiz.centroY + raiz.radio + raiz.height * 0.05
            spacing: raiz.height * 0.012

            Text {
                text: "Andromeda"
                color: "#F4F2FF"
                font.family: "Syncopate"
                font.weight: Font.Bold
                font.pixelSize: raiz.height * 0.037
                font.letterSpacing: raiz.height * 0.037 * 0.2
                anchors.baseline: linux.baseline
            }

            Text {
                id: linux
                text: "Linux"
                color: "#C4B5FD"
                font.family: "Tomorrow"
                font.weight: Font.Light
                font.pixelSize: raiz.height * 0.037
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
        interval: 1800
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
        id: bajarBrazo
        target: giroBrazo
        property: "angle"
        from: -26
        to: 0
        duration: 1400
        easing.type: Easing.OutCubic
    }
}
