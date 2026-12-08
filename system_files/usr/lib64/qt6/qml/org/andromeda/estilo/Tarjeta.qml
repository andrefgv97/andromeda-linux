/*
    La tarjeta de cristal violeta de los widgets de Andromeda: un anillo translúcido
    (bisel), la tarjeta con grano y un filo de luz arriba, y su sombra. Lo que se pone
    adentro ocupa el área útil, ya sin bisel ni relleno.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: tarjeta

    default property alias contenido: area.data
    property int relleno: 16

    BorderImage {
        // La sombra cae por fuera de la tarjeta, sobre todo hacia abajo.
        anchors.fill: parent
        anchors.margins: -48
        source: Estilo.imagen("sombra")
        border { left: 72; top: 72; right: 72; bottom: 72 }
        horizontalTileMode: BorderImage.Stretch
        verticalTileMode: BorderImage.Stretch
    }

    BorderImage {
        anchors.fill: parent
        source: Estilo.imagen("tarjeta")
        border { left: 40; top: 40; right: 40; bottom: 40 }
        // El grano se repite en vez de estirarse.
        horizontalTileMode: BorderImage.Repeat
        verticalTileMode: BorderImage.Repeat
    }

    Item {
        id: area
        anchors.fill: parent
        anchors.margins: 6 + tarjeta.relleno
    }
}
