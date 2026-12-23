/*
    La rueda de tonalidades: gira hasta poner arriba la que está puesta y el aro de latón la
    marca (más adentro si es menor). Por los agujeros pasa la luz: más, mientras más se
    parezca a esa tonalidad lo que está sonando. Un clic en cualquiera la elige; la chinche
    dice que está fija, y quitarla devuelve la rueda al oído.

    También con el teclado: izquierda y derecha van de quinta en quinta; arriba y abajo
    cambian entre la mayor y su relativa menor.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

Item {
    id: rueda

    property int nota: -1                        // 0 = Do … 11 = Si; −1 = todavía no se sabe
    property bool menor: false
    property bool fija: false
    property bool encendida: false
    property var parecido: []                    // [mayores, menores], de 0 a 1 por nota
    property bool calma: false
    property string nombre: ""
    signal elegida(int nota, bool menor)
    signal soltada

    readonly property real radio: 111
    readonly property real alturaMayor: 0.848
    readonly property real alturaMenor: 0.572
    // En el círculo de quintas, cada casilla está siete semitonos arriba de la anterior; la menor
    // comparte casilla con su relativa mayor.
    readonly property int casilla: nota < 0 ? 0 : (7 * (menor ? nota + 3 : nota)) % 12

    width: 252
    height: 252
    activeFocusOnTab: true

    function notaDe(lugar, esMenor) {
        return ((esMenor ? 9 : 0) + 7 * (((lugar % 12) + 12) % 12)) % 12;
    }

    function mover(pasos) {
        elegida(notaDe(casilla + pasos, menor), menor);
    }

    function relativa() {
        elegida(notaDe(casilla, !menor), !menor);
    }

    // Qué tonalidad hay en ese punto: {nota, menor}, o null.
    function enPunto(x, y) {
        const dx = x - width / 2, dy = y - height / 2;
        const r = Math.hypot(dx, dy) / radio;
        if (r > 1 || r < 0.385) {
            return null;
        }
        const lugar = Math.round((Math.atan2(dx, -dy) * 180 / Math.PI - disco.rotation) / 30);
        const esMenor = r < 0.685;
        return { nota: notaDe(lugar, esMenor), menor: esMenor };
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/sombra.png")
    }

    Item {
        id: disco
        anchors.fill: parent
        opacity: rueda.encendida ? 1 : 0.72
        rotation: -30 * rueda.casilla
        Behavior on rotation {
            RotationAnimation {
                direction: RotationAnimation.Shortest
                duration: Kirigami.Units.longDuration < 1 ? 0 : 1100
                easing.type: Easing.OutBack
                easing.overshoot: 0.9
            }
        }

        Image {
            anchors.fill: parent
            source: Qt.resolvedUrl("../images/rueda.png")
            smooth: true
            mipmap: true
        }

        Image {
            anchors.fill: parent
            source: Qt.resolvedUrl("../images/nombres-" + (Estilo.espanol ? "es" : "en") + ".png")
            smooth: true
            mipmap: true
        }

        Repeater {
            model: 24

            Image {
                required property int index
                readonly property bool esMenor: index > 11
                readonly property int suNota: rueda.notaDe(index % 12, esMenor)
                readonly property real angulo: index * Math.PI / 6
                readonly property real altura: (esMenor ? 0.455 : 0.735) * rueda.radio
                readonly property real fuerza: {
                    if (!rueda.encendida) {
                        return 0;
                    }
                    const grupo = rueda.parecido[esMenor ? 1 : 0];
                    if (grupo && !rueda.fija) {
                        return grupo[suNota];
                    }
                    return suNota === rueda.nota && esMenor === rueda.menor ? 0.9 : 0;
                }

                x: disco.width / 2 + altura * Math.sin(angulo) - width / 2
                y: disco.height / 2 - altura * Math.cos(angulo) - height / 2
                width: 40
                height: 40
                source: Qt.resolvedUrl("../images/destello.png")
                opacity: fuerza
                visible: opacity > 0.03
                Behavior on opacity {
                    enabled: !rueda.calma
                    NumberAnimation { duration: 700; easing.type: Easing.InOutSine }
                }
            }
        }
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/luz-fija.png")
    }

    Image {
        anchors.centerIn: parent
        width: 34
        height: 34
        source: Qt.resolvedUrl("../images/remache.png")
    }

    // El aro, en la de arriba.
    Image {
        x: (parent.width - width) / 2
        y: parent.height / 2 - rueda.radio * (rueda.menor ? rueda.alturaMenor : rueda.alturaMayor) - height / 2
        width: 52
        height: 52
        source: Qt.resolvedUrl("../images/aro.png")
        opacity: rueda.nota < 0 ? 0 : 1
        Behavior on y { NumberAnimation { duration: Kirigami.Units.longDuration < 1 ? 0 : 500; easing.type: Easing.InOutCubic } }
        Behavior on opacity { NumberAnimation { duration: 400 } }
    }

    MouseArea {
        id: zona
        anchors.fill: parent
        hoverEnabled: true
        property var debajo: null
        cursorShape: debajo ? Qt.PointingHandCursor : Qt.ArrowCursor
        onPositionChanged: (raton) => debajo = rueda.enPunto(raton.x, raton.y)
        onExited: debajo = null
        onClicked: (raton) => {
            const cual = rueda.enPunto(raton.x, raton.y);
            if (cual) {
                rueda.elegida(cual.nota, cual.menor);
            }
        }
    }

    // La chinche: cae en su lugar al fijar una tonalidad.
    Image {
        x: 182
        y: rueda.fija ? 15 : -4
        width: 40
        height: 46
        source: Qt.resolvedUrl("../images/chinche.png")
        opacity: rueda.fija ? 1 : 0
        visible: opacity > 0
        Behavior on y { NumberAnimation { duration: Kirigami.Units.longDuration < 1 ? 0 : 260; easing.type: Easing.InQuad } }
        Behavior on opacity { NumberAnimation { duration: 160 } }

        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: rueda.soltada()
        }

        Accessible.role: Accessible.Button
        Accessible.name: Estilo.t("Quitar la chinche: volver a reconocerla de oído", "Pull the pin: go back to finding it by ear")
        Accessible.onPressAction: rueda.soltada()
    }

    // El foco del teclado.
    Rectangle {
        anchors.centerIn: parent
        width: 2 * rueda.radio + 8
        height: width
        radius: width / 2
        color: "transparent"
        border.width: 2
        border.color: Estilo.cian
        visible: rueda.activeFocus
    }

    Keys.onLeftPressed: mover(-1)
    Keys.onRightPressed: mover(1)
    Keys.onUpPressed: if (menor) relativa()
    Keys.onDownPressed: if (!menor) relativa()

    Accessible.role: Accessible.Dial
    Accessible.focusable: true
    Accessible.name: Estilo.t("Rueda de tonalidades", "Wheel of keys")
    Accessible.description: nombre
    Accessible.onIncreaseAction: mover(1)
    Accessible.onDecreaseAction: mover(-1)
}
