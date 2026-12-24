/*
    Andromeda cósmico: fondo animado de Andromeda Linux.

    La galaxia de Andrómeda gira despacio, como un disco, y las estrellas titilan. De noche
    cae alguna fugaz (ver Galaxia.qml y Fugaces.qml).
    Para gastar poco dibuja a 20 cuadros por segundo, y se pausa sola cuando una
    ventana maximizada o un juego tapa el escritorio, con batería baja, con el Modo
    Estudio encendido o si el escritorio se dibuja sin aceleración gráfica (máquinas
    virtuales).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: fondo

    readonly property bool tapado: configuration.PausarTapado
        && vigia.status === Loader.Ready && vigia.item.tapado
    readonly property bool bateriaBaja: configuration.PausarConBateria
        && bateria.status === Loader.Ready && bateria.item.baja
    readonly property bool sinAceleracion: configuration.PausarSinAceleracion
        && aceleracion.status === Loader.Ready && aceleracion.item.sinAceleracion
    readonly property bool grabando: configuration.PausarEnEstudio
        && estudio.status === Loader.Ready && estudio.item.encendido
    readonly property bool animando: configuration.Animacion && !tapado && !bateriaBaja
        && !sinAceleracion && !grabando

    property real angulo: 0
    property real fase: 0

    accentColor: "#8B5CF6"

    Galaxia {
        anchors.fill: parent
        angulo: fondo.angulo
        fase: fondo.fase
        animando: fondo.animando
        fugaces: fondo.configuration.Fugaces
    }

    // Una vuelta cada cinco minutos, a 20 cuadros por segundo.
    Timer {
        interval: 50
        repeat: true
        running: fondo.animando
        onTriggered: {
            fondo.angulo = (fondo.angulo - 0.06) % 360;
            fondo.fase = fondo.fase + 0.05;
        }
    }

    // Vigías opcionales: si alguno no carga, el fondo sigue funcionando.
    Loader {
        id: vigia
        active: fondo.configuration.PausarTapado
        source: "Vigia.qml"
    }

    Loader {
        id: bateria
        active: fondo.configuration.PausarConBateria
        source: "Bateria.qml"
    }

    Loader {
        id: aceleracion
        active: fondo.configuration.PausarSinAceleracion
        source: "Aceleracion.qml"
    }

    Loader {
        id: estudio
        active: fondo.configuration.PausarEnEstudio
        source: "Estudio.qml"
    }

    // Los nombres de tus archivos, con la letra del tema.
    Loader {
        source: "Letra.qml"
    }
}
