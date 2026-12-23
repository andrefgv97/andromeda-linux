/*
    El agujero negro. Lo dibuja un shader que sigue cada rayo de luz mientras la gravedad lo
    dobla (assets/agujero/agujero.frag); aquí se decide qué tan encendido está y qué va cayendo.

      brillo     cuánto se ha tragado hoy, de 0 a 1
      encendido  si no, está dormido: solo se ve cómo dobla las estrellas de atrás
      pausado    el disco se enfría y nada cae
      tragar(n)  suelta el objeto n (ver assets/agujero/objetos.py) y lo deja caer en espiral

    Donde el procesador dibuja todo («calma») se queda en una imagen fija de lo mismo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: hoyo

    property bool encendido: false
    property bool pausado: false
    property real brillo: 0.5
    property bool calma: false
    property bool corre: visible                 // quien lo pone lo detiene cuando no se ve
    property point centro: Qt.point(width / 2, height / 2)
    property real escala: 32                     // puntos por radio del agujero
    property real altura: 0.21                   // ángulo desde el que se mira
    property real vuelta: 0
    property real ladeo: -0.14
    property real esquina: 0
    property int cuadros: 30                     // por segundo
    readonly property bool cayendo: objetos.length > 0
    signal trago(int cual)                       // acaba de cruzar el borde

    // Lo que ve el shader.
    property real tiempo: 7
    property real prende: 0
    property real frio: pausado ? 1 : 0
    property real luz: brillo
    property real chispazo: 0
    property var objetos: []
    property var fila: []
    property real ultimo: -9
    property real nitidez: 1
    property real lento: 0

    Behavior on frio { NumberAnimation { duration: hoyo.calma ? 0 : 1600; easing.type: Easing.InOutSine } }
    Behavior on luz { NumberAnimation { duration: hoyo.calma ? 0 : 1800; easing.type: Easing.InOutSine } }

    property bool listo: false
    onEncendidoChanged: encender()
    Component.onCompleted: { encender(); listo = true; }

    // Al abrirse ya está como debe; después, se enciende y se apaga despacio.
    function encender() {
        enciende.stop();
        if (calma || !listo) {
            prende = encendido ? 1 : 0;
            return;
        }
        enciende.to = encendido ? 1 : 0;
        enciende.duration = encendido ? 2600 : 1500;
        enciende.start();
    }
    NumberAnimation { id: enciende; target: hoyo; property: "prende"; easing.type: Easing.InOutCubic }

    function tragar(cual) {
        if (calma || !encendido || pausado || fila.length > 7) {
            return;
        }
        fila.push(cual);
    }

    // ── La caída, en radios del agujero ──
    function nace(cual) {
        const azar = Math.random;
        return {
            cual: cual, edad: 0, dura: 8.4 + 1.6 * azar(),
            r0: 15.5 + 2.5 * azar(), fi: -0.15 + 0.5 * azar(),
            sube: 1.3 + 1.6 * azar(), giro: (azar() - 0.5) * 0.7, voltea: 0.25 + 0.4 * azar(), fase: azar() * 6.28,
            ancho: cual === 2 || cual === 5 ? 4.0 : 3.5
        };
    }

    // Primero se deja llevar; mientras más cerca, más rápido da vueltas.
    function mover(o, dt) {
        o.r = 1 + (o.r0 - 1) * (Math.exp(-2.4 * Math.min(1, o.edad / o.dura)) - 0.0907) / 0.9093;
        o.fi += dt * 7.4 / Math.pow(Math.max(o.r, 1.5), 1.18);
    }

    function norma(v) {
        const l = Math.hypot(v[0], v[1], v[2]) || 1;
        return [v[0] / l, v[1] / l, v[2] / l];
    }
    function cruz(a, b) {
        return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    }

    // Dónde está, hacia dónde mira y cuánto se ha estirado, en la forma que pide el shader.
    function matriz(o) {
        const r = o.r, c = Math.cos(o.fi), s = Math.sin(o.fi);
        const p = [r * c, o.sube * Math.pow(r / o.r0, 1.3), r * s];
        const ca = Math.cos(altura), camara = [30 * Math.sin(vuelta) * ca, 30 * Math.sin(altura), -30 * Math.cos(vuelta) * ca];
        const alOjo = norma([camara[0] - p[0], camara[1] - p[1], camara[2] - p[2]]);
        // Lejos flota de frente, meciéndose; cerca, la marea lo alinea con el agujero y lo estira.
        const t = o.edad * o.voltea + o.fase, rueda = o.giro + 0.16 * Math.sin(t * 1.7);
        const der = norma(cruz([0, 1, 0], alOjo)), arr = cruz(alOjo, der);
        let ancho = [0, 1, 2].map((i) => -der[i] * Math.cos(rueda) + arr[i] * Math.sin(rueda) + alOjo[i] * 0.42 * Math.sin(t));
        const marea = Math.max(0, Math.min(1, (6.2 - r) / 3.6));
        const radial = norma(p), lado = ancho[0] * radial[0] + ancho[1] * radial[1] + ancho[2] * radial[2] < 0 ? -1 : 1;
        ancho = norma(ancho.map((v, i) => v * (1 - marea) + radial[i] * lado * marea));
        let alto = cruz(ancho, alOjo);
        if (Math.hypot(alto[0], alto[1], alto[2]) < 0.35) {
            alto = arr;
        }
        alto = norma(alto);
        const estira = 1 + 4.2 * Math.pow(2.2 / Math.max(r, 1.2), 3), largo = o.ancho * Math.sqrt(estira), grueso = o.ancho * 0.625 / estira;
        const pasa = Math.min(1, o.edad / 0.7) * Math.max(0, Math.min(1, (r - 1.02) / 0.30)), rojo = Math.max(0, Math.min(1, (4.4 - r) / 3.2));
        return Qt.matrix4x4(p[0], p[1], p[2], pasa, ancho[0] / largo, ancho[1] / largo, ancho[2] / largo, rojo,
                            alto[0] / grueso, alto[1] / grueso, alto[2] / grueso, o.cual, 0, 0, 0, 1);
    }

    function avanzar(dt) {
        tiempo += dt;
        chispazo *= Math.exp(-dt / 0.45);
        if (fila.length > 0 && objetos.length < 5 && tiempo - ultimo > 0.65) {
            objetos.push(nace(fila.shift()));
            ultimo = tiempo;
        }
        if (objetos.length > 0) {
            const quedan = [];
            for (const o of objetos) {
                o.edad += dt;
                mover(o, dt);
                if (o.r > 1.04) {
                    quedan.push(o);
                } else {
                    chispazo = Math.min(1, chispazo + 0.55);
                    trago(o.cual);
                }
            }
            objetos = quedan;
        }
    }

    readonly property matrix4x4 nada: Qt.matrix4x4(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)

    Timer {
        property real antes: 0
        interval: 1000 / hoyo.cuadros
        repeat: true
        running: hoyo.corre && hoyo.visible && !hoyo.calma && !cortina.visible
        onRunningChanged: antes = 0
        onTriggered: {
            const ahora = Date.now(), dt = antes ? Math.min(0.12, (ahora - antes) / 1000) : interval / 1000;
            antes = ahora;
            hoyo.avanzar(dt);
            // Si la tarjeta gráfica no alcanza, menos puntos: se nota menos que verlo trabarse.
            hoyo.lento = dt > 2.1 * interval / 1000 ? hoyo.lento + 1 : Math.max(0, hoyo.lento - 0.5);
            if (hoyo.lento > 12 && hoyo.nitidez > 0.45) {
                hoyo.nitidez = Math.max(0.45, hoyo.nitidez * 0.8);
                hoyo.lento = 0;
            }
        }
    }

    Image { id: fotoCielo; source: hoyo.calma ? "" : Qt.resolvedUrl("../images/cielo.webp"); visible: false; mipmap: true }
    Image { id: fotoGas; source: hoyo.calma ? "" : Qt.resolvedUrl("../images/gas.webp"); visible: false }
    Image { id: fotoCaidos; source: hoyo.calma ? "" : Qt.resolvedUrl("../images/caidos-" + (Estilo.espanol ? "es" : "en") + ".webp"); visible: false }

    Loader {
        anchors.fill: parent
        active: !hoyo.calma
        sourceComponent: ShaderEffect {
            fragmentShader: Qt.resolvedUrl("../shaders/agujero.frag.qsb")
            property real tiempo: hoyo.tiempo
            property real brillo: Math.min(1.15, hoyo.luz * hoyo.prende + 0.16 * hoyo.chispazo)
            property real prende: hoyo.prende
            property real frio: hoyo.frio
            property real cuantos: hoyo.objetos.length
            property real esquina: hoyo.esquina
            property real finura: hoyo.nitidez > 0.7 ? 1 : 0.4
            property vector2d medida: Qt.vector2d(width, height)
            property vector2d centro: Qt.vector2d(hoyo.centro.x, hoyo.centro.y)
            property real escala: hoyo.escala
            property real altura: hoyo.altura
            property real vuelta: hoyo.vuelta
            property real ladeo: hoyo.ladeo
            property matrix4x4 a0: hoyo.objetos.length > 0 ? hoyo.matriz(hoyo.objetos[0]) : hoyo.nada
            property matrix4x4 a1: hoyo.objetos.length > 1 ? hoyo.matriz(hoyo.objetos[1]) : hoyo.nada
            property matrix4x4 a2: hoyo.objetos.length > 2 ? hoyo.matriz(hoyo.objetos[2]) : hoyo.nada
            property matrix4x4 a3: hoyo.objetos.length > 3 ? hoyo.matriz(hoyo.objetos[3]) : hoyo.nada
            property matrix4x4 a4: hoyo.objetos.length > 4 ? hoyo.matriz(hoyo.objetos[4]) : hoyo.nada
            property variant cielo: fotoCielo
            property variant gas: fotoGas
            property variant caidos: fotoCaidos

            layer.enabled: hoyo.nitidez < 1
            layer.smooth: true
            layer.textureSize: Qt.size(Math.max(16, Math.round(width * hoyo.nitidez)), Math.max(16, Math.round(height * hoyo.nitidez)))
        }
    }

    // La imagen fija: el mismo agujero, retratado. El centro y la escala son los de la foto.
    readonly property string estampa: !encendido ? "dormido" : pausado ? "pausado" : "encendido"

    Item {
        id: cortina
        anchors.fill: parent
        visible: hoyo.calma
        clip: true

        Image {
            readonly property real k: hoyo.escala / 32
            visible: hoyo.esquina === 0
            x: hoyo.centro.x - 800 * k
            y: hoyo.centro.y - 500 * k
            width: 1600 * k
            height: 1000 * k
            source: hoyo.calma && visible ? Qt.resolvedUrl("../images/quieto-" + hoyo.estampa + ".webp") : ""
        }

        // Con esquinas redondas hay que recortarla, y sin tarjeta gráfica solo un lienzo sabe.
        Canvas {
            id: recorte
            anchors.fill: parent
            visible: hoyo.calma && hoyo.esquina > 0
            readonly property url foto: visible ? Qt.resolvedUrl("../images/quieto-" + hoyo.estampa + ".webp") : ""
            onFotoChanged: if (String(foto) !== "") { loadImage(foto); requestPaint(); }
            onAvailableChanged: if (available && String(foto) !== "") { loadImage(foto); }
            onImageLoaded: requestPaint()
            onPaint: {
                const c = getContext("2d"), k = hoyo.escala / 32;
                c.reset();
                if (!isImageLoaded(foto)) {
                    return;
                }
                c.beginPath();
                c.roundedRect(0, 0, width, height, hoyo.esquina, hoyo.esquina);
                c.clip();
                c.drawImage(foto, hoyo.centro.x - 800 * k, hoyo.centro.y - 500 * k, 1600 * k, 1000 * k);
            }
        }
    }
}
