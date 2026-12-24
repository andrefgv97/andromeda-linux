/*
    Una tele de la pared, con su plaquita en la repisa.

    Las imágenes de los muebles traen 5.4 unidades de ancho: el mueble mide 4 × 2.84, con su centro en
    2.4 unidades desde la izquierda. La pantalla queda detrás, en el hueco.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: tele

    property var canal: ({})
    property string mueble: "nogal"
    property bool portatil: false                // la que lleva antena: su imagen es más alta
    property bool grande: false
    property bool elegida: false
    property real tiempo: 0
    property bool tubo: true
    property bool quieto: false
    property real u: 1
    property real e: 83 * u                      // cuántos pixeles mide una unidad
    property bool encendida: true
    readonly property alias lienzo: programa.lienzo

    signal tocada()
    signal apuntada(real enX, real enY)
    signal opciones()

    Accessible.role: Accessible.Button
    Accessible.name: canal.nombre || ""
    Accessible.focused: elegida
    Accessible.onPressAction: tocada()

    Item {
        id: cuerpo
        anchors.horizontalCenter: parent.horizontalCenter
        width: 4 * tele.e
        height: 2.84 * tele.e
        anchors.bottom: parent.bottom
        transformOrigin: Item.Bottom
        scale: tele.elegida && !tele.grande ? 1.035 : 1
        Behavior on scale { enabled: !tele.quieto; NumberAnimation { duration: 170; easing.type: Easing.OutCubic } }

        // La luz que echa en la pared.
        ShaderEffect {
            anchors.centerIn: parent
            width: parent.width * 1.9
            height: parent.height * 2.0
            property color color: tele.canal.luz || "#a9bfff"
            property real fuerza: (tele.elegida ? 0.62 : 0.30) * (tele.encendida ? 1 : 0)
            Behavior on fuerza { enabled: !tele.quieto; NumberAnimation { duration: 260 } }
            fragmentShader: "sombras/luz.frag.qsb"
        }
        Tubo {
            x: (2 - 0.47 - 1.225) * tele.e
            y: (1.42 - 0.02 - 0.940) * tele.e
            width: 2.45 * tele.e
            height: 1.88 * tele.e
            viejo: tele.tubo
            tiempo: tele.tiempo
            quieto: tele.quieto
            encendida: tele.encendida
            nieve: tele.canal.tipo === "vacio" ? 0.86 : 0
            brillo: tele.elegida ? 1.12 : 0.74
            puntos: tele.grande ? 170 : 96
            Programa { id: programa; anchors.fill: parent; canal: tele.canal; tiempo: tele.quieto ? 0 : tele.tiempo; grande: tele.grande }
        }
        Image {
            readonly property real alto: tele.portatil ? 4.6 : 3.7
            width: 5.4 * tele.e
            height: alto * tele.e
            x: -0.4 * tele.e
            y: parent.height / 2 - (tele.portatil ? 2.46 : 1.55) * tele.e
            source: "imagenes/tele-" + tele.mueble + ".webp"
            mipmap: true
            smooth: true
        }
        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            cursorShape: Qt.PointingHandCursor
            onPositionChanged: (r) => { const p = mapToItem(null, r.x, r.y); tele.apuntada(p.x, p.y); }
            onClicked: (r) => r.button === Qt.RightButton ? tele.opciones() : tele.tocada()
        }
    }
}
