/*
    La libreta de tropiezos, abierta: lo que les estorbó a tus agentes, escrito por ellos. Se tacha lo que ya
    arreglaste, y se copia si se lo quieres contar a alguien. De aquí no sale sola.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: libreta

    required property QtObject luz
    property var datos: null                     // lo de torre.tropiezos(): las notas, y todas en un texto
    property bool quieto: false
    property var tonos: ({})
    property var conocidos: ({})
    readonly property bool abierta: datos !== null
    readonly property var notas: datos ? datos.notas : []
    readonly property int renglon: 30
    readonly property color pluma: "#1d3a7a"
    readonly property color lapiz: "#4d4a45"
    property int tachando: 0                     // el número de la que se está tachando; -1, todas
    property bool copiada: false
    signal tachada(int numero)
    signal vaciada()
    signal cerrada()
    signal raspa()

    visible: opacity > 0
    opacity: abierta ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: libreta.quieto ? 0 : 160 } }
    onDatosChanged: { tachando = 0; copiada = false; }
    onAbiertaChanged: if (abierta) { cierra.forceActiveFocus(); }

    function tachar(numero) {
        if (tachando === 0) {
            tachando = numero;
            raspa();
            alRato.restart();
        }
    }
    function copiar() {
        lleva.text = datos.texto;
        lleva.selectAll();
        lleva.copy();
        copiada = true;
    }
    Timer { id: alRato; interval: libreta.quieto ? 1 : 420; onTriggered: libreta.tachando > 0 ? libreta.tachada(libreta.tachando) : libreta.vaciada() }
    TextEdit { id: lleva; visible: false; textFormat: TextEdit.PlainText }

    Rectangle { anchors.fill: parent; color: "#a0050908" }
    MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: libreta.cerrada(); onWheel: (r) => r.accepted = true }

    Item {
        id: hoja
        readonly property real k: Math.min(1, (libreta.height - 40) / height)

        anchors { horizontalCenter: parent.horizontalCenter; verticalCenter: parent.verticalCenter; verticalCenterOffset: libreta.abierta ? 14 : 74 }
        width: 640
        height: 790
        scale: k
        rotation: 0.6
        antialiasing: true
        Behavior on anchors.verticalCenterOffset { NumberAnimation { duration: libreta.quieto ? 0 : 260; easing.type: Easing.OutCubic } }

        component Papel: Rectangle {
            width: 640
            height: 790
            radius: 5
            color: libreta.luz.tinta(Qt.rgba(0.968, 0.957, 0.912, 1), 0.7)
            antialiasing: true
            Image { anchors.fill: parent; source: "../papel/imagenes/papel-crema.webp"; fillMode: Image.Tile; opacity: 0.6 }
        }

        // La sombra, la tapa de atrás y las hojas que siguen.
        Rectangle { anchors { fill: parent; leftMargin: 3; topMargin: 16; rightMargin: -12; bottomMargin: -22 } radius: 14; color: "#30000000"; antialiasing: true }
        Rectangle { anchors { fill: parent; leftMargin: -7; topMargin: -4; rightMargin: -8; bottomMargin: -9 } radius: 10; color: libreta.luz.tinta(Qt.rgba(0.125, 0.20, 0.36, 1)); antialiasing: true; border { width: 1; color: "#50000000" } }
        Papel { x: 4; y: 5; rotation: 0.35; Rectangle { anchors.fill: parent; radius: 5; color: "#1c000000" } }
        Papel { x: -1; y: 2; rotation: -0.2; Rectangle { anchors.fill: parent; radius: 5; color: "#10000000" } }

        Papel {
            id: papel
            MouseArea { anchors.fill: parent }

            // Los renglones se mueven con lo escrito.
            Item {
                anchors { fill: parent; topMargin: 150; bottomMargin: 118 }
                clip: true
                Repeater {
                    model: 20
                    Rectangle { required property int index; y: index * libreta.renglon + 23 - rollo.contentY % libreta.renglon; width: papel.width; height: 1; color: "#5586a8cc" }
                }
            }
            Rectangle { x: 66; width: 1.2; height: parent.height; color: "#66d2574f" }

            Text { id: letrero; x: 84; y: 64; text: Estilo.t("Libreta de tropiezos", "Notebook of snags"); color: libreta.pluma; font { family: "Kalam"; pixelSize: 31; bold: true } }
            Text { x: 84; y: 108; width: parent.width - 84 - 34; text: Estilo.t("Lo que les estorbó a tus agentes. No sale de este equipo.", "What got in your agents’ way. It never leaves this computer."); color: libreta.lapiz; font { family: "Kalam"; pixelSize: 17 } }

            Flickable {
                id: rollo
                anchors { fill: parent; topMargin: 150; bottomMargin: 118; rightMargin: 14 }
                contentHeight: escritas.height
                clip: true
                boundsBehavior: Flickable.StopAtBounds

                Column {
                    id: escritas
                    width: rollo.width

                    Repeater {
                        model: libreta.notas
                        Item {
                            id: nota
                            required property var modelData
                            readonly property bool sale: libreta.tachando === modelData.numero || libreta.tachando < 0
                            width: escritas.width
                            height: libreta.renglon * (2 + dice.lineCount + (ayuda.visible ? ayuda.lineCount : 0))

                            // Las que no habías visto, con marcatextos.
                            Rectangle { x: 80; y: 4; width: Math.min(quien.implicitWidth + 40, parent.width - 130); height: 21; radius: 3; rotation: -0.5; antialiasing: true; visible: !nota.modelData.visto; color: "#8cffe14d" }
                            Rectangle { x: 38; y: 8; width: 13; height: 13; radius: 6.5; color: libreta.tonos[nota.modelData.color] || "#9aa5a0"; border { width: 1; color: "#50000000" } }
                            Text {
                                id: quien
                                x: 84
                                height: libreta.renglon
                                width: Math.min(implicitWidth, parent.width - 140)
                                verticalAlignment: Text.AlignVCenter
                                elide: Text.ElideRight
                                textFormat: Text.PlainText
                                text: nota.modelData.titulo + "  ·  " + nota.modelData.cuando + (nota.modelData.agente ? "  ·  " + (libreta.conocidos[nota.modelData.agente] || nota.modelData.agente) : "") + (nota.modelData.veces > 1 ? "  ·  ×" + nota.modelData.veces : "")
                                color: "#22302b"
                                font { family: "B612"; pixelSize: 13; bold: true }
                            }
                            Text {
                                id: dice
                                x: 84
                                y: libreta.renglon
                                width: parent.width - 84 - 44
                                text: nota.modelData.que
                                textFormat: Text.PlainText
                                wrapMode: Text.Wrap
                                lineHeightMode: Text.FixedHeight
                                lineHeight: libreta.renglon
                                color: libreta.pluma
                                font { family: "Kalam"; pixelSize: 20 }
                            }
                            Text {
                                id: ayuda
                                x: 84
                                y: libreta.renglon * (1 + dice.lineCount)
                                width: dice.width
                                visible: nota.modelData.ayudaria !== ""
                                text: Estilo.t("Ayudaría: ", "Would help: ") + nota.modelData.ayudaria
                                textFormat: Text.PlainText
                                wrapMode: Text.Wrap
                                lineHeightMode: Text.FixedHeight
                                lineHeight: libreta.renglon
                                color: libreta.lapiz
                                font { family: "Kalam"; pixelSize: 18 }
                            }
                            // La raya con la que se tacha.
                            Repeater {
                                model: dice.lineCount + (ayuda.visible ? ayuda.lineCount : 0)
                                Rectangle { required property int index; x: 78; y: libreta.renglon * (1.5 + index) + 1; width: nota.sale ? dice.width - (index * 37) % 60 : 0; height: 2.6; radius: 1.3; rotation: index % 2 ? -0.5 : 0.4; antialiasing: true; color: "#b0231a"; Behavior on width { enabled: !libreta.quieto; NumberAnimation { duration: 240; easing.type: Easing.InOutQuad } } }
                            }

                            Item {
                                id: equis
                                x: parent.width - 42
                                y: -2
                                width: 34
                                height: 34
                                activeFocusOnTab: libreta.abierta
                                Text { anchors.centerIn: parent; text: "×"; color: dedo.containsMouse || equis.activeFocus ? "#b0231a" : Qt.alpha(libreta.lapiz, 0.62); font { family: "B612"; pixelSize: 24; bold: true } }
                                Rectangle { anchors { fill: parent; margins: 2 } visible: equis.activeFocus; radius: 5; color: "transparent"; border { width: 2; color: libreta.pluma } }
                                MouseArea { id: dedo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: libreta.tachar(nota.modelData.numero) }
                                Keys.onReturnPressed: libreta.tachar(nota.modelData.numero)
                                Keys.onSpacePressed: libreta.tachar(nota.modelData.numero)
                                Accessible.role: Accessible.Button
                                Accessible.name: Estilo.t("Tachar: %1", "Cross out: %1").arg(nota.modelData.que)
                                Accessible.onPressAction: libreta.tachar(nota.modelData.numero)
                            }
                        }
                    }
                }
            }
            Text {
                x: 84
                y: 150 + libreta.renglon - 3
                width: parent.width - 84 - 50
                visible: libreta.abierta && libreta.notas.length === 0
                text: Estilo.t("En blanco. Cuando a un agente le falte un programa o algo le falle en su cabina, lo va a apuntar aquí, y tú sabrás qué arreglar.",
                               "Blank. When an agent is missing a program or something fails in its booth, it will write it down here, and you will know what to fix.")
                wrapMode: Text.WordWrap
                lineHeightMode: Text.FixedHeight
                lineHeight: libreta.renglon
                color: libreta.lapiz
                font { family: "Kalam"; pixelSize: 19 }
            }

            // Hay más de las que caben.
            Rectangle { x: rollo.x + rollo.width + 3; y: rollo.y + rollo.visibleArea.yPosition * rollo.height; width: 4; height: rollo.visibleArea.heightRatio * rollo.height; radius: 2; color: Qt.alpha(libreta.lapiz, 0.45); visible: rollo.visibleArea.heightRatio < 1 }

            Row {
                anchors { horizontalCenter: parent.horizontalCenter; horizontalCenterOffset: 20; bottom: parent.bottom; bottomMargin: 30 }
                spacing: 18
                Sello { texto: libreta.copiada ? Estilo.t("COPIADA", "COPIED") : Estilo.t("COPIAR TODO", "COPY ALL"); tinta: "#1d3a7a"; giro: -2; visible: libreta.notas.length > 0; dice: Estilo.t("Para pegarlo donde quieras.", "To paste it wherever you want."); onTocado: libreta.copiar() }
                Sello { texto: Estilo.t("TACHAR TODO", "CROSS ALL OUT"); tinta: "#a3200f"; giro: 1.5; visible: libreta.notas.length > 0; onTocado: libreta.tachar(-1) }
                Sello { id: cierra; texto: Estilo.t("CERRAR", "CLOSE"); tinta: "#3b4a44"; giro: -1; onTocado: libreta.cerrada() }
            }
        }

        // Los aros, por encima de todas las hojas.
        Row {
            x: 11
            y: -19
            Repeater { model: 3; Pieza { required property int index; width: 206; height: 63; cual: "espiral"; luz: libreta.luz; escala: 1.4; donde: Qt.vector2d((libreta.width - 640) / 2 + index * 206, (libreta.height - 790) / 2); sombra: 0 } }
        }
    }
    Keys.onEscapePressed: cerrada()
}
