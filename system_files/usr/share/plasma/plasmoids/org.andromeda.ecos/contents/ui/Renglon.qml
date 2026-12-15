/*
    Un archivo o carpeta como estaba en la fecha elegida, y qué ha sido de él desde entonces.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

Rectangle {
    id: renglon

    property var dato: ({})
    property bool elegido: false
    property bool pasado: false        // se está viendo una copia, no el día de hoy
    signal tocar()
    signal abrir()

    readonly property var marcas: ({
        "cambio": [Estilo.t("era distinto", "was different"), "#F5C56B"],
        "falta": [Estilo.t("ya no está", "gone now"), "#FF8FA9"],
        "nuevo": [Estilo.t("aún no existía", "did not exist yet"), Qt.rgba(0.91, 0.90, 1, 0.5)]
    })
    readonly property var marca: pasado ? marcas[dato.estado] : undefined
    readonly property bool fantasma: pasado && dato.estado === "nuevo"

    function icono() {
        if (dato.tipo === "carpeta") {
            return "folder";
        }
        const n = (dato.nombre || "").toLowerCase().split(".").pop();
        const clases = { "audio-x-generic": ["flac", "wav", "mp3", "ogg", "opus", "m4a", "aif", "aiff"], "audio-midi": ["mid", "midi"], "image-x-generic": ["jpg", "jpeg", "png", "webp", "gif", "svg", "xcf", "kra"],
                         "video-x-generic": ["mp4", "mkv", "mov", "webm"], "application-pdf": ["pdf"], "package-x-generic": ["zip", "gz", "xz", "zst", "7z", "rar"],
                         "text-x-generic": ["txt", "md", "odt", "doc", "docx", "rtf"] };
        return Object.keys(clases).find((c) => clases[c].includes(n)) || "unknown";
    }

    function tamano(n) {
        const u = ["B", "kB", "MB", "GB", "TB"];
        let i = 0;
        while (n >= 1000 && i < 4) { n /= 1000; i += 1; }
        return (i < 2 ? Math.round(n) : n.toFixed(1)) + " " + u[i];
    }

    height: 40
    radius: 9
    activeFocusOnTab: true
    opacity: fantasma ? 0.45 : 1
    color: elegido ? Qt.rgba(0.13, 0.83, 0.93, 0.16) : zona.containsMouse ? Qt.rgba(0.91, 0.90, 1, 0.09) : "transparent"
    border.width: activeFocus || elegido ? 1.5 : 0
    border.color: activeFocus ? Estilo.cian : Qt.rgba(0.13, 0.83, 0.93, 0.5)

    Kirigami.Icon {
        id: dibujo
        anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter }
        width: 22
        height: 22
        source: renglon.icono()
        isMask: true
        color: ({ "folder": "#C4B5FD", "audio-x-generic": "#7FF3FF", "audio-midi": "#7FF3FF", "image-x-generic": "#F9A8D4", "video-x-generic": "#F9A8D4" })[source] || Estilo.textoSuave
    }

    Text {
        anchors { left: dibujo.right; leftMargin: 11; right: derecha.left; rightMargin: 10; verticalCenter: parent.verticalCenter }
        text: renglon.dato.nombre || ""
        textFormat: Text.PlainText
        color: Estilo.texto
        font.family: Estilo.letra
        font.pixelSize: 15
        elide: Text.ElideMiddle
    }

    Text {
        id: derecha
        anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
        text: renglon.marca ? renglon.marca[0] : renglon.dato.tipo === "carpeta" ? "" : renglon.tamano(renglon.dato.tamano || 0)
        color: renglon.marca ? renglon.marca[1] : Estilo.textoTenue
        font.family: Estilo.letra
        font.pixelSize: 12
        font.weight: renglon.marca ? Font.DemiBold : Font.Normal
    }

    MouseArea {
        id: zona
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: renglon.dato.tipo === "carpeta" ? renglon.abrir() : renglon.tocar()
    }

    Keys.onReturnPressed: dato.tipo === "carpeta" ? abrir() : tocar()
    Keys.onSpacePressed: tocar()
    Accessible.role: Accessible.ListItem
    Accessible.name: (dato.nombre || "") + (marca ? ", " + marca[0] : "")
}
