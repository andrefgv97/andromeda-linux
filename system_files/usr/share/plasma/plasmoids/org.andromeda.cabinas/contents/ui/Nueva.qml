/*
    Crear una cabina: su nombre, su color, la carpeta que le compartes y si tiene internet.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import org.andromeda.estilo

Tarjeta {
    id: nueva

    property var colores: ({})
    property string color: "violeta"
    property string carpeta: ""
    property bool escribir: true
    property bool internet: true
    property bool ocupada: false
    property string aviso: ""
    signal crear(var opciones)
    signal cancelar()

    function empezar(sugerido) {
        nombre.text = "";
        carpeta = "";
        escribir = true;
        internet = true;
        aviso = "";
        color = sugerido;
        nombre.forceActiveFocus();
    }

    function mandar() {
        if (nombre.text.trim() === "") {
            aviso = Estilo.t("Ponle un nombre.", "Give it a name.");
            return;
        }
        crear({ nombre: nombre.text.trim(), color: color, carpeta: carpeta, escribir: escribir, internet: internet });
    }

    relleno: 26
    width: 470
    height: formulario.implicitHeight + 64

    ColumnLayout {
        id: formulario
        anchors { left: parent.left; right: parent.right; top: parent.top }
        spacing: 16

        Text {
            text: Estilo.t("Una cabina nueva", "A new booth")
            color: Estilo.texto
            font.family: Estilo.letra
            font.pixelSize: 21
            font.weight: Font.DemiBold
        }

        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 42
            radius: 9
            color: Qt.rgba(0, 0, 0, 0.32)
            border.width: nombre.activeFocus ? 2 : 1
            border.color: nombre.activeFocus ? Estilo.cian : Estilo.filo

            TextInput {
                id: nombre
                anchors.fill: parent
                anchors.leftMargin: 14
                anchors.rightMargin: 14
                verticalAlignment: TextInput.AlignVCenter
                color: Estilo.texto
                selectionColor: Estilo.violeta
                font.family: Estilo.letra
                font.pixelSize: 16
                maximumLength: 40
                clip: true
                onAccepted: nueva.mandar()
                Accessible.name: Estilo.t("Nombre de la cabina", "Name of the booth")
            }

            Text {
                visible: nombre.text === ""
                anchors { left: parent.left; leftMargin: 14; verticalCenter: parent.verticalCenter }
                text: Estilo.t("Mezcla, Letra, Investigación…", "Mixing, Lyrics, Research…")
                color: Estilo.textoTenue
                font.family: Estilo.letra
                font.pixelSize: 16
            }
        }

        Row {
            spacing: 12

            Repeater {
                model: Object.keys(nueva.colores)

                Rectangle {
                    id: punto
                    required property string modelData
                    width: 34
                    height: 34
                    radius: 17
                    activeFocusOnTab: true
                    border.width: nueva.color === modelData ? 3 : activeFocus ? 2 : 1
                    border.color: nueva.color === modelData ? "#FFFFFF" : activeFocus ? Estilo.cian : Qt.rgba(1, 1, 1, 0.25)
                    gradient: Gradient {
                        GradientStop { position: 0; color: Qt.lighter(nueva.colores[punto.modelData], 1.3) }
                        GradientStop { position: 1; color: Qt.darker(nueva.colores[punto.modelData], 1.3) }
                    }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: nueva.color = punto.modelData }
                    Keys.onSpacePressed: nueva.color = modelData
                    Accessible.role: Accessible.RadioButton
                    Accessible.name: modelData
                    Accessible.checked: nueva.color === modelData
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Column {
                Layout.fillWidth: true
                spacing: 2
                Text {
                    width: parent.width
                    text: nueva.carpeta === "" ? Estilo.t("No ve ninguna de tus carpetas", "It sees none of your folders") : nueva.carpeta
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 15
                    elide: Text.ElideMiddle
                }
                Text {
                    width: parent.width
                    text: nueva.carpeta === "" ? Estilo.t("Compártele una si tiene que trabajar en algo tuyo.", "Share one if it has to work on something of yours.")
                                               : nueva.escribir ? Estilo.t("Puede cambiarla, y tú puedes deshacerlo.", "It can change it, and you can undo it.") : Estilo.t("Solo puede leerla.", "It can only read it.")
                    color: Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }
            }

            Boton {
                implicitHeight: 38
                texto: nueva.carpeta === "" ? Estilo.t("Elegir", "Choose") : Estilo.t("Cambiar", "Change")
                onClicked: carpetas.open()
            }
        }

        RowLayout {
            Layout.fillWidth: true
            visible: nueva.carpeta !== ""
            Text {
                Layout.fillWidth: true
                text: Estilo.t("Puede cambiar los archivos", "It can change the files")
                color: Estilo.texto
                font.family: Estilo.letra
                font.pixelSize: 15
            }
            Interruptor { encendido: nueva.escribir; descripcion: Estilo.t("Puede cambiar los archivos", "It can change the files"); onCambiado: (v) => { nueva.escribir = v; } }
        }

        RowLayout {
            Layout.fillWidth: true
            Text {
                Layout.fillWidth: true
                text: Estilo.t("Tiene internet", "It has internet")
                color: Estilo.texto
                font.family: Estilo.letra
                font.pixelSize: 15
            }
            Interruptor { encendido: nueva.internet; descripcion: Estilo.t("Tiene internet", "It has internet"); onCambiado: (v) => { nueva.internet = v; } }
        }

        Text {
            Layout.fillWidth: true
            visible: text !== ""
            text: nueva.aviso
            color: "#FFB4C8"
            font.family: Estilo.letra
            font.pixelSize: 13
            wrapMode: Text.WordWrap
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            Item { Layout.fillWidth: true }
            Boton { implicitHeight: 40; texto: Estilo.t("Cancelar", "Cancel"); onClicked: nueva.cancelar() }
            Boton {
                implicitHeight: 40
                implicitWidth: 150
                destacado: true
                opacity: nueva.ocupada ? 0.6 : 1
                texto: nueva.ocupada ? Estilo.t("Abriendo…", "Opening…") : Estilo.t("Crear la cabina", "Create the booth")
                onClicked: if (!nueva.ocupada) nueva.mandar()
            }
        }
    }

    FolderDialog {
        id: carpetas
        title: Estilo.t("¿Qué carpeta le compartes?", "Which folder do you share with it?")
        onAccepted: nueva.carpeta = decodeURIComponent(String(selectedFolder).replace(/^file:\/\//, ""))
    }
}
