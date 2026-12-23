/*
    La intensidad, en tres pesas: mientras más pesado el agujero, más se traga. Con clic o con
    las flechas del teclado.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

FocusScope {
    id: pesas

    readonly property var niveles: ["suave", "normal", "estricta"]
    property string nivel: "normal"
    property bool activa: true
    property bool calma: false
    readonly property var nombres: ({ suave: Estilo.t("Suave", "Gentle"), normal: Estilo.t("Normal", "Normal"), estricta: Estilo.t("Estricta", "Strict") })
    readonly property var detalles: ({
        suave: Estilo.t("Solo lo que no hace falta en ningún lado.", "Only what no site ever needs."),
        normal: Estilo.t("Atrapa casi todo sin romper páginas.", "Catches almost everything without breaking pages."),
        estricta: Estilo.t("Atrapa más, pero algún sitio podría fallar.", "Catches more, but some sites may break.")
    })
    signal elegida(string cual)

    activeFocusOnTab: true
    Accessible.role: Accessible.Slider
    Accessible.name: Estilo.t("Intensidad: ", "Strength: ") + nombres[nivel]
    Keys.onLeftPressed: mover(-1)
    Keys.onRightPressed: mover(1)

    function mover(paso) {
        const i = Math.max(0, Math.min(2, niveles.indexOf(nivel) + paso));
        if (activa && niveles[i] !== nivel) {
            elegida(niveles[i]);
        }
    }

    // La repisa: un canto de metal donde descansan.
    Rectangle {
        y: 88
        width: parent.width
        height: 3
        radius: 1.5
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.34) }
            GradientStop { position: 1; color: Qt.rgba(1, 1, 1, 0.05) }
        }
    }

    Repeater {
        model: pesas.niveles

        Item {
            id: pesa
            required property string modelData
            required property int index
            readonly property bool puesta: pesas.nivel === modelData
            x: index * pesas.width / 3
            width: pesas.width / 3
            height: pesas.height

            // La luz del disco, sobre la que está puesta.
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                y: 14
                width: 104
                height: 76
                radius: 38
                opacity: pesa.puesta ? 1 : 0
                gradient: Gradient {
                    GradientStop { position: 0; color: "transparent" }
                    GradientStop { position: 1; color: Qt.rgba(0.957, 0.447, 0.714, 0.34) }
                }
                Behavior on opacity { NumberAnimation { duration: 300 } }
            }

            Image {
                id: metal
                anchors.horizontalCenter: parent.horizontalCenter
                source: Qt.resolvedUrl("../images/pesa-" + pesa.modelData + ".png")
                width: implicitWidth / 2
                height: implicitHeight / 2
                y: 95 - height - (pesa.puesta ? 0 : raton.containsMouse && pesas.activa ? 4 : 0)
                opacity: pesa.puesta ? 1 : raton.containsMouse && pesas.activa ? 0.85 : 0.50
                mipmap: true
                Behavior on opacity { NumberAnimation { duration: 240 } }
                Behavior on y { enabled: !pesas.calma; NumberAnimation { duration: 420; easing.type: Easing.OutBounce } }
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                y: 96
                text: pesas.nombres[pesa.modelData]
                color: pesa.puesta ? "#FFFFFF" : Qt.rgba(0.91, 0.90, 1, 0.74)
                font.family: Estilo.letra
                font.pixelSize: 13
                font.weight: pesa.puesta ? Font.Bold : Font.Medium
                font.underline: pesa.puesta && pesas.activeFocus
            }

            MouseArea {
                id: raton
                anchors.fill: parent
                hoverEnabled: true
                enabled: pesas.activa
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    pesas.forceActiveFocus();
                    if (!pesa.puesta) {
                        pesas.elegida(pesa.modelData);
                    }
                }
            }
        }
    }

    Text {
        y: 117
        width: parent.width
        text: pesas.detalles[pesas.nivel]
        color: Qt.rgba(0.91, 0.90, 1, 0.72)
        font.family: Estilo.letra
        font.pixelSize: 12
        horizontalAlignment: Text.AlignHCenter
        elide: Text.ElideRight
    }
}
