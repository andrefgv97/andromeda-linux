/*
    Avisa cuando el equipo está en un modo (Eco, IA, Juegos o Estudio), para que el fondo se
    quede quieto. Un modo está puesto mientras su nombre tenga dueño en D-Bus, así que se sabe
    al momento y sin preguntar cada rato.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.workspace.dbus as DBus

Item {
    readonly property bool encendido: estudio.registered || modo.registered

    DBus.DBusServiceWatcher {
        id: estudio
        busType: DBus.BusType.Session
        watchedService: "org.andromedalinux.Estudio"
    }
    DBus.DBusServiceWatcher {
        id: modo
        busType: DBus.BusType.Session
        watchedService: "org.andromedalinux.Modo"
    }
}
