/*
    Lo que se ve por el parabrisas: un camino para cada modo. Lo quieto es una imagen (assets/modos/caminos.py); aquí
    se mueve lo que viene hacia ti. Todo sale de una sola cuenta: algo que está en el suelo a cierta distancia se ve a
    72 / distancia pixeles por debajo del horizonte, y a esa misma escala se abre hacia los lados.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Shapes

Item {
    id: camino

    property string modo: "normal"
    property bool anda: true
    readonly property bool digital: modo === "creacion" || modo === "equilibrio"
    readonly property string cuero: digital ? "normal" : modo

    readonly property real fx: 430
    readonly property real fy: 98
    // Las orillas y la raya de en medio, cuánto hay de una raya a otra y cuánto se tarda en pasar una.
    readonly property var es: ({
        normal: { izq: -6.2, en: -1.95, der: 2.55, cada: 1.7, tarda: 430 },
        eco: { izq: -6.2, en: -1.95, der: 2.55, cada: 1.7, tarda: 980 },
        ia: { izq: -6.2, en: -1.95, der: 2.55, cada: 1.5, tarda: 520 },
        juegos: { izq: -3.6, en: 0, der: 3.6, cada: 2, tarda: 330 },
        estudio: { izq: -3.1, en: 0, der: 3.1, cada: 1.15, tarda: 625 }       // un traste por pulso, a 96
    })[digital ? "normal" : modo]
    property real recorrido: 0
    readonly property real fase: recorrido % 1

    width: 960
    height: 170
    clip: true

    function imagen(nombre) {
        return Qt.resolvedUrl("../images/" + nombre);
    }

    // Un pedazo de suelo entre dos distancias y dos lados.
    function tramo(cerca, lejos, a, b) {
        const y0 = 72 / Math.max(cerca, 0.92), y1 = 72 / lejos;
        return [Qt.point(fx + a * y0, fy + y0), Qt.point(fx + b * y0, fy + y0), Qt.point(fx + b * y1, fy + y1), Qt.point(fx + a * y1, fy + y1), Qt.point(fx + a * y0, fy + y0)];
    }

    // A qué distancia va lo que se repite cada tantas rayas.
    function distancia(indice, rayas) {
        return (indice - (recorrido / rayas) % 1) * es.cada * rayas + 0.95;
    }

    NumberAnimation on recorrido {
        from: 0
        to: 24
        duration: 24 * camino.es.tarda
        loops: Animation.Infinite
        running: !camino.digital && camino.anda && camino.visible
    }

    Image {
        width: 960
        height: camino.modo === "juegos" ? 171 : 170
        source: camino.digital ? camino.imagen("camino-3d.svg") : camino.imagen("camino-" + camino.modo + (camino.modo === "juegos" ? ".png" : ".webp"))
        smooth: camino.modo !== "juegos"
    }

    Loader {
        anchors.fill: parent
        sourceComponent: camino.digital ? null : ({ normal: denoche, eco: amanecer, ia: luces, juegos: maquina, estudio: diapason })[camino.modo]
    }

    // ── Normal y Eco: la raya de en medio ──
    component Rayas: Shape {
        property color lejana
        property color cercana
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeWidth: -1
            fillGradient: LinearGradient {
                x1: 0; x2: 0; y1: 99; y2: 150
                GradientStop { position: 0; color: lejana }
                GradientStop { position: 1; color: cercana }
            }
            PathMultiline {
                paths: {
                    const salen = [];
                    for (let i = 0; i < 13; i++) {
                        const z = camino.distancia(i, 1);
                        if (z + 0.72 > 0.95) {
                            salen.push(camino.tramo(z, z + 0.72, camino.es.en - 0.065, camino.es.en + 0.065));
                        }
                    }
                    return salen;
                }
            }
        }
    }

    Component {
        id: denoche
        Item {
            Rayas { lejana: "#30B8A9C9"; cercana: "#FFF6E4" }
            // Los postes de la orilla, con su reflejante.
            Repeater {
                model: 10
                Image {
                    required property int index
                    readonly property bool derecha: index % 2 === 0
                    readonly property real lejos: camino.distancia(Math.floor(index / 2) + (derecha ? 0 : 0.5), 4)
                    readonly property real baja: 72 / Math.max(lejos, 0.3)
                    height: 0.66 * baja
                    width: height * 12 / 52
                    x: camino.fx + (derecha ? camino.es.der + 0.55 : camino.es.izq - 0.55) * baja - width / 2
                    y: camino.fy + baja - height
                    z: baja
                    visible: lejos > 0.8
                    opacity: Math.min(1, baja / 14)
                    source: camino.imagen("poste.png")
                    mipmap: true
                }
            }
        }
    }

    Component {
        id: amanecer
        Item {
            Repeater {
                model: [[655, 45, 25], [726, 55, 19], [606, 61, 14], [112, 57, 18]]
                Image {
                    required property int index
                    required property var modelData
                    width: 64 * modelData[2] / 30.5
                    height: width
                    x: modelData[0] - width / 2
                    y: modelData[1] - height / 2
                    source: camino.imagen("aspas.png")
                    mipmap: true
                    rotation: 31 * index
                    RotationAnimator on rotation {
                        from: 31 * index
                        to: 31 * index + 360
                        duration: 7000 + 1300 * index
                        loops: Animation.Infinite
                        running: camino.anda
                    }
                }
            }
            Rayas { lejana: "#50FFFBEF"; cercana: "#F2FFFBEF" }
        }
    }

    // ── IA: las luces que corren por el camino ──
    Component {
        id: luces
        Item {
            Repeater {
                model: 30
                Image {
                    required property int index
                    readonly property int fila: index % 3
                    readonly property real lejos: camino.distancia(Math.floor(index / 3), 1)
                    readonly property real baja: 72 / Math.max(lejos, 0.3)
                    width: Math.max(5, (fila === 0 ? 0.62 : 0.44) * baja)
                    height: width
                    x: camino.fx + [camino.es.en, camino.es.izq, camino.es.der][fila] * baja - width / 2
                    y: camino.fy + baja - height / 2
                    opacity: Math.min(1, baja / 20) * (fila === 0 ? 1 : 0.8)
                    visible: lejos > 0.6
                    source: camino.imagen("luz-del-camino.png")
                    mipmap: true
                }
            }
        }
    }

    // ── Juegos: ocho cuadros de suelo y palmeras que crecen a saltos, como en la máquina ──
    Component {
        id: maquina
        Item {
            Item {
                y: 99
                width: 960
                height: 72
                clip: true
                Image {
                    y: -72 * Math.floor(8 * camino.fase)
                    width: 960
                    height: 576
                    smooth: false
                    source: camino.imagen("camino-juegos-suelo.png")
                }
            }
            Repeater {
                model: 12
                Image {
                    required property int index
                    readonly property bool derecha: index % 2 === 0
                    readonly property real lejos: camino.distancia(Math.floor(index / 2) + (derecha ? 0.3 : 0.8), 2)
                    readonly property real baja: 3 * Math.round(24 / Math.max(lejos, 0.3))
                    readonly property real pixel: baja / 22
                    height: 40 * pixel
                    width: 28 * pixel
                    x: 3 * Math.round((camino.fx + (derecha ? 5.1 : -5.1) * baja - width / 2) / 3)
                    y: camino.fy + 1 + baja - height
                    z: baja
                    visible: lejos > 0.62 && baja > 3
                    smooth: false
                    source: camino.imagen("palmera.png")
                }
            }
        }
    }

    // ── Estudio: los trastes y las marcas del diapasón. Las cuerdas van encima ──
    Component {
        id: diapason
        Item {
            Shape {
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                // Las marcas de nácar, en su lugar: 3, 5, 7, 9, dos en el 12, 15, 17, 19, 21 y dos en el 24.
                ShapePath {
                    strokeWidth: -1
                    fillColor: "#E9E2F2"
                    PathMultiline {
                        paths: {
                            const salen = [], va = Math.floor(camino.recorrido);
                            for (let i = 0; i < 12; i++) {
                                const traste = (va + i) % 24 + 1, z = camino.distancia(i, 1) + 0.5 * camino.es.cada;
                                const donde = traste % 12 === 0 ? [-1.45, 1.45] : [3, 5, 7, 9, 15, 17, 19, 21].includes(traste) ? [0] : [];
                                for (const lado of z > 1.02 ? donde : []) {
                                    const vuelta = [];
                                    for (let k = 0; k <= 18; k++) {
                                        const g = 2 * Math.PI * k / 18, y = 72 / (z + 0.11 * Math.sin(g));
                                        vuelta.push(Qt.point(camino.fx + (lado + 0.27 * Math.cos(g)) * y, camino.fy + y));
                                    }
                                    salen.push(vuelta);
                                }
                            }
                            return salen;
                        }
                    }
                }
                ShapePath {
                    strokeWidth: -1
                    fillColor: "#A0100608"
                    PathMultiline { paths: camino.trastes(0.055, 0.02) }
                }
                ShapePath {
                    strokeWidth: -1
                    fillGradient: LinearGradient {
                        x1: 0; x2: 0; y1: 99; y2: 140
                        GradientStop { position: 0; color: "#90E0A070" }
                        GradientStop { position: 1; color: "#F4EDF4" }
                    }
                    PathMultiline { paths: camino.trastes(0.02, -0.022) }
                }
            }
            Image { y: 98; width: 960; height: 72; source: camino.imagen("camino-estudio-cuerdas.png") }
        }
    }

    function trastes(cerca, lejos) {
        const salen = [];
        for (let i = 0; i < 14; i++) {
            const z = distancia(i, 1);
            if (z - lejos > 0.93) {
                salen.push(tramo(z - cerca, z - lejos, es.izq + 0.09, es.der - 0.09));
            }
        }
        return salen;
    }
}
