/*
    El canal de la cabina, como en una consola de mezcla: un fader dice cuánto del equipo
    puede usar y las luces de al lado, cuánto está usando. Las de abajo, acostadas, son su memoria.
    «Solo» deja trabajar nada más a esta.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: canal

    property int fuerza: 100                     // de 5 a 100
    property real uso: 0                         // de 0 a 100: lo que usa del procesador
    property real memoria: 0                     // la que usan sus apps, en octetos…
    property real tope: 0                        // …y hasta dónde pueden llegar
    property color tono: Estilo.violeta
    property bool abierta: false
    property bool pausada: false
    property bool solo: false                    // las demás están en pausa por ella
    property bool haySolo: false                 // con una sola cabina no hay a quién pausar
    signal mover(int fuerza)
    signal soltar(int fuerza)
    signal alternarSolo()

    readonly property int vista: mano.pressed ? mano.va : fuerza
    readonly property real arriba: 60
    readonly property real abajo: height - (haySolo ? 124 : 80)
    readonly property real tramo: abajo - arriba

    implicitWidth: 68
    activeFocusOnTab: true

    function lugar(valor) {
        return arriba + (100 - valor) / 95 * tramo;
    }

    BorderImage {
        width: parent.width * 2
        height: parent.height * 2
        scale: 0.5
        transformOrigin: Item.TopLeft
        source: Qt.resolvedUrl("../images/canal.png")
        border { left: 30; right: 30; top: 30; bottom: 30 }
    }

    Repeater {
        model: 2
        Image {
            required property int index
            width: 12
            height: 12
            x: canal.width / 2 - 6
            y: index === 0 ? 8 : canal.height - 19
            rotation: 31 + index * 58
            source: Qt.resolvedUrl("../images/tornillo.png")
            mipmap: true
        }
    }

    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        y: 25
        text: canal.vista + " %"
        color: Qt.rgba(0.93, 0.91, 1, 0.92)
        font.family: Estilo.letra
        font.pixelSize: 13
        font.weight: Font.DemiBold
    }

    // La escala: 100 arriba y 5 abajo.
    Repeater {
        model: [100, 75, 50, 25, 5]
        Item {
            id: marca
            required property int modelData
            y: canal.lugar(modelData)
            Rectangle { x: 8; y: -0.5; width: 31; height: 1; color: Qt.rgba(1, 1, 1, 0.30) }
        }
    }
    Repeater {
        model: [87, 62, 37, 15]
        Rectangle { required property int modelData; x: 13; y: canal.lugar(modelData) - 0.5; width: 21; height: 1; color: Qt.rgba(1, 1, 1, 0.14) }
    }

    BorderImage {
        x: 14.5
        y: canal.arriba - 11
        width: 36
        height: (canal.tramo + 22) * 2
        scale: 0.5
        transformOrigin: Item.TopLeft
        source: Qt.resolvedUrl("../images/ranura.png")
        border { left: 17; right: 17; top: 18; bottom: 18 }
    }

    // Las luces: lo que está usando ahora.
    Rectangle {
        id: luces
        readonly property int cuantas: Math.max(8, Math.floor((height - 4) / 9))
        x: 47
        y: canal.arriba - 9
        width: 12
        height: canal.tramo + 18
        radius: 3
        color: "#06040F"
        border.width: 1
        border.color: Qt.rgba(1, 1, 1, 0.12)

        Column {
            x: 2.5
            y: 3
            Repeater {
                model: luces.cuantas
                Rectangle {
                    required property int index
                    readonly property real parte: 100 * (luces.cuantas - index - 0.5) / luces.cuantas
                    readonly property bool prendida: canal.abierta && !canal.pausada && canal.uso >= parte
                    width: 7
                    height: (luces.height - 6) / luces.cuantas
                    color: "transparent"
                    Rectangle {
                        width: 7
                        height: parent.height - 2
                        radius: 1
                        color: parent.prendida ? (parent.parte > 88 ? "#FF5470" : parent.parte > 70 ? "#FFC24B" : canal.tono) : Qt.rgba(1, 1, 1, 0.075)
                        Behavior on color { ColorAnimation { duration: 180 } }
                    }
                }
            }
        }

        // Hasta dónde puede llegar.
        Rectangle { x: -3; width: 18; height: 2; radius: 1; color: "#FFFFFF"; opacity: 0.75; y: 3 + (luces.height - 6) * (1 - canal.vista / 100) - 1 }
    }

    Image {
        id: perilla
        width: 58
        height: 38
        x: 23.5 - 29
        y: canal.lugar(canal.vista) - 17.5
        source: Qt.resolvedUrl("../images/fader.png")
        opacity: canal.abierta ? 1 : 0.75
        Behavior on y { enabled: !mano.pressed; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }

        Rectangle { anchors.fill: parent; anchors.margins: 1; anchors.bottomMargin: 6; radius: 6; color: "transparent"; border.width: 2; border.color: Estilo.cian; visible: canal.activeFocus }
    }

    MouseArea {
        id: mano
        property int va: 100
        property real agarre: 0
        x: -6
        y: canal.arriba - 22
        width: 52
        height: canal.tramo + 44
        hoverEnabled: true
        preventStealing: true
        cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor

        function donde(yy) {
            const v = 100 - (yy + y - agarre - canal.arriba) / canal.tramo * 95;
            return Math.max(5, Math.min(100, Math.round(v / 5) * 5));
        }
        onPressed: (m) => {
            const centro = canal.lugar(canal.fuerza), aqui = m.y + y;
            agarre = Math.abs(aqui - centro) < 17 ? aqui - centro : 0;
            va = donde(m.y);
            canal.mover(va);
        }
        onPositionChanged: (m) => {
            if (pressed) {
                const nuevo = donde(m.y);
                if (nuevo !== va) {
                    va = nuevo;
                    canal.mover(va);
                }
            }
        }
        onReleased: canal.soltar(va)
        onWheel: (r) => canal.soltar(Math.max(5, Math.min(100, canal.fuerza + (r.angleDelta.y > 0 ? 5 : -5))))
    }

    // Lo que dice el fader, junto a la perilla mientras se mueve.
    Rectangle {
        visible: mano.pressed || mano.containsMouse || canal.activeFocus
        x: -width - 10
        y: perilla.y + 1
        width: dice.contentWidth + 22
        height: dice.contentHeight + 12
        radius: 8
        color: Qt.rgba(0.05, 0.035, 0.14, 0.95)
        border.width: 1
        border.color: Qt.rgba(1, 1, 1, 0.18)
        Text {
            id: dice
            anchors.centerIn: parent
            text: canal.vista >= 100 ? Estilo.t("Sin tope: usa lo que tú\nno estés usando", "No limit: it uses what\nyou are not using")
                : Estilo.t("Hasta " + canal.vista + " % del procesador\ny " + Math.max(5, Math.round(canal.vista * 0.6)) + " cuadros por segundo", "Up to " + canal.vista + "% of the processor\nand " + Math.max(5, Math.round(canal.vista * 0.6)) + " frames per second")
            color: Estilo.texto
            font.family: Estilo.letra
            font.pixelSize: 12
            horizontalAlignment: Text.AlignRight
        }
    }

    // Su memoria: diez luces acostadas. Al llegar a la última, se cierra lo que más gaste ahí adentro.
    Item {
        id: memorias
        readonly property real parte: canal.tope > 0 ? canal.memoria / canal.tope : 0
        x: 8
        y: canal.height - (canal.haySolo ? 96 : 52)
        width: canal.width - 16
        height: 28

        function gigas(octetos) {
            return (octetos / 1073741824).toLocaleString(Qt.locale(), "f", octetos < 10 * 1073741824 ? 1 : 0);
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Estilo.t("Memoria", "Memory")
            color: Qt.rgba(0.93, 0.91, 1, 0.78)
            font.family: Estilo.letra
            font.pixelSize: 11
        }
        Rectangle {
            y: 16
            width: parent.width
            height: 11
            radius: 3
            color: "#06040F"
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, 0.12)
            Row {
                anchors.centerIn: parent
                spacing: 1.4
                Repeater {
                    model: 10
                    Rectangle {
                        required property int index
                        width: (memorias.width - 6) / 10 - 1.4
                        height: 6
                        radius: 1
                        color: canal.abierta && memorias.parte > index / 10 + 0.02 ? (index > 8 ? "#FF5470" : index > 6 ? "#FFC24B" : canal.tono) : Qt.rgba(1, 1, 1, 0.075)
                        Behavior on color { ColorAnimation { duration: 180 } }
                    }
                }
            }
        }
        MouseArea { id: encima; anchors.fill: parent; anchors.margins: -4; hoverEnabled: true; acceptedButtons: Qt.NoButton }
        Rectangle {
            visible: encima.containsMouse && canal.tope > 0
            anchors { right: parent.left; rightMargin: 18; verticalCenter: parent.verticalCenter }
            width: cuanta.contentWidth + 22
            height: cuanta.contentHeight + 12
            radius: 8
            color: Qt.rgba(0.05, 0.035, 0.14, 0.95)
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, 0.18)
            Text {
                id: cuanta
                anchors.centerIn: parent
                text: Estilo.t("Usa %1 de %2 GB.\nSi se pasa, se cierra lo que\nmás gaste ahí adentro", "Using %1 of %2 GB.\nIf it goes over, whatever uses\nthe most in there is closed").arg(memorias.gigas(canal.memoria)).arg(memorias.gigas(canal.tope))
                color: Estilo.texto
                font.family: Estilo.letra
                font.pixelSize: 12
                horizontalAlignment: Text.AlignRight
            }
        }
        Accessible.role: Accessible.ProgressBar
        Accessible.name: Estilo.t("Memoria que usa", "Memory in use")
        Accessible.description: canal.tope > 0 ? Estilo.t("%1 de %2 GB", "%1 of %2 GB").arg(memorias.gigas(canal.memoria)).arg(memorias.gigas(canal.tope)) : ""
    }

    // Solo.
    Rectangle {
        id: botonSolo
        visible: canal.haySolo
        x: (canal.width - width) / 2
        y: canal.height - 60
        width: 44
        height: 28
        radius: 6
        opacity: canal.abierta ? 1 : 0.45
        color: canal.solo ? "#FFC24B" : "#241E44"
        border.width: 1
        border.color: canal.solo ? "#FFE7B0" : Qt.rgba(1, 1, 1, 0.22)
        gradient: Gradient {
            GradientStop { position: 0; color: canal.solo ? "#FFD98A" : "#4B4378" }
            GradientStop { position: 1; color: canal.solo ? "#F0A52A" : "#2A2350" }
        }
        scale: tocaSolo.pressed ? 0.96 : 1
        activeFocusOnTab: canal.abierta
        Rectangle { anchors.fill: parent; anchors.margins: -3; radius: 8; color: "transparent"; border.width: 2; border.color: Estilo.cian; visible: botonSolo.activeFocus }
        Text { anchors.centerIn: parent; text: "Solo"; color: canal.solo ? "#2A1A00" : "#E9E5FF"; font.family: Estilo.letra; font.pixelSize: 12; font.weight: Font.DemiBold }
        MouseArea { id: tocaSolo; anchors.fill: parent; anchors.margins: -4; hoverEnabled: true; enabled: canal.abierta; cursorShape: Qt.PointingHandCursor; onClicked: canal.alternarSolo() }
        Keys.onSpacePressed: canal.alternarSolo()
        Keys.onReturnPressed: canal.alternarSolo()
        Accessible.role: Accessible.CheckBox
        Accessible.name: Estilo.t("Solo: las demás cabinas esperan", "Solo: the other booths wait")
        Accessible.checked: canal.solo
        Accessible.onPressAction: canal.alternarSolo()
    }

    Keys.onUpPressed: soltar(Math.min(100, fuerza + 5))
    Keys.onDownPressed: soltar(Math.max(5, fuerza - 5))
    Accessible.role: Accessible.Slider
    Accessible.name: Estilo.t("Cuánto del equipo puede usar", "How much of the computer it can use")
    Accessible.description: vista + " %"
    Accessible.onIncreaseAction: soltar(Math.min(100, fuerza + 5))
    Accessible.onDecreaseAction: soltar(Math.max(5, fuerza - 5))
}
