/*
    Los dibujitos de la ficha, de un solo trazo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Shapes

Item {
    id: icono

    property string cual: ""
    property color color: "white"
    property real grueso: 1.7
    readonly property var trazos: ({
        avisos: "M6 16.5v-5.5a6 6 0 0 1 12 0v5.5l1.6 2H4.4zM10.3 21a1.8 1.8 0 0 0 3.4 0",
        calla: "M6 16.5v-5.5a6 6 0 0 1 9.3-5M18 10.6v5.9l1.6 2H7.2M10.3 21a1.8 1.8 0 0 0 3.4 0M4 4l16 16",
        internet: "M3.5 9.5a12 12 0 0 1 17 0M6.6 12.8a7.6 7.6 0 0 1 10.800 0M9.7 16.100a3.300 3.300 0 0 1 4.600 0M12 19.400v.1",
        desconecta: "M3.500 9.500a12 12 0 0 1 5.600-3.200M20.500 9.500a12 12 0 0 0-7.300-3.500M6.600 12.800a7.600 7.600 0 0 1 4.200-2.200M9.700 16.100a3.300 3.300 0 0 1 4.600 0M12 19.400v.1M4 4l16 16",
        energia: "M13.200 3L5.200 13.600h5.900L10 21l8.200-10.900h-6.100z",
        candado: "M6 11h12v9.500H6zM8.500 11V8a3.500 3.500 0 0 1 7 0v3M12 14.800v2.200",
        volver: "M15 5l-7 7 7 7",
        dado: "M12 2.800l8 4.600v9.200l-8 4.600-8-4.600V7.400zM12 12l8-4.600M12 12L4 7.400M12 12v9.200",
        pincel: "M14.500 5.500l4 4L9 19l-5 1 1-5zM12.500 7.500l4 4",
        listo: "M5 12.500l4.500 4.500L19 7.500",
        cambia: "M4 9h14l-3.500-3.500M20 15H6l3.500 3.500",
        repisa: "M3 10.500h18M3 20.500h18M5.500 10.500V5h5.500v5.500M14 10.500V6.500h4.500v4M6.500 20.500v-4.500h4.500v4.500M14.500 20.500V15H20v5.500",
        mas: "M12 5v14M5 12h14",
        tirar: "M5 7.500h14M10 7.500V5h4v2.500M7 7.500l.8 12h8.400l.8-12M10.500 11v5M13.500 11v5",
        nota: "M9 18.200V6l10-2v12.200M9 18.200a2.600 2.300 0 1 1-5.200 0a2.600 2.300 0 0 1 5.200 0zM19 16.200a2.600 2.300 0 1 1-5.200 0a2.600 2.300 0 0 1 5.200 0z"
    })

    implicitWidth: 24
    implicitHeight: 24

    Shape {
        width: 24
        height: 24
        scale: icono.width / 24
        transformOrigin: Item.TopLeft
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: icono.color
            strokeWidth: icono.grueso
            fillColor: "transparent"
            capStyle: ShapePath.RoundCap
            joinStyle: ShapePath.RoundJoin
            PathSvg { path: icono.trazos[icono.cual] || "" }
        }
    }
}
