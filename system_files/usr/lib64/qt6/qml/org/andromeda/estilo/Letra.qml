/*
    La letra del tema, al momento, en la ventana donde esté: la barra, con lo que se abre de ella, o el escritorio.

    Al cambiar de tema, Plasma estrena colores, marcos e íconos, pero lo que ya estaba dibujado (el reloj, el
    menú, los nombres de tus archivos) seguía con la letra anterior hasta la próxima sesión. Esto se la cambia.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import "letra.js" as Repaso

Item {
    id: letra

    readonly property Item raiz: Window.window ? Window.window.contentItem : null

    function poner() {
        const antes = Estilo.letrasDeAntes.filter((x) => x !== Estilo.letraDelSistema);
        if (raiz && antes.length > 0 && Estilo.falta(raiz)) {
            Repaso.poner(raiz, antes, Estilo.letraDelSistema);
        }
    }

    visible: false
    onRaizChanged: reciente.restart()

    Connections {
        target: Estilo

        function onLetraDelSistemaChanged() {
            letra.poner();
        }
    }

    // Recién llegada a una ventana, espera a que las demás piezas también estén.
    Timer {
        id: reciente

        interval: 600
        onTriggered: letra.poner()
    }
}
