/*
    Plasma necesita un Item para la vista completa, incluso si solo la precarga.
    El Loader es esa vista. Plasma controla la ventana, el foco y el cierre.
    Al pasar por el botón preparamos la hoja. Al cerrar descartamos la hoja
    y sus imágenes después de una pausa, sin destruir el Loader de Plasma.
    En el escritorio y en las ventanas independientes la hoja sigue montada.

    SPDX-FileCopyrightText: 2013 Marco Martin <mart@kde.org>
    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts

Loader {
    id: globo

    required property bool enBarra
    required property bool abierto
    required property Item boton
    property int espera: 20000
    property bool preparado: false
    readonly property Item hoja: item as Item

    active: !enBarra || abierto || preparado
    asynchronous: enBarra && !abierto
    focus: true

    // CompactApplet consulta los límites en la raíz de la vista.
    Layout.minimumWidth: hoja ? hoja.Layout.minimumWidth : 0
    Layout.minimumHeight: hoja ? hoja.Layout.minimumHeight : 0
    Layout.preferredWidth: hoja ? hoja.Layout.preferredWidth : -1
    Layout.preferredHeight: hoja ? hoja.Layout.preferredHeight : -1
    Layout.maximumWidth: hoja ? hoja.Layout.maximumWidth : Infinity
    Layout.maximumHeight: hoja ? hoja.Layout.maximumHeight : Infinity

    onActiveFocusChanged: if (activeFocus && hoja) hoja.forceActiveFocus()
    onAbiertoChanged: if (abierto && enBarra) preparado = true

    HoverHandler {
        id: aviso
        parent: globo.boton
        enabled: globo.enBarra && !!globo.boton
    }
    Timer {
        interval: 80
        // Plasma puede destruir la vista compacta y su HoverHandler antes que la hoja.
        running: globo.enBarra && !globo.abierto && !!globo.boton && !!aviso && aviso.hovered
        onTriggered: {
            globo.preparado = true;
            ida.restart();
        }
    }
    Timer {
        id: ida
        interval: globo.espera
        running: globo.preparado && !globo.abierto
        onTriggered: globo.preparado = false
    }
}
