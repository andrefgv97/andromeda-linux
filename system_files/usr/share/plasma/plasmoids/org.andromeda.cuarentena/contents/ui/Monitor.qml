/*
    El monitor de la máquina desechable: lo que el programa cree que es tu pantalla. Un clic
    aquí le llega a él, y lo que teclees también; nada regresa.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: monitor

    property string archivo: ""
    property int numero: 0
    property bool calma: false
    signal clic(real x, real y, int boton)
    signal tecla(string nombre)
    signal texto(string letras)

    activeFocusOnTab: true

    BorderImage {
        anchors.fill: parent
        anchors.margins: -44
        source: Estilo.imagen("sombra")
        border { left: 72; top: 72; right: 72; bottom: 72 }
    }

    // La carcasa: plástico violeta oscuro, con la luz arriba.
    Rectangle {
        anchors.fill: parent
        radius: 16
        border.width: monitor.activeFocus ? 2 : 1
        border.color: monitor.activeFocus ? Estilo.cian : Qt.rgba(1, 1, 1, 0.22)
        gradient: Gradient {
            GradientStop { position: 0; color: "#5B5390" }
            GradientStop { position: 0.06; color: "#3A3368" }
            GradientStop { position: 0.9; color: "#1F1A42" }
            GradientStop { position: 1; color: "#120E2C" }
        }
    }

    Rectangle {
        id: cristal
        anchors { left: parent.left; right: parent.right; top: parent.top; bottom: pie.top; margins: 12; bottomMargin: 8 }
        radius: 6
        color: "#05040F"
        border.width: 2
        border.color: Qt.rgba(0, 0, 0, 0.7)
        clip: true

        Image {
            id: imagen
            anchors.centerIn: parent
            width: Math.min(parent.width - 4, (parent.height - 4) * 1.6)
            height: width / 1.6
            source: monitor.archivo === "" ? "" : "file://" + monitor.archivo + "?" + monitor.numero
            cache: false
            mipmap: true

            MouseArea {
                anchors.fill: parent
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                cursorShape: Qt.CrossCursor
                onClicked: (m) => {
                    monitor.forceActiveFocus();
                    monitor.clic(m.x * 1024 / width, m.y * 640 / height, m.button === Qt.RightButton ? 2 : 1);
                }
            }
        }

        // Líneas de barrido y el reflejo del vidrio.
        Column {
            anchors.fill: parent
            visible: !monitor.calma
            opacity: 0.10
            Repeater {
                model: Math.max(0, Math.floor(cristal.height / 3))
                Item {
                    width: cristal.width
                    height: 3
                    Rectangle { width: parent.width; height: 1; color: "#000000" }
                }
            }
        }

        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.10) }
                GradientStop { position: 0.35; color: Qt.rgba(1, 1, 1, 0.015) }
                GradientStop { position: 1; color: Qt.rgba(1, 1, 1, 0) }
            }
        }
    }

    Item {
        id: pie
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 18; rightMargin: 18; bottomMargin: 8 }
        height: 18

        Rectangle {
            id: foco
            width: 9
            height: 9
            radius: 5
            anchors.verticalCenter: parent.verticalCenter
            color: "#FF4D7A"
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, 0.4)

            SequentialAnimation on opacity {
                running: !monitor.calma && monitor.visible
                loops: Animation.Infinite
                NumberAnimation { to: 0.35; duration: 700 }
                NumberAnimation { to: 1; duration: 700 }
            }
        }

        Text {
            anchors { left: foco.right; leftMargin: 8; verticalCenter: parent.verticalCenter }
            text: Estilo.t("Lo que ve el programa. Puedes darle clic.", "What the program sees. You can click on it.")
            color: Estilo.textoSuave
            font.family: Estilo.letra
            font.pixelSize: 12
        }
    }

    Keys.onPressed: (e) => {
        const especiales = {};
        especiales[Qt.Key_Return] = "return"; especiales[Qt.Key_Enter] = "return"; especiales[Qt.Key_Backspace] = "backspace"; especiales[Qt.Key_Delete] = "delete";
        especiales[Qt.Key_Up] = "up"; especiales[Qt.Key_Down] = "down"; especiales[Qt.Key_Left] = "left"; especiales[Qt.Key_Right] = "right"; especiales[Qt.Key_Space] = "space";
        if (especiales[e.key]) {
            monitor.tecla(especiales[e.key]);
            e.accepted = true;
        } else if (e.text.length === 1 && e.text >= " ") {
            monitor.texto(e.text);
            e.accepted = true;
        }
    }

    Accessible.role: Accessible.Graphic
    Accessible.name: Estilo.t("Pantalla de la máquina desechable", "Screen of the disposable machine")
}
