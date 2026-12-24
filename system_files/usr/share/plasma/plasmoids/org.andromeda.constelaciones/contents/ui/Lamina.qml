/*
    La lámina del atlas: el papel azul, su marco graduado y las constelaciones impresas en oro.
    La que está abierta se ve encendida sobre el papel.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo
import "figura.js" as Figura

Item {
    id: lamina

    property var lista: []
    property string elegida: ""
    property string abierta: ""
    property real ancho: width                   // hasta dónde llega el lugar de las canciones: después va el ocular
    property bool puedeDibujar: true
    property int pagina: 0
    readonly property int porPagina: 7
    readonly property int paginas: Math.max(1, Math.ceil((lista.length + (puedeDibujar ? 1 : 0)) / porPagina))
    readonly property var estas: lista.slice(pagina * porPagina, (pagina + 1) * porPagina)
    // El lugar de cada una no cambia: la primera al centro y las demás alrededor.
    readonly property var lugares: [[0.50, 0.20], [0.16, 0.16], [0.84, 0.17], [0.22, 0.49], [0.74, 0.47], [0.50, 0.71], [0.86, 0.76]]
    // Que se vea la lámina donde está la elegida.
    onElegidaChanged: hojear()
    onListaChanged: hojear()
    signal elegir(string nombre)
    signal dibujar()

    function hojear() {
        const cual = lista.findIndex((c) => c.nombre === elegida);
        if (cual >= 0) {
            pagina = Math.floor(cual / porPagina);
        } else if (pagina >= paginas) {
            pagina = 0;
        }
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/papel.jpg")
        fillMode: Image.PreserveAspectCrop
        mipmap: true
    }

    Canvas {
        id: grabado
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            const c = getContext("2d"), w = width, h = height, m = 16, g = 7;
            const oro = (a) => Qt.rgba(0.89, 0.735, 0.44, a);
            c.reset();
            // La cuadrícula: los meridianos se juntan en un polo que queda fuera del papel.
            const px = w * 0.40, py = -h * 1.05;
            c.save();
            c.beginPath();
            c.rect(m + g, m + g, w - 2 * (m + g), h - 2 * (m + g));
            c.clip();
            c.lineWidth = 0.8;
            c.strokeStyle = oro(0.17);
            for (let k = -9; k <= 12; k++) {
                const a = Math.PI / 2 - k * 0.107;
                c.beginPath();
                c.moveTo(px + Math.cos(a) * h, py + Math.sin(a) * h);
                c.lineTo(px + Math.cos(a) * h * 3, py + Math.sin(a) * h * 3);
                c.stroke();
            }
            for (let k = 0; k < 14; k++) {
                c.beginPath();
                c.arc(px, py, h * (1.12 + k * 0.155), 0, Math.PI);
                c.stroke();
            }
            // La eclíptica, punteada.
            c.strokeStyle = oro(0.42);
            c.setLineDash([7, 5]);
            c.lineWidth = 1;
            c.beginPath();
            for (let x = 0; x <= w; x += 12) {
                const y = h * (0.40 + 0.21 * Math.sin(x / w * 5.4 + 0.5));
                x === 0 ? c.moveTo(x, y) : c.lineTo(x, y);
            }
            c.stroke();
            c.setLineDash([]);
            c.restore();
            // El marco, con su escala de cuadros llenos y vacíos.
            c.strokeStyle = oro(0.88);
            c.lineWidth = 1.7;
            c.strokeRect(m, m, w - 2 * m, h - 2 * m);
            c.lineWidth = 0.9;
            c.strokeRect(m + g, m + g, w - 2 * (m + g), h - 2 * (m + g));
            c.strokeRect(m + g + 4, m + g + 4, w - 2 * (m + g + 4), h - 2 * (m + g + 4));
            c.fillStyle = oro(0.80);
            const nx = Math.round((w - 2 * m) / 30), ny = Math.round((h - 2 * m) / 30);
            const tx = (w - 2 * m) / nx, ty = (h - 2 * m) / ny;
            for (let k = 0; k < nx; k += 2) {
                c.fillRect(m + k * tx, m + 1.6, tx, g - 3);
                c.fillRect(m + k * tx, h - m - g + 1.4, tx, g - 3);
            }
            for (let k = 0; k < ny; k += 2) {
                c.fillRect(m + 1.6, m + k * ty, g - 3, ty);
                c.fillRect(w - m - g + 1.4, m + k * ty, g - 3, ty);
            }
        }
    }

    // Las horas del cielo, arriba.
    Repeater {
        model: ["XXII", "XXIII", "XXIV", "I", "II", "III", "IV", "V"]
        Text {
            required property string modelData
            required property int index
            x: lamina.ancho * (index + 0.6) / 8 - width / 2
            y: 31
            text: modelData
            color: "#E2BF73"
            opacity: 0.75
            font.family: "IM FELL English SC"
            font.pixelSize: 12
        }
    }

    Repeater {
        model: lamina.estas

        Item {
            id: figura
            required property var modelData
            required property int index
            readonly property bool elegida: modelData.nombre === lamina.elegida
            readonly property bool encendida: modelData.nombre === lamina.abierta
            readonly property var lugar: lamina.lugares[index]
            readonly property real r: Math.min(124, lamina.ancho * 0.135, lamina.height * 0.112)
            readonly property int cuantas: modelData.cuantas
            readonly property var puntos: Figura.puntos(modelData.nombre, cuantas)
            readonly property var trazos: Figura.trazos(puntos, null)
            x: 34 + lugar[0] * (lamina.ancho - 48) - width / 2
            y: 40 + lugar[1] * (lamina.height - 70) - height / 2
            width: r * 2 + 34
            height: r * 1.72 + 46
            activeFocusOnTab: true

            Repeater {
                model: figura.trazos
                Rectangle {
                    required property var modelData
                    readonly property var a: figura.puntos[modelData[0]]
                    readonly property var b: figura.puntos[modelData[1]]
                    readonly property real largo: Math.hypot(b.x - a.x, b.y - a.y) * figura.r
                    readonly property real giro: Math.atan2(b.y - a.y, b.x - a.x)
                    x: figura.width / 2 + a.x * figura.r + Math.cos(giro) * 9
                    y: figura.r * 0.86 + 8 + a.y * figura.r + Math.sin(giro) * 9
                    width: Math.max(0, largo - 18)
                    height: figura.encendida ? 1.6 : 1.1
                    transformOrigin: Item.Left
                    rotation: giro * 180 / Math.PI
                    color: figura.encendida ? "#DCEBFF" : "#E2BF73"
                    opacity: figura.encendida ? 0.85 : figura.elegida || sobre.containsMouse ? 0.85 : 0.52
                    antialiasing: true
                }
            }

            Repeater {
                model: figura.puntos
                Item {
                    required property var modelData
                    required property int index
                    x: figura.width / 2 + modelData.x * figura.r
                    y: figura.r * 0.86 + 8 + modelData.y * figura.r
                    Image {
                        anchors.centerIn: parent
                        width: [26, 20, 17, 19, 15][parent.index % 5]
                        height: width
                        source: Qt.resolvedUrl("../images/astro-" + ["a", "b", "c", "b", "c"][parent.index % 5] + ".png")
                        mipmap: true
                    }
                    Image {
                        anchors.centerIn: parent
                        visible: figura.encendida
                        width: [74, 58, 50, 56, 46][parent.index % 5]
                        height: width
                        source: Qt.resolvedUrl("../images/estrella-fria.png")
                        mipmap: true
                        opacity: 0.85
                    }
                }
            }

            Text {
                id: letrero
                anchors.horizontalCenter: parent.horizontalCenter
                y: figura.r * 1.72 + 16
                width: Math.min(implicitWidth, 172)
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                elide: Text.ElideRight
                horizontalAlignment: Text.AlignHCenter
                lineHeight: 0.82
                text: figura.modelData.titulo
                color: figura.encendida ? "#EAF3FF" : figura.elegida || sobre.containsMouse ? "#FFE7AE" : "#E2BF73"
                font.family: "IM FELL English SC"
                font.pixelSize: 20
                font.letterSpacing: 1.8
            }

            // La elegida lleva un subrayado de imprenta.
            Rectangle { visible: figura.elegida; anchors { horizontalCenter: letrero.horizontalCenter; top: letrero.bottom; topMargin: 1 } width: letrero.width; height: 1.4; color: letrero.color }
            Rectangle { anchors.fill: parent; anchors.margins: -6; radius: 8; color: "transparent"; border.width: 2; border.color: "#CFE6FF"; visible: figura.activeFocus }
            MouseArea { id: sobre; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: lamina.elegir(figura.modelData.nombre) }
            Keys.onReturnPressed: lamina.elegir(modelData.nombre)
            Keys.onSpacePressed: lamina.elegir(modelData.nombre)
            Accessible.role: Accessible.RadioButton
            Accessible.checked: elegida
            Accessible.name: modelData.titulo + (modelData.nota ? ". " + modelData.nota : "")
            Accessible.onPressAction: lamina.elegir(modelData.nombre)
        }
    }

    // El siguiente lugar libre, a lápiz.
    Item {
        id: libre
        readonly property var lugar: lamina.lugares[Math.min(lamina.estas.length, lamina.porPagina - 1)]
        visible: lamina.puedeDibujar && lamina.estas.length < lamina.porPagina
        x: 34 + lugar[0] * (lamina.ancho - 48) - width / 2
        y: 40 + lugar[1] * (lamina.height - 70) - height / 2
        width: 176
        height: 128
        opacity: encima.containsMouse || activeFocus ? 1 : 0.62
        activeFocusOnTab: visible
        Behavior on opacity { NumberAnimation { duration: 120 } }

        Canvas {
            anchors.fill: parent
            onPaint: {
                const c = getContext("2d");
                c.reset();
                c.strokeStyle = "#E2BF73";
                c.lineWidth = 1.2;
                c.setLineDash([3, 5]);
                const p = [[34, 62], [70, 26], [112, 48], [144, 20], [128, 82]];
                c.beginPath();
                p.slice(0, 4).forEach((q, i) => i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1]));
                c.moveTo(p[2][0], p[2][1]);
                c.lineTo(p[4][0], p[4][1]);
                c.stroke();
                c.setLineDash([]);
                for (const q of p) {
                    c.clearRect(q[0] - 7, q[1] - 7, 14, 14);
                    c.beginPath();
                    c.arc(q[0], q[1], 4.2, 0, 2 * Math.PI);
                    c.stroke();
                }
            }
        }
        Text { anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom } text: Estilo.t("dibujar otra", "draw another"); color: "#E2BF73"; font.family: "IM FELL English"; font.italic: true; font.pixelSize: 19 }
        Rectangle { anchors.fill: parent; radius: 8; color: "transparent"; border.width: 2; border.color: "#CFE6FF"; visible: libre.activeFocus }
        MouseArea { id: encima; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: lamina.dibujar() }
        Keys.onReturnPressed: lamina.dibujar()
        Keys.onSpacePressed: lamina.dibujar()
        Accessible.role: Accessible.Button
        Accessible.name: Estilo.t("Dibujar otra constelación", "Draw another constellation")
        Accessible.onPressAction: lamina.dibujar()
    }

    // La cartela: Sudo, grabado como los angelitos de los mapas viejos, y el título.
    Image {
        id: sudo
        x: 40
        y: parent.height - height - 34
        height: Math.min(178, parent.height * 0.235)
        fillMode: Image.PreserveAspectFit
        source: Qt.resolvedUrl("../images/sudo.png")
        mipmap: true
    }
    Text { id: titulo; x: sudo.x + sudo.width + 14; y: parent.height - 100; text: Estilo.t("Constelaciones", "Constellations"); color: "#F0D08A"; font.family: "IM FELL English SC"; font.pixelSize: 37; font.letterSpacing: 0.6 }
    Text { x: titulo.x + 2; y: titulo.y + 42; text: Estilo.t("atlas de tus canciones", "an atlas of your songs"); color: "#E2BF73"; font.family: "IM FELL English"; font.italic: true; font.pixelSize: 19 }

    Row {
        visible: lamina.paginas > 1
        x: titulo.x + 210
        y: titulo.y + 43
        spacing: 12
        Renglon { text: "‹"; font.pixelSize: 24; topPadding: -5; enabled: lamina.pagina > 0; onClicked: lamina.pagina -= 1 }
        Text { text: Estilo.t("lámina ", "plate ") + (lamina.pagina + 1) + Estilo.t(" de ", " of ") + lamina.paginas; color: "#E2BF73"; font.family: "IM FELL English"; font.italic: true; font.pixelSize: 18 }
        Renglon { text: "›"; font.pixelSize: 24; topPadding: -5; enabled: lamina.pagina < lamina.paginas - 1; onClicked: lamina.pagina += 1 }
    }
}
