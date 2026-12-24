/*
    Un renglón para llevarse: se toca y queda copiado.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Rectangle {
    id: copia

    required property string texto
    property bool copiado: false

    height: letras.implicitHeight + 22
    radius: 5
    color: "#0c1a16"
    activeFocusOnTab: true
    border { width: activeFocus ? 2.5 : 1; color: activeFocus ? "#ffffff" : dedo.containsMouse ? "#9ff0c6" : "#3a6b57" }

    function copiar() {
        lleva.text = texto;
        lleva.selectAll();
        lleva.copy();
        copiado = true;
        olvida.restart();
    }
    TextEdit { id: lleva; visible: false; textFormat: TextEdit.PlainText }
    Timer { id: olvida; interval: 2200; onTriggered: copia.copiado = false }

    Text { id: letras; anchors { left: parent.left; right: boton.left; margins: 14; verticalCenter: parent.verticalCenter } text: copia.texto; textFormat: Text.PlainText; wrapMode: Text.WrapAtWordBoundaryOrAnywhere; color: "#d6f5e6"; font { family: "Courier Prime"; pixelSize: 16 } }
    Text { id: boton; anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } width: 72; horizontalAlignment: Text.AlignRight; text: copia.copiado ? Estilo.t("Copiado", "Copied") : Estilo.t("Copiar", "Copy"); color: copia.copiado ? "#ffcf6b" : "#9ff0c6"; font { family: "B612"; pixelSize: 14; bold: true } }
    MouseArea { id: dedo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: copia.copiar() }
    Keys.onReturnPressed: copiar()
    Keys.onSpacePressed: copiar()
    Accessible.role: Accessible.Button
    Accessible.name: Estilo.t("Copiar: %1", "Copy: %1").arg(texto)
    Accessible.onPressAction: copiar()
}
