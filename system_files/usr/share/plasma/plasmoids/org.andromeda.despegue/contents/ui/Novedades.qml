/*
    Novedades: lo que ve quien ya conocía Despegue cuando sube su versión (VERSION en
    /usr/libexec/andromeda-despegue). Cuando la subas, cambia la lista de cambios.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.andromeda.estilo

Item {
    id: novedades

    property bool quieto: false
    signal recorrido()
    signal listo()

    readonly property var cambios: [
        {
            titulo: Estilo.t("Modo Estudio", "Studio Mode"),
            texto: Estilo.t("La luz morada de la barra: un clic y el equipo se dedica a grabar. Con Ardour y Guitarix.",
                            "The purple light on the top bar: one click and the computer is all about recording. With Ardour and Guitarix.")
        },
        {
            titulo: Estilo.t("«Se me fue»", "“Got away”"),
            texto: Estilo.t("Guarda lo que tocaste aunque no estuvieras grabando. Está en la Grabadora de ideas.",
                            "Keeps what you just played even if you were not recording. It is in the Idea recorder.")
        },
        {
            titulo: "Ecos",
            texto: Estilo.t("Tu carpeta personal, copiada y cifrada en un disco externo, en un vinilo que se gira al pasado.",
                            "Your home folder, copied and encrypted to an external drive, on a vinyl you spin into the past.")
        },
        {
            titulo: Estilo.t("Cabinas y Cuarentena", "Booths and Quarantine"),
            texto: Estilo.t("Un escritorio aparte para cada agente de IA, y una máquina desechable para abrir lo dudoso.",
                            "A separate desktop for each AI agent, and a disposable machine to open anything suspicious.")
        }
    ]

    Sudo {
        id: sudo
        x: 34
        y: novedades.height - height - 92
        width: novedades.width < 1040 ? 224 : 262
        height: width * 320 / 260
        pose: "piloto-saluda"
        dicho: novedades.visible ? Estilo.t("¡Volviste! Mira lo nuevo.", "You're back! See what's new.") : ""
        quieto: novedades.quieto
    }

    // La tarjeta mide lo que su contenido, centrada a lo alto.
    Tarjeta {
        x: sudo.x + sudo.width + 22
        width: parent.width - x - 36
        height: Math.min(parent.height - 80, lista.implicitHeight + 44)
        y: Math.max(40, (parent.height - height) / 2)

        ColumnLayout {
            id: lista
            anchors.fill: parent
            spacing: 14

            Encabezado {
                Layout.fillWidth: true
                Layout.bottomMargin: 6
                titulo: Estilo.t("Novedades", "What's new")
                detalle: Estilo.t("Lo que llegó a Andromeda desde la última vez.", "What came to Andromeda since last time.")
            }

            Repeater {
                model: novedades.cambios

                Hueco {
                    required property var modelData
                    Layout.fillWidth: true
                    implicitHeight: columna.implicitHeight + 26

                    Image {
                        id: estrella
                        x: 10
                        y: 10
                        width: 30
                        height: 30
                        source: Qt.resolvedUrl("../images/destello.png")
                    }

                    Column {
                        id: columna
                        anchors { left: estrella.right; right: parent.right; top: parent.top }
                        anchors.leftMargin: 8
                        anchors.rightMargin: 14
                        anchors.topMargin: 13
                        spacing: 3

                        Text {
                            width: parent.width
                            text: modelData.titulo
                            color: Estilo.texto
                            font.family: Estilo.letra
                            font.pixelSize: 15
                            font.weight: Font.DemiBold
                        }

                        Text {
                            width: parent.width
                            text: modelData.texto
                            color: Estilo.textoSuave
                            font.family: Estilo.letra
                            font.pixelSize: 13
                            wrapMode: Text.WordWrap
                        }
                    }
                }
            }

            Item { Layout.fillHeight: true }

            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: 8
                spacing: 10

                Item { Layout.fillWidth: true }

                Boton {
                    texto: Estilo.t("Ver el recorrido", "Take the tour")
                    implicitHeight: 38
                    onClicked: novedades.recorrido()
                }

                Boton {
                    texto: Estilo.t("Listo", "Done")
                    destacado: true
                    implicitWidth: 120
                    implicitHeight: 38
                    onClicked: novedades.listo()
                }
            }
        }
    }
}
