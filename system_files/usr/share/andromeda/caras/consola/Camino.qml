/*
    ¿Por qué no suena?, desde la consola: sigue el sonido del ritmo a la bocina y se detiene donde se
    corta. Los tres primeros focos son de la consola; los otros tres los revisa el mismo servicio que
    la ventana «¿Por qué no suena?» (org.andromedalinux.Suena).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo
import org.kde.plasma.workspace.dbus as DBus

Placa {
    id: camino

    property var r: null                         // el ritmo
    property bool suena: false
    property var fabrica: ({})
    property var sistema: null                   // lo que dice el servicio; null si todavía no contesta

    signal tocar()
    signal arregla(var cambios)

    readonly property string servicio: "org.andromedalinux.Suena"
    readonly property var nombres: [Estilo.t("Ritmo", "Beat"), Estilo.t("Canales", "Channels"), "Monitor", Estilo.t("Volumen", "Volume"), Estilo.t("Equipo", "Computer"), Estilo.t("Salida", "Output")]

    titulo: !corte ? sistema ? Estilo.t("Todo el camino está encendido", "The whole path is lit") : Estilo.t("Siguiendo el sonido…", "Following the sound…") : Estilo.t("Aquí se corta", "It stops here")
    ancho: 720

    function mudo() {
        const pistas = [r.acordes.some((a) => a < 6), r.platillos.some((p) => p), r.caja.some((p) => p), r.bombo.some((p) => p), r.bajo.some((p) => p)];
        return pistas.every((hay, i) => !hay || r.mudo[i] || r.vol[i] < 4);
    }

    // Dónde se corta: { donde: 0 a 5, texto, boton, hacer }.
    readonly property var corte: {
        if (!r) {
            return null;
        }
        if (!suena) {
            return { donde: 0, texto: Estilo.t("La consola está en pausa.", "The console is paused."), boton: Estilo.t("Tocar", "Play"), hacer: () => camino.tocar() };
        }
        if (mudo()) {
            return { donde: 1, texto: Estilo.t("Los cinco canales están callados, en cero o sin nada que tocar.", "All five channels are muted, at zero or have nothing to play."), boton: Estilo.t("Abrir los canales", "Open the channels"),
                hacer: () => {
                    const f = camino.fabrica, van = { mudo: [0, 0, 0, 0, 0], vol: r.vol.map((v, i) => v < 4 ? f.vol[i] : v) };
                    if (!r.bombo.some((p) => p) && !r.caja.some((p) => p) && !r.platillos.some((p) => p)) {
                        Object.assign(van, { bombo: f.bombo, caja: f.caja, platillos: f.platillos });
                    }
                    camino.arregla(van);
                } };
        }
        if (r.monitor < 4) {
            return { donde: 2, texto: Estilo.t("La perilla de Monitor está en cero.", "The Monitor knob is at zero."), boton: Estilo.t("Subir el monitor", "Turn up the monitor"), hacer: () => camino.arregla({ monitor: camino.fabrica.monitor }) };
        }
        const c = sistema ? sistema.corte : null;
        if (c) {
            return { donde: { programa: 3, suyo: 3, "a-equipo": 4, equipo: 4 }[c.lugar] || 5, texto: c.texto, boton: c.arreglo ? c.boton : "", hacer: () => camino.pedir("Arreglar", "", [], null) };
        }
        return null;
    }

    function pedir(miembro, firma, argumentos, alTerminar) {
        DBus.SessionBus.asyncCall({ service: servicio, path: "/org/andromedalinux/Suena", iface: servicio, member: miembro, arguments: argumentos, signature: firma },
            (respuesta) => alTerminar && alTerminar(String(respuesta.value)), () => {});
    }

    // Entre todos los programas que suenan, el nuestro.
    property string elegido: ""

    function recibir(texto) {
        let d;
        try {
            d = JSON.parse(texto);
        } catch (e) {
            return;
        }
        const propio = (d.opciones || []).find((o) => o.icono === "andromeda-consola" || o.nombre === Estilo.t("El Cubo", "The Cube"));
        if (propio && propio.id !== elegido) {
            elegido = propio.id;
            pedir("Elegir", "(s)", [new DBus.string(propio.id)], null);
        }
        sistema = propio && d.elegido === propio.id && !d.espera ? d : null;
    }

    onAbiertaChanged: {
        if (abierta) {
            sistema = null;
            elegido = "";
            pedir("Mirar", "", [], recibir);
        }
    }

    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: camino.servicio
        path: "/org/andromedalinux/Suena"
        iface: camino.servicio
        enabled: camino.abierta

        function dbusCambio(texto) {
            camino.recibir(String(texto));
        }
    }

    Column {
        width: parent.width
        spacing: 22 * camino.u

        Item {
            width: parent.width
            height: 78 * camino.u
            // El cable que los une, encendido hasta donde llega.
            Rectangle { x: parent.width / 12; y: 24 * camino.u; width: parent.width * 10 / 12; height: 5 * camino.u; radius: height / 2; color: "#050405"; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12) }
            Rectangle {
                x: parent.width / 12
                y: 25 * camino.u
                width: parent.width * 2 / 12 * Math.max(0, camino.corte ? camino.corte.donde - 0.5 : camino.sistema ? 5 : 2.5)
                height: 3 * camino.u
                radius: height / 2
                color: "#66f08a"
                opacity: 0.85
                Behavior on width { enabled: !camino.quieta; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
            }
            Repeater {
                model: 6
                Item {
                    id: parada
                    required property int index
                    readonly property int hasta: camino.corte ? camino.corte.donde : camino.sistema ? 6 : 3
                    readonly property string estado: index < hasta ? "verde" : camino.corte && index === hasta ? "rojo" : "apagado"
                    width: parent.width / 6
                    height: parent.height
                    x: index * width
                    Image { readonly property real lado: 80 * camino.u; width: lado; height: lado; x: parent.width / 2 - lado / 2; y: 26.5 * camino.u - lado / 2; source: "imagenes/foco-" + parada.estado + ".webp"; mipmap: true }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.bottom: parent.bottom
                        text: camino.nombres[parada.index]
                        color: parada.estado === "rojo" ? "#ff9d86" : parada.estado === "verde" ? "#f1ebe0" : "#8d8780"
                        font.family: "B612"
                        font.weight: parada.estado === "rojo" ? Font.Bold : Font.Normal
                        font.pixelSize: Math.round(14 * camino.u)
                    }
                }
            }
        }

        Text {
            width: parent.width
            text: camino.corte ? camino.corte.texto : camino.sistema ? Estilo.t("El sonido llega hasta %1. Si no lo oyes, revisa que tus bocinas estén encendidas y con volumen.", "The sound reaches %1. If you cannot hear it, check that your speakers are on and turned up.").arg(camino.sistema.llega || Estilo.t("la salida", "the output")) : Estilo.t("Un momento.", "One moment.")
            color: "#f1ebe0"
            font.family: "B612"
            font.pixelSize: Math.round(17 * camino.u)
            lineHeight: 1.18
            wrapMode: Text.Wrap
            textFormat: Text.PlainText
            Accessible.role: Accessible.AlertMessage
            Accessible.name: text
        }

        Row {
            spacing: 12 * camino.u
            Baquelita { u: camino.u; material: "ambar"; visible: camino.corte !== null && camino.corte.boton !== ""; dice: camino.corte ? camino.corte.boton : ""; onTocado: camino.corte.hacer() }
            Baquelita { u: camino.u; dice: Estilo.t("Cerrar", "Close"); onTocado: camino.cerrar() }
        }
    }
}
