/*
    Ajustes del fondo por capas.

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
    property string cfg_Material
    property alias cfg_Sigue: sigue.checked

    readonly property bool es: Qt.locale().name.startsWith("es")

    QQC2.ComboBox {
        Kirigami.FormData.label: root.es ? "Las capas son de:" : "The layers are made of:"
        textRole: "text"
        valueRole: "value"
        model: [
            { "value": "cristal", "text": root.es ? "Láminas de vidrio" : "Panes of glass" },
            { "value": "consola", "text": root.es ? "Anillos de neón" : "Neon rings" }
        ]
        currentIndex: Math.max(0, indexOfValue(root.cfg_Material))
        onActivated: root.cfg_Material = currentValue
        Component.onCompleted: currentIndex = Math.max(0, indexOfValue(root.cfg_Material))
    }

    QQC2.CheckBox {
        id: sigue
        text: root.es ? "Se mueven un poco con el puntero" : "They shift a little with the pointer"
    }
}
