/*
    Cielo de esta noche: cuándo y hacia dónde mirar para ver la galaxia de Andrómeda,
    con un mapa del cielo (norte abajo, como se ve de frente al norte mirando hacia
    arriba) y el camino de estrella en estrella hasta ella. Si esta noche hay lluvia de
    estrellas, avisa cuál y a qué hora. El lugar sale de la zona horaria del sistema o de
    los ajustes del widget; nada se consulta en internet.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.andromeda.estilo
import "file:///usr/lib64/qt6/qml/org/andromeda/estilo/astronomia.js" as Astro
import "file:///usr/lib64/qt6/qml/org/andromeda/estilo/meteoros.js" as Meteoros

PlasmoidItem {
    id: raiz

    property real latZona: NaN
    property real lonZona: NaN
    readonly property real lat: Plasmoid.configuration.Latitud !== "" ? parseFloat(Plasmoid.configuration.Latitud) : latZona
    readonly property real lon: Plasmoid.configuration.Longitud !== "" ? parseFloat(Plasmoid.configuration.Longitud) : lonZona
    readonly property bool hayLugar: !isNaN(lat) && !isNaN(lon)

    property date ahora: new Date()
    property string titulo: ""
    property string detalle: ""
    property string luna: ""
    property string lluvia: ""       // la lluvia de estrellas de esta noche, si la hay
    property var horaMapa: null      // la hora que dibuja el mapa

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "kstars"
    toolTipMainText: Estilo.t("Cielo de esta noche", "Tonight's sky")
    toolTipSubText: titulo

    function hora(fecha) {
        return Qt.formatTime(fecha, Estilo.espanol ? "HH:mm" : "h:mm AP");
    }

    function dia(fecha) {
        return fecha.toLocaleDateString(Qt.locale(), Estilo.espanol ? "d 'de' MMMM" : "MMMM d");
    }

    function calcular() {
        const es = Estilo.espanol;
        const caen = hayLugar ? Meteoros.estaNoche(ahora, lat, lon) : null;
        const cuantas = !caen ? 0 : caen.n >= 20 ? 5 * Math.round(caen.n / 5) : Math.round(caen.n);
        lluvia = !caen ? "" : es
            ? "Caen las " + caen.lluvia.es + ": unas " + cuantas + " por hora a las " + hora(caen.t) + "."
            : "The " + caen.lluvia.en + " fall: about " + cuantas + " an hour at " + hora(caen.t) + ".";
        if (!hayLugar) {
            titulo = es ? "¿Desde dónde miras?" : "Where are you looking from?";
            detalle = es ? "Pon tu latitud y longitud en los ajustes del widget." : "Set your latitude and longitude in the widget settings.";
            luna = "";
            horaMapa = null;
            return;
        }
        const maxima = Astro.alturaMaxima(lat);
        if (maxima < 15) {
            titulo = es ? "Andrómeda queda muy baja desde aquí" : "Andromeda stays very low from here";
            detalle = es ? "Desde tu latitud sube como mucho " + Math.max(0, Math.round(maxima)) + "° sobre el horizonte norte."
                         : "From your latitude it climbs at most " + Math.max(0, Math.round(maxima)) + "° above the northern horizon.";
            luna = "";
            horaMapa = ahora;
            return;
        }
        let n = Astro.noche(ahora, lat, lon);
        if (n.oscuro && ahora > n.amanecer) {
            n = Astro.noche(new Date(ahora.getTime() + 12 * 3600000), lat, lon);
        }
        if (n.visible.length === 0) {
            const otra = Astro.proximaNoche(ahora, lat, lon);
            titulo = es ? "Andrómeda no se ve esta noche" : "Andromeda is not up tonight";
            detalle = otra ? (es ? "Ahora cruza el cielo de día. Vuelve a verse de noche desde el " + dia(otra) + "."
                                 : "It crosses the daytime sky now. It is back in the night sky from " + dia(otra) + ".")
                           : (es ? "Ahora cruza el cielo de día." : "It crosses the daytime sky now.");
            luna = "";
            horaMapa = n.mejor ? n.mejor.t : ahora;
            return;
        }
        const ya = n.visible.find(m => Math.abs(m.t.getTime() - ahora.getTime()) <= 300000);
        const mejor = n.mejor;
        if (ya) {
            const pos = Astro.horizonte(Astro.M31.ar, Astro.M31.dec, ahora, lat, lon);
            titulo = es ? "Andrómeda está arriba ahora" : "Andromeda is up right now";
            detalle = es ? "A " + Math.round(pos.alt) + "° de altura, hacia " + Astro.direccion(pos.az, true) + "."
                         : Math.round(pos.alt) + "° up, toward " + Astro.direccion(pos.az, false) + ".";
            horaMapa = ahora;
        } else {
            const cercaAnochecer = mejor.t.getTime() - n.anochecer.getTime() <= 3600000;
            const cercaAmanecer = n.amanecer.getTime() - mejor.t.getTime() <= 3600000;
            titulo = cercaAnochecer ? (es ? "Andrómeda se ve al anochecer" : "Andromeda shows up at dusk")
                   : cercaAmanecer ? (es ? "Andrómeda se ve antes del amanecer" : "Andromeda shows up before dawn")
                   : (es ? "Andrómeda se ve esta noche" : "Andromeda is up tonight");
            detalle = es ? "Más alta a las " + hora(mejor.t) + ", a " + Math.round(mejor.alt) + "° hacia " + Astro.direccion(mejor.az, true) + "."
                         : "Highest at " + hora(mejor.t) + ", " + Math.round(mejor.alt) + "° up toward " + Astro.direccion(mejor.az, false) + ".";
            horaMapa = mejor.t;
        }
        const l = Astro.luna(horaMapa);
        const altLuna = Astro.horizonte(l.ar, l.dec, horaMapa, lat, lon).alt;
        const por = Math.round(l.luz * 100);
        if (altLuna < 0 || l.luz < 0.25) {
            luna = es ? "Sin Luna que estorbe: lejos de las luces de la ciudad se ve a simple vista."
                      : "No Moon in the way: away from city lights you can see it with the naked eye.";
        } else if (l.luz > 0.75) {
            luna = es ? "La Luna (" + por + " %) aclara el cielo: con binoculares se ve mejor."
                      : "The Moon (" + por + "%) brightens the sky: binoculars help.";
        } else {
            luna = es ? "Con la Luna al " + por + " %, búscala lejos de las luces de la ciudad."
                      : "With the Moon at " + por + "%, look for it away from city lights.";
        }
    }

    onHayLugarChanged: calcular()
    onLatChanged: calcular()
    onLonChanged: calcular()
    onAhoraChanged: calcular()
    Component.onCompleted: {
        lugar.connectSource("/usr/libexec/andromeda-cielo");
        calcular();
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
                    raiz.latZona = r.lat;
                    raiz.lonZona = r.lon;
                }
            } catch (e) {
            }
        }
    }

    Timer {
        interval: 600000
        repeat: true
        running: true
        onTriggered: raiz.ahora = new Date()
    }

    fullRepresentation: Item {
        Layout.preferredWidth: 384
        Layout.preferredHeight: 214
        Layout.minimumWidth: 340
        Layout.minimumHeight: 200

        Tarjeta {
            anchors.fill: parent
            anchors.margins: 12
            anchors.bottomMargin: 18

            RowLayout {
                anchors.fill: parent
                spacing: 14

                // El mapa: el disco del cielo y, encima, estrellas, líneas y la galaxia.
                Item {
                    Layout.preferredWidth: 130
                    Layout.preferredHeight: 130
                    Layout.alignment: Qt.AlignVCenter

                    Image {
                        anchors.fill: parent
                        source: Estilo.imagen("cielo")
                    }

                    Canvas {
                        id: mapa
                        anchors.fill: parent
                        antialiasing: true

                        readonly property var cuando: raiz.horaMapa
                        onCuandoChanged: requestPaint()

                        function punto(ar, dec) {
                            const p = Astro.horizonte(ar, dec, cuando, raiz.lat, raiz.lon);
                            const r = (90 - p.alt) / 90 * 61;
                            return { x: 65 + r * Math.sin(p.az * Math.PI / 180), y: 65 + r * Math.cos(p.az * Math.PI / 180), alt: p.alt };
                        }

                        // Una línea discontinua a mano (sirve en cualquier versión de Qt).
                        function discontinua(ctx, a, b, trazo, hueco) {
                            const largo = Math.hypot(b.x - a.x, b.y - a.y);
                            const ux = (b.x - a.x) / largo;
                            const uy = (b.y - a.y) / largo;
                            for (let d = 0; d < largo; d += trazo + hueco) {
                                const fin = Math.min(largo, d + trazo);
                                ctx.moveTo(a.x + ux * d, a.y + uy * d);
                                ctx.lineTo(a.x + ux * fin, a.y + uy * fin);
                            }
                        }

                        onPaint: {
                            const ctx = getContext("2d");
                            ctx.reset();
                            if (!cuando || !raiz.hayLugar) {
                                return;
                            }
                            ctx.save();
                            ctx.beginPath();
                            ctx.arc(65, 65, 62, 0, 2 * Math.PI);
                            ctx.clip();

                            const pos = {};
                            for (const nombre in Astro.ESTRELLAS) {
                                const e = Astro.ESTRELLAS[nombre];
                                pos[nombre] = punto(e.ar, e.dec);
                            }

                            // Figuras de las constelaciones.
                            ctx.strokeStyle = Qt.rgba(0.655, 0.545, 0.98, 0.62);
                            ctx.lineWidth = 1.2;
                            ctx.beginPath();
                            for (const par of Astro.LINEAS) {
                                const a = pos[par[0]];
                                const b = pos[par[1]];
                                if (a.alt > -2 && b.alt > -2) {
                                    ctx.moveTo(a.x, a.y);
                                    ctx.lineTo(b.x, b.y);
                                }
                            }
                            ctx.stroke();

                            // El salto hasta la galaxia, punteado.
                            const galaxia = punto(Astro.M31.ar, Astro.M31.dec);
                            const camino = Astro.SALTO.map(n => pos[n]).concat([galaxia]);
                            ctx.strokeStyle = Qt.rgba(0.133, 0.827, 0.933, 0.45);
                            ctx.lineWidth = 0.9;
                            ctx.beginPath();
                            for (let i = 0; i + 1 < camino.length; ++i) {
                                if (camino[i].alt > -2 && camino[i + 1].alt > -2) {
                                    discontinua(ctx, camino[i], camino[i + 1], 2, 2);
                                }
                            }
                            ctx.stroke();

                            // Estrellas: más grandes cuanto más brillan, con un halo.
                            for (const nombre in Astro.ESTRELLAS) {
                                const p = pos[nombre];
                                if (p.alt < 0) {
                                    continue;
                                }
                                const radio = Math.max(0.9, 2.7 - 0.45 * (Astro.ESTRELLAS[nombre].mag - 2));
                                const halo = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, radio * 3);
                                halo.addColorStop(0, Qt.rgba(0.96, 0.95, 1, 0.35));
                                halo.addColorStop(1, Qt.rgba(0.96, 0.95, 1, 0));
                                ctx.fillStyle = halo;
                                ctx.beginPath();
                                ctx.arc(p.x, p.y, radio * 3, 0, 2 * Math.PI);
                                ctx.fill();
                                ctx.fillStyle = "#F4F2FF";
                                ctx.beginPath();
                                ctx.arc(p.x, p.y, radio, 0, 2 * Math.PI);
                                ctx.fill();
                            }

                            // La Luna, si está arriba: el lado iluminado mira al Sol.
                            const l = Astro.luna(cuando);
                            const pl = punto(l.ar, l.dec);
                            if (pl.alt > 0 && l.luz > 0.04) {
                                const s = Astro.sol(cuando);
                                const ps = punto(s.ar, s.dec);
                                let dx = ps.x - pl.x;
                                let dy = ps.y - pl.y;
                                const largo = Math.hypot(dx, dy) || 1;
                                dx /= largo;
                                dy /= largo;
                                ctx.save();
                                ctx.beginPath();
                                ctx.arc(pl.x, pl.y, 5, 0, 2 * Math.PI);
                                ctx.clip();
                                ctx.fillStyle = "#FFF3D6";
                                ctx.fill();
                                ctx.fillStyle = "#14123A";
                                ctx.beginPath();
                                ctx.arc(pl.x - dx * 10 * l.luz, pl.y - dy * 10 * l.luz, 5.2, 0, 2 * Math.PI);
                                ctx.fill();
                                ctx.restore();
                            }

                            // La galaxia: un óvalo rosa con su orientación real en el cielo.
                            if (galaxia.alt > 0) {
                                const norte = punto(Astro.M31.ar, Astro.M31.dec + 1);
                                const este = punto(Astro.M31.ar + 1.3, Astro.M31.dec);
                                const nx = norte.x - galaxia.x, ny = norte.y - galaxia.y;
                                const ex = este.x - galaxia.x, ey = este.y - galaxia.y;
                                const pa = 35 * Math.PI / 180;
                                const angulo = Math.atan2(Math.cos(pa) * ny / Math.hypot(nx, ny) + Math.sin(pa) * ey / Math.hypot(ex, ey),
                                                          Math.cos(pa) * nx / Math.hypot(nx, ny) + Math.sin(pa) * ex / Math.hypot(ex, ey));
                                ctx.save();
                                ctx.translate(galaxia.x, galaxia.y);
                                ctx.rotate(angulo);
                                const brillo = ctx.createRadialGradient(0, 0, 0, 0, 0, 10);
                                brillo.addColorStop(0, "#FFF7E8");
                                brillo.addColorStop(0.25, Qt.rgba(0.976, 0.659, 0.831, 0.95));
                                brillo.addColorStop(1, Qt.rgba(0.545, 0.361, 0.965, 0));
                                ctx.fillStyle = brillo;
                                ctx.scale(1, 0.38);
                                ctx.beginPath();
                                ctx.arc(0, 0, 10, 0, 2 * Math.PI);
                                ctx.fill();
                                ctx.restore();
                                // Un círculo cian discontinuo la señala.
                                ctx.strokeStyle = Estilo.cian;
                                ctx.lineWidth = 1.3;
                                ctx.beginPath();
                                for (let i = 0; i < 16; ++i) {
                                    const a0 = i * 2 * Math.PI / 16;
                                    ctx.moveTo(galaxia.x + 14 * Math.cos(a0), galaxia.y + 14 * Math.sin(a0));
                                    ctx.arc(galaxia.x, galaxia.y, 14, a0, a0 + Math.PI / 16);
                                }
                                ctx.stroke();
                            }
                            ctx.restore();
                        }
                    }

                    // Puntos cardinales: el norte abajo, el este a la derecha.
                    Repeater {
                        model: [
                            { t: "N", x: 65, y: 120 },
                            { t: "S", x: 65, y: 10 },
                            { t: "E", x: 120, y: 65 },
                            { t: Estilo.espanol ? "O" : "W", x: 10, y: 65 }
                        ]

                        Text {
                            required property var modelData
                            x: modelData.x - width / 2
                            y: modelData.y - height / 2
                            text: modelData.t
                            color: Qt.rgba(0.91, 0.90, 1, 0.55)
                            font.family: Estilo.letra
                            font.pixelSize: 9
                        }
                    }

                    Accessible.role: Accessible.Graphic
                    Accessible.name: Estilo.t("Mapa del cielo con la galaxia de Andrómeda marcada", "Sky map with the Andromeda galaxy marked")
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignVCenter
                    spacing: 5

                    Text {
                        Layout.fillWidth: true
                        text: Estilo.t("Cielo de esta noche", "Tonight's sky")
                        color: Estilo.textoSuave
                        font.family: Estilo.letra
                        font.pixelSize: 12
                    }

                    Text {
                        Layout.fillWidth: true
                        text: raiz.titulo
                        color: Estilo.texto
                        font.family: Estilo.letra
                        font.pixelSize: width < 160 ? 14 : 16
                        font.weight: Font.Medium
                        lineHeight: 1.1
                        wrapMode: Text.Wrap
                    }

                    Text {
                        Layout.fillWidth: true
                        text: raiz.detalle
                        color: Qt.rgba(0.91, 0.90, 1, 0.8)
                        font.family: Estilo.letra
                        font.pixelSize: 12
                        wrapMode: Text.Wrap
                    }

                    // La lluvia de estrellas le gana el lugar a la Luna: es de pocas noches.
                    Text {
                        Layout.fillWidth: true
                        visible: text !== ""
                        text: raiz.lluvia !== "" ? raiz.lluvia : raiz.luna
                        color: raiz.lluvia !== "" ? Estilo.cian : Estilo.textoTenue
                        font.family: Estilo.letra
                        font.pixelSize: 11
                        wrapMode: Text.Wrap
                        maximumLineCount: 3
                        elide: Text.ElideRight
                    }
                }
            }
        }
    }
}
