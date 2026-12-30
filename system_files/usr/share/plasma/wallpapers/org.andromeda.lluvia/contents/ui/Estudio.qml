/*
    Avisa cuando el equipo está en un modo, para que el fondo se
    quede quieto. Un modo está puesto mientras su nombre tenga dueño en D-Bus, así que se sabe
    al momento y sin preguntar cada rato.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.workspace.dbus as DBus

Item {
    readonly property bool encendido: estudio.registered || modo.registered
    // En Creación 3D y Equilibrio se libera la gráfica sin cambiar la preferencia para los demás modos.
    readonly property bool trabajo: edicion.registered || render.registered || equilibrio.registered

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
    DBus.DBusServiceWatcher {
        id: edicion
        busType: DBus.BusType.Session
        watchedService: "org.andromedalinux.Modo.Creacion"
    }
    DBus.DBusServiceWatcher {
        id: render
        busType: DBus.BusType.Session
        watchedService: "org.andromedalinux.Modo.Render"
    }
    DBus.DBusServiceWatcher {
        id: equilibrio
        busType: DBus.BusType.Session
        watchedService: "org.andromedalinux.Modo.Equilibrio"
    }
}
