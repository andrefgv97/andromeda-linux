/*
    Ajustes del cielo de esta noche: desde dónde se mira. Vacío, se calcula con la
    zona horaria del sistema (sin internet ni servicios de ubicación).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    id: pagina

    property alias cfg_Latitud: latitud.text
    property alias cfg_Longitud: longitud.text

    readonly property bool es: Qt.locale().name.startsWith("es")

    Kirigami.FormLayout {
        QQC2.TextField {
            id: latitud
            Kirigami.FormData.label: pagina.es ? "Latitud:" : "Latitude:"
            placeholderText: pagina.es ? "p. ej. 19.43 (sur: negativa)" : "e.g. 40.71 (south: negative)"
            validator: RegularExpressionValidator { regularExpression: /^$|^-?\d{1,2}(\.\d+)?$/ }
        }

        QQC2.TextField {
            id: longitud
            Kirigami.FormData.label: pagina.es ? "Longitud:" : "Longitude:"
            placeholderText: pagina.es ? "p. ej. -99.13 (oeste: negativa)" : "e.g. -74.01 (west: negative)"
            validator: RegularExpressionValidator { regularExpression: /^$|^-?\d{1,3}(\.\d+)?$/ }
        }

        QQC2.Label {
            Layout.maximumWidth: Kirigami.Units.gridUnit * 22
            wrapMode: Text.Wrap
            text: pagina.es ? "Vacías, se usa la ciudad principal de tu zona horaria. Nada se consulta en internet."
                            : "When empty, the main city of your time zone is used. Nothing is looked up online."
        }
    }
}
