/*
    Un fader acostado: arrastrar, la rueda o las flechas; dos clics lo regresan a como venía.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: fader

    property string nombre: ""
    property real u: 1
    property int valor: 0
    property int fabrica: 0
    property color luz: "#ffffff"
    property color tinta: "#26262c"
    property bool callado: false
    readonly property real corre: width - 46 * u           // lo que camina el botón
    readonly property real aqui: 23 * u + corre * valor / 100

    signal movido(int v)

    height: 42 * u

    function poner(v) {
        v = Math.round(Math.max(0, Math.min(100, v)));
        if (v !== valor) {
            movido(v);
        }
    }

    activeFocusOnTab: true
    Accessible.role: Accessible.Slider
    Accessible.name: nombre + ": " + valor
    Keys.onPressed: (t) => {
        const paso = { [Qt.Key_Up]: 2, [Qt.Key_Right]: 2, [Qt.Key_Down]: -2, [Qt.Key_Left]: -2, [Qt.Key_PageUp]: 10, [Qt.Key_PageDown]: -10 }[t.key];
        if (paso) {
            poner(valor + paso);
            t.accepted = true;
        }
    }

    Repeater {
        model: 11
        Rectangle {
            required property int index
            x: 23 * fader.u + fader.corre * index / 10 - width / 2
            y: (index % 5 ? 4 : 1.5) * fader.u
            width: (index % 5 ? 1.1 : 2) * fader.u
            height: (index % 5 ? 4.5 : 7) * fader.u
            color: fader.tinta
            opacity: 0.8
            antialiasing: true
        }
    }

    // La ranura, con la luz de su canal hasta donde va el botón.
    Rectangle {
        id: ranura
        x: 12 * fader.u
        y: parent.height / 2 - height / 2 + 5 * fader.u
        width: parent.width - 24 * fader.u
        height: 9 * fader.u
        radius: height / 2
        gradient: Gradient {
            GradientStop { position: 0; color: "#050405" }
            GradientStop { position: 1; color: "#1c1a1e" }
        }
        Rectangle { anchors.fill: parent; anchors.bottomMargin: -1; z: -1; radius: parent.radius; color: Qt.rgba(1, 1, 1, 0.28) }
        Rectangle {
            x: 3 * fader.u
            anchors.verticalCenter: parent.verticalCenter
            width: Math.max(0, fader.aqui - 15 * fader.u)
            height: 3 * fader.u
            radius: height / 2
            color: fader.luz
            opacity: fader.callado ? 0.18 : 0.95
        }
    }
    Image {
        // El botón mide 180 de los 255 de la imagen, con su centro en 118, 78.
        readonly property real k: 46 * fader.u / 180
        width: 255 * k
        height: 180 * k
        x: fader.aqui - 118 * k
        y: ranura.y + ranura.height / 2 - 78 * k
        source: "imagenes/fader.webp"
        mipmap: true
        Rectangle {
            visible: fader.activeFocus
            readonly property real k: parent.k
            x: 24 * k
            y: 22 * k
            width: 189 * k
            height: 112 * k
            radius: 14 * k
            color: "transparent"
            border.width: 2
            border.color: "#ff9a3d"
        }
    }

    MouseArea {
        property real agarre: 0
        anchors.fill: parent
        anchors.topMargin: -4 * fader.u
        preventStealing: true
        cursorShape: Qt.PointingHandCursor
        onPressed: (r) => {
            fader.forceActiveFocus(Qt.MouseFocusReason);
            // Si agarras el botón no brinca; si tocas la ranura, va a donde tocaste.
            agarre = Math.abs(r.x - fader.aqui) < 24 * fader.u ? r.x - fader.aqui : 0;
            fader.poner((r.x - agarre - 23 * fader.u) / fader.corre * 100);
        }
        onPositionChanged: (r) => {
            if (pressed) {
                fader.poner((r.x - agarre - 23 * fader.u) / fader.corre * 100);
            }
        }
        onDoubleClicked: fader.poner(fader.fabrica)
        onWheel: (r) => fader.poner(fader.valor + (r.angleDelta.y > 0 ? 2 : -2))
    }
}
