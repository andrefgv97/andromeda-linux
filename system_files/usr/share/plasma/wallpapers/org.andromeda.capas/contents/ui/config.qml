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
    property alias cfg_Vive: vive.checked

    readonly property bool es: Qt.locale().name.startsWith("es")

    QQC2.ComboBox {
        Kirigami.FormData.label: root.es ? "Las capas son de:" : "The layers are made of:"
        textRole: "text"
        valueRole: "value"
        model: [
            { "value": "cristal", "text": root.es ? "Láminas de vidrio" : "Panes of glass" },
            { "value": "consola", "text": root.es ? "Anillos de neón" : "Neon rings" },
            { "value": "mercury", "text": root.es ? "Cielo de Mercury, de noche" : "Mercury's sky, by night" },
            { "value": "mercuryclaro", "text": root.es ? "Cielo de Mercury, de día" : "Mercury's sky, by day" }
        ]
        currentIndex: Math.max(0, indexOfValue(root.cfg_Material))
        onActivated: root.cfg_Material = currentValue
        Component.onCompleted: currentIndex = Math.max(0, indexOfValue(root.cfg_Material))
    }

    QQC2.CheckBox {
        id: sigue
        text: root.es ? "Se mueven un poco con el puntero" : "They shift a little with the pointer"
    }

    QQC2.CheckBox {
        id: vive
        visible: root.cfg_Material.startsWith("mercury")
        text: root.es ? "Las estrellas titilan" : "The stars twinkle"
    }
}
