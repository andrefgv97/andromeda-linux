/*
    Una placa atornillada encima de la consola, para lo que se pregunta o se elige. Se quita con Esc
    o tocando fuera.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

FocusScope {
    id: placa

    property real u: 1
    property string titulo: ""
    property real ancho: 620
    property bool abierta: false
    property bool quieta: false
    default property alias contenido: lugar.data

    signal cerrada()

    function cerrar() {
        abierta = false;
        cerrada();
    }

    anchors.fill: parent
    visible: fondo.opacity > 0
    z: 50
    onAbiertaChanged: {
        if (abierta) {
            forceActiveFocus();
        }
    }

    Rectangle {
        id: fondo
        anchors.fill: parent
        color: "#0a0608"
        opacity: placa.abierta ? 0.55 : 0
        Behavior on opacity { enabled: !placa.quieta; NumberAnimation { duration: 160 } }
    }
    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.AllButtons
        onClicked: placa.cerrar()
        onWheel: () => {}
    }

    Item {
        id: metal
        width: Math.min(placa.ancho * placa.u, parent.width - 40)
        height: lugar.childrenRect.height + 128 * placa.u
        anchors.centerIn: parent
        opacity: placa.abierta ? 1 : 0
        scale: placa.abierta ? 1 : 0.965
        Behavior on opacity { enabled: !placa.quieta; NumberAnimation { duration: 150 } }
        Behavior on scale { enabled: !placa.quieta; NumberAnimation { duration: 210; easing.type: Easing.OutBack } }
        Accessible.role: Accessible.Dialog
        Accessible.name: placa.titulo

        MouseArea { anchors.fill: parent; hoverEnabled: true }
        BorderImage { anchors.fill: parent; anchors.margins: -64; source: "imagenes/sombra.webp"; border { left: 80; right: 80; top: 80; bottom: 80 } }
        Image { anchors.fill: parent; source: "imagenes/panel-negro.webp"; fillMode: Image.PreserveAspectCrop; mipmap: true }
        // El canto: la luz lo agarra arriba y a la izquierda.
        Rectangle { anchors.fill: parent; color: "transparent"; border.width: Math.max(1, 1.4 * placa.u); border.color: Qt.rgba(1, 1, 1, 0.20) }
        Rectangle { anchors { left: parent.left; right: parent.right; top: parent.top } height: Math.max(1, 1.6 * placa.u); color: Qt.rgba(1, 1, 1, 0.42) }
        Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: Math.max(1, 1.8 * placa.u); color: Qt.rgba(0, 0, 0, 0.75) }

        Repeater {
            model: 4
            Image {
                required property int index
                width: 25 * placa.u
                height: width
                x: index % 2 ? metal.width - width - 11 * placa.u : 11 * placa.u
                y: index > 1 ? metal.height - height - 11 * placa.u : 11 * placa.u
                source: "imagenes/tornillo-" + [2, 0, 3, 1][index] + ".webp"
                mipmap: true
            }
        }

        Text {
            x: 48 * placa.u
            y: 34 * placa.u
            width: parent.width - 2 * x
            text: placa.titulo
            color: "#f1ebe0"
            font.family: "Michroma"
            font.pixelSize: Math.round(20 * placa.u)
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: 12
            textFormat: Text.PlainText
        }
        Item {
            id: lugar
            x: 48 * placa.u
            y: 80 * placa.u
            width: parent.width - 2 * x
            height: childrenRect.height
        }
    }
}
