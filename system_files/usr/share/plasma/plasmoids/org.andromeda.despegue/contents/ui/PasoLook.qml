/*
    Estación 2, «Tu look»: el fondo (la galaxia o la lluvia) y cuánto se mueve.
    Los cambios se aplican al momento con «andromeda tema».

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.andromeda.estilo

Item {
    id: paso

    property var despegue
    readonly property string fondo: despegue ? (despegue.estado.fondo || "") : ""
    readonly property string animacion: despegue ? (despegue.estado.animacion || "auto") : "auto"

    readonly property var fondos: [
        {
            clave: "galaxia",
            plugin: "org.andromeda.cosmos",
            imagen: "file:///usr/share/wallpapers/AndromedaCosmico/contents/screenshot.png",
            titulo: Estilo.t("Galaxia de Andrómeda", "Andromeda galaxy"),
            texto: Estilo.t("Gira despacio y las estrellas titilan.", "Spins slowly while the stars twinkle.")
        },
        {
            clave: "lluvia",
            plugin: "org.andromeda.lluvia",
            imagen: "file:///usr/share/wallpapers/AndromedaLluvia/contents/screenshot.png",
            titulo: Estilo.t("Lluvia de código y notas", "Code and notes rain"),
            texto: Estilo.t("Caen código y notas musicales.", "Code and music notes fall.")
        }
    ]

    readonly property var movimientos: [
        {
            clave: "on",
            nombre: Estilo.t("Siempre", "Always"),
            texto: Estilo.t("Se mueve siempre, también sin aceleración gráfica.",
                            "Always moves, even without graphics acceleration.")
        },
        {
            clave: "auto",
            nombre: Estilo.t("Automático", "Automatic"),
            texto: Estilo.t("Se mueve, salvo en máquinas virtuales sin aceleración gráfica.",
                            "Moves, except in virtual machines without graphics acceleration.")
        },
        {
            clave: "off",
            nombre: Estilo.t("Quieto", "Still"),
            texto: Estilo.t("Se queda quieto.", "Stays still.")
        }
    ]

    function elegirFondo(f) {
        if (fondo === f.plugin) {
            return;
        }
        despegue.cambiar("fondo", f.plugin);
        despegue.pedir("fondo", f.clave);
    }

    function elegirMovimiento(clave) {
        if (animacion === clave) {
            return;
        }
        despegue.cambiar("animacion", clave);
        despegue.pedir("animacion", clave);
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 16

        Encabezado {
            Layout.fillWidth: true
            titulo: Estilo.t("Tu look", "Your look")
            detalle: Estilo.t("Elige el fondo y cuánto se mueve. Lo cambias cuando quieras.",
                              "Pick the wallpaper and how much it moves. Change it whenever you like.")
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            Repeater {
                model: paso.fondos

                Hueco {
                    id: opcion
                    required property var modelData
                    readonly property bool elegido: paso.fondo === modelData.plugin
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    resaltado: elegido
                    vivo: zona.containsMouse
                    activeFocusOnTab: true

                    Rectangle {
                        id: vista
                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 8 }
                        height: Math.min(width * 9 / 16, opcion.height - 70)
                        color: "#120E2E"
                        clip: true

                        Image {
                            anchors.fill: parent
                            source: opcion.modelData.imagen
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                            smooth: true
                        }

                        Rectangle {
                            anchors.fill: parent
                            gradient: Gradient {
                                GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.1) }
                                GradientStop { position: 0.35; color: Qt.rgba(1, 1, 1, 0) }
                            }
                            border.width: 1
                            border.color: Qt.rgba(1, 1, 1, 0.14)
                        }

                        // La marca de elegido.
                        Rectangle {
                            visible: opcion.elegido
                            anchors { right: parent.right; top: parent.top; margins: 8 }
                            width: 26
                            height: 26
                            radius: 13
                            color: Estilo.cian
                            border.width: 2
                            border.color: Qt.rgba(1, 1, 1, 0.7)

                            Palomita {
                                anchors.centerIn: parent
                                width: 14
                                height: 14
                                color: Estilo.noche
                                grosor: 2.6
                            }
                        }
                    }

                    Column {
                        anchors { left: parent.left; right: parent.right; top: vista.bottom; margins: 14 }
                        anchors.topMargin: 10
                        spacing: 3

                        Text {
                            width: parent.width
                            text: opcion.modelData.titulo
                            color: Estilo.texto
                            font.family: Estilo.letra
                            font.pixelSize: 15
                            font.weight: Font.DemiBold
                            elide: Text.ElideRight
                        }

                        Text {
                            width: parent.width
                            text: opcion.elegido ? Estilo.t("Es tu fondo ahora.", "It's your wallpaper now.") : opcion.modelData.texto
                            color: opcion.elegido ? Estilo.cian : Estilo.textoSuave
                            font.family: Estilo.letra
                            font.pixelSize: 13
                            elide: Text.ElideRight
                        }
                    }

                    MouseArea {
                        id: zona
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: paso.elegirFondo(opcion.modelData)
                    }

                    Keys.onSpacePressed: paso.elegirFondo(modelData)
                    Keys.onReturnPressed: paso.elegirFondo(modelData)
                    Accessible.role: Accessible.RadioButton
                    Accessible.name: modelData.titulo
                    Accessible.checkable: true
                    Accessible.checked: elegido
                    Accessible.onPressAction: paso.elegirFondo(modelData)
                }
            }
        }

        // Movimiento: tres opciones en un riel de cristal.
        RowLayout {
            Layout.fillWidth: true
            spacing: 16

            Column {
                Layout.preferredWidth: 150
                spacing: 2

                Text {
                    text: Estilo.t("Movimiento", "Motion")
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 15
                    font.weight: Font.DemiBold
                }

                Text {
                    text: Estilo.t("del fondo", "of the wallpaper")
                    color: Estilo.textoTenue
                    font.family: Estilo.letra
                    font.pixelSize: 12
                }
            }

            Hueco {
                Layout.fillWidth: true
                implicitHeight: 42
                radius: 12

                Row {
                    anchors.fill: parent
                    anchors.margins: 4
                    spacing: 4

                    Repeater {
                        model: paso.movimientos

                        Rectangle {
                            id: segmento
                            required property var modelData
                            readonly property bool elegido: paso.animacion === modelData.clave
                            width: (parent.width - 8) / 3
                            height: parent.height
                            radius: 9
                            activeFocusOnTab: true
                            color: elegido ? Qt.rgba(0.545, 0.361, 0.965, 0.8)
                                           : Qt.rgba(1, 1, 1, zonaSegmento.containsMouse ? 0.08 : 0)
                            border.width: activeFocus ? 2 : (elegido ? 1 : 0)
                            border.color: activeFocus ? Estilo.cian : Qt.rgba(1, 1, 1, 0.3)

                            Rectangle {
                                visible: segmento.elegido
                                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 2 }
                                height: parent.height / 2 - 2
                                radius: 7
                                gradient: Gradient {
                                    GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.3) }
                                    GradientStop { position: 1; color: Qt.rgba(1, 1, 1, 0.02) }
                                }
                            }

                            Text {
                                anchors.centerIn: parent
                                text: segmento.modelData.nombre
                                color: segmento.elegido ? Estilo.texto : Estilo.textoSuave
                                font.family: Estilo.letra
                                font.pixelSize: 13
                                font.weight: segmento.elegido ? Font.DemiBold : Font.Normal
                            }

                            MouseArea {
                                id: zonaSegmento
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: paso.elegirMovimiento(segmento.modelData.clave)
                            }

                            Keys.onSpacePressed: paso.elegirMovimiento(modelData.clave)
                            Keys.onReturnPressed: paso.elegirMovimiento(modelData.clave)
                            Accessible.role: Accessible.RadioButton
                            Accessible.name: modelData.nombre + ". " + modelData.texto
                            Accessible.checkable: true
                            Accessible.checked: elegido
                            Accessible.onPressAction: paso.elegirMovimiento(modelData.clave)
                        }
                    }
                }
            }
        }

        Text {
            Layout.fillWidth: true
            Layout.leftMargin: 166
            text: {
                for (const m of paso.movimientos) {
                    if (m.clave === paso.animacion) {
                        return m.texto + " " + Estilo.t("Con una ventana encima o poca batería, siempre se pausa.",
                                                        "It always pauses under a window or on low battery.");
                    }
                }
                return "";
            }
            color: Estilo.textoTenue
            font.family: Estilo.letra
            font.pixelSize: 12
            wrapMode: Text.WordWrap
        }

        Text {
            Layout.fillWidth: true
            text: Estilo.t("Tema: Andromeda cósmico, de cristal violeta. Llegarán más temas con las actualizaciones.",
                           "Theme: Andromeda Cosmic, in violet glass. More themes will arrive with updates.")
            color: Estilo.textoSuave
            font.family: Estilo.letra
            font.pixelSize: 12
            wrapMode: Text.WordWrap
        }
    }
}
