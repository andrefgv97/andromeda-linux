/*
    Una palomita (✓) dibujada, porque las letras del tema no la traen.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Shapes
import org.andromeda.estilo

Shape {
    id: palomita

    property color color: Estilo.cian
    property real grosor: 2.2

    implicitWidth: 14
    implicitHeight: 14
    preferredRendererType: Shape.CurveRenderer

    ShapePath {
        strokeColor: palomita.color
        strokeWidth: palomita.grosor
        fillColor: "transparent"
        capStyle: ShapePath.RoundCap
        joinStyle: ShapePath.RoundJoin
        startX: palomita.width * 0.12
        startY: palomita.height * 0.55
        PathLine { x: palomita.width * 0.4; y: palomita.height * 0.82 }
        PathLine { x: palomita.width * 0.9; y: palomita.height * 0.2 }
    }
}
