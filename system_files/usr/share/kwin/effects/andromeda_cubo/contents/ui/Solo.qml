/*
    Un cubo de la repisa: el mismo dibujo que el grande (sombras/cubo.glsl), sin su universo. Está de pie, y solo
    da vueltas sobre su base.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import "giro.js" as Giro

Item {
    id: solo

    property var caras: []
    property var objeto: null                    // de ahí salen las molduras y el cielo que se refleja
    property real lado: 200
    property real alta: 1080                     // el alto de la pantalla: su cámara
    property real angulo: 0
    property real late: 0
    property real fino: 1
    readonly property int frente: Giro.caraDePie(angulo)
    readonly property var pisa: Giro.huella(angulo, lado, alta)

    function de(i) {
        const c = caras[i];
        return c && objeto ? objeto.lineal(Qt.color(c.luz), c.moldura) : Qt.vector4d(0.2, 0.1, 0.8, 0);
    }

    Grid {
        id: seis
        columns: 3
        visible: false
        Repeater {
            model: 6
            Vista {
                required property int index
                width: 320
                height: 180
                cara: solo.caras[index] || null
                quieta: true
                onLlego: atlas.scheduleUpdate()
            }
        }
    }
    ShaderEffectSource {
        id: atlas
        width: 1
        height: 1
        sourceItem: seis
        live: false
        mipmap: true
        smooth: true
        textureSize: Qt.size(960, 360)
    }
    ShaderEffect {
        readonly property vector2d medida: Qt.vector2d(width, height)
        readonly property vector2d centro: Qt.vector2d(width / 2, height / 2)
        readonly property real tiempo: 0
        readonly property real lado: solo.lado
        readonly property real acerca: 0
        readonly property real late: solo.late
        readonly property real brilla: 1
        readonly property real alto: 0.775
        readonly property real nitida: -1
        readonly property matrix4x4 giro: Qt.matrix4x4(...Giro.matriz(Giro.dePie(solo.angulo)))
        readonly property vector4d c0: solo.de(0)
        readonly property vector4d c1: solo.de(1)
        readonly property vector4d c2: solo.de(2)
        readonly property vector4d c3: solo.de(3)
        readonly property vector4d c4: solo.de(4)
        readonly property vector4d c5: solo.de(5)
        readonly property vector4d tinte: solo.de(solo.frente)
        readonly property vector4d corre: Qt.vector4d(0, 0, 0, 0)
        readonly property vector4d calma: Qt.vector4d(solo.alta, 0, 0, 0)
        readonly property var caras: atlas
        readonly property var viva: atlas
        readonly property var marcos: solo.objeto ? solo.objeto.lasMolduras : null
        readonly property var relieve: solo.objeto ? solo.objeto.susRelieves : null
        readonly property var nebulosa: solo.objeto ? solo.objeto.laNebulosa : null
        readonly property var galaxia: solo.objeto ? solo.objeto.laGalaxia : null

        anchors.centerIn: parent
        width: solo.lado * 2.3
        height: width
        visible: solo.objeto !== null && solo.objeto.lista
        blending: true
        vertexShader: "sombras/pasa.vert.qsb"
        fragmentShader: "sombras/solo.frag.qsb"
        layer.enabled: true
        layer.smooth: true
        layer.mipmap: true
        // Al doble: no pasa por fino.frag, y así sus orillas quedan suaves.
        layer.textureSize: Qt.size(Math.ceil(width * solo.fino * 2), Math.ceil(height * solo.fino * 2))
    }
}
