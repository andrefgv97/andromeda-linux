/*
    El agujero en el escritorio: brilla según lo que se ha tragado hoy. Se queda quieto y solo se
    mueve cuando se está tragando algo o cuando le pasas el puntero. Un clic abre la ventana.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

MouseArea {
    id: widget

    required property var agujero
    property bool sinAceleracion: false
    readonly property bool calma: Kirigami.Units.longDuration < 1 || GraphicsInfo.api === GraphicsInfo.Software || sinAceleracion
    readonly property real k: Math.min(width, height) / 224
    property int antes: -1

    hoverEnabled: true
    cursorShape: Qt.PointingHandCursor
    activeFocusOnTab: true
    onClicked: agujero.abrirVentana()
    Keys.onReturnPressed: agujero.abrirVentana()
    Keys.onSpacePressed: agujero.abrirVentana()
    Accessible.role: Accessible.Button
    Accessible.name: agujero.toolTipMainText + ". " + agujero.toolTipSubText
    Accessible.onPressAction: agujero.abrirVentana()

    Component.onCompleted: antes = agujero.tragadas

    Connections {
        target: widget.agujero
        // De una en una hasta tres: con más, en un widget no se entiende nada.
        function onTragadasChanged() {
            const nuevas = Math.min(3, widget.agujero.tragadas - widget.antes);
            widget.antes = widget.agujero.tragadas;
            for (let i = 0; i < nuevas; ++i) {
                hoyo.tragar(Math.floor(Math.random() * 4));
            }
            if (nuevas > 0) {
                despierto.restart();
            }
        }
    }
    Timer { id: despierto; interval: 14000 }
    Ordenes { Component.onCompleted: correr("/usr/libexec/andromeda-aceleracion-grafica", (salida) => { widget.sinAceleracion = salida === "no"; }) }

    BorderImage {
        // La sombra cae por fuera, sobre todo hacia abajo.
        anchors.fill: parent
        anchors.margins: -48
        source: Estilo.imagen("sombra")
        border { left: 72; top: 72; right: 72; bottom: 72 }
    }

    Hoyo {
        id: hoyo
        anchors.fill: parent
        esquina: 22
        encendido: widget.agujero.encendido
        pausado: widget.agujero.pausado
        brillo: widget.agujero.brillo
        calma: widget.calma
        corre: despierto.running || cayendo || widget.containsMouse || prende > 0 && prende < 1 || frio > 0 && frio < 1
        cuadros: 24
        centro: Qt.point(width * 0.5, height * 0.43)
        escala: Math.min(width, height) / 19.5
    }

    // El marco de vidrio de los demás widgets, solo por la orilla.
    Rectangle {
        anchors.fill: parent
        radius: 22
        color: "transparent"
        border.width: widget.activeFocus ? 2 : 1
        border.color: widget.activeFocus ? Estilo.cian : Qt.rgba(0.91, 0.90, 1, widget.containsMouse ? 0.34 : 0.20)
    }

    Rectangle {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 1 }
        height: parent.height * 0.42
        bottomLeftRadius: 21
        bottomRightRadius: 21
        gradient: Gradient {
            GradientStop { position: 0; color: "transparent" }
            GradientStop { position: 0.62; color: Qt.rgba(0.02, 0.015, 0.06, 0.62) }
            GradientStop { position: 1; color: Qt.rgba(0.02, 0.015, 0.06, 0.78) }
        }
    }

    Column {
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 14 * widget.k }
        spacing: 1

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: widget.agujero.encendido
            text: widget.agujero.pausado ? Estilo.minutos(widget.agujero.falta) : widget.agujero.numero(widget.agujero.tragadas)
            color: "#FFFFFF"
            font.family: Estilo.letraTitulos
            font.pixelSize: Math.round(26 * widget.k)
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: !widget.agujero.encendido ? Estilo.t("Dormido", "Asleep") : widget.agujero.pausado ? Estilo.t("en pausa", "paused") : Estilo.t("tragados hoy", "swallowed today")
            color: Qt.rgba(0.91, 0.90, 1, 0.86)
            font.family: Estilo.letra
            font.pixelSize: Math.max(10, Math.round(12 * widget.k))
        }
    }
}
