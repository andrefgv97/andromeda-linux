/*
    El rotulito de una tarjeta: «Metrónomo», «Afinador»… Cada tema lo escribe a su manera.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Text {
    // Sobre una placa de metal la tinta es oscura y su filo, claro.
    property bool enPlaca: false
    readonly property var placa: enPlaca ? Estilo.este.placa : null

    color: placa ? placa.texto : Estilo.textoSuave
    style: Estilo.este.relieve ? (placa ? Text.Raised : Text.Sunken) : Text.Normal
    styleColor: placa ? placa.relieve : Estilo.este.relieve || "transparent"
    font.family: Estilo.este.etiqueta
    font.pixelSize: Estilo.este.etiquetaPuntos
    font.capitalization: Estilo.este.mayusculas ? Font.AllUppercase : Font.MixedCase
    font.letterSpacing: Estilo.este.mayusculas ? 1.6 : 0
    elide: Text.ElideRight
}
