/*
    Botón de los widgets de Andromeda. En Andromeda cósmico, texto o ícono sobre un hueco de
    cristal, y el destacado en violeta con brillo arriba; en los demás temas, la tecla de cada uno.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.ksvg as KSvg

Item {
    id: boton

    property string texto: ""
    property string icono: ""
    property string descripcion: texto
    property bool destacado: false
    property bool redondo: false
    property int letra: 13                   // el tamaño del texto; el botón crece con él
    property var color: null                 // «transparent»: sin fondo, solo su ícono
    property var filo: null                  // la orilla, cuando dice algo (una salida que está sonando)
    property real radius: redondo ? height / 2 : 9
    readonly property bool liso: color !== null && Qt.color(color).a === 0
    signal clicked()
    signal pressAndHold()

    implicitWidth: redondo ? implicitHeight : Math.max(34, rotulo.implicitWidth + (icono ? 34 : 20) + (letra - 13) * 4)
    implicitHeight: 32
    activeFocusOnTab: true

    Loader {
        anchors.fill: parent
        sourceComponent: Estilo.vestido ? tecla : cristal
    }

    Component {
        id: tecla

        Item {
            // Redonda: una pieza completa. Larga: el marco de los botones del tema.
            KSvg.SvgItem {
                anchors.fill: parent
                visible: boton.redondo && !boton.liso
                imagePath: "widgets/button"
                elementId: "redondo-" + (boton.destacado ? "principal-" : "") + (area.pressed ? "pressed" : "normal")
            }

            KSvg.FrameSvgItem {
                anchors.fill: parent
                visible: !boton.redondo && !boton.liso
                imagePath: Estilo.mudando ? "" : "widgets/button"
                prefix: (boton.destacado ? "principal-" : "") + (area.pressed ? "pressed" : "normal")
            }

            Rectangle {
                anchors.fill: parent
                anchors.margins: boton.liso ? 0 : 1
                anchors.bottomMargin: boton.liso ? 0 : 3
                radius: boton.redondo ? width / 2 : 5
                color: "#FFFFFF"
                opacity: area.containsMouse && !area.pressed ? 0.12 : 0
                Behavior on opacity { NumberAnimation { duration: 90 } }
            }

            Rectangle {
                anchors.fill: parent
                visible: boton.activeFocus || !!boton.filo
                radius: boton.redondo ? width / 2 : 6
                color: "transparent"
                border.width: 2
                border.color: boton.activeFocus ? Estilo.cian : boton.filo || "transparent"
            }
        }
    }

    Component {
        id: cristal

        Rectangle {
            radius: boton.radius
            color: boton.color !== null ? boton.color
                 : boton.destacado ? Qt.rgba(0.545, 0.361, 0.965, area.pressed ? 0.95 : (area.containsMouse ? 0.85 : 0.75))
                                   : Qt.rgba(0.91, 0.90, 1, area.pressed ? 0.2 : (area.containsMouse ? 0.13 : 0.08))
            border.width: boton.activeFocus ? 2 : 1
            border.color: boton.activeFocus ? Estilo.cian : boton.filo ? boton.filo : Qt.rgba(1, 1, 1, boton.destacado ? 0.3 : 0.1)

            // Brillo de gota en el botón destacado.
            Rectangle {
                visible: boton.destacado
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 2 }
                height: parent.height / 2 - 2
                radius: parent.radius - 2
                gradient: Gradient {
                    GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.32) }
                    GradientStop { position: 1; color: Qt.rgba(1, 1, 1, 0.02) }
                }
            }
        }
    }

    Row {
        anchors.centerIn: parent
        // La tecla tiene canto abajo: su cara está un punto más arriba, y al apretarla baja.
        anchors.verticalCenterOffset: Estilo.vestido && !boton.liso ? (area.pressed ? 1 : -1) : 0
        spacing: 6

        Kirigami.Icon {
            visible: boton.icono !== ""
            source: boton.icono
            width: 16
            height: 16
            anchors.verticalCenter: parent.verticalCenter
            color: rotulo.color
            isMask: true
        }

        Text {
            id: rotulo
            visible: boton.texto !== ""
            text: boton.texto
            color: Estilo.vestido && !boton.liso ? (boton.destacado ? Estilo.este.sobrePrincipal || "#FFFFFF" : Estilo.este.sobreTecla || Estilo.texto) : Estilo.texto
            style: boton.liso ? Text.Normal : Estilo.grabado(rotulo.color)
            styleColor: Estilo.este.relieve || "transparent"
            font.family: Estilo.letra
            font.pixelSize: boton.letra
            font.weight: Font.DemiBold
            anchors.verticalCenter: parent.verticalCenter
        }
    }

    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: boton.clicked()
        onPressAndHold: boton.pressAndHold()
    }

    Keys.onSpacePressed: boton.clicked()
    Keys.onReturnPressed: boton.clicked()
    Accessible.role: Accessible.Button
    Accessible.name: boton.descripcion
    Accessible.onPressAction: boton.clicked()
}
