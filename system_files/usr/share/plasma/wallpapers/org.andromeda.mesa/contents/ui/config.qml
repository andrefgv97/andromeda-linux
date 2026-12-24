/*
    Ajustes de la mesa.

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
    property alias cfg_Noche: noche.checked

    readonly property bool es: Qt.locale().name.startsWith("es")

    QQC2.ComboBox {
        Kirigami.FormData.label: root.es ? "La mesa es de:" : "The desk is made of:"
        textRole: "text"
        valueRole: "value"
        model: [
            { "value": "lino", "text": root.es ? "Lino oscuro" : "Dark linen" },
            { "value": "metal", "text": root.es ? "Tela de bocina" : "Speaker cloth" },
            { "value": "papel", "text": root.es ? "Escritorio de roble" : "Oak desk" }
        ]
        currentIndex: Math.max(0, indexOfValue(root.cfg_Material))
        onActivated: root.cfg_Material = currentValue
        Component.onCompleted: currentIndex = Math.max(0, indexOfValue(root.cfg_Material))
    }

    QQC2.CheckBox {
        id: sigue
        Kirigami.FormData.label: root.es ? "La lámpara:" : "The lamp:"
        text: root.es ? "Sigue al puntero" : "Follows the pointer"
    }

    QQC2.CheckBox {
        id: noche
        text: root.es ? "Se pone más cálida de noche" : "Gets warmer at night"
    }
}
