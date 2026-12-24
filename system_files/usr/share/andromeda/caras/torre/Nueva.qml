/*
    Abrir una cabina: su nombre, la carpeta que va a ver y quién la atiende.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Dialogs
import org.andromeda.estilo

Pagina {
    id: nueva

    property bool primera: false
    property var pilotos: []
    property string carpeta: ""
    property string modo: "tomas"
    property bool internet: true
    property string piloto: ""
    readonly property var hay: pilotos.filter((p) => p.hay)
    signal pedida(var datos)

    function pedir() {
        if (nombre.text.trim()) {
            pedida({ titulo: nombre.text.trim(), carpeta: carpeta, modo: modo, internet: internet, piloto: piloto });
        }
    }
    onAbiertaChanged: {
        if (abierta) {
            nombre.text = "";
            carpeta = "";
            modo = "tomas";
            internet = true;
            piloto = "";
            if (!primera) {
                nombre.forceActiveFocus();
            }
        }
    }

    titulo: primera ? Estilo.t("Abre tu primera cabina", "Open your first booth") : Estilo.t("Otra cabina", "Another booth")
    dice: Estilo.t("Es un escritorio aparte, con su propio ratón y su propio teclado. Un agente trabaja ahí sin tocar lo tuyo: de tus archivos solo ve la carpeta que tú escojas.",
                   "A separate desktop with its own mouse and keyboard. An agent works there without touching yours: of your files, it only sees the folder you choose.")

    Row {
        spacing: 14
        width: parent.width
        Text { width: 96; height: 44; verticalAlignment: Text.AlignVCenter; text: Estilo.t("Nombre", "Name"); color: nueva.verde; font { family: "B612"; pixelSize: 15 } }
        Rectangle {
            width: parent.width - 110
            height: 44
            radius: 5
            color: "#0c1a16"
            border { width: nombre.activeFocus ? 2.5 : 1.5; color: nombre.activeFocus ? "#ffffff" : nueva.verde }
            TextInput {
                id: nombre
                anchors { fill: parent; leftMargin: 14; rightMargin: 14 }
                verticalAlignment: TextInput.AlignVCenter
                maximumLength: 24
                clip: true
                selectByMouse: true
                color: nueva.claro
                font { family: "B612"; pixelSize: 17 }
                onAccepted: nueva.pedir()
                Accessible.name: Estilo.t("Nombre de la cabina", "Name of the booth")
                Text { anchors.fill: parent; verticalAlignment: Text.AlignVCenter; visible: nombre.text === ""; text: Estilo.t("Verso, Portada, Mezcla…", "Verse, Cover, Mix…"); color: Qt.alpha(nueva.claro, 0.45); font: nombre.font }
            }
        }
    }
    Row {
        spacing: 14
        width: parent.width
        Text { width: 96; height: 44; verticalAlignment: Text.AlignVCenter; text: Estilo.t("Carpeta", "Folder"); color: nueva.verde; font { family: "B612"; pixelSize: 15 } }
        Opcion { texto: nueva.carpeta ? nueva.carpeta.split("/").pop() : Estilo.t("Escoger…", "Choose…"); elegido: nueva.carpeta !== ""; tono: nueva.verde; onTocado: escoge.open() }
        Text { height: 44; verticalAlignment: Text.AlignVCenter; visible: nueva.carpeta === ""; text: Estilo.t("Ninguna por ahora", "None for now"); color: Qt.alpha(nueva.claro, 0.6); font { family: "B612"; pixelSize: 14 } }
        Opcion { visible: nueva.carpeta !== ""; texto: Estilo.t("Quitar", "Remove"); tono: nueva.verde; onTocado: nueva.carpeta = "" }
    }
    Row {
        spacing: 14
        visible: nueva.carpeta !== ""
        Item { width: 96; height: 1 }
        Opcion { texto: Estilo.t("Trabaja en una copia", "Works on a copy"); elegido: nueva.modo === "tomas"; tono: nueva.verde; onTocado: nueva.modo = "tomas" }
        Opcion { texto: Estilo.t("Cambia la mía", "Changes mine"); elegido: nueva.modo === "rw"; tono: nueva.verde; onTocado: nueva.modo = "rw" }
        Opcion { texto: Estilo.t("Solo la lee", "Only reads it"); elegido: nueva.modo === "ro"; tono: nueva.verde; onTocado: nueva.modo = "ro" }
    }
    Row {
        spacing: 14
        Text { width: 96; height: 44; verticalAlignment: Text.AlignVCenter; text: "Internet"; color: nueva.verde; font { family: "B612"; pixelSize: 15 } }
        Opcion { texto: Estilo.t("Con internet", "Online"); elegido: nueva.internet; tono: nueva.verde; onTocado: nueva.internet = true }
        Opcion { texto: Estilo.t("Sin internet", "Offline"); elegido: !nueva.internet; tono: nueva.verde; onTocado: nueva.internet = false }
    }
    Row {
        spacing: 14
        visible: nueva.hay.length > 0
        Text { width: 96; height: 44; verticalAlignment: Text.AlignVCenter; text: Estilo.t("Atiende", "In charge"); color: nueva.verde; font { family: "B612"; pixelSize: 15 } }
        Opcion { texto: Estilo.t("Lo conecto yo", "I’ll connect it"); elegido: nueva.piloto === ""; tono: nueva.verde; onTocado: nueva.piloto = "" }
        Repeater { model: nueva.hay; Opcion { required property var modelData; texto: modelData.nombre; elegido: nueva.piloto === modelData.id; tono: nueva.verde; onTocado: nueva.piloto = modelData.id } }
    }
    Text {
        width: parent.width
        visible: nueva.piloto !== ""
        text: Estilo.t("Cada encargo lo despierta, con tu cuenta. Solo puede usar esta cabina.", "Each request wakes it up, with your account. It can only use this booth.")
        wrapMode: Text.WordWrap
        color: Qt.alpha(nueva.claro, 0.75)
        font { family: "B612"; pixelSize: 14 }
    }
    Opcion { texto: Estilo.t("Abrir la cabina", "Open the booth"); puede: nombre.text.trim() !== ""; elegido: puede; tono: "#ffcf6b"; onTocado: nueva.pedir() }

    FolderDialog {
        id: escoge
        title: Estilo.t("La carpeta que va a ver", "The folder it will see")
        onAccepted: nueva.carpeta = decodeURIComponent(String(selectedFolder).replace(/^file:\/\//, ""))
    }
}
