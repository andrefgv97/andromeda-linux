/*
    La hoja del expediente: papel crema con su pinza y una sombra. Lo que se pone adentro
    va escrito a máquina, en tinta.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: hoja

    default property alias contenido: area.data
    property alias area: area
    readonly property color tinta: "#2A2144"
    readonly property color tintaSuave: Qt.rgba(0.165, 0.13, 0.27, 0.72)
    readonly property string maquina: "Nimbus Mono PS"

    BorderImage {
        anchors.fill: parent
        anchors.margins: -44
        source: Estilo.imagen("sombra")
        border { left: 72; top: 72; right: 72; bottom: 72 }
        opacity: 0.9
    }

    // La orilla gastada no se estira: solo el centro de la hoja.
    BorderImage {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/papel.png")
        border { left: 46; top: 46; right: 46; bottom: 46 }
    }

    Item {
        id: area
        anchors.fill: parent
        anchors.leftMargin: 34
        anchors.rightMargin: 30
        anchors.topMargin: 44
        anchors.bottomMargin: 26
    }

    Image {
        source: Qt.resolvedUrl("../images/broche.png")
        width: 132
        height: 66
        x: parent.width / 2 - width / 2
        y: -22
        mipmap: true
    }
}
