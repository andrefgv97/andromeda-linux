/*
    Cómo es la consola y qué cambia en el equipo mientras estás en ella.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Placa {
    id: acabados

    property var ajustes: ({})

    signal cambio(var cambios)

    titulo: Estilo.t("Tu consola", "Your console")
    ancho: 640

    component Rotulo: Text {
        color: "#b9b2a7"
        font.family: "B612"
        font.pixelSize: Math.round(14 * acabados.u)
        textFormat: Text.PlainText
    }

    // Una muestra del material, como las que manda la carpintería.
    component Muestra: Item {
        id: muestra
        property string dibujo: ""
        property string dice: ""
        property bool puesta: false
        property bool recostada: false           // las maderas se ven a lo largo
        signal elegida()
        width: (lista.width - 28 * acabados.u) / 3
        height: 92 * acabados.u
        activeFocusOnTab: true
        Accessible.role: Accessible.RadioButton
        Accessible.name: dice
        Accessible.checked: puesta
        Accessible.onPressAction: elegida()
        Keys.onSpacePressed: elegida()
        Keys.onReturnPressed: elegida()
        Item {
            anchors.fill: parent
            anchors.bottomMargin: 26 * acabados.u
            Item {
                anchors.fill: parent
                clip: true
                Image {
                    anchors.centerIn: parent
                    width: muestra.recostada ? parent.height * 1.02 : parent.width
                    height: muestra.recostada ? parent.width * 1.6 : parent.height
                    rotation: muestra.recostada ? 90 : 0
                    source: "imagenes/" + muestra.dibujo + ".webp"
                    fillMode: muestra.recostada ? Image.Stretch : Image.PreserveAspectCrop
                    mipmap: true
                }
            }
            Rectangle {
                anchors.fill: parent
                anchors.margins: muestra.puesta || muestra.activeFocus ? -4 * acabados.u : 0
                color: "transparent"
                radius: muestra.puesta ? 3 : 0
                border.width: muestra.puesta || muestra.activeFocus ? 2.5 : 1
                border.color: muestra.activeFocus ? "#ffffff" : muestra.puesta ? "#ff9a3d" : Qt.rgba(1, 1, 1, 0.25)
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            text: muestra.dice
            color: muestra.puesta ? "#ffb25c" : "#f1ebe0"
            font.family: "B612"
            font.weight: muestra.puesta ? Font.Bold : Font.Normal
            font.pixelSize: Math.round(14 * acabados.u)
        }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: muestra.elegida() }
    }

    component Palanca: Item {
        id: palanca
        property string dice: ""
        property string detalle: ""
        property bool puesta: false
        signal movida()
        width: (lista.width - 16 * acabados.u) / 2
        height: 66 * acabados.u
        activeFocusOnTab: true
        Accessible.role: Accessible.CheckBox
        Accessible.name: dice
        Accessible.description: detalle
        Accessible.checked: puesta
        Accessible.onPressAction: movida()
        Keys.onSpacePressed: movida()
        Keys.onReturnPressed: movida()
        Image {
            // El centro de la palanca está en 136, 136 de 300.
            readonly property real k: 0.46 * acabados.u
            width: 300 * k
            height: width
            x: 24 * acabados.u - 136 * k
            y: parent.height / 2 - 136 * k
            source: palanca.puesta ? "imagenes/palanca-si.webp" : "imagenes/palanca-no.webp"
            mipmap: true
        }
        Rectangle { visible: palanca.activeFocus; anchors.fill: parent; color: "transparent"; radius: 6; border.width: 2; border.color: "#ff9a3d" }
        Column {
            x: 58 * acabados.u
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width - x
            spacing: 2 * acabados.u
            Text { width: parent.width; text: palanca.dice; color: palanca.puesta ? "#f1ebe0" : "#9b958c"; font.family: "B612"; font.weight: Font.Bold; font.pixelSize: Math.round(15 * acabados.u); elide: Text.ElideRight }
            Text { width: parent.width; text: palanca.detalle; color: "#a59e94"; font.family: "B612"; font.pixelSize: Math.round(12.5 * acabados.u); wrapMode: Text.Wrap; lineHeight: 0.98 }
        }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: palanca.movida() }
    }

    Column {
        id: lista
        width: parent.width
        spacing: 10 * acabados.u

        Rotulo { text: Estilo.t("El metal", "The metal") }
        Row {
            spacing: 14 * acabados.u
            Repeater {
                model: [["aluminio", Estilo.t("Aluminio", "Aluminium")], ["negro", Estilo.t("Negro", "Black")], ["crema", Estilo.t("Crema", "Cream")]]
                Muestra {
                    required property var modelData
                    dibujo: "panel-" + modelData[0]
                    dice: modelData[1]
                    puesta: (acabados.ajustes.panel || "aluminio") === modelData[0]
                    onElegida: acabados.cambio({ panel: modelData[0] })
                }
            }
        }
        Item { width: 1; height: 2 * acabados.u }
        Rotulo { text: Estilo.t("Los costados", "The sides") }
        Row {
            spacing: 14 * acabados.u
            Repeater {
                model: [["nogal", Estilo.t("Nogal", "Walnut")], ["maple", Estilo.t("Maple", "Maple")], ["ebano", Estilo.t("Ébano", "Ebony")]]
                Muestra {
                    required property var modelData
                    dibujo: "madera-" + modelData[0]
                    dice: modelData[1]
                    recostada: true
                    puesta: (acabados.ajustes.costados || "nogal") === modelData[0]
                    onElegida: acabados.cambio({ costados: modelData[0] })
                }
            }
        }
        Item { width: 1; height: 4 * acabados.u }
        Rotulo { text: Estilo.t("Mientras estás aquí", "While you are here") }
        Grid {
            columns: 2
            columnSpacing: 16 * acabados.u
            rowSpacing: 4 * acabados.u
            Palanca {
                dice: Estilo.t("Modo Estudio", "Studio Mode")
                detalle: Estilo.t("Baja latencia, para grabar sin cortes", "Low latency, to record without glitches")
                puesta: acabados.ajustes.estudio === true
                onMovida: acabados.cambio({ estudio: !puesta })
            }
            Palanca {
                dice: Estilo.t("Sin avisos", "No notifications")
                detalle: Estilo.t("Te esperan en el escritorio", "They wait for you on the desktop")
                puesta: acabados.ajustes.avisos === false
                onMovida: acabados.cambio({ avisos: puesta })
            }
            Palanca {
                dice: Estilo.t("Todo el rendimiento", "Full performance")
                detalle: Estilo.t("El procesador, al máximo", "The processor at its fastest")
                puesta: acabados.ajustes.energia === "toda"
                onMovida: acabados.cambio({ energia: puesta ? "equilibrada" : "toda" })
            }
            Palanca {
                dice: Estilo.t("Que siga sonando", "Keep it playing")
                detalle: Estilo.t("Bajito, en las otras caras", "Softly, on the other faces")
                puesta: acabados.ajustes.sigue === true
                onMovida: acabados.cambio({ sigue: !puesta })
            }
        }
    }
}
