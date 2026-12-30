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
    property real donde: 0                 // el punto de la canción en que empieza

    audioOutput: AudioOutput {}
    onPlaybackStateChanged: if (playbackState === MediaPlayer.StoppedState) cual = ""
    // Hasta que termina de cargar no se puede mover a ningún punto: si se intenta antes, empieza de cero.
    onMediaStatusChanged: {
        if (cual !== "" && mediaStatus === MediaPlayer.LoadedMedia) {
            position = donde;
            play();
        } else if (mediaStatus === MediaPlayer.InvalidMedia) {
            cual = "";
        }
    }

    function poner(otro, direccion) {
        if (cual === otro) {
            stop();
            return;
        }
        donde = cual === "" ? 0 : position;
        source = "";                       // así vuelve a cargar aunque sea la misma
        cual = otro;
        source = direccion;
    }
}
