/*
    Teatro de papel: un volcán, un pueblo y un lago recortados, bajo una tira de papel picado. El Sol y la
    Luna cuelgan de su hilo y pasan a su hora; en el lago va un barquito y, de vez en cuando, se asoma un
    ajolote. Las piezas las recorta assets/fondos/teatro.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    // El foro mide 2560 × 1600 y siempre llena la pantalla; se acomoda desde abajo.
    readonly property real k: Math.max(width / 2560, height / 1600)
    readonly property string piezas: "../../images/teatro/"

    // ── La hora ── Cielo arriba y abajo, la luz que les toca a las piezas y el color del aire.
    readonly property var horas: [
        { "h": 0.0, "s": [16, 27, 62], "a": [58, 78, 132], "l": [0.50, 0.56, 0.80], "f": [48, 66, 120] },
        { "h": 5.0, "s": [21, 33, 74], "a": [76, 86, 140], "l": [0.52, 0.57, 0.80], "f": [58, 72, 124] },
        { "h": 6.4, "s": [74, 104, 166], "a": [244, 170, 126], "l": [0.90, 0.74, 0.74], "f": [222, 160, 142] },
        { "h": 8.2, "s": [112, 180, 220], "a": [247, 229, 196], "l": [1.04, 0.98, 0.90], "f": [217, 226, 220] },
        { "h": 12.5, "s": [88, 170, 218], "a": [214, 238, 240], "l": [1.05, 1.03, 0.99], "f": [200, 224, 230] },
        { "h": 16.6, "s": [104, 172, 208], "a": [248, 227, 182], "l": [1.07, 0.99, 0.87], "f": [227, 220, 194] },
        { "h": 18.3, "s": [98, 112, 176], "a": [248, 156, 94], "l": [1.02, 0.75, 0.60], "f": [232, 150, 110] },
        { "h": 19.3, "s": [46, 60, 122], "a": [186, 98, 138], "l": [0.64, 0.54, 0.74], "f": [122, 90, 144] },
        { "h": 20.6, "s": [19, 32, 74], "a": [66, 86, 146], "l": [0.53, 0.58, 0.82], "f": [54, 74, 130] },
        { "h": 24.0, "s": [16, 27, 62], "a": [58, 78, 132], "l": [0.50, 0.56, 0.80], "f": [48, 66, 120] }
    ]
    readonly property var ahora: {
        const h = ((hora % 24) + 24) % 24;
        let i = 0;
        while (h >= horas[i + 1].h)
            ++i;
        const a = horas[i], b = horas[i + 1], t = (h - a.h) / (b.h - a.h), m = (x, y) => x.map((v, j) => v + (y[j] - v) * t);
        return { "s": m(a.s, b.s), "a": m(a.a, b.a), "l": m(a.l, b.l), "f": m(a.f, b.f) };
    }
    function tinte(c, a) {
        return Qt.vector4d(c[0] / 255, c[1] / 255, c[2] / 255, a);
    }
    readonly property vector4d laLuz: Qt.vector4d(ahora.l[0], ahora.l[1], ahora.l[2], 1)
    // A lo de hasta adelante le llega además la lámpara de la sala
    readonly property vector4d laLampara: Qt.vector4d(ahora.l[0] + 0.26 * oscuro, ahora.l[1] + 0.14 * oscuro, ahora.l[2] - 0.06 * oscuro, 1)
    readonly property vector4d elAire: tinte(ahora.f, 1)
    readonly property real oscuro: Math.max(0, Math.min(1, (0.80 - ahora.l[1]) / 0.22))

    // El Sol sale a las 6 y se mete a las 19; la Luna, al revés.
    readonly property bool esDeDia: hora >= 5.6 && hora < 19.2
    readonly property real camino: esDeDia ? (hora - 5.6) / 13.6 : ((hora + 24 - 19.2) % 24) / 10.4
    readonly property real alcanza: height / k                  // lo que se ve de los 1600; arriba se corta lo demás
    readonly property real pico: 560 + 0.56 * (1600 - alcanza)
    readonly property point astro: Qt.point(2560 * (0.13 + 0.74 * camino), 1060 - (1060 - pico) * Math.sin(Math.PI * camino))

    component Pieza: ShaderEffect {
        property alias dibujo: imagen.source
        property real cuanto: 0
        property real mece: 0
        property real cual: -1
        property vector4d luz: escena.laLuz
        property vector4d aire: escena.elAire
        property real cerca: 0              // cuánto se corre con el puntero
        property real lugarX: 0
        property real lugarY: 0
        property real mide: 1
        property var foto: imagen
        width: imagen.implicitWidth * mide
        height: imagen.implicitHeight * mide
        x: lugarX - escena.px * cerca
        y: lugarY - escena.py * cerca * 0.35
        fragmentShader: Qt.resolvedUrl("../../sombras/papel.frag.qsb")
        Image {
            id: imagen
            visible: false
            mipmap: true
        }
    }
    // Lo que de noche se prende, encima de su pieza
    component Prendido: Image {
        anchors.fill: parent
        mipmap: true
        opacity: escena.oscuro * (0.94 + 0.06 * Math.sin(escena.reloj * 1.9))
        visible: opacity > 0.01
    }
    component Hilo: Rectangle {
        color: Qt.rgba(0.20, 0.13, 0.10, 0.55)
        width: 2.4
        antialiasing: true
    }

    ShaderEffect {
        property real reloj: escena.reloj
        property real estrellas: escena.oscuro
        property real proporcion: escena.proporcion
        property vector2d astro: Qt.vector2d((foro.x + escena.astro.x * escena.k) / escena.width, (foro.y + escena.astro.y * escena.k) / escena.height)
        property vector4d arriba: escena.tinte(escena.ahora.s, 1)
        property vector4d abajo: escena.tinte(escena.ahora.a, 1)
        property vector4d halo: escena.esDeDia ? Qt.vector4d(1.0, 0.80, 0.46, 0.42) : Qt.vector4d(0.62, 0.70, 1.0, 0.36)
        property var papel: elPapel
        property var puntitos: losPuntitos
        anchors.fill: parent
        blending: false
        fragmentShader: Qt.resolvedUrl("../../sombras/teatro_cielo.frag.qsb")
        Image {
            id: elPapel
            visible: false
            mipmap: true
            source: Qt.resolvedUrl(escena.piezas + "cielo.webp")
        }
        Image {
            id: losPuntitos
            visible: false
            mipmap: true
            source: Qt.resolvedUrl(escena.piezas + "estrellas.webp")
        }
    }

    Item {
        id: foro
        width: 2560
        height: 1600
        x: (escena.width - 2560 * escena.k) / 2
        y: escena.height - 1600 * escena.k
        scale: escena.k
        transformOrigin: Item.TopLeft

        // ── El cielo, colgado de sus hilos ──
        Item {
            readonly property real vaiven: 1.6 * Math.sin(escena.reloj * 0.42)
            x: escena.astro.x
            y: escena.astro.y
            rotation: vaiven
            transform: Translate { x: 5 * Math.sin(escena.reloj * 0.42) }
            Hilo { x: -width / 2; y: -1700; height: 1700 - 60 }
            Pieza {
                dibujo: Qt.resolvedUrl(escena.piezas + (escena.esDeDia ? "sol.webp" : "luna.webp"))
                mide: escena.esDeDia ? 0.72 : 0.62
                lugarX: -width / 2
                lugarY: -height / 2
                luz: escena.esDeDia ? Qt.vector4d(1.06, Math.min(1.04, 0.32 + escena.ahora.l[1] * 0.72), Math.min(1, 0.22 + escena.ahora.l[2] * 0.80), 1) : Qt.vector4d(1.0, 1.0, 0.98, 1)
            }
        }
        Repeater {
            model: [
                { "n": 0, "x": 300, "y": 330, "v": 5.0, "m": 0.95 }, { "n": 1, "x": 1250, "y": 250, "v": 3.4, "m": 0.90 },
                { "n": 2, "x": 2050, "y": 420, "v": 4.2, "m": 1.05 }, { "n": 1, "x": 2700, "y": 560, "v": 6.2, "m": 0.75 }
            ]
            Item {
                id: nube
                required property var modelData
                required property int index
                x: ((modelData.x + escena.reloj * modelData.v) % 3300) - 640
                y: modelData.y + 6 * Math.sin(escena.reloj * 0.5 + index * 2)
                rotation: 0.9 * Math.sin(escena.reloj * 0.36 + index * 1.7)
                Hilo { x: laNube.width * 0.30; y: -1700; height: 1700 + laNube.height * 0.45 }
                Hilo { x: laNube.width * 0.70; y: -1700; height: 1700 + laNube.height * 0.45 }
                Pieza {
                    id: laNube
                    dibujo: Qt.resolvedUrl(escena.piezas + "nube-" + nube.modelData.n + ".webp")
                    mide: nube.modelData.m
                    cuanto: 0.10
                    cerca: 5
                }
            }
        }

        // ── Lo lejano ──
        Pieza {
            dibujo: Qt.resolvedUrl(escena.piezas + "humo.webp")
            lugarX: 940 - 226 * mide
            lugarY: 508 - 392 * mide
            mide: 0.80
            cuanto: 0.34
            cerca: 3
            transformOrigin: Item.Bottom
            rotation: 2.4 * Math.sin(escena.reloj * 0.31)
            scale: 1 + 0.025 * Math.sin(escena.reloj * 0.53)
        }
        Pieza { dibujo: Qt.resolvedUrl(escena.piezas + "volcan.webp"); lugarX: -70; lugarY: 420; cuanto: 0.36; cerca: 3 }
        Pieza { dibujo: Qt.resolvedUrl(escena.piezas + "sierra.webp"); lugarX: -70; lugarY: 790; cuanto: 0.20; cerca: 6 }
        Pieza {
            dibujo: Qt.resolvedUrl(escena.piezas + "pueblo.webp")
            lugarX: -70
            lugarY: 640
            cuanto: 0.05
            cerca: 10
            Prendido { source: Qt.resolvedUrl(escena.piezas + "luces.webp") }
        }

        // ── El lago ── Las hileras van y vienen, una para cada lado.
        Pieza { dibujo: Qt.resolvedUrl(escena.piezas + "olas-0.webp"); lugarX: -220 + 40 * Math.sin(escena.reloj * 0.36); lugarY: 1236 + 5 * Math.sin(escena.reloj * 0.72); cerca: 12 }
        Pieza { dibujo: Qt.resolvedUrl(escena.piezas + "olas-1.webp"); lugarX: -250 - 50 * Math.sin(escena.reloj * 0.36 + 0.5); lugarY: 1296 + 6 * Math.sin(escena.reloj * 0.72 + 1.4); cerca: 14 }
        Pieza {
            readonly property real va: ((escena.reloj + 96) % 280) / 280
            dibujo: Qt.resolvedUrl(escena.piezas + "barco.webp")
            lugarX: -520 + va * 3560
            lugarY: 1156 + 9 * Math.sin(escena.reloj * 0.92)
            cerca: 16
            transformOrigin: Item.Bottom
            rotation: 4.2 * Math.sin(escena.reloj * 0.92 + 0.9)
            Prendido { source: Qt.resolvedUrl(escena.piezas + "farol.webp") }
        }
        Pieza { dibujo: Qt.resolvedUrl(escena.piezas + "olas-2.webp"); lugarX: -290 + 62 * Math.sin(escena.reloj * 0.36 + 1.0); lugarY: 1364 + 7 * Math.sin(escena.reloj * 0.72 + 2.6); cerca: 18 }
        Pieza {
            id: ajolote
            // Sale once segundos de cada minuto y piquito, cada vez por otro lado.
            readonly property real va: (escena.reloj + 52) % 66
            readonly property int vez: Math.floor((escena.reloj + 52) / 66)
            readonly property real sube: Math.min(1, va / 1.5) * Math.max(0, Math.min(1, (11 - va) / 1.1))
            readonly property real asoma: sube * sube * (3 - 2 * sube)
            dibujo: Qt.resolvedUrl(escena.piezas + "ajolote.webp")
            visible: asoma > 0
            mide: 0.80
            lugarX: 700 + ((vez * 467) % 1150)
            lugarY: 1500 - 262 * asoma + 7 * Math.sin(escena.reloj * 1.5)
            cerca: 20
            transformOrigin: Item.Bottom
            rotation: 5 * Math.sin(escena.reloj * 1.15)
        }
        Pieza { dibujo: Qt.resolvedUrl(escena.piezas + "olas-3.webp"); lugarX: -340 - 74 * Math.sin(escena.reloj * 0.36 + 1.5); lugarY: 1444 + 8 * Math.sin(escena.reloj * 0.72 + 3.9); cerca: 22 }
    }

    // ── Lo de hasta adelante, en las esquinas de la pantalla ──
    Pieza {
        dibujo: Qt.resolvedUrl(escena.piezas + "orilla-izquierda.webp")
        luz: escena.laLampara
        mide: escena.k * 0.92
        lugarX: -70 * escena.k
        lugarY: escena.height - height + 70 * escena.k
        cerca: 30 * escena.k
        transformOrigin: Item.BottomLeft
        rotation: 0.35 * Math.sin(escena.reloj * 0.40)
    }
    Pieza {
        dibujo: Qt.resolvedUrl(escena.piezas + "orilla-derecha.webp")
        luz: escena.laLampara
        mide: escena.k * 0.92
        lugarX: escena.width - width + 70 * escena.k
        lugarY: escena.height - height + 70 * escena.k
        cerca: 30 * escena.k
        transformOrigin: Item.BottomRight
        rotation: -0.35 * Math.sin(escena.reloj * 0.37 + 1)
    }

    // ── El papel picado ──
    Image {
        id: lasBanderas
        visible: false
        mipmap: true
        source: Qt.resolvedUrl(escena.piezas + "picado.webp")
    }
    component Tira: Item {
        id: tira
        property real alto: 0
        property real cuelga: 70
        property real mide: 0.58
        property int primera: 0
        property real cerca: 0
        readonly property real ancha: 300 * mide * escena.k
        readonly property int cuantas: Math.ceil(escena.width / ancha) + 1
        function linea(x) {
            const u = 2 * x / escena.width - 1;
            return (alto + cuelga * (1 - u * u)) * escena.k + 2.5 * escena.k * Math.sin(escena.reloj * 0.6 + x * 0.004);
        }
        anchors.fill: parent
        x: -escena.px * cerca * escena.k
        Repeater {
            model: tira.cuantas
            Item {
                id: bandera
                required property int index
                readonly property real aqui: (index + 0.5) * tira.ancha - (tira.cuantas * tira.ancha - escena.width) / 2
                readonly property real pega: Math.atan2(tira.linea(aqui + 20) - tira.linea(aqui - 20), 40) * 180 / Math.PI
                x: aqui
                y: tira.linea(aqui)
                rotation: pega
                Rectangle {
                    x: -tira.ancha * 0.54
                    y: -1.5 * escena.k
                    width: tira.ancha * 1.08
                    height: 3 * escena.k
                    color: Qt.rgba(0.93 * escena.laLuz.x, 0.88 * escena.laLuz.y, 0.78 * escena.laLuz.z, 1)
                    antialiasing: true
                }
                ShaderEffect {
                    property real cuanto: 0
                    property real cual: (bandera.index + tira.primera) % 6
                    property real mece: 0.62 * Math.sin(escena.reloj * 0.85 + bandera.index * 0.55 + tira.primera) + 0.38 * Math.sin(escena.reloj * 1.47 + bandera.index * 1.3)
                    property vector4d luz: escena.laLampara
                    property vector4d aire: escena.elAire
                    property var foto: lasBanderas
                    x: -width / 2
                    y: -5 * escena.k
                    width: 330 * tira.mide * escena.k * 1.12
                    height: 400 * tira.mide * escena.k
                    fragmentShader: Qt.resolvedUrl("../../sombras/papel.frag.qsb")
                }
            }
        }
    }
    readonly property real talla: Math.min(1, alcanza / 1440)
    Tira { alto: 112 * escena.talla; cuelga: 80 * escena.talla; mide: 0.41 * escena.talla; primera: 3; cerca: 14 }
    Tira { alto: 16; cuelga: 56 * escena.talla; mide: 0.53 * escena.talla; primera: 0; cerca: 24 }

    ShaderEffect {
        property real cuanta: 0.42 + 0.14 * escena.oscuro
        anchors.fill: parent
        fragmentShader: Qt.resolvedUrl("../../sombras/teatro_sala.frag.qsb")
    }
}
