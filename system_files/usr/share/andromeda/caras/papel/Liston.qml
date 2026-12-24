/*
    El listón que marca la hoja. Al jalarlo sale una tarjeta para elegir el papel, la letra y qué
    se apaga al entrar a Papel.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: liston

    property real u: 1
    property var ajustes: ({})
    property bool abierto: false

    signal cambio(var cambios)
    signal cerrado()

    width: 30 * u
    height: 104 * u
    z: 5

    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: Estilo.t("Cómo es la hoja", "How the sheet looks")
    Accessible.onPressAction: abrir()
    Keys.onSpacePressed: abrir()
    Keys.onReturnPressed: abrir()

    function abrir() {
        abierto = !abierto;
        if (abierto) {
            tarjeta.forceActiveFocus();
        } else {
            cerrado();
        }
    }

    // Seda: hilos a lo largo, la luz que la dobla y la punta en cola de golondrina.
    Canvas {
        id: seda
        width: parent.width
        height: (liston.abierto ? 118 : toque.containsMouse || liston.activeFocus ? 112 : 104) * liston.u
        Behavior on height { NumberAnimation { duration: 170; easing.type: Easing.OutBack } }
        onHeightChanged: requestPaint()
        onPaint: {
            const c = getContext("2d"), w = width, h = height;
            c.reset();
            c.beginPath();
            c.moveTo(0, 0);
            c.lineTo(w, 0);
            c.lineTo(w, h);
            c.lineTo(w / 2, h - w * 0.42);
            c.lineTo(0, h);
            c.closePath();
            const g = c.createLinearGradient(0, 0, w, 0);
            g.addColorStop(0, "#3d2494");
            g.addColorStop(0.28, "#7a55e0");
            g.addColorStop(0.5, "#5a37bd");
            g.addColorStop(0.8, "#6c46d4");
            g.addColorStop(1, "#331c80");
            c.fillStyle = g;
            c.fill();
            c.save();
            c.clip();
            for (let x = 0.5; x < w; x += 1.6) {
                c.fillStyle = Math.round(x / 1.6) % 2 ? "rgba(255,255,255,.07)" : "rgba(0,0,0,.10)";
                c.fillRect(x, 0, 0.8, h);
            }
            const s = c.createLinearGradient(0, 0, 0, 26 * liston.u);
            s.addColorStop(0, "rgba(10,2,30,.62)");
            s.addColorStop(1, "rgba(10,2,30,0)");
            c.fillStyle = s;
            c.fillRect(0, 0, w, h);
            c.restore();
        }
    }
    Rectangle { visible: liston.activeFocus; anchors.fill: seda; anchors.margins: -4; color: "transparent"; border.width: 2; border.color: "#8b5cf6"; radius: 4 }

    MouseArea {
        id: toque
        anchors.fill: seda
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: liston.abrir()
    }

    // Tocar fuera la guarda.
    MouseArea {
        visible: liston.abierto
        parent: liston.abierto ? liston.Window.contentItem : liston
        anchors.fill: parent
        z: 90
        onPressed: (r) => {
            const p = mapToItem(tarjeta, r.x, r.y);
            r.accepted = !tarjeta.contains(p);
            if (r.accepted) {
                liston.abrir();
            }
        }
        propagateComposedEvents: true
    }

    FocusScope {
        id: tarjeta
        parent: liston.abierto ? liston.Window.contentItem : liston
        z: 91
        width: 326 * liston.u
        height: lista.height + 46 * liston.u
        readonly property point donde: {
            liston.abierto;
            const p = liston.mapToItem(null, 0, 0);
            return Qt.point(Math.min(p.x + 6 * liston.u, (liston.Window.width || 0) - width - 16), Math.max(p.y, 0) + 126 * liston.u);
        }
        x: donde.x - 120 * liston.u
        y: donde.y
        visible: opacity > 0.01
        opacity: liston.abierto ? 1 : 0
        transform: Translate { y: liston.abierto ? 0 : -14 * liston.u; Behavior on y { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } } }
        Behavior on opacity { NumberAnimation { duration: 160 } }
        Keys.onEscapePressed: liston.abrir()

        BorderImage { anchors.fill: parent; anchors.margins: -64; source: "imagenes/sombra.webp"; border { left: 80; right: 80; top: 80; bottom: 80 } }
        Image { anchors.fill: parent; source: "imagenes/papel-crema.webp"; fillMode: Image.Tile }

        component Titulito: Text {
            color: "#5a3a1c"
            font.family: "Newsreader"
            font.italic: true
            font.pixelSize: Math.round(16 * liston.u)
            textFormat: Text.PlainText
        }

        // Una casilla que se palomea con lápiz.
        component Casilla: Item {
            id: casilla
            property string dice: ""
            property bool puesta: false
            signal tocada()
            width: lista.width
            height: Math.max(30 * liston.u, 26)
            activeFocusOnTab: true
            Accessible.role: Accessible.CheckBox
            Accessible.name: dice
            Accessible.checked: puesta
            Accessible.onPressAction: tocada()
            Keys.onSpacePressed: tocada()
            Rectangle {
                id: cuadro
                width: 17 * liston.u
                height: width
                anchors.verticalCenter: parent.verticalCenter
                color: Qt.rgba(1, 1, 1, 0.35)
                border.width: 1.4
                border.color: casilla.activeFocus ? "#6d3aa8" : "#5a3a1c"
                rotation: -1.5
            }
            Text {
                visible: casilla.puesta
                anchors.centerIn: cuadro
                anchors.verticalCenterOffset: -3 * liston.u
                anchors.horizontalCenterOffset: 3 * liston.u
                text: "✓"
                color: "#4b2ba8"
                font.pixelSize: Math.round(26 * liston.u)
                font.family: "Reenie Beanie"
                font.bold: true
            }
            Text {
                anchors.left: cuadro.right
                anchors.leftMargin: 11 * liston.u
                anchors.verticalCenter: parent.verticalCenter
                text: casilla.dice
                color: "#2a1c10"
                font.family: "Newsreader"
                font.pixelSize: Math.round(17.5 * liston.u)
                textFormat: Text.PlainText
            }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: casilla.tocada() }
        }

        Column {
            id: lista
            x: 24 * liston.u
            y: 22 * liston.u
            width: parent.width - 2 * x
            spacing: 6 * liston.u

            Titulito { text: Estilo.t("El papel", "The paper") }
            Row {
                spacing: 10 * liston.u
                Repeater {
                    model: [["blanca", Estilo.t("Blanco", "White")], ["crema", Estilo.t("Crema", "Cream")], ["noche", Estilo.t("Noche", "Night")]]
                    Item {
                        id: muestra
                        required property var modelData
                        readonly property bool puesta: (liston.ajustes.hoja || "blanca") === modelData[0]
                        width: (lista.width - 20 * liston.u) / 3
                        height: 54 * liston.u
                        activeFocusOnTab: true
                        Accessible.role: Accessible.RadioButton
                        Accessible.name: modelData[1]
                        Accessible.checked: puesta
                        Keys.onSpacePressed: liston.cambio({ hoja: modelData[0] })
                        Image { anchors.fill: parent; source: "imagenes/papel-" + muestra.modelData[0] + ".webp"; fillMode: Image.Tile }
                        Rectangle { anchors.fill: parent; color: "transparent"; border.width: muestra.puesta || muestra.activeFocus ? 2.5 : 1; border.color: muestra.puesta || muestra.activeFocus ? "#6d3aa8" : Qt.rgba(0.35, 0.22, 0.10, 0.5) }
                        Text { anchors.centerIn: parent; text: muestra.modelData[1]; color: muestra.modelData[0] === "noche" ? "#e9e4d4" : "#2a231c"; font.family: "Newsreader"; font.pixelSize: Math.round(15.5 * liston.u) }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: liston.cambio({ hoja: muestra.modelData[0] }) }
                    }
                }
            }
            Item { width: 1; height: 4 * liston.u }

            Titulito { text: Estilo.t("La letra", "The lettering") }
            Row {
                spacing: 10 * liston.u
                Repeater {
                    model: [["maquina", Estilo.t("Máquina", "Typed"), "Courier Prime"], ["libro", Estilo.t("Libro", "Book"), "Newsreader"], ["mano", Estilo.t("A mano", "By hand"), "Kalam"]]
                    Item {
                        id: tipo
                        required property var modelData
                        readonly property bool puesta: (liston.ajustes.letra || "maquina") === modelData[0]
                        width: (lista.width - 20 * liston.u) / 3
                        height: 34 * liston.u
                        activeFocusOnTab: true
                        Accessible.role: Accessible.RadioButton
                        Accessible.name: modelData[1]
                        Accessible.checked: puesta
                        Keys.onSpacePressed: liston.cambio({ letra: modelData[0] })
                        Text { anchors.centerIn: parent; text: tipo.modelData[1]; color: "#2a1c10"; opacity: tipo.puesta ? 1 : 0.72; font.family: tipo.modelData[2]; font.pixelSize: Math.round(16.5 * liston.u) }
                        Rectangle { visible: tipo.puesta || tipo.activeFocus; anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter; width: parent.width * 0.86; height: 2.5; radius: 1; color: "#6d3aa8"; rotation: -0.8 }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: liston.cambio({ letra: tipo.modelData[0] }) }
                    }
                }
            }
            Casilla { dice: Estilo.t("Que suenen las teclas", "Let the keys clack"); puesta: liston.ajustes.teclas === true; onTocada: liston.cambio({ teclas: !puesta }) }
            Item { width: 1; height: 2 * liston.u }

            Titulito { text: Estilo.t("Mientras escribes", "While you write") }
            Casilla { dice: Estilo.t("Sin avisos", "No notifications"); puesta: liston.ajustes.avisos === false; onTocada: liston.cambio({ avisos: puesta }) }
            Casilla { dice: Estilo.t("Sin internet", "No internet"); puesta: liston.ajustes.internet === "no"; onTocada: liston.cambio({ internet: puesta ? "normal" : "no" }) }
            Casilla { dice: Estilo.t("Ahorrar energía", "Save power"); puesta: liston.ajustes.energia === "ahorro"; onTocada: liston.cambio({ energia: puesta ? "equilibrada" : "ahorro" }) }
        }
    }
}
