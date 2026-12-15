/*
    Abrir una app en la cabina: las que hay en el sistema, para prepararle el escritorio al
    agente o probarla tú.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

Tarjeta {
    id: estante

    property var lista: []
    property string aviso: ""
    readonly property string buscada: busca.text.trim().toLowerCase()
    readonly property var vistas: lista.filter((a) => buscada === "" || a.nombre.toLowerCase().includes(buscada) || a.id.toLowerCase().includes(buscada))
    signal abrir(string id)
    signal cerrar()

    function empezar() {
        busca.text = "";
        aviso = "";
        busca.forceActiveFocus();
    }

    relleno: 24
    width: 640
    height: 470

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        Text {
            text: Estilo.t("Abrir una app en la cabina", "Open an app in the booth")
            color: Estilo.texto
            font.family: Estilo.letra
            font.pixelSize: 20
            font.weight: Font.DemiBold
        }

        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 40
            radius: 9
            color: Qt.rgba(0, 0, 0, 0.32)
            border.width: busca.activeFocus ? 2 : 1
            border.color: busca.activeFocus ? Estilo.cian : Estilo.filo

            TextInput {
                id: busca
                anchors { fill: parent; leftMargin: 14; rightMargin: 14 }
                verticalAlignment: TextInput.AlignVCenter
                color: Estilo.texto
                selectionColor: Estilo.violeta
                font.family: Estilo.letra
                font.pixelSize: 15
                clip: true
                Accessible.name: Estilo.t("Buscar una app", "Search for an app")
                Keys.onReturnPressed: if (estante.vistas.length > 0) estante.abrir(estante.vistas[0].id)
                Keys.onEscapePressed: estante.cerrar()
                Keys.onDownPressed: rejilla.forceActiveFocus()

                Text {
                    anchors.fill: parent
                    verticalAlignment: Text.AlignVCenter
                    visible: busca.text === ""
                    text: Estilo.t("Buscar", "Search")
                    color: Estilo.textoTenue
                    font: busca.font
                }
            }
        }

        GridView {
            id: rejilla
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            cellWidth: Math.floor(width / 5)
            cellHeight: 92
            model: estante.vistas
            boundsBehavior: Flickable.StopAtBounds
            keyNavigationEnabled: true
            Keys.onReturnPressed: if (currentIndex >= 0 && currentIndex < estante.vistas.length) estante.abrir(estante.vistas[currentIndex].id)
            Keys.onEscapePressed: estante.cerrar()

            delegate: Item {
                id: app
                required property var modelData
                required property int index
                width: rejilla.cellWidth
                height: rejilla.cellHeight
                Accessible.role: Accessible.Button
                Accessible.name: modelData.nombre
                Accessible.onPressAction: estante.abrir(modelData.id)

                Rectangle {
                    anchors { fill: parent; margins: 3 }
                    radius: 10
                    color: toque.containsMouse ? Qt.rgba(0.91, 0.90, 1, 0.10) : "transparent"
                    border.width: app.GridView.isCurrentItem && rejilla.activeFocus ? 2 : 0
                    border.color: Estilo.cian
                }

                Kirigami.Icon {
                    id: dibujo
                    anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 11 }
                    width: 36
                    height: 36
                    source: app.modelData.icono || "application-x-executable"
                    fallback: "application-x-executable"
                }

                Text {
                    anchors { top: dibujo.bottom; topMargin: 6; left: parent.left; right: parent.right; leftMargin: 6; rightMargin: 6 }
                    horizontalAlignment: Text.AlignHCenter
                    text: app.modelData.nombre
                    textFormat: Text.PlainText
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                    lineHeight: 0.95
                }

                MouseArea {
                    id: toque
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: estante.abrir(app.modelData.id)
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 10

            Text {
                Layout.fillWidth: true
                text: estante.aviso !== "" ? estante.aviso
                    : Estilo.t("Aquí cada app empieza de cero: el navegador de la cabina no tiene tus sesiones ni tu historial.", "Here every app starts fresh: the booth's browser has none of your logins or history.")
                color: estante.aviso !== "" ? "#FFB4C8" : Estilo.textoSuave
                font.family: Estilo.letra
                font.pixelSize: 12
                wrapMode: Text.WordWrap
            }

            Boton { implicitHeight: 40; texto: Estilo.t("Cancelar", "Cancel"); onClicked: estante.cerrar() }
        }
    }
}
