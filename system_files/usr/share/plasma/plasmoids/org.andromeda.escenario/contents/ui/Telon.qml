/*
    El telón: los visuales para el público. Tres, hechos con shaders (assets/escenario/*.frag):

      galaxia   un disco que gira; cada anillo es una parte del sonido
      luces     una parrilla de escenario con humo y ocho cabezas móviles
      surcos    un vinilo que se graba con lo que está sonando

    Recibe el pulso de la música (ver pulso.py) y lo suaviza en cada cuadro. Encima pueden ir
    el nombre de quien toca y el verso que se canta. Si la tarjeta gráfica no alcanza, baja
    solo la resolución del visual hasta que se mueva parejo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: telon

    property string escena: "galaxia"
    property var pulso: ({ volumen: 0, golpe: 0, chispa: 0, bandas: [0, 0, 0, 0, 0, 0, 0, 0] })
    property string onda: ""                     // dos letras por punto: 128 pares, izquierda y derecha
    property string nombre: ""
    property bool muestraNombre: false
    property string verso: ""
    property bool negro: false
    property bool calma: false                   // sin tarjeta gráfica: pocos cuadros por segundo
    property color tinte: "transparent"

    // Lo que ven los shaders.
    property real tiempo: 0
    property real giro: 0
    property real volumen: 0
    property real golpe: 0
    property real chispa: 0
    property vector4d graves: Qt.vector4d(0, 0, 0, 0)
    property vector4d agudos: Qt.vector4d(0, 0, 0, 0)
    property vector4d ondas: Qt.vector4d(1, 1, 1, 1)
    property int cual: 0
    property bool cayo: false
    property real surcos: 0                      // cuántos lleva el disco, con decimales

    // La nitidez se ajusta sola: de 1 (cada punto de la pantalla) a 0.4.
    property real nitidez: calma ? 0.4 : 1
    property real detalle: nitidez > 0.6 ? 1 : 0
    property real lento: 0
    property real bien: 0

    clip: true

    function avanzar(dt) {
        const p = pulso, suave = 1 - Math.exp(-dt / 0.045);
        tiempo += dt;
        volumen += (p.volumen - volumen) * suave;
        giro += dt * (0.035 + 0.16 * volumen);
        const b = p.bandas;
        graves = Qt.vector4d(graves.x + (b[0] - graves.x) * suave, graves.y + (b[1] - graves.y) * suave, graves.z + (b[2] - graves.z) * suave, graves.w + (b[3] - graves.w) * suave);
        agudos = Qt.vector4d(agudos.x + (b[4] - agudos.x) * suave, agudos.y + (b[5] - agudos.y) * suave, agudos.z + (b[6] - agudos.z) * suave, agudos.w + (b[7] - agudos.w) * suave);
        // Los golpes entran de inmediato y se van despacio.
        const nuevo = p.golpe > 0.9 && !cayo;
        cayo = p.golpe > 0.6;
        golpe = Math.max(p.golpe, golpe * Math.exp(-dt / 0.24));
        chispa = Math.max(p.chispa, chispa * Math.exp(-dt / 0.11));
        const o = [ondas.x, ondas.y, ondas.z, ondas.w].map((x) => Math.min(1, x + dt / 1.7));
        if (nuevo) {
            o[cual] = 0;
            cual = (cual + 1) % 4;
        }
        ondas = Qt.vector4d(o[0], o[1], o[2], o[3]);

        const antes = Math.floor(surcos);
        surcos += dt * (1.6 + 5.2 * Math.min(1, volumen * 1.6));
        if (escena === "surcos" && Math.floor(surcos) !== antes) {
            lienzo.grabar(Math.floor(surcos));
        }
        medir(dt);
    }

    function medir(dt) {
        if (calma || dt > 0.25) {
            return;
        }
        lento = Math.max(0, lento + (dt > 1 / 42 ? dt : -dt * 2));
        bien = dt < 1 / 55 ? bien + dt : 0;
        if (lento > 1.5 && nitidez > 0.4) {
            nitidez = Math.max(0.4, nitidez * 0.75);
            lento = 0;
            bien = -40;                          // y no se vuelve a intentar en un buen rato
        } else if (bien > 20 && nitidez < 1) {
            nitidez = Math.min(1, nitidez / 0.85);
            bien = 0;
        }
    }

    FrameAnimation {
        running: telon.visible && !telon.calma
        onTriggered: telon.avanzar(Math.min(0.1, frameTime))
    }
    Timer {
        interval: 150
        repeat: true
        running: telon.visible && telon.calma
        onTriggered: telon.avanzar(0.15)
    }

    // La memoria del vinilo: 48 renglones, uno por surco, que el shader lee como una imagen.
    // Va debajo del fondo: no se ve, pero se sigue dibujando.
    Canvas {
        id: lienzo
        width: 128
        height: 48
        renderTarget: Canvas.Image
        layer.enabled: true
        layer.smooth: true
        property var pendientes: []

        function grabar(numero) {
            pendientes.push([((numero % 48) + 48) % 48, telon.onda, telon.volumen]);
            requestPaint();
        }

        onPaint: {
            const c = getContext("2d");
            for (const [fila, onda, fuerza] of pendientes) {
                for (let x = 0; x < 128; ++x) {
                    const i = onda !== "" ? parseInt(onda.substr(x * 4, 2), 16) : 128, d = onda !== "" ? parseInt(onda.substr(x * 4 + 2, 2), 16) : 128;
                    c.fillStyle = "rgb(" + i + "," + d + "," + Math.round(255 * Math.min(1, 0.12 + fuerza * 1.25)) + ")";
                    c.fillRect(x, fila, 1, 1);
                }
            }
            pendientes = [];
        }
    }

    Rectangle {
        anchors.fill: parent
        color: "#03020A"
    }

    component Visual: Loader {
        id: visual
        required property string cual
        anchors.fill: parent
        active: telon.escena === cual || opacity > 0
        opacity: telon.escena === cual ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 1100; easing.type: Easing.InOutSine } }

        sourceComponent: ShaderEffect {
            property real tiempo: telon.tiempo
            property real giro: telon.giro
            property real volumen: telon.volumen
            property real golpe: telon.golpe
            property real chispa: telon.chispa
            property real proporcion: width / Math.max(1, height)
            property real detalle: telon.detalle
            property vector4d graves: telon.graves
            property vector4d agudos: telon.agudos
            property vector4d ondas: visual.cual === "surcos" ? Qt.vector4d(telon.surcos, 0, 0, 0) : telon.ondas
            property vector4d tinte: Qt.vector4d(telon.tinte.r, telon.tinte.g, telon.tinte.b, telon.tinte.a)
            property var historia: lienzo

            fragmentShader: Qt.resolvedUrl("../shaders/" + visual.cual + ".frag.qsb")
            // Menos puntos y bien repartidos: se nota mucho menos que un visual que se traba.
            layer.enabled: telon.nitidez < 1 || height > 1500
            layer.smooth: true
            layer.textureSize: {
                const k = telon.nitidez * Math.min(1, 1440 / Math.max(1, height));
                return Qt.size(Math.max(16, Math.round(width * k)), Math.max(9, Math.round(height * k)));
            }
        }
    }

    Visual { cual: "galaxia" }
    Visual { cual: "luces" }
    Visual { cual: "surcos" }

    // Quién toca. Entra creciendo apenas, y se queda mientras no haya canción.
    Item {
        anchors.fill: parent
        opacity: telon.muestraNombre && telon.nombre !== "" ? 1 : 0
        visible: opacity > 0
        scale: telon.muestraNombre ? 1 : 0.94
        Behavior on opacity { NumberAnimation { duration: 1400; easing.type: Easing.InOutSine } }
        Behavior on scale { NumberAnimation { duration: 2600; easing.type: Easing.OutCubic } }

        Rectangle {
            anchors.fill: parent
            color: Qt.rgba(0.01, 0.008, 0.04, 0.46)
        }

        Repeater {
            // La sombra, y encima las letras.
            model: 2

            Text {
                required property int index
                anchors.centerIn: parent
                anchors.verticalCenterOffset: index === 0 ? telon.height * 0.008 : 0
                width: telon.width * 0.86
                textFormat: Text.PlainText
                text: telon.nombre
                color: index === 0 ? Qt.rgba(0, 0, 0, 0.55) : "#FFFFFF"
                font.family: Estilo.letraTitulos
                font.weight: Font.Bold
                font.pixelSize: telon.height * 0.135
                font.letterSpacing: telon.height * 0.008
                fontSizeMode: Text.Fit
                minimumPixelSize: 12
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                maximumLineCount: 2
            }
        }
    }

    // El verso que se canta, para que lo cante el público.
    Item {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: parent.height * 0.42
        opacity: telon.verso !== "" && !telon.muestraNombre ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 500 } }

        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.75; color: Qt.rgba(0.01, 0.008, 0.04, 0.80) }
            }
        }

        Text {
            id: letra
            property string ultimo: ""
            anchors.bottom: parent.bottom
            anchors.bottomMargin: telon.height * 0.075
            anchors.horizontalCenter: parent.horizontalCenter
            width: telon.width * 0.88
            textFormat: Text.PlainText
            text: telon.verso !== "" ? telon.verso : ultimo
            onTextChanged: if (telon.verso !== "") { ultimo = telon.verso; entra.restart(); }
            color: "#FFFFFF"
            style: Text.Raised
            styleColor: Qt.rgba(0, 0, 0, 0.6)
            font.family: Estilo.letra
            font.weight: Font.Medium
            font.pixelSize: telon.height * 0.070
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            maximumLineCount: 3
            NumberAnimation on opacity { id: entra; from: 0.15; to: 1; duration: 320; running: false }
        }
    }

    // Fundido a negro.
    Rectangle {
        anchors.fill: parent
        color: "#000000"
        opacity: telon.negro ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 1400; easing.type: Easing.InOutSine } }
    }
}
