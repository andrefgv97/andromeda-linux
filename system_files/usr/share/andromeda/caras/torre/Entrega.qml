/*
    Lo que entregó un agente, en su tabla: qué dice, qué cambió en tus carpetas, y tres sellos para decidir.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: entrega

    required property QtObject luz
    property var datos: null                     // lo de encargos.entrega(): la tira y sus cambios
    property bool quieto: false
    property string sellando: ""
    readonly property bool abierta: datos !== null
    readonly property color tinta: "#22302b"
    readonly property var nombres: ({ nuevo: Estilo.t("nuevo", "new"), cambiado: Estilo.t("cambió", "changed"), borrado: Estilo.t("borrado", "deleted") })
    signal quedada()
    signal repetida(string nota)
    signal rechazada()
    signal cerrada()
    signal golpe()

    visible: opacity > 0
    opacity: abierta ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: entrega.quieto ? 0 : 160 } }
    onAbiertaChanged: {
        sellando = "";
        nota.visible = false;
        nota.escrito.text = "";
        if (abierta) {
            quedarme.forceActiveFocus();
        }
    }

    function sellar(cual, luego) {
        if (sellando) {
            return;
        }
        sellando = cual;
        golpe();
        alRato.luego = luego;
        alRato.restart();
    }
    Timer { id: alRato; property var luego: null; interval: entrega.quieto ? 1 : 620; onTriggered: luego() }

    Rectangle { anchors.fill: parent; color: "#a0050908" }
    MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: if (!entrega.sellando) { entrega.cerrada(); } onWheel: (r) => r.accepted = true }

    Item {
        id: hoja
        readonly property real k: Math.min(1, (entrega.height - 40) / 805)

        anchors { horizontalCenter: parent.horizontalCenter; verticalCenter: parent.verticalCenter; verticalCenterOffset: entrega.abierta ? 0 : 60 }
        width: 650
        height: 805
        scale: k
        rotation: -0.8
        antialiasing: true
        Behavior on anchors.verticalCenterOffset { NumberAnimation { duration: entrega.quieto ? 0 : 260; easing.type: Easing.OutCubic } }

        Pieza { anchors.fill: parent; cual: "tabla"; luz: entrega.luz; donde: Qt.vector2d((entrega.width - 650) / 2, (entrega.height - 805) / 2); sombra: 0.6; despega: 0.8 }

        Rectangle {
            id: papel
            x: 48
            y: 74
            width: 554
            height: 702
            color: entrega.luz.tinta(Qt.rgba(0.965, 0.955, 0.915, 1), 0.7)
            antialiasing: true
            Image { anchors.fill: parent; source: "../papel/imagenes/papel-crema.webp"; fillMode: Image.Tile; opacity: 0.6 }
            Rectangle { anchors { left: parent.left; right: parent.right; top: parent.bottom } height: 5; gradient: Gradient { GradientStop { position: 0; color: "#50000000" } GradientStop { position: 1; color: "#00000000" } } }

            MouseArea { anchors.fill: parent }

            Text { id: numero; x: 28; y: 30; text: entrega.datos ? String(entrega.datos.numero).padStart(2, "0") : ""; color: entrega.tinta; font { family: "B612"; pixelSize: 46; bold: true } }
            Column {
                anchors { left: numero.right; leftMargin: 20; right: parent.right; rightMargin: 28; verticalCenter: numero.verticalCenter }
                spacing: 3
                Text { width: parent.width; text: entrega.datos ? entrega.datos.texto : ""; textFormat: Text.PlainText; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight; color: entrega.tinta; font { family: "B612"; pixelSize: 17; bold: true } }
                Text { width: parent.width; text: entrega.datos ? (entrega.datos.fallo ? Estilo.t("%1 no llegó", "%1 did not make it") : Estilo.t("Lo hizo %1", "Done by %1")).arg(entrega.datos.titulo) + (entrega.datos.toma ? Estilo.t(", toma %1", ", take %1").arg(entrega.datos.toma) : "") : ""; textFormat: Text.PlainText; color: Qt.alpha(entrega.tinta, 0.75); font { family: "B612"; pixelSize: 14 } }
            }
            Rectangle { x: 28; y: 102; width: parent.width - 56; height: 1; color: Qt.alpha(entrega.tinta, 0.4) }

            Flickable {
                id: rollo
                x: 28
                y: 114
                width: parent.width - 56
                height: parent.height - y - 142
                contentHeight: todo.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds

                Column {
                    id: todo
                    width: rollo.width
                    spacing: 14

                    Text { width: parent.width; visible: text !== ""; text: entrega.datos ? entrega.datos.fallo : ""; textFormat: Text.PlainText; wrapMode: Text.WordWrap; color: "#a3200f"; font { family: "B612"; pixelSize: 15; bold: true } }
                    Text { width: parent.width; text: entrega.datos ? entrega.datos.entrega || (entrega.datos.fallo ? "" : Estilo.t("No dejó nada escrito.", "It left nothing in writing.")) : ""; visible: text !== ""; textFormat: Text.PlainText; wrapMode: Text.WordWrap; lineHeight: 1.22; color: entrega.tinta; font { family: "Courier Prime"; pixelSize: 17 } }

                    Column {
                        width: parent.width
                        spacing: 3
                        visible: entrega.datos !== null && entrega.datos.cuantos > 0
                        Text { width: parent.width; text: entrega.datos ? (entrega.datos.toma ? Estilo.t("Esto pasaría a tu carpeta:", "This would go to your folder:") : Estilo.t("Esto cambió en tus carpetas:", "This changed in your folders:")) : ""; color: entrega.tinta; font { family: "B612"; pixelSize: 14; bold: true } }
                        Repeater {
                            model: entrega.datos ? entrega.datos.cambios.slice(0, 40) : []
                            Item {
                                required property var modelData
                                width: todo.width
                                height: 22
                                Text { id: que; width: 66; anchors.verticalCenter: parent.verticalCenter; text: entrega.nombres[modelData.que] || modelData.que; color: modelData.que === "borrado" ? "#a3200f" : modelData.que === "nuevo" ? "#1f7a4d" : "#8a5a06"; font { family: "B612"; pixelSize: 13; bold: true } }
                                Text { anchors { left: que.right; right: parent.right; verticalCenter: parent.verticalCenter } text: modelData.carpeta + "/" + modelData.ruta; textFormat: Text.PlainText; elide: Text.ElideMiddle; color: abre.containsMouse ? "#0d5e8a" : entrega.tinta; font { family: "Courier Prime"; pixelSize: 15; underline: abre.containsMouse } }
                                MouseArea { id: abre; anchors.fill: parent; enabled: modelData.que !== "borrado"; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Qt.openUrlExternally("file://" + modelData.donde.split("/").map(encodeURIComponent).join("/")) }
                            }
                        }
                        Text { visible: entrega.datos !== null && entrega.datos.cuantos > 40; text: entrega.datos ? Estilo.t("Y %1 más.", "And %1 more.").arg(entrega.datos.cuantos - 40) : ""; color: entrega.tinta; font { family: "B612"; pixelSize: 13 } }
                    }
                    // Lo que le tomó: «14 pasos · 3:20 · 45 mil tokens».
                    Text { width: parent.width; visible: text !== ""; text: entrega.datos ? entrega.datos.cuenta || "" : ""; textFormat: Text.PlainText; wrapMode: Text.WordWrap; color: Qt.alpha(entrega.tinta, 0.75); font { family: "B612"; pixelSize: 13 } }
                }
            }

            // Los sellos.
            Row {
                anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 26 }
                spacing: 20
                visible: !nota.visible

                Sello { id: quedarme; texto: Estilo.t("ME LO QUEDO", "I’LL KEEP IT"); tinta: "#1f7a4d"; giro: -3; visible: entrega.datos !== null && !entrega.datos.fallo; dice: entrega.datos && entrega.datos.toma ? Estilo.t("Pasa a tu carpeta.", "It goes to your folder.") : ""; onTocado: entrega.sellar("quedo", () => entrega.quedada()) }
                Sello { texto: Estilo.t("OTRA VUELTA", "GO AGAIN"); tinta: "#9a6206"; giro: 2; onTocado: { nota.visible = true; nota.escrito.forceActiveFocus(); } }
                Sello { texto: Estilo.t("NO ME SIRVE", "NOT FOR ME"); tinta: "#a3200f"; giro: -1.5; dice: Estilo.t("Tus carpetas quedan como estaban.", "Your folders go back to how they were."); onTocado: entrega.sellar("no", () => entrega.rechazada()) }
            }
            Item {
                id: nota
                property alias escrito: campo
                anchors { left: parent.left; right: parent.right; margins: 28; bottom: parent.bottom; bottomMargin: 30 }
                height: 76
                visible: false
                Text { text: Estilo.t("¿Qué le cambio?", "What should it change?"); color: entrega.tinta; font { family: "B612"; pixelSize: 14; bold: true } }
                TextInput {
                    id: campo
                    y: 28
                    width: parent.width - 130
                    height: 34
                    clip: true
                    maximumLength: 400
                    verticalAlignment: TextInput.AlignVCenter
                    color: "#1d3a7a"
                    selectByMouse: true
                    font { family: "Kalam"; pixelSize: 21 }
                    onAccepted: entrega.sellar("otra", () => entrega.repetida(text))
                    Keys.onEscapePressed: { nota.visible = false; quedarme.forceActiveFocus(); }
                    Accessible.name: Estilo.t("Qué cambiar", "What to change")
                }
                Rectangle { y: 63; width: campo.width; height: 1; color: Qt.alpha(entrega.tinta, 0.5) }
                Sello { anchors { right: parent.right; bottom: parent.bottom } width: 112; height: 44; texto: Estilo.t("MANDAR", "SEND"); tinta: "#9a6206"; giro: 1; onTocado: entrega.sellar("otra", () => entrega.repetida(campo.text)) }
            }

            // El sello, ya puesto.
            Text {
                anchors.centerIn: parent
                visible: entrega.sellando !== ""
                text: entrega.sellando === "quedo" ? Estilo.t("ACEPTADO", "ACCEPTED") : entrega.sellando === "otra" ? Estilo.t("OTRA VUELTA", "GO AGAIN") : Estilo.t("NO SIRVE", "REJECTED")
                color: entrega.sellando === "quedo" ? "#1f7a4d" : entrega.sellando === "otra" ? "#9a6206" : "#a3200f"
                opacity: 0.84
                rotation: -14
                scale: visible ? 1 : 1.7
                Behavior on scale { NumberAnimation { duration: entrega.quieto ? 0 : 110; easing.type: Easing.InQuad } }
                font { family: "B612"; pixelSize: 62; bold: true; letterSpacing: 3 }
                Rectangle { anchors { fill: parent; margins: -14 } color: "transparent"; radius: 12; border { width: 7; color: parent.color } }
            }
        }
    }
    Keys.onEscapePressed: cerrada()
}
