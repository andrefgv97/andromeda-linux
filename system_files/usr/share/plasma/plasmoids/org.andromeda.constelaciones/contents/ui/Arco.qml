/*
    Letras grabadas en un aro, una por una, derechas para quien las lee: arriba van sobre la curva
    y abajo por dentro de ella.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: arco

    property string texto: ""
    property real radio: 200
    property bool abajo: false
    property int talla: 24
    property real aire: 1.5                      // entre letra y letra
    readonly property var lugares: {
        medidas.font;                            // si cambia la letra, se mide otra vez
        const salida = [];
        let x = 0;
        for (const letra of texto) {
            const ancho = medidas.advanceWidth(letra);
            salida.push({ letra: letra, x: x + ancho / 2 });
            x += ancho + aire;
        }
        return salida.map((l) => ({ letra: l.letra, a: (l.x - (x - aire) / 2) / radio }));
    }

    FontMetrics { id: medidas; font.family: "IM FELL English SC"; font.pixelSize: arco.talla }

    Repeater {
        model: arco.lugares

        Text {
            required property var modelData
            readonly property real a: arco.abajo ? Math.PI / 2 - modelData.a : modelData.a - Math.PI / 2
            x: arco.radio * Math.cos(a) - width / 2
            y: arco.radio * Math.sin(a) - height / 2
            rotation: (arco.abajo ? -modelData.a : modelData.a) * 180 / Math.PI
            text: modelData.letra
            color: "#2B1804"
            style: Text.Raised
            styleColor: "#96FFEDC2"
            font.family: "IM FELL English SC"
            font.pixelSize: arco.talla
        }
    }

    Accessible.role: Accessible.StaticText
    Accessible.name: texto
}
