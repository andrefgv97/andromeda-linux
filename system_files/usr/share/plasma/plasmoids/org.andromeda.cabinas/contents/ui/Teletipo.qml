/*
    El teletipo de una cabina: lo que el agente corre en su terminal sale impreso en papel continuo,
    con la orden arriba y lo que va contestando abajo. Con ventanas abiertas se asoma apenas; con el
    escritorio vacío, sale largo.

    La usan la ventana de Cabinas y la torre de control del Cubo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: teletipo

    property var orden: null                     // «terminal», de lo que publica la cabina
    property bool corto: false                   // hay ventanas abiertas: no las tapa
    property bool escondido: false
    property bool calma: false
    property real alto: 300                      // lo más que puede salir

    readonly property int numero: orden !== null ? orden.numero : 0
    readonly property bool corre: orden !== null && orden.sigue === true
    readonly property string texto: orden !== null ? orden.texto.replace(/\s+$/, "") : ""
    readonly property int renglon: 18            // la raya del papel mide tres
    property bool reciente: false                // acaba de terminar: que dé tiempo de leerlo
    readonly property bool puesto: orden !== null && !escondido && (!corto || corre || reciente)
    // Renglones completos, para que las rayas del papel caigan siempre entre dos.
    readonly property int caben: corto ? 2 : Math.max(2, Math.floor((alto - cabeza.height - 10) / renglon))
    readonly property int renglones: texto !== "" ? Math.min(caben, impreso.lineCount) : 0
    readonly property real asoma: cabeza.height + (renglones > 0 ? renglones * renglon + 10 : 2)

    // Muchas terminan antes de que alcance a verse que corrían.
    onNumeroChanged: recordar()
    onCorreChanged: recordar()
    function recordar() {
        reciente = numero > 0 && !corre;
        olvidar.restart();
    }
    Timer { id: olvidar; interval: 7000; onTriggered: teletipo.reciente = false }

    // Cada renglón nuevo empuja el papel: se cuenta cuántos llegaron para que las rayas suban con él.
    property string antes: ""
    property int avance: 0
    onTextoChanged: {
        const cola = antes.slice(-60), donde = cola === "" ? -1 : texto.lastIndexOf(cola);
        const nuevos = donde < 0 ? 1 : texto.slice(donde + cola.length).split("\n").length - 1;
        antes = texto;
        avance += nuevos;
        if (nuevos > 0 && !calma && renglones === caben) {
            empuja.from = Math.min(nuevos, 3) * renglon;
            empuja.restart();
        }
    }

    clip: true
    height: alto + 14

    // La sombra que echa sobre las ventanas de atrás.
    Rectangle {
        anchors { left: papel.left; right: papel.right; bottom: papel.top }
        height: 12
        visible: papel.visible
        gradient: Gradient {
            GradientStop { position: 0; color: "#00000000" }
            GradientStop { position: 1; color: "#70000000" }
        }
    }

    Item {
        id: papel
        width: parent.width
        height: teletipo.asoma
        y: teletipo.puesto ? parent.height - height : parent.height + 6
        visible: y < parent.height
        clip: true
        Behavior on y { enabled: !teletipo.calma; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }

        Item {
            anchors { fill: parent; topMargin: cabeza.height }
            clip: true

            Item {
                id: rollo
                width: parent.width
                height: parent.height
                transform: Translate { id: sube }
                NumberAnimation { id: empuja; target: sube; property: "y"; to: 0; duration: 130; easing.type: Easing.OutQuad }

                BorderImage {
                    y: -(6 + teletipo.avance % 6) * teletipo.renglon        // el dibujo se repite cada seis renglones: de sobra hacia arriba, para cuando empuja
                    width: parent.width * 2
                    height: (parent.height + 12 * teletipo.renglon) * 2
                    scale: 0.5
                    transformOrigin: Item.TopLeft
                    source: Qt.resolvedUrl("../images/papel-continuo.png")
                    border { left: 76; right: 76; top: 0; bottom: 0 }
                    horizontalTileMode: BorderImage.Repeat
                    verticalTileMode: BorderImage.Repeat
                }

                Text {
                    id: impreso
                    anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 46; rightMargin: 44; bottomMargin: 8 }
                    text: teletipo.texto
                    textFormat: Text.PlainText
                    wrapMode: Text.WrapAnywhere
                    lineHeightMode: Text.FixedHeight
                    lineHeight: teletipo.renglon
                    color: "#2A2833"
                    font { family: "Nimbus Mono PS"; pixelSize: 14; weight: Font.Bold }
                }
            }
        }

        // La orden, en su propia hoja: no se va con lo demás.
        Item {
            id: cabeza
            width: parent.width
            height: 30
            clip: true

            BorderImage {
                y: -12                       // con un hoyo del arrastre justo en medio
                width: parent.width * 2
                height: 84
                scale: 0.5
                transformOrigin: Item.TopLeft
                source: Qt.resolvedUrl("../images/papel-continuo.png")
                border { left: 76; right: 76; top: 0; bottom: 0 }
                horizontalTileMode: BorderImage.Repeat
                verticalTileMode: BorderImage.Repeat
            }
            Rectangle {
                anchors.fill: parent
                gradient: Gradient {
                    GradientStop { position: 0; color: "#59FFFFFF" }
                    GradientStop { position: 0.35; color: "#00FFFFFF" }
                    GradientStop { position: 1; color: "#14201C30" }
                }
            }
            Text {
                anchors { left: parent.left; right: como.left; leftMargin: 46; rightMargin: 14; verticalCenter: parent.verticalCenter }
                text: teletipo.orden !== null ? "> " + teletipo.orden.orden.replace(/\s*\n[\s\S]*$/, " …") : ""
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: "#17151F"
                font { family: "Nimbus Mono PS"; pixelSize: 15; weight: Font.Bold }
            }
            Text {
                id: como
                readonly property bool mal: teletipo.orden !== null && !teletipo.corre && teletipo.orden.codigo !== 0
                anchors { right: parent.right; rightMargin: 44; verticalCenter: parent.verticalCenter }
                text: teletipo.orden === null ? "" : teletipo.corre ? "\u25AE" : mal ? Estilo.t("código ", "code ") + teletipo.orden.codigo : "\u2713"
                color: mal ? "#A81F2D" : "#17151F"
                font { family: "Nimbus Mono PS"; pixelSize: 15; weight: Font.Bold }

                Timer {
                    interval: 520
                    repeat: true
                    running: teletipo.corre && teletipo.visible && !teletipo.calma
                    onTriggered: como.opacity = como.opacity > 0.5 ? 0.12 : 1
                    onRunningChanged: if (!running) { como.opacity = 1; }
                }
            }
        }
        Rectangle { y: cabeza.height; width: parent.width; height: 7; visible: teletipo.texto !== ""; gradient: Gradient { GradientStop { position: 0; color: "#2E1A1630" } GradientStop { position: 1; color: "#001A1630" } } }
    }

    Accessible.role: Accessible.StaticText
    Accessible.name: orden !== null ? Estilo.t("En la terminal: ", "In the terminal: ") + orden.orden : ""
    Accessible.description: texto
}
