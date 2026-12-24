/*
    Una placa grabada, atornillada al tablero.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Pieza {
    id: placa

    required property string texto

    width: letras.implicitWidth + 52
    height: 26
    cual: "placa"
    escala: 0.62
    corte: Qt.vector4d(15, 5, 15, 5)
    sombra: 0.4

    Text {
        id: letras
        anchors.centerIn: parent
        text: placa.texto
        color: placa.luz.tinta(Qt.rgba(0.93, 0.93, 0.90, 1))
        font { family: "B612"; pixelSize: 13; bold: true; letterSpacing: 0.6 }
    }
}
