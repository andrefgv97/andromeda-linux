/*
    Abrir copias que ya estaban en un disco, con su clave de recuperación: las de otra
    computadora o las de esta, antes de reinstalar.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.andromeda.estilo

Tarjeta {
    id: puerta

    property var copias: null              // { ruta, nombre, disco }
    property bool ocupada: false
    property string aviso: ""
    property bool seguir: true
    signal abrir(string clave, bool seguir)
    signal cerrar()

    function empezar() {
        llave.text = "";
        aviso = "";
        seguir = true;
        llave.forceActiveFocus();
    }

    function mandar() {
        if (ocupada) {
            return;
        }
        if (llave.text.trim() === "") {
            aviso = Estilo.t("Escribe la clave.", "Type the key.");
            return;
        }
        abrir(llave.text, seguir);
    }

    relleno: 24

    ColumnLayout {
        anchors.fill: parent
        spacing: 16

        Text {
            Layout.fillWidth: true
            text: Estilo.t("Abrir copias de antes", "Open earlier copies")
            color: Estilo.texto
            font.family: Estilo.letra
            font.pixelSize: 22
            font.weight: Font.DemiBold
            wrapMode: Text.WordWrap
        }

        Text {
            Layout.fillWidth: true
            text: puerta.copias ? Estilo.t("En «" + puerta.copias.disco + "» están las de «" + puerta.copias.nombre + "». Escribe su clave de recuperación: da igual si va en minúsculas o sin guiones.",
                                           "“" + puerta.copias.disco + "” holds the ones from “" + puerta.copias.nombre + "”. Type their recovery key: lowercase or without dashes is fine.") : ""
            textFormat: Text.PlainText
            color: Estilo.textoSuave
            font.family: Estilo.letra
            font.pixelSize: 14
            wrapMode: Text.WordWrap
            lineHeight: 1.2
        }

        Rectangle {
            Layout.fillWidth: true
            implicitHeight: Math.max(llave.contentHeight, muestra.implicitHeight) + 26
            radius: 9
            color: Qt.rgba(0, 0, 0, 0.34)
            border.width: llave.activeFocus ? 2 : 1
            border.color: llave.activeFocus ? Estilo.cian : Estilo.filo

            TextEdit {
                id: llave
                anchors { fill: parent; margins: 13 }
                color: Estilo.texto
                selectionColor: Estilo.violeta
                font.family: "Nimbus Mono PS"
                font.pixelSize: 19
                font.weight: Font.Bold
                font.capitalization: Font.AllUppercase
                wrapMode: TextEdit.Wrap
                textFormat: TextEdit.PlainText
                inputMethodHints: Qt.ImhNoPredictiveText | Qt.ImhSensitiveData
                Accessible.name: Estilo.t("Clave de recuperación", "Recovery key")
                Keys.onReturnPressed: puerta.mandar()
                Keys.onEnterPressed: puerta.mandar()
                Keys.onEscapePressed: puerta.cerrar()

                Text {
                    id: muestra
                    opacity: llave.text === "" ? 1 : 0
                    width: parent.width
                    text: "XXXXX-XXXXX-XXXXX-XXXXX-XXXXX-XXXXX"
                    color: Estilo.textoTenue
                    font.family: llave.font.family
                    font.pixelSize: llave.font.pixelSize
                    font.weight: llave.font.weight
                    wrapMode: Text.Wrap
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Text {
                Layout.fillWidth: true
                text: Estilo.t("Seguir guardando aquí las copias de esta computadora", "Keep saving this computer's copies here")
                color: Estilo.texto
                font.family: Estilo.letra
                font.pixelSize: 14
                wrapMode: Text.WordWrap
            }
            Interruptor {
                encendido: puerta.seguir
                descripcion: Estilo.t("Seguir guardando aquí", "Keep saving here")
                onCambiado: (v) => { puerta.seguir = v; }
            }
        }

        Text {
            Layout.fillWidth: true
            visible: text !== ""
            text: puerta.aviso
            textFormat: Text.PlainText
            color: "#FFB4C8"
            font.family: Estilo.letra
            font.pixelSize: 13
            wrapMode: Text.WordWrap
        }

        Item { Layout.fillHeight: true }

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            Boton { implicitHeight: 40; texto: Estilo.t("Volver", "Back"); onClicked: puerta.cerrar() }
            Item { Layout.fillWidth: true }
            Boton {
                implicitHeight: 40
                destacado: true
                opacity: puerta.ocupada ? 0.6 : 1
                texto: puerta.ocupada ? Estilo.t("Abriendo…", "Opening…") : Estilo.t("Abrir", "Open")
                onClicked: puerta.mandar()
            }
        }
    }
}
