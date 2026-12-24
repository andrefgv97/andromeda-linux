/*
    El cielo de Mercury con el sigilo en medio, de noche o de día (ver Cielo.qml y assets/temas/cielos.py).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."
import "../../../../org.andromeda.capas/contents/ui" as Capas
import "../../../../org.andromeda.capas/contents/ui/cielos.js" as Cielos

Escena {
    id: escena

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../../../../org.andromeda.capas/contents/images/" + (escena.variante === "dia" ? "mercuryclaro" : "mercury") + ".jpg")
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }

    Capas.Cielo {
        anchors.fill: parent
        datos: Cielos.cielos[escena.variante === "dia" ? "mercuryclaro" : "mercury"]
        px: escena.px
        py: escena.py
        titilan: escena.anima
        reloj: escena.reloj % 14
    }
}
