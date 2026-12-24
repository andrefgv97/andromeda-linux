/*
    Fondos vivos de Andromeda: el que elijas de fondos.js, con el motor de Motor.qml.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: fondo

    accentColor: motor.acento

    Motor {
        id: motor
        anchors.fill: parent
        cual: fondo.configuration.Escena
        animacion: fondo.configuration.Animacion
        siguePuntero: fondo.configuration.Sigue
        fugaces: fondo.configuration.Fugaces
        cambiaConLaHora: fondo.configuration.Noche
        pausarTapado: fondo.configuration.PausarTapado
        pausarConBateria: fondo.configuration.PausarConBateria
        pausarSinAceleracion: fondo.configuration.PausarSinAceleracion
        pausarEnEstudio: fondo.configuration.PausarEnEstudio
    }
}
