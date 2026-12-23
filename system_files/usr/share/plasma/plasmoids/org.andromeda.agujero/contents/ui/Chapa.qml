/*
    Una chapita de acero satinado con letras grabadas (assets/agujero/placa.py).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: chapa

    property alias texto: grabado.text
    property alias letra: grabado.font

    BorderImage {
        // La imagen va al doble y trae 4 puntos de margen para su sombra.
        x: -4
        y: -4
        width: (chapa.width + 8) * 2
        height: (chapa.height + 8) * 2
        transformOrigin: Item.TopLeft
        scale: 0.5
        source: Qt.resolvedUrl("../images/chapa.webp")
        border { left: 32; top: 36; right: 32; bottom: 36 }
    }

    Text {
        id: grabado
        anchors.centerIn: parent
        width: Math.min(implicitWidth, chapa.width - 16)
        color: "#17131F"
        style: Text.Raised
        styleColor: Qt.rgba(1, 1, 1, 0.55)
        font.family: Estilo.letra
        font.pixelSize: 15
        font.weight: Font.Bold
        elide: Text.ElideRight
    }
}
