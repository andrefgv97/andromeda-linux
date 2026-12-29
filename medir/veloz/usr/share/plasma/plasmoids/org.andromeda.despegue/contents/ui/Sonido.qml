/*
    El sonido del despegue. Va aparte porque con él llega toda la biblioteca de sonido de Qt: se
    trae en cuanto la ventana ya se ve, y no antes.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtMultimedia

MediaPlayer {
    source: Qt.resolvedUrl("../sounds/despegue.oga")
    audioOutput: AudioOutput { volume: 0.8 }

    function desdeElPrincipio() {
        stop();
        play();
    }
}
