/*
    Lluvia de código y notas: fondo animado de Andromeda Linux.

    Caen columnas de código en cian con notas musicales en violeta y rosa. Cada
    columna es una tira ya dibujada (assets/lluvia/generar.py) que solo se mueve, así
    que gasta muy poco. Las columnas lejanas son más chicas, tenues y lentas. Se
    pausa sola cuando una ventana maximizada o un juego tapa el escritorio, con
    batería baja, con el Modo Estudio encendido o si el escritorio se dibuja sin
    aceleración gráfica (máquinas virtuales); entonces queda como una imagen fija.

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

    readonly property int separacion: 26
    readonly property int tiras: 24

    // Números al azar pero siempre iguales para cada columna (la lluvia no cambia
    // de acomodo al reiniciar la sesión).
    function azar(n) {
        const x = Math.sin(n * 12.9898 + 78.233) * 43758.5453;
        return x - Math.floor(x);
    }

    accentColor: "#22D3EE"

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/fondo.jpg")
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }

    Repeater {
        model: Math.ceil(fondo.width / fondo.separacion) + 1

        Image {
            id: columna

            required property int index
            readonly property bool lejos: fondo.azar(index * 7 + 1) < 0.35
            readonly property real tamano: lejos ? 0.72 : 1
            readonly property real fase: fondo.azar(index * 13 + 5)
            property real avance: 0

            source: Qt.resolvedUrl("../images/tira-" + String(Math.floor(fondo.azar(index * 3 + 2) * fondo.tiras)).padStart(2, "0") + ".png")
            x: index * fondo.separacion + (fondo.azar(index * 17 + 3) - 0.5) * 6
            width: 22 * tamano
            height: 572 * tamano
            y: -height + ((avance + fase) % 1) * (fondo.height + height)
            opacity: lejos ? 0.45 : 0.9
            smooth: true

            NumberAnimation on avance {
                from: 0
                to: 1
                loops: Animation.Infinite
                duration: (columna.lejos ? 18000 : 10000) + fondo.azar(columna.index * 29 + 7) * 8000
                running: true
                paused: !fondo.animando
            }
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
        source: Qt.resolvedUrl("../../../org.andromeda.cosmos/contents/ui/Letra.qml")
    }
}
