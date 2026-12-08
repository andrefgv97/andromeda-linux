/*
    Afinador de Andromeda.

    Escucha el micrófono con /usr/libexec/andromeda-afinador (que cierra el micrófono
    solo si el widget deja de preguntar) y muestra la nota, las centésimas en una
    aguja y la cuerda más cercana. Afinación y La de referencia en sus ajustes; un
    clic en el nombre de la afinación pasa a la siguiente.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    readonly property string ayudante: "/usr/libexec/andromeda-afinador"
    // La lectura que deja el ayudante: solo con órdenes internas de la terminal, sin
    // abrir otros programas, porque se pide diez veces por segundo.
    readonly property string leer: "d=\"${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/andromeda\"; echo > \"$d/afinador.vivo\"; read -r l < \"$d/afinador.txt\" && echo \"$l\""

    readonly property var afinaciones: ({
        guitarra: { es: "Guitarra estándar", en: "Standard guitar", notas: [40, 45, 50, 55, 59, 64] },
        dropd: { es: "Guitarra en Drop D", en: "Drop D guitar", notas: [38, 45, 50, 55, 59, 64] },
        bajo: { es: "Bajo", en: "Bass", notas: [28, 33, 38, 43] },
        ukelele: { es: "Ukelele", en: "Ukulele", notas: [67, 60, 64, 69] },
        cromatico: { es: "Cromático", en: "Chromatic", notas: [] }
    })
    readonly property var orden: ["guitarra", "dropd", "bajo", "ukelele", "cromatico"]
    readonly property var afinacion: afinaciones[Plasmoid.configuration.Afinacion] || afinaciones.guitarra
    readonly property real la4: Plasmoid.configuration.La4

    property bool escuchando: false
    property real frecuencia: 0
    property real ultimaNota: -1
    property real nota: -1          // número MIDI con decimales
    property bool hayNota: false
    property real ultimaVez: 0
    property string problema: ""

    readonly property int notaRedonda: Math.round(nota)
    readonly property real centesimas: hayNota ? (nota - notaRedonda) * 100 : 0
    readonly property bool afinado: hayNota && Math.abs(centesimas) < 5
    readonly property int cuerda: {
        const notas = afinacion.notas;
        if (!hayNota || notas.length === 0) {
            return -1;
        }
        let mejor = 0;
        for (let i = 1; i < notas.length; ++i) {
            if (Math.abs(notas[i] - nota) < Math.abs(notas[mejor] - nota)) {
                mejor = i;
            }
        }
        return mejor;
    }

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "audio-input-microphone"
    toolTipMainText: Estilo.t("Afinador", "Tuner")
    toolTipSubText: Estilo.t(afinacion.es, afinacion.en) + " · La " + la4 + " Hz"

    function nombre(midi) {
        const es = ["Do", "Do♯", "Re", "Re♯", "Mi", "Fa", "Fa♯", "Sol", "Sol♯", "La", "La♯", "Si"];
        const en = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];
        const i = ((midi % 12) + 12) % 12;
        return Estilo.espanol ? es[i] : en[i];
    }

    function octava(midi) {
        return Math.floor(midi / 12) - 1;
    }

    function alternar() {
        problema = "";
        if (escuchando) {
            escuchando = false;
            hayNota = false;
            ordenes.connectSource(ayudante + " parar");
        } else {
            escuchando = true;
            ultimaVez = Date.now();
            ordenes.connectSource(ayudante + " escuchar");
        }
    }

    function siguienteAfinacion() {
        const i = orden.indexOf(Plasmoid.configuration.Afinacion);
        Plasmoid.configuration.Afinacion = orden[(i + 1) % orden.length];
    }

    function lectura(linea) {
        if (linea.startsWith("error")) {
            problema = Estilo.t("No se pudo abrir el micrófono.", "Could not open the microphone.");
            escuchando = false;
            hayNota = false;
            return;
        }
        const partes = linea.split(" ");
        const f = parseFloat(partes[0]);
        if (f > 0) {
            frecuencia = f;
            nota = 12 * Math.log2(f / la4) + 69;
            hayNota = true;
            ultimaVez = Date.now();
        } else if (Date.now() - ultimaVez > 1500) {
            hayNota = false;
        }
        // Dos minutos sin oír nada: se cierra el micrófono.
        if (Date.now() - ultimaVez > 120000) {
            alternar();
        }
    }

    // Si el widget se va (o Plasma se cierra), el ayudante deja de oír a los 4 s.
    Component.onDestruction: if (escuchando) ordenes.connectSource(ayudante + " parar")

    P5Support.DataSource {
        id: ordenes
        engine: "executable"
        connectedSources: []
        onNewData: (fuente, datos) => {
            ordenes.disconnectSource(fuente);
            const salida = String(datos["stdout"] || "").trim();
            if (fuente === raiz.leer) {
                if (raiz.escuchando && salida !== "") {
                    raiz.lectura(salida);
                }
                return;
            }
            try {
                const respuesta = JSON.parse(salida || "{}");
                if (respuesta.error) {
                    raiz.problema = respuesta.error;
                    raiz.escuchando = false;
                }
            } catch (e) {
            }
        }
    }

    Timer {
        interval: 100
        repeat: true
        running: raiz.escuchando
        onTriggered: ordenes.connectSource(raiz.leer)
    }

    fullRepresentation: Item {
        Layout.preferredWidth: 384
        Layout.preferredHeight: 258
        Layout.minimumWidth: 330
        Layout.minimumHeight: 246

        Tarjeta {
            anchors.fill: parent
            anchors.margins: 12
            anchors.bottomMargin: 18

            ColumnLayout {
                anchors.fill: parent
                spacing: 4

                RowLayout {
                    Layout.fillWidth: true

                    Text {
                        Layout.fillWidth: true
                        text: Estilo.t("Afinador", "Tuner")
                        color: Estilo.textoSuave
                        font.family: Estilo.letra
                        font.pixelSize: 12
                    }

                    Text {
                        text: Estilo.t(raiz.afinacion.es, raiz.afinacion.en)
                        color: zonaAfinacion.containsMouse ? Estilo.texto : Estilo.textoSuave
                        font.family: Estilo.letra
                        font.pixelSize: 12
                        font.underline: zonaAfinacion.containsMouse

                        MouseArea {
                            id: zonaAfinacion
                            anchors.fill: parent
                            anchors.margins: -6
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: raiz.siguienteAfinacion()
                        }

                        Accessible.role: Accessible.Button
                        Accessible.name: Estilo.t("Cambiar la afinación", "Change the tuning")
                        Accessible.onPressAction: raiz.siguienteAfinacion()
                    }
                }

                // La aguja: ±50 centésimas en medio círculo; la franja cian es «afinado».
                Item {
                    Layout.preferredWidth: 220
                    Layout.preferredHeight: 100
                    Layout.alignment: Qt.AlignHCenter
                    opacity: raiz.escuchando ? 1 : 0.55

                    readonly property real cx: 110
                    readonly property real cy: 104

                    Item {
                        width: 220
                        height: 110
                        y: -14

                        Shape {
                            anchors.fill: parent
                            preferredRendererType: Shape.CurveRenderer

                            ShapePath {
                                strokeColor: Qt.rgba(0.91, 0.90, 1, 0.14)
                                strokeWidth: 10
                                fillColor: "transparent"
                                capStyle: ShapePath.RoundCap
                                PathAngleArc { centerX: 110; centerY: 104; radiusX: 90; radiusY: 90; startAngle: 180; sweepAngle: 180 }
                            }

                            ShapePath {
                                strokeColor: Estilo.cian
                                strokeWidth: 10
                                fillColor: "transparent"
                                capStyle: ShapePath.FlatCap
                                PathAngleArc { centerX: 110; centerY: 104; radiusX: 90; radiusY: 90; startAngle: 261; sweepAngle: 18 }
                            }

                            // Marcas cada 25 centésimas.
                            ShapePath {
                                strokeColor: Qt.rgba(0.91, 0.90, 1, 0.45)
                                strokeWidth: 2
                                fillColor: "transparent"
                                PathMove { x: 110; y: 2 }
                                PathLine { x: 110; y: 14 }
                                PathMove { x: 110 - 102 * Math.SQRT1_2; y: 104 - 102 * Math.SQRT1_2 }
                                PathLine { x: 110 - 90 * Math.SQRT1_2; y: 104 - 90 * Math.SQRT1_2 }
                                PathMove { x: 110 + 102 * Math.SQRT1_2; y: 104 - 102 * Math.SQRT1_2 }
                                PathLine { x: 110 + 90 * Math.SQRT1_2; y: 104 - 90 * Math.SQRT1_2 }
                            }
                        }

                        // Brillo de la franja cuando la nota está afinada.
                        Rectangle {
                            x: 110 - 22
                            y: 104 - 90 - 9
                            width: 44
                            height: 18
                            radius: 9
                            color: Estilo.cian
                            opacity: raiz.afinado ? 0.35 : 0
                            Behavior on opacity { NumberAnimation { duration: 200 } }
                        }

                        Item {
                            id: aguja
                            x: 110 - width / 2
                            y: 104 - height
                            width: 6
                            height: 84
                            transformOrigin: Item.Bottom
                            rotation: raiz.hayNota ? Math.max(-90, Math.min(90, raiz.centesimas / 50 * 90)) : 0
                            Behavior on rotation { SpringAnimation { spring: 4; damping: 0.35; epsilon: 0.2 } }

                            Rectangle {
                                anchors.horizontalCenter: parent.horizontalCenter
                                width: 3
                                height: parent.height
                                radius: 1.5
                                antialiasing: true
                                color: raiz.afinado ? Estilo.cian : "#F4F2FF"
                                Behavior on color { ColorAnimation { duration: 150 } }
                            }
                        }

                        Rectangle {
                            x: 110 - 7
                            y: 104 - 7
                            width: 14
                            height: 14
                            radius: 7
                            gradient: Gradient {
                                GradientStop { position: 0; color: "#B49BFF" }
                                GradientStop { position: 1; color: "#6D3FE0" }
                            }
                            border.color: Qt.rgba(1, 1, 1, 0.35)
                        }
                    }
                }

                RowLayout {
                    Layout.alignment: Qt.AlignHCenter
                    spacing: 2

                    Text {
                        id: letraNota
                        Layout.alignment: Qt.AlignBaseline
                        visible: raiz.hayNota
                        text: raiz.hayNota ? raiz.nombre(raiz.notaRedonda) : ""
                        color: Estilo.texto
                        font.family: Estilo.letraTitulos
                        font.pixelSize: 30
                        font.weight: Font.Bold
                    }

                    // La octava, como subíndice.
                    Text {
                        Layout.alignment: Qt.AlignBaseline
                        Layout.rightMargin: 10
                        visible: raiz.hayNota
                        text: raiz.octava(raiz.notaRedonda)
                        color: Estilo.textoSuave
                        font.family: Estilo.letraTitulos
                        font.pixelSize: 15
                        transform: Translate { y: 5 }
                    }

                    Text {
                        Layout.alignment: raiz.hayNota ? Qt.AlignBaseline : Qt.AlignVCenter
                        Layout.preferredHeight: raiz.hayNota ? -1 : 38
                        verticalAlignment: Text.AlignVCenter
                        text: {
                            if (raiz.problema !== "") {
                                return raiz.problema;
                            }
                            if (!raiz.escuchando) {
                                return Estilo.t("Toca el micrófono para afinar", "Touch the microphone to tune");
                            }
                            if (!raiz.hayNota) {
                                return Estilo.t("Toca una cuerda…", "Play a string…");
                            }
                            const c = Math.round(raiz.centesimas);
                            return (c > 0 ? "+" : c < 0 ? "−" : "±") + Math.abs(c) + " ¢ · " + raiz.frecuencia.toFixed(1) + " Hz";
                        }
                        color: raiz.problema !== "" ? Estilo.rosa
                             : !raiz.hayNota ? Estilo.textoSuave
                             : raiz.afinado ? Estilo.cian
                             : Math.abs(raiz.centesimas) < 15 ? Estilo.texto : Estilo.rosa
                        font.family: Estilo.letra
                        font.pixelSize: 14
                        font.features: { "tnum": 1 }
                    }
                }

                Item { Layout.fillHeight: true }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6

                    Repeater {
                        model: raiz.afinacion.notas

                        Rectangle {
                            required property int modelData
                            required property int index
                            readonly property bool cerca: raiz.cuerda === index

                            Layout.preferredWidth: Math.max(34, rotulo.implicitWidth + 12)
                            Layout.preferredHeight: 26
                            radius: 8
                            color: cerca ? Qt.rgba(0.133, 0.827, 0.933, 0.22) : Qt.rgba(0.91, 0.90, 1, 0.06)
                            border.color: cerca ? Qt.rgba(0.133, 0.827, 0.933, 0.7) : Qt.rgba(0.91, 0.90, 1, 0.12)
                            Behavior on color { ColorAnimation { duration: 120 } }

                            Text {
                                id: rotulo
                                anchors.centerIn: parent
                                text: raiz.nombre(modelData)
                                color: Estilo.texto
                                font.family: Estilo.letra
                                font.pixelSize: 12
                            }

                            Accessible.role: Accessible.StaticText
                            Accessible.name: raiz.nombre(modelData) + " " + raiz.octava(modelData)
                        }
                    }

                    Item { Layout.fillWidth: true }

                    Boton {
                        icono: "audio-input-microphone"
                        descripcion: raiz.escuchando ? Estilo.t("Dejar de escuchar", "Stop listening")
                                                     : Estilo.t("Escuchar y afinar", "Listen and tune")
                        redondo: true
                        destacado: raiz.escuchando
                        onClicked: raiz.alternar()
                    }
                }
            }
        }
    }
}
