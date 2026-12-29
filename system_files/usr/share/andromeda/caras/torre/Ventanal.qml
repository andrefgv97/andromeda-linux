/*
    El ventanal de la torre: el campo a la hora que es y, encima, un avión por cabina. El campo cambia tan
    despacio que se dibuja una vez y se guarda; los aviones, solo mientras alguno se mueve.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo
import "vuelo.js" as Vuelo

Item {
    id: ventanal

    required property QtObject luz
    property var cabinas: []                     // [{ nombre, titulo, tono, quiere, quieta, falla }, …]
    property bool quieto: false                  // sin animaciones
    property bool activa: true
    property real fino: 1                        // pixeles de la pantalla por unidad
    property real nitidez: 1
    property bool sinPrisa: false                // esta computadora dibuja despacio
    readonly property real lejos: 1251
    readonly property real horizonte: Math.round(height * 0.39)
    readonly property real torre: 34
    readonly property vector4d pista: Qt.vector4d(Vuelo.PISTA.x, Vuelo.PISTA.z, Vuelo.PISTA.ux, Vuelo.PISTA.uz)
    readonly property vector4d suelo: Qt.vector4d(Vuelo.PISTA.largo, Vuelo.PLATAFORMA.cerca, Vuelo.PLATAFORMA.lejos, Vuelo.PLATAFORMA.izquierda)
    readonly property bool vuelan: aviones.some((nave) => nave.paso !== "puerta" && nave.paso !== "listo")
    property var aviones: []
    property var lugares: []                     // dónde quedó cada uno en el vidrio, para su letrero
    property real reloj: 0
    signal aterrizo(string nombre)
    signal despego(string nombre)
    signal tocado(string nombre)

    clip: true

    function repartir() {
        const antes = {};
        for (const nave of aviones) {
            antes[nave.nombre] = nave;
        }
        aviones = cabinas.slice(0, Vuelo.PUERTAS).map((c, i) => {
            const nave = antes[c.nombre];
            if (nave && nave.i === i) {
                return nave;
            }
            const n = Vuelo.nuevo(i, c.quiere);
            n.nombre = c.nombre;
            n.recien = true;
            return n;
        });
        mover(0);
    }
    onCabinasChanged: repartir()

    function matriz(p, c, fase) {
        const t = c.tono;
        // Por columnas: así la recibe la sombra.
        return Qt.matrix4x4(p.x, p.cabeceo, t.r, p.tren,
                            p.y, p.alabeo, t.g, fase,
                            p.z, p.faros, t.b, 0,
                            p.rumbo, 1, c.falla ? 1 : 0, 0);
    }

    function mover(dt) {
        reloj += dt;
        const donde = [], nada = Qt.matrix4x4(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
        for (let i = 0; i < Vuelo.PUERTAS; ++i) {
            const nave = aviones[i], c = cabinas[i];
            if (!nave || !c) {
                cielo["a" + i] = nada;
                continue;
            }
            if (nave.recien && dt > 0) {
                Object.assign(nave, Vuelo.nuevo(i, c.quiere), { recien: false });      // al abrir la torre, ya anda en lo suyo
            } else if (quieto) {
                nave.paso = c.quiere;
            } else if (!c.quieta && dt > 0) {
                const antes = nave.paso;
                Vuelo.avanza(nave, c.quiere, dt);
                if (antes !== nave.paso && nave.paso === "sube") {
                    despego(c.nombre);
                }
            }
            const p = Vuelo.pose(nave);
            if (nave.paso === "baja" && p.y <= Vuelo.PARADO + 0.05 && !nave.toco) {
                nave.toco = true;
                aterrizo(c.nombre);
            } else if (nave.paso !== "baja") {
                nave.toco = false;
            }
            cielo["a" + i] = matriz(p, c, c.quieta || quieto ? 0.6 : reloj * 0.72 + i * 0.37);
            donde.push({ i: i, x: width / 2 + lejos * p.x / p.z, y: horizonte + lejos * (torre - p.y) / p.z, chico: Math.min(1, 34 * lejos / p.z / 60), aire: nave.paso === "aire" || nave.paso === "sube" || nave.paso === "baja" || nave.paso === "listo" });
        }
        lugares = donde;
    }

    Timer {
        // Con aviones en movimiento, treinta veces por segundo; parados, solo parpadean sus luces.
        interval: ventanal.vuelan ? 33 : ventanal.sinPrisa ? 1000 : 200
        repeat: true
        running: ventanal.activa && ventanal.visible && ventanal.cabinas.length > 0 && !ventanal.quieto
        property real antes: 0
        onRunningChanged: antes = 0
        onTriggered: {
            const ahora = Date.now();
            ventanal.mover(antes ? Math.min(ventanal.vuelan ? 0.25 : 1, (ahora - antes) / 1000) : 0);
            antes = ahora;
        }
    }

    // ── El campo ──
    ShaderEffect {
        id: terreno
        readonly property real lejos: ventanal.lejos
        readonly property vector2d medida: Qt.vector2d(ventanal.width, ventanal.height)
        readonly property real horizonte: ventanal.horizonte
        readonly property real torre: ventanal.torre
        readonly property real sol: ventanal.luz.sol
        readonly property real rumbo: ventanal.luz.rumbo
        readonly property vector4d pista: ventanal.pista
        readonly property vector4d suelo: ventanal.suelo

        anchors.fill: parent
        visible: false
        fragmentShader: "sombras/campo.frag.qsb"
    }
    ShaderEffectSource {
        id: campo
        width: 1
        height: 1
        sourceItem: terreno
        live: false
        smooth: true
        sourceRect: Qt.rect(0, 0, terreno.width, terreno.height)
        textureSize: Qt.size(Math.max(1, Math.ceil(terreno.width * ventanal.fino * ventanal.nitidez)), Math.max(1, Math.ceil(terreno.height * ventanal.fino * ventanal.nitidez)))
        onTextureSizeChanged: scheduleUpdate()
    }
    property real solPintado: -99
    readonly property real solAhora: luz.sol
    onSolAhoraChanged: {
        if (Math.abs(solAhora - solPintado) > 0.12) {
            solPintado = solAhora;
            campo.scheduleUpdate();
        }
    }
    onWidthChanged: campo.scheduleUpdate()
    onHeightChanged: campo.scheduleUpdate()

    // ── Los aviones ──
    ShaderEffect {
        id: cielo
        readonly property real lejos: ventanal.lejos
        readonly property vector2d medida: Qt.vector2d(ventanal.width, ventanal.height)
        readonly property real horizonte: ventanal.horizonte
        readonly property real torre: ventanal.torre
        readonly property real sol: ventanal.luz.sol
        readonly property real rumbo: ventanal.luz.rumbo
        readonly property vector4d pista: ventanal.pista
        property real tiempo: 0
        property matrix4x4 a0
        property matrix4x4 a1
        property matrix4x4 a2
        property matrix4x4 a3
        property matrix4x4 a4
        property matrix4x4 a5
        readonly property var campo: campo

        anchors.fill: parent
        fragmentShader: "sombras/aviones.frag.qsb"
        layer.enabled: ventanal.nitidez < 1
        layer.smooth: true
        layer.textureSize: Qt.size(Math.ceil(width * ventanal.fino * ventanal.nitidez), Math.ceil(height * ventanal.fino * ventanal.nitidez))
    }

    // ── El nombre de cada uno, mientras anda fuera de su puerta ──
    Repeater {
        model: ventanal.lugares

        Item {
            id: letrero
            required property var modelData
            readonly property var cabina: ventanal.cabinas[modelData.i] || null
            readonly property real sube: 16 + 20 * modelData.chico
            readonly property bool debajo: modelData.y - sube - rotulo.height < 6       // arriba ya no cabe: lo taparía

            visible: modelData.aire && cabina !== null && modelData.x > -20 && modelData.x < ventanal.width + 20
            x: Math.max(6, Math.min(ventanal.width - rotulo.width - 6, modelData.x - rotulo.width / 2))
            y: debajo ? modelData.y + sube : modelData.y - sube - rotulo.height
            width: rotulo.width
            height: rotulo.height

            Rectangle {
                id: rotulo
                width: texto.implicitWidth + 16
                height: 20
                radius: 3
                color: Qt.rgba(0.03, 0.05, 0.06, 0.62)
                border { width: 1; color: letrero.cabina ? Qt.alpha(letrero.cabina.tono, 0.75) : "transparent" }

                Text {
                    id: texto
                    anchors.centerIn: parent
                    text: letrero.cabina ? letrero.cabina.titulo : ""
                    textFormat: Text.PlainText
                    color: "#eef6f2"
                    font { family: "B612"; pixelSize: 12; bold: true }
                }
            }
            Rectangle {
                x: letrero.modelData.x - letrero.x
                y: letrero.debajo ? -height : rotulo.height
                width: 1
                height: letrero.sube - 6
                color: letrero.cabina ? Qt.alpha(letrero.cabina.tono, 0.6) : "transparent"
            }
            MouseArea {
                anchors { fill: rotulo; margins: -6 }
                cursorShape: Qt.PointingHandCursor
                onClicked: ventanal.tocado(letrero.cabina.nombre)
            }
        }
    }
}
