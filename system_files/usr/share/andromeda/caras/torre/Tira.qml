/*
    Una tira de vuelo: el encargo, impreso en papel, en su portatiras de plástico. El color dice en qué va:
    ámbar si espera, el de su cabina si vuela, verde si aterrizó y rojo si no llegó.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: tira

    required property var datos                  // la tira, como la guarda encargos.py
    required property QtObject luz
    property var cabina: null                    // en la que va, o la que la hizo
    property var destino: null                   // a la que iría con su flecha
    property vector2d donde: Qt.vector2d(x, y)
    property real levantada: 0                   // la traes en la mano
    property bool suelta: true                   // se puede agarrar
    property bool escribe: false                 // es la que está saliendo de la impresora
    readonly property bool espera: datos.estado === "espera"
    readonly property bool aterrizo: datos.estado === "llego"
    readonly property var pide: !espera && !aterrizo && cabina && cabina.estado && cabina.estado.mano || null       // su agente te está pidiendo algo
    readonly property color plastico: espera ? "#f2a71b" : aterrizo ? (datos.fallo ? "#e2412c" : "#2faa6e") : cabina ? cabina.tono : "#9aa5a0"
    readonly property color hueso: luz.tinta(Qt.rgba(0.955, 0.940, 0.880, 1), 0.85)
    readonly property color letra: "#1b2723"
    readonly property string renglon: {
        if (espera) {
            return datos.nota ? Estilo.t("Otra vuelta: ", "Another go: ") + datos.nota : "";
        }
        if (aterrizo) {
            return (cabina ? cabina.titulo + " · " : "") + (datos.fallo || datos.entrega || "").split("\n")[0];
        }
        if (pide) {
            return Estilo.t("Levantó la mano: ", "Raised its hand: ") + pide.pregunta;
        }
        return datos.avance || (datos.leido ? Estilo.t("En vuelo", "In flight") : Estilo.t("Lista para despegar: su agente no la ha leído", "Ready for take-off: its agent has not read it yet"));
    }
    signal tocada()
    signal mandada()
    signal tirada()
    signal agarrada(real x, real y)
    signal movida(real x, real y)
    signal dejada(bool vale)

    height: 46

    Pieza {
        anchors.fill: parent
        cual: "porta"
        luz: tira.luz
        donde: tira.donde
        corte: Qt.vector4d(36, 14, 14, 14)
        tinte: tira.plastico
        pinta: 1
        sombra: 0.42
        despega: tira.levantada
        visible: !tira.escribe
    }

    Rectangle {
        id: papel
        anchors { fill: parent; leftMargin: tira.escribe ? 0 : 35; rightMargin: tira.escribe ? 0 : 8; topMargin: tira.escribe ? 0 : 6; bottomMargin: tira.escribe ? 0 : 6 }
        color: tira.hueso
        clip: true

        Image { anchors.fill: parent; source: "../papel/imagenes/papel-crema.webp"; fillMode: Image.Tile; opacity: 0.55 }

        // Lo impreso de fábrica: las rayas de las casillas.
        Rectangle { x: 43; width: 1; height: parent.height; color: Qt.alpha(tira.letra, 0.42) }
        Rectangle { x: parent.width - derecha.width; width: 1; height: parent.height; color: Qt.alpha(tira.letra, 0.42); visible: derecha.width > 0 }

        Text {
            width: 43
            height: parent.height
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            text: String(tira.datos.numero).padStart(2, "0")
            color: tira.letra
            font { family: "B612"; pixelSize: 19; bold: true }
        }

        Column {
            anchors { verticalCenter: parent.verticalCenter; left: parent.left; leftMargin: 52; right: parent.right; rightMargin: derecha.width + 6 }
            Text {
                width: parent.width
                text: String(tira.datos.texto).split("\n")[0]
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: tira.letra
                font { family: "B612"; pixelSize: abajo.visible ? 13 : 15 }
            }
            Text {
                id: abajo
                width: parent.width
                visible: text !== ""
                text: tira.renglon
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: tira.datos.fallo || tira.pide ? "#a3200f" : Qt.alpha(tira.letra, 0.74)
                font { family: "B612"; pixelSize: 12 }
            }
        }

        Item {
            id: derecha
            anchors { right: parent.right; top: parent.top; bottom: parent.bottom }
            width: tira.espera && tira.suelta ? 70 : 0
        }
    }

    MouseArea {
        id: mano
        property point desde
        property bool lleva: false

        anchors.fill: parent
        enabled: !tira.escribe
        hoverEnabled: true
        cursorShape: lleva ? Qt.ClosedHandCursor : Qt.PointingHandCursor
        preventStealing: true
        activeFocusOnTab: true
        onPressed: (m) => { desde = Qt.point(m.x, m.y); lleva = false; }
        onPositionChanged: (m) => {
            if (!pressed || !tira.suelta) {
                return;
            }
            if (!lleva && Math.hypot(m.x - desde.x, m.y - desde.y) > 8) {
                lleva = true;
                tira.agarrada(desde.x, desde.y);
            }
            if (lleva) {
                tira.movida(m.x, m.y);
            }
        }
        onReleased: {
            if (lleva) {
                lleva = false;
                tira.dejada(true);
            }
        }
        onCanceled: {
            if (lleva) {
                lleva = false;
                tira.dejada(false);
            }
        }
        onClicked: if (!lleva) { tira.tocada(); }
        Keys.onReturnPressed: tira.tocada()
        Keys.onSpacePressed: tira.espera ? tira.mandada() : tira.tocada()
        Keys.onDeletePressed: if (tira.espera) { tira.tirada(); }
        Accessible.role: Accessible.Button
        Accessible.name: Estilo.t("Encargo %1: %2", "Request %1: %2").arg(tira.datos.numero).arg(tira.datos.texto)
        Accessible.description: tira.renglon
        Accessible.onPressAction: tira.tocada()

        Rectangle { anchors { fill: parent; margins: -3 } visible: mano.activeFocus; radius: 8; color: "transparent"; border { width: 2; color: "#ffffff" } }
    }

    // Mientras espera, una flecha con el color de la cabina a la que iría, y cómo tirarla.
    Row {
        visible: tira.espera && tira.suelta && !tira.escribe
        anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
        height: 34

        Item {
            width: 26
            height: parent.height
            opacity: tacha.containsMouse ? 1 : mano.containsMouse || manda.containsMouse ? 0.7 : 0.34
            Text { anchors.centerIn: parent; text: "×"; color: tira.letra; font { family: "B612"; pixelSize: 20 } }
            MouseArea { id: tacha; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: tira.tirada(); Accessible.role: Accessible.Button; Accessible.name: Estilo.t("Tirar este encargo", "Discard this request"); Accessible.onPressAction: tira.tirada() }
        }
        Item {
            width: 44
            height: parent.height
            Rectangle {
                anchors { fill: parent; topMargin: 4; bottomMargin: 4; rightMargin: 4 }
                radius: 4
                color: tira.destino ? tira.luz.tinta(tira.destino.tono, 0.6) : "transparent"
                border { width: tira.destino ? 0 : 1; color: Qt.alpha(tira.letra, 0.4) }
                opacity: manda.containsMouse ? 1 : 0.88
                Text { anchors.centerIn: parent; text: "→"; color: "#101815"; font { family: "B612"; pixelSize: 17; bold: true } }
            }
            MouseArea { id: manda; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: tira.mandada(); Accessible.role: Accessible.Button; Accessible.name: tira.destino ? Estilo.t("Mandar a %1", "Send to %1").arg(tira.destino.titulo) : Estilo.t("Mandar", "Send"); Accessible.onPressAction: tira.mandada() }
        }
    }
}
