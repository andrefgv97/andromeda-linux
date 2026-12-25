/*
    Agua clara: una alberca con la galaxia en mosaico de vidrio. La luz del fondo sale de las mismas olas que
    se ven arriba; las gotas que caen y el puntero hacen ondas, y Sudo pasa nadando de vez en cuando.
    Ver assets/fondos/agua.glsl.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    readonly property real forma: proporcion

    // ── Gotas ── Una cae cada tanto, siempre en los mismos momentos del reloj; otras las hace el puntero.
    function azar(n) {
        const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
        return x - Math.floor(x);
    }
    function gota(turno, cada, desde) {
        const n = Math.floor((reloj + desde) / cada), va = reloj + desde - n * cada;
        return Qt.vector4d(azar(n + turno * 17) * forma, azar(n * 1.7 + turno * 31 + 5), va, va < 5.5 ? 0.75 + 0.5 * azar(n + 77) : 0);
    }
    property var toques: [Qt.vector4d(0, 0, -99, 0), Qt.vector4d(0, 0, -99, 0)]
    property point ultimo: Qt.point(px, py)
    function toca() {
        const lejos = Math.hypot((px - ultimo.x) * forma, py - ultimo.y);
        if (!vivo || lejos < 0.16 || reloj - toques[1].z < 0.45)
            return;
        ultimo = Qt.point(px, py);
        toques = [toques[1], Qt.vector4d((0.5 + 0.5 * px) * forma, 0.5 + 0.5 * py, reloj, 0.55)];
    }
    onPxChanged: toca()
    onPyChanged: toca()
    function onda(t) {
        const va = reloj - t.z;
        return Qt.vector4d(t.x, t.y, va, va >= 0 && va < 5.5 ? t.w : 0);
    }
    readonly property var ondas: [gota(0, 11, 3), gota(1, 17, 9), onda(toques[0]), onda(toques[1])]

    // ── Sudo ── Entra por un lado, da una vuelta por la galaxia y sale por el otro.
    readonly property real ciclo: 95
    readonly property real cruza: 19
    readonly property real va: ((reloj + 70) % ciclo) / cruza
    readonly property bool alReves: Math.floor((reloj + 70) / ciclo) % 2 === 1
    function camino(t) {
        const x = -0.14 + t * (forma + 0.28), y = 0.50 + 0.25 * Math.sin(t * 6.4 + 0.6) + 0.06 * Math.sin(t * 14.0);
        return Qt.point(alReves ? forma - x : x, alReves ? 1 - y : y);
    }
    readonly property var aqui: camino(va)
    readonly property var alla: camino(va + 0.01)
    readonly property vector4d nadando: Qt.vector4d(aqui.x, aqui.y, Math.atan2(alla.y - aqui.y, alla.x - aqui.x), va < 1 ? 1 : 0)

    Image {
        id: elMosaico
        visible: false
        mipmap: true
        source: Qt.resolvedUrl("../../images/agua/mosaico.webp")
    }
    Image {
        id: elNadador
        visible: false
        mipmap: true
        source: Qt.resolvedUrl("../../images/agua/sudo.webp")
    }

    component Agua: ShaderEffect {
        property real reloj: escena.reloj
        property vector2d lienzo: Qt.vector2d(width, height)
        property matrix4x4 aros: {
            const o = escena.ondas;
            return Qt.matrix4x4(o[0].x, o[1].x, o[2].x, o[3].x, o[0].y, o[1].y, o[2].y, o[3].y, o[0].z, o[1].z, o[2].z, o[3].z, o[0].w, o[1].w, o[2].w, o[3].w);
        }
        property vector4d nada: escena.nadando
        property vector2d aleteo: Qt.vector2d(Math.floor(escena.reloj * 18) % 16, escena.va * escena.cruza)
        property matrix4x4 estela: {
            const p = [1, 2, 3, 4, 5, 6, 7, 8].map(k => escena.va < 1.15 ? escena.camino(escena.va - 0.012 - k * 0.0155) : Qt.point(-9, -9));
            return Qt.matrix4x4(p[0].x, p[2].x, p[4].x, p[6].x, p[0].y, p[2].y, p[4].y, p[6].y, p[1].x, p[3].x, p[5].x, p[7].x, p[1].y, p[3].y, p[5].y, p[7].y);
        }
    }

    Item {
        id: laLuz
        anchors.fill: parent
        visible: false
        layer.enabled: true
        layer.format: ShaderEffectSource.RGBA16F
        layer.mipmap: true
        layer.smooth: true
        layer.textureSize: Qt.size(Math.ceil(escena.puntos.width / 2), Math.ceil(escena.puntos.height / 2))
        Agua {
            anchors.fill: parent
            mesh: GridMesh { resolution: Qt.size(320, 200) }
            vertexShader: Qt.resolvedUrl("../../sombras/agua_luz.vert.qsb")
            fragmentShader: Qt.resolvedUrl("../../sombras/agua_luz.frag.qsb")
        }
    }

    Revelado {
        anchors.fill: parent
        puntos: escena.puntos
        exposicion: 1.75
        resplandor: 0.10
        viveza: 1.06
        gama: 2.2
        conserva: 0.35

        Agua {
            property var mosaico: elMosaico
            property var fondo: laLuz
            property var nadador: elNadador
            anchors.fill: parent
            blending: false
            fragmentShader: Qt.resolvedUrl("../../sombras/agua.frag.qsb")
        }
    }
}
