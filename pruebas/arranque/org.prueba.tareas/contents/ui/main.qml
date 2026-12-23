/*
    Solo para la prueba de arranque: dice qué ventanas ve la barra de tareas y con qué acceso
    del menú reconoció a cada una (de ahí salen su nombre y su ícono), y se cierra.

        plasmawindowed org.prueba.tareas     → TAREAS [{"titulo": …, "acceso": …, "activa": …}, …]

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.plasmoid
import org.kde.taskmanager as TaskManager

PlasmoidItem {
    preferredRepresentation: fullRepresentation

    fullRepresentation: Item {
        implicitWidth: 200
        implicitHeight: 100

        TaskManager.TasksModel {
            id: ventanas
            groupMode: TaskManager.TasksModel.GroupDisabled
            filterByVirtualDesktop: false
            filterByScreen: false
            filterByActivity: false
        }

        Timer {
            interval: 3000
            running: true
            onTriggered: {
                const R = TaskManager.AbstractTasksModel;
                const lista = [];
                for (let i = 0; i < ventanas.count; i++) {
                    const cual = ventanas.makeModelIndex(i);
                    lista.push({ titulo: ventanas.data(cual, 0), acceso: String(ventanas.data(cual, R.LauncherUrlWithoutIcon)),
                                 activa: ventanas.data(cual, R.IsActive) === true, minimizada: ventanas.data(cual, R.IsMinimized) === true });
                }
                console.warn("TAREAS", JSON.stringify(lista));
                Qt.quit();
            }
        }
    }
}
