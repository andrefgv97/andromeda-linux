/*
    Láminas de vidrio a dos profundidades: flotan despacio, cada capa a su aire, y se recorren con el
    puntero, las de enfrente más. Las imágenes salen de assets/temas/capas.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    // Las imágenes están hechas para 2560 × 1440 y sobresalen un 6 % del ancho por cada lado.
    readonly property real escala: Math.max(width / 2560, height / 1440)
    readonly property string carpeta: "../../../../org.andromeda.capas/contents/images/"

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl(escena.carpeta + "cristal.jpg")
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }

    Repeater {
        // hondo: cuánto se recorre, en anchos de pantalla. paso: cuánto tarda en ir y volver, en segundos.
        model: [
            { "imagen": "cristal-atras", "hondo": 0.012, "vaiven": 0.010, "paso": 47, "ladeo": 0.7 },
            { "imagen": "cristal-frente", "hondo": 0.030, "vaiven": 0.017, "paso": 31, "ladeo": -1.1 }
        ]

        Image {
            id: capa
            required property var modelData
            readonly property real fase: escena.anima ? escena.reloj * 2 * Math.PI / modelData.paso : 0

            width: 2867 * escena.escala
            height: 1747 * escena.escala
            x: (escena.width - width) / 2 - (escena.px * modelData.hondo + Math.sin(fase) * modelData.vaiven) * escena.width
            y: (escena.height - height) / 2 - (escena.py * modelData.hondo + Math.sin(fase * 0.77 + 1.1) * modelData.vaiven * 0.8) * escena.width
            rotation: Math.sin(fase * 0.61) * modelData.ladeo
            source: Qt.resolvedUrl(escena.carpeta + modelData.imagen + ".webp")
            asynchronous: true
            smooth: true
            antialiasing: true
        }
    }
}
