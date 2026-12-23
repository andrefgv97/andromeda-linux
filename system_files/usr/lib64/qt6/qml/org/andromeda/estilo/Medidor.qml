/*
    Medidor de aguja, como los de una consola de grabación: carátula de crema con su
    escala y la zona roja, la aguja que se mueve con inercia y el vidrio encima.
    valor va de 0 a 100.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Column {
    id: medidor

    property real valor: 0
    property string nombre: ""
    property string lectura: ""
    property bool enPlaca: false             // sobre una placa de metal, la tinta es oscura

    spacing: 4

    Item {
        width: 92
        height: 52
        anchors.horizontalCenter: parent.horizontalCenter
        clip: true

        Image {
            anchors.fill: parent
            source: Estilo.imagen("esfera")
        }

        // Nace por debajo de la carátula, como en los medidores de verdad.
        Rectangle {
            id: aguja
            x: 45
            y: 58 - height
            width: 2
            height: 52
            radius: 1
            antialiasing: true
            color: Estilo.este.dial
            transformOrigin: Item.Bottom
            rotation: -45 + 90 * Math.max(0, Math.min(100, medidor.valor)) / 100

            // Se pasa un poco y regresa, como una aguja de verdad, y a medio segundo descansa: mientras
            // algo se mueve se redibuja el escritorio completo, y eso se paga en pila.
            Behavior on rotation {
                NumberAnimation {
                    duration: 480
                    easing.type: Easing.OutBack
                    easing.overshoot: 1.4
                }
            }
        }

        Image {
            anchors.fill: parent
            source: Estilo.imagen("vidrio")
        }
    }

    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        textFormat: Text.StyledText
        text: medidor.nombre + " <b>" + medidor.lectura + "</b>"
        color: medidor.enPlaca && Estilo.este.placa ? Estilo.este.placa.texto : Estilo.texto
        style: !Estilo.este.relieve ? Text.Normal : medidor.enPlaca && Estilo.este.placa ? Text.Raised : Text.Sunken
        styleColor: medidor.enPlaca && Estilo.este.placa ? Estilo.este.placa.relieve : Estilo.este.relieve || "transparent"
        font.family: Estilo.letra
        font.pixelSize: 12
    }

    Accessible.role: Accessible.Indicator
    Accessible.name: medidor.nombre + " " + medidor.lectura
}
