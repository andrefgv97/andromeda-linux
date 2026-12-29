/*
    El cuadernillo de la guantera, en el modo IA: qué modelo cabe en la memoria que queda, cuáles de los tuyos entran y qué
    apps abiertas la están ocupando. Aquí nada se cierra solo: cada quien tiene su botón, y pregunta.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Shapes
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

Item {
    id: cartilla

    property var cuentas: null                   // lo que contesta «andromeda-modo memoria --json»
    property int hoja: 0                         // 0, los modelos; 1, las apps
    property bool calma: false
    property string seguro: ""                   // la app que ya se tocó una vez

    readonly property var contextos: [2048, 4096, 8192, 16384, 32768, 65536, 131072]
    readonly property color tinta: "#2B2340"
    readonly property color tenue: "#5F5674"
    readonly property color violeta: "#4B2FA6"

    signal contexto(int tokens)
    signal soltar()
    signal cerrarApp(string clave)
    signal cerrarServidor(int pid)
    signal cerrar()

    width: 252
    height: 250

    // El peso de un modelo, como en las tiendas; la memoria del equipo, como la anuncia quien la vende.
    function pesa(octetos) {
        return octetos >= 10e9 ? Math.round(octetos / 1e9) + " GB" : (octetos / 1e9).toFixed(1) + " GB";
    }
    function ocupa(octetos) {
        return octetos >= 1073741824 ? (octetos / 1073741824).toFixed(1) + " GB" : Math.round(octetos / 1048576) + " MB";
    }

    onHojaChanged: seguro = ""
    Timer { id: olvidar; interval: 4000; onTriggered: cartilla.seguro = "" }

    component Renglon: Escrito {
        color: cartilla.tinta
        font.family: "B612"
        font.pixelSize: 11
        elide: Text.ElideRight
    }

    // Un botón impreso en el papel.
    component Impreso: Rectangle {
        id: impreso
        property string texto
        property string dice: texto
        property bool puede: true
        signal pulsado()
        width: Math.max(22, rotulo.implicitWidth + 12)
        height: 20
        radius: 3
        color: toque.pressed ? "#554B2FA6" : toque.containsMouse ? "#224B2FA6" : "transparent"
        border.width: activeFocus ? 2 : 1
        border.color: puede ? cartilla.violeta : "#664B2FA6"
        opacity: puede ? 1 : 0.45
        activeFocusOnTab: puede
        Keys.onSpacePressed: pulsado()
        Keys.onReturnPressed: pulsado()
        Escrito { id: rotulo; anchors.centerIn: parent; text: impreso.texto; color: cartilla.violeta; font.pixelSize: 11; font.weight: Font.Bold }
        MouseArea { id: toque; anchors.fill: parent; anchors.margins: -4; enabled: impreso.puede; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: impreso.pulsado() }
        Accessible.role: Accessible.Button
        Accessible.name: dice
        Accessible.onPressAction: pulsado()
    }

    Image { anchors.fill: parent; source: Qt.resolvedUrl("../images/cartilla.png") }

    // ── Las dos hojas, en la franja de arriba ──
    Row {
        x: 16
        y: 6
        height: 30
        spacing: 14
        Repeater {
            model: [Estilo.t("Modelos", "Models"), Estilo.t("Apps abiertas", "Open apps")]
            Item {
                id: pestana
                required property int index
                required property string modelData
                readonly property bool esta: cartilla.hoja === index
                width: letrero.implicitWidth
                height: 30
                activeFocusOnTab: true
                Keys.onSpacePressed: cartilla.hoja = index
                Keys.onReturnPressed: cartilla.hoja = index
                Escrito {
                    id: letrero
                    anchors.verticalCenter: parent.verticalCenter
                    text: pestana.modelData
                    color: pestana.esta ? "#FFF8E8" : "#CDBFEF"
                    font.pixelSize: 12
                    font.weight: Font.Bold
                }
                Rectangle { y: 24; width: parent.width; height: 2; color: "#FFF8E8"; visible: pestana.esta || pestana.activeFocus; opacity: pestana.esta ? 1 : 0.6 }
                MouseArea { anchors.fill: parent; anchors.leftMargin: -6; anchors.rightMargin: -6; cursorShape: Qt.PointingHandCursor; onClicked: cartilla.hoja = pestana.index }
                Accessible.role: Accessible.PageTab
                Accessible.name: modelData
                Accessible.onPressAction: cartilla.hoja = index
            }
        }
    }

    Item {
        id: cerrojo
        x: 216
        y: 6
        width: 28
        height: 30
        activeFocusOnTab: true
        Keys.onSpacePressed: cartilla.cerrar()
        Keys.onReturnPressed: cartilla.cerrar()
        Escrito { anchors.centerIn: parent; text: "×"; color: cruz.containsMouse || cerrojo.activeFocus ? "#FFF8E8" : "#DDD2F7"; font.pixelSize: 20 }
        MouseArea { id: cruz; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: cartilla.cerrar() }
        Accessible.role: Accessible.Button
        Accessible.name: Estilo.t("Cerrar la guantera", "Close the glovebox")
        Accessible.onPressAction: cartilla.cerrar()
    }

    // ── Los modelos ──
    Item {
        x: 16
        y: 42
        width: 222
        height: 196
        visible: cartilla.hoja === 0

        readonly property var c: cartilla.cuentas
        readonly property bool poco: c !== null && c.tope < 0.4e9

        Renglon {
            width: parent.width
            text: !parent.c ? Estilo.t("Sacando cuentas…", "Doing the math…") : !parent.poco ? Estilo.t("Cabe hasta un ", "Fits up to a ") + parent.c.equivale
                : parent.c.contexto > 2048 ? Estilo.t("Con ese contexto, ninguno", "None with that context") : Estilo.t("Todavía no cabe un modelo", "No room for a model yet")
            font.pixelSize: 15
            font.weight: Font.Bold
        }
        Renglon {
            y: 21
            width: parent.width
            visible: parent.c !== null
            text: !parent.c ? "" : !parent.poco ? cartilla.pesa(parent.c.tope) + Estilo.t(" en 4 bits, con", " in 4 bits, with")
                : parent.c.contexto > 2048 ? Estilo.t("Baja el contexto o cierra algo.", "Lower the context or close something.") : Estilo.t("Cierra algo y aquí se ve.", "Close something and check here.")
            color: cartilla.tenue
        }
        // Cuánto contexto se aparta: más contexto, modelo más chico.
        Row {
            y: 38
            spacing: 6
            visible: parent.c !== null
            readonly property int va: parent.c ? Math.max(0, cartilla.contextos.indexOf(parent.c.contexto)) : 0
            Impreso { texto: "−"; dice: Estilo.t("Menos contexto", "Less context"); puede: parent.va > 0; onPulsado: cartilla.contexto(cartilla.contextos[parent.va - 1]) }
            Renglon { anchors.verticalCenter: parent.verticalCenter; text: cartilla.contextos[parent.va] / 1024 + Estilo.t(" mil de contexto", "k of context"); font.weight: Font.Bold }
            Impreso { texto: "+"; dice: Estilo.t("Más contexto", "More context"); puede: parent.va < cartilla.contextos.length - 1; onPulsado: cartilla.contexto(cartilla.contextos[parent.va + 1]) }
        }

        Rectangle { y: 65; width: parent.width; height: 1; color: "#553C2F5F" }

        ListView {
            id: lista
            y: 69
            width: parent.width
            height: parent.height - 69
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            spacing: 2
            // Primero lo que ya está en la memoria; luego los tuyos, del más grande que cabe para abajo.
            model: {
                const c = cartilla.cuentas;
                if (!c) {
                    return [];
                }
                const puestos = (c.cargados || []).map((m) => Object.assign({ puesto: true }, m));
                const resto = (c.modelos || []).slice().reverse();
                return puestos.concat(resto.filter((m) => m.cabe === "si"), resto.filter((m) => m.cabe === "justo"), resto.filter((m) => m.cabe === "no"));
            }
            delegate: Item {
                id: fila
                required property var modelData
                readonly property bool puesto: modelData.puesto === true
                readonly property string quiereDecir: puesto ? Estilo.t("está en la memoria", "is in memory") : ({ si: Estilo.t("cabe", "fits"), justo: Estilo.t("cabe con menos contexto", "fits with less context"), no: Estilo.t("no cabe", "does not fit") })[modelData.cabe]
                HoverHandler { id: encima }
                QQC2.ToolTip.visible: encima.hovered
                QQC2.ToolTip.delay: 500
                QQC2.ToolTip.text: modelData.nombre + ": " + quiereDecir
                width: lista.width - (barrita.visible ? 7 : 0)
                height: puesto ? 24 : 20

                // Una marca hecha con pluma: puesto, cabe, cabe con menos contexto o no cabe.
                Shape {
                    y: (parent.height - 12) / 2
                    width: 12
                    height: 12
                    preferredRendererType: Shape.CurveRenderer
                    ShapePath {
                        readonly property string como: fila.puesto ? "puesto" : fila.modelData.cabe
                        strokeColor: ({ puesto: cartilla.violeta, si: "#0B6B3A", justo: "#8A5200", no: "#8B8199" })[como]
                        fillColor: como === "puesto" ? strokeColor : "transparent"
                        strokeWidth: como === "no" ? 1.5 : 2
                        capStyle: ShapePath.RoundCap
                        joinStyle: ShapePath.RoundJoin
                        PathSvg { path: ({ puesto: "M3 2.5 L9 6 L3 9.5 Z", si: "M1.5 6.5 L4.5 9.7 L10.5 2.2", justo: "M1.5 6.8 C3.5 3.8 5 4.6 6 6 S8.7 8.2 10.5 5.2", no: "M2.6 2.6 L9.4 9.4 M9.4 2.6 L2.6 9.4" })[fila.puesto ? "puesto" : fila.modelData.cabe] }
                    }
                }
                Renglon {
                    x: 15
                    width: parent.width - 15 - derecha.width - 6
                    anchors.verticalCenter: parent.verticalCenter
                    text: fila.modelData.nombre
                    color: fila.modelData.cabe === "no" && !fila.puesto ? cartilla.tenue : cartilla.tinta
                    font.weight: fila.puesto ? Font.Bold : Font.Normal
                }
                Row {
                    id: derecha
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 6
                    Renglon {
                        anchors.verticalCenter: parent.verticalCenter
                        text: fila.puesto ? (fila.modelData.bytes ? cartilla.pesa(fila.modelData.bytes) : "") : cartilla.pesa(fila.modelData.peso)
                        color: cartilla.tenue
                    }
                    Impreso {
                        visible: fila.puesto
                        texto: fila.modelData.suelta === false ? Estilo.t("Cerrar", "Close") : Estilo.t("Soltar", "Unload")
                        dice: texto + " " + fila.modelData.nombre
                        onPulsado: fila.modelData.suelta === false ? cartilla.cerrarServidor(fila.modelData.pid) : cartilla.soltar()
                    }
                }
                Accessible.role: Accessible.ListItem
                Accessible.name: modelData.nombre + ": " + quiereDecir
            }
            Rectangle {
                id: barrita
                parent: lista
                anchors.right: parent.right
                visible: lista.contentHeight > lista.height + 1
                y: lista.height * lista.visibleArea.yPosition
                width: 3
                height: Math.max(16, lista.height * lista.visibleArea.heightRatio)
                radius: 1.5
                color: "#884B2FA6"
            }
        }

        Renglon {
            y: 76
            width: parent.width
            visible: parent.c !== null && lista.count === 0
            wrapMode: Text.WordWrap
            lineHeight: 1.15
            text: Estilo.t("Todavía no tienes modelos. Los que bajes con Ollama, RamaLama o llama.cpp aparecen aquí, con lo que ocupa cada uno.",
                           "You have no models yet. The ones you get with Ollama, RamaLama or llama.cpp show up here, with what each one takes.")
            color: cartilla.tenue
        }
    }

    // ── Las apps ──
    Item {
        x: 16
        y: 42
        width: 222
        height: 196
        visible: cartilla.hoja === 1

        readonly property var apps: cartilla.cuentas ? cartilla.cuentas.apps : null

        Renglon {
            width: parent.width
            text: !parent.apps ? Estilo.t("Viendo qué está abierto…", "Looking at what is open…") : parent.apps.length ? Estilo.t("Al cerrarlas te devuelven:", "Closing them gives back:") : Estilo.t("Ninguna app abierta ocupa mucho.", "No open app takes much.")
            color: cartilla.tenue
        }

        ListView {
            id: abiertas
            y: 19
            width: parent.width
            height: 150
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            model: parent.apps || []
            delegate: Item {
                id: app
                required property var modelData
                readonly property bool segura: cartilla.seguro === modelData.clave
                width: abiertas.width
                height: 27
                Kirigami.Icon { width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter; source: app.modelData.icono }
                Renglon {
                    x: 24
                    width: parent.width - 24 - lado.width - 6
                    anchors.verticalCenter: parent.verticalCenter
                    text: app.modelData.nombre
                }
                Row {
                    id: lado
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 6
                    Renglon { anchors.verticalCenter: parent.verticalCenter; text: cartilla.ocupa(app.modelData.bytes); font.weight: Font.Bold }
                    Impreso {
                        texto: app.segura ? Estilo.t("¿Seguro?", "Sure?") : Estilo.t("Cerrar", "Close")
                        dice: texto + " " + app.modelData.nombre
                        onPulsado: {
                            if (app.segura) {
                                cartilla.seguro = "";
                                cartilla.cerrarApp(app.modelData.clave);
                            } else {
                                cartilla.seguro = app.modelData.clave;
                                olvidar.restart();
                            }
                        }
                    }
                }
            }
        }

        Renglon {
            y: 172
            width: parent.width
            visible: abiertas.count > 0
            text: Estilo.t("Si tienen algo sin guardar, te preguntan.", "If they have unsaved work, they ask you.")
            color: cartilla.tenue
            font.pixelSize: 11
        }
    }
}
