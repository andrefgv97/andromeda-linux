/*
    La lluvia de código y notas. Ver assets/fondos/lluvia.frag.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    readonly property var tintas: ({
        "verde": { "cabeza": "#ECFFE6", "claro": "#46F06A", "hondo": "#0B5A24", "nota": "#C8F552", "noche": "#041306" },
        "cosmica": { "cabeza": "#F0FBFF", "claro": "#22D3EE", "hondo": "#123A78", "nota": "#C084FC", "noche": "#0A0820" }
    })
    readonly property var tinta: tintas[variante] || tintas["verde"]

    // Cada tres minutos la lluvia trae a Sudo, cada vez a otro lugar. Se queda seis respiros de 4.8 s: llega,
    // saluda, curiosea, atrapa una nota, descansa y se despide (sus cuadros, en assets/fondos/visita).
    readonly property real ronda: (reloj + 118) % 180
    readonly property int visita: Math.floor((reloj + 118) / 180)
    readonly property bool aqui: ronda < 30
    readonly property real respiro: 4.8
    readonly property real lugar: [0.5, 0.36, 0.64, 0.44, 0.58][visita % 5]
    // Lo que lleva atrapando la nota; es negativo si todavía no toca.
    readonly property real atrapa: ronda - 3 * respiro

    function entre(x, a, b) {
        const k = Math.max(0, Math.min(1, (x - a) / (b - a)));
        return k * k * (3 - 2 * k);
    }

    // Qué cuadro va, cuál sigue y cuánto hay del segundo. Saludar y atrapar arrancan con el respiro y,
    // al acabar, sigue el reposo por donde va.
    function cuadroDe(t) {
        const vuelta = Math.floor(t / respiro), s = t - vuelta * respiro, quieto = s / respiro * 48;
        const dura = vuelta === 1 || vuelta === 5 ? 3 : vuelta === 3 ? 3.6 : 0;
        if (s >= dura)
            return [Math.floor(quieto), (Math.floor(quieto) + 1) % 48, quieto % 1];
        const f = s / dura * 48, n = Math.floor(f), desde = vuelta === 3 ? 96 : 48;
        return [desde + n, n < 47 ? desde + n + 1 : Math.round(dura / respiro * 48), f % 1];
    }

    // La nota: cae del cielo a sus aletas (1.5 s), brinca con él y sale volando (2.75 s).
    readonly property var manos: [[0.039, 0.049], [0.040, 0.125], [0.057, 0.085], [0.029, 0.047], [0.028, 0.070], [0.059, 0.079], [0.035, 0.013], [0.014, -0.084]]
    readonly property vector4d suelta: {
        const t = atrapa;
        if (!aqui || t < 0.2 || t > 3.6)
            return Qt.vector4d(0, 0, 0.05, 0);
        const m = Math.max(0, Math.min(6.999, (t - 1.35) / 0.225)), i = Math.floor(m), a = manos[i], b = manos[i + 1];
        const x = a[0] + (b[0] - a[0]) * (m - i), y = a[1] + (b[1] - a[1]) * (m - i);
        const cae = Math.max(0, 1.5 - t) / 1.3, vuela = Math.max(0, t - 2.75) / 0.85;
        return Qt.vector4d(lugar * proporcion + 0.81 * x, 0.494 + 0.81 * y - 0.66 * cae - 0.62 * vuela * (1.7 - 0.7 * vuela), 0.056, Math.min(1, (t - 0.2) * 5) * (1 - entre(vuela, 0.72, 1)));
    }
    // Al estallar, una onda llena de notas la lluvia, y poco a poco se le pasa.
    readonly property vector4d fiesta: {
        const t = atrapa - 3.35;
        return t > 0 && t < 9 && ronda < 40 ? Qt.vector4d(lugar * proporcion + 0.03, -0.02, 0.05 + 0.62 * t, 1 - entre(t, 3, 9)) : Qt.vector4d(0, 0, 0, 0);
    }

    Image {
        id: laHoja
        source: Qt.resolvedUrl("../../images/lluvia/signos.webp")
        mipmap: true
        smooth: true
        visible: false
    }
    Image {
        id: losCuadros
        source: Qt.resolvedUrl("../../images/lluvia/sudo.webp")
        smooth: true
        visible: false
    }

    ShaderEffect {
        anchors.fill: parent
        property real reloj: escena.reloj
        property real proporcion: escena.proporcion
        property real asoma: escena.aqui ? escena.entre(escena.ronda, 0, 4.5) * (1 - escena.entre(escena.ronda, 27, 30)) : 0
        property real lugar: escena.lugar
        property real llega: escena.aqui ? Math.min(1, escena.ronda / 4.6) : 0
        property real deshace: escena.aqui ? Math.max(0, Math.min(1, (escena.ronda - 26.2) / 3.6)) : 1
        property vector4d cuadro: {
            const c = escena.cuadroDe(escena.aqui ? escena.ronda : 0);
            return Qt.vector4d(c[0], c[1], c[2], escena.atrapa < 1.5 ? 1 : Math.max(0, 1 - (escena.atrapa - 1.5) * 3));
        }
        property vector4d suelta: escena.suelta
        property vector4d fiesta: escena.fiesta
        property vector2d puntero: Qt.vector2d(escena.px, escena.py)
        property color cabeza: escena.tinta.cabeza
        property color claro: escena.tinta.claro
        property color hondo: escena.tinta.hondo
        property color nota: escena.tinta.nota
        property color noche: escena.tinta.noche
        property var signos: laHoja
        property var visita: losCuadros
        fragmentShader: Qt.resolvedUrl("../../sombras/lluvia.frag.qsb")
        layer.enabled: escena.cuantos < 1
        layer.textureSize: escena.puntos
        layer.smooth: true
    }
}
