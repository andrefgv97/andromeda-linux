/*
    La perilla de los modos: siete posiciones, cada una con su foco. Se gira arrastrando, con la rueda del ratón, con las
    flechas o con los números del 1 al 7; también se puede tocar el nombre de un modo. La luz de la perilla no se mueve:
    solo giran los dientes y la marca.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo
import "lecturas.js" as Lecturas

FocusScope {
    id: perilla

    property string modo: "normal"
    property bool esperando: false               // ya se giró, el equipo todavía no contesta
    property bool calma: false
    property bool conTeclas: false               // el aro del foco solo sale si se está usando el teclado
    property bool estrenada: false

    signal elegir(string modo)

    readonly property var modos: Lecturas.modos()
    readonly property var nombres: [Estilo.t("NORMAL", "NORMAL"), Estilo.t("ECO", "ECO"), Estilo.t("IA", "AI"), Estilo.t("JUEGOS", "GAMES"), Estilo.t("ESTUDIO", "STUDIO"), "3D", Estilo.t("EQUILIBRIO", "BALANCE")]
    readonly property var luz: ({ normal: "#F4EDDA", eco: "#7CEBA2", ia: "#B79DFF", juegos: "#FF7A5C", estudio: "#FFB957", creacion: "#61F4FB", equilibrio: "#FF9FCC" })
    readonly property int tope: modos.indexOf(modo)
    // Mientras se arrastra, en cuál caería si se suelta ahora.
    readonly property int caeria: Number.isNaN(arrastre) ? -1 : Lecturas.giro(arrastre).tope
    property real arrastre: NaN                  // mientras se arrastra, hacia dónde apunta la mano
    readonly property real angulo: Number.isNaN(arrastre) ? Lecturas.gradosDe(tope) : Lecturas.giro(arrastre).angulo

    width: 344
    height: 200
    activeFocusOnTab: true

    function imagen(nombre) {
        return Qt.resolvedUrl("../images/" + nombre + ".png");
    }

    function tocar() {
        forceActiveFocus();
        conTeclas = false;
    }

    function mover(pasos) {
        const nuevo = Math.max(0, Math.min(modos.length - 1, tope + pasos));
        if (nuevo !== tope) {
            elegir(modos[nuevo]);
        }
    }

    onActiveFocusChanged: {
        conTeclas = activeFocus && estrenada;
        estrenada = estrenada || activeFocus;
    }
    Keys.onPressed: (k) => {
        const paso = { [Qt.Key_Left]: -1, [Qt.Key_Down]: -1, [Qt.Key_Right]: 1, [Qt.Key_Up]: 1 }[k.key];
        if (paso !== undefined) {
            conTeclas = true;
            mover(paso);
            k.accepted = true;
        } else if (k.key >= Qt.Key_1 && k.key <= Qt.Key_7) {
            conTeclas = true;
            elegir(modos[k.key - Qt.Key_1]);
            k.accepted = true;
        }
    }

    Accessible.role: Accessible.Dial
    Accessible.name: Estilo.t("Modo del equipo: ", "Computer mode: ") + nombres[tope].toLowerCase()
    Accessible.description: Estilo.t("Flechas para girar, o los números del 1 al 7", "Arrows to turn, or the numbers 1 to 7")
    Accessible.focusable: true
    Accessible.onIncreaseAction: mover(1)
    Accessible.onDecreaseAction: mover(-1)

    // El centro de la perilla cae en (172, 126) de esta pieza.
    Item {
        id: centro
        x: 172
        y: 126

        Repeater {
            model: [105, 119, 124, 129, 134, 139]
            Rectangle {
                required property real modelData
                width: 1.2; height: 3; radius: 0.6
                x: 76 * Math.sin(rotation * Math.PI / 180) - width / 2
                y: -76 * Math.cos(rotation * Math.PI / 180) - height / 2
                color: "#5CD9D2C2"
                rotation: modelData
            }
        }

        Repeater {
            model: perilla.modos
            Item {
                id: lugar
                required property int index
                required property string modelData
                readonly property real grados: Lecturas.gradosDe(index) * Math.PI / 180
                readonly property bool prendido: perilla.modo === modelData

                // El tablero original lleva los cinco primeros focos estampados.
                Rectangle {
                    visible: lugar.index >= 5
                    x: 76 * Math.sin(lugar.grados) - 6
                    y: -76 * Math.cos(lugar.grados) - 6
                    width: 12; height: 12; radius: 6
                    color: "#241E35"; border.color: "#968CA8"
                    Rectangle {
                        anchors.centerIn: parent
                        width: 7; height: 7; radius: 4
                        color: lugar.prendido ? perilla.luz[lugar.modelData] : "#544F69"
                    }
                }
                Image {
                    x: 76 * Math.sin(lugar.grados) - 28
                    y: -76 * Math.cos(lugar.grados) - 28
                    width: 56
                    height: 56
                    source: lugar.index >= 5 ? Qt.resolvedUrl("../images/foco-" + lugar.modelData + ".svg") : perilla.imagen("foco-" + lugar.modelData)
                    opacity: lugar.prendido ? parpadeo.nivel : perilla.caeria === lugar.index ? 0.6 : toque.containsMouse || toque.pressed ? 0.35 : 0
                    Behavior on opacity { enabled: !perilla.calma && !perilla.esperando; NumberAnimation { duration: 180 } }
                }

                Escrito {
                    id: nombre
                    readonly property real r: 94
                    x: lugar.index === 6 ? 61 : (lugar.index === 2 ? -width / 2 : lugar.index < 2 ? r * Math.sin(lugar.grados) - width : r * Math.sin(lugar.grados))
                    y: lugar.index === 6 ? 61 - height / 2 : lugar.index === 2 ? -91 - height : -r * Math.cos(lugar.grados) - height / 2 - 1
                    text: perilla.nombres[lugar.index]
                    color: lugar.prendido ? perilla.luz[lugar.modelData] : toque.containsMouse || perilla.caeria === lugar.index ? "#F4F0FF" : "#B7B0CC"
                    font.pixelSize: 12
                    font.weight: Font.Bold
                    font.letterSpacing: 0.6
                    Behavior on color { ColorAnimation { duration: perilla.calma ? 0 : 180 } }
                }

                MouseArea {
                    id: toque
                    // Del foco al nombre, con lugar para el dedo.
                    x: Math.min(nombre.x, 76 * Math.sin(lugar.grados) - 12) - 6
                    y: lugar.index === 6 ? 48 : Math.min(nombre.y, -76 * Math.cos(lugar.grados) - 12) - 6
                    width: Math.max(nombre.x + nombre.width, 76 * Math.sin(lugar.grados) + 12) + 6 - x
                    height: lugar.index === 6 ? 27 : lugar.index === 5 ? 48 - y : Math.max(nombre.y + nombre.height, -76 * Math.cos(lugar.grados) + 12) + 6 - y
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        perilla.tocar();
                        perilla.elegir(lugar.modelData);
                    }
                }
            }
        }

        // Mientras el equipo termina de cambiar, su foco late.
        QtObject {
            id: parpadeo
            property real nivel: 1
            property SequentialAnimation late: SequentialAnimation {
                running: perilla.esperando && !perilla.calma
                loops: Animation.Infinite
                onRunningChanged: if (!running) { parpadeo.nivel = 1; }
                NumberAnimation { target: parpadeo; property: "nivel"; to: 0.25; duration: 320; easing.type: Easing.InOutSine }
                NumberAnimation { target: parpadeo; property: "nivel"; to: 1; duration: 320; easing.type: Easing.InOutSine }
            }
        }

        Item {
            id: cuerpo
            x: -60; y: -60; width: 120; height: 120
            property real angulo: perilla.angulo
            Behavior on angulo {
                enabled: !perilla.calma && Number.isNaN(perilla.arrastre)
                SpringAnimation { spring: 6; damping: 0.40; epsilon: 0.1 }
            }
            Image { anchors.fill: parent; source: perilla.imagen("perilla-dientes"); rotation: cuerpo.angulo; antialiasing: true }
            Image { anchors.fill: parent; source: perilla.imagen("perilla-tapa") }
            Image { anchors.fill: parent; source: perilla.imagen("perilla-marca"); rotation: cuerpo.angulo; antialiasing: true }

            Rectangle {
                anchors.fill: parent
                anchors.margins: -3
                radius: width / 2
                color: "transparent"
                border.width: perilla.conTeclas ? 2 : 0
                border.color: Estilo.cian
            }

            MouseArea {
                anchors.fill: parent
                cursorShape: Number.isNaN(perilla.arrastre) ? Qt.OpenHandCursor : Qt.ClosedHandCursor
                preventStealing: true
                property point empezo
                property real acumulado: 0

                function hacia(m) {
                    const g = Math.atan2(m.x - 60, 60 - m.y) * 180 / Math.PI;
                    // Por abajo no hay posiciones: se queda en la última de ese lado.
                    return Math.max(-86, Math.min(150, g));
                }

                onPressed: (m) => {
                    empezo = Qt.point(m.x, m.y);
                    perilla.tocar();
                }
                onPositionChanged: (m) => {
                    if (!Number.isNaN(perilla.arrastre) || Math.hypot(m.x - empezo.x, m.y - empezo.y) > 7) {
                        perilla.arrastre = hacia(m);
                    }
                }
                onReleased: (m) => {
                    if (Number.isNaN(perilla.arrastre)) {
                        // Un clic a la derecha de la perilla avanza una posición; a la izquierda, regresa una.
                        perilla.mover(m.x > width / 2 ? 1 : -1);
                        return;
                    }
                    const cual = perilla.modos[perilla.caeria];
                    perilla.arrastre = NaN;
                    perilla.elegir(cual);
                }
                onCanceled: perilla.arrastre = NaN
                onWheel: (r) => {
                    acumulado += r.angleDelta.y;
                    if (Math.abs(acumulado) >= 120) {
                        perilla.mover(acumulado > 0 ? 1 : -1);
                        acumulado = 0;
                    }
                }
            }
        }
    }
}
