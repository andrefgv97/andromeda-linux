/*
    Un botón de baquelita que se hunde. Con «puesto» se queda abajo, para elegir uno de varios.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: boton

    property string dice: ""
    property string material: "negro"            // «negro» o «ambar»
    property real u: 1
    property real letra: 15
    property bool puesto: false
    property bool elegible: false                // es uno de varios: lleva su foquito
    readonly property bool abajo: toque.pressed || puesto
    readonly property bool encima: toque.containsMouse || activeFocus
    readonly property real k: 0.62 * u
    default property alias contenido: cuerpo.data

    signal tocado()

    implicitWidth: rotulo.implicitWidth + (elegible ? 52 : 40) * u
    implicitHeight: 52 * u

    activeFocusOnTab: true
    Accessible.role: elegible ? Accessible.RadioButton : Accessible.Button
    Accessible.name: dice
    Accessible.checked: puesto
    Accessible.onPressAction: tocado()
    Keys.onReturnPressed: tocado()
    Keys.onEnterPressed: tocado()

    // Las imágenes traen 20 pixeles de margen para la sombra; las esquinas no se estiran.
    component Cara: BorderImage {
        x: -20 * boton.k
        y: -20 * boton.k
        width: boton.width / boton.k + 40
        height: boton.height / boton.k + 40
        scale: boton.k
        transformOrigin: Item.TopLeft
        border { left: 50; right: 50; top: 50; bottom: 50 }
    }
    Cara { source: "imagenes/boton-" + boton.material + ".webp"; visible: !boton.abajo }
    Cara { source: "imagenes/boton-" + boton.material + "-abajo.webp"; visible: boton.abajo }

    Rectangle {
        anchors.fill: parent
        radius: 9 * boton.u
        color: "#ffffff"
        opacity: toque.containsMouse && !boton.abajo ? 0.06 : 0
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: -3 * boton.u
        visible: boton.activeFocus
        radius: 12 * boton.u
        color: "transparent"
        border.width: 2.5
        border.color: boton.material === "ambar" ? "#ffffff" : "#ff9a3d"
    }

    Item {
        id: cuerpo
        anchors.fill: parent
        anchors.topMargin: boton.abajo ? 2 * boton.u : 0
        Rectangle {
            id: foquito
            visible: boton.elegible
            x: 14 * boton.u
            anchors.verticalCenter: parent.verticalCenter
            width: 8 * boton.u
            height: width
            radius: width / 2
            color: boton.puesto ? "#ffb25c" : "#3a2a1c"
            border.width: 1
            border.color: boton.puesto ? "#ffe0b4" : "#1c130c"
        }
        Text {
            id: rotulo
            anchors.centerIn: parent
            anchors.horizontalCenterOffset: boton.elegible ? 7 * boton.u : 0
            text: boton.dice
            color: boton.material === "ambar" ? "#1d1206" : boton.elegible && !boton.puesto ? "#bdb6ac" : "#f1ebe0"
            font.family: "B612"
            font.weight: boton.elegible ? Font.Normal : Font.Bold
            font.pixelSize: Math.round(boton.letra * boton.u)
            textFormat: Text.PlainText
        }
    }

    MouseArea {
        id: toque
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: boton.tocado()
    }
}
