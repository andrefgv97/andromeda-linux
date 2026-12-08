/*
    Letra: la letra de la canción que suena, en una tarjeta inclinada.

    La busca /usr/libexec/andromeda-letra, solo en el equipo: junto al archivo de la
    canción o en Música/Letras, en .lrc (con la hora de cada verso: el verso que se
    canta se ilumina y la letra avanza sola) o .txt (avanza con la canción y se puede
    mover con la rueda).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.private.mpris as Mpris
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    readonly property var jugador: mpris2Model ? mpris2Model.currentPlayer : null
    readonly property int estado: jugador ? jugador.playbackStatus : 0
    readonly property bool hay: estado > Mpris.PlaybackStatus.Stopped && titulo !== ""
    readonly property bool sonando: estado === Mpris.PlaybackStatus.Playing
    readonly property string titulo: jugador ? jugador.track : ""
    readonly property string artista: jugador ? jugador.artist : ""
    readonly property real largo: jugador ? jugador.length / 1000000 : 0
    readonly property real posicionJugador: jugador ? jugador.position / 1000000 : 0

    property var lineas: []
    property bool encontrada: false
    property bool sincronizada: false
    property bool buscando: false
    property string carpeta: ""
    // «Música/Letras»: las dos últimas partes de la ruta.
    readonly property string nombreCarpeta: carpeta !== "" ? carpeta.split("/").slice(-2).join("/") : Estilo.t("Música/Letras", "Music/Lyrics")
    // La posición avanza aquí entre una consulta y otra al reproductor.
    property real posicionBase: 0
    property real marca: Date.now()
    property real posicion: 0
    property real tocadoA: 0      // cuándo movió la letra a mano

    readonly property int actual: {
        if (!sincronizada) {
            return -1;
        }
        let i = -1;
        for (let j = 0; j < lineas.length; ++j) {
            if (lineas[j].t <= posicion + 0.15) {
                i = j;
            } else {
                break;
            }
        }
        return i;
    }

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "view-media-lyrics"
    toolTipMainText: Estilo.t("Letra", "Lyrics")
    toolTipSubText: hay ? titulo : ""

    function comillas(texto) {
        return "'" + String(texto).replace(/'/g, "'\\''") + "'";
    }

    function buscar() {
        lineas = [];
        encontrada = false;
        sincronizada = false;
        if (!hay) {
            return;
        }
        buscando = true;
        ordenes.connectSource("/usr/libexec/andromeda-letra " + comillas(titulo) + " " + comillas(artista));
    }

    function abrirCarpeta() {
        if (carpeta !== "") {
            ordenes.connectSource("mkdir -p " + comillas(carpeta) + " && xdg-open " + comillas(carpeta));
        }
    }

    onTituloChanged: espera.restart()
    onArtistaChanged: espera.restart()
    onHayChanged: espera.restart()
    onPosicionJugadorChanged: {
        posicionBase = posicionJugador;
        marca = Date.now();
        posicion = posicionBase;
    }
    onSonandoChanged: {
        posicionBase = posicion;
        marca = Date.now();
    }

    Mpris.Mpris2Model {
        id: mpris2Model
    }

    Timer {
        id: espera
        interval: 400
        onTriggered: raiz.buscar()
    }

    // El reproductor se consulta cada segundo; entre consultas, el reloj propio.
    Timer {
        interval: 1000
        repeat: true
        running: raiz.sonando && raiz.encontrada
        onTriggered: raiz.jugador.updatePosition()
    }

    Timer {
        interval: 100
        repeat: true
        running: raiz.sonando && raiz.encontrada
        onTriggered: raiz.posicion = raiz.posicionBase + (Date.now() - raiz.marca) / 1000
    }

    P5Support.DataSource {
        id: ordenes
        engine: "executable"
        connectedSources: []
        onNewData: (fuente, datos) => {
            ordenes.disconnectSource(fuente);
            if (!fuente.startsWith("/usr/libexec/andromeda-letra")) {
                return;
            }
            raiz.buscando = false;
            try {
                const r = JSON.parse(String(datos["stdout"] || "").trim());
                raiz.carpeta = r.carpeta || "";
                raiz.encontrada = !!r.encontrada;
                raiz.sincronizada = !!r.sincronizada;
                raiz.lineas = r.lineas || [];
            } catch (e) {
                raiz.encontrada = false;
            }
        }
    }

    Component.onCompleted: buscar()

    fullRepresentation: Item {
        Layout.preferredWidth: 330
        Layout.preferredHeight: 238
        Layout.minimumWidth: 280
        Layout.minimumHeight: 200

        Item {
            anchors.fill: parent
            anchors.margins: 12
            anchors.bottomMargin: 18
            // Una hoja apoyada un poco chueca sobre el escritorio.
            rotation: -1.5
            antialiasing: true

            Tarjeta {
                anchors.fill: parent
                relleno: 18
                tinte: Qt.rgba(0.957, 0.447, 0.714, 0.16)

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 8

                    Text {
                        Layout.fillWidth: true
                        text: raiz.hay ? Estilo.t("Letra", "Lyrics") + " · " + raiz.titulo : Estilo.t("Letra", "Lyrics")
                        color: Estilo.textoSuave
                        font.family: Estilo.letra
                        font.pixelSize: 12
                        elide: Text.ElideRight
                    }

                    Flickable {
                        id: hoja
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        visible: raiz.encontrada
                        clip: true
                        contentWidth: width
                        contentHeight: versos.height + height
                        boundsBehavior: Flickable.StopAtBounds
                        interactive: true
                        onMovementStarted: raiz.tocadoA = Date.now()

                        readonly property real destino: {
                            if (raiz.sincronizada) {
                                const i = Math.max(0, raiz.actual);
                                const verso = versos.children[i];
                                return verso ? Math.max(0, verso.y + verso.height / 2 - height * 0.4) : 0;
                            }
                            // Texto simple: avanza parejo con la canción.
                            const recorrido = Math.max(0, versos.height - height * 0.6);
                            return raiz.largo > 0 ? recorrido * Math.min(1, raiz.posicion / raiz.largo) : 0;
                        }
                        onDestinoChanged: {
                            if (Date.now() - raiz.tocadoA > 8000 && !moving) {
                                desliza.to = destino;
                                desliza.restart();
                            }
                        }

                        NumberAnimation {
                            id: desliza
                            target: hoja
                            property: "contentY"
                            duration: 450
                            easing.type: Easing.OutCubic
                        }

                        WheelHandler {
                            onWheel: raiz.tocadoA = Date.now()
                        }

                        Column {
                            id: versos
                            width: hoja.width
                            spacing: 2
                            topPadding: hoja.height * 0.4 - 12

                            Repeater {
                                model: raiz.lineas

                                Text {
                                    required property var modelData
                                    required property int index
                                    readonly property bool cantando: raiz.sincronizada && index === raiz.actual

                                    width: versos.width
                                    text: modelData.x === "" ? " " : modelData.x
                                    color: !raiz.sincronizada ? Estilo.texto
                                         : cantando ? "#FFFFFF"
                                         : index < raiz.actual ? Estilo.textoTenue : Qt.rgba(0.91, 0.90, 1, 0.62)
                                    font.family: Estilo.letra
                                    font.pixelSize: 15
                                    font.italic: true
                                    font.weight: cantando ? Font.Normal : Font.Light
                                    lineHeight: 1.3
                                    wrapMode: Text.Wrap
                                    Behavior on color { ColorAnimation { duration: 250 } }
                                }
                            }
                        }
                    }

                    // Sin letra, o sin canción.
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        visible: !raiz.encontrada
                        spacing: 8

                        Text {
                            Layout.fillWidth: true
                            text: !raiz.hay ? Estilo.t("Pon una canción y aquí aparece su letra.", "Play a song and its lyrics show up here.")
                                : raiz.buscando ? Estilo.t("Buscando la letra…", "Looking for the lyrics…")
                                : Estilo.t("No hay letra para «" + raiz.titulo + "».", "No lyrics for “" + raiz.titulo + "”.")
                            color: Estilo.texto
                            font.family: Estilo.letra
                            font.pixelSize: 15
                            font.italic: true
                            font.weight: Font.Light
                            wrapMode: Text.Wrap
                        }

                        Text {
                            Layout.fillWidth: true
                            visible: raiz.hay && !raiz.buscando
                            text: Estilo.t("Guárdala como «" + raiz.titulo + ".lrc» (con la hora de cada verso) o «.txt» en " + raiz.nombreCarpeta + ".",
                                           "Save it as “" + raiz.titulo + ".lrc” (with a time on each line) or “.txt” in " + raiz.nombreCarpeta + ".")
                            color: Estilo.textoTenue
                            font.family: Estilo.letra
                            font.pixelSize: 12
                            wrapMode: Text.Wrap
                        }

                        Item { Layout.fillHeight: true }

                        Boton {
                            visible: raiz.hay && !raiz.buscando
                            icono: "folder-text"
                            texto: Estilo.t("Abrir Letras", "Open Lyrics")
                            onClicked: raiz.abrirCarpeta()
                        }
                    }
                }
            }
        }
    }
}
