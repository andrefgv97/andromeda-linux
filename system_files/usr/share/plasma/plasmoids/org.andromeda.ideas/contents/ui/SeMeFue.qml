/*
    «Se me fue», dentro de la Grabadora de ideas: una cinta que se va llenando con los
    últimos minutos de la entrada de audio. Encendida, «Guardar» los manda a Música/Ideas
    aunque no estuvieras grabando. Lo recordado vive solo en la memoria
    (/usr/bin/andromeda-semefue).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasma5support as P5Support
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

Rectangle {
    id: cinta

    property bool encendido: false
    property bool ocupado: false
    property bool entra: false
    property real segundos: 0
    property real capacidad: 300
    property real nivel: -120
    property string mensaje: ""

    signal guardada(string ruta)

    // Lo escribe el que escucha, dos veces por segundo; si no existe, está apagado.
    readonly property string leer: "cat \"${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/andromeda/semefue.json\" 2>/dev/null"
    readonly property string programa: "/usr/bin/andromeda-semefue"

    implicitHeight: 34
    radius: 10
    color: Estilo.hueco
    border.width: 1
    border.color: encendido ? Estilo.conAlfa(Estilo.cian, 0.35) : Estilo.filo

    function decir(texto) {
        mensaje = texto;
        borrar.restart();
    }

    function pedir(orden) {
        if (!ocupado) {
            ocupado = true;
            ordenes.connectSource(programa + " " + orden + " --json");
        }
    }

    function recibirEstado(texto) {
        let datos = null;
        try {
            datos = JSON.parse(texto);
        } catch (e) {
            // Sin archivo: apagado.
        }
        encendido = !!datos && datos.activo === true;
        if (encendido) {
            segundos = datos.segundos;
            capacidad = datos.capacidad;
            entra = datos.entra;
            nivel = datos.nivel;
        } else {
            segundos = 0;
            nivel = -120;
        }
    }

    function recibirRespuesta(texto) {
        let datos = {};
        try {
            datos = JSON.parse(texto);
        } catch (e) {
            datos = { error: "otro" };
        }
        if (datos.ruta !== undefined) {
            decir(Estilo.t("Guardada: ", "Saved: ") + datos.nombre);
            guardada(datos.ruta);
        } else if (datos.error === "silencio") {
            decir(Estilo.t("Solo hubo silencio", "Only silence"));
        } else if (datos.error === "vacio") {
            decir(Estilo.t("Todavía no hay nada", "Nothing yet"));
        } else if (datos.error !== undefined) {
            decir(Estilo.t("No se pudo", "It did not work"));
        }
    }

    Component.onCompleted: lecturas.connectSource(leer)

    P5Support.DataSource {
        id: lecturas
        engine: "executable"
        connectedSources: []
        onNewData: (fuente, datos) => {
            lecturas.disconnectSource(fuente);
            cinta.recibirEstado(String(datos["stdout"] || "").trim());
        }
    }

    P5Support.DataSource {
        id: ordenes
        engine: "executable"
        connectedSources: []
        onNewData: (fuente, datos) => {
            ordenes.disconnectSource(fuente);
            cinta.ocupado = false;
            cinta.recibirRespuesta(String(datos["stdout"] || "").trim() || "{}");
            lecturas.connectSource(cinta.leer);
        }
    }

    Reposo { id: reposo }

    // Apagada también se asoma de vez en cuando, por si la encendió el atajo o la terminal. En los modos Eco, IA y
    // Juegos, solo si ya estaba encendida.
    Timer {
        interval: cinta.encendido ? 1000 : 5000
        repeat: true
        running: cinta.visible && (cinta.encendido || !reposo.puesto)
        onTriggered: lecturas.connectSource(cinta.leer)
    }

    Timer {
        id: borrar
        interval: 4000
        onTriggered: cinta.mensaje = ""
    }

    // La cinta: lo que ya recuerda.
    Rectangle {
        visible: cinta.encendido
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom; margins: 1 }
        width: Math.max(height, (parent.width - 2) * Math.min(1, cinta.segundos / Math.max(1, cinta.capacidad)))
        radius: parent.radius - 1
        opacity: 0.32
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Estilo.violeta }
            GradientStop { position: 1; color: Estilo.cian }
        }

        Behavior on width { NumberAnimation { duration: 900 } }
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 12
        anchors.rightMargin: 4
        spacing: 8

        // Una luz que sigue al volumen de la entrada.
        Rectangle {
            Layout.preferredWidth: 9
            Layout.preferredHeight: 9
            radius: 4.5
            color: cinta.encendido ? (cinta.entra ? Estilo.cian : "#FBBF24") : Estilo.textoTenue
            opacity: cinta.encendido && cinta.entra ? 0.35 + 0.65 * Math.max(0, Math.min(1, (cinta.nivel + 60) / 54)) : 0.6

            Behavior on opacity { NumberAnimation { duration: 400 } }
        }

        Text {
            Layout.fillWidth: true
            text: {
                if (cinta.mensaje !== "") {
                    return cinta.mensaje;
                }
                if (!cinta.encendido) {
                    return Estilo.t("«Se me fue» recuerda lo último que tocas", "“Got away” remembers what you just played");
                }
                if (!cinta.entra) {
                    return Estilo.t("Se me fue · no llega audio", "Got away · no audio coming in");
                }
                return Estilo.t("Se me fue · ", "Got away · ") + Estilo.minutos(cinta.segundos)
                    + Estilo.t(" de ", " of ") + Estilo.minutos(cinta.capacidad);
            }
            color: cinta.encendido || cinta.mensaje !== "" ? Estilo.texto : Estilo.textoSuave
            font.family: Estilo.letra
            font.pixelSize: 12
            font.features: { "tnum": 1 }
            elide: Text.ElideRight
        }

        Boton {
            visible: cinta.encendido
            implicitHeight: 26
            destacado: true
            opacity: cinta.ocupado ? 0.6 : 1
            texto: Estilo.t("Guardar", "Save")
            descripcion: Estilo.t("Guardar lo último que toqué", "Save what I just played")
            onClicked: cinta.pedir("guardar")
        }

        Interruptor {
            implicitWidth: 44
            implicitHeight: 24
            encendido: cinta.encendido
            ocupado: cinta.ocupado
            descripcion: Estilo.t("Se me fue: recordar los últimos minutos de la entrada de audio",
                                  "Got away: remember the last minutes of the audio input")
            onCambiado: valor => cinta.pedir(valor ? "on" : "off")
        }
    }
}
