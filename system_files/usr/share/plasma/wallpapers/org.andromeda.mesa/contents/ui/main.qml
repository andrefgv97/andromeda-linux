/*
    La mesa: el material de cada tema, a tamaño natural, bajo una lámpara que sigue al puntero.

    No hay nada que se mueva solo: la lámpara camina cuando el puntero pasa por el escritorio, y
    al caer la noche su luz se pone más cálida, muy poco a poco. Sin aceleración gráfica (máquinas
    virtuales) la lámpara se queda en su lugar.
    El lino viene del tema «Lino y cuero» de andromedaphantom.com (assets/temas/fondos.py).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Window
import org.kde.plasma.plasmoid

WallpaperItem {
    id: mesa

    readonly property var mesas: ({
        "lino": { "color": "#2C2E33", "dia": 0.03, "noche": 0.085 },
        "metal": { "color": "#33373D", "dia": 0.02, "noche": 0.075 },
        "papel": { "color": "#6B4728", "dia": 0.04, "noche": 0.10 }
    })
    readonly property string material: mesas[configuration.Material] ? configuration.Material : "lino"
    readonly property var esta: mesas[material]
    readonly property bool sigue: configuration.Sigue && !(aceleracion.status === Loader.Ready && aceleracion.item.sinAceleracion)

    // Dónde cae la luz: a seis décimas del camino entre el centro y el puntero, como en el sitio.
    property real luzX: width / 2
    property real luzY: height / 2
    property real tarde: 0

    accentColor: esta.color

    function hora() {
        // 0 de día, 1 de noche; sube entre las 6 y las 9 de la tarde y baja entre las 6 y las 8 de la mañana.
        const d = new Date();
        const h = d.getHours() + d.getMinutes() / 60;
        tarde = !configuration.Noche ? 0 : h >= 12 ? Math.min(1, Math.max(0, (h - 18) / 3)) : 1 - Math.min(1, Math.max(0, (h - 6) / 2));
    }

    Rectangle {
        anchors.fill: parent
        color: mesa.esta.color
    }

    // El material va punto por punto: en pantallas de mucha resolución la fibra también es fina.
    Item {
        anchors.fill: parent
        clip: true

        Image {
            readonly property real densidad: Screen.devicePixelRatio
            width: Math.ceil(parent.width * densidad)
            height: Math.ceil(parent.height * densidad)
            transformOrigin: Item.TopLeft
            scale: 1 / densidad
            source: Qt.resolvedUrl("../images/" + mesa.material + ".jpg")
            fillMode: Image.Tile
            horizontalAlignment: Image.AlignLeft
            verticalAlignment: Image.AlignTop
            smooth: densidad % 1 !== 0
            asynchronous: true
        }

        Image {
            readonly property real lado: mesa.height * 6.4
            width: lado
            height: lado
            x: mesa.luzX - lado / 2
            y: mesa.luzY - lado / 2
            source: Qt.resolvedUrl("../images/" + mesa.material + "-lampara.png")
            smooth: true
            asynchronous: true
        }

        Image {
            readonly property real lado: mesa.height * 2.4
            width: lado
            height: lado
            x: mesa.luzX - lado / 2
            y: mesa.luzY - lado / 2
            source: Qt.resolvedUrl("../images/luz.png")
            opacity: mesa.esta.dia + (mesa.esta.noche - mesa.esta.dia) * mesa.tarde
            smooth: true
            asynchronous: true
        }
    }

    // La zona de íconos está encima de este fondo y se queda con el puntero. Una hoja invisible
    // hasta arriba de la ventana lo ve pasar sin quitárselo a nadie, ni sus clics.
    Item {
        parent: mesa.Window.window ? mesa.Window.window.contentItem : mesa
        anchors.fill: parent
        z: 1000

        HoverHandler {
            enabled: mesa.sigue
            onPointChanged: {
                if (hovered) {
                    mesa.luzX = mesa.width / 2 + (point.position.x - mesa.width / 2) * 0.6;
                    mesa.luzY = mesa.height / 2 + (point.position.y - mesa.height / 2) * 0.6;
                }
            }
        }
    }

    Behavior on luzX {
        enabled: mesa.sigue
        SmoothedAnimation { duration: 900; velocity: -1; easing.type: Easing.OutQuad }
    }
    Behavior on luzY {
        enabled: mesa.sigue
        SmoothedAnimation { duration: 900; velocity: -1; easing.type: Easing.OutQuad }
    }

    onWidthChanged: luzX = width / 2
    onHeightChanged: luzY = height / 2

    Timer {
        interval: 180000
        repeat: true
        running: mesa.configuration.Noche
        triggeredOnStart: true
        onTriggered: mesa.hora()
    }

    // El mismo vigía del fondo de la galaxia. Si no carga, la lámpara sigue funcionando.
    Loader {
        id: aceleracion
        active: mesa.configuration.Sigue
        source: Qt.resolvedUrl("../../../org.andromeda.cosmos/contents/ui/Aceleracion.qml")
    }

    // Los nombres de tus archivos, con la letra del tema.
    Loader {
        source: Qt.resolvedUrl("../../../org.andromeda.cosmos/contents/ui/Letra.qml")
    }
}
