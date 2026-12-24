/*
    Una tele en grande, para jugar en ella, para el menú de la sala o mientras se abre un juego.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

FocusScope {
    id: grande

    property real u: 1
    property bool quieto: false
    property bool tubo: true
    property bool activa: true                   // la ventana está al frente
    property var suena: ({})
    property string modo: ""                     // «juego», «menu», «abre» o nada
    property var canal: ({})
    property var opciones: []                    // las del menú: { dice, valor, hacer, cambiar }
    property int cual: 0
    property string titulo: ""
    property var records: ({})
    property var nace: null                      // de qué tele sale: { x, y, ancho }
    property var eco: () => false                // ¿es lo mismo que ya llegó del control? (ver main.qml)

    readonly property bool abierta: modo !== ""
    readonly property bool jugando: modo === "juego"
    readonly property real e: Math.min((width - 372 * u) / 4.25, (height - 40 * u) / 3.0)

    signal cerrar()

    // ── Lo que se aprieta ────────────────────────────────────────────────────
    property var aprieta: ({ x: 160, y: 130, ab: false, toca: false, a: false, dir: null })
    property var lleva: ({})                     // las direcciones que siguen apretadas
    property bool conPuntero: false
    readonly property string manejo: jugando ? canal.manejo || "" : ""

    function direccion(nombre, si) {
        const hacia = { arriba: [0, -1], abajo: [0, 1], izquierda: [-1, 0], derecha: [1, 0] }[nombre];
        lleva[nombre] = si;
        if (jugando) {
            if (si && manejo === "cruz") {
                aprieta.dir = hacia;
            } else if (si && manejo === "punta") {
                conPuntero = true;
            }
        } else if (modo === "menu" && si) {
            const o = opciones[cual];
            if (hacia[1]) {
                cual = (cual + hacia[1] + opciones.length) % opciones.length;
                suena.nota(880, { v: 0.03, d: 0.09 });
            } else if (o && o.cambiar) {
                o.cambiar(hacia[0]);
                suena.nota(1175, { v: 0.03, d: 0.09 });
            }
        }
    }

    // El botón principal: A en el control, Espacio o Entrar en el teclado.
    function boton(si) {
        if (modo === "menu") {
            const o = opciones[cual];
            if (si && o) {
                suena.nota(1568, { v: 0.04, d: 0.16 });
                (o.hacer || o.cambiar)(1);
            }
        } else if (jugando) {
            if (manejo === "punta") {
                conPuntero = true;
                aprieta.toca = aprieta.toca || (si && !aprieta.ab);
                aprieta.ab = si;
            } else if (si) {
                aprieta.a = true;
            }
        }
    }

    function otroBoton() {
        if (jugando) {
            aprieta.a = true;
        }
    }

    onModoChanged: {
        aprieta = { x: 160, y: 130, ab: false, toca: false, a: false, dir: null };
        lleva = {};
        conPuntero = false;
        cual = 0;
        if (modo) {
            forceActiveFocus();
        }
    }

    Keys.onPressed: (t) => {
        const hacia = { [Qt.Key_Up]: "arriba", [Qt.Key_Down]: "abajo", [Qt.Key_Left]: "izquierda", [Qt.Key_Right]: "derecha", [Qt.Key_W]: "arriba", [Qt.Key_S]: "abajo", [Qt.Key_A]: "izquierda", [Qt.Key_D]: "derecha" }[t.key];
        const entra = t.key === Qt.Key_Space || t.key === Qt.Key_Return || t.key === Qt.Key_Enter;
        if ((hacia || entra) && !t.isAutoRepeat && eco(hacia || "a", "teclado")) {
            t.accepted = true;
            return;
        }
        if (hacia && (!t.isAutoRepeat || modo === "menu")) {
            direccion(hacia, true);
        } else if (!t.isAutoRepeat && entra) {
            boton(true);
        } else if (!t.isAutoRepeat && (t.key === Qt.Key_X || t.key === Qt.Key_Tab)) {
            otroBoton();
        } else if (!hacia) {
            return;
        }
        t.accepted = true;
    }
    Keys.onReleased: (t) => {
        const hacia = { [Qt.Key_Up]: "arriba", [Qt.Key_Down]: "abajo", [Qt.Key_Left]: "izquierda", [Qt.Key_Right]: "derecha", [Qt.Key_W]: "arriba", [Qt.Key_S]: "abajo", [Qt.Key_A]: "izquierda", [Qt.Key_D]: "derecha" }[t.key];
        if (hacia && !t.isAutoRepeat) {
            direccion(hacia, false);
            t.accepted = true;
        } else if (!t.isAutoRepeat && (t.key === Qt.Key_Space || t.key === Qt.Key_Return || t.key === Qt.Key_Enter)) {
            boton(false);
            t.accepted = true;
        }
    }

    property real tiempo: 0
    FrameAnimation {
        running: grande.abierta && grande.activa
        onTriggered: {
            if (!grande.quieto) {
                grande.tiempo += frameTime;
            }
            if (!grande.jugando) {
                return;
            }
            const dt = Math.min(0.05, frameTime), v = 190 * dt, l = grande.lleva, e = grande.aprieta;
            if (grande.manejo === "punta") {
                e.x = Math.max(4, Math.min(316, e.x + ((l.derecha ? 1 : 0) - (l.izquierda ? 1 : 0)) * v));
                e.y = Math.max(4, Math.min(236, e.y + ((l.abajo ? 1 : 0) - (l.arriba ? 1 : 0)) * v));
            }
            lienzo.avanzar(dt);
            e.toca = e.a = false;
            e.dir = null;
        }
    }

    // ── La sala, a oscuras ───────────────────────────────────────────────────
    visible: noche.opacity > 0
    Rectangle {
        id: noche
        anchors.fill: parent
        color: "#07040b"
        opacity: grande.abierta ? 0.88 : 0
        Behavior on opacity { enabled: !grande.quieto; NumberAnimation { duration: 240 } }
    }
    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.AllButtons
        onClicked: grande.cerrar()
        onWheel: () => {}
    }

    Item {
        id: mueble
        width: 4 * grande.e
        height: 2.84 * grande.e
        x: grande.width - width - 0.32 * grande.e - 16 * grande.u
        y: (grande.height - height) / 2 - 0.04 * grande.e
        opacity: grande.abierta ? 1 : 0
        Behavior on opacity { enabled: !grande.quieto; NumberAnimation { duration: 180 } }

        // Al abrirse, crece desde la tele que se tocó.
        property real va: grande.abierta ? 1 : 0
        Behavior on va { enabled: !grande.quieto; NumberAnimation { duration: 380; easing.type: Easing.OutCubic } }
        readonly property real chica: grande.nace ? grande.nace.ancho / width : 0.4
        scale: chica + (1 - chica) * va
        transform: Translate {
            x: grande.nace ? (grande.nace.x - mueble.x - mueble.width / 2) * (1 - mueble.va) : 0
            y: grande.nace ? (grande.nace.y - mueble.y - mueble.height / 2) * (1 - mueble.va) : 0
        }

        ShaderEffect {
            anchors.centerIn: parent
            width: parent.width * 1.7
            height: parent.height * 1.8
            property color color: grande.modo === "menu" ? "#4a63ff" : grande.canal.luz || "#a9bfff"
            property real fuerza: 0.55
            fragmentShader: "sombras/luz.frag.qsb"
        }
        MouseArea { anchors.fill: parent }

        Tubo {
            id: pantalla
            x: (2 - 0.47 - 1.225) * grande.e
            y: (1.42 - 0.02 - 0.940) * grande.e
            width: 2.45 * grande.e
            height: 1.88 * grande.e
            viejo: grande.tubo
            tiempo: grande.tiempo
            quieto: grande.quieto
            encendida: grande.abierta
            brillo: 1.10
            puntos: 240
            nieve: cambio.running ? 1 : grande.modo === "abre" ? 0.62 : 0

            Item {
                anchors.fill: parent
                clip: true
                Rectangle { anchors.fill: parent; visible: grande.modo !== "abre"; color: grande.modo === "menu" ? "#1522a8" : "#08070d" }
                Lienzo {
                    id: lienzo
                    visible: grande.jugando
                    solo: 0
                    cual: grande.jugando ? grande.canal.id : ""
                    suena: grande.suena
                    aprieta: grande.aprieta
                    width: 640
                    height: 480
                    transformOrigin: Item.TopLeft
                    transform: Scale { xScale: pantalla.width / 640; yScale: pantalla.height / 480 }
                    onVisibleChanged: if (visible) { cambio.restart(); }
                }
                // El puntero que se mueve con las flechas o el control.
                Item {
                    id: puntero
                    visible: grande.jugando && grande.conPuntero && grande.manejo === "punta"
                    FrameAnimation { running: puntero.visible; onTriggered: { puntero.x = grande.aprieta.x / 320 * pantalla.width; puntero.y = grande.aprieta.y / 240 * pantalla.height; } }
                    Rectangle { x: -width / 2; y: -height / 2; width: 22 * grande.u; height: width; radius: width / 2; color: "transparent"; border.width: 2.5 * grande.u; border.color: "#ffffff" }
                    Rectangle { x: -width / 2; y: -height / 2; width: 5 * grande.u; height: width; radius: width / 2; color: "#ffffff" }
                }

                // El menú, como los que traían las teles.
                Column {
                    id: menu
                    visible: grande.modo === "menu"
                    readonly property real renglon: Math.min(pantalla.height * 0.105, pantalla.height * 0.70 / Math.max(1, grande.opciones.length))
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: pantalla.height * 0.09
                    width: pantalla.width * 0.82
                    Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: grande.titulo.toUpperCase(); color: "#fff36b"; font.family: "VT323"; font.pixelSize: Math.round(pantalla.height * 0.115); elide: Text.ElideRight }
                    Item { width: 1; height: pantalla.height * 0.03 }
                    Repeater {
                        model: grande.opciones
                        Rectangle {
                            id: renglon
                            required property var modelData
                            required property int index
                            readonly property bool puesto: grande.cual === index
                            width: menu.width
                            height: menu.renglon
                            color: puesto ? "#ffffff" : "transparent"
                            Accessible.role: Accessible.MenuItem
                            Accessible.name: modelData.dice + (modelData.valor ? ": " + modelData.valor() : "")
                            Accessible.focused: puesto
                            Accessible.onPressAction: (modelData.hacer || modelData.cambiar)(1)
                            Text { x: menu.width * 0.03; width: menu.width * 0.94 - (vale.visible ? vale.implicitWidth + menu.width * 0.04 : 0); anchors.verticalCenter: parent.verticalCenter; text: renglon.modelData.dice.toUpperCase(); color: renglon.puesto ? "#1522a8" : "#ffffff"; font.family: "VT323"; font.pixelSize: Math.round(menu.renglon * 0.82); elide: Text.ElideRight }
                            Text { id: vale; anchors.right: parent.right; anchors.rightMargin: menu.width * 0.03; anchors.verticalCenter: parent.verticalCenter; visible: renglon.modelData.valor !== undefined; text: renglon.modelData.valor ? (renglon.puesto && renglon.modelData.varios ? "‹ " : "") + renglon.modelData.valor().toUpperCase() + (renglon.puesto && renglon.modelData.varios ? " ›" : "") : ""; color: renglon.puesto ? "#1522a8" : "#7dfcff"; font.family: "VT323"; font.pixelSize: Math.round(menu.renglon * 0.82) }
                        }
                    }
                }

                Column {
                    visible: grande.modo === "abre"
                    anchors.centerIn: parent
                    width: parent.width * 0.86
                    Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: Estilo.t("SINTONIZANDO", "TUNING IN"); color: "#ffffff"; style: Text.Outline; styleColor: "#000000"; font.family: "VT323"; font.pixelSize: Math.round(pantalla.height * 0.12) }
                    Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; text: (grande.canal.nombre || "").toUpperCase(); color: "#8dffb0"; style: Text.Outline; styleColor: "#000000"; font.family: "VT323"; font.pixelSize: Math.round(pantalla.height * 0.15) }
                }
            }
        }
        // Al cambiar de canal, un instante de nieve.
        Timer { id: cambio; interval: grande.quieto ? 1 : 260 }

        MouseArea {
            x: pantalla.x
            y: pantalla.y
            width: pantalla.width
            height: pantalla.height
            hoverEnabled: true
            enabled: grande.abierta
            cursorShape: grande.modo === "menu" ? Qt.PointingHandCursor : Qt.CrossCursor
            // El vidrio es panzón: lo que se toca no está justo detrás del dedo (es la cuenta de pantalla.frag).
            function enLaImagen(r) {
                const x = r.x / width * 2 - 1, y = r.y / height * 2 - 1, d = grande.tubo ? x * x + y * y : 0;
                return { x: (x * (1 + 0.055 * d) + 1) / 2, y: (y * (1 + 0.060 * d) + 1) / 2 };
            }
            function mueve(r) {
                const en = enLaImagen(r);
                if (grande.modo === "menu") {
                    const n = Math.floor((en.y * height - menu.y - menu.childrenRect.height + menu.renglon * grande.opciones.length) / menu.renglon);
                    if (n >= 0 && n < grande.opciones.length) {
                        grande.cual = n;
                        return true;
                    }
                    return false;
                }
                grande.aprieta.x = Math.max(0, Math.min(320, en.x * 320));
                grande.aprieta.y = Math.max(0, Math.min(240, en.y * 240));
                return true;
            }
            // Al abrirse el menú, el ratón ya puede estar encima de un renglón: solo cuenta si se mueve.
            property point estaba: Qt.point(-1, -1)
            onPositionChanged: (r) => {
                const p = mapToItem(null, r.x, r.y), seMovio = estaba.x >= 0 && Math.abs(p.x - estaba.x) + Math.abs(p.y - estaba.y) > 2;
                if (estaba.x < 0 || seMovio) {
                    estaba = Qt.point(p.x, p.y);
                }
                if (seMovio || pressed) {
                    mueve(r);
                    grande.conPuntero = false;
                }
            }
            onEnabledChanged: estaba = Qt.point(-1, -1)
            onPressed: (r) => {
                if (mueve(r)) {
                    if (grande.modo === "menu") {
                        grande.boton(true);
                    } else if (grande.jugando) {
                        grande.aprieta.toca = grande.aprieta.ab = true;
                    }
                }
            }
            onReleased: grande.aprieta.ab = false
            onCanceled: grande.aprieta.ab = false
        }

        Image {
            width: 5.4 * grande.e
            height: 3.7 * grande.e
            x: -0.4 * grande.e
            y: parent.height / 2 - 1.55 * grande.e
            source: "imagenes/tele-grande.webp"
            mipmap: true
        }
        // El botón A de los que lo piden, en la rejilla de la bocina.
        Item {
            visible: grande.jugando && grande.canal.id === "automata"
            width: 0.44 * grande.e
            height: width
            x: (2 + 1.44) * grande.e - width / 2
            y: (1.42 + 0.62) * grande.e - height / 2
            Rectangle { anchors.fill: parent; radius: width / 2; color: "#7d1420" }
            Rectangle { anchors.fill: parent; anchors.bottomMargin: toqueA.pressed ? 0 : 0.03 * grande.e; radius: width / 2; gradient: Gradient { GradientStop { position: 0; color: "#ff5a6e" } GradientStop { position: 1; color: "#c4243a" } }
                Text { anchors.centerIn: parent; text: "A"; color: "#ffffff"; font.family: "Bungee"; font.pixelSize: Math.round(parent.width * 0.46) } }
            MouseArea { id: toqueA; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onPressed: grande.otroBoton() }
        }
    }

    // ── A un lado: qué es y cómo se juega ────────────────────────────────────
    Column {
        x: 40 * grande.u
        y: mueble.y + 0.10 * grande.e
        width: mueble.x - 0.10 * grande.e - x
        spacing: 13 * grande.u
        opacity: grande.abierta ? 1 : 0
        Behavior on opacity { enabled: !grande.quieto; NumberAnimation { duration: 260 } }
        Text {
            width: parent.width
            text: (grande.modo === "menu" ? grande.titulo : grande.canal.nombre) || ""
            color: "#ffe9ec"
            font.family: "Bungee"
            font.pixelSize: Math.round(27 * grande.u)
            lineHeight: 0.96
            wrapMode: Text.Wrap
            textFormat: Text.PlainText
        }
        Text {
            width: parent.width
            visible: text !== ""
            text: grande.jugando ? grande.canal.dice || "" : grande.modo === "abre" ? Estilo.t("Al cerrarlo, vuelves aquí.", "When you close it, you are back here.") + (String(grande.canal.id).startsWith("steam:") ? Estilo.t(" La primera vez del día, Steam puede tardar un poco.", " The first time each day, Steam may take a little while.") : "") : ""
            color: "#c9bcc6"
            font.family: "B612"
            font.pixelSize: Math.round(16 * grande.u)
            lineHeight: 1.16
            wrapMode: Text.Wrap
        }
        Text {
            width: parent.width
            visible: grande.jugando && (grande.records[grande.canal.id] || 0) > 0
            text: Estilo.t("Tu récord: %1", "Your best: %1").arg(grande.records[grande.canal.id] || 0)
            color: "#ffd98a"
            font.family: "B612"
            font.weight: Font.Bold
            font.pixelSize: Math.round(16 * grande.u)
        }
        Text {
            width: parent.width
            text: grande.modo === "menu" ? Estilo.t("Flechas y Entrar, o el control.", "Arrows and Enter, or the gamepad.") : !grande.jugando ? "" : ({
                boton: Estilo.t("Espacio, clic o A.", "Space, click or A."),
                cruz: Estilo.t("Flechas o la cruz del control.", "Arrows or the D-pad."),
                punta: Estilo.t("Con el ratón. O con flechas y Espacio, o con el control.", "With the mouse. Or arrows and Space, or the gamepad.") + (grande.canal.id === "automata" ? Estilo.t(" Botón A: tecla X.", " A button: X key.") : "")
            })[grande.manejo] || ""
            color: "#93879a"
            font.family: "B612"
            font.pixelSize: Math.round(14 * grande.u)
            lineHeight: 1.14
            wrapMode: Text.Wrap
        }
        Item { width: 1; height: 4 * grande.u }
        Plaquita {
            u: grande.u * 1.15
            dice: Estilo.t("Volver a las teles", "Back to the TVs")
            scale: toqueVolver.containsMouse ? 1.03 : 1
            Accessible.role: Accessible.Button
            Accessible.name: dice
            Accessible.onPressAction: grande.cerrar()
            MouseArea { id: toqueVolver; anchors.fill: parent; anchors.margins: -6; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: grande.cerrar() }
        }
    }
}
