/*
    La muestra de un fondo en la galería: su foto y, al pasarle el puntero, el fondo de verdad en chiquito.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Effects
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

QQC2.AbstractButton {
    id: muestra

    required property var fondo
    property bool es: true
    property bool elegida: false
    readonly property string lengua: es ? "es" : "en"
    readonly property real redondo: Kirigami.Units.cornerRadius * 1.6

    text: fondo.nombre[lengua]
    checkable: false
    padding: 0
    Accessible.role: Accessible.RadioButton
    Accessible.name: text + ". " + fondo.detalle[lengua]
    Accessible.checked: elegida

    QQC2.ToolTip.text: fondo.detalle[lengua]
    QQC2.ToolTip.visible: hovered && !contentItem.cabe
    QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay

    contentItem: ColumnLayout {
        readonly property bool cabe: !detalle.truncated
        spacing: Kirigami.Units.smallSpacing

        Item {
            id: cuadro
            Layout.fillWidth: true
            Layout.preferredHeight: width * 9 / 16

            Item {
                id: imagen
                anchors.fill: parent
                visible: false
                layer.enabled: true

                Image {
                    anchors.fill: parent
                    source: Qt.resolvedUrl("../images/chicas/" + muestra.fondo.id + ".jpg")
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true
                    smooth: true
                    mipmap: true
                }
                Loader {
                    id: viva
                    anchors.fill: parent
                    active: false
                    opacity: 0
                    sourceComponent: Motor {
                        enGaleria: true
                        cual: muestra.fondo.id
                    }
                    Behavior on opacity { NumberAnimation { duration: 400 } }
                }
            }
            Rectangle {
                id: molde
                anchors.fill: parent
                radius: muestra.redondo
                visible: false
                layer.enabled: true
                antialiasing: true
            }
            MultiEffect {
                anchors.fill: parent
                source: imagen
                maskEnabled: true
                maskSource: molde
                maskThresholdMin: 0.5
                maskSpreadAtMin: 1.0
            }
            // El canto de la tarjeta; el de la elegida se enciende con el color de su fondo.
            Rectangle {
                anchors.fill: parent
                radius: muestra.redondo
                color: "transparent"
                antialiasing: true
                border.width: 1
                border.color: Qt.alpha(Kirigami.Theme.textColor, muestra.hovered ? 0.5 : 0.22)
            }
            Rectangle {
                anchors.fill: parent
                anchors.margins: -4
                radius: muestra.redondo + 4
                visible: muestra.elegida || muestra.visualFocus
                color: "transparent"
                antialiasing: true
                border.width: muestra.elegida ? 3 : 2
                border.color: Kirigami.Theme.highlightColor
            }
            Rectangle {
                visible: muestra.elegida
                anchors { right: parent.right; bottom: parent.bottom; margins: Kirigami.Units.smallSpacing * 1.5 }
                width: Kirigami.Units.iconSizes.small + Kirigami.Units.smallSpacing * 2
                height: width
                radius: width / 2
                color: Kirigami.Theme.highlightColor
                border.width: 1
                border.color: Qt.rgba(1, 1, 1, 0.4)

                Kirigami.Icon {
                    anchors.centerIn: parent
                    width: Kirigami.Units.iconSizes.small
                    height: width
                    source: "checkmark-symbolic"
                    color: Kirigami.Theme.highlightedTextColor
                    isMask: true
                }
            }
        }

        QQC2.Label {
            Layout.fillWidth: true
            text: muestra.text
            font.weight: Font.DemiBold
            elide: Text.ElideRight
        }
        QQC2.Label {
            id: detalle
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            text: muestra.fondo.detalle[muestra.lengua]
            font: Kirigami.Theme.smallFont
            opacity: 0.75
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }
    }

    // Medio segundo encima y el fondo cobra vida.
    Timer {
        interval: 450
        running: muestra.hovered
        onTriggered: {
            viva.active = true;
            viva.opacity = 1;
        }
    }
    onHoveredChanged: {
        if (!hovered) {
            viva.opacity = 0;
            guarda.restart();
        }
    }
    Timer {
        id: guarda
        interval: 450
        onTriggered: viva.active = muestra.hovered && viva.active
    }
}
