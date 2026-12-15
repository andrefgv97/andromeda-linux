/*
    Lo que cambió el agente en tus carpetas, para revisarlo: quedártelo o dejarlo como estaba.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.andromeda.estilo

Tarjeta {
    id: hoja

    property var lista: []
    property bool ocupada: false
    signal deshacer()
    signal aceptar()
    signal cerrar()

    relleno: 24
    width: 560
    height: 430

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        Text {
            text: Estilo.t("Lo que cambió en tus carpetas", "What changed in your folders")
            color: Estilo.texto
            font.family: Estilo.letra
            font.pixelSize: 20
            font.weight: Font.DemiBold
        }

        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 3
            model: hoja.lista
            boundsBehavior: Flickable.StopAtBounds

            delegate: RowLayout {
                id: cambio
                required property var modelData
                readonly property var marca: ({ "nuevo": ["+", "#7CF0C0", Estilo.t("nuevo", "new")], "cambiado": ["~", "#F5C56B", Estilo.t("cambió", "changed")],
                                                "borrado": ["−", "#FF8FA9", Estilo.t("borrado", "deleted")] })[modelData.que] || ["·", "#FFFFFF", ""]
                width: ListView.view.width
                spacing: 10

                Text { Layout.preferredWidth: 14; text: cambio.marca[0]; color: cambio.marca[1]; font.family: Estilo.letra; font.pixelSize: 17; font.weight: Font.Bold; horizontalAlignment: Text.AlignHCenter }
                Text { Layout.fillWidth: true; text: cambio.modelData.carpeta + "/" + cambio.modelData.ruta; textFormat: Text.PlainText; color: Estilo.texto; font.family: Estilo.letra; font.pixelSize: 14; elide: Text.ElideMiddle }
                Text { text: cambio.marca[2]; color: cambio.marca[1]; font.family: Estilo.letra; font.pixelSize: 12 }
            }
        }

        Text {
            Layout.fillWidth: true
            text: Estilo.t("Si lo deshaces, tus archivos vuelven a como estaban al abrir la cabina y lo que hizo el agente queda en la papelera.",
                           "If you undo it, your files go back to how they were when the booth opened and what the agent did goes to the trash.")
            color: Estilo.textoSuave
            font.family: Estilo.letra
            font.pixelSize: 12
            wrapMode: Text.WordWrap
            lineHeight: 1.15
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            Boton { implicitHeight: 40; texto: Estilo.t("Después", "Later"); onClicked: hoja.cerrar() }
            Item { Layout.fillWidth: true }
            Boton { implicitHeight: 40; texto: Estilo.t("Dejar como estaba", "Put it back"); opacity: hoja.ocupada ? 0.5 : 1; onClicked: if (!hoja.ocupada) hoja.deshacer() }
            Boton { implicitHeight: 40; destacado: true; texto: Estilo.t("Quedarme con todo", "Keep it all"); opacity: hoja.ocupada ? 0.5 : 1; onClicked: if (!hoja.ocupada) hoja.aceptar() }
        }
    }
}
