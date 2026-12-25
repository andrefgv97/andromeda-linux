/*
    Estación 1, «Conoce»: lo que hace distinta a Andromeda, en seis ventanitas.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.andromeda.estilo

Item {
    id: paso

    property var despegue
    readonly property var cosas: [
        {
            tipo: "imagen",
            imagen: Qt.resolvedUrl("../images/cubo.jpg"),
            titulo: Estilo.t("El Cubo", "The Cube"),
            texto: Estilo.t("Seis escritorios en uno, y lugar para los tuyos. Se abre con Ctrl + Alt + C.",
                            "Six desktops in one, and room for your own. It opens with Ctrl + Alt + C.")
        },
        {
            tipo: "imagen",
            imagen: "file:///usr/share/plasma/plasmoids/org.andromeda.estudio/contents/images/vista.jpg",
            titulo: Estilo.t("Modo Estudio", "Studio Mode"),
            texto: Estilo.t("La luz morada de la barra: un clic y el equipo se dedica a grabar.",
                            "The purple light on the top bar: one click and the computer is all about recording.")
        },
        {
            tipo: "widgets",
            titulo: Estilo.t("Widgets para músicos", "Widgets for musicians"),
            texto: Estilo.t("Metrónomo, afinador, ideas grabadas, letras y sesiones, en tu escritorio.",
                            "Metronome, tuner, recorded ideas, lyrics and sessions on your desktop.")
        },
        {
            tipo: "imagen",
            imagen: Qt.resolvedUrl("../images/constelaciones.jpg"),
            titulo: Estilo.t("Constelaciones", "Constellations"),
            texto: Estilo.t("Abre una canción y vuelven todas sus ventanas, con tu nota para hoy.",
                            "Open a song and all its windows come back, with your note for today.")
        },
        {
            tipo: "imagen",
            imagen: "file:///usr/share/plasma/plasmoids/org.andromeda.ambiente/contents/images/vista.jpg",
            titulo: Estilo.t("Ambiente y música", "Ambience and music"),
            texto: Estilo.t("El caracol y la cajita de la barra: lluvia, una chimenea… y una pieza lenta por tema.",
                            "The shell and the music box on the bar: rain, a fireplace… and a slow piece per theme.")
        },
        {
            tipo: "phantom",
            titulo: Estilo.t("Modo Phantom", "Phantom Mode"),
            texto: Estilo.t("Un interruptor para que todo salga por la red Tor, y un navegador privado.",
                            "One switch sends everything through Tor, plus a private browser.")
        }
    ]

    ColumnLayout {
        anchors.fill: parent
        spacing: 18

        Encabezado {
            Layout.fillWidth: true
            titulo: Estilo.t("Conoce Andromeda", "Meet Andromeda")
            detalle: Estilo.t("Un Linux hecho para músicos, que también sabe jugar y crear.",
                              "A Linux made for musicians that also knows how to play and create.")
        }

        GridLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            columns: 3
            rowSpacing: 14
            columnSpacing: 14

            Repeater {
                model: paso.cosas

                Hueco {
                    id: ventanita
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    vivo: zona.containsMouse

                    // La «pantallita» de arriba, como un monitor dentro de la tarjeta.
                    Rectangle {
                        id: pantalla
                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 7 }
                        height: Math.min(96, parent.height * 0.5)
                        color: "#120E2E"
                        clip: true

                        Image {
                            visible: ventanita.modelData.tipo === "imagen"
                            anchors.fill: parent
                            source: visible ? ventanita.modelData.imagen : ""
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                            smooth: true
                            scale: zona.containsMouse ? 1.06 : 1

                            Behavior on scale { NumberAnimation { duration: 900; easing.type: Easing.OutCubic } }
                        }

                        // Los widgets: el disco, el metrónomo, el botón de grabar y el cielo.
                        Rectangle {
                            visible: ventanita.modelData.tipo === "widgets"
                            anchors.fill: parent
                            gradient: Gradient {
                                GradientStop { position: 0; color: "#2B2068" }
                                GradientStop { position: 1; color: "#120E2E" }
                            }

                            Row {
                                anchors.centerIn: parent
                                spacing: 18
                                scale: Math.min(1, (pantalla.width - 20) / width) * (zona.containsMouse ? 1.06 : 1)

                                Behavior on scale { NumberAnimation { duration: 900; easing.type: Easing.OutCubic } }

                                Image {
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: 70
                                    height: 70
                                    source: Estilo.imagen("vinilo")
                                    rotation: giro.angulo
                                }
                                Image {
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: 50
                                    height: 75
                                    source: Estilo.imagen("metronomo")
                                }
                                Image {
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: 50
                                    height: 50
                                    source: Estilo.imagen("grabar")
                                }
                                Image {
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: 70
                                    height: 70
                                    source: Estilo.imagen("cielo")
                                }
                            }
                        }

                        // Modo Phantom: el fantasma y el camino por tres saltos de la red Tor.
                        Rectangle {
                            visible: ventanita.modelData.tipo === "phantom"
                            anchors.fill: parent
                            gradient: Gradient {
                                GradientStop { position: 0; color: "#24184F" }
                                GradientStop { position: 1; color: "#0E0B24" }
                            }

                            Repeater {
                                model: 3

                                Item {
                                    id: salto
                                    required property int index
                                    readonly property real tramo: (pantalla.width - 80) / 2
                                    x: 40 + index * tramo
                                    y: pantalla.height / 2

                                    // Puntos del camino hacia el siguiente salto.
                                    Repeater {
                                        model: salto.index < 2 ? Math.max(0, Math.floor(salto.tramo / 10)) : 0

                                        Rectangle {
                                            required property int index
                                            x: 8 + index * 10
                                            y: -1
                                            width: 3
                                            height: 2
                                            radius: 1
                                            color: Estilo.rosa
                                            opacity: 0.55
                                        }
                                    }

                                    Rectangle {
                                        x: -6
                                        y: -6
                                        width: 12
                                        height: 12
                                        radius: 6
                                        color: "#120E2E"
                                        border.width: 2
                                        border.color: Estilo.rosa
                                    }
                                }
                            }

                            Image {
                                anchors.centerIn: parent
                                width: 64
                                height: 64
                                sourceSize: Qt.size(128, 128)
                                source: "file:///usr/share/icons/hicolor/scalable/apps/andromeda-phantom.svg"
                                scale: zona.containsMouse ? 1.08 : 1

                                Behavior on scale { NumberAnimation { duration: 600; easing.type: Easing.OutBack } }
                            }
                        }

                        // El vidrio de la pantallita: un reflejo y el filo.
                        Rectangle {
                            anchors.fill: parent
                            gradient: Gradient {
                                GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.1) }
                                GradientStop { position: 0.4; color: Qt.rgba(1, 1, 1, 0) }
                            }
                            border.width: 1
                            border.color: Qt.rgba(1, 1, 1, 0.14)
                        }
                    }

                    Column {
                        anchors { left: parent.left; right: parent.right; top: pantalla.bottom; margins: 14 }
                        anchors.topMargin: 10
                        spacing: 4

                        Text {
                            width: parent.width
                            text: ventanita.modelData.titulo
                            color: Estilo.texto
                            font.family: Estilo.letra
                            font.pixelSize: 15
                            font.weight: Font.DemiBold
                            elide: Text.ElideRight
                        }

                        Text {
                            width: parent.width
                            text: ventanita.modelData.texto
                            color: Estilo.textoSuave
                            font.family: Estilo.letra
                            font.pixelSize: 13
                            wrapMode: Text.WordWrap
                            maximumLineCount: 3
                            elide: Text.ElideRight
                        }
                    }

                    MouseArea {
                        id: zona
                        anchors.fill: parent
                        hoverEnabled: true
                        acceptedButtons: Qt.NoButton
                    }

                    Accessible.role: Accessible.StaticText
                    Accessible.name: modelData.titulo + ". " + modelData.texto
                }
            }
        }
    }

    // El disco de la ventanita de widgets gira despacio, como en el widget «Sonando».
    QtObject {
        id: giro
        property real angulo: 0
    }

    NumberAnimation {
        target: giro
        property: "angulo"
        from: 0
        to: 360
        duration: 9000
        loops: Animation.Infinite
        running: paso.visible && !(paso.despegue && paso.despegue.calma)
    }
}
