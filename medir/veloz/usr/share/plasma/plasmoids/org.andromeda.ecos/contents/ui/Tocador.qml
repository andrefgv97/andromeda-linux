/*
    El de antes y el de ahora, en el mismo punto de la canción. Va aparte porque con él llega toda
    la biblioteca de sonido de Qt, y solo hace falta al oír uno: así la ventana abre antes.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtMultimedia

MediaPlayer {
    property string cual: ""               // «antes» o «ahora»

    audioOutput: AudioOutput {}
    onPlaybackStateChanged: if (playbackState === MediaPlayer.StoppedState) cual = ""

    function poner(otro, direccion) {
        const donde = cual === "" ? 0 : position;
        if (cual === otro) {
            stop();
            return;
        }
        cual = "";
        source = direccion;
        play();
        cual = otro;
        if (donde > 0) {
            position = donde;
        }
    }
}
