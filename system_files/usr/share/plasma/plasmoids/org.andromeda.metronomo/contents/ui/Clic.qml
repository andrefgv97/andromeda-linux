/*
    El compás que se repite. Va aparte porque con él llega toda la biblioteca de sonido de Qt, y
    solo hace falta al iniciar el metrónomo: así el escritorio inicia antes.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtMultimedia

SoundEffect {
    readonly property bool listo: status === SoundEffect.Ready

    loops: SoundEffect.Infinite
}
