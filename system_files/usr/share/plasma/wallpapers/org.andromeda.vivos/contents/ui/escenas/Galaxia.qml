/*
    La galaxia de Andrómeda, la del fondo de siempre: una vuelta cada cinco minutos.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."
import "../../../../org.andromeda.cosmos/contents/ui" as Cosmos

Escena {
    id: escena

    Cosmos.Galaxia {
        anchors.fill: parent
        angulo: -(escena.reloj * 1.2) % 360
        fase: escena.reloj
        animando: escena.vivo
        fugaces: escena.fugaces
    }
}
