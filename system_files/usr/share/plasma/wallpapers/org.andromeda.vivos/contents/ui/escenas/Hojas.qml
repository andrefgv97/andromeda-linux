/*
    Sombra de hojas: la luz de una ventana redonda sobre una tela de lino, con la sombra de un olivo que mueve
    el viento. La mancha de luz sigue la hora del día y de noche es de Luna; de vez en cuando, Sudo saluda
    desde la ventana. Ver assets/fondos/hojas.frag.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    // ── La hora ── El Sol va de las 6 a las 19; lo demás es de la Luna.
    readonly property real h: ((hora % 24) + 24) % 24
    readonly property bool esDeDia: h >= 6 && h < 19
    readonly property real camino: esDeDia ? (h - 6) / 13 : ((h + 5) % 24) / 11
    readonly property real alto: Math.sin(Math.PI * camino)
    readonly property real fuerza: Math.min(1, camino * 14, (1 - camino) * 14)
    readonly property real bajo: 1 - Math.min(1, Math.max(0, (alto - 0.12) / 0.62))        // qué tan al ras viene
    readonly property bool tarde: camino > 0.5

    function mezcla(a, b, t) {
        return a.map((v, i) => v + (b[i] - v) * t);
    }
    function luz(c, k) {
        return Qt.vector4d(c[0] * k, c[1] * k, c[2] * k, 1);
    }
    readonly property vector4d sol: esDeDia ? luz(mezcla([1.0, 0.915, 0.770], tarde ? [1.0, 0.610, 0.300] : [1.0, 0.690, 0.480], bajo), (2.75 - 0.85 * bajo) * fuerza)
                                            : luz([0.400, 0.560, 1.0], 0.52 * fuerza)
    readonly property vector4d cielo: {
        const dia = [0.535, 0.540, 0.565], ocaso = [0.300, 0.262, 0.290], noche = [0.064, 0.080, 0.132];
        if (esDeDia)
            return luz(mezcla(mezcla(dia, ocaso, bajo), noche, 1 - fuerza), 1);
        return luz(noche, 1);
    }
    readonly property vector3d haciaElSol: Qt.vector3d(-(0.5 - camino) * 1.5, -0.62, 0.42 + 0.62 * alto).normalized()

    // ── El viento ── Va y viene en ráfagas.
    readonly property real viento: {
        const a = 0.5 + 0.5 * Math.sin(reloj * 0.23 + 1.7 * Math.sin(reloj * 0.11)), b = 0.5 + 0.5 * Math.sin(reloj * 0.37 + 2.0);
        return a * a * (0.55 + 0.45 * b);
    }

    // ── Sudo ── Se asoma dieciocho segundos de cada dos minutos: sube despacio, saluda cuatro veces y se va.
    readonly property real visita: (reloj + 96) % 118
    readonly property int vez: Math.floor((reloj + 96) / 118)
    readonly property real sube: Math.max(0, Math.min(1, visita / 2.4) * Math.min(1, (17.9 - visita) / 2.4))

    readonly property vector4d dondeEtiqueta: Qt.vector4d(proporcion / 2 - 0.225, 0.5 - 0.150, 0.250, 0.250 * 190 / 460)

    Image {
        id: laEtiqueta
        visible: false
        mipmap: true
        source: Qt.resolvedUrl("../../images/hojas/etiqueta.webp")
    }
    Image {
        id: lasRamas
        visible: false
        mipmap: true
        source: Qt.resolvedUrl("../../images/hojas/ramas.webp")
    }
    Image {
        id: suSombra
        visible: false
        mipmap: true
        source: Qt.resolvedUrl("../../images/hojas/sudo.webp")
    }

    // La tela no cambia: se teje una sola vez
    ShaderEffect {
        id: telar
        property real proporcion: escena.proporcion
        property vector4d dondeEtiqueta: escena.dondeEtiqueta
        property var etiqueta: laEtiqueta
        width: escena.puntos.width
        height: escena.puntos.height
        blending: false
        fragmentShader: Qt.resolvedUrl("../../sombras/hojas_tela.frag.qsb")
    }
    ShaderEffectSource {
        id: laTela
        readonly property bool lista: laEtiqueta.status === Image.Ready
        sourceItem: telar
        hideSource: true
        visible: false
        live: false
        smooth: true
        format: ShaderEffectSource.RGBA16F
        textureSize: escena.puntos
        onListaChanged: scheduleUpdate()
        onTextureSizeChanged: scheduleUpdate()
    }

    Revelado {
        anchors.fill: parent
        puntos: escena.puntos
        exposicion: 1.62
        resplandor: 0.10
        viveza: 1.05
        gama: 1.85
        conserva: 0.35

        ShaderEffect {
            property real proporcion: escena.proporcion
            property real reloj: escena.reloj
            property real viento: escena.viento
            property real asoma: escena.sube * escena.sube * (3 - 2 * escena.sube)
            property real cuadro: escena.visita < 2.4 || escena.visita > 15.5 ? 0 : ((escena.visita - 2.4) / 3.28 * 24) % 24
            property real seViene: escena.vez % 2 ? -0.34 : 0.30
            property vector2d centro: Qt.vector2d((0.5 - escena.camino) * 0.62 * escena.proporcion / 1.6, -0.02)
            property vector2d forma: Qt.vector2d(1.04 + 0.30 * escena.bajo, (escena.camino - 0.5) * 0.85)
            property vector4d dondeEtiqueta: escena.dondeEtiqueta
            property vector4d rumbo: Qt.vector4d(escena.haciaElSol.x, escena.haciaElSol.y, escena.haciaElSol.z, 0)
            property vector4d sol: escena.sol
            property vector4d cielo: escena.cielo
            property var tela: laTela
            property var ramas: lasRamas
            property var sudo: suSombra
            property var etiqueta: laEtiqueta
            anchors.fill: parent
            blending: false
            fragmentShader: Qt.resolvedUrl("../../sombras/hojas.frag.qsb")
        }
    }
}
