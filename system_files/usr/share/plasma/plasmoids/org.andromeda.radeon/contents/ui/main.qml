/*
    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.andromeda.estilo

PlasmoidItem {
    id: raiz
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.icon: "andromeda-radeon"
    preferredRepresentation: fullRepresentation
    toolTipMainText: Estilo.t("Rendimiento Radeon", "Radeon performance")

    fullRepresentation: Escenario {
        id: sala
        nombre: "radeon"
        anchoIdeal: 840
        altoIdeal: 625
        conCielo: false
        Layout.minimumWidth: 670
        Layout.minimumHeight: 480

        Ordenes { id: ordenes }
        PanelGPU {
            id: panel
            anchors.fill: parent
            onSolicitar: (args) => {
                const orden = ["/usr/bin/andromeda-gpu"].concat(args, ["--json"]);
                ordenes.leer(orden, (datos) => panel.recibir(args[0], datos));
            }
            Component.onCompleted: consultar(["estado"])
        }
        Timer {
            interval: 2000
            repeat: true
            running: panel.visible && sala.Window.visibility !== Window.Minimized
            onTriggered: panel.consultar(["estado"])
        }
    }
}
