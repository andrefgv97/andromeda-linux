/*
    El que toca las ideas. Va aparte porque con él llega toda la biblioteca de sonido de Qt, y
    solo hace falta al oír una: así el escritorio inicia antes.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtMultimedia

MediaPlayer {
    signal avanzo(real cuanto)
    signal termino()

    audioOutput: AudioOutput {}
    onPositionChanged: if (duration > 0) avanzo(position / duration)
    onPlaybackStateChanged: if (playbackState === MediaPlayer.StoppedState) termino()
}
