/*
    Avisa cuando una ventana maximizada o de pantalla completa (un juego, el
    estudio) tapa el escritorio, para pausar el fondo y no gastar de más.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.taskmanager as TaskManager

Item {
    id: vigia

    property bool tapado: false

    function revisar() {
        let hay = false;
        for (let i = 0; i < ventanas.count; ++i) {
            const indice = ventanas.makeModelIndex(i);
            if (ventanas.data(indice, TaskManager.AbstractTasksModel.IsFullScreen) === true
                || ventanas.data(indice, TaskManager.AbstractTasksModel.IsMaximized) === true) {
                hay = true;
                break;
            }
        }
        tapado = hay;
    }

    TaskManager.VirtualDesktopInfo {
        id: escritorios
    }

    TaskManager.ActivityInfo {
        id: actividades
    }

    TaskManager.TasksModel {
        id: ventanas

        filterByVirtualDesktop: true
        filterByActivity: true
        filterMinimized: true
        filterHidden: true
        virtualDesktop: escritorios.currentDesktop
        activity: actividades.currentActivity
        groupMode: TaskManager.TasksModel.GroupDisabled

        onCountChanged: vigia.revisar()
        onDataChanged: (arriba, abajo, roles) => vigia.revisar()
        onModelReset: vigia.revisar()
    }

    Component.onCompleted: revisar()
}
