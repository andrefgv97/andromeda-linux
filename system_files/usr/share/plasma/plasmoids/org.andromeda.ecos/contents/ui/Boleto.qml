/*
    La clave de recuperación, en un boleto de papel con su talón: para copiarla a mano o
    imprimirla, y guardarla lejos del disco.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: boleto

    property string clave: ""
    implicitHeight: 148

    Rectangle {
        anchors.fill: papel
        anchors.topMargin: 6
        anchors.bottomMargin: -7
        radius: 12
        color: Qt.rgba(0, 0, 0, 0.42)
    }

    Rectangle {
        id: papel
        anchors.fill: parent
        radius: 12
        clip: true
        gradient: Gradient {
            GradientStop { position: 0; color: "#F3EBD7" }
            GradientStop { position: 1; color: "#DACDAE" }
        }

        Image {
            anchors.fill: parent
            anchors.margins: 5
            source: "file:///usr/share/plasma/plasmoids/org.andromeda.cuarentena/contents/images/papel.png"
            fillMode: Image.PreserveAspectCrop
            opacity: 0.75
        }

        Rectangle { width: parent.width; height: 25; topLeftRadius: 12; topRightRadius: 12; color: "#4C2FA0" }

        Text {
            x: 18
            y: 6
            text: Estilo.t("ADMITE UNA VUELTA AL PASADO", "ADMIT ONE, TO THE PAST")
            color: "#F3EBD7"
            font.family: Estilo.letraTitulos
            font.pixelSize: 11
            font.weight: Font.Bold
            font.letterSpacing: 1.6
        }

        TextEdit {
            id: letras
            anchors { left: parent.left; right: talon.left; leftMargin: 18; rightMargin: 8; verticalCenter: parent.verticalCenter; verticalCenterOffset: 12 }
            text: boleto.clave.split("-").length === 6 ? boleto.clave.split("-").slice(0, 3).join("-") + "-\n" + boleto.clave.split("-").slice(3).join("-") : boleto.clave
            readOnly: true
            selectByMouse: true
            color: "#241B45"
            selectionColor: "#8B5CF6"
            font.family: "Nimbus Mono PS"
            font.pixelSize: 22
            font.weight: Font.Bold
            font.letterSpacing: 1
            Accessible.name: Estilo.t("Clave de recuperación", "Recovery key")
        }

        // El talón: perforado, con el sello de la galaxia.
        Column {
            id: talon
            anchors { right: parent.right; rightMargin: 96 }
            y: 28
            spacing: 5
            Repeater {
                model: 14
                Rectangle { width: 3; height: 4; radius: 1.5; color: Qt.rgba(0.14, 0.1, 0.27, 0.5) }
            }
        }

        Image {
            anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter; verticalCenterOffset: 12 }
            width: 74
            height: 74
            source: "file:///usr/share/plasma/wallpapers/org.andromeda.cosmos/contents/images/disco.png"
            sourceSize.width: 160
            opacity: 0.8
            rotation: -14
        }
    }

    // Las muescas de los lados.
    Repeater {
        model: 2
        Rectangle {
            required property int index
            width: 22
            height: 22
            radius: 11
            x: index === 0 ? -11 : boleto.width - 11
            y: boleto.height / 2 - 4
            color: "#17133A"
        }
    }
}
