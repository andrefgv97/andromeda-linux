/*
    La pantalla fluorescente: dice en una línea cómo va todo. Manda lo más urgente: un aviso,
    la prueba en curso, lo que se está mirando en las luces, un corte recién pasado y, si no
    hay nada de eso, el estado del modo o el resultado de la última prueba.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: pantalla

    required property var rack
    readonly property color fosforo: "#8BF7FF"
    readonly property color alerta: "#FFC24A"

    // {titulo, texto, color, parte}: parte va de 0 a 1 y dibuja la barra de la prueba.
    readonly property var dice: {
        const r = rack, e = rack.estado;
        if (r.aviso !== "") {
            return { titulo: Estilo.t("Atención", "Heads up"), texto: r.aviso, color: alerta };
        }
        if (r.avance) {
            const a = r.avance;
            const cortes = a.cortes === 0 ? Estilo.t("sin cortes", "no dropouts") : a.cortes === 1 ? Estilo.t("1 corte", "1 dropout") : a.cortes + Estilo.t(" cortes", " dropouts");
            return { titulo: Estilo.t("Probando ", "Testing ") + a.buffer, texto: !a.tasa ? Estilo.t("ajustando…", "settling…") : cortes,
                     color: a.cortes > 0 ? alerta : fosforo, parte: a.total ? a.segundo / a.total : 0 };
        }
        if (r.leyendo) {
            return { titulo: r.leyendo.nombre, texto: r.leyendo.texto + (r.leyendo.arreglo ? Estilo.t(" Toca la luz para arreglarlo.", " Click the light to fix it.") : ""), color: r.leyendo.como === "aviso" || r.leyendo.como === "mal" ? alerta : fosforo };
        }
        if (r.cambiando === "on") {
            return { titulo: Estilo.t("Calentando…", "Warming up…"), texto: Estilo.t("Avisos callados, procesador al máximo.", "Notifications off, processor at full speed."), color: fosforo };
        }
        if (r.encendido && r.corteReciente) {
            const quien = e.culpable ? e.culpable + Estilo.t(" llegó tarde. ", " was late. ") : "";
            return { titulo: Estilo.t("Hubo un corte", "There was a dropout"), color: alerta,
                     texto: quien + (e.virtual || r.pedido >= r.topes[r.topes.length - 1]
                                     ? Estilo.t("Si se repite, cierra lo que no uses.", "If it happens again, close what you are not using.")
                                     : Estilo.t("Si se repite, sube el buffer un tope.", "If it happens again, raise the buffer one step.")) };
        }
        if (r.resultado && r.resultado.veredicto === "inconclusa" && (!r.encendido || r.resultado.cuando >= e.desde)) {
            return { titulo: r.resultado.titulo, texto: r.resultado.texto, color: alerta };
        }
        if (r.encendido && !e.medido) {
            return { titulo: Estilo.t("Esperando audio", "Waiting for audio"),
                     texto: Estilo.t("Sin lectura de PipeWire. Reproduce audio para verificar el buffer.", "No PipeWire data. Play audio to verify the buffer."), color: alerta };
        }
        if (r.encendido && !r.avance && e.buffer !== (e.virtual ? 1024 : r.pedido)) {
            return { titulo: Estilo.t("Buffer diferente", "Buffer mismatch"),
                     texto: Estilo.t("PipeWire usa ", "PipeWire is using ") + e.buffer + Estilo.t(" muestras.", " samples."), color: alerta };
        }
        if (r.encendido && e.virtual) {
            return { titulo: Estilo.t("Encendido", "On"), texto: Estilo.t("Máquina virtual: aquí el buffer se queda en 1024.", "Virtual machine: here the buffer stays at 1024."), color: fosforo };
        }
        const falla = r.puntos.find((p) => p.como === "mal");
        if (r.encendido && falla) {
            return { titulo: Estilo.t("Encendido, pero falta algo", "On, but something is off"), texto: falla.texto, color: alerta };
        }
        if (r.encendido) {
            return { titulo: e.graba ? Estilo.t("Grabando", "Recording") : Estilo.t("Estudio encendido", "Studio on"),
                     texto: !e.cortes ? Estilo.t("Sin avisos, sin actualizaciones y sin bloqueo.", "No notifications, no updates, no screen lock.")
                          : e.cortes === 1 ? Estilo.t("Hubo 1 corte desde que lo encendiste.", "There was 1 dropout since you turned it on.")
                          : Estilo.t("Van ", "") + e.cortes + Estilo.t(" cortes desde que lo encendiste.", " dropouts since you turned it on."), color: fosforo };
        }
        if (r.resultado && r.resultado.titulo) {
            return { titulo: r.resultado.titulo, texto: r.resultado.texto, color: r.resultado.veredicto === "cortes" ? alerta : fosforo };
        }
        return { titulo: Estilo.t("Sube la palanca", "Flip the switch"), texto: Estilo.t("y el equipo se dedica a grabar.", "and the computer is all about recording."), color: fosforo, tenue: true };
    }

    // El resplandor del fósforo sobre el vidrio.
    Rectangle {
        anchors.fill: parent
        radius: 4
        opacity: pantalla.dice.tenue ? 0.35 : 1
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.rgba(0.2, 0.9, 1, 0.05) }
            GradientStop { position: 0.5; color: Qt.rgba(0.2, 0.9, 1, 0.13) }
            GradientStop { position: 1; color: Qt.rgba(0.2, 0.9, 1, 0.03) }
        }
    }

    Text {
        id: titulo
        x: 14; y: 8
        width: parent.width - 28
        text: pantalla.dice.titulo
        color: pantalla.dice.color
        opacity: pantalla.dice.tenue ? 0.8 : 1
        font { family: Estilo.letra; pixelSize: 19; weight: Font.DemiBold; letterSpacing: 0.4 }
        elide: Text.ElideRight
    }

    Text {
        x: 14; y: 34
        width: parent.width - 28
        visible: pantalla.dice.parte === undefined
        text: pantalla.dice.texto
        color: pantalla.dice.color
        opacity: 0.92
        font { family: Estilo.letra; pixelSize: 13; weight: Font.Medium }
        lineHeight: 1.02
        wrapMode: Text.WordWrap
        elide: Text.ElideRight
        fontSizeMode: Text.Fit
        minimumPixelSize: 11
        height: 38
    }

    // La barra de la prueba: segmentos que se van prendiendo.
    Row {
        x: 14; y: 44
        spacing: 3
        visible: pantalla.dice.parte !== undefined
        Repeater {
            model: 24
            Rectangle {
                required property int index
                width: 6; height: 14; radius: 1
                color: pantalla.dice.color
                opacity: index < Math.round(24 * (pantalla.dice.parte || 0)) ? 1 : 0.16
            }
        }
    }
    Text {
        x: 240; y: 42
        width: parent.width - 254
        visible: pantalla.dice.parte !== undefined
        horizontalAlignment: Text.AlignRight
        text: pantalla.dice.texto
        color: pantalla.dice.color
        font { family: Estilo.letra; pixelSize: 13; weight: Font.Medium }
        elide: Text.ElideRight
    }

    Accessible.role: Accessible.StaticText
    Accessible.name: dice.titulo + ". " + dice.texto
}
