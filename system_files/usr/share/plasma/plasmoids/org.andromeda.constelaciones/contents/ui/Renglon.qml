/*
    Lo que se puede hacer pero no es lo principal: letra cursiva impresa, que se subraya al pasar.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Text {
    id: renglon

    signal clicked()

    color: dedo.containsMouse || activeFocus ? "#FFE7AE" : "#E2BF73"
    font.family: "IM FELL English"
    font.italic: true
    font.pixelSize: 18
    font.underline: dedo.containsMouse || activeFocus
    activeFocusOnTab: true
    opacity: enabled ? 1 : 0.4

    MouseArea { id: dedo; anchors.fill: parent; anchors.margins: -9; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: renglon.clicked() }
    Keys.onReturnPressed: clicked()
    Keys.onSpacePressed: clicked()
    Accessible.role: Accessible.Button
    Accessible.name: text
    Accessible.onPressAction: clicked()
}
