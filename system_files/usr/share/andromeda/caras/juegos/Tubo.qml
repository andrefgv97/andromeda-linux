/*
    La pantalla de una tele: su programa a través del vidrio, y la luz que echa en la pared.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Window

Item {
    id: tubo

    default property alias programa: adentro.data
    property bool viejo: true                    // el efecto de tele de tubo
    property bool encendida: true
    property bool quieto: false
    property real nieve: 0
    property real brillo: 1
    property real puntos: 118
    property real prende: encendida ? 1 : 0
    property real tiempo: 0                      // el reloj de la nieve y del barrido

    Behavior on prende { enabled: !tubo.quieto; NumberAnimation { duration: 460; easing.type: Easing.OutCubic } }
    Behavior on brillo { enabled: !tubo.quieto; NumberAnimation { duration: 160 } }

    // Con «hideSource» y no con «visible: false»: así lo de adentro puede aparecer y esconderse.
    Item { id: adentro; anchors.fill: parent }
    ShaderEffectSource {
        id: espejo
        visible: false
        sourceItem: adentro
        hideSource: true
        smooth: true
        textureSize: Qt.size(Math.min(1280, Math.ceil(tubo.width * 1.25)), Math.min(960, Math.ceil(tubo.height * 1.25)))
    }
    ShaderEffect {
        anchors.fill: parent
        property var source: espejo
        property real tiempo: tubo.tiempo
        property real nieve: tubo.nieve
        property real prende: tubo.prende
        property real tubo: tubo_.valor
        property real brillo: tubo.brillo
        // Cada renglón y cada trío de colores ocupa pixeles enteros de la pantalla de verdad.
        property real puntos: Math.min(tubo.puntos, height * Screen.devicePixelRatio / 3.2)
        property real triadas: Math.min(tubo.puntos * 1.35, width * Screen.devicePixelRatio / 4)
        fragmentShader: "sombras/pantalla.frag.qsb"
        QtObject { id: tubo_; readonly property real valor: tubo.viejo ? 1 : 0 }
    }
    Image { anchors.fill: parent; source: "imagenes/tubo.webp"; mipmap: true; opacity: tubo.viejo ? 1 : 0.55 }
}
