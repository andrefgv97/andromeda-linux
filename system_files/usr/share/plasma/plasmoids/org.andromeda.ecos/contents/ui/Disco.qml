/*
    El disco de las fechas: cada surco de luz es una copia, la de hoy en la orilla y las más
    viejas cerca del centro; en violeta las del disco externo y en menta las de este equipo. Se gira con el ratón, con la rueda o con las flechas, y el brazo
    se posa en la fecha elegida. Mientras se copia, gira solo y el brazo escribe en la orilla.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: disco

    property int cuantas: 0            // cuántas copias hay
    property var lugares: []           // «aqui» o «disco» para cada una: las de este equipo van en menta
    property int elegida: -1           // -1: hoy; 0: la copia más nueva; cuantas - 1: la más vieja
    property bool copiando: false
    property real porcentaje: 0
    property bool calma: false
    property bool disponible: true
    property real giro: 0
    property real arrastre: 0          // lo que falta girar para pasar a la copia de al lado
    signal elegir(int cual)

    readonly property real radio: width / 2
    readonly property real paso: 26    // grados que separan una copia de la siguiente

    property bool conTeclado: false    // el aro del foco solo sale si se llegó con el teclado

    activeFocusOnTab: disponible && cuantas > 0
    onActiveFocusChanged: conTeclado = activeFocus && !mano.pressed

    // Del borde hacia adentro. Con muchas copias se aprietan, pero nunca se enciman.
    function radioDe(cual) {
        if (cual < 0) {
            return 0.945;
        }
        return 0.895 - (0.895 - 0.40) * (cuantas < 2 ? 0 : Math.min(1, cual / Math.max(7, cuantas - 1)));
    }

    function ir(cual) {
        const nueva = Math.max(-1, Math.min(cuantas - 1, cual));
        if (nueva !== elegida) {
            elegir(nueva);
        }
    }

    // Girar a la izquierda es ir hacia atrás.
    function girar(grados) {
        giro += grados;
        arrastre += grados;
        while (arrastre <= -paso) {
            arrastre += paso;
            ir(elegida + 1);
        }
        while (arrastre >= paso) {
            arrastre -= paso;
            ir(elegida - 1);
        }
    }

    Keys.onLeftPressed: { giroSuave.to = giro - paso; giroSuave.restart(); ir(elegida + 1); }
    Keys.onRightPressed: { giroSuave.to = giro + paso; giroSuave.restart(); ir(elegida - 1); }
    NumberAnimation { id: giroSuave; target: disco; property: "giro"; duration: disco.calma ? 0 : 240; easing.type: Easing.OutCubic }

    Timer {
        interval: 33
        repeat: true
        running: disco.copiando && !disco.calma && disco.visible
        onTriggered: disco.giro = (disco.giro + 4) % 360
    }

    BorderImage {
        anchors.fill: parent
        anchors.margins: -54
        source: Estilo.imagen("sombra")
        border { left: 72; top: 72; right: 72; bottom: 72 }
        opacity: 0.6
    }

    Image {
        id: vinilo
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/disco.png")
        sourceSize.width: 1200
        mipmap: true
        rotation: disco.giro

        // La etiqueta: la galaxia del escritorio, que gira con el disco.
        Image {
            anchors.centerIn: parent
            width: parent.width * 0.30
            height: width
            source: "file:///usr/share/plasma/wallpapers/org.andromeda.cosmos/contents/images/disco.png"
            sourceSize.width: 360
            mipmap: true
        }
    }

    Repeater {
        model: disco.cuantas

        Rectangle {
            required property int index
            readonly property bool puesta: index === disco.elegida
            readonly property bool cerca: index === disco.senalada
            anchors.centerIn: parent
            width: 2 * disco.radio * disco.radioDe(index)
            height: width
            radius: width / 2
            color: "transparent"
            border.width: puesta ? 3 : cerca ? 2.4 : disco.cuantas > 60 ? 0.8 : 1.4
            border.color: puesta ? "#22D3EE" : cerca ? "#C4B5FD" : disco.lugares[index] === "aqui" ? Qt.rgba(0.45, 0.92, 0.76, disco.cuantas > 60 ? 0.34 : 0.48)
                          : Qt.rgba(0.62, 0.47, 1, disco.cuantas > 60 ? 0.42 : 0.6)
        }
    }

    // Hoy: la orilla. Y, mientras copia, hasta dónde va.
    Rectangle {
        anchors.centerIn: parent
        width: 2 * disco.radio * disco.radioDe(-1)
        height: width
        radius: width / 2
        color: "transparent"
        border.width: disco.elegida < 0 ? 3 : 1.4
        border.color: disco.copiando ? "#F472B6" : disco.elegida < 0 ? "#22D3EE" : Qt.rgba(0.95, 0.45, 0.71, 0.7)

        SequentialAnimation on opacity {
            running: disco.copiando && !disco.calma
            loops: Animation.Infinite
            alwaysRunToEnd: true
            NumberAnimation { to: 0.45; duration: 600 }
            NumberAnimation { to: 1; duration: 600 }
        }
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/disco-luz.png")
        mipmap: true
    }

    // El eje del plato.
    Rectangle {
        anchors.centerIn: parent
        width: 15
        height: 15
        radius: 8
        border.width: 1
        border.color: "#14102E"
        gradient: Gradient {
            GradientStop { position: 0; color: "#FFFFFF" }
            GradientStop { position: 0.5; color: "#A9A3C9" }
            GradientStop { position: 1; color: "#3B3560" }
        }
    }

    property int senalada: -2
    MouseArea {
        id: mano
        anchors.fill: parent
        enabled: disco.disponible && disco.cuantas > 0
        hoverEnabled: true
        cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
        property real angulo: 0
        property real movido: 0

        function polar(m) {
            return [Math.atan2(m.y - height / 2, m.x - width / 2) * 180 / Math.PI, Math.hypot(m.x - width / 2, m.y - height / 2) / disco.radio];
        }

        // La copia cuyo surco queda más cerca de un radio.
        function surco(r) {
            let mejor = -2, distancia = 0.03;
            for (let i = -1; i < disco.cuantas; i += 1) {
                const d = Math.abs(disco.radioDe(i) - r);
                if (d < distancia) {
                    distancia = d;
                    mejor = i;
                }
            }
            return mejor;
        }

        onPressed: (m) => {
            disco.forceActiveFocus();
            disco.conTeclado = false;
            angulo = polar(m)[0];
            movido = 0;
            disco.arrastre = 0;
        }
        onPositionChanged: (m) => {
            const [a, r] = polar(m);
            if (!pressed) {
                disco.senalada = surco(r);
                return;
            }
            let d = a - angulo;
            d = d > 180 ? d - 360 : d < -180 ? d + 360 : d;
            angulo = a;
            movido += Math.abs(d);
            disco.girar(d);
        }
        onReleased: (m) => {
            if (movido < 4) {
                const s = surco(polar(m)[1]);
                if (s > -2) {
                    disco.ir(s);
                }
            }
        }
        onExited: disco.senalada = -2
        onWheel: (r) => {
            if (r.angleDelta.y !== 0) {
                disco.girar(disco.paso * r.angleDelta.y / 120);
            }
        }
    }

    // El brazo, posado sobre la fecha. Gira en su eje, fuera del disco, arriba a la derecha.
    Image {
        id: brazo
        readonly property real e: disco.width / 1090
        readonly property real ejeX: disco.width * 0.985
        readonly property real ejeY: disco.width * 0.055
        readonly property real largo: 668.3 * e
        readonly property real dx: ejeX - disco.radio
        readonly property real dy: disco.radio - ejeY
        readonly property real lejos: Math.hypot(dx, dy)
        readonly property real r: disco.radio * (disco.copiando ? 0.945 : disco.radioDe(disco.elegida))
        readonly property real apertura: Math.acos(Math.max(-1, Math.min(1, (largo * largo + lejos * lejos - r * r) / (2 * largo * lejos)))) * 180 / Math.PI
        readonly property real posado: Math.atan2(dx, dy) * 180 / Math.PI - apertura - 5.64

        width: 300 * e
        height: 920 * e
        x: ejeX - 150 * e
        y: ejeY - 190 * e
        source: Qt.resolvedUrl("../images/brazo.png")
        mipmap: true
        transformOrigin: Item.TopLeft
        transform: Rotation {
            origin.x: 150 * brazo.e
            origin.y: 190 * brazo.e
            angle: disco.cuantas === 0 && !disco.copiando ? brazo.posado - 14 : brazo.posado

            Behavior on angle { NumberAnimation { duration: disco.calma ? 0 : 380; easing.type: Easing.OutBack; easing.overshoot: 0.8 } }
        }
    }

    Rectangle {
        anchors.fill: parent
        radius: width / 2
        visible: disco.activeFocus && disco.conTeclado
        color: "transparent"
        border.width: 2
        border.color: Estilo.cian
    }

    Accessible.role: Accessible.Slider
    Accessible.name: Estilo.t("Fecha", "Date")
    Accessible.onIncreaseAction: ir(elegida - 1)
    Accessible.onDecreaseAction: ir(elegida + 1)
}
