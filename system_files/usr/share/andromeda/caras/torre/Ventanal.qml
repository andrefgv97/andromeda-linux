/*
    El ventanal de Cabinas: el planeta y la estación a la hora que es y, encima, una nave por cabina. Lo de
    afuera cambia tan despacio que se dibuja una vez y se guarda; las naves, solo mientras alguna se mueve.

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
    readonly property vector4d muelle: Qt.vector4d(Vuelo.PRIMERA, Vuelo.SEPARA, Vuelo.FONDO, Vuelo.ORILLA)
    readonly property bool vuelan: naves.some((nave) => nave.paso !== "puerta" && nave.paso !== "listo")
    property var naves: []
    property var lugares: []                     // dónde quedó cada una en el vidrio, para su letrero
    property real reloj: 0
    signal llego(string nombre)
    signal salio(string nombre)
    signal tocado(string nombre)

    clip: true

    function repartir() {
        const antes = {};
        for (const nave of naves) {
            antes[nave.nombre] = nave;
        }
        naves = cabinas.slice(0, Vuelo.PUERTAS).map((c, i) => {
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
        return Qt.matrix4x4(p.x, p.cabeceo, t.r, p.patas,
                            p.y, p.alabeo, t.g, fase,
                            p.z, p.motor, t.b, 0,
                            p.rumbo, 1, c.falla ? 1 : 0, 0);
    }

    function mover(dt) {
        reloj += dt;
        const donde = [], nada = Qt.matrix4x4(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
        for (let i = 0; i < Vuelo.PUERTAS; ++i) {
            const nave = naves[i], c = cabinas[i];
            if (!nave || !c) {
                cielo["a" + i] = nada;
                continue;
            }
            if (nave.recien && dt > 0) {
                Object.assign(nave, Vuelo.nuevo(i, c.quiere), { recien: false });      // al abrir la cara, ya anda en lo suyo
            } else if (quieto) {
                nave.paso = c.quiere;
            } else if (!c.quieta && dt > 0) {
                const antes = nave.paso;
                Vuelo.avanza(nave, c.quiere, dt);
                if (antes !== nave.paso && nave.paso === "sube") {
                    salio(c.nombre);
                }
            }
            const p = Vuelo.pose(nave);
            if (nave.paso === "baja" && nave.t > Vuelo.baja(i).dura - 0.6 && !nave.toco) {
                nave.toco = true;
                llego(c.nombre);
            } else if (nave.paso !== "baja") {
                nave.toco = false;
            }
            cielo["a" + i] = matriz(p, c, c.quieta || quieto ? 0.6 : reloj * 0.72 + i * 0.37);
            donde.push({ i: i, x: width / 2 + lejos * p.x / p.z, y: horizonte + lejos * (torre - p.y) / p.z, chico: Math.min(1, 34 * lejos / p.z / 60), aire: nave.paso === "aire" || nave.paso === "sube" || nave.paso === "baja" || nave.paso === "listo" });
        }
        lugares = donde;
    }

    Timer {
        // Con naves en movimiento, treinta veces por segundo; quietas, solo parpadean sus luces.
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

    // ── El planeta y la estación ──
    ShaderEffect {
        id: afuera
        readonly property real lejos: ventanal.lejos
        readonly property vector2d medida: Qt.vector2d(ventanal.width, ventanal.height)
        readonly property real horizonte: ventanal.horizonte
        readonly property real torre: ventanal.torre
        readonly property real sol: ventanal.luz.sol
        readonly property real rumbo: ventanal.luz.rumbo
        readonly property real giro: ventanal.luz.hora * Math.PI / 12        // una vuelta al día
        readonly property real grano: 1 / (ventanal.fino * ventanal.nitidez)
        readonly property vector4d muelle: ventanal.muelle

        anchors.fill: parent
        visible: false
        fragmentShader: "sombras/orbita.frag.qsb"
    }
    ShaderEffectSource {
        id: campo
        width: 1
        height: 1
        sourceItem: afuera
        live: false
        smooth: true
        sourceRect: Qt.rect(0, 0, afuera.width, afuera.height)
        textureSize: Qt.size(Math.max(1, Math.ceil(afuera.width * ventanal.fino * ventanal.nitidez)), Math.max(1, Math.ceil(afuera.height * ventanal.fino * ventanal.nitidez)))
        onTextureSizeChanged: scheduleUpdate()
    }
    readonly property real ahora: luz.hora
    onAhoraChanged: campo.scheduleUpdate()
    onWidthChanged: campo.scheduleUpdate()
    onHeightChanged: campo.scheduleUpdate()

    // ── Las naves ──
    ShaderEffect {
        id: cielo
        readonly property real lejos: ventanal.lejos
        readonly property vector2d medida: Qt.vector2d(ventanal.width, ventanal.height)
        readonly property real horizonte: ventanal.horizonte
        readonly property real torre: ventanal.torre
        readonly property real sol: ventanal.luz.sol
        readonly property real rumbo: ventanal.luz.rumbo
        readonly property real grano: 1 / (ventanal.fino * ventanal.nitidez)
        readonly property vector4d muelle: ventanal.muelle
        property matrix4x4 a0
        property matrix4x4 a1
        property matrix4x4 a2
        property matrix4x4 a3
        property matrix4x4 a4
        property matrix4x4 a5
        readonly property var campo: campo

        anchors.fill: parent
        fragmentShader: "sombras/naves.frag.qsb"
        layer.enabled: ventanal.nitidez < 1
        layer.smooth: true
        layer.textureSize: Qt.size(Math.ceil(width * ventanal.fino * ventanal.nitidez), Math.ceil(height * ventanal.fino * ventanal.nitidez))
    }

    // ── El nombre de cada una, mientras anda fuera de su lugar ──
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
