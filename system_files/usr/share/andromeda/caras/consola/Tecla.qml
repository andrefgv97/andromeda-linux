/*
    Una tecla de hule con luz adentro. Las imágenes traen 24 pixeles de margen para el resplandor.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: tecla

    property string clase: "tecla"               // «tecla» o «acorde», que es más ancha
    property string luz: ""
    property bool puesta: false
    property bool callada: false                 // su canal está en silencio: la luz apenas se ve
    property bool ahora: false                   // la que está sonando
    property bool encima: false
    property bool enfocada: false
    property bool quieta: false
    property string letrero: ""
    property string esquina: ""
    property real letra: 18
    property real u: 1

    readonly property real mx: width * 24 / (clase === "acorde" ? 592 : 128)
    readonly property real my: height * 24 / 220

    component Capa: Image {
        anchors.fill: parent
        anchors.leftMargin: -tecla.mx
        anchors.rightMargin: -tecla.mx
        anchors.topMargin: -tecla.my
        anchors.bottomMargin: -tecla.my
        mipmap: true
    }

    Capa { source: "imagenes/" + tecla.clase + "-apagada.webp" }
    Capa {
        source: "imagenes/" + tecla.clase + "-" + tecla.luz + ".webp"
        opacity: tecla.puesta ? tecla.callada ? 0.32 : 1 : 0
        visible: opacity > 0
        Behavior on opacity { enabled: !tecla.quieta; NumberAnimation { duration: 90 } }
    }
    Capa {
        id: golpe
        source: "imagenes/" + tecla.clase + "-ahora.webp"
        opacity: 0
        visible: opacity > 0
        NumberAnimation { id: seApaga; target: golpe; property: "opacity"; to: 0; duration: tecla.quieta ? 0 : 190; easing.type: Easing.OutQuad }
    }
    onAhoraChanged: {
        if (ahora && puesta && !callada) {
            seApaga.stop();
            golpe.opacity = clase === "acorde" ? 0.42 : 0.85;
        } else {
            seApaga.start();
        }
    }

    Rectangle {
        anchors.fill: parent
        radius: 9 * tecla.u
        color: "#ffffff"
        opacity: (tecla.ahora && (!tecla.puesta || tecla.callada) ? 0.15 : 0) + (tecla.encima ? 0.08 : 0)
        visible: opacity > 0
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: -3 * tecla.u
        visible: tecla.enfocada
        radius: 11 * tecla.u
        color: "transparent"
        border.width: Math.max(2, 2.5 * tecla.u)
        border.color: "#ffffff"
        Rectangle { anchors.fill: parent; anchors.margins: -2; radius: parent.radius + 2; color: "transparent"; border.width: 1.5; border.color: "#141118" }
    }

    Text {
        anchors.centerIn: parent
        text: tecla.letrero
        color: tecla.puesta && !tecla.callada ? "#15110e" : "#8d8995"
        font.family: "B612"
        font.weight: Font.Bold
        font.pixelSize: Math.round(tecla.letra * tecla.u)
        textFormat: Text.PlainText
    }
    Text {
        x: 11 * tecla.u
        y: 7 * tecla.u
        text: tecla.esquina
        color: tecla.puesta && !tecla.callada ? "#15110e" : "#8d8995"
        opacity: 0.62
        font.family: "B612"
        font.pixelSize: Math.round(11.5 * tecla.u)
        textFormat: Text.PlainText
    }
}
