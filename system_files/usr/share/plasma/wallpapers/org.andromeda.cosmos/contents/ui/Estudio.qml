/*
    Avisa cuando el Modo Estudio está encendido (andromeda estudio on), para que el fondo se
    quede quieto mientras se graba. El modo está encendido mientras su nombre tenga dueño en
    D-Bus, así que se sabe al momento y sin preguntar cada rato.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.workspace.dbus as DBus

Item {
    readonly property bool encendido: vigia.registered

    DBus.DBusServiceWatcher {
        id: vigia
        busType: DBus.BusType.Session
        watchedService: "org.andromedalinux.Estudio"
    }
}
