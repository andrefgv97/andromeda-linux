/*
    La intro de Despegue: suena el despegue, Sudo sube desde abajo con la mochila
    cohete encendida y se queda flotando frente a la galaxia; cuando el sonido abre
    su acorde aparece el rótulo «ANDROMEDA Linux», titilan unas estrellas y sale el
    botón para empezar. Va al ritmo del sonido (assets/despegue/sonido.py): el soplo
    sube hasta los 2.2 s, el acorde entra a los 1.75 s y las campanas suenan entre
    1.9 y 4.2 s.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: intro

    // Arranca cuando se vuelve true (ya se sabe si toca la intro o las novedades).
    property bool activa: false
    property bool quieto: false
    signal empezar()
    signal sonar()

    readonly property real yFinal: height * 0.54 - sudo.height / 2 - 18
    property bool empezo: false

    onActivaChanged: if (activa && !empezo) arrancar()
    Component.onCompleted: if (activa && !empezo) arrancar()

    function arrancar() {
        empezo = true;
        if (quieto) {
            sudo.y = yFinal;
            rotulo.opacity = 1;
            rotulo.scale = 1;
            bienvenida.opacity = 1;
            accion.opacity = 1;
            accion.scale = 1;
            intro.sonar();
            return;
        }
        secuencia.start();
    }

    Sudo {
        id: sudo
        width: 260
        height: 320
        x: (intro.width - width) / 2
        y: intro.height + 40
        pose: "piloto"
        impulso: secuencia.running && sudo.y > intro.yFinal + 30
        quieto: intro.quieto
    }

    // Estrellas que titilan alrededor del rótulo cuando suenan las campanas.
    Repeater {
        model: [
            { x: -0.36, y: -0.9, t: 1950, s: 0.8 },
            { x: 0.41, y: -0.75, t: 2250, s: 1.1 },
            { x: -0.08, y: -1.35, t: 2600, s: 0.6 },
            { x: 0.24, y: 1.15, t: 2900, s: 0.75 },
            { x: -0.45, y: 0.95, t: 3250, s: 1.0 },
            { x: 0.49, y: 0.35, t: 3600, s: 0.65 },
            { x: 0.06, y: -1.1, t: 3950, s: 0.9 }
        ]

        Image {
            required property var modelData
            width: 38 * modelData.s
            height: width
            x: rotulo.x + rotulo.width * (0.5 + modelData.x) - width / 2
            y: rotulo.y + rotulo.height * (0.5 + modelData.y * 0.5) - height / 2
            source: Qt.resolvedUrl("../images/destello.png")
            scale: 0
            visible: !intro.quieto

            SequentialAnimation on scale {
                running: secuencia.running
                PauseAnimation { duration: modelData.t }
                NumberAnimation { to: 1.2; duration: 220; easing.type: Easing.OutQuad }
                NumberAnimation { to: 0; duration: 650; easing.type: Easing.InQuad }
            }
        }
    }

    Image {
        id: rotulo
        anchors.horizontalCenter: parent.horizontalCenter
        y: intro.height * 0.07
        source: Qt.resolvedUrl("../images/rotulo.png")
        opacity: 0
        scale: 1.12

        Accessible.role: Accessible.Heading
        Accessible.name: "Andromeda Linux"
    }

    Text {
        id: bienvenida
        anchors.horizontalCenter: parent.horizontalCenter
        y: rotulo.y + rotulo.height - 18
        text: Estilo.t("Te damos la bienvenida a bordo.", "Welcome aboard.")
        color: Estilo.texto
        font.family: Estilo.letra
        font.pixelSize: 20
        font.weight: Font.Light
        style: Text.Raised
        styleColor: Qt.rgba(0, 0, 0, 0.35)
        opacity: 0
    }

    Column {
        id: accion
        anchors.horizontalCenter: parent.horizontalCenter
        y: intro.height - height - 44
        spacing: 10
        opacity: 0
        scale: 0.85

        Boton {
            anchors.horizontalCenter: parent.horizontalCenter
            texto: Estilo.t("Empezar el recorrido", "Start the tour")
            destacado: true
            implicitWidth: 230
            implicitHeight: 46
            enabled: accion.opacity > 0.5
            onClicked: intro.empezar()
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Estilo.t("o pulsa Intro", "or press Enter")
            color: Estilo.textoTenue
            font.family: Estilo.letra
            font.pixelSize: 12
        }
    }

    SequentialAnimation {
        id: secuencia

        ScriptAction { script: intro.sonar() }
        ParallelAnimation {
            // Sube con el soplo del sonido y frena al llegar.
            NumberAnimation {
                target: sudo
                property: "y"
                from: intro.height + 40
                to: intro.yFinal
                duration: 2500
                easing.type: Easing.OutQuad
            }
            SequentialAnimation {
                PauseAnimation { duration: 1700 }
                ParallelAnimation {
                    NumberAnimation { target: rotulo; property: "opacity"; to: 1; duration: 900; easing.type: Easing.OutCubic }
                    NumberAnimation { target: rotulo; property: "scale"; to: 1; duration: 1100; easing.type: Easing.OutCubic }
                }
            }
            SequentialAnimation {
                PauseAnimation { duration: 2200 }
                NumberAnimation { target: bienvenida; property: "opacity"; to: 1; duration: 700 }
            }
            SequentialAnimation {
                PauseAnimation { duration: 2800 }
                ParallelAnimation {
                    NumberAnimation { target: accion; property: "opacity"; to: 1; duration: 400 }
                    NumberAnimation { target: accion; property: "scale"; to: 1; duration: 520; easing.type: Easing.OutBack }
                }
            }
            // Mantiene viva la secuencia mientras titilan las estrellas.
            PauseAnimation { duration: 4700 }
        }
    }
}
