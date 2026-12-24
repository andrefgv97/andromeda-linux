/*
    La nota: un papelito doblado en cuatro, clavado con una chinche, donde te dijiste en qué te
    quedaste. Se escribe directo sobre ella.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: nota

    property string encabezado: ""
    property string sugerencia: ""
    property string fecha: ""
    property alias texto: escrito.text
    property alias escribiendo: escrito.activeFocus
    property bool editable: true
    property bool unRenglon: false
    property int tope: 600
    signal aceptada()
    signal cambiada()

    rotation: -1.1

    function soltar() {
        escrito.focus = false;
    }

    function escribir() {
        escrito.forceActiveFocus();
        escrito.cursorPosition = escrito.length;
    }

    BorderImage {
        anchors.fill: parent
        anchors.margins: -30
        anchors.topMargin: -24
        anchors.bottomMargin: -38
        source: Estilo.imagen("sombra")
        border { left: 72; top: 72; right: 72; bottom: 72 }
        opacity: 0.75
    }

    Image { anchors.fill: parent; source: Qt.resolvedUrl("../images/nota.png"); mipmap: true; antialiasing: true }
    MouseArea { anchors.fill: parent; cursorShape: nota.editable ? Qt.IBeamCursor : Qt.ArrowCursor; onClicked: if (nota.editable) nota.escribir() }

    Text {
        id: arriba
        x: 24
        y: 17
        text: nota.encabezado
        color: "#6E5527"
        font.family: "IM FELL English"
        font.italic: true
        font.pixelSize: 18
    }
    Text { anchors { right: parent.right; rightMargin: 24; baseline: arriba.baseline } text: nota.fecha; color: "#8A713F"; font: arriba.font }

    Flickable {
        id: hoja
        anchors { left: parent.left; right: parent.right; top: arriba.bottom; bottom: parent.bottom; leftMargin: 24; rightMargin: 20; topMargin: 4; bottomMargin: 14 }
        contentWidth: width
        contentHeight: escrito.height
        clip: true
        boundsBehavior: Flickable.StopAtBounds

        TextEdit {
            id: escrito
            width: hoja.width - 6
            readOnly: !nota.editable
            wrapMode: TextEdit.Wrap
            textFormat: TextEdit.PlainText
            color: "#1D2A4F"
            selectionColor: "#3E63B8"
            selectedTextColor: "#FFFFFF"
            selectByMouse: true
            font.family: "La Belle Aurore"
            font.pixelSize: 24
            activeFocusOnTab: true
            cursorDelegate: Rectangle { visible: escrito.activeFocus; width: 2; color: "#1D2A4F"; SequentialAnimation on opacity { running: escrito.activeFocus; loops: Animation.Infinite; NumberAnimation { to: 0; duration: 90 } PauseAnimation { duration: 430 } NumberAnimation { to: 1; duration: 90 } PauseAnimation { duration: 430 } } }
            onTextChanged: {
                if (length > nota.tope) {
                    remove(nota.tope, length);
                }
                nota.cambiada();
            }
            onCursorRectangleChanged: {
                if (!activeFocus) {
                    hoja.contentY = 0;           // sin escribir en ella, se lee desde el principio
                } else if (cursorRectangle.y < hoja.contentY) {
                    hoja.contentY = cursorRectangle.y;
                } else if (cursorRectangle.y + cursorRectangle.height > hoja.contentY + hoja.height) {
                    hoja.contentY = cursorRectangle.y + cursorRectangle.height - hoja.height;
                }
            }
            Keys.onReturnPressed: (ev) => {
                // En un nombre, Intro acepta; en una nota, Ctrl+Intro.
                if (nota.unRenglon || (ev.modifiers & Qt.ControlModifier)) {
                    nota.aceptada();
                } else {
                    ev.accepted = false;
                }
            }
            Accessible.name: nota.encabezado
        }

        Text {
            visible: escrito.length === 0
            width: escrito.width
            text: nota.sugerencia
            wrapMode: Text.Wrap
            color: "#1D2A4F"
            opacity: 0.42
            font: escrito.font
        }
    }

    Image { source: Qt.resolvedUrl("../images/chinche.png"); width: 40; height: 40; mipmap: true; x: parent.width / 2 - 20; y: -17 }
}
