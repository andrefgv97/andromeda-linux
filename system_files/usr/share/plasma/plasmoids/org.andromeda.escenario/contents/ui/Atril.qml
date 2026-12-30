/*
    El atril: la letra en grande, para leerla de pie y a dos metros. Fondo negro, para que la
    pantalla no te alumbre la cara; el renglón que toca, encendido, y los demás a media luz.
    Los acordes van encima de su sílaba.

    Si la letra trae la hora de cada verso y la canción suena en el equipo, avanza sola. Si no,
    con el teclado o con un pedal de pasar página.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.workspace.dbus as DBus
import org.andromeda.estilo

Item {
    id: atril

    property var cancion: ({ titulo: "", artista: "", lineas: [], sincronizada: false })
    property int numero: 0
    property int total: 0
    property string siguiente: ""
    property string tinta: "blanca"
    property real tamano: 1
    property int actual: -1
    property real desde: 0                       // cuándo se salió a escena
    property string aviso: ""
    property bool calma: false
    signal avanzar(int cuanto)                   // renglones: con un clic, adelante o atrás

    readonly property color claro: ({ blanca: "#FFFFFF", ambar: "#FFC063", cian: "#8FEFFC" })[tinta] || "#FFFFFF"
    readonly property color acorde: ({ blanca: "#B7A0FF", ambar: "#FF8A70", cian: "#F9A8D4" })[tinta] || "#B7A0FF"
    readonly property real margen: width * 0.055
    readonly property var lineas: cancion.lineas || []
    // Se achica lo justo para que ningún verso se parta en dos, sin pasar de tres cuartos.
    readonly property real base: Math.min(width * 0.050, height * 0.088)
    readonly property real ajuste: {
        const ancho = (x) => regla.advanceWidth(x) / 100;
        let largo = 0;
        for (const l of lineas) {
            largo = Math.max(largo, l.a ? palabras(l).reduce((t, p) => t + p.reduce((u, x) => u + Math.max(ancho(x.x), x.c ? 0.64 * ancho(x.c) + 0.18 : 0), 0), 0) : ancho(l.x));
        }
        return largo > 0 && base > 0 ? Math.max(0.75, Math.min(1, (width - 2 * margen) / (largo * base * 1.01))) : 1;
    }
    readonly property real letra: Math.max(14, base * ajuste * tamano)
    readonly property bool hayLetra: lineas.length > 0

    // La primera línea que se puede leer desde ese punto de la hoja; para pasar media pantalla.
    function enPantalla(cuanto) {
        const destino = hoja.contentY + hoja.height * 0.36 + cuanto * hoja.height * 0.58;
        let cual = actual;
        for (let i = 0; i < renglones.count; ++i) {
            const r = renglones.itemAt(i);
            if (r && lineas[i].x !== "" && r.y <= destino) {
                cual = i;
            }
        }
        if (cual === actual) {
            return actual + (cuanto > 0 ? 1 : -1);
        }
        return cual;
    }

    // «No[Am]che clara» → [[{c: "", x: "No"}, {c: "Am", x: "che"}], [{c: "", x: "clara"}]]: por palabras,
    // para que al cambiar de renglón ninguna se parta.
    function palabras(linea) {
        const texto = linea.x, acordes = linea.a || [], salida = [];
        const trozos = texto.match(/\S+\s*|\s+/g) || [];
        let desde = 0;
        for (let k = 0; k < trozos.length; ++k) {
            const t = trozos[k], hasta = desde + t.length, aqui = acordes.filter((a) => a[0] >= desde && a[0] < hasta);
            const partes = [];
            let lugar = 0;
            for (const a of aqui) {
                if (a[0] - desde > lugar) {
                    partes.push({ c: "", x: t.slice(lugar, a[0] - desde) });
                    lugar = a[0] - desde;
                }
                partes.push({ c: a[1], x: "" });
                const sig = aqui[aqui.indexOf(a) + 1];
                const fin = sig ? sig[0] - desde : t.length;
                partes[partes.length - 1].x = t.slice(lugar, fin);
                lugar = fin;
            }
            if (lugar < t.length) {
                partes.push({ c: "", x: t.slice(lugar) });
            }
            salida.push(partes);
            desde = hasta;
        }
        for (const a of acordes.filter((x) => x[0] >= texto.length)) {
            salida.push([{ c: a[1], x: "  " }]);
        }
        return salida;
    }

    function dos(n) {
        return String(n).padStart(2, "0");
    }

    FontMetrics { id: regla; font.family: Estilo.letra; font.weight: Font.DemiBold; font.pixelSize: 100 }

    Rectangle {
        anchors.fill: parent
        color: "#000000"
    }

    // ── La letra ─────────────────────────────────────────────────────────────
    Flickable {
        id: hoja
        anchors.fill: parent
        anchors.topMargin: cabeza.height
        anchors.bottomMargin: pie.height
        visible: atril.hayLetra
        clip: true
        contentWidth: width
        contentHeight: columna.height + height * 0.64
        interactive: false

        readonly property real destino: {
            const r = atril.actual >= 0 && atril.actual < renglones.count ? renglones.itemAt(atril.actual) : null;
            columna.height;                      // si cambia el tamaño de la letra, se vuelve a calcular
            return r ? Math.max(0, r.y + r.height / 2 - height * 0.36) : 0;
        }
        onDestinoChanged: {
            if (atril.calma) {
                contentY = destino;
            } else {
                desliza.to = destino;
                desliza.restart();
            }
        }
        NumberAnimation { id: desliza; target: hoja; property: "contentY"; duration: 420; easing.type: Easing.OutCubic }

        Column {
            id: columna
            x: atril.margen
            width: hoja.width - 2 * atril.margen
            topPadding: atril.letra * 0.35
            spacing: atril.letra * 0.16

            Repeater {
                id: renglones
                model: atril.lineas

                Item {
                    id: renglon
                    required property var modelData
                    required property int index
                    readonly property bool toca: index === atril.actual
                    readonly property bool parte: modelData.s === true
                    readonly property bool enEsta: parte && index < atril.actual && !atril.lineas.slice(index + 1, atril.actual).some((l) => l.s)

                    width: columna.width
                    height: parte ? atril.letra * 1.05 : modelData.a ? conAcordes.height : simple.height
                    opacity: toca || enEsta ? 1 : index < atril.actual ? 0.57 : 0.81
                    Behavior on opacity { enabled: !atril.calma; NumberAnimation { duration: 220 } }

                    // El nombre de una parte: Coro, Puente…
                    Text {
                        visible: renglon.parte
                        anchors.bottom: parent.bottom
                        textFormat: Text.PlainText
                        text: renglon.parte ? renglon.modelData.x : ""
                        color: atril.acorde
                        font.family: Estilo.letra
                        font.weight: Font.DemiBold
                        font.pixelSize: atril.letra * 0.52
                    }

                    Text {
                        id: simple
                        visible: !renglon.parte && !renglon.modelData.a
                        width: parent.width
                        textFormat: Text.PlainText
                        text: visible ? renglon.modelData.x || " " : ""
                        color: atril.claro
                        font.family: Estilo.letra
                        font.weight: renglon.toca ? Font.DemiBold : Font.Medium
                        font.pixelSize: renglon.modelData.x === "" ? atril.letra * 0.55 : atril.letra
                        wrapMode: Text.WordWrap
                    }

                    Flow {
                        id: conAcordes
                        visible: !renglon.parte && renglon.modelData.a !== undefined
                        width: parent.width

                        Repeater {
                            model: conAcordes.visible ? atril.palabras(renglon.modelData) : []

                            Row {
                                id: palabra
                                required property var modelData

                                Repeater {
                                    model: palabra.modelData

                                    Column {
                                        required property var modelData

                                        Text {
                                            text: modelData.c || " "
                                            rightPadding: modelData.c ? atril.letra * 0.18 : 0
                                            color: atril.acorde
                                            font.family: Estilo.letra
                                            font.weight: Font.Bold
                                            font.pixelSize: atril.letra * 0.62
                                            lineHeight: 0.92
                                        }
                                        Text {
                                            text: modelData.x || " "
                                            textFormat: Text.PlainText
                                            color: atril.claro
                                            font.family: Estilo.letra
                                            font.weight: renglon.toca ? Font.DemiBold : Font.Medium
                                            font.pixelSize: atril.letra
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    // La hoja se apaga en las orillas: ningún renglón queda cortado a la mitad.
    Rectangle {
        y: cabeza.height
        width: parent.width
        height: atril.letra * 0.7
        visible: atril.hayLetra && hoja.contentY > 1
        gradient: Gradient {
            GradientStop { position: 0; color: "#FF000000" }
            GradientStop { position: 1; color: "#00000000" }
        }
    }
    Rectangle {
        y: parent.height - pie.height - height
        width: parent.width
        height: atril.letra * 1.3
        visible: atril.hayLetra
        gradient: Gradient {
            GradientStop { position: 0; color: "#00000000" }
            GradientStop { position: 0.85; color: "#FF000000" }
        }
    }

    // Sin letra: el nombre de la canción, que también sirve.
    ColumnLayout {
        anchors.centerIn: parent
        width: parent.width * 0.86
        visible: !atril.hayLetra
        spacing: atril.height * 0.03

        Text {
            Layout.fillWidth: true
            textFormat: Text.PlainText
            text: atril.total === 0 ? Estilo.t("Tu repertorio está vacío", "Your setlist is empty") : atril.cancion.titulo || Estilo.t("Fin del repertorio", "End of the setlist")
            color: atril.claro
            font.family: Estilo.letra
            font.weight: Font.DemiBold
            font.pixelSize: atril.height * 0.13
            fontSizeMode: Text.Fit
            minimumPixelSize: 18
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
        }
        Text {
            Layout.fillWidth: true
            visible: atril.cancion.titulo !== "" && atril.total > 0
            text: Estilo.t("Sin letra", "No lyrics")
            color: atril.acorde
            font.family: Estilo.letra
            font.pixelSize: atril.height * 0.035
            horizontalAlignment: Text.AlignHCenter
        }
    }

    // ── Arriba: qué canción es y cuánto llevas ───────────────────────────────
    Item {
        id: cabeza
        width: parent.width
        height: Math.max(40, atril.height * 0.072)

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: atril.margen
            anchors.rightMargin: atril.margen
            spacing: atril.width * 0.02

            Text {
                Layout.fillWidth: true
                textFormat: Text.PlainText
                text: atril.total > 0 && atril.numero < atril.total ? (atril.numero + 1) + "/" + atril.total + "   " + (atril.hayLetra ? atril.cancion.titulo : "") : ""
                color: atril.claro
                opacity: 0.84
                elide: Text.ElideRight
                font.family: Estilo.letra
                font.weight: Font.Medium
                font.pixelSize: cabeza.height * 0.42
            }

            Text {
                readonly property var bateria: upower.properties
                readonly property int carga: Math.round(bateria.Percentage || 0)
                visible: bateria.IsPresent === true && bateria.State === 2
                text: Estilo.t("Batería ", "Battery ") + carga + " %"
                color: carga <= 12 ? "#FF5C6C" : carga <= 25 ? "#FFC046" : atril.claro
                opacity: carga <= 25 ? 1 : 0.84
                font.family: Estilo.letra
                font.weight: Font.Medium
                font.pixelSize: cabeza.height * 0.42
            }

            Text {
                id: reloj
                property date ahora: new Date()
                readonly property int minutos: atril.desde > 0 ? Math.max(0, Math.floor((ahora.getTime() / 1000 - atril.desde) / 60)) : 0
                text: (atril.desde > 0 ? minutos + " min   " : "") + ahora.getHours() + ":" + atril.dos(ahora.getMinutes())
                color: atril.claro
                opacity: 0.84
                font.family: Estilo.letra
                font.weight: Font.Medium
                font.pixelSize: cabeza.height * 0.42
                Timer { interval: 5000; repeat: true; running: atril.visible; triggeredOnStart: true; onTriggered: reloj.ahora = new Date() }
            }
        }
    }

    // Con los avisos callados nadie más te diría que se acaba la batería.
    DBus.Properties {
        id: upower
        busType: DBus.BusType.System
        service: "org.freedesktop.UPower"
        path: "/org/freedesktop/UPower/devices/DisplayDevice"
        iface: "org.freedesktop.UPower.Device"
    }

    // ── Abajo: la que sigue ──────────────────────────────────────────────────
    Item {
        id: pie
        anchors.bottom: parent.bottom
        width: parent.width
        height: Math.max(36, atril.height * 0.064)

        Rectangle {
            anchors.fill: parent
            color: "#000000"
        }

        Text {
            anchors.verticalCenter: parent.verticalCenter
            id: advertencia
            anchors.left: parent.left
            anchors.leftMargin: atril.margen
            width: Math.min(implicitWidth, parent.width * (atril.siguiente ? 0.53 : 0.89))
            text: atril.aviso
            textFormat: Text.PlainText
            elide: Text.ElideRight
            color: "#FFD178"
            font.family: Estilo.letra
            font.weight: Font.DemiBold
            font.pixelSize: pie.height * 0.46
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            anchors.left: advertencia.right
            anchors.leftMargin: 14
            anchors.right: parent.right
            anchors.rightMargin: atril.margen
            horizontalAlignment: Text.AlignRight
            elide: Text.ElideRight
            text: atril.siguiente !== "" ? Estilo.t("Sigue: ", "Next: ") + atril.siguiente : ""
            textFormat: Text.PlainText
            color: atril.claro
            opacity: 0.86
            font.family: Estilo.letra
            font.weight: Font.Medium
            font.pixelSize: pie.height * 0.46
        }
    }

    // Con el dedo o el ratón: la orilla izquierda regresa, lo demás avanza.
    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: quieto.running ? Qt.ArrowCursor : Qt.BlankCursor
        onPositionChanged: quieto.restart()
        onClicked: (raton) => atril.avanzar(raton.x < width * 0.28 ? -1 : 1)
        Timer { id: quieto; interval: 1600 }
    }
}
