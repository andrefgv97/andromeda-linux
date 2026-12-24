/*
    Todas tus hojas, extendidas sobre la mesa. La primera está en blanco.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

FocusScope {
    id: pila

    property real u: 1
    property var hojas: []
    property string letra: "Courier Prime"
    property string papel: "blanca"
    property color tinta: "#2a231c"
    property string seguro: ""                   // la hoja que está a punto de irse a la papelera

    signal elegida(string nombre)
    signal nueva()
    signal tirar(string nombre)
    signal aLetras(string nombre)
    signal cerrada()

    opacity: visible ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: 180 } }
    onVisibleChanged: {
        seguro = "";
        if (visible) {
            rejilla.currentIndex = 0;
            rejilla.positionViewAtBeginning();
            rejilla.forceActiveFocus();
        }
    }
    Keys.onEscapePressed: cerrada()

    Rectangle {
        anchors.fill: parent
        color: Qt.rgba(0.05, 0.02, 0.005, 0.66)
        MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: pila.cerrada(); onWheel: (w) => w.accepted = true }
    }

    GridView {
        id: rejilla
        readonly property int columnas: Math.max(1, Math.floor((pila.width - 120 * pila.u) / (278 * pila.u)))
        width: Math.min(count, columnas) * cellWidth
        height: pila.height
        anchors.horizontalCenter: parent.horizontalCenter
        topMargin: 70 * pila.u
        bottomMargin: 60 * pila.u
        cellWidth: 278 * pila.u
        cellHeight: 356 * pila.u
        model: [null].concat(pila.hojas)
        focus: true
        keyNavigationEnabled: true
        boundsBehavior: Flickable.StopAtBounds
        Accessible.role: Accessible.List
        Accessible.name: Estilo.t("Mis hojas", "My sheets")

        function abrir(cual) {
            const h = model[cual];
            if (h) {
                pila.elegida(h.nombre);
            } else {
                pila.nueva();
            }
        }

        Keys.onReturnPressed: abrir(currentIndex)
        Keys.onEnterPressed: abrir(currentIndex)
        Keys.onSpacePressed: abrir(currentIndex)
        Keys.onDeletePressed: {
            const h = model[currentIndex];
            if (h && pila.seguro === h.nombre) {
                pila.tirar(h.nombre);
            } else {
                pila.seguro = h ? h.nombre : "";
            }
        }

        delegate: Item {
            id: celda
            required property int index
            required property var modelData
            readonly property bool sola: modelData === null
            readonly property bool actual: GridView.isCurrentItem && rejilla.activeFocus
            readonly property bool encima: zona.containsMouse || letras.encima || basura.encima || actual

            width: rejilla.cellWidth
            height: rejilla.cellHeight

            Item {
                width: 236 * pila.u
                height: 312 * pila.u
                anchors.centerIn: parent
                rotation: celda.encima ? 0 : ((celda.index * 37) % 5 - 2) * 0.8
                scale: celda.encima ? 1.03 : 1
                Behavior on rotation { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
                Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }

                BorderImage { anchors.fill: parent; anchors.margins: -64; source: "imagenes/sombra.webp"; border { left: 80; right: 80; top: 80; bottom: 80 } }
                Image { anchors.fill: parent; source: "imagenes/papel-" + pila.papel + ".webp"; fillMode: Image.Tile; antialiasing: true }
                Rectangle { anchors.fill: parent; color: "transparent"; border.width: celda.actual ? 3 : 0; border.color: "#8b5cf6"; antialiasing: true }

                Text {
                    id: titulo
                    x: 20 * pila.u
                    y: 18 * pila.u
                    width: parent.width - 2 * x
                    text: celda.sola ? Estilo.t("Hoja nueva", "New sheet") : celda.modelData.nombre
                    color: pila.tinta
                    font.family: "Newsreader"
                    font.weight: Font.DemiBold
                    font.pixelSize: Math.round(19 * pila.u)
                    elide: Text.ElideRight
                    maximumLineCount: 2
                    wrapMode: Text.Wrap
                    textFormat: Text.PlainText
                }
                Text {
                    x: 20 * pila.u
                    anchors.top: titulo.bottom
                    anchors.topMargin: 12 * pila.u
                    width: parent.width - 2 * x
                    height: parent.height - y - 22 * pila.u
                    clip: true
                    text: celda.sola ? "" : celda.modelData.asoma || Estilo.t("En blanco", "Blank")
                    color: pila.tinta
                    opacity: 0.78
                    font.family: pila.letra
                    font.pixelSize: Math.round(11.5 * pila.u)
                    lineHeight: 1.45
                    wrapMode: Text.Wrap
                    textFormat: Text.PlainText
                }
                Text {
                    visible: celda.sola
                    anchors.centerIn: parent
                    text: "+"
                    color: pila.tinta
                    opacity: 0.35
                    font.family: "Newsreader"
                    font.pixelSize: Math.round(86 * pila.u)
                }

                MouseArea {
                    id: zona
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onEntered: rejilla.currentIndex = celda.index
                    onClicked: rejilla.abrir(celda.index)
                    Accessible.role: Accessible.ListItem
                    Accessible.name: titulo.text
                    Accessible.onPressAction: rejilla.abrir(celda.index)
                }

                Row {
                    visible: !celda.sola && celda.encima
                    anchors.bottom: parent.bottom
                    anchors.right: parent.right
                    anchors.margins: 12 * pila.u
                    spacing: 8 * pila.u

                    Etiquetita {
                        id: letras
                        u: pila.u
                        dice: Estilo.t("A mis letras", "To my lyrics")
                        onTocada: pila.aLetras(celda.modelData.nombre)
                    }
                    Etiquetita {
                        id: basura
                        u: pila.u
                        seria: pila.seguro === (celda.modelData ? celda.modelData.nombre : "")
                        dice: seria ? Estilo.t("¿Segura? Tirar", "Sure? Bin it") : Estilo.t("Tirar", "Bin")
                        onTocada: seria ? pila.tirar(celda.modelData.nombre) : pila.seguro = celda.modelData.nombre
                    }
                }
            }
        }
    }
}
