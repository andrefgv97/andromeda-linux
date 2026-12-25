/*
    Qué tan fuerte suena la computadora ahora mismo: el pico de la salida que estás usando, de 0 a 1. No graba
    ni guarda nada. Solo escucha mientras algún programa suena, para dejar dormir a la tarjeta de sonido.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.private.volume

Item {
    id: oreja
    property int cuantos: 0             // programas sonando
    readonly property bool suena: cuantos > 0 && medidor.available
    readonly property real nivel: medidor.available ? medidor.volume : 0

    Instantiator {
        model: SinkInputModel {}
        delegate: QtObject {
            required property var model
            readonly property bool toca: !model.Corked && !model.Muted && !model.VirtualStream
            property bool contado: false
            function cuenta(si) {
                if (si !== contado) {
                    contado = si;
                    oreja.cuantos += si ? 1 : -1;
                }
            }
            onTocaChanged: cuenta(toca)
            Component.onCompleted: cuenta(toca)
            Component.onDestruction: cuenta(false)
        }
    }

    VolumeMonitor {
        id: medidor
        target: oreja.cuantos > 0 ? PreferredDevice.sink : null
    }
}
