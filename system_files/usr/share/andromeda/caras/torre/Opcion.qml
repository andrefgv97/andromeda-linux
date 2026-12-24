/*
    Una opción en las páginas del monitor.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Rectangle {
    id: opcion

    required property string texto
    property bool elegido: false
    property bool puede: true
    property color tono: "#9ff0c6"
    signal tocado()

    width: letras.implicitWidth + 34
    height: 44
    radius: 5
    opacity: puede ? 1 : 0.45
    activeFocusOnTab: puede
    color: elegido ? tono : dedo.containsMouse && puede ? Qt.alpha(tono, 0.18) : "transparent"
    border { width: activeFocus ? 3 : 1.5; color: activeFocus ? "#ffffff" : tono }

    Text { id: letras; anchors.centerIn: parent; text: opcion.texto; color: opcion.elegido ? "#06100d" : opcion.tono; font { family: "B612"; pixelSize: 15; bold: true } }
    MouseArea { id: dedo; anchors.fill: parent; enabled: opcion.puede; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: opcion.tocado() }
    Keys.onReturnPressed: if (puede) { tocado(); }
    Keys.onSpacePressed: if (puede) { tocado(); }
    Accessible.role: Accessible.Button
    Accessible.name: texto
    Accessible.onPressAction: tocado()
}
