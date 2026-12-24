/*
    Un número o un título grande, con la letra de títulos del tema.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Text {
    // El tamaño en puntos de pantalla. Las letras no miden igual: las chicas de cuerpo van más grandes.
    property real puntos: 16

    color: Estilo.numero
    style: Estilo.grabado(color)
    styleColor: Estilo.este.relieve || "transparent"
    font.family: /\p{L}/u.test(text) ? Estilo.letraTitulos : Estilo.letraNumeros
    font.pixelSize: Math.round(puntos * (Estilo.este.talla || 1))
    font.weight: Estilo.este.pesoTitulos || Font.Normal
}
