/*
    Por capas: láminas de vidrio, anillos de neón o el cielo de Mercury, cada cosa a su profundidad.

    Las capas se recorren cuando el puntero pasa por el escritorio, las de enfrente más que las del
    fondo. Solas no se mueven, salvo las estrellas de Mercury, que titilan: se quedan quietas si algo
    tapa el escritorio, con poca batería o mientras se graba. Sin aceleración gráfica (máquinas
    virtuales) todo está quieto. Las imágenes salen de assets/temas/capas.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Window
import org.kde.plasma.plasmoid
import "cielos.js" as Cielos

WallpaperItem {
    id: fondo

    // hondo: cuánto se recorre la capa, en anchos de pantalla. giro: cuántos grados da la vuelta
    // alrededor de su centro (centro: en anchos y altos de la pantalla).
    readonly property var mundos: ({
        "cristal": { "color": "#0B4F8F", "capas": [
            { "imagen": "cristal-atras", "hondo": 0.012, "giro": 0 },
            { "imagen": "cristal-frente", "hondo": 0.034, "giro": 0 }] },
        "consola": { "color": "#0C2A0C", "centro": [0.66, 0.45], "capas": [
            { "imagen": "consola-anillos", "hondo": 0.008, "giro": 7 },
            { "imagen": "consola-arcos", "hondo": 0.016, "giro": -16 },
            { "imagen": "consola-frente", "hondo": 0.030, "giro": 26 }] },
        "mercury": { "color": "#D9B46A", "capas": [], "cielo": Cielos.cielos.mercury },
        "mercuryclaro": { "color": "#8E6A1E", "capas": [], "cielo": Cielos.cielos.mercuryclaro }
    })
    readonly property string material: mundos[configuration.Material] ? configuration.Material : "cristal"
    readonly property var este: mundos[material]
    readonly property bool sinAceleracion: aceleracion.status === Loader.Ready && aceleracion.item.sinAceleracion
    readonly property bool sigue: configuration.Sigue && !sinAceleracion
    // Lo que se mueve solo descansa cuando nadie lo ve o cuando estorba.
    readonly property bool titilan: configuration.Vive && !!este.cielo && !sinAceleracion
    readonly property bool vivo: titilan && !(vigia.status === Loader.Ready && vigia.item.tapado)
        && !(bateria.status === Loader.Ready && bateria.item.baja) && !(estudio.status === Loader.Ready && estudio.item.encendido)

    // Las imágenes están hechas para 2560 × 1440 y sobresalen un 6 % del ancho por cada lado.
    readonly property real escala: Math.max(width / 2560, height / 1440)

    // Dónde está el puntero, de −1 a 1 desde el centro.
    property real px: 0
    property real py: 0

    accentColor: este.color

    Rectangle {
        anchors.fill: parent
        color: fondo.este.color
    }

    Item {
        anchors.fill: parent
        clip: true

        Image {
            anchors.fill: parent
            source: Qt.resolvedUrl("../images/" + fondo.material + ".jpg")
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
        }

        Repeater {
            model: fondo.este.capas

            Image {
                id: capa
                required property var modelData

                width: 2867 * fondo.escala
                height: 1747 * fondo.escala
                x: (fondo.width - width) / 2 - fondo.px * modelData.hondo * fondo.width
                y: (fondo.height - height) / 2 - fondo.py * modelData.hondo * fondo.width
                source: Qt.resolvedUrl("../images/" + modelData.imagen + ".webp")
                asynchronous: true
                smooth: true

                transform: Rotation {
                    origin.x: capa.width / 2 + ((fondo.este.centro || [0.5, 0.5])[0] - 0.5) * 2560 * fondo.escala
                    origin.y: capa.height / 2 + ((fondo.este.centro || [0.5, 0.5])[1] - 0.5) * 1440 * fondo.escala
                    angle: fondo.px * capa.modelData.giro
                }
            }
        }
    }

    Loader {
        anchors.fill: parent
        active: !!fondo.este.cielo
        sourceComponent: Cielo {
            datos: fondo.este.cielo
            px: fondo.px
            py: fondo.py
            titilan: fondo.titilan
            vivo: fondo.vivo
        }
    }

    // La zona de íconos está encima de este fondo y se queda con el puntero. Una hoja invisible
    // hasta arriba de la ventana lo ve pasar sin quitárselo a nadie, ni sus clics.
    Item {
        parent: fondo.Window.window ? fondo.Window.window.contentItem : fondo
        anchors.fill: parent
        z: 1000

        HoverHandler {
            enabled: fondo.sigue
            onPointChanged: {
                if (hovered) {
                    fondo.px = Math.max(-1, Math.min(1, point.position.x / fondo.width * 2 - 1));
                    fondo.py = Math.max(-1, Math.min(1, point.position.y / fondo.height * 2 - 1));
                }
            }
        }
    }

    Behavior on px {
        enabled: fondo.sigue
        SmoothedAnimation { duration: 1100; velocity: -1; easing.type: Easing.OutQuad }
    }
    Behavior on py {
        enabled: fondo.sigue
        SmoothedAnimation { duration: 1100; velocity: -1; easing.type: Easing.OutQuad }
    }

    // Los mismos vigías del fondo de la galaxia. Si alguno no carga, el fondo sigue funcionando.
    Loader {
        id: aceleracion
        source: Qt.resolvedUrl("../../../org.andromeda.cosmos/contents/ui/Aceleracion.qml")
    }
    Loader {
        id: vigia
        active: !!fondo.este.cielo && fondo.configuration.Vive
        source: Qt.resolvedUrl("../../../org.andromeda.cosmos/contents/ui/Vigia.qml")
    }
    Loader {
        id: bateria
        active: !!fondo.este.cielo && fondo.configuration.Vive
        source: Qt.resolvedUrl("../../../org.andromeda.cosmos/contents/ui/Bateria.qml")
    }
    Loader {
        id: estudio
        active: !!fondo.este.cielo && fondo.configuration.Vive
        source: Qt.resolvedUrl("../../../org.andromeda.cosmos/contents/ui/Estudio.qml")
    }

    // Los nombres de tus archivos, con la letra del tema.
    Loader {
        source: Qt.resolvedUrl("../../../org.andromeda.cosmos/contents/ui/Letra.qml")
    }
}
