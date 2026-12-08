/*
    Sonando ahora: lo que suena en cualquier app (las que hablan MPRIS, como casi
    todos los reproductores y navegadores) sobre un vinilo que gira con la galaxia.
    La portada va en el centro del disco.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.private.mpris as Mpris
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    readonly property var jugador: mpris2Model ? mpris2Model.currentPlayer : null
    readonly property int estado: jugador ? jugador.playbackStatus : 0
    readonly property bool hay: estado > Mpris.PlaybackStatus.Stopped
    readonly property bool sonando: estado === Mpris.PlaybackStatus.Playing
    readonly property string titulo: jugador ? jugador.track : ""
    readonly property string artista: jugador ? jugador.artist : ""
    readonly property string album: jugador ? jugador.album : ""
    readonly property string portada: jugador ? jugador.artUrl : ""
    // MPRIS cuenta en microsegundos.
    readonly property real largo: jugador ? jugador.length / 1000000 : 0
    readonly property real posicion: jugador ? jugador.position / 1000000 : 0
    property real giro: 0

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "media-album-cover"
    toolTipMainText: hay ? titulo : Estilo.t("Nada suena ahora", "Nothing playing")
    toolTipSubText: hay ? artista : ""

    Mpris.Mpris2Model {
        id: mpris2Model
    }

    Timer {
        interval: 1000
        repeat: true
        running: raiz.sonando
        onTriggered: raiz.jugador.updatePosition()
    }

    // 33⅓ vueltas por minuto, como un disco de verdad; en pausa se queda donde iba.
    NumberAnimation on giro {
        from: 0
        to: 360
        duration: 1800
        loops: Animation.Infinite
        running: raiz.hay
        paused: running && !raiz.sonando
    }

    fullRepresentation: Item {
        Layout.preferredWidth: 384
        Layout.preferredHeight: 198
        Layout.minimumWidth: 330
        Layout.minimumHeight: 180

        Tarjeta {
            anchors.fill: parent
            anchors.margins: 12
            anchors.bottomMargin: 18

            RowLayout {
                anchors.fill: parent
                spacing: 16

                // El disco: vinilo, galaxia y portada giran juntos.
                Item {
                    Layout.preferredWidth: 110
                    Layout.preferredHeight: 110
                    Layout.alignment: Qt.AlignVCenter

                    Item {
                        anchors.fill: parent
                        rotation: raiz.giro

                        Rectangle {
                            anchors.centerIn: parent
                            width: parent.width * 0.38
                            height: width
                            radius: width / 2
                            gradient: Gradient {
                                GradientStop { position: 0; color: "#2A2465" }
                                GradientStop { position: 1; color: "#100E2C" }
                            }
                        }

                        Image {
                            id: portada
                            anchors.centerIn: parent
                            width: parent.width * 0.38
                            height: width
                            source: raiz.portada
                            visible: false
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                            sourceSize.width: 96
                            sourceSize.height: 96
                        }

                        Rectangle {
                            id: mascara
                            anchors.fill: portada
                            radius: width / 2
                            visible: false
                            layer.enabled: true
                        }

                        MultiEffect {
                            anchors.fill: portada
                            source: portada
                            visible: raiz.portada !== "" && portada.status === Image.Ready
                            maskEnabled: true
                            maskSource: mascara
                        }

                        Image {
                            anchors.fill: parent
                            source: Estilo.imagen("vinilo")
                        }

                        Image {
                            anchors.fill: parent
                            source: Estilo.imagen("galaxia")
                            opacity: raiz.hay ? 0.55 : 0.3
                        }
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    spacing: 5

                    Text {
                        text: Estilo.t("Sonando ahora", "Now playing")
                        color: Estilo.textoSuave
                        font.family: Estilo.letra
                        font.pixelSize: 12
                    }

                    Text {
                        Layout.fillWidth: true
                        text: raiz.hay ? raiz.titulo : Estilo.t("Nada suena ahora", "Nothing playing")
                        color: Estilo.texto
                        font.family: Estilo.letraTitulos
                        font.pixelSize: 16
                        font.letterSpacing: 0.6
                        elide: Text.ElideRight
                        maximumLineCount: 2
                        wrapMode: Text.Wrap

                        MouseArea {
                            anchors.fill: parent
                            enabled: raiz.hay && raiz.jugador.canRaise
                            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                            onClicked: raiz.jugador.Raise()
                        }
                    }

                    Text {
                        Layout.fillWidth: true
                        text: raiz.hay ? [raiz.artista, raiz.album].filter(t => t !== "").join(" · ")
                                       : Estilo.t("Pon música en cualquier app y aparece aquí.",
                                                  "Play music in any app and it shows up here.")
                        color: Estilo.textoSuave
                        font.family: Estilo.letra
                        font.pixelSize: 13
                        elide: Text.ElideRight
                        wrapMode: raiz.hay ? Text.NoWrap : Text.Wrap
                        maximumLineCount: 2
                    }

                    // Avance: de cian a violeta.
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.topMargin: 4
                        visible: raiz.hay && raiz.largo > 0
                        height: 4
                        radius: 2
                        color: Estilo.filo

                        Rectangle {
                            width: parent.width * Math.max(0, Math.min(1, raiz.posicion / raiz.largo))
                            height: parent.height
                            radius: 2
                            gradient: Gradient {
                                orientation: Gradient.Horizontal
                                GradientStop { position: 0; color: Estilo.cian }
                                GradientStop { position: 1; color: Estilo.violeta }
                            }
                        }
                    }

                    Item { Layout.fillHeight: true }

                    RowLayout {
                        visible: raiz.hay
                        spacing: 8

                        Boton {
                            icono: "media-skip-backward"
                            descripcion: Estilo.t("Anterior", "Previous")
                            redondo: true
                            color: "transparent"
                            enabled: raiz.jugador ? raiz.jugador.canGoPrevious : false
                            opacity: enabled ? 1 : 0.4
                            onClicked: raiz.jugador.Previous()
                        }

                        Boton {
                            icono: raiz.sonando ? "media-playback-pause" : "media-playback-start"
                            descripcion: raiz.sonando ? Estilo.t("Pausa", "Pause") : Estilo.t("Reproducir", "Play")
                            destacado: true
                            redondo: true
                            implicitHeight: 38
                            onClicked: raiz.jugador.PlayPause()
                        }

                        Boton {
                            icono: "media-skip-forward"
                            descripcion: Estilo.t("Siguiente", "Next")
                            redondo: true
                            color: "transparent"
                            enabled: raiz.jugador ? raiz.jugador.canGoNext : false
                            opacity: enabled ? 1 : 0.4
                            onClicked: raiz.jugador.Next()
                        }

                        Item { Layout.fillWidth: true }

                        Text {
                            visible: raiz.largo > 0
                            text: Estilo.minutos(raiz.posicion) + " / " + Estilo.minutos(raiz.largo)
                            color: Estilo.textoSuave
                            font.family: Estilo.letra
                            font.pixelSize: 12
                        }
                    }
                }
            }
        }
    }
}
