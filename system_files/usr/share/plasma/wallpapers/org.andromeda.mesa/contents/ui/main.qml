/*
    La mesa: el material de un tema bajo una lámpara que sigue al puntero. Lo dibuja el motor de los fondos
    vivos (org.andromeda.vivos, escenas/Mesa.qml); este complemento queda para quien ya lo tenía puesto.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.plasmoid
import "../../../org.andromeda.vivos/contents/ui" as Vivos

WallpaperItem {
    id: mesa

    accentColor: motor.acento

    Vivos.Motor {
        id: motor
        anchors.fill: parent
        cual: ["lino", "metal", "papel"].includes(mesa.configuration.Material) ? mesa.configuration.Material : "lino"
        siguePuntero: mesa.configuration.Sigue
        cambiaConLaHora: mesa.configuration.Noche
    }
}
