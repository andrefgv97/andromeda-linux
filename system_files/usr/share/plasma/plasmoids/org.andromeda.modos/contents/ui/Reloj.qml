/*
    El reloj del tablero: una carátula por modo, con su escala, su aguja y su lectura en números.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: reloj

    property string modo: "normal"
    property var lectura: null
    property bool calma: false
    // Al abrirse, la aguja da una vuelta entera y regresa, como al girar la llave.
    property real vuelta: -1

    readonly property bool clara: modo === "estudio"
    readonly property color tinta: clara ? "#241C2C" : modo === "eco" ? "#E4F9EA" : modo === "ia" ? "#EFEAFF" : "#F6EFDC"
    readonly property var escala: lectura ? lectura.escala : modo === "normal" || modo === "juegos" || modo === "estudio" ? [0, 20, 40, 60, 80, 100] : [0, 0, 0, 0, 0]
    readonly property real valor: vuelta >= 0 ? vuelta : lectura ? lectura.valor : 0

    width: 228
    height: 228

    function imagen(nombre) {
        return Qt.resolvedUrl("../images/" + nombre + ".png");
    }

    onModoChanged: {
        anterior.source = actual.source;
        actual.source = imagen("caratula-" + modo);
        if (!calma) {
            cambio.restart();
        }
    }

    // Las dos se ponen a mano: si «actual» siguiera sola al modo, al cambiar ya no se sabría cuál había.
    Component.onCompleted: actual.source = imagen("caratula-" + modo)
    Image { id: anterior; anchors.centerIn: parent; width: 222; height: 222 }
    Image { id: actual; anchors.centerIn: parent; width: 222; height: 222 }
    NumberAnimation { id: cambio; target: actual; property: "opacity"; from: 0; to: 1; duration: 420; easing.type: Easing.InOutQuad }

    component Letrero: Escrito {
        color: reloj.tinta
        font.family: "B612"
        horizontalAlignment: Text.AlignHCenter
        anchors.horizontalCenter: parent.horizontalCenter
        Behavior on color { ColorAnimation { duration: reloj.calma ? 0 : 420 } }
    }

    Repeater {
        model: reloj.escala.length
        Escrito {
            required property int index
            readonly property real angulo: (-135 + 270 * index / (reloj.escala.length - 1)) * Math.PI / 180
            x: 114 + 77 * Math.sin(angulo) - width / 2
            y: 114 - 77 * Math.cos(angulo) - height / 2
            text: reloj.lectura || reloj.escala[index] > 0 ? reloj.escala[index] : ""
            color: reloj.tinta
            font.pixelSize: 13
            font.weight: Font.Bold
        }
    }

    Letrero {
        y: 114 + 45 - height / 2
        text: reloj.lectura ? reloj.lectura.cifra + " " + reloj.lectura.unidad : ""
        font.pixelSize: 17
        font.weight: Font.Bold
    }
    Letrero {
        y: 114 + 65 - height / 2
        text: reloj.lectura ? Estilo.t(reloj.lectura.rotulo[0], reloj.lectura.rotulo[1]) : ""
        font.pixelSize: 9
        font.weight: Font.Bold
        font.letterSpacing: 0.3
    }
    Letrero {
        y: 114 + 79 - height / 2
        text: reloj.lectura ? Estilo.t(reloj.lectura.pie[0], reloj.lectura.pie[1]) : ""
        font.pixelSize: 10
    }

    Item {
        id: giro
        property real angulo: -135 + 270 * Math.max(0, Math.min(1, reloj.valor))
        Behavior on angulo {
            enabled: !reloj.calma && reloj.vuelta < 0
            SpringAnimation { spring: 1.6; damping: 0.24; epsilon: 0.06 }
        }
        anchors.centerIn: parent
        width: 1
        height: 1

        Image {
            x: -15 + 2; y: -103 + 4
            width: 30; height: 128
            source: reloj.imagen("aguja-sombra")
            transform: Rotation { origin.x: 15; origin.y: 103; angle: giro.angulo }
        }
        Image {
            x: -9; y: -103
            width: 18; height: 128
            source: reloj.imagen("aguja")
            antialiasing: true
            transform: Rotation { origin.x: 9; origin.y: 103; angle: giro.angulo }
        }
        Image { x: -32; y: -32; width: 64; height: 64; source: reloj.imagen("aguja-tapa") }
    }

    Image { anchors.fill: parent; source: reloj.imagen("reloj-vidrio") }

    Accessible.role: Accessible.Indicator
    Accessible.name: lectura ? Estilo.t(lectura.rotulo[0], lectura.rotulo[1]).toLowerCase() + ": " + lectura.cifra + " " + lectura.unidad + (Estilo.t(lectura.pie[0], lectura.pie[1]) ? ", " + Estilo.t(lectura.pie[0], lectura.pie[1]) : "") : ""
}
