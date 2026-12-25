/*
    El ambiente: medio nautilo en su pie. El sonido entra por la boca y el volumen es hasta dónde llega la luz: con
    poco se enciende solo la sala; con todo, llega a las cámaras más chiquitas del centro.

    Se arrastra por la espiral para subir y bajar. Tocar la boca lo enciende o lo apaga. Con el teclado, las flechas
    y Espacio. Las fotos salen de assets/ambiente/modelos/caracol.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo
import "medidas.js" as Medidas

Item {
    id: concha

    property bool encendido: false
    property bool callado: false
    property int volumen: 60
    property bool calma: false                   // sin movimiento
    property bool aLaVista: true
    property string nombre: ""

    signal subido(int volumen)
    signal alternado()

    readonly property var partes: Medidas.caracol.piezas
    readonly property int camaras: Medidas.caracol.centros.length
    // Cuántas cámaras alcanza la luz, de la boca hacia adentro.
    readonly property int hasta: !encendido || callado ? 0 : Math.ceil(volumen / 100 * camaras)
    property real aliento: 1

    implicitWidth: Medidas.caracol.ancho
    implicitHeight: Medidas.caracol.alto
    activeFocusOnTab: true
    // El aro del foco es para quien navega con el teclado; con el ratón estorba.
    property bool conTeclas: false
    onActiveFocusChanged: conTeclas = activeFocus && !dedo.pressed

    // La luz respira, despacio. A quince cuadros por segundo no se nota la diferencia y cuesta la cuarta parte.
    Timer {
        property real paso: 0

        running: concha.aLaVista && concha.encendido && !concha.callado && !concha.calma
        interval: 66
        repeat: true
        onTriggered: {
            paso += interval / 1000;
            concha.aliento = 0.93 + 0.07 * Math.cos(paso * 2 * Math.PI / 5.2);
        }
    }

    function enElPunto(x, y) {
        // La cámara más cercana al dedo; las de adentro son más chicas y pesan distinto.
        let mejor = 0;
        let cerca = 1e9;
        const c = Medidas.caracol.centros;
        for (let i = 0; i < c.length; ++i) {
            const lado = Math.max(partes[i + 1][2], partes[i + 1][3]);
            const d = Math.hypot(x - c[i][0], y - c[i][1]) / Math.pow(lado, 0.6);
            if (d < cerca) {
                cerca = d;
                mejor = i;
            }
        }
        return mejor;
    }

    function enLaBoca(x, y) {
        const p = Medidas.caracol.boca;
        let dentro = false;
        for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
            if ((p[i][1] > y) !== (p[j][1] > y) && x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]) {
                dentro = !dentro;
            }
        }
        return dentro;
    }

    function mover(cuanto) {
        subido(Math.max(5, Math.min(100, Math.round((volumen + cuanto) / 5) * 5)));
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/resplandor.webp")
        smooth: true
        opacity: (concha.encendido ? concha.callado ? 0.10 : 0.16 + 0.44 * concha.volumen / 100 : 0) * concha.aliento
        visible: opacity > 0.004
        Behavior on opacity { enabled: concha.aliento === 1; NumberAnimation { duration: 420 } }
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/caracol.webp")
        mipmap: true
    }

    Repeater {
        model: concha.partes.length

        Image {
            id: parte
            required property int index
            readonly property var lugar: concha.partes[index]
            readonly property bool prendida: index === 0 ? concha.encendido : index <= concha.hasta
            property real luz: prendida ? index === 0 && concha.callado ? 0.34 : 1 : 0

            x: lugar[0]
            y: lugar[1]
            width: lugar[2]
            height: lugar[3]
            source: Qt.resolvedUrl("../images/luz/" + String(index).padStart(2, "0") + ".webp")
            mipmap: true
            opacity: luz * concha.aliento
            visible: opacity > 0.004

            // La luz avanza de cámara en cámara; al apagarse se recoge por donde vino.
            Behavior on luz {
                enabled: !concha.calma
                SequentialAnimation {
                    PauseAnimation { duration: parte.prendida ? parte.index * 24 : (concha.camaras - parte.index) * 12 }
                    NumberAnimation { duration: 240; easing.type: Easing.OutCubic }
                }
            }
        }
    }

    MouseArea {
        id: dedo
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        preventStealing: true
        property bool enBoca: false
        property bool movio: false
        property point desde

        onPressed: (m) => {
            concha.forceActiveFocus(Qt.MouseFocusReason);
            concha.conTeclas = false;
            desde = Qt.point(m.x, m.y);
            movio = false;
            enBoca = concha.enLaBoca(m.x, m.y);
            if (!enBoca) {
                concha.subido((concha.enElPunto(m.x, m.y) + 1) * 100 / concha.camaras);
            }
        }
        onPositionChanged: (m) => {
            if (!pressed) {
                return;
            }
            movio = movio || Math.hypot(m.x - desde.x, m.y - desde.y) > 6;
            if (movio) {
                concha.subido(concha.enLaBoca(m.x, m.y) ? 5 : (concha.enElPunto(m.x, m.y) + 1) * 100 / concha.camaras);
            }
        }
        onReleased: {
            if (enBoca && !movio) {
                concha.alternado();
            }
        }
        onWheel: (rueda) => concha.mover(rueda.angleDelta.y > 0 ? 5 : -5)
    }

    // El foco del teclado: un aro alrededor de la base.
    Rectangle {
        visible: concha.activeFocus && concha.conTeclas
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
    Accessible.name: Estilo.t("Volumen del ambiente: ", "Ambience volume: ") + nombre
    Accessible.description: encendido ? volumen + " %" : Estilo.t("Apagado", "Off")
    Accessible.focusable: true
    Accessible.onIncreaseAction: mover(5)
    Accessible.onDecreaseAction: mover(-5)
    Accessible.onPressAction: alternado()
}
