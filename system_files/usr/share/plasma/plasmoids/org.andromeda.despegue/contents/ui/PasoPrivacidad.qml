/*
    Estación 4, «Privacidad»: lo que Andromeda ya hace por ti (sin datos de uso, sin
    acceso remoto encendido) y el Modo Phantom, con su navegador. Encender el Modo
    Phantom pide la contraseña de administrador.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.andromeda.estilo

Item {
    id: paso

    property var despegue
    readonly property bool phantom: despegue ? despegue.estado.phantom === true : false
    property bool esperando: false

    Connections {
        target: paso.despegue
        function onEstadoChanged() { paso.esperando = false; }
        function onAvisoChanged() { paso.esperando = false; }
    }

    readonly property var hechos: [
        {
            titulo: Estilo.t("Sin datos de uso", "No usage data"),
            texto: Estilo.t("Andromeda no manda estadísticas: apagamos hasta el conteo anónimo de Fedora.",
                            "Andromeda sends no statistics: we even turn off Fedora's anonymous count.")
        },
        {
            titulo: Estilo.t("Acceso remoto apagado", "Remote access off"),
            texto: Estilo.t("SSH, el escritorio remoto y similares vienen apagados. Tú decides si los enciendes.",
                            "SSH, remote desktop and the like come turned off. You decide whether to turn them on.")
        }
    ]

    ColumnLayout {
        anchors.fill: parent
        spacing: 14

        Encabezado {
            Layout.fillWidth: true
            Layout.bottomMargin: 4
            titulo: Estilo.t("Tu privacidad", "Your privacy")
            detalle: Estilo.t("Andromeda no te vigila. Aquí decides cuánto quieres esconderte.",
                              "Andromeda doesn't watch you. Here you decide how hidden you want to be.")
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Repeater {
                model: paso.hechos

                Hueco {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    implicitHeight: Math.max(96, columna.implicitHeight + 28)

                    Rectangle {
                        id: sello
                        x: 14
                        y: 16
                        width: 24
                        height: 24
                        radius: 12
                        color: Qt.rgba(0.13, 0.83, 0.93, 0.16)
                        border.width: 1
                        border.color: Qt.rgba(0.13, 0.83, 0.93, 0.6)

                        Palomita {
                            anchors.centerIn: parent
                            width: 12
                            height: 12
                        }
                    }

                    Column {
                        id: columna
                        anchors { left: sello.right; right: parent.right; top: parent.top }
                        anchors.leftMargin: 12
                        anchors.rightMargin: 14
                        anchors.topMargin: 14
                        spacing: 4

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
        }

        // El Navegador Phantom.
        Hueco {
            Layout.fillWidth: true
            implicitHeight: 74

            Image {
                id: iconoNavegador
                x: 14
                anchors.verticalCenter: parent.verticalCenter
                width: 44
                height: 44
                sourceSize: Qt.size(88, 88)
                source: "file:///usr/share/icons/hicolor/scalable/apps/andromeda-phantom-browser.svg"
            }

            Column {
                anchors.left: iconoNavegador.right
                anchors.leftMargin: 14
                anchors.right: abrir.left
                anchors.rightMargin: 14
                anchors.verticalCenter: parent.verticalCenter
                spacing: 3

                Text {
                    text: Estilo.t("Navegador Phantom", "Phantom Browser")
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 15
                    font.weight: Font.DemiBold
                }

                Text {
                    width: parent.width
                    text: Estilo.t("Navega por la red Tor: no guarda historial y no deja que los sitios te sigan.",
                                   "Browse through Tor: no history, and sites can't follow you.")
                    color: Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    wrapMode: Text.WordWrap
                }
            }

            Boton {
                id: abrir
                anchors.right: parent.right
                anchors.rightMargin: 14
                anchors.verticalCenter: parent.verticalCenter
                texto: Estilo.t("Abrir", "Open")
                descripcion: Estilo.t("Abrir el Navegador Phantom", "Open Phantom Browser")
                implicitWidth: 96
                implicitHeight: 34
                onClicked: paso.despegue.pedir("navegador")
            }
        }

        // El Modo Phantom, para todo el equipo.
        Hueco {
            Layout.fillWidth: true
            implicitHeight: Math.max(92, textoPhantom.implicitHeight + 30)
            resaltado: paso.phantom

            Image {
                id: iconoPhantom
                x: 14
                anchors.verticalCenter: parent.verticalCenter
                width: 44
                height: 44
                sourceSize: Qt.size(88, 88)
                source: "file:///usr/share/icons/hicolor/scalable/apps/andromeda-phantom.svg"
            }

            Column {
                id: textoPhantom
                anchors.left: iconoPhantom.right
                anchors.leftMargin: 14
                anchors.right: interruptor.left
                anchors.rightMargin: 16
                anchors.verticalCenter: parent.verticalCenter
                spacing: 3

                Text {
                    text: Estilo.t("Modo Phantom", "Phantom Mode") + "  ·  "
                        + (paso.esperando ? Estilo.t("un momento…", "one moment…")
                                          : (paso.phantom ? Estilo.t("encendido", "on") : Estilo.t("apagado", "off")))
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 15
                    font.weight: Font.DemiBold
                }

                Text {
                    width: parent.width
                    text: Estilo.t("Todo lo que sale del equipo va por Tor y lo que no puede, se bloquea. Es más lento: los juegos y las descargas grandes van mal mientras esté encendido.",
                                   "Everything leaving the computer goes through Tor, and whatever can't is blocked. It's slower: games and big downloads work poorly while it's on.")
                    color: Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    wrapMode: Text.WordWrap
                }
            }

            Interruptor {
                id: interruptor
                anchors.right: parent.right
                anchors.rightMargin: 20
                anchors.verticalCenter: parent.verticalCenter
                encendido: paso.phantom
                ocupado: paso.esperando
                descripcion: Estilo.t("Modo Phantom", "Phantom Mode")
                onCambiado: (valor) => {
                    paso.esperando = true;
                    paso.despegue.pedir("phantom", valor ? "on" : "off");
                }
            }
        }

        Item { Layout.fillHeight: true }
    }
}
