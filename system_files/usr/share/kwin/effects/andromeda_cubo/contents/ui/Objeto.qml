/*
    El Cubo y su cielo, dibujados por sombras/cubo.frag y suavizados por sombras/fino.frag. Escena.qml le dice
    cada cuadro cómo va; aquí se juntan las imágenes que necesita.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: objeto

    property var caras: []
    property var ventanas: ({})                  // { cara: su ventana abierta }
    property var pantalla: null
    property real fino: 1                        // pixeles de verdad por cada uno de los que se miden aquí
    property real nitidez: 1                     // si esta computadora dibuja despacio, menos
    property int frente: 0
    property string yaAbierta: ""                // la cara donde estabas
    property vector4d calma                      // dónde se lee: ahí el cielo se apaga (centro y radios, en pixeles)

    property real tiempo: 0
    property real cx: 0
    property real cy: 0
    property real lado: 100
    property real acerca: 0
    property real late: 0
    property real brilla: 1
    property real alto: 0.775
    property matrix4x4 giro
    property color tinte: "#8b5cf6"
    property vector4d corre

    readonly property alias retratos: atlas      // para dibujarlas también en el Cubo desdoblado
    readonly property alias lasMolduras: marcos
    readonly property alias susRelieves: relieve
    readonly property alias laNebulosa: sNebulosa
    readonly property alias laGalaxia: galaxia
    readonly property bool lista: marcos.status === Image.Ready && relieve.status === Image.Ready && nebulosa.status === Image.Ready && galaxia.status === Image.Ready

    function lineal(c, w) {
        return Qt.vector4d(Math.pow(c.r, 2.2), Math.pow(c.g, 2.2), Math.pow(c.b, 2.2), w);
    }
    function de(i) {
        const c = caras[i];
        return c ? lineal(Qt.color(c.luz), c.moldura) : Qt.vector4d(0.2, 0.1, 0.8, 0);
    }
    function repintar() {
        atlas.scheduleUpdate();
    }

    // ── Las seis pantallas, juntas en una sola imagen ──
    readonly property int altoDe: Math.round(Math.max(270, Math.min(720, objeto.height * objeto.fino * 0.5)))
    readonly property int anchoDe: Math.round(altoDe * objeto.width / Math.max(1, objeto.height))
    Grid {
        id: seis
        columns: 3
        visible: false
        Repeater {
            model: 6
            Vista {
                required property int index
                width: objeto.anchoDe
                height: objeto.altoDe
                cara: objeto.caras[index] || null
                ventana: cara && objeto.ventanas[cara.id] || null
                pantalla: objeto.pantalla
                deInmediato: true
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
        textureSize: Qt.size(3 * objeto.anchoDe, 2 * objeto.altoDe)
    }
    Timer { interval: 600; repeat: true; triggeredOnStart: true; running: objeto.visible; onTriggered: atlas.scheduleUpdate() }

    // La de enfrente, además, a todo su tamaño y en vivo.
    Vista {
        id: deFrente
        visible: false
        width: objeto.width
        height: objeto.height
        cara: objeto.caras[objeto.frente] || null
        ventana: cara && objeto.ventanas[cara.id] || null
        pantalla: objeto.pantalla
        deInmediato: cara !== null && cara.id === objeto.yaAbierta
    }
    ShaderEffectSource {
        id: viva
        width: 1
        height: 1
        sourceItem: deFrente
        mipmap: true
        smooth: true
        textureSize: Qt.size(Math.ceil(objeto.width * objeto.fino), Math.ceil(objeto.height * objeto.fino))
    }

    // ── Lo que ya viene dibujado ──
    Image { id: marcos; visible: false; source: "imagenes/marcos.webp"; mipmap: true }
    Image { id: relieve; visible: false; source: "imagenes/marcos-r.webp"; mipmap: true }
    Image { id: nebulosa; visible: false; source: "imagenes/nebulosa.webp"; mipmap: true }
    Image { id: galaxia; visible: false; source: "imagenes/galaxia.webp"; mipmap: true }
    ShaderEffectSource { id: sNebulosa; width: 1; height: 1; sourceItem: nebulosa; wrapMode: ShaderEffectSource.Repeat; mipmap: true; smooth: true }

    ShaderEffect {
        id: crudo
        readonly property vector2d medida: Qt.vector2d(width, height)
        readonly property vector2d centro: Qt.vector2d(objeto.cx, objeto.cy)
        readonly property real tiempo: objeto.tiempo
        readonly property real lado: objeto.lado
        readonly property real acerca: objeto.acerca
        readonly property real late: objeto.late
        readonly property real brilla: objeto.brilla
        readonly property real alto: objeto.alto
        readonly property real nitida: objeto.frente
        readonly property matrix4x4 giro: objeto.giro
        readonly property vector4d c0: objeto.de(0)
        readonly property vector4d c1: objeto.de(1)
        readonly property vector4d c2: objeto.de(2)
        readonly property vector4d c3: objeto.de(3)
        readonly property vector4d c4: objeto.de(4)
        readonly property vector4d c5: objeto.de(5)
        readonly property vector4d tinte: objeto.lineal(objeto.tinte, 1)
        readonly property vector4d corre: objeto.corre
        readonly property vector4d calma: objeto.calma
        readonly property var caras: atlas
        readonly property var viva: viva
        readonly property var marcos: marcos
        readonly property var relieve: relieve
        readonly property var nebulosa: sNebulosa
        readonly property var galaxia: galaxia

        anchors.fill: parent
        visible: objeto.lista
        vertexShader: "sombras/pasa.vert.qsb"
        fragmentShader: "sombras/cubo.frag.qsb"
        layer.enabled: true
        layer.smooth: true
        layer.textureSize: Qt.size(Math.ceil(width * objeto.fino * objeto.nitidez), Math.ceil(height * objeto.fino * objeto.nitidez))
        layer.effect: ShaderEffect {
            readonly property vector2d pixel: Qt.vector2d(1 / Math.max(1, crudo.layer.textureSize.width), 1 / Math.max(1, crudo.layer.textureSize.height))
            property var source
            readonly property var fuente: source
            vertexShader: "sombras/pasa.vert.qsb"
            fragmentShader: "sombras/fino.frag.qsb"
        }
    }
}
