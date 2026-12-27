/*
    Un monitor chico: una cabina de un vistazo. Al tocarlo pasa al grande, y se le puede soltar una tira.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: chico

    required property QtObject luz
    property var cabina: null                    // null: aquí cabe una más
    property var tira: null                      // la que tiene en vuelo
    property bool elegida: false
    property bool invita: false
    property bool encima: false                  // traes una tira justo aquí
    property bool quieto: false
    property bool abriendo: false
    property vector2d donde: Qt.vector2d(x, y)
    readonly property real k: 0.46               // de su imagen
    readonly property bool agarra: dedo.containsMouse || activeFocus
    property alias foto: vidrio.foto
    signal tocado()
    signal pideFoto()

    activeFocusOnTab: true

    Pieza {
        anchors.fill: parent
        cual: "monitor"
        luz: chico.luz
        donde: chico.donde
        escala: chico.k
        corte: Qt.vector4d(48 * chico.k, 48 * chico.k, 48 * chico.k, 74 * chico.k)
        sombra: 0.5
    }

    Pantalla {
        id: vidrio
        anchors { fill: parent; leftMargin: 38 * chico.k; rightMargin: 38 * chico.k; topMargin: 38 * chico.k; bottomMargin: 62 * chico.k }
        cabina: chico.cabina
        quieto: chico.quieto
        abriendo: chico.abriendo
        visible: chico.cabina !== null
        onPideFoto: chico.pideFoto()
    }
    Rectangle { anchors.fill: vidrio; visible: chico.cabina === null; color: "#0a1011"
        Text { anchors { centerIn: parent; verticalCenterOffset: -7 } text: "+"; color: chico.agarra ? "#ffffff" : "#8fb3a4"; font { family: "B612"; pixelSize: 34 } }
        Text { anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 10 } text: Estilo.t("Otra cabina", "Another booth"); color: chico.agarra ? "#ffffff" : "#8fb3a4"; font { family: "B612"; pixelSize: 12 } }
    }

    // Su nombre, en cinta de rotular del color de la cabina.
    Rectangle {
        id: cinta
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 6 }
        visible: chico.cabina !== null
        width: Math.min(letras.implicitWidth + 14, parent.width - 30)
        height: 17
        radius: 1.5
        gradient: Gradient {
            GradientStop { position: 0; color: chico.cabina ? Qt.lighter(chico.luz.tinta(chico.cabina.tono), 1.16) : "transparent" }
            GradientStop { position: 0.3; color: chico.cabina ? chico.luz.tinta(chico.cabina.tono) : "transparent" }
            GradientStop { position: 1; color: chico.cabina ? Qt.darker(chico.luz.tinta(chico.cabina.tono), 1.18) : "transparent" }
        }
        Text {
            id: letras
            anchors.centerIn: parent
            width: Math.min(implicitWidth, parent.width - 10)
            elide: Text.ElideRight
            text: chico.cabina ? chico.cabina.titulo.toUpperCase() : ""
            textFormat: Text.PlainText
            color: "#0d1412"
            font { family: "B612"; pixelSize: 11; bold: true; letterSpacing: 0.5 }
        }
    }

    // Su foco: apagado si está cerrada, amarillo si te necesita, ámbar en pausa, verde si trabaja.
    Rectangle {
        x: 13
        anchors.verticalCenter: cinta.verticalCenter
        width: 9
        height: 9
        radius: 4.5
        visible: chico.cabina !== null
        color: !vidrio.abierta ? "#26302d" : vidrio.estado.mano ? "#fff04a" : vidrio.enPausa ? "#ffb52e" : chico.tira ? "#46f0a0" : "#2c6b50"
        border { width: 1; color: "#80000000" }
    }

    Rectangle {
        anchors { fill: parent; margins: chico.encima ? -4 : -2 }
        visible: chico.elegida || chico.invita || chico.activeFocus
        radius: 11
        color: chico.encima ? Qt.alpha(chico.cabina ? chico.cabina.tono : "#ffffff", 0.25) : "transparent"
        border { width: chico.encima ? 4 : 2; color: chico.activeFocus ? "#ffffff" : chico.cabina ? chico.cabina.tono : "#ffffff" }
        opacity: chico.invita && !chico.encima ? 0.75 : 1
    }

    MouseArea { id: dedo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: chico.tocado() }
    Keys.onReturnPressed: tocado()
    Keys.onSpacePressed: tocado()
    Accessible.role: Accessible.Button
    Accessible.name: cabina ? cabina.titulo : Estilo.t("Otra cabina", "Another booth")
    Accessible.onPressAction: tocado()
}
