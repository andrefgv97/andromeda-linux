/*
    La repisa: tus cubos, de pie sobre dos tablas de nogal colgadas en el espacio. Se gira el que se quiera, y con un
    clic baja al centro. El primero es el de siempre; los otros cinco se agregan vacíos.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import "giro.js" as Giro

Item {
    id: repisa

    property real u: 1
    property var cubos: []
    property int caben: 6
    property int cual: 0                         // el señalado
    property int volando: -1                     // a ese lo dibuja el Cubo grande
    property var objeto: null
    property bool parada: false
    property bool quieto: false
    property bool seguro: false                  // ya preguntó si se quita
    property bool crecio: false                  // acaba de pedir uno más
    readonly property int columnas: parada ? 2 : 3
    readonly property int filas: parada ? 3 : 2
    readonly property real tabla: Math.min(width * (parada ? 0.94 : 0.88), 1720 * u)
    readonly property real celda: tabla / columnas
    readonly property real lado: Math.min(celda * 0.40, height * (parada ? 0.130 : 0.205))
    readonly property real paso: height * (parada ? 0.285 : 0.405)
    readonly property real k: 0.70 * lado / 168  // de lo que mide la imagen de la tabla a lo que mide aquí
    readonly property var suyo: cubos[cual] || null
    signal escoger(int i)
    signal agregar()
    signal quitar(int i)
    signal bautizar(int i, string nombre)
    signal golpe(real fuerza)
    signal volver()

    // El centro del cubo que va en ese lugar.
    function lugar(i) {
        return Qt.point((width - tabla) / 2 + celda * (i % columnas + 0.5), height * (parada ? 0.165 : 0.275) + paso * Math.floor(i / columnas));
    }
    function frenteDe(i) {
        const c = losCubos.itemAt(i);
        return c ? c.frente : 0;
    }
    // Deja de pie, sin que se vea, al que acaba de subir: con la misma cara al frente que traía.
    function poner(i, cara) {
        const c = losCubos.itemAt(i);
        if (c) {
            c.angulo = c.va = Giro.anguloDe(cara);
        }
    }
    function mover(dx, dy) {
        const n = cual + dx + dy * columnas;
        if (n >= 0 && n < cubos.length) {
            cual = n;
        }
    }
    // La primera vez pregunta; la segunda lo quita, con sus escritorios. Con la tecla sostenida no se vale.
    property double pregunto: 0
    function tirar() {
        if (cual < 1 || cual >= cubos.length || (seguro && Date.now() - pregunto < 700)) {
            return;
        }
        if (!seguro) {
            seguro = true;
            pregunto = Date.now();
            return;
        }
        const este = cual;
        crecio = seguro = false;
        cual = este - 1;
        quitar(este);
    }
    onCualChanged: seguro = false
    onVisibleChanged: seguro = false

    // ── Las tablas, y los cables de los que cuelgan ──
    Repeater {
        model: 2
        Rectangle {
            required property int index
            x: (repisa.width - repisa.tabla) / 2 + (index ? repisa.tabla - 34 * repisa.u : 30 * repisa.u)
            y: -2
            width: Math.max(3, 4 * repisa.u)
            height: repisa.lugar(0).y + repisa.paso * (repisa.filas - 1) + repisa.lado * 0.36
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "#3d2608" }
                GradientStop { position: 0.35; color: "#f2cf83" }
                GradientStop { position: 0.6; color: "#a8712a" }
                GradientStop { position: 1; color: "#2a1804" }
            }
        }
    }
    Repeater {
        model: repisa.filas
        Item {
            id: una
            required property int index
            readonly property real piso: repisa.lugar(index * repisa.columnas).y + repisa.lado * 0.80
            x: (repisa.width - repisa.tabla) / 2
            y: piso - 168 * repisa.k
            width: repisa.tabla
            height: 320 * repisa.k
            Image { anchors.fill: parent; source: "imagenes/repisa.webp"; mipmap: true; fillMode: Image.Stretch }
            Repeater {
                model: 2
                Rectangle {
                    // El tornillo que aprieta el cable.
                    required property int index
                    width: 17 * repisa.u
                    height: width * 0.62
                    radius: height / 2
                    x: (index ? repisa.tabla - 34 * repisa.u : 30 * repisa.u) + 2 * repisa.u - width / 2
                    y: 14 * repisa.k
                    border { width: 1; color: "#241404" }
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: "#7a4d16" }
                        GradientStop { position: 0.35; color: "#ffe2a0" }
                        GradientStop { position: 1; color: "#59340b" }
                    }
                }
            }
        }
    }

    // ── Los cubos ──
    Repeater {
        id: losCubos
        model: 6                                 // lugares fijos: al agregar uno, los demás ni se enteran
        Item {
            id: puesto
            required property int index
            readonly property var cubo: repisa.cubos[index] || null
            readonly property string deQuien: cubo ? cubo.id : ""
            readonly property bool esta: index === repisa.cual
            readonly property var luz: cubo ? cubo.caras[frente].luz : "#8b5cf6"
            readonly property var delLado: cubo ? cubo.caras[Giro.caraDePie(angulo - Math.PI / 2)].luz : "#8b5cf6"
            readonly property alias frente: cuerpo.frente
            property real angulo: 0
            property real va: 0                  // a dónde llega cuando lo sueltan
            property real w: 0
            property real cae: 0

            visible: cubo !== null
            x: repisa.lugar(index).x - width / 2
            y: repisa.lugar(index).y - height / 2
            width: repisa.lado * 1.9
            height: repisa.lado * 1.7

            onDeQuienChanged: {
                angulo = va = w = 0;
                // El recién agregado cae del cielo. Los de siempre ya estaban cuando la repisa se asoma.
                if (index > 0 && index === repisa.cubos.length - 1 && repisa.crecio && repisa.opacity > 0.9 && !repisa.quieto) {
                    baja.start();
                }
            }
            SequentialAnimation {
                id: baja
                PropertyAction { target: puesto; property: "cae"; value: -repisa.lado * 1.3 }
                NumberAnimation { target: puesto; property: "cae"; to: 0; duration: 340; easing.type: Easing.InQuad }
                ScriptAction { script: repisa.golpe(0.5) }
                NumberAnimation { target: puesto; property: "cae"; to: -repisa.lado * 0.10; duration: 110; easing.type: Easing.OutQuad }
                NumberAnimation { target: puesto; property: "cae"; to: 0; duration: 110; easing.type: Easing.InQuad }
                ScriptAction { script: repisa.golpe(0.22) }
            }
            FrameAnimation {
                running: puesto.visible && repisa.visible && !toque.pressed && (Math.abs(puesto.angulo - puesto.va) > 0.0005 || Math.abs(puesto.w) > 0.001)
                onTriggered: {
                    // El mismo resorte que el grande.
                    for (let r = Math.min(0.12, frameTime); r > 0; r -= 1 / 120) {
                        const h = Math.min(r, 1 / 120);
                        puesto.w = (puesto.w + (puesto.va - puesto.angulo) * 62 * h) * Math.exp(-11.6 * h);
                        puesto.angulo += puesto.w * h;
                    }
                }
            }

            ShaderEffect {
                // Su huella en el barniz.
                readonly property real lado: repisa.lado
                readonly property vector2d medida: Qt.vector2d(width, height)
                readonly property vector2d centro: Qt.vector2d(width / 2, height - repisa.lado * 0.80)
                readonly property vector4d ab: Qt.vector4d(cuerpo.pisa[0][0], cuerpo.pisa[0][1], cuerpo.pisa[1][0], cuerpo.pisa[1][1])
                readonly property vector4d cd: Qt.vector4d(cuerpo.pisa[2][0], cuerpo.pisa[2][1], cuerpo.pisa[3][0], cuerpo.pisa[3][1])
                readonly property vector4d luzA: suya(puesto.luz)
                readonly property vector4d luzB: suya(puesto.delLado)
                function suya(c) {
                    const q = Qt.color(c), f = (1 + 0.6 * cuerpo.late) * Math.max(0, 1 + puesto.cae / repisa.lado);
                    return Qt.vector4d(q.r * f, q.g * f, q.b * f, 1);
                }
                x: parent.width / 2 - width / 2
                y: parent.height / 2 + repisa.lado * 0.80 - 168 * repisa.k
                width: repisa.celda * 0.98
                height: 168 * repisa.k
                opacity: repisa.volando === puesto.index ? 0 : 1
                vertexShader: "sombras/pasa.vert.qsb"
                fragmentShader: "sombras/huella.frag.qsb"
            }
            Solo {
                id: cuerpo
                anchors.centerIn: parent
                anchors.verticalCenterOffset: puesto.cae
                visible: repisa.volando !== puesto.index
                caras: puesto.cubo ? puesto.cubo.caras : []
                objeto: repisa.objeto
                lado: repisa.lado
                alta: repisa.height
                angulo: puesto.angulo
                fino: repisa.objeto ? repisa.objeto.fino * Math.max(0.5, repisa.objeto.nitidez) : 1
                late: toque.containsMouse || puesto.esta ? 0.32 : 0
                Behavior on late { NumberAnimation { duration: 200 } }
            }
            MouseArea {
                id: toque
                property real ax: 0
                property real anduvo: 0
                property real antes: 0
                anchors.fill: parent
                hoverEnabled: true
                preventStealing: true
                cursorShape: pressed && anduvo > 6 ? Qt.ClosedHandCursor : Qt.PointingHandCursor
                Accessible.role: Accessible.Button
                Accessible.name: puesto.cubo ? puesto.cubo.nombre : ""
                Accessible.onPressAction: repisa.escoger(puesto.index)
                onContainsMouseChanged: if (containsMouse) repisa.cual = puesto.index
                onPressed: (m) => { ax = m.x; anduvo = 0; antes = Date.now(); puesto.w = 0; }
                onPressAndHold: { repisa.cual = puesto.index; anduvo = Math.max(anduvo, 7); }    // con el dedo: señalarlo sin entrar
                onPositionChanged: (m) => {
                    if (!pressed) {
                        return;
                    }
                    const da = (m.x - ax) / (repisa.lado * 0.62), ahora = Date.now(), dt = Math.max(8, ahora - antes) / 1000;
                    anduvo += Math.abs(m.x - ax);
                    ax = m.x;
                    antes = ahora;
                    puesto.angulo += da;
                    puesto.w += (Math.max(-12, Math.min(12, da / dt)) - puesto.w) * 0.6;
                }
                onReleased: {
                    if (anduvo <= 6) {
                        puesto.va = Math.round(puesto.angulo / (Math.PI / 2)) * Math.PI / 2;
                        repisa.escoger(puesto.index);
                        return;
                    }
                    if (Date.now() - antes > 90) {
                        puesto.w = 0;
                    }
                    puesto.va = Math.round((puesto.angulo + puesto.w * 0.21) / (Math.PI / 2)) * Math.PI / 2;
                }
            }

            // Quitarlo: en su esquina; al preguntar se cambia de lugar, para que dos clics seguidos no alcancen.
            Tecla {
                readonly property int llenas: puesto.cubo ? puesto.cubo.caras.filter((c) => c.id !== "").length : 0
                readonly property bool pregunta: puesto.esta && repisa.seguro
                visible: puesto.esta && puesto.index > 0 && repisa.volando < 0
                x: pregunta ? (parent.width - width) / 2 : parent.width / 2 + repisa.lado * 0.58
                y: parent.height / 2 - repisa.lado * (pregunta ? 0.16 : 0.68) - height / 2
                u: repisa.u * 0.82
                icono: "tirar"
                texto: !pregunta ? "" : llenas === 0 ? efecto.t("Sí, quitarlo", "Yes, remove it")
                     : llenas === 1 ? efecto.t("Sí, quitarlo con su escritorio", "Yes, remove it and its desktop")
                     : efecto.t("Sí, quitarlo con sus %1 escritorios", "Yes, remove it and its %1 desktops").arg(llenas)
                color: pregunta ? "#ff5470" : "#8b5cf6"
                escogida: pregunta
                Accessible.name: pregunta ? texto : efecto.t("Quitar este cubo", "Remove this cube")
                onTocada: repisa.tirar()
            }

            // Su placa, atornillada al canto.
            Image {
                id: placa
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height / 2 + repisa.lado * 0.80 + 37 * repisa.k - height / 2
                width: Math.min(repisa.celda * 0.52, 250 * repisa.u)
                height: Math.max(30, 58 * repisa.k)
                source: "imagenes/placa.webp"
                mipmap: true
                TextInput {
                    id: nombre
                    anchors { fill: parent; leftMargin: parent.width * 0.16; rightMargin: parent.width * 0.16 }
                    horizontalAlignment: TextInput.AlignHCenter
                    verticalAlignment: TextInput.AlignVCenter
                    text: puesto.cubo ? puesto.cubo.nombre : ""
                    maximumLength: 18
                    clip: true
                    selectByMouse: true
                    color: "#2a1804"
                    selectionColor: "#5a3a10"
                    selectedTextColor: "#ffe9bd"
                    Accessible.name: efecto.t("Nombre del cubo", "Name of the cube")
                    // Un nombre largo se graba más chico: siempre cabe entero en la placa.
                    font { family: "Tomorrow"; bold: true; pixelSize: Math.max(9, Math.floor(alto * Math.min(1, (width - 6) / Math.max(1, metro.width)))) }
                    readonly property int alto: Math.max(12, Math.round(placa.height * 0.40))
                    TextMetrics { id: metro; text: nombre.text; font { family: "Tomorrow"; bold: true; pixelSize: nombre.alto } }
                    onActiveFocusChanged: if (activeFocus) { repisa.cual = puesto.index; selectAll(); } else { deselect(); }
                    function listo() { repisa.bautizar(puesto.index, text); repisa.forceActiveFocus(); }
                    Keys.onReturnPressed: listo()
                    Keys.onEnterPressed: listo()
                    Keys.onEscapePressed: { text = Qt.binding(() => puesto.cubo ? puesto.cubo.nombre : ""); repisa.forceActiveFocus(); }
                }
            }
        }
    }

    // ── El lugar del que sigue ──
    Item {
        visible: repisa.cubos.length > 0 && repisa.cubos.length < repisa.caben
        x: repisa.lugar(repisa.cubos.length).x - width / 2
        y: repisa.lugar(repisa.cubos.length).y - height / 2
        width: repisa.lado * 1.7
        height: repisa.lado * 1.7
        Solo {
            anchors.centerIn: parent
            opacity: agrega.encima ? 0.42 : 0.17
            caras: [0, 1, 2, 3, 4, 5].map((i) => ({ id: "", vacia: true, luz: "#8f86b8", moldura: 0 }))
            objeto: repisa.objeto
            lado: repisa.lado
            alta: repisa.height
            Behavior on opacity { NumberAnimation { duration: 180 } }
        }
        Tecla {
            id: agrega
            anchors.centerIn: parent
            u: repisa.u * 0.92
            icono: "mas"
            texto: efecto.t("Agregar un cubo", "Add a cube")
            color: "#8b5cf6"
            onTocada: { repisa.crecio = true; repisa.agregar(); }
        }
    }

    Tecla {
        x: 26 * repisa.u
        y: 26 * repisa.u
        u: repisa.u
        icono: "volver"
        color: "#8b5cf6"
        Accessible.name: efecto.t("Volver al Cubo", "Back to the Cube")
        onTocada: repisa.volver()
    }

    // ── De quién es ──
    Text {
        anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: (repisa.parada ? 40 : 34) * repisa.u }
        text: efecto.t("Mis cubos", "My cubes")
        color: "#ffffff"
        style: Text.Raised
        styleColor: Qt.rgba(0, 0, 0, 0.6)
        font { family: "Syncopate"; pixelSize: Math.round(27 * repisa.u); bold: true }
    }
    Row {
        id: pie
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 26 * repisa.u }
        spacing: 22 * repisa.u
        Text {
            anchors.verticalCenter: parent.verticalCenter
            width: Math.min(implicitWidth, repisa.width * 0.62)
            elide: Text.ElideRight
            textFormat: Text.PlainText
            text: {
                const llenas = repisa.suyo ? repisa.suyo.caras.filter((c) => c.id !== "").map((c) => c.nombre) : [];
                return llenas.length ? llenas.join("   ·   ") : efecto.t("Vacío: sus seis caras te esperan.", "Empty: its six faces await you.");
            }
            color: "#ddd4f4"
            font { family: "Tomorrow"; pixelSize: Math.max(14, Math.round(18 * repisa.u)) }
        }
    }
}
