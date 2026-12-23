/*
    Un cable de parcheo con luz adentro. Lleva luz mientras hay señal, y unos destellos la
    recorren de un lado a otro. Si no está puesto, su clavija cuelga con la punta al aire; al
    conectarse, entra de golpe.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Shapes
import org.andromeda.estilo

Item {
    id: cable

    property point desde                         // donde sale el cable de la primera clavija
    property point hasta                         // y donde entra a la segunda
    property real alto: 74                       // cuánto sube el arco
    property bool puesto: true
    property bool sale: true                     // la primera clavija se ve (falso: viene de fuera de la escena)
    property bool luz: false
    property real fuerza: 0                      // de 0 a 1
    property string estado: "bien"
    property bool calma: false
    property color tono: estado === "aviso" ? "#FFC04A" : Estilo.cian
    readonly property real suelto: libre
    property real libre: puesto ? 0 : 1

    signal conectar()

    // La clavija entra con un golpe y sale colgando.
    Behavior on libre {
        enabled: !cable.calma
        SpringAnimation { spring: 5; damping: 0.36; epsilon: 0.002 }
    }

    readonly property real x2: hasta.x - 26 * libre
    readonly property real y2: hasta.y - 30 * libre
    readonly property real giro: 24 * libre
    // Por dónde pasa: sube derecho de cada clavija y se dobla arriba.
    readonly property real c1y: desde.y - (sale ? alto - 12 * libre : 0)
    readonly property real c1x: sale ? desde.x : desde.x + 96
    readonly property real c2x: x2 - 34 * libre
    readonly property real c2y: y2 - alto + 34 * libre

    component Trazo: Shape {
        id: trazo
        property color color
        property real grueso: 2
        property real corre: 0
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: trazo.color
            strokeWidth: trazo.grueso
            fillColor: "transparent"
            capStyle: ShapePath.RoundCap
            startX: cable.desde.x + trazo.corre
            startY: cable.desde.y + trazo.corre
            PathCubic {
                control1X: cable.c1x + trazo.corre
                control1Y: cable.c1y + trazo.corre
                control2X: cable.c2x + trazo.corre
                control2Y: cable.c2y + trazo.corre
                x: cable.x2 + trazo.corre
                y: cable.y2 + trazo.corre
            }
        }
    }

    Trazo { color: Qt.rgba(0, 0, 0, 0.26); grueso: 13; corre: 6 }
    Trazo { color: Qt.rgba(0, 0, 0, 0.42); grueso: 9; corre: 4 }

    // El halo, detrás del forro.
    Item {
        anchors.fill: parent
        opacity: cable.luz ? 0.30 + 0.70 * cable.fuerza : 0
        Behavior on opacity { enabled: !cable.calma; NumberAnimation { duration: 140 } }
        Trazo { color: Qt.alpha(cable.tono, 0.10); grueso: 30 }
        Trazo { color: Qt.alpha(cable.tono, 0.20); grueso: 18 }
    }

    Trazo { color: "#0B0817"; grueso: 9 }
    Trazo { color: "#2B2446"; grueso: 6.4 }
    Trazo { color: Qt.rgba(0.72, 0.66, 1, 0.34); grueso: 1.6; corre: -1.8 }

    // El alma del cable.
    Item {
        anchors.fill: parent
        opacity: cable.luz ? 0.45 + 0.55 * cable.fuerza : 0
        Behavior on opacity { enabled: !cable.calma; NumberAnimation { duration: 140 } }
        Trazo { color: Qt.alpha(cable.tono, 0.85); grueso: 4.2 }
        Trazo { color: Qt.rgba(0.93, 1, 1, 0.9); grueso: 1.5 }
    }

    // Los destellos que lo recorren: tres, repartidos.
    PathInterpolator {
        id: carril
        property real avance: 0
        path: Path {
            startX: cable.desde.x
            startY: cable.desde.y
            PathCubic {
                control1X: cable.c1x; control1Y: cable.c1y
                control2X: cable.c2x; control2Y: cable.c2y
                x: cable.x2; y: cable.y2
            }
        }
    }
    Repeater {
        model: cable.calma ? 0 : 3
        Item {
            id: destello
            required property int index
            property real paso: 0
            opacity: cable.luz ? Math.min(1, cable.fuerza * 1.6) * Math.sin(Math.PI * paso) : 0
            visible: opacity > 0.02
            NumberAnimation on paso { from: 0; to: 1; duration: 1500; loops: Animation.Infinite; running: cable.luz && !cable.calma }
            PathInterpolator {
                id: punto
                path: carril.path
                progress: (destello.paso + destello.index / 3) % 1
            }
            Rectangle { x: punto.x - 8; y: punto.y - 8; width: 16; height: 16; radius: 8; color: Qt.alpha(cable.tono, 0.30) }
            Rectangle { x: punto.x - 3.5; y: punto.y - 3.5; width: 7; height: 7; radius: 3.5; color: "#F4FFFF" }
        }
    }

    // Las clavijas.
    Image {
        visible: cable.sale
        x: cable.desde.x - 13
        y: cable.desde.y - 2
        width: 26
        height: 92
        source: Qt.resolvedUrl("../images/clavija.png")
        mipmap: true
    }
    Item {
        x: cable.x2 - 13
        y: cable.y2 - 2
        width: 26
        height: 92
        rotation: cable.giro
        transformOrigin: Item.Top
        Image { anchors.fill: parent; source: Qt.resolvedUrl("../images/clavija-suelta.png"); mipmap: true; visible: cable.libre > 0.12 }
        Image { anchors.fill: parent; source: Qt.resolvedUrl("../images/clavija.png"); mipmap: true; visible: cable.libre <= 0.12 }

        // Aquí se corta: la clavija suelta se puede tomar.
        Rectangle {
            anchors.centerIn: toma
            width: 62
            height: 62
            radius: 31
            color: "transparent"
            border.width: 2
            border.color: cable.estado === "aviso" ? "#FFC04A" : "#FF6B7A"
            visible: toma.enabled
            SequentialAnimation on scale {
                running: toma.enabled && !cable.calma
                loops: Animation.Infinite
                NumberAnimation { from: 0.72; to: 1.12; duration: 900; easing.type: Easing.OutCubic }
                PauseAnimation { duration: 260 }
            }
            opacity: 1.25 - scale * 0.7
        }
        MouseArea {
            id: toma
            x: -14
            y: 14
            width: 54
            height: 70
            enabled: cable.estado === "mal" || (cable.estado === "aviso" && cable.puesto)
            cursorShape: Qt.PointingHandCursor
            onClicked: cable.conectar()
        }
    }
}
