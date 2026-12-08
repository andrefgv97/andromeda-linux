/*
    Próximas sesiones: tiempo apartado para grabar, mezclar o ensayar.

    Se anotan aquí mismo (qué, qué día y a qué hora) y se guardan en los ajustes del
    widget, sin cuentas ni internet. Llega un aviso unos minutos antes y otro al
    empezar; las sesiones pasadas se quitan solas dos horas después.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    property var sesiones: []
    property bool anotando: false
    property real ahora: Date.now()
    // La sesión nueva mientras se anota.
    property real nuevoDia: 0        // medianoche del día elegido
    property int nuevoMinuto: 18 * 60

    readonly property var proximas: sesiones.filter(s => s.inicio > ahora - 2 * 3600000)
                                            .sort((a, b) => a.inicio - b.inicio)

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "view-calendar-upcoming-events"
    toolTipMainText: Estilo.t("Próximas sesiones", "Upcoming sessions")
    toolTipSubText: proximas.length > 0 ? proximas[0].titulo + " · " + cuando(proximas[0].inicio) : ""

    function leer() {
        try {
            const lista = JSON.parse(Plasmoid.configuration.Sesiones || "[]");
            sesiones = Array.isArray(lista) ? lista.filter(s => typeof s.inicio === "number" && typeof s.titulo === "string") : [];
        } catch (e) {
            sesiones = [];
        }
    }

    function guardar(lista) {
        // Las pasadas (más de dos horas) se van.
        const vigentes = lista.filter(s => s.inicio > Date.now() - 2 * 3600000);
        Plasmoid.configuration.Sesiones = JSON.stringify(vigentes);
        sesiones = vigentes;
    }

    function medianoche(ms) {
        const d = new Date(ms);
        return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
    }

    function empezarAnotar() {
        // Por omisión: la próxima hora en punto (hoy, o mañana si ya es tarde).
        const d = new Date();
        let minuto = (d.getHours() + 1) * 60;
        let dia = medianoche(Date.now());
        if (minuto >= 23 * 60) {
            dia = medianoche(Date.now() + 86400000);
            minuto = 18 * 60;
        }
        nuevoDia = dia;
        nuevoMinuto = minuto;
        anotando = true;
    }

    function anotar(titulo) {
        const limpio = titulo.trim();
        if (limpio === "") {
            return false;
        }
        const d = new Date(nuevoDia);
        const inicio = new Date(d.getFullYear(), d.getMonth(), d.getDate(), Math.floor(nuevoMinuto / 60), nuevoMinuto % 60).getTime();
        guardar(sesiones.concat([{ inicio: inicio, titulo: limpio.slice(0, 80), avisada: false, empezada: false }]));
        anotando = false;
        return true;
    }

    function quitar(sesion) {
        guardar(sesiones.filter(s => !(s.inicio === sesion.inicio && s.titulo === sesion.titulo)));
    }

    function cambiarDia(pasos) {
        const hoy = medianoche(Date.now());
        // Se mueve de día en día sin cruzar el cambio de horario a ciegas.
        const d = new Date(nuevoDia);
        nuevoDia = Math.max(hoy, new Date(d.getFullYear(), d.getMonth(), d.getDate() + pasos).getTime());
    }

    function cambiarHora(minutos) {
        nuevoMinuto = ((nuevoMinuto + minutos) % 1440 + 1440) % 1440;
    }

    function cuando(ms) {
        return Qt.formatTime(new Date(ms), Estilo.espanol ? "HH:mm" : "h:mm AP");
    }

    function nombreDia(ms) {
        const hoy = medianoche(Date.now());
        const dia = medianoche(ms);
        if (dia === hoy) {
            return Estilo.t("hoy", "today");
        }
        if (dia === medianoche(hoy + 36 * 3600000)) {
            return Estilo.t("mañana", "tomorrow");
        }
        return new Date(ms).toLocaleDateString(Qt.locale(), "ddd d MMM");
    }

    function comillas(texto) {
        return "'" + String(texto).replace(/'/g, "'\\''") + "'";
    }

    function avisar(titulo, cuerpo) {
        avisos.connectSource("notify-send --app-name=Andromeda --icon=view-calendar-upcoming-events "
                             + comillas(titulo) + " " + comillas(cuerpo));
    }

    // Revisa cada medio minuto si toca avisar.
    function revisar() {
        ahora = Date.now();
        const antes = Plasmoid.configuration.Aviso * 60000;
        let cambio = false;
        const lista = sesiones.map(s => Object.assign({}, s));
        for (const s of lista) {
            if (!s.empezada && ahora >= s.inicio) {
                // Si el equipo estaba apagado y ya pasó, no se avisa tarde.
                if (ahora - s.inicio < 10 * 60000) {
                    avisar(s.titulo, Estilo.t("Empieza ahora.", "Starting now."));
                }
                s.empezada = true;
                s.avisada = true;
                cambio = true;
            } else if (!s.avisada && antes > 0 && ahora >= s.inicio - antes) {
                const faltan = Math.max(1, Math.round((s.inicio - ahora) / 60000));
                avisar(s.titulo, Estilo.t("Empieza a las " + cuando(s.inicio) + " (en " + faltan + " min).",
                                          "Starts at " + cuando(s.inicio) + " (in " + faltan + " min)."));
                s.avisada = true;
                cambio = true;
            }
        }
        if (cambio || lista.some(s => s.inicio <= ahora - 2 * 3600000)) {
            guardar(lista);
        }
    }

    Component.onCompleted: {
        leer();
        revisar();
    }

    Connections {
        target: Plasmoid.configuration
        function onSesionesChanged() {
            raiz.leer();
        }
    }

    Timer {
        interval: 30000
        repeat: true
        running: true
        onTriggered: raiz.revisar()
    }

    P5Support.DataSource {
        id: avisos
        engine: "executable"
        connectedSources: []
        onNewData: (fuente) => avisos.disconnectSource(fuente)
    }

    fullRepresentation: Item {
        Layout.preferredWidth: 360
        Layout.preferredHeight: 236
        Layout.minimumWidth: 330
        Layout.minimumHeight: 224

        Tarjeta {
            anchors.fill: parent
            anchors.margins: 12
            anchors.bottomMargin: 18
            relleno: 14

            ColumnLayout {
                anchors.fill: parent
                spacing: 7

                RowLayout {
                    Layout.fillWidth: true

                    Text {
                        Layout.fillWidth: true
                        text: raiz.anotando ? Estilo.t("Sesión nueva", "New session") : Estilo.t("Próximas sesiones", "Upcoming sessions")
                        color: Estilo.textoSuave
                        font.family: Estilo.letra
                        font.pixelSize: 12
                    }

                    Boton {
                        visible: !raiz.anotando
                        icono: "list-add"
                        descripcion: Estilo.t("Anotar una sesión", "Add a session")
                        redondo: true
                        implicitHeight: 24
                        color: "transparent"
                        onClicked: {
                            raiz.empezarAnotar();
                            que.forceActiveFocus();
                        }
                    }
                }

                // La lista.
                Repeater {
                    model: raiz.anotando ? [] : raiz.proximas.slice(0, 3)

                    Rectangle {
                        id: fila

                        required property var modelData
                        readonly property bool yaEmpezo: modelData.inicio <= raiz.ahora

                        Layout.fillWidth: true
                        Layout.preferredHeight: 40
                        radius: 10
                        color: zona.containsMouse || activeFocus ? Qt.rgba(0.91, 0.90, 1, 0.1) : Estilo.hueco
                        border.width: activeFocus ? 2 : 0
                        border.color: Estilo.cian
                        activeFocusOnTab: true

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 6
                            anchors.rightMargin: 8
                            spacing: 10

                            // El día: arriba el nombre corto, abajo el número.
                            Column {
                                Layout.preferredWidth: 40

                                Text {
                                    width: 40
                                    horizontalAlignment: Text.AlignHCenter
                                    text: {
                                        const n = raiz.nombreDia(fila.modelData.inicio);
                                        return n.indexOf(" ") > 0 ? n.split(" ")[0] : n;
                                    }
                                    color: "#C4B5FD"
                                    font.family: Estilo.letra
                                    font.pixelSize: 10
                                }

                                Text {
                                    width: 40
                                    horizontalAlignment: Text.AlignHCenter
                                    text: new Date(fila.modelData.inicio).getDate()
                                    color: Estilo.texto
                                    font.family: Estilo.letra
                                    font.pixelSize: 16
                                    font.weight: Font.Bold
                                }
                            }

                            Text {
                                Layout.fillWidth: true
                                text: fila.modelData.titulo + " · " + (fila.yaEmpezo ? Estilo.t("ahora", "now") : raiz.cuando(fila.modelData.inicio))
                                color: fila.yaEmpezo ? Estilo.cian : Estilo.texto
                                font.family: Estilo.letra
                                font.pixelSize: 13
                                elide: Text.ElideRight
                            }

                            Boton {
                                visible: zona.containsMouse || fila.activeFocus
                                icono: "edit-delete"
                                descripcion: Estilo.t("Quitar la sesión", "Remove the session")
                                redondo: true
                                implicitHeight: 24
                                color: "transparent"
                                onClicked: raiz.quitar(fila.modelData)
                            }
                        }

                        MouseArea {
                            id: zona
                            anchors.fill: parent
                            hoverEnabled: true
                            acceptedButtons: Qt.NoButton
                        }

                        Keys.onDeletePressed: raiz.quitar(modelData)
                        Accessible.role: Accessible.ListItem
                        Accessible.name: modelData.titulo + ", " + new Date(modelData.inicio).toLocaleString(Qt.locale(), Locale.LongFormat)
                        Accessible.description: Estilo.t("Supr para quitarla.", "Delete to remove it.")
                    }
                }

                Text {
                    Layout.fillWidth: true
                    visible: !raiz.anotando && raiz.proximas.length === 0
                    text: Estilo.t("Sin sesiones. Toca + para apartar tiempo de estudio: llega un aviso antes de empezar.",
                                   "No sessions. Touch + to set aside studio time: a reminder arrives before it starts.")
                    color: Estilo.textoTenue
                    font.family: Estilo.letra
                    font.pixelSize: 12
                    wrapMode: Text.Wrap
                }

                // Anotar una sesión: qué, qué día y a qué hora.
                ColumnLayout {
                    Layout.fillWidth: true
                    visible: raiz.anotando
                    spacing: 7

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 32
                        radius: 9
                        color: Estilo.hueco
                        border.width: que.activeFocus ? 2 : 1
                        border.color: que.activeFocus ? Estilo.cian : Estilo.filo

                        TextInput {
                            id: que
                            anchors.fill: parent
                            anchors.leftMargin: 10
                            anchors.rightMargin: 10
                            verticalAlignment: TextInput.AlignVCenter
                            color: Estilo.texto
                            selectionColor: Estilo.violeta
                            font.family: Estilo.letra
                            font.pixelSize: 13
                            maximumLength: 80
                            clip: true
                            onAccepted: if (raiz.anotar(text)) text = ""
                            Keys.onEscapePressed: raiz.anotando = false

                            Text {
                                anchors.fill: parent
                                verticalAlignment: Text.AlignVCenter
                                visible: que.text === ""
                                text: Estilo.t("¿Qué vas a hacer? (p. ej. Grabar coros)", "What will you do? (e.g. Record vocals)")
                                color: Estilo.textoTenue
                                font: que.font
                            }

                            Accessible.role: Accessible.EditableText
                            Accessible.name: Estilo.t("Qué vas a hacer", "What you will do")
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6

                        Boton { texto: "‹"; implicitWidth: 26; implicitHeight: 28; descripcion: Estilo.t("Día anterior", "Previous day"); onClicked: raiz.cambiarDia(-1) }

                        Text {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: raiz.nombreDia(raiz.nuevoDia)
                            color: Estilo.texto
                            font.family: Estilo.letra
                            font.pixelSize: 13

                            WheelHandler {
                                onWheel: (evento) => raiz.cambiarDia(evento.angleDelta.y > 0 ? 1 : -1)
                            }
                        }

                        Boton { texto: "›"; implicitWidth: 26; implicitHeight: 28; descripcion: Estilo.t("Día siguiente", "Next day"); onClicked: raiz.cambiarDia(1) }

                        Item { Layout.preferredWidth: 4 }

                        Boton { texto: "‹"; implicitWidth: 26; implicitHeight: 28; descripcion: Estilo.t("Más temprano", "Earlier"); onClicked: raiz.cambiarHora(-15) }

                        Text {
                            Layout.preferredWidth: 52
                            horizontalAlignment: Text.AlignHCenter
                            text: String(Math.floor(raiz.nuevoMinuto / 60)).padStart(2, "0") + ":" + String(raiz.nuevoMinuto % 60).padStart(2, "0")
                            color: Estilo.texto
                            font.family: Estilo.letra
                            font.pixelSize: 15
                            font.weight: Font.DemiBold
                            font.features: { "tnum": 1 }

                            WheelHandler {
                                onWheel: (evento) => raiz.cambiarHora(evento.angleDelta.y > 0 ? 15 : -15)
                            }
                        }

                        Boton { texto: "›"; implicitWidth: 26; implicitHeight: 28; descripcion: Estilo.t("Más tarde", "Later"); onClicked: raiz.cambiarHora(15) }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6

                        Boton {
                            Layout.fillWidth: true
                            texto: Estilo.t("Cancelar", "Cancel")
                            onClicked: raiz.anotando = false
                        }

                        Boton {
                            Layout.fillWidth: true
                            destacado: true
                            texto: Estilo.t("Anotar", "Add")
                            onClicked: if (raiz.anotar(que.text)) que.text = ""
                        }
                    }
                }

                Item { Layout.fillHeight: true }
            }
        }
    }
}
