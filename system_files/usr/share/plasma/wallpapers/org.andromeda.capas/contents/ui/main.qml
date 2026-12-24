/*
    Por capas: láminas de vidrio, anillos de neón o el cielo de Mercury. Los dibuja el motor de los fondos
    vivos (org.andromeda.vivos); este complemento queda para quien ya lo tenía puesto, y guarda las imágenes.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.plasmoid
import "../../../org.andromeda.vivos/contents/ui" as Vivos

WallpaperItem {
    id: capas

    accentColor: motor.acento

    Vivos.Motor {
        id: motor
        anchors.fill: parent
        cual: ({ "consola": "anillos", "mercury": "sigilo", "mercuryclaro": "sigilo-dia" })[capas.configuration.Material] || "laminas"
        siguePuntero: capas.configuration.Sigue
        animacion: capas.configuration.Vive
    }
}
