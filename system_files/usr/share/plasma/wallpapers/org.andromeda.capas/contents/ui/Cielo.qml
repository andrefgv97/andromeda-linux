/*
    El cielo de Mercury: sus estrellas y, en medio, el sigilo de Alchemia Arcana.

    Las estrellas titilan despacio y el sigilo se ladea hacia el puntero, como una medalla colgada.
    El dibujo del sigilo está sacado de frente y de los dos lados: al ladearse pasa de uno a otro y al
    oro le cambia el brillo. Dónde va cada cosa lo dice cielos.js, que escribe assets/temas/cielos.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: cielo

    required property var datos
    property real px: 0                 // dónde está el puntero, de −1 a 1 desde el centro
    property real py: 0
    property bool titilan: false        // si las estrellas titilan…
    property bool vivo: false           // …y si ahora corre su reloj

    readonly property real escala: Math.max(width / 1440, height / 810)
    // El fondo se recorta para llenar la pantalla: aquí empieza y esto mide.
    readonly property real ancho: Math.max(width, height * 16 / 9)
    readonly property real alto: Math.max(height, width * 9 / 16)
    property real reloj: 0

    // De 0 a 1 y de regreso en catorce segundos, con entrada y salida suaves.
    function vaiven(fase) {
        const t = (reloj / 7 + fase) % 2;
        const u = t < 1 ? t : 2 - t;
        return u * u * (3 - 2 * u);
    }

    Timer {
        interval: 100
        repeat: true
        running: cielo.vivo
        onTriggered: cielo.reloj = (cielo.reloj + 0.1) % 14
    }

    Repeater {
        model: cielo.datos.estrellas

        Image {
            required property var modelData

            width: modelData.lado * cielo.escala
            height: width
            x: (cielo.width - cielo.ancho) / 2 + modelData.x * cielo.ancho - width / 2 - cielo.px * modelData.hondo * cielo.width
            y: (cielo.height - cielo.alto) / 2 + modelData.y * cielo.alto - height / 2 - cielo.py * modelData.hondo * cielo.width
            source: Qt.resolvedUrl("../images/cielo-" + modelData.dibujo + ".webp")
            asynchronous: true
            smooth: true
            opacity: modelData.op * (modelData.titila && cielo.titilan ? 0.25 + 0.75 * cielo.vaiven(modelData.fase) : 1)
        }
    }

    Item {
        id: sigilo

        readonly property var este: cielo.datos.sigilo
        readonly property real vuelta: Math.min(1, Math.abs(cielo.px))

        width: este.lado * cielo.alto
        height: width
        x: (cielo.width - cielo.ancho) / 2 + este.x * cielo.ancho - width / 2 - cielo.px * 0.012 * cielo.width
        y: (cielo.height - cielo.alto) / 2 + este.y * cielo.alto - height / 2 - cielo.py * 0.012 * cielo.width

        // Mira hacia el puntero: hasta doce grados.
        transform: Rotation {
            origin.x: sigilo.width / 2
            origin.y: sigilo.height / 2
            axis { x: -cielo.py; y: cielo.px; z: 0 }
            angle: 12 * Math.min(1, Math.hypot(cielo.px, cielo.py))
        }

        Image {
            anchors.fill: parent
            source: Qt.resolvedUrl("../images/sigilo-frente.webp")
            asynchronous: true
            smooth: true
            mipmap: true
            opacity: sigilo.este.op * (1 - sigilo.vuelta)
        }
        Image {
            anchors.fill: parent
            source: Qt.resolvedUrl("../images/sigilo-izquierda.webp")
            asynchronous: true
            smooth: true
            mipmap: true
            opacity: cielo.px < 0 ? sigilo.este.op * sigilo.vuelta : 0
            visible: opacity > 0
        }
        Image {
            anchors.fill: parent
            source: Qt.resolvedUrl("../images/sigilo-derecha.webp")
            asynchronous: true
            smooth: true
            mipmap: true
            opacity: cielo.px > 0 ? sigilo.este.op * sigilo.vuelta : 0
            visible: opacity > 0
        }

        // La piedra respira.
        Image {
            anchors.centerIn: parent
            width: parent.width * sigilo.este.piedra
            height: width
            source: Qt.resolvedUrl("../images/cielo-brasa.webp")
            asynchronous: true
            smooth: true
            opacity: sigilo.este.brasa * (cielo.titilan ? 0.55 + 0.90 * cielo.vaiven(0) : 1)
        }
    }
}
