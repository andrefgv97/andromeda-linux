/*
    Una foto instantánea de la pantalla del programa, prendida al expediente.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: instantanea

    property string archivo: ""
    property string pie: ""
    signal elegida()

    implicitWidth: 138
    implicitHeight: width * 0.625 + 30
    activeFocusOnTab: true

    Rectangle {
        anchors.fill: marco
        anchors.topMargin: 4
        anchors.leftMargin: 3
        anchors.rightMargin: -3
        anchors.bottomMargin: -5
        radius: 3
        color: Qt.rgba(0.12, 0.08, 0.22, 0.28)
    }

    Rectangle {
        id: marco
        anchors.fill: parent
        radius: 2
        border.width: instantanea.activeFocus ? 2 : 0
        border.color: Estilo.violeta
        gradient: Gradient {
            GradientStop { position: 0; color: "#FFFDF6" }
            GradientStop { position: 1; color: "#E9E2D2" }
        }

        Rectangle {
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 7 }
            height: width * 0.625
            color: "#0B0B1E"

            Image {
                anchors.fill: parent
                source: instantanea.archivo === "" ? "" : "file://" + instantanea.archivo
                sourceSize.width: 420
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
            }

            // El brillo del papel fotográfico.
            Rectangle {
                anchors.fill: parent
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.20) }
                    GradientStop { position: 0.4; color: Qt.rgba(1, 1, 1, 0.02) }
                    GradientStop { position: 1; color: Qt.rgba(1, 1, 1, 0.06) }
                }
            }
        }

        Text {
            anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; bottomMargin: 4 }
            text: instantanea.pie
            color: "#3A3158"
            font.family: "Nimbus Mono PS"
            font.pixelSize: 11
            font.weight: Font.Bold
        }
    }

    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: instantanea.elegida()
    }

    Keys.onReturnPressed: elegida()
    Keys.onSpacePressed: elegida()
    Accessible.role: Accessible.Button
    Accessible.name: Estilo.t("Ver la foto ", "See the picture ") + pie
    Accessible.onPressAction: elegida()
}
