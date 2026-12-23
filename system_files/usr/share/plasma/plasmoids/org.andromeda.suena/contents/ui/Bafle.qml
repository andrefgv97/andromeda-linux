/*
    El bafle: la última estación. El cono empuja con lo que suena y Sudo, que está detrás, se
    asoma apenas mientras no hay sonido y sube a bailar cuando la luz por fin llega.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: bafle

    property var estacion: ({})
    property real fuerza: 0
    property bool luz: false
    property bool calma: false
    readonly property string estado: estacion.estado || "apagada"
    property real golpe: 0                       // qué tanto brinca ahora mismo
    property real media: 0

    width: 212
    height: 260

    // Un golpe es un nivel que sube de pronto por encima de lo que venía sonando.
    onFuerzaChanged: {
        if (luz && !calma && fuerza > media + 0.07 && !brinco.running) {
            brinco.alto = Math.min(1, 0.45 + (fuerza - media) * 3);
            brinco.restart();
        }
        media += (fuerza - media) * 0.18;
    }

    SequentialAnimation {
        id: brinco
        property real alto: 1
        property int veces: 0
        onStarted: veces += 1
        NumberAnimation { target: bafle; property: "golpe"; to: brinco.alto; duration: 80; easing.type: Easing.OutQuad }
        NumberAnimation { target: bafle; property: "golpe"; to: 0; duration: 210; easing.type: Easing.OutBounce }
    }

    // ── Sudo, detrás ──
    Item {
        id: sudo
        readonly property bool baila: bafle.luz && bafle.fuerza > 0.02 || descanso.running
        x: 34
        width: 150
        height: 184.6
        y: (baila ? -171 : -87) - 9 * bafle.golpe
        rotation: bafle.golpe * (brinco.veces % 2 ? 3.2 : -3.2)
        transformOrigin: Item.Bottom
        Behavior on y { enabled: !bafle.calma && !brinco.running; NumberAnimation { duration: 460; easing.type: Easing.OutBack } }
        onBailaChanged: if (baila) { salto.restart(); }
        NumberAnimation { id: salto; target: sudo; property: "scale"; from: 0.94; to: 1; duration: 420; easing.type: Easing.OutElastic }
        Image { anchors.fill: parent; source: Qt.resolvedUrl("../images/sudo.png"); mipmap: true }

        // Las notas flotan solo mientras suena.
        Repeater {
            model: bafle.calma ? 0 : 2
            Image {
                id: nota
                required property int index
                property real sube: 0
                source: Qt.resolvedUrl("../images/nota-" + (index + 1) + ".png")
                width: index ? 12 : 10
                height: index ? 16 : 13
                x: (index ? 126 : 14) + 5 * Math.sin(sube * 6.28)
                y: 38 - 46 * sube
                opacity: sudo.baila ? Math.sin(Math.PI * sube) : 0
                NumberAnimation on sube { from: 0; to: 1; duration: 1900 + 500 * nota.index; loops: Animation.Infinite; running: sudo.baila }
            }
        }
    }

    // Entre un golpe y otro no se esconde: espera un momento.
    Timer { id: descanso; interval: 1800; running: false }
    Connections {
        target: bafle
        function onFuerzaChanged() {
            if (bafle.luz && bafle.fuerza > 0.05) {
                descanso.restart();
            }
        }
        function onLuzChanged() {
            if (!bafle.luz) {
                descanso.stop();
            }
        }
    }
    // ── El altavoz, detrás de la tela ──
    Rectangle { x: 14; y: 14; width: 184; height: 170; color: "#05030C" }
    Image {
        x: 106 - 82
        y: 104 - 82
        width: 164
        height: 164
        source: Qt.resolvedUrl("../images/cono.png")
        mipmap: true
        scale: 1 + (bafle.luz && !bafle.calma ? 0.045 * bafle.fuerza : 0)
        Behavior on scale { enabled: !bafle.calma; NumberAnimation { duration: 50 } }
    }
    Image {
        x: 106 - 82
        y: 104 - 82
        width: 164
        height: 164
        source: Qt.resolvedUrl("../images/cono-luz.png")
        mipmap: true
        opacity: bafle.luz ? 0.25 + 0.75 * bafle.fuerza : 0
        Behavior on opacity { enabled: !bafle.calma; NumberAnimation { duration: 90 } }
    }
    Image { x: -20; y: -20; width: 252; height: 300; source: Qt.resolvedUrl("../images/bafle.png"); mipmap: true }

    // Un foco chico en la esquina de la boca, como la luz de encendido de un amplificador.
    Item {
        x: 176 - 36
        y: 168 - 36
        width: 72
        height: 72
        scale: 0.62
        Image { anchors.fill: parent; source: Qt.resolvedUrl("../images/foco-apagado.png"); mipmap: true }
        Image {
            anchors.fill: parent
            mipmap: true
            source: Qt.resolvedUrl("../images/foco-" + (bafle.estado === "mal" ? "rojo" : bafle.estado === "aviso" ? "ambar" : "encendido") + ".png")
            opacity: bafle.estado === "mal" || bafle.luz ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 160 } }
        }
    }

    // La placa con el nombre.
    Item {
        x: 28
        y: 200
        width: 156
        height: 42
        Column {
            anchors.centerIn: parent
            width: 122
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: bafle.estacion.rotulo || ""
                color: "#4A4468"
                font.family: Estilo.letraTitulos
                font.pixelSize: 8
                font.weight: Font.Bold
                font.letterSpacing: 1
            }
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: bafle.estacion.nombre || ""
                color: "#1B1530"
                elide: Text.ElideRight
                font.family: Estilo.letra
                font.pixelSize: 14
                font.weight: Font.Bold
            }
        }
    }
}
