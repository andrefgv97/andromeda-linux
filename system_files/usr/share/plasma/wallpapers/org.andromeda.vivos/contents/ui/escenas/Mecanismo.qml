/*
    El mecanismo: un reloj por dentro que da la hora de verdad. Late una vez por segundo: el volante va y viene,
    el áncora suelta un diente y el segundero da su pasito. Ver assets/fondos/mecanismo.frag, mecanismo.py y
    modelos/calibre.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    function va(a, b, x) {
        const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
        return t * t * (3 - 2 * t);
    }

    // ── La luz ── De día, la de la ventana; de noche, la lámpara del relojero.
    readonly property real h: ((hora % 24) + 24) % 24
    readonly property real claro: va(5.7, 8.2, h) * (1 - va(17.4, 19.9, h))
    readonly property vector4d luzCuarto: {
        const t = 1 - va(0.25, 0.95, claro), c = [1, 0.985 - 0.20 * t, 0.965 - 0.38 * t], n = [0.300, 0.236, 0.168], k = 1 - claro;
        return Qt.vector4d(c[0] * claro + n[0] * k, c[1] * claro + n[1] * k, c[2] * claro + n[2] * k, 1);
    }

    // ── La hora ── Segundos del día. Si el reloj de la computadora se corrige, se brinca de dos en dos: un vaivén completo.
    property real corre: 0
    readonly property real t: corre + reloj
    onHoraRealChanged: {
        const falta = horaReal * 3600 - t;
        if (Math.abs(falta) > 1)
            corre += vivo && Math.abs(falta) < 60 ? Math.round(falta / 2) * 2 : falta;
    }
    Component.onCompleted: corre = horaReal * 3600 - reloj

    // ── El latido ──
    readonly property real tic: Math.floor(t)
    readonly property real u: t - tic
    readonly property real cae: tic - 1 + (u < 0.03 ? 0 : 1 - Math.exp(-(u - 0.03) * 26) * Math.cos((u - 0.03) * 44))

    component Foto: Image {
        smooth: true
        mipmap: true
        visible: false
    }
    Foto { id: laBase; source: Qt.resolvedUrl("../../images/mecanismo/base.webp") }
    Foto { id: lasDeAbajo; source: Qt.resolvedUrl("../../images/mecanismo/abajo.webp") }
    Foto { id: laDeEnMedio; source: Qt.resolvedUrl("../../images/mecanismo/medio.webp") }
    Foto { id: elVolante; source: Qt.resolvedUrl("../../images/mecanismo/arriba.webp") }
    Foto { id: lasAlturas; mipmap: false; source: Qt.resolvedUrl("../../images/mecanismo/alto.webp") }

    Revelado {
        anchors.fill: parent
        puntos: escena.puntos
        exposicion: 1.06 + 0.25 * (1 - escena.claro)
        resplandor: 0.10
        viveza: 1.02
        gama: 1.90
        conserva: 0.40

        ShaderEffect {
            readonly property real vuelta: 2 * Math.PI
            property real ancora: (escena.tic % 2 === 0 ? 1 : -1) * (2 * escena.va(0, 0.075, escena.u) - 1)
            property vector2d lienzo: Qt.vector2d(width, height)
            property vector4d cuarto: escena.luzCuarto
            property vector4d giran: Qt.vector4d(escena.cae * vuelta / 450 % vuelta, escena.cae * vuelta / 30 % vuelta, -escena.cae * vuelta / 60 % vuelta,
                                                 2.45 * Math.sin(Math.PI * escena.t))
            property vector4d manecillas: Qt.vector4d(escena.t / 43200 % 1, escena.t / 3600 % 1, escena.cae / 60 % 1, Math.abs(Math.cos(Math.PI * escena.t)))
            property var base: laBase
            property var abajo: lasDeAbajo
            property var medio: laDeEnMedio
            property var arriba: elVolante
            property var alto: lasAlturas
            anchors.fill: parent
            blending: false
            fragmentShader: Qt.resolvedUrl("../../sombras/mecanismo.frag.qsb")
        }
    }
}
