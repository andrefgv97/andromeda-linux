/*
    Un hueco de cristal dentro de la tarjeta: más claro arriba y más oscuro abajo,
    con un filo fino. resaltado lo marca con un anillo cian (lo elegido).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Rectangle {
    id: hueco

    property bool resaltado: false
    property bool vivo: false

    radius: 14
    color: Qt.rgba(0.91, 0.90, 1, vivo ? 0.11 : 0.06)
    border.width: resaltado ? 2 : 1
    border.color: resaltado ? Estilo.cian : Estilo.filo

    Behavior on color { ColorAnimation { duration: 120 } }

    Rectangle {
        anchors.fill: parent
        anchors.margins: hueco.border.width
        radius: hueco.radius - hueco.border.width
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.08) }
            GradientStop { position: 0.35; color: Qt.rgba(1, 1, 1, 0) }
            GradientStop { position: 1; color: Qt.rgba(0, 0, 0.05, 0.14) }
        }
    }
}
