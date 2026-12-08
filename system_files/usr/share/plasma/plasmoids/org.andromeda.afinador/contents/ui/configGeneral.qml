/*
    Ajustes del afinador: la afinación de las cuerdas y el La de referencia.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    id: pagina

    property string cfg_Afinacion
    property alias cfg_La4: la.value

    readonly property bool es: Qt.locale().name.startsWith("es")

    Kirigami.FormLayout {
        QQC2.ComboBox {
            id: afinacion
            Kirigami.FormData.label: pagina.es ? "Cuerdas:" : "Strings:"
            textRole: "texto"
            valueRole: "clave"
            model: [
                { clave: "guitarra", texto: pagina.es ? "Guitarra estándar (Mi La Re Sol Si Mi)" : "Standard guitar (E A D G B E)" },
                { clave: "dropd", texto: pagina.es ? "Guitarra en Drop D (Re La Re Sol Si Mi)" : "Drop D guitar (D A D G B E)" },
                { clave: "bajo", texto: pagina.es ? "Bajo de cuatro cuerdas (Mi La Re Sol)" : "Four-string bass (E A D G)" },
                { clave: "ukelele", texto: pagina.es ? "Ukelele (Sol Do Mi La)" : "Ukulele (G C E A)" },
                { clave: "cromatico", texto: pagina.es ? "Cromático (cualquier nota)" : "Chromatic (any note)" }
            ]
            onActivated: pagina.cfg_Afinacion = currentValue
            Component.onCompleted: currentIndex = Math.max(0, indexOfValue(pagina.cfg_Afinacion))
        }

        QQC2.SpinBox {
            id: la
            Kirigami.FormData.label: pagina.es ? "La de referencia (Hz):" : "Reference A (Hz):"
            from: 415
            to: 466
        }
    }
}
