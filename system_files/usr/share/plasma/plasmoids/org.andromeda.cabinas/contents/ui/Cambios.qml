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
    property bool mezclados: false          // el equipo se apagó con la cabina abierta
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
            text: hoja.mezclados
                  ? Estilo.t("El equipo se apagó con la cabina abierta: aquí puede haber cambios tuyos de después. Si lo deshaces, lo de ahora queda en la papelera.",
                             "The computer went off with the booth open: some of these changes may be yours, made later. If you undo it, what is there now goes to the trash.")
                  : Estilo.t("Es todo lo que cambió mientras la cabina estuvo abierta, también lo tuyo. Si lo deshaces, esos archivos vuelven a como estaban y lo de ahora queda en la papelera.",
                             "This is everything that changed while the booth was open, yours included. If you undo it, those files go back to how they were and what is there now goes to the trash.")
            color: hoja.mezclados ? "#FBBF24" : Estilo.textoSuave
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
