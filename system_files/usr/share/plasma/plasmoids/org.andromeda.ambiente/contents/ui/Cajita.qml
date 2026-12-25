/*
    La música: una cajita de verdad. Mientras más se abre, más fuerte suena; al apagarla se cierra. Si se calla porque
    otra cosa suena, la tapa baja hasta dejar una rendija y el cilindro se detiene.

    Se arrastra la tapa para subir y bajar, y con un toque se abre o se cierra. Los pines del cilindro se dibujan aquí:
    la foto es ortográfica, así que cada uno cae en origen + largo·x + atras·cos(a) + arriba·sen(a). Cada pieza tiene
    los suyos. Las fotos salen de assets/ambiente/modelos/cajita.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo
import "medidas.js" as Medidas

Item {
    id: caja

    property bool encendido: false
    property bool callado: false
    property int volumen: 60
    property bool calma: false
    property bool aLaVista: true
    property string nombre: ""
    property string pieza: ""                    // de qué tema es: cada una tiene sus pines

    signal subido(int volumen)
    signal alternado()

    readonly property var m: Medidas.cajita
    // Cerrada es el 0; el 1 y el 2 van de paso, y del 3 en adelante hay uno por cada 5 %.
    readonly property int meta: !encendido ? 0 : callado ? 1 : 2 + Math.max(1, Math.round(volumen / 5))
    property real abierta: meta
    readonly property int cuadro: Math.max(0, Math.min(m.cuadros - 1, Math.round(abierta)))
    readonly property bool gira: encendido && !callado && aLaVista && !calma
    property real giro: 0
    property real cuerda: gira ? 1 : 0           // arranca y se detiene como si tuviera peso

    implicitWidth: m.ancho
    implicitHeight: m.alto
    activeFocusOnTab: true
    // El aro del foco es para quien navega con el teclado; con el ratón estorba.
    property bool conTeclas: false
    onActiveFocusChanged: conTeclas = activeFocus && !dedo.pressed

    Behavior on abierta {
        enabled: !caja.calma
        NumberAnimation { duration: dedo.arrastra ? 90 : 640; easing.type: dedo.arrastra ? Easing.Linear : Easing.OutCubic }
    }
    Behavior on cuerda {
        enabled: !caja.calma
        NumberAnimation { duration: 1600; easing.type: Easing.InOutQuad }
    }

    Timer {
        running: caja.cuerda > 0 && caja.aLaVista && !caja.calma
        interval: 66
        repeat: true
        onTriggered: caja.giro = (caja.giro + caja.cuerda * interval / 1000 * 2 * Math.PI / 26) % (2 * Math.PI)
    }

    function mover(cuanto) {
        subido(Math.max(5, Math.min(100, Math.round((volumen + cuanto) / 5) * 5)));
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/cajita/" + String(caja.cuadro).padStart(2, "0") + ".webp")
        mipmap: true
    }

    // Los pines: puntitos de acero dorado, en las pistas de los treinta dientes del peine.
    Item {
        id: cilindro
        anchors.fill: parent
        visible: caja.cuadro > 3

        readonly property var pines: {
            let azar = 7;
            for (const letra of caja.pieza) {
                azar = (azar * 31 + letra.charCodeAt(0)) % 2147483647;
            }
            const sale = [];
            for (let i = 0; i < 74; ++i) {
                azar = (azar * 48271) % 2147483647;
                const pista = azar % 30;
                azar = (azar * 48271) % 2147483647;
                // En el tiempo, sobre una cuadrícula de 32 pasos por vuelta: así se ve como música y no como arena.
                sale.push([(pista - 14.5) / 30 * 0.93, (azar % 32) / 32 * 2 * Math.PI]);
            }
            return sale;
        }

        Repeater {
            model: cilindro.pines

            Rectangle {
                required property var modelData
                readonly property real a: modelData[1] - caja.giro
                readonly property real mira: Math.cos(a) * caja.m.mira[0] + Math.sin(a) * caja.m.mira[1]
                readonly property real luz: Math.max(0, Math.min(1, 0.35 + 0.65 * Math.cos(a - 2.1)))

                visible: mira > 0.10
                width: 1.8
                height: 1.8
                radius: 0.9
                antialiasing: true
                x: caja.m.origen[0] + caja.m.largo[0] * modelData[0] + caja.m.atras[0] * Math.cos(a) + caja.m.arriba[0] * Math.sin(a) - 0.9
                y: caja.m.origen[1] + caja.m.largo[1] * modelData[0] + caja.m.atras[1] * Math.cos(a) + caja.m.arriba[1] * Math.sin(a) - 0.9
                color: Qt.rgba(0.30 + 0.70 * luz, 0.17 + 0.78 * luz, 0.04 + 0.66 * luz, 1)
                opacity: Math.min(1, mira * 3)
            }
        }
    }

    MouseArea {
        id: dedo
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        preventStealing: true
        property bool arrastra: false
        property real desde
        property real antes

        onPressed: (p) => {
            caja.forceActiveFocus(Qt.MouseFocusReason);
            caja.conTeclas = false;
            desde = p.y;
            antes = caja.encendido ? caja.volumen : 0;
            arrastra = false;
        }
        onPositionChanged: (p) => {
            if (!pressed) {
                return;
            }
            arrastra = arrastra || Math.abs(p.y - desde) > 5;
            if (arrastra) {
                caja.subido(Math.max(5, Math.min(100, Math.round((antes + (desde - p.y) * 0.72) / 5) * 5)));
            }
        }
        onReleased: {
            if (!arrastra) {
                caja.alternado();
            }
            arrastra = false;
        }
        onWheel: (rueda) => caja.mover(rueda.angleDelta.y > 0 ? 5 : -5)
    }

    Rectangle {
        visible: caja.activeFocus && caja.conTeclas
        anchors.fill: parent
        anchors.margins: 6
        radius: 14
        color: "transparent"
        border.width: 2
        border.color: Estilo.cian
    }

    Keys.onPressed: (tecla) => {
        conTeclas = true;
        const paso = { [Qt.Key_Up]: 5, [Qt.Key_Right]: 5, [Qt.Key_Down]: -5, [Qt.Key_Left]: -5, [Qt.Key_PageUp]: 20, [Qt.Key_PageDown]: -20 }[tecla.key];
        if (paso !== undefined) {
            mover(paso);
            tecla.accepted = true;
        } else if (tecla.key === Qt.Key_Space || tecla.key === Qt.Key_Return || tecla.key === Qt.Key_Enter) {
            alternado();
            tecla.accepted = true;
        }
    }

    Accessible.role: Accessible.Slider
    Accessible.name: Estilo.t("Volumen de la música: ", "Music volume: ") + nombre
    Accessible.description: encendido ? volumen + " %" : Estilo.t("Apagada", "Off")
    Accessible.focusable: true
    Accessible.onIncreaseAction: mover(5)
    Accessible.onDecreaseAction: mover(-5)
    Accessible.onPressAction: alternado()
}
