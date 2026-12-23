/*
    Un número o un título grande, con la letra de títulos del tema.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Text {
    color: Estilo.numero
    style: Estilo.este.relieve ? Text.Sunken : Text.Normal
    styleColor: Estilo.este.relieve || "transparent"
    font.family: Estilo.letraTitulos
}
