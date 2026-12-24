/*
    Averigua si el escritorio se dibuja sin aceleración gráfica (el procesador lo
    dibuja todo, como en las máquinas virtuales de Apple Virtualization). Entonces el
    fondo se queda quieto: moverlo haría lento todo el escritorio.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.plasma5support as P5Support

Item {
    id: aceleracion

    // Mientras no se sabe, el fondo se mueve: la respuesta llega en menos de un segundo.
    property bool sinAceleracion: false
    property bool contesto: false

    readonly property string orden: "/usr/libexec/andromeda-aceleracion-grafica"
    property int intentos: 0

    function revisar() {
        intentos += 1;
        ejecutar.connectSource(orden);
    }

    P5Support.DataSource {
        id: ejecutar
        engine: "executable"
        connectedSources: []
        onNewData: (fuente, datos) => {
            const respuesta = String(datos["stdout"] || "").trim();
            ejecutar.disconnectSource(fuente);
            if (respuesta === "no") {
                aceleracion.sinAceleracion = true;
                aceleracion.contesto = true;
            } else if (respuesta === "si") {
                aceleracion.sinAceleracion = false;
                aceleracion.contesto = true;
            } else if (aceleracion.intentos < 4) {
                // KWin todavía no responde: se vuelve a preguntar en un rato.
                otraVez.start();
            } else {
                aceleracion.contesto = true;
            }
        }
    }

    Timer {
        id: otraVez
        interval: 15000
        onTriggered: aceleracion.revisar()
    }

    Component.onCompleted: revisar()
}
