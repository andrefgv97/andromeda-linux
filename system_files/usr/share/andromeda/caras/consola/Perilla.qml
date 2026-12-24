/*
    Una perilla: se arrastra hacia arriba o a la derecha, con la rueda o con las flechas; dos clics
    la regresan a como venía. La imagen no gira, solo su raya: así la luz se queda en su lugar.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: perilla

    property string nombre: ""
    property string unidad: ""                   // para el lector de pantalla
    property real u: 1
    property int menos: 0
    property int mas: 100
    property int valor: 0
    property int fabrica: 0
    property color tinta: "#26262c"
    property color relieve: "transparent"
    property bool late: false                    // el foquito del tempo
    readonly property bool encima: toque.containsMouse || activeFocus
    readonly property real angulo: -138 + 276 * (valor - menos) / (mas - menos)

    signal movida(int v)
    signal tocada()                              // un toque sin arrastrar

    width: 96 * u
    height: 117 * u

    function poner(v) {
        v = Math.round(Math.max(menos, Math.min(mas, v)));
        if (v !== valor) {
            movida(v);
        }
    }

    activeFocusOnTab: true
    Accessible.role: Accessible.Dial
    Accessible.name: nombre + ": " + valor + " " + unidad
    Keys.onPressed: (t) => {
        const paso = { [Qt.Key_Up]: 1, [Qt.Key_Right]: 1, [Qt.Key_Down]: -1, [Qt.Key_Left]: -1, [Qt.Key_PageUp]: 10, [Qt.Key_PageDown]: -10 }[t.key];
        if (paso) {
            poner(valor + paso);
            t.accepted = true;
        }
    }

    // Las rayitas del panel.
    Repeater {
        model: 11
        Item {
            required property int index
            x: disco.x + disco.width / 2
            y: disco.y + disco.height / 2
            rotation: -138 + index * 27.6
            Rectangle {
                x: -width / 2
                y: -46 * perilla.u
                width: (parent.index % 5 ? 1.2 : 2.2) * perilla.u
                height: (parent.index % 5 ? 5 : 7) * perilla.u
                color: perilla.tinta
                opacity: 0.85
                antialiasing: true
            }
        }
    }

    Item {
        id: disco
        width: 74 * perilla.u
        height: width
        x: (parent.width - width) / 2
        y: 12 * perilla.u
        // El centro de la perilla está en 180, 177 de los 390 de la imagen; mide 292.
        Image {
            readonly property real k: parent.width / 292
            width: 390 * k
            height: width
            x: parent.width / 2 - 180 * k
            y: parent.height / 2 - 177 * k
            source: "imagenes/perilla.webp"
            mipmap: true
        }
        Item {
            anchors.centerIn: parent
            rotation: perilla.angulo
            Rectangle {
                x: -width / 2
                y: -27 * perilla.u
                width: 4.4 * perilla.u
                height: 16 * perilla.u
                radius: width / 2
                color: "#1a1613"
                antialiasing: true
            }
        }
        Rectangle {
            anchors.fill: parent
            anchors.margins: -2 * perilla.u
            radius: width / 2
            visible: perilla.activeFocus
            color: "transparent"
            border.width: 2.5
            border.color: "#ff9a3d"
        }
        MouseArea {
            id: toque
            property real desdeX
            property real desdeY
            property real antes
            property bool movio: false
            anchors.fill: parent
            anchors.margins: -8 * perilla.u
            hoverEnabled: true
            preventStealing: true
            cursorShape: Qt.PointingHandCursor
            onPressed: (r) => {
                perilla.forceActiveFocus(Qt.MouseFocusReason);
                desdeX = r.x;
                desdeY = r.y;
                antes = perilla.valor;
                movio = false;
            }
            onPositionChanged: (r) => {
                if (!pressed) {
                    return;
                }
                const cuanto = (r.x - desdeX) - (r.y - desdeY);
                movio = movio || Math.abs(cuanto) > 4 * perilla.u;
                if (movio) {
                    perilla.poner(antes + cuanto * (perilla.mas - perilla.menos) / (190 * perilla.u));
                }
            }
            onReleased: {
                if (!movio) {
                    perilla.tocada();
                }
            }
            onDoubleClicked: perilla.poner(perilla.fabrica)
            onWheel: (r) => perilla.poner(perilla.valor + (r.angleDelta.y > 0 ? 1 : -1) * (perilla.mas > 100 ? 1 : 2))
        }
    }

    Row {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        spacing: 6 * perilla.u
        Rectangle {
            visible: perilla.late !== undefined && perilla.unidad === "ppm"
            width: 7 * perilla.u
            height: width
            radius: width / 2
            anchors.verticalCenter: parent.verticalCenter
            color: perilla.late ? "#ff5a36" : "#4a201a"
            border.width: 1
            border.color: "#2a1512"
        }
        Text {
            text: perilla.nombre
            color: perilla.tinta
            style: perilla.relieve.a > 0 ? Text.Raised : Text.Normal
            styleColor: perilla.relieve
            font.family: "B612"
            font.pixelSize: Math.round(14 * perilla.u)
            textFormat: Text.PlainText
        }
        Text {
            text: perilla.valor
            color: perilla.tinta
            style: perilla.relieve.a > 0 ? Text.Raised : Text.Normal
            styleColor: perilla.relieve
            font.family: "B612"
            font.weight: Font.Bold
            font.pixelSize: Math.round(14 * perilla.u)
        }
    }
}
