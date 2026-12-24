/*
    Una cosa del foro. Cada una son dos imágenes sin luz, su color y su relieve: noche.frag las alumbra.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Image {
    required property string cual
    required property bool relieve

    source: "imagenes/" + cual + (relieve ? "-r" : "") + ".webp"
    mipmap: true
}
