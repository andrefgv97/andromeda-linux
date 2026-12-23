/*
    El nombre de la cabina en cinta de rotuladora: plástico de color con las letras
    realzadas, pegado un poco chueco. (No se puede llamar «Etiqueta»: así se llama el rotulito de
    las tarjetas, en org.andromeda.estilo, y entre dos iguales Qt escoge el importado.)

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: etiqueta

    property string texto: ""
    property color tono: Estilo.violeta
    property real ancho: 220
    property int letra: 15

    implicitWidth: Math.min(ancho, rotulo.implicitWidth + 26)
    implicitHeight: letra + 13

    Rectangle {
        x: 1.5
        y: 2.5
        width: parent.width
        height: parent.height
        radius: 1.5
        color: Qt.rgba(0, 0, 0, 0.45)
    }

    Rectangle {
        anchors.fill: parent
        radius: 1.5
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.darker(etiqueta.tono, 1.35) }
            GradientStop { position: 0.14; color: Qt.darker(etiqueta.tono, 1.75) }
            GradientStop { position: 0.86; color: Qt.darker(etiqueta.tono, 2.05) }
            GradientStop { position: 1; color: Qt.darker(etiqueta.tono, 2.6) }
        }
        border.width: 0.5
        border.color: Qt.rgba(1, 1, 1, 0.22)
    }

    Text {
        id: rotulo
        anchors.centerIn: parent
        width: Math.min(implicitWidth, etiqueta.ancho - 24)
        text: etiqueta.texto.toUpperCase()
        textFormat: Text.PlainText
        elide: Text.ElideRight
        color: "#FBFAFF"
        style: Text.Raised
        styleColor: Qt.rgba(0, 0, 0, 0.6)
        font.family: "Nimbus Mono PS"
        font.pixelSize: etiqueta.letra
        font.weight: Font.Bold
        font.letterSpacing: 2.5
    }
}
