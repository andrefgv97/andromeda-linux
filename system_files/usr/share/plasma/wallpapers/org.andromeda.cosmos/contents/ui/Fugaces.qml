/*
    Estrellas fugaces, tantas como verías afuera esta noche con un cielo oscuro: de seis a
    diez por hora una noche cualquiera, una cada medio minuto en las Gemínidas. Solo de
    noche, según la zona horaria del sistema; nada se consulta en internet.

    Las de una misma lluvia salen todas del mismo punto (el radiante), como en el cielo, y
    cada lluvia tiene su velocidad y su color. Las cuentas están en meteoros.js.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.plasma5support as P5Support
import "file:///usr/lib64/qt6/qml/org/andromeda/estilo/astronomia.js" as Astro
import "file:///usr/lib64/qt6/qml/org/andromeda/estilo/meteoros.js" as Meteoros

Item {
    id: fugaces

    // Dónde está la galaxia en la pantalla: el radiante se coloca alrededor de ella.
    property real galaxiaX: width * 0.58
    property real galaxiaY: height * 0.47
    property real lat: NaN
    property real lon: NaN
    // Las que han caído, para las pruebas.
    property int cuenta: 0

    // Hacia dónde queda el radiante de una lluvia, visto desde Andrómeda, y qué tan lejos.
    function radiante(lluvia) {
        const de1 = Astro.M31.dec * Astro.RAD;
        const de2 = lluvia.dec * Astro.RAD;
        const da = (lluvia.ar - Astro.M31.ar) * Astro.RAD;
        const angulo = Math.atan2(Math.sin(da), Math.cos(de1) * Math.tan(de2) - Math.sin(de1) * Math.cos(da));
        const lejos = Math.acos(Math.max(-1, Math.min(1, Math.sin(de1) * Math.sin(de2) + Math.cos(de1) * Math.cos(de2) * Math.cos(da))));
        // Norte arriba y este a la izquierda, como en las fotos del cielo.
        const d = height * (0.30 + 0.80 * lejos / (Math.PI / 2));
        return { x: galaxiaX - Math.sin(angulo) * d, y: galaxiaY - Math.cos(angulo) * d };
    }

    // Qué tan brillante es la siguiente: hay muchas débiles por cada una que se recuerda.
    function brillo(r) {
        const magnitud = -3.5 + Math.log(1 + Math.random() * (Math.pow(r, 7) - 1)) / Math.log(r);
        return Math.max(0, Math.min(1, (3.6 - magnitud) / 7));
    }

    function lanzar(lluvia) {
        const x = width * (0.06 + 0.88 * Math.random());
        const y = height * (0.04 + 0.66 * Math.random());
        let angulo;
        let largo = 1;
        if (lluvia.ar === undefined) {
            angulo = Math.PI * (0.12 + 0.76 * Math.random());     // hacia abajo, a su manera
        } else {
            const r = radiante(lluvia);
            angulo = Math.atan2(y - r.y, x - r.x);
            // Cerca del radiante vienen de frente y se ven cortas.
            largo = Math.max(0.25, Math.min(1, Math.hypot(x - r.x, y - r.y) / (0.8 * height)));
        }
        const luz = brillo(lluvia.r);
        cuenta += 1;
        estela.createObject(fugaces, {
            x: x, y: y, rotation: angulo * 180 / Math.PI,
            recorrido: height * (0.14 + 0.24 * luz) * largo * (0.8 + 0.4 * Math.random()),
            tarda: 560 * 40 / lluvia.v * (0.85 + 0.3 * Math.random()),
            luz: luz, color: lluvia.color, rapida: lluvia.v > 55
        });
    }

    // El tiempo entre una y otra es azar puro, como en el cielo. Si falta mucho, se vuelve a
    // mirar en diez minutos: mientras tanto el radiante pudo salir o amanecer.
    function esperar() {
        const lista = Meteoros.porHora(new Date(), lat, lon);
        const total = lista.reduce((s, una) => s + una.n, 0);
        const segundos = total > 0 ? -Math.log(1 - Math.random()) * 3600 / total : 1e9;
        reloj.toca = null;
        if (segundos < 600) {
            let dado = Math.random() * total;
            reloj.toca = lista[lista.length - 1].lluvia;
            for (const una of lista) {
                dado -= una.n;
                if (dado <= 0) {
                    reloj.toca = una.lluvia;
                    break;
                }
            }
        }
        reloj.interval = Math.max(400, Math.min(segundos, 600) * 1000);
        reloj.restart();
    }

    Timer {
        id: reloj
        property var toca: null
        onTriggered: {
            if (toca) {
                fugaces.lanzar(toca);
            }
            fugaces.esperar();
        }
    }

    P5Support.DataSource {
        id: lugar
        engine: "executable"
        connectedSources: []
        onNewData: (fuente, datos) => {
            lugar.disconnectSource(fuente);
            try {
                const r = JSON.parse(String(datos["stdout"] || "").trim());
                if (r.lat !== null && r.lon !== null) {
                    fugaces.lat = r.lat;
                    fugaces.lon = r.lon;
                }
            } catch (e) {
                // Sin lugar: de siete de la tarde a seis de la mañana.
            }
            fugaces.esperar();
        }
    }

    Component.onCompleted: lugar.connectSource("/usr/libexec/andromeda-cielo")

    Component {
        id: estela

        Item {
            id: una

            property real recorrido: 200
            property real tarda: 500
            property real luz: 0.5
            property string color: "azul"
            property bool rapida: false
            property real avance: 0

            readonly property real grueso: fugaces.height / 1080 * (9 + 13 * luz)

            // El rastro que dejan las rápidas y brillantes: se queda un momento.
            Image {
                visible: una.rapida && una.luz > 0.62
                y: -height / 2
                width: una.recorrido * una.avance
                height: una.grueso * 0.9
                source: Qt.resolvedUrl("../images/fugaz-" + una.color + ".png")
                mirror: true
                smooth: true
                opacity: 0

                SequentialAnimation on opacity {
                    running: una.rapida && una.luz > 0.62
                    PauseAnimation { duration: una.tarda * 0.7 }
                    NumberAnimation { to: 0.34; duration: una.tarda * 0.3 }
                    NumberAnimation { to: 0; duration: 1700; easing.type: Easing.OutQuad }
                }
            }

            // La estela se estira con el vuelo; la cabeza conserva su forma.
            Item {
                id: vuelo
                x: una.recorrido * una.avance
                opacity: 0

                Image {
                    readonly property real cola: Math.min(una.recorrido * 0.62, una.recorrido * una.avance)
                    x: -cola
                    y: -height / 2
                    width: cola
                    height: una.grueso
                    source: Qt.resolvedUrl("../images/fugaz-" + una.color + ".png")
                    smooth: true
                }

                Image {
                    x: -width / 2
                    y: -height / 2
                    width: una.grueso * 1.7
                    height: width
                    source: Qt.resolvedUrl("../images/fugaz-" + una.color + "-cabeza.png")
                    smooth: true
                    mipmap: true
                }
            }

            ParallelAnimation {
                running: true
                NumberAnimation { target: una; property: "avance"; from: 0; to: 1; duration: una.tarda }
                SequentialAnimation {
                    NumberAnimation { target: vuelo; property: "opacity"; to: 0.4 + 0.6 * una.luz; duration: una.tarda * 0.25 }
                    PauseAnimation { duration: una.tarda * 0.4 }
                    NumberAnimation { target: vuelo; property: "opacity"; to: 0; duration: una.tarda * 0.35; easing.type: Easing.InQuad }
                }
            }

            Timer {
                interval: una.tarda + 2100
                running: true
                onTriggered: una.destroy()
            }
        }
    }
}
