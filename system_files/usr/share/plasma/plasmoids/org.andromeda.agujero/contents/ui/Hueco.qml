/*
    Un hueco fresado en la placa, con obsidiana adentro: ahí van los textos y los controles.
    La imagen sale de assets/agujero/placa.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: hueco

    default property alias contenido: dentro.data
    property int relleno: 12

    BorderImage {
        source: Qt.resolvedUrl("../images/hueco.webp")
        // La imagen va al doble: se achica entera para que la orilla mida 24 puntos.
        width: hueco.width * 2
        height: hueco.height * 2
        transformOrigin: Item.TopLeft
        scale: 0.5
        border { left: 48; top: 48; right: 48; bottom: 48 }
        horizontalTileMode: BorderImage.Repeat
        verticalTileMode: BorderImage.Repeat
    }

    Item {
        id: dentro
        anchors.fill: parent
        anchors.margins: hueco.relleno
    }
}
