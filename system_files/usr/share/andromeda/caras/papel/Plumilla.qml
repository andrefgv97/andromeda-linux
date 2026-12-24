/*
    El cursor: una raya de tinta que respira en vez de parpadear.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Rectangle {
    property color tinta: "#2a231c"
    property var dueno: null

    width: 2
    radius: 1
    color: tinta
    visible: dueno !== null && dueno.activeFocus
    SequentialAnimation on opacity {
        running: true
        loops: Animation.Infinite
        PauseAnimation { duration: 480 }
        NumberAnimation { to: 0.12; duration: 260 }
        PauseAnimation { duration: 160 }
        NumberAnimation { to: 1; duration: 200 }
    }
}
