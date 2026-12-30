/*
    El ventanal de Cabinas: el planeta y la estación a la hora que es y, encima, una nave por cabina. Lo de
    afuera cambia tan despacio que se dibuja una vez y se guarda; cada nave dibuja solo el pedacito que ocupa.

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
    property bool sinPrisa: false                // esta computadora dibuja despacio: la rueda no gira, y las naves van con menos detalle
    readonly property real lejos: 1251
    readonly property real horizonte: Math.round(height * 0.39)
    readonly property real torre: 34
    readonly property vector4d muelle: Qt.vector4d(Vuelo.PRIMERA, Vuelo.SEPARA, Vuelo.FONDO, Vuelo.ORILLA)
    readonly property bool vuelan: naves.some((nave) => nave.paso !== "puerta" && nave.paso !== "listo")
    property var naves: []
    property var lugares: []                     // cómo va cada una y dónde quedó en el vidrio
    property real reloj: 0
    property real vuelta: 0.4                    // cuánto lleva girado la rueda, en radianes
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

    function matriz(p, c, fase, i) {
        const t = c.tono;
        // Por columnas: así la recibe la sombra.
        return Qt.matrix4x4(p.x, p.cabeceo, t.r, p.patas,
                            p.y, p.alabeo, t.g, fase,
                            p.z, p.motor, t.b, i,
                            p.rumbo, 1, c.falla ? 1 : 0, 0);
    }
    function enVidrio(x, y, z) {
        return Qt.point(width / 2 + lejos * x / z, horizonte + lejos * (torre - y) / z);
    }
    // El pedacito de vidrio que ocupa una nave, con todo y sus flamas.
    function marco(p) {
        const c = enVidrio(p.x, p.y, p.z), r = 17.5 * lejos / p.z + 12, largo = p.motor > 0.02 ? 16 + 34 * p.motor : 0;
        const f = enVidrio(p.x - Math.sin(p.rumbo) * Math.cos(p.cabeceo) * largo, p.y - Math.sin(p.cabeceo) * largo, Math.max(60, p.z - Math.cos(p.rumbo) * Math.cos(p.cabeceo) * largo));
        const x = Math.floor(Math.min(c.x, f.x) - r), y = Math.floor(Math.min(c.y, f.y) - r);
        return Qt.rect(x, y, Math.ceil(Math.max(c.x, f.x) + r) - x, Math.ceil(Math.max(c.y, f.y) + r) - y);
    }

    function mover(dt) {
        reloj += dt;
        if (!sinPrisa) {
            vuelta = (vuelta + dt * 0.031) % (2 * Math.PI);      // una vuelta en tres minutos y medio
        }
        const donde = [];
        for (let i = 0; i < Vuelo.PUERTAS; ++i) {
            const nave = naves[i], c = cabinas[i];
            if (!nave || !c) {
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
            const p = Vuelo.pose(nave), v = enVidrio(p.x, p.y, p.z);
            if (nave.paso === "baja" && nave.t > Vuelo.baja(i).dura - 0.6 && !nave.toco) {
                nave.toco = true;
                llego(c.nombre);
            } else if (nave.paso !== "baja") {
                nave.toco = false;
            }
            donde.push({ i: i, x: v.x, y: v.y, z: p.z, a: matriz(p, c, c.quieta || quieto ? 0.6 : reloj * 0.72 + i * 0.37, i), marco: marco(p), chico: Math.min(1, 34 * lejos / p.z / 60), aire: nave.paso !== "puerta" && nave.paso !== "regresa" && nave.paso !== "ida" });
        }
        lugares = donde;
    }

    Timer {
        // Con naves en movimiento, treinta veces por segundo; quietas, solo parpadean sus luces.
        interval: ventanal.vuelan ? 33 : ventanal.sinPrisa ? 1000 : 200
        repeat: true
        running: ventanal.activa && ventanal.visible && !ventanal.quieto && (ventanal.cabinas.length > 0 || !ventanal.sinPrisa)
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
        readonly property real grano: 1 / ventanal.fino
        readonly property vector4d muelle: ventanal.muelle

        anchors.fill: parent
        visible: false
        fragmentShader: "sombras/orbita.frag.qsb"
    }
    ShaderEffectSource {
        id: campo
        anchors.fill: parent
        sourceItem: afuera
        live: false
        smooth: true
        sourceRect: Qt.rect(0, 0, afuera.width, afuera.height)
        textureSize: Qt.size(Math.max(1, Math.ceil(afuera.width * ventanal.fino)), Math.max(1, Math.ceil(afuera.height * ventanal.fino)))
        onTextureSizeChanged: scheduleUpdate()
    }
    readonly property real ahora: luz.hora
    onAhoraChanged: campo.scheduleUpdate()
    onWidthChanged: campo.scheduleUpdate()
    onHeightChanged: campo.scheduleUpdate()

    // ── Las naves: su lugar en el piso y, encima, ellas; la de más cerca tapa a la de atrás ──
    Repeater {
        model: Vuelo.PUERTAS

        ShaderEffect {
            required property int index
            readonly property var nave: ventanal.lugares[index] || null
            readonly property real lejos: ventanal.lejos
            readonly property vector2d medida: Qt.vector2d(ventanal.width, ventanal.height)
            readonly property real horizonte: ventanal.horizonte
            readonly property real torre: ventanal.torre
            readonly property real sol: ventanal.luz.sol
            readonly property real rumbo: ventanal.luz.rumbo
            readonly property real grano: 1 / ventanal.fino
            readonly property vector4d donde: Qt.vector4d(x, y, width, height)
            readonly property vector4d lugar: Qt.vector4d(Vuelo.puerta(index), Vuelo.FONDO, Vuelo.ORILLA, 0)
            readonly property matrix4x4 a: nave ? nave.a : Qt.matrix4x4()

            x: Math.round(ventanal.width / 2 + ventanal.lejos * Vuelo.puerta(index) / Vuelo.FONDO) - 150
            y: Math.floor(ventanal.horizonte + ventanal.lejos * ventanal.torre / Vuelo.ORILLA)
            width: 300
            height: Math.max(1, ventanal.height - y)
            visible: nave !== null
            fragmentShader: "sombras/lugar.frag.qsb"
        }
    }
    Repeater {
        model: Vuelo.PUERTAS

        ShaderEffect {
            required property int index
            readonly property var nave: ventanal.lugares[index] || null
            readonly property real lejos: ventanal.lejos
            readonly property vector2d medida: Qt.vector2d(ventanal.width, ventanal.height)
            readonly property real horizonte: ventanal.horizonte
            readonly property real torre: ventanal.torre
            readonly property real sol: ventanal.luz.sol
            readonly property real rumbo: ventanal.luz.rumbo
            readonly property real grano: 1 / ventanal.fino
            readonly property real rayos: ventanal.sinPrisa ? 1 : 4         // con cuatro por punto, las líneas de adentro salen lisas
            readonly property vector4d donde: Qt.vector4d(x, y, width, height)
            readonly property matrix4x4 a: nave ? nave.a : Qt.matrix4x4()

            x: nave ? nave.marco.x : 0
            y: nave ? nave.marco.y : 0
            z: nave ? 1 / nave.z : 0
            width: nave ? nave.marco.width : 0
            height: nave ? nave.marco.height : 0
            visible: nave !== null
            fragmentShader: "sombras/nave.frag.qsb"
        }
    }

    // ── La rueda, que gira ──
    ShaderEffect {
        readonly property real lejos: ventanal.lejos
        readonly property vector2d medida: Qt.vector2d(ventanal.width, ventanal.height)
        readonly property real horizonte: ventanal.horizonte
        readonly property real torre: ventanal.torre
        readonly property real sol: ventanal.luz.sol
        readonly property real rumbo: ventanal.luz.rumbo
        readonly property real grano: 1 / ventanal.fino
        readonly property real vuelta: ventanal.vuelta
        readonly property vector4d donde: Qt.vector4d(x, y, width, height)

        x: Math.round(ventanal.width / 2 + ventanal.lejos * 585 / 1040) - 220
        y: ventanal.horizonte - 222
        width: 440
        height: 350
        visible: x < ventanal.width
        fragmentShader: "sombras/rueda.frag.qsb"
        layer.enabled: ventanal.sinPrisa            // si no gira, se dibuja una vez y se guarda
        layer.smooth: true
        layer.textureSize: Qt.size(Math.ceil(width * ventanal.fino), Math.ceil(height * ventanal.fino))
    }

    // ── El nombre de cada una, mientras anda fuera de su lugar ──
    Repeater {
        model: ventanal.lugares.length

        Item {
            id: letrero
            required property int index
            readonly property var modelData: ventanal.lugares[index] || ({ i: -1, x: 0, y: 0, chico: 1, aire: false })
            readonly property var cabina: ventanal.cabinas[modelData.i] || null
            readonly property real sube: 16 + 20 * modelData.chico
            readonly property bool debajo: modelData.y - sube - rotulo.height < 6       // arriba ya no cabe: lo taparía

            z: 1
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
