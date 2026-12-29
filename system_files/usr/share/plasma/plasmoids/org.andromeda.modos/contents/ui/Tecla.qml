/*
    Una tecla de baquelita marfil en su marco cromado. Se hunde al tocarla.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: tecla

    property string texto: ""
    property int ancho: 172
    readonly property bool hundida: toque.pressed || teclado
    property bool teclado: false

    signal pulsada()

    width: ancho
    height: 40
    activeFocusOnTab: true

    // El dibujo viene al doble: se estira a lo ancho por el centro y luego se reduce, para que las esquinas no se deformen.
    BorderImage {
        width: 2 * tecla.width
        height: 2 * tecla.height
        scale: 0.5
        transformOrigin: Item.TopLeft
        source: Qt.resolvedUrl(tecla.hundida ? "../images/boton-hundido.png" : "../images/boton.png")
        border { left: 44; right: 44 }
    }

    Keys.onPressed: (k) => {
        if ((k.key === Qt.Key_Space || k.key === Qt.Key_Return || k.key === Qt.Key_Enter) && !k.isAutoRepeat) {
            teclado = true;
            k.accepted = true;
        }
    }
    Keys.onReleased: (k) => {
        if (teclado && !k.isAutoRepeat) {
            teclado = false;
            k.accepted = true;
            pulsada();
        }
    }

    Escrito {
        anchors.fill: parent
        anchors.margins: 11
        anchors.topMargin: tecla.hundida ? 13 : 11
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        text: tecla.texto
        color: "#2A2035"
        font.pixelSize: 12
        font.weight: Font.Bold
        fontSizeMode: Text.HorizontalFit
        minimumPixelSize: 9
    }

    Rectangle {
        anchors.fill: parent
        anchors.margins: 1
        radius: 10
        color: "transparent"
        border.width: tecla.activeFocus ? 2 : 0
        border.color: Estilo.cian
    }

    MouseArea {
        id: toque
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: tecla.pulsada()
    }

    Accessible.role: Accessible.Button
    Accessible.name: texto
    Accessible.onPressAction: pulsada()
}
