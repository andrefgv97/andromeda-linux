/*
    Para los widgets que trabajan solos: «puesto» mientras el equipo está en el modo Eco, IA o Juegos. Ahí
    descansan, nada se mide ni da vueltas, y siguen donde iban al volver a Normal.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.workspace.dbus as DBus

Item {
    readonly property bool puesto: vigia.registered

    DBus.DBusServiceWatcher {
        id: vigia
        busType: DBus.BusType.Session
        watchedService: "org.andromedalinux.Modo"
    }
}
