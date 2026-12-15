/*
    El sello del veredicto. Cae sobre la hoja la primera vez que se enseña un reporte recién
    hecho; si el reporte ya estaba guardado, la tinta ya está seca.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Image {
    id: sello

    property string veredicto: ""
    property string frase: ""
    property bool calma: false

    function caer() {
        if (calma) {
            return;
        }
        golpe.restart();
    }

    source: veredicto === "" ? "" : Qt.resolvedUrl("../images/sello-" + veredicto + "-" + (Estilo.espanol ? "es" : "en") + ".png")
    height: 74
    fillMode: Image.PreserveAspectFit
    rotation: -8
    opacity: 0.9
    mipmap: true

    SequentialAnimation {
        id: golpe
        PropertyAction { target: sello; property: "opacity"; value: 0 }
        PauseAnimation { duration: 350 }
        ParallelAnimation {
            NumberAnimation { target: sello; property: "scale"; from: 2.6; to: 0.94; duration: 190; easing.type: Easing.InQuad }
            NumberAnimation { target: sello; property: "opacity"; from: 0; to: 0.95; duration: 150 }
            NumberAnimation { target: sello; property: "rotation"; from: -20; to: -8; duration: 190 }
        }
        NumberAnimation { target: sello; property: "scale"; to: 1; duration: 130; easing.type: Easing.OutQuad }
        NumberAnimation { target: sello; property: "opacity"; to: 0.9; duration: 400 }
    }

    Accessible.role: Accessible.StaticText
    Accessible.name: frase
}
