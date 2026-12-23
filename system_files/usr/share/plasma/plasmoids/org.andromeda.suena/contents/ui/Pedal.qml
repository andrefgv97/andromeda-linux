/*
    Un pedal: una estación del camino del sonido. Su foco dice cómo está, la escalera de luces
    dice cuánto suena ahí, y el interruptor lo arregla si ahí se corta (o lo silencia, si no).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

Item {
    id: pedal

    property string tipo: "programa"             // entrada, programa, suyo o equipo
    property var estacion: ({})
    property real fuerza: 0                      // lo que suena aquí ahora mismo, de 0 a 1
    property string icono: ""
    property int cinta: 1
    property bool calma: false
    property bool pide: false                    // aquí se corta y pisarlo lo arregla
    readonly property bool conPerilla: tipo === "suyo" || tipo === "equipo"
    readonly property bool deMetal: tipo === "equipo"
    readonly property color tintaRotulo: tipo === "entrada" ? "#2D1F18" : deMetal ? "#171228" : "#FBF8FF"
    readonly property string estado: estacion.estado || "apagada"
    readonly property bool puedeVolumen: conPerilla && estacion.volumen !== null && estacion.volumen !== undefined

    signal pisar()
    signal girar(real valor)

    width: 186
    height: 288

    function imagen(nombre) {
        return Qt.resolvedUrl("../images/" + nombre + ".png");
    }

    Image { x: -20; y: -20; width: 226; height: 328; source: pedal.imagen("pedal-" + pedal.tipo); mipmap: true }

    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        y: 14
        width: 128
        horizontalAlignment: Text.AlignHCenter
        text: pedal.estacion.rotulo || ""
        color: pedal.tintaRotulo
        font.family: Estilo.letraTitulos
        font.pixelSize: 11
        font.weight: Font.Bold
        font.letterSpacing: 0.6
        fontSizeMode: Text.HorizontalFit
        minimumPixelSize: 8
    }

    // ── El foco ──
    Item {
        x: 93 - 36
        y: 46 - 36
        width: 72
        height: 72
        Image { anchors.fill: parent; source: pedal.imagen("foco-apagado"); mipmap: true }
        Image {
            id: foco
            anchors.fill: parent
            mipmap: true
            source: pedal.imagen(pedal.estado === "mal" ? "foco-rojo" : pedal.estado === "aviso" ? "foco-ambar" : "foco-encendido")
            readonly property bool prende: pedal.estado === "mal" || pedal.estado === "aviso" || (pedal.estado === "bien" && pedal.estacion.luz === true)
            opacity: prende ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 160 } }
            SequentialAnimation {
                running: pedal.estado === "mal" && !pedal.calma
                loops: Animation.Infinite
                NumberAnimation { target: foco; property: "scale"; from: 1; to: 1.14; duration: 480; easing.type: Easing.InOutSine }
                NumberAnimation { target: foco; property: "scale"; from: 1.14; to: 1; duration: 480; easing.type: Easing.InOutSine }
                onStopped: foco.scale = 1
            }
        }
    }

    // ── En medio: la perilla, la mirilla o la aguja ──
    Item {
        id: centro
        x: 93 - 56
        y: 120 - 56
        width: 112
        height: 112

        Image {
            anchors.fill: parent
            source: pedal.imagen(pedal.conPerilla ? "perilla" : pedal.tipo === "entrada" ? "aguja" : "mirilla")
            opacity: pedal.conPerilla && !pedal.puedeVolumen ? 0.75 : 1
            mipmap: true
        }

        // La perilla
        Image {
            visible: pedal.puedeVolumen
            anchors.fill: parent
            source: pedal.imagen("perilla-marca")
            mipmap: true
            rotation: -138 + 276 * Math.max(0, Math.min(1, mando.pressed ? mando.valor : pedal.estacion.volumen || 0))
            Behavior on rotation { enabled: !mando.pressed && !pedal.calma; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        }
        Rectangle {
            anchors.centerIn: parent
            width: 98
            height: 98
            radius: 49
            color: "transparent"
            border.width: 2
            border.color: Estilo.cian
            visible: mando.activeFocus
        }
        MouseArea {
            id: mando
            property real valor: 0
            property real inicio: 0
            property point toque
            anchors.fill: parent
            enabled: pedal.puedeVolumen
            visible: enabled
            activeFocusOnTab: enabled
            cursorShape: Qt.SizeVerCursor
            preventStealing: true

            function mover(cuanto) {
                valor = Math.max(0, Math.min(1, cuanto));
                pedal.girar(valor);
            }
            onPressed: (m) => {
                toque = Qt.point(m.x, m.y);
                inicio = valor = pedal.estacion.volumen || 0;
                forceActiveFocus();
            }
            onPositionChanged: (m) => mover(inicio + ((m.x - toque.x) - (m.y - toque.y)) / 190)
            onWheel: (r) => mover((pedal.estacion.volumen || 0) + (r.angleDelta.y > 0 ? 0.04 : -0.04))
            Keys.onUpPressed: mover((pedal.estacion.volumen || 0) + 0.05)
            Keys.onDownPressed: mover((pedal.estacion.volumen || 0) - 0.05)
            Keys.onRightPressed: mover((pedal.estacion.volumen || 0) + 0.05)
            Keys.onLeftPressed: mover((pedal.estacion.volumen || 0) - 0.05)
            Accessible.role: Accessible.Dial
            Accessible.name: (pedal.estacion.rotulo || "") + " " + (pedal.estacion.nombre || "")
        }

        // La mirilla: el ícono del programa, detrás del vidrio.
        Kirigami.Icon {
            visible: pedal.tipo === "programa" && source !== ""
            anchors.centerIn: parent
            width: 44
            height: 44
            source: pedal.icono
            fallback: "audio-x-generic"
            opacity: pedal.estacion.luz ? 1 : 0.42
            Behavior on opacity { NumberAnimation { duration: 200 } }
        }
        Image { visible: pedal.tipo === "programa"; anchors.fill: parent; source: pedal.imagen("mirilla-vidrio"); mipmap: true }

        // La aguja de la entrada
        Rectangle {
            visible: pedal.tipo === "entrada"
            x: 56 - 0.75
            y: 73 - 42
            width: 1.6
            height: 42
            color: "#1B1024"
            antialiasing: true
            transformOrigin: Item.Bottom
            rotation: -50 + 100 * pedal.fuerza
            Behavior on rotation { enabled: !pedal.calma; SpringAnimation { spring: 3.4; damping: 0.26; epsilon: 0.05 } }
        }
        Image { visible: pedal.tipo === "entrada"; anchors.fill: parent; source: pedal.imagen("aguja-vidrio"); mipmap: true }
        Text {
            visible: pedal.tipo === "entrada"
            anchors.horizontalCenter: parent.horizontalCenter
            y: 80
            text: pedal.estacion.detalle || ""
            color: "#EDE6D4"
            font.family: Estilo.letra
            font.pixelSize: 10
            font.weight: Font.DemiBold
        }
    }

    // ── La escalera de luces ──
    Row {
        x: 33
        y: 185
        spacing: 2.2
        Repeater {
            model: 8
            Rectangle {
                required property int index
                readonly property bool prende: pedal.fuerza * 8 > index + 0.15
                width: 13
                height: 8
                radius: 2
                color: index > 6 ? "#FF5C8A" : index > 4 ? "#B794FF" : Estilo.cian
                opacity: prende ? 1 : 0.10
                Rectangle { anchors.fill: parent; anchors.margins: -2; radius: 4; color: parent.color; opacity: parent.prende ? 0.28 : 0; z: -1 }
                Rectangle { x: 2; y: 1.4; width: 9; height: 2; radius: 1; color: Qt.rgba(1, 1, 1, parent.prende ? 0.75 : 0.0) }
            }
        }
    }

    // ── La cinta con el nombre ──
    Image {
        x: 14
        y: 202
        width: 158
        height: 32
        source: pedal.imagen("cinta-" + pedal.cinta)
        mipmap: true
        rotation: [0, -0.7, 0.6, -0.4][pedal.cinta] || 0
        Text {
            anchors { left: parent.left; right: parent.right; leftMargin: 12; rightMargin: 12; verticalCenter: parent.verticalCenter; verticalCenterOffset: -1 }
            horizontalAlignment: Text.AlignHCenter
            text: pedal.estacion.nombre || ""
            color: "#2A1A12"
            elide: Text.ElideRight
            font.family: Estilo.letra
            font.pixelSize: 14
            font.weight: Font.DemiBold
        }
    }

    // ── El interruptor ──
    Item {
        x: 93 - 32
        y: 258 - 32
        width: 64
        height: 64

        // Un aro que late: pisa aquí.
        Rectangle {
            id: aro
            anchors.centerIn: parent
            width: 60
            height: 60
            radius: 30
            color: "transparent"
            border.width: 3
            border.color: pedal.estado === "aviso" ? "#FFC04A" : "#FF6B7A"
            visible: pedal.pide
            opacity: pedal.calma ? 0.9 : 1.4 - scale
            SequentialAnimation on scale {
                running: pedal.pide && !pedal.calma
                loops: Animation.Infinite
                NumberAnimation { from: 0.72; to: 1.22; duration: 900; easing.type: Easing.OutCubic }
                PauseAnimation { duration: 260 }
            }
        }
        Image { anchors.fill: parent; source: pedal.imagen(pie.pressed ? "pisada-abajo" : "pisada"); mipmap: true }
        Rectangle { anchors.centerIn: parent; width: 50; height: 50; radius: 25; color: "transparent"; border.width: 2; border.color: Estilo.cian; visible: pie.activeFocus }
        MouseArea {
            id: pie
            anchors.fill: parent
            activeFocusOnTab: true
            cursorShape: Qt.PointingHandCursor
            onClicked: pedal.pisar()
            Keys.onSpacePressed: pedal.pisar()
            Keys.onReturnPressed: pedal.pisar()
            Accessible.role: Accessible.Button
            Accessible.name: (pedal.estacion.rotulo || "") + ": " + (pedal.pide ? Estilo.t("arreglar", "fix it") : Estilo.t("silenciar o dar paso", "mute or unmute"))
            Accessible.onPressAction: pedal.pisar()
        }
    }
}
