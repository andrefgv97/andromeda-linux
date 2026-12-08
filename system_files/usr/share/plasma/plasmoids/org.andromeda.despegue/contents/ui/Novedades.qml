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
            titulo: Estilo.t("Despegue", "Despegue"),
            texto: Estilo.t("Esta bienvenida, con Sudo de guía. Vive en el menú.",
                            "This welcome, with Sudo as your guide. It lives in the menu.")
        },
        {
            titulo: Estilo.t("Lluvia de código y notas", "Code and notes rain"),
            texto: Estilo.t("Un fondo animado nuevo, en cian y violeta.", "A new animated wallpaper in cyan and violet.")
        },
        {
            titulo: Estilo.t("Widgets para músicos", "Widgets for musicians"),
            texto: Estilo.t("Afinador, ideas grabadas, letras, sesiones y el cielo de esta noche.",
                            "Tuner, recorded ideas, lyrics, sessions and tonight's sky.")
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
