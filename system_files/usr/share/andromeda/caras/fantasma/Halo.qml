/*
    El resplandor de algo que da luz: se suma a lo que tiene detrás.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

ShaderEffect {
    property color de: "white"
    property real fuerza: 1
    property real centro: 0.06
    property real rayos: 0
    readonly property vector4d tono: Qt.vector4d(de.r, de.g, de.b, 1)

    visible: fuerza > 0.004 && opacity > 0
    fragmentShader: "sombras/halo.frag.qsb"
}
