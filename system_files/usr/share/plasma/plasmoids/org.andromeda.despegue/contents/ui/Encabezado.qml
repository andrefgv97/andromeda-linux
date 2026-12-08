/*
    El título de cada estación (en Syncopate, la letra de los títulos del tema) y una
    línea que la explica.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Column {
    id: encabezado

    property string titulo: ""
    property string detalle: ""

    spacing: 8

    Text {
        width: parent.width
        text: encabezado.titulo
        color: Estilo.texto
        font.family: Estilo.letraTitulos
        font.pixelSize: 22
        font.weight: Font.Bold
        font.letterSpacing: 1
        elide: Text.ElideRight
        Accessible.role: Accessible.Heading
    }

    Text {
        width: parent.width
        visible: text !== ""
        text: encabezado.detalle
        color: Estilo.textoSuave
        font.family: Estilo.letra
        font.pixelSize: 14
        wrapMode: Text.WordWrap
        lineHeight: 1.1
    }
}
