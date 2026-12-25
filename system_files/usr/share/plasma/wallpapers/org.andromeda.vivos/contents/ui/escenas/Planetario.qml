/*
    El planetario de los siete metales: el Sol de oro, Mercurio de azogue, Venus de cobre, la Luna de plata,
    Marte de hierro, Júpiter de estaño y Saturno de plomo. Arranca con cada quien donde está hoy en el cielo.
    Ver assets/fondos/planetario.frag y assets/fondos/modelos/planetario.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    readonly property bool dia: variante === "dia"
    // Radio de su órbita, altura, tamaño, altura de su brazo y de qué está hecho; y su cielo: longitud media
    // (en el año 2000 y por día), dónde queda más cerca del Sol y qué tan alargada es su órbita.
    readonly property var planetas: [
        { "r": 0.102, "z": 0.262, "g": 0.0135, "b": 0.212, "m": 0, "l": 252.25, "n": 4.0923388, "p": 77.46, "e": 0.2056 },
        { "r": 0.160, "z": 0.258, "g": 0.0195, "b": 0.196, "m": 1, "l": 181.98, "n": 1.6021305, "p": 131.53, "e": 0.0068 },
        { "r": 0.228, "z": 0.252, "g": 0.0205, "b": 0.180, "m": 2, "l": 100.46, "n": 0.9856091, "p": 102.95, "e": 0.0167 },
        { "r": 0.302, "z": 0.246, "g": 0.0170, "b": 0.164, "m": 4, "l": 355.45, "n": 0.5240330, "p": 336.04, "e": 0.0934 },
        { "r": 0.402, "z": 0.240, "g": 0.0430, "b": 0.148, "m": 5, "l": 34.40, "n": 0.0830868, "p": 14.75, "e": 0.0484 },
        { "r": 0.520, "z": 0.230, "g": 0.0350, "b": 0.132, "m": 6, "l": 49.94, "n": 0.0334460, "p": 92.43, "e": 0.0542 }
    ]
    // Los días que han pasado desde el mediodía del 1 de enero del 2000; se fija al arrancar.
    property real dias: Date.now() / 86400000 - 10957.5

    readonly property var hoy: planetas.map(p => {
        const rad = Math.PI / 180, l = p.l + p.n * dias, m = (l - p.p) * rad;
        return l * rad + 2 * p.e * Math.sin(m) + 1.25 * p.e * p.e * Math.sin(2 * m);
    })
    readonly property real lunaHoy: (218.32 + 13.176396 * dias + 6.29 * Math.sin((134.96 + 13.064993 * dias) * Math.PI / 180)) * Math.PI / 180

    // Cada quien da la vuelta a su paso: más despacio mientras más lejos, como en el cielo, pero sin tardarse años.
    readonly property var ahora: planetas.map((p, i) => hoy[i] + reloj * 2 * Math.PI / (34 * Math.sqrt(4.0923388 / p.n)))
    readonly property var lugares: planetas.map((p, i) => Qt.vector4d(p.r * Math.cos(ahora[i]), p.r * Math.sin(ahora[i]), p.z, p.g))
    readonly property real mes: lunaHoy + reloj * 2 * Math.PI / 16
    readonly property vector4d luna: Qt.vector4d(lugares[2].x + 0.040 * Math.cos(mes), lugares[2].y + 0.040 * Math.sin(mes), planetas[2].z + 0.004, 0.0085)
    readonly property vector4d sol: Qt.vector4d(0, 0, 0.300, dia ? 0.052 : 0.0551)

    // En qué turno se dibuja lo que está en y: primero lo de atrás.
    function turno(y) {
        return (y > 0 ? 100 : 150) - y * 60;
    }
    function juntas(a, b, c, d) {
        return Qt.matrix4x4(a.x, b.x, c.x, d.x, a.y, b.y, c.y, d.y, a.z, b.z, c.z, d.z, a.w, b.w, c.w, d.w);
    }
    readonly property matrix4x4 bolas: juntas(lugares[0], lugares[1], lugares[2], luna)
    readonly property matrix4x4 grandes: juntas(lugares[3], lugares[4], lugares[5], sol)

    component Foto: Image {
        smooth: true
        mipmap: true
        visible: false
    }
    Foto { id: elCuarto; source: Qt.resolvedUrl("../../images/azogue/laboratorio-" + (escena.dia ? "dia" : "noche") + ".webp") }
    Foto { id: laMesa; source: Qt.resolvedUrl("../../images/planetario/mesa-" + (escena.dia ? "dia" : "noche") + ".webp") }
    Foto { id: elRayo; source: Qt.resolvedUrl("../../images/planetario/rayo-" + (escena.dia ? "dia" : "noche") + ".webp") }
    Foto { id: laColumna; source: Qt.resolvedUrl("../../images/planetario/columna-" + (escena.dia ? "dia" : "noche") + ".webp") }

    component Pieza: ShaderEffect {
        property real pieza: 0
        property real metal: 7
        property real gira: 0
        property real dia: escena.dia ? 1 : 0
        property real reloj: escena.reloj
        property vector2d lienzo: Qt.vector2d(width, height)
        property vector2d puntero: Qt.vector2d(escena.px, escena.py)
        property vector4d aqui: Qt.vector4d(0, 0, 0, 0)
        property vector4d alla: Qt.vector4d(0, 0, 0, 0)
        property matrix4x4 bolas: escena.bolas
        property matrix4x4 grandes: escena.grandes
        property var cuarto: elCuarto
        property var mesa: laMesa
        property var rayo: elRayo
        property var columna: laColumna
        anchors.fill: parent
        vertexShader: Qt.resolvedUrl("../../sombras/planetario.vert.qsb")
        fragmentShader: Qt.resolvedUrl("../../sombras/planetario.frag.qsb")
    }

    Revelado {
        anchors.fill: parent
        puntos: escena.puntos
        exposicion: escena.dia ? 1.35 : 1.45
        resplandor: escena.dia ? 0.20 : 0.62
        viveza: escena.dia ? 1.04 : 1.0
        gama: escena.dia ? 2.1 : 1.3

        Pieza {
            z: -1
            blending: false
            vertexShader: ""
            fragmentShader: Qt.resolvedUrl("../../sombras/planetario_mesa.frag.qsb")
        }

        // Se dibuja de atrás para adelante: planetas de atrás, sus brazos (de abajo hacia arriba), la columna
        // con el Sol, los brazos de adelante y los planetas de adelante.
        Repeater {
            model: 6
            Pieza {
                required property int index
                readonly property real a: escena.ahora[index]
                readonly property real alto: escena.planetas[index].b
                pieza: 1
                aqui: Qt.vector4d(0.0165 * Math.cos(a), 0.0165 * Math.sin(a), alto, 0.0032)
                alla: Qt.vector4d(escena.lugares[index].x, escena.lugares[index].y, alto, 0)
                z: (Math.sin(a) > 0 ? 110 : 130) + 6 - index
            }
        }
        Repeater {      // el contrapeso, del otro lado
            model: 6
            Pieza {
                required property int index
                readonly property real a: escena.ahora[index]
                readonly property real alto: escena.planetas[index].b
                pieza: 1
                aqui: Qt.vector4d(-0.0165 * Math.cos(a), -0.0165 * Math.sin(a), alto, 0.0028)
                alla: Qt.vector4d(-0.046 * Math.cos(a), -0.046 * Math.sin(a), alto, 0)
                z: (Math.sin(a) < 0 ? 110 : 130) + 6 - index
            }
        }
        Repeater {
            model: 6
            Pieza {
                required property int index
                readonly property real a: escena.ahora[index]
                aqui: Qt.vector4d(-0.050 * Math.cos(a), -0.050 * Math.sin(a), escena.planetas[index].b, 0.0068)
                alla: Qt.vector4d(0, 0, 0, -1)
                z: (Math.sin(a) < 0 ? 110 : 130) + 6.5 - index
            }
        }
        Repeater {      // el codo y la vara que sube
            model: 6
            Pieza {
                required property int index
                readonly property vector4d l: escena.lugares[index]
                aqui: Qt.vector4d(l.x, l.y, escena.planetas[index].b, 0.0046)
                alla: Qt.vector4d(0, 0, 0, -1)
                z: escena.turno(l.y) - 0.02
            }
        }
        Repeater {
            model: 6
            Pieza {
                required property int index
                readonly property vector4d l: escena.lugares[index]
                pieza: 1
                aqui: Qt.vector4d(l.x, l.y, escena.planetas[index].b, 0.0026)
                alla: Qt.vector4d(l.x, l.y, l.z - l.w * 0.9, 0)
                z: escena.turno(l.y) - 0.01
            }
        }
        Repeater {
            model: 6
            Pieza {
                required property int index
                metal: escena.planetas[index].m
                gira: escena.reloj * [0.10, 0.07, 0.22, 0.20, 0.16, 0.14][index] + index
                aqui: escena.lugares[index]
                alla: Qt.vector4d(0, 0, 0, index > 2 ? index + 1 : index)
                z: escena.turno(aqui.y)
            }
        }
        Pieza {         // la varita de la Luna, y la Luna
            pieza: 1
            aqui: Qt.vector4d(escena.lugares[2].x, escena.lugares[2].y, escena.lugares[2].z - 0.023, 0.0013)
            alla: escena.luna
            z: Math.min(escena.turno(escena.lugares[2].y), escena.turno(escena.luna.y)) - 0.005
        }
        Pieza {
            metal: 3
            gira: escena.mes
            aqui: escena.luna
            alla: Qt.vector4d(0, 0, 0, 3)
            z: escena.turno(escena.luna.y)
        }
        Repeater {      // los anillos de Saturno: una mitad pasa por detrás y la otra por delante
            model: [-1, 1]
            Pieza {
                required property int modelData
                pieza: 2
                mesh: GridMesh { resolution: Qt.size(72, 1) }
                aqui: Qt.vector4d(escena.lugares[5].x, escena.lugares[5].y, escena.lugares[5].z, modelData)
                alla: Qt.vector4d(0.22, -0.40, 0.89, 0.080)
                z: escena.turno(escena.lugares[5].y) + modelData * 0.004
            }
        }
        Pieza {
            z: 120
            vertexShader: ""
            fragmentShader: Qt.resolvedUrl("../../sombras/planetario_columna.frag.qsb")
        }
    }
}
