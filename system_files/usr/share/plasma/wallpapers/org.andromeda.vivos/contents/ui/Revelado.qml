/*
    El cuarto de revelado: lo que va adentro se dibuja en luz de verdad (puede pasar de blanco) y sale como
    foto, con su resplandor y su grano. Ver assets/fondos/revelado.frag.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: cuarto

    property size puntos: Qt.size(width, height)
    property real exposicion: 1
    property real resplandor: 1
    property real viveza: 1
    property real gama: 1
    property real conserva: 0

    layer.enabled: true
    layer.format: ShaderEffectSource.RGBA16F
    layer.mipmap: true
    layer.smooth: true
    layer.textureSize: puntos
    layer.effect: ShaderEffect {
        property real exposicion: cuarto.exposicion
        property real resplandor: cuarto.resplandor
        property real viveza: cuarto.viveza
        property real gama: cuarto.gama
        property real conserva: cuarto.conserva
        fragmentShader: Qt.resolvedUrl("../sombras/revelado.frag.qsb")
    }
}
