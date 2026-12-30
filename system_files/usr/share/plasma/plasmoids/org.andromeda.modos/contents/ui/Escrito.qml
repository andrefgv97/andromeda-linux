/*
    La letra del tablero: B612, la que Airbus encargó para las pantallas de sus cabinas. La dibuja Qt y no el sistema,
    porque el tablero se agranda completo: la del sistema se estiraría como una foto.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Text {
    font.family: "B612"
    font.pixelSize: 12
    renderType: Text.QtRendering
}
