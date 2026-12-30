/*
    Ajustes del fondo animado de Andromeda.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    id: root

    twinFormLayouts: parentLayout

    property alias formLayout: root
    property alias cfg_Animacion: animacion.checked
    property alias cfg_Fugaces: fugaces.checked
    property alias cfg_PausarTapado: tapado.checked
    property alias cfg_PausarConBateria: bateria.checked
    property alias cfg_PausarSinAceleracion: aceleracion.checked
    property alias cfg_PausarEnEstudio: estudio.checked

    readonly property bool es: Qt.locale().name.startsWith("es")

    QQC2.CheckBox {
        id: animacion
        Kirigami.FormData.label: root.es ? "Movimiento:" : "Motion:"
        text: root.es ? "La galaxia gira despacio y las estrellas titilan" : "The galaxy spins slowly and the stars twinkle"
    }

    QQC2.CheckBox {
        id: fugaces
        enabled: animacion.checked
        text: root.es ? "Estrellas fugaces de noche, tantas como verías afuera" : "Shooting stars at night, as many as you would see outside"
    }

    QQC2.CheckBox {
        id: tapado
        enabled: animacion.checked
        text: root.es ? "Pausar cuando una ventana maximizada o un juego lo tapa" : "Pause while a maximized window or a game covers it"
    }

    QQC2.CheckBox {
        id: bateria
        enabled: animacion.checked
        text: root.es ? "Pausar con batería baja" : "Pause on low battery"
    }

    QQC2.CheckBox {
        id: aceleracion
        enabled: animacion.checked
        text: root.es ? "Quedarse quieto sin aceleración gráfica (máquinas virtuales)" : "Stay still without graphics acceleration (virtual machines)"
    }

    QQC2.CheckBox {
        id: estudio
        enabled: animacion.checked
        text: root.es ? "Quedarse quieto en los modos Eco, IA, Juegos y Estudio" : "Stay still in Eco, AI, Games and Studio modes"
    }

    QQC2.Label {
        text: root.es ? "Creación 3D y Equilibrio siempre pausan el fondo." : "3D Creation and Balance always pause the wallpaper."
    }
}
