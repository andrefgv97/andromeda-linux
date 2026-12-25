/*
    Burbujas de jabón en un invernadero: suben, se irisan y alguna se revienta. También las que toca el
    puntero. Ver assets/fondos/burbuja.frag.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    // Radio (en alturas de la pantalla), cuánto tarda en cruzar, en qué va al empezar y qué tan fuera de foco
    // está. De la más lejana a la más cercana.
    readonly property var tipos: [
        { "r": 0.016, "t": 64, "d": 0.10, "b": 0.30 }, { "r": 0.022, "t": 58, "d": 0.62, "b": 0.25 }, { "r": 0.018, "t": 61, "d": 0.35, "b": 0.28 },
        { "r": 0.028, "t": 54, "d": 0.84, "b": 0.14 }, { "r": 0.024, "t": 57, "d": 0.48, "b": 0.18 }, { "r": 0.036, "t": 50, "d": 0.22, "b": 0.06 },
        { "r": 0.045, "t": 47, "d": 0.71, "b": 0.0 }, { "r": 0.052, "t": 44, "d": 0.05, "b": 0.0 }, { "r": 0.040, "t": 48, "d": 0.93, "b": 0.02 },
        { "r": 0.070, "t": 41, "d": 0.40, "b": 0.0 }, { "r": 0.082, "t": 39, "d": 0.80, "b": 0.0 }, { "r": 0.098, "t": 37, "d": 0.15, "b": 0.0 },
        { "r": 0.122, "t": 36, "d": 0.57, "b": 0.0 }, { "r": 0.148, "t": 38, "d": 0.30, "b": 0.03 }, { "r": 0.188, "t": 40, "d": 0.79, "b": 0.0 }
    ]
    property var tocadas: tipos.map(() => ({ "n": -1, "t": 0 }))

    function azar(a, b) {
        const x = Math.sin(a * 127.1 + b * 311.7 + 5.3) * 43758.5453;
        return x - Math.floor(x);
    }
    // Dónde anda la burbuja i en este momento.
    function burbuja(i) {
        const k = tipos[i], v = reloj / k.t + k.d, n = Math.floor(v), va = v - n, s = azar(i, n);
        const y = 1 + k.r * 1.2 - va * (1 + 2.6 * k.r), lejos = 1.0 + 0.6 * azar(i, n + 40);
        const x = (0.04 + 0.92 * azar(i + 9, n)) * proporcion + 0.045 * lejos * Math.sin(reloj * 0.23 + s * 40) + 0.018 * Math.sin(reloj * 0.61 + s * 90);
        // Unas llegan hasta arriba; otras se revientan en el camino.
        let rompe = -1;
        const suya = 0.30 + 0.75 * azar(i + 3, n + 11);
        if (suya < 0.82 && k.b < 0.5)
            rompe = (va - suya) * k.t;
        if (tocadas[i].n === n)
            rompe = Math.max(rompe, reloj - tocadas[i].t);
        return { "x": x, "y": y + 0.012 * Math.sin(reloj * 0.47 + s * 70), "r": k.r, "s": s, "n": n, "rompe": rompe };
    }
    function toca() {
        if (!vivo)
            return;
        const x = (0.5 + 0.5 * px) * proporcion, y = 0.5 + 0.5 * py;
        let otras = null;
        for (let i = 0; i < tipos.length; ++i) {
            const b = burbuja(i);
            if (tipos[i].b < 0.5 && b.rompe < 0 && Math.hypot(x - b.x, y - b.y) < b.r * 0.92) {
                otras = otras || tocadas.slice();
                otras[i] = { "n": b.n, "t": reloj };
            }
        }
        if (otras)
            tocadas = otras;
    }
    onPxChanged: toca()
    onPyChanged: toca()

    Image {
        id: elCuarto
        visible: false
        mipmap: true
        source: Qt.resolvedUrl("../../images/burbujas/invernadero.webp")
    }
    Image {
        id: loDeAtras
        visible: false
        source: Qt.resolvedUrl("../../images/burbujas/lejos.webp")
    }

    Revelado {
        id: foto
        anchors.fill: parent
        puntos: escena.puntos
        exposicion: 1.05
        resplandor: 0.16
        viveza: 1.12
        gama: 2.2
        conserva: 0.30

        ShaderEffect {
            property real reloj: escena.reloj
            property vector2d lienzo: Qt.vector2d(width, height)
            property vector2d puntero: Qt.vector2d(escena.px, escena.py)
            property var lejos: loDeAtras
            anchors.fill: parent
            blending: false
            fragmentShader: Qt.resolvedUrl("../../sombras/burbujas_fondo.frag.qsb")
        }
        Repeater {
            model: escena.tipos.length
            ShaderEffect {
                required property int index
                readonly property var b: escena.burbuja(index)
                property real reloj: escena.reloj
                property real semilla: b.s
                property real puntos: b.r * escena.puntos.height
                property real borrosa: escena.tipos[index].b
                property real rompe: b.rompe
                property vector2d donde: Qt.vector2d(2 * b.x / escena.proporcion - 1, 1 - 2 * b.y)
                property var cuarto: elCuarto
                visible: rompe < 0.75
                width: 2 * 1.6 * b.r * escena.height
                height: width
                x: b.x * escena.height - width / 2
                y: b.y * escena.height - height / 2
                fragmentShader: Qt.resolvedUrl("../../sombras/burbuja.frag.qsb")
            }
        }
    }
}
