/*
    Uno de los jueguitos de canales.js, dibujándose: en chico y solo, para la pared, o en grande y con
    quien lo juega.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import "canales.js" as Canales

Canvas {
    id: lienzo

    property string cual: ""
    property int solo: 1                         // 0 lo juega alguien; 1 y 2, se juega solo (2 con su nombre)
    property var suena: ({ nota: () => {}, golpe: () => {}, voz: () => {} })
    property var aprieta: ({})                   // lo que se aprieta: ver canales.js
    property var juego: null
    property bool listo: false

    renderStrategy: Canvas.Cooperative
    antialiasing: true

    function empezar() {
        if (juego && juego.cierra) {
            juego.cierra();
        }
        juego = cual ? Canales.CANALES[cual].crea(suena) : null;
        for (let i = 0; juego && solo && i < 40; ++i) {
            juego.paso(0.05, {}, solo);
        }
        requestPaint();
    }

    function avanzar(dt) {
        if (juego && available) {
            juego.paso(Math.min(0.05, dt), aprieta, solo);
            requestPaint();
        }
    }

    onCualChanged: empezar()
    onAvailableChanged: requestPaint()
    onImageLoaded: requestPaint()
    Component.onCompleted: loadImage(Qt.resolvedUrl("imagenes/trineo.webp"))
    Component.onDestruction: {
        if (juego && juego.cierra) {
            juego.cierra();
        }
    }
    onPaint: {
        if (!juego) {
            return;
        }
        const x = getContext("2d");
        x.setTransform(width / 320, 0, 0, height / 240, 0, 0);
        juego.pinta(x, solo);
        listo = true;
    }
}
