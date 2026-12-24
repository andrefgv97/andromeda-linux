/*
    El Cubo en chiquito. Con el ratón encima va dando vueltas de una cara a la otra; sin él, descansa.
    Lo dibuja shaders/cubito.frag (assets/cubo/sombras/cubito).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Window
import org.kde.kirigami as Kirigami

ShaderEffect {
    id: cubito

    property var caras: []                       // [{ id, luz }], en su lugar
    property bool despierto: false
    property real giro: -0.52
    property real alza: 0.36
    property real prendido: despierto ? 1 : 0
    readonly property vector2d medida: Qt.vector2d(width * Screen.devicePixelRatio, height * Screen.devicePixelRatio)
    readonly property vector4d c0: de(0)
    readonly property vector4d c1: de(1)
    readonly property vector4d c2: de(2)
    readonly property vector4d c3: de(3)
    readonly property vector4d c4: de(4)
    readonly property vector4d c5: de(5)

    function de(i) {
        const cara = caras[i], luz = cara ? Qt.color(cara.luz) : Qt.color("#8b5cf6");
        // Las seis de siempre; 6, un escritorio propio; 7, un lienzo sin estrenar.
        const cual = cara ? ["escritorio", "consola", "torre", "fantasma", "papel", "juegos"].indexOf(cara.id) : 0;
        return Qt.vector4d(luz.r, luz.g, luz.b, cual >= 0 ? cual : cara.id === "" ? 7 : 6);
    }

    fragmentShader: Qt.resolvedUrl("../shaders/cubito.frag.qsb")

    Behavior on giro { NumberAnimation { duration: Math.max(1, Kirigami.Units.longDuration * 3.4); easing.type: Easing.InOutBack; easing.overshoot: 1.1 } }
    Behavior on prendido { NumberAnimation { duration: Kirigami.Units.longDuration } }
    Timer {
        interval: 1350
        running: cubito.despierto && Kirigami.Units.longDuration > 1
        repeat: true
        triggeredOnStart: true
        onTriggered: cubito.giro -= Math.PI / 2
    }
}
