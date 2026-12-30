/*
    Metrónomo de Andromeda.

    El clic es un compás entero de audio (/usr/libexec/andromeda-metronomo) que se
    repite en bucle: los golpes caen a la muestra exacta y el tempo no se desfasa
    aunque el escritorio esté ocupado. El péndulo y los puntos siguen al reloj.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.workspace.dbus as DBus
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    readonly property int bpm: Plasmoid.configuration.Bpm
    readonly property int tiempos: Plasmoid.configuration.Tiempos
    readonly property int intervalo: Math.round(60000 / bpm)
    property bool encendido: false
    property int golpe: -1
    property var toques: []
    // Lo que se dibuja dentro de la tarjeta lee estos valores (sus ids no se ven desde aquí).
    property real anguloPendulo: 0

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "chronometer"
    toolTipMainText: Estilo.t("Metrónomo", "Metronome")
    toolTipSubText: bpm + " BPM · " + tiempos + "/4"

    function cambiarTempo(nuevo) {
        Plasmoid.configuration.Bpm = Math.max(30, Math.min(300, Math.round(nuevo)));
    }

    function cambiarCompas() {
        Plasmoid.configuration.Tiempos = tiempos >= 7 ? 2 : tiempos + 1;
    }

    function arrancar() {
        encendido = true;
        golpe = -1;
        compas.connectSource("/usr/libexec/andromeda-metronomo " + bpm + " " + tiempos);
    }

    function parar() {
        encendido = false;
        reloj.stop();
        callar();
        golpe = -1;
        vaiven.stop();
        anguloPendulo = 0;
    }

    // Con el compás listo, el sonido y el reloj salen juntos.
    function sonar() {
        if (!encendido || !clic.item.listo) {
            return;
        }
        clic.item.play();
        reloj.restart();
    }

    function callar() {
        if (clic.item) {
            clic.item.stop();
        }
    }

    // Tempo con toques: el promedio de los últimos cuatro intervalos.
    function tocar() {
        const ahora = Date.now();
        let lista = toques.filter(t => ahora - t < 2500);
        lista.push(ahora);
        if (lista.length > 5) {
            lista = lista.slice(lista.length - 5);
        }
        toques = lista;
        if (lista.length >= 2) {
            const promedio = (lista[lista.length - 1] - lista[0]) / (lista.length - 1);
            cambiarTempo(60000 / promedio);
        }
    }

    // Si cambian el tempo, el compás o la tonalidad mientras suena, se arma el compás nuevo.
    onBpmChanged: if (encendido) espera.restart()
    onTiemposChanged: if (encendido) espera.restart()

    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: "org.andromedalinux.Afinado"
        path: "/org/andromedalinux/Afinado"
        iface: "org.andromedalinux.Afinado"
        function dbusPuesta(tonalidad) {
            if (raiz.encendido) {
                espera.restart();
            }
        }
    }

    Timer {
        id: espera
        interval: 350
        onTriggered: {
            reloj.stop();
            raiz.callar();
            raiz.arrancar();
        }
    }

    P5Support.DataSource {
        id: compas
        engine: "executable"
        connectedSources: []
        onNewData: (fuente, datos) => {
            const ruta = String(datos["stdout"] || "").trim();
            compas.disconnectSource(fuente);
            if (!raiz.encendido || ruta === "") {
                return;
            }
            clic.active = true;
            if (clic.item.source.toString() === "file://" + ruta && clic.item.listo) {
                raiz.sonar();
            } else {
                clic.item.source = "file://" + ruta;
            }
        }
    }

    Loader {
        id: clic
        active: false
        source: "Clic.qml"
    }
    Binding {
        target: clic.item
        property: "volume"
        value: Plasmoid.configuration.Volumen
        when: clic.item !== null
    }
    Connections {
        target: clic.item
        function onListoChanged() {
            if (clic.item.listo) {
                raiz.sonar();
            }
        }
    }

    Timer {
        id: reloj
        interval: raiz.intervalo
        repeat: true
        triggeredOnStart: true
        onTriggered: {
            raiz.golpe = (raiz.golpe + 1) % raiz.tiempos;
            // El péndulo llega a un extremo en cada golpe.
            vaiven.to = raiz.golpe % 2 === 0 ? 22 : -22;
            vaiven.duration = raiz.intervalo;
            vaiven.restart();
        }
    }

    NumberAnimation {
        id: vaiven
        target: raiz
        property: "anguloPendulo"
        easing.type: Easing.InOutSine
    }

    fullRepresentation: Item {
        Layout.preferredWidth: 384
        Layout.preferredHeight: 262
        Layout.minimumWidth: 330
        Layout.minimumHeight: 240

        Tarjeta {
            anchors.fill: parent
            anchors.margins: 12
            anchors.bottomMargin: 18

            RowLayout {
                anchors.fill: parent
                spacing: 16

                // El metrónomo: caja de laca y su péndulo.
                Item {
                    Layout.preferredWidth: 100
                    Layout.preferredHeight: 150
                    Layout.alignment: Qt.AlignVCenter

                    Image {
                        anchors.fill: parent
                        source: Estilo.imagen("metronomo")
                    }

                    Item {
                        id: pendulo
                        x: 50 - width / 2
                        y: 22
                        width: 16
                        height: 74
                        transformOrigin: Item.Bottom
                        rotation: raiz.anguloPendulo

                        Rectangle {
                            anchors.horizontalCenter: parent.horizontalCenter
                            width: 3
                            height: parent.height
                            radius: 1.5
                            color: Estilo.pendulo
                            antialiasing: true
                        }

                        // La pesa sube con el tempo, como en un metrónomo de verdad.
                        Rectangle {
                            width: 16
                            height: 12
                            radius: 3
                            x: 0
                            y: 6 + 44 * (raiz.bpm - 30) / 270
                            gradient: Gradient {
                                GradientStop { position: 0; color: Qt.lighter(Estilo.pesa, Estilo.vestido ? 1.18 : 1) }
                                GradientStop { position: 1; color: Qt.darker(Estilo.pesa, Estilo.vestido ? 1.45 : 1) }
                            }
                            border.color: Estilo.vestido ? Qt.darker(Estilo.pesa, 2.6) : Qt.rgba(1, 1, 1, 0.5)
                        }
                    }

                    Rectangle {
                        x: 50 - 5
                        y: 96 - 5
                        width: 10
                        height: 10
                        radius: 5
                        color: Estilo.vestido ? Estilo.eje[1] : Estilo.pendulo
                        border.width: Estilo.vestido ? 1 : 0
                        border.color: Estilo.eje[0]
                    }

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: raiz.encendido ? raiz.parar() : raiz.arrancar()
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    spacing: 8

                    Etiqueta {
                        text: Estilo.t("Metrónomo", "Metronome")
                    }

                    RowLayout {
                        spacing: 8

                        Numero {
                            text: raiz.bpm
                            puntos: 42
                            Layout.minimumWidth: 96

                            WheelHandler {
                                onWheel: (evento) => raiz.cambiarTempo(raiz.bpm + (evento.angleDelta.y > 0 ? 1 : -1))
                            }
                        }

                        Text {
                            text: "BPM · "
                            color: Estilo.textoSuave
                            font.family: Estilo.letra
                            font.pixelSize: 14
                            Layout.alignment: Qt.AlignBaseline
                        }

                        Text {
                            text: raiz.tiempos + "/4"
                            color: Estilo.texto
                            font.family: Estilo.letra
                            font.pixelSize: 14
                            font.underline: compasArea.containsMouse
                            Layout.alignment: Qt.AlignBaseline

                            MouseArea {
                                id: compasArea
                                anchors.fill: parent
                                anchors.margins: -6
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: raiz.cambiarCompas()
                            }

                            Accessible.role: Accessible.Button
                            Accessible.name: Estilo.t("Cambiar el compás", "Change the time signature")
                            Accessible.onPressAction: raiz.cambiarCompas()
                        }
                    }

                    // Un punto por tiempo; el primero es el acento.
                    Row {
                        spacing: 8

                        Repeater {
                            model: raiz.tiempos

                            Rectangle {
                                required property int index
                                readonly property bool activo: raiz.golpe === index
                                width: 12
                                height: 12
                                radius: 6
                                color: index === 0 ? Estilo.rosa : Estilo.cian
                                opacity: activo ? 1 : 0.28
                                scale: activo ? 1.2 : 0.85

                                Behavior on opacity { NumberAnimation { duration: 90 } }
                                Behavior on scale { NumberAnimation { duration: 90 } }
                            }
                        }
                    }

                    Item { Layout.fillHeight: true }

                    RowLayout {
                        spacing: 6
                        Layout.fillWidth: true

                        Boton {
                            texto: "−"
                            descripcion: Estilo.t("Más lento", "Slower")
                            onClicked: raiz.cambiarTempo(raiz.bpm - 1)
                            onPressAndHold: raiz.cambiarTempo(raiz.bpm - 10)
                        }

                        Boton {
                            Layout.fillWidth: true
                            destacado: true
                            icono: raiz.encendido ? "media-playback-stop" : "media-playback-start"
                            texto: raiz.encendido ? Estilo.t("Detener", "Stop") : Estilo.t("Iniciar", "Start")
                            onClicked: raiz.encendido ? raiz.parar() : raiz.arrancar()
                        }

                        Boton {
                            texto: "+"
                            descripcion: Estilo.t("Más rápido", "Faster")
                            onClicked: raiz.cambiarTempo(raiz.bpm + 1)
                            onPressAndHold: raiz.cambiarTempo(raiz.bpm + 10)
                        }
                    }

                    Boton {
                        Layout.fillWidth: true
                        texto: Estilo.t("Marcar tempo", "Tap tempo")
                        onClicked: raiz.tocar()
                    }
                }
            }
        }
    }
}
