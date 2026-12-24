/*
    El taller: la pared de una marquetería, con sus muestras de moldura colgadas, para vestir la cara que miras.
    Cada cambio se ve en el Cubo al momento.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: taller

    property real u: 1
    property var cara: null
    property int lugar: 0
    property var caras: []
    property var retratos: null
    property bool quieto: false
    readonly property color luz: cara ? cara.luz : "#8b5cf6"
    readonly property bool acostado: width > height
    readonly property var luces: ["#8b5cf6", "#7f7bff", "#22d3ee", "#3ddc97", "#ffc857", "#ff9a3d", "#ff5470", "#f472b6", "#f3dcae"]
    readonly property var marcos: [efecto.t("Cristal", "Crystal"), efecto.t("Nogal", "Walnut"), efecto.t("Maple", "Maple"), efecto.t("Ébano", "Ebony"), efecto.t("Cuero", "Leather"),
                                   efecto.t("Latón", "Brass"), efecto.t("Aluminio", "Aluminum"), efecto.t("Esmalte", "Enamel"), efecto.t("Obsidiana", "Obsidian")]
    property bool cambiando: false
    property bool seguro: false
    signal listo()
    signal vestir(var cambios)
    signal ajustar(var cambios)
    signal cambiar(int con)
    signal notas(bool si)
    signal vaciar()
    readonly property bool propia: cara !== null && cara.propia === true

    // Recién estrenada: lo primero es ponerle nombre.
    function nombrar() {
        nombre.text = cara ? cara.nombre : "";
        nombre.forceActiveFocus();
        nombre.selectAll();
    }

    // Un tema o un fondo, en chiquito y enmarcado.
    component Estampa: Item {
        id: estampa
        property string vista: ""
        property string nombre: ""
        property bool puesta: false
        signal tocada()
        implicitHeight: marquito.height + pie.height + 6 * taller.u
        activeFocusOnTab: true
        Accessible.role: Accessible.RadioButton
        Accessible.name: nombre
        Accessible.checked: puesta
        Accessible.onPressAction: tocada()
        Keys.onReturnPressed: tocada()
        Keys.onSpacePressed: tocada()
        Rectangle {
            id: marquito
            width: parent.width
            height: Math.round(width * 0.58)
            radius: 7 * taller.u
            color: "#0c0818"
            border { width: estampa.puesta ? Math.max(2, 3.5 * taller.u) : senala.containsMouse || estampa.activeFocus ? 2 : 1; color: estampa.puesta ? taller.luz : senala.containsMouse || estampa.activeFocus ? "#ffffff" : "#5a4c86" }
            Image {
                anchors { fill: parent; margins: parent.border.width + 1 }
                source: estampa.vista
                sourceSize.width: 320
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
                mipmap: true
            }
            scale: senala.pressed ? 0.96 : 1
            Behavior on scale { NumberAnimation { duration: 90 } }
        }
        Text {
            id: pie
            anchors { top: marquito.bottom; topMargin: 5 * taller.u }
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            text: estampa.nombre
            textFormat: Text.PlainText
            color: estampa.puesta ? "#ffffff" : "#b6abd6"
            font { family: "Tomorrow"; pixelSize: Math.max(12, Math.round(14 * taller.u)); weight: estampa.puesta ? Font.DemiBold : Font.Normal }
        }
        MouseArea { id: senala; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: estampa.tocada() }
    }

    // La primera vez pregunta; la segunda lo hace. Un doble clic no cuenta como un sí.
    property double pregunto: 0
    function siDeVeras(hacer) {
        if (!seguro) {
            seguro = true;
            pregunto = Date.now();
        } else if (Date.now() - pregunto > 700) {
            seguro = false;
            hacer();
        }
    }
    onCaraChanged: {
        seguro = false;
        if (!nombre.activeFocus) {
            nombre.text = cara ? cara.nombre : "";
        }
    }
    onEnabledChanged: {
        cambiando = false;
        seguro = false;
        nombre.text = cara ? cara.nombre : "";
    }

    component Rotulo: Text {
        color: "#c9bfe6"
        style: Text.Raised
        styleColor: Qt.rgba(0, 0, 0, 0.7)
        font { family: "Tomorrow"; pixelSize: Math.max(13, Math.round(16.5 * taller.u)); weight: Font.Medium }
    }

    ShaderEffect {
        readonly property vector2d medida: Qt.vector2d(width, height)
        readonly property vector4d luz: Qt.vector4d(taller.luz.r, taller.luz.g, taller.luz.b, 1)
        readonly property real regla: Math.max(16, 22 * taller.u)
        readonly property real acostada: taller.acostado ? 1 : 0
        anchors.fill: parent
        vertexShader: "sombras/pasa.vert.qsb"
        fragmentShader: "sombras/pano.frag.qsb"
    }
    MouseArea { anchors.fill: parent; onWheel: {} }

    Flickable {
        id: hoja
        anchors { fill: parent; leftMargin: (taller.acostado ? 40 : 58) * taller.u; rightMargin: 34 * taller.u; topMargin: (taller.acostado ? 40 : 0) * taller.u }
        contentHeight: todo.height + 90 * taller.u
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        NumberAnimation { id: hastaAbajo; target: hoja; property: "contentY"; duration: taller.quieto ? 0 : 260; easing.type: Easing.OutCubic }

        Column {
            id: todo
            width: hoja.width
            y: 34 * taller.u
            spacing: 26 * taller.u

            // ── Su placa ──
            Item {
                width: parent.width
                height: Math.max(56, 70 * taller.u)
                Image {
                    id: placa
                    // La moldura de latón de siempre, cortada: de ahí sale la placa.
                    anchors { left: parent.left; right: hecho.left; rightMargin: 20 * taller.u; top: parent.top; bottom: parent.bottom }
                    source: "imagenes/placa.webp"
                    sourceSize.height: 160
                    fillMode: Image.Stretch
                    mipmap: true
                    TextInput {
                        id: nombre
                        anchors { fill: parent; leftMargin: 44 * taller.u; rightMargin: 44 * taller.u }
                        horizontalAlignment: TextInput.AlignHCenter
                        verticalAlignment: TextInput.AlignVCenter
                        maximumLength: 18
                        clip: true
                        color: "#2a1804"
                        selectionColor: "#5a3a10"
                        selectedTextColor: "#ffe9bd"
                        selectByMouse: true
                        Accessible.name: efecto.t("Nombre de la cara", "Name of the face")
                        font { family: taller.cara ? taller.cara.letra : "Tomorrow"; pixelSize: Math.round(30 * taller.u * (taller.cara ? Math.min(1.05, taller.cara.tam) : 1)); bold: true }
                        onTextEdited: escribe.restart()
                        function listo() { escribe.stop(); taller.vestir({ nombre: text }); hoja.forceActiveFocus(); }
                        Keys.onReturnPressed: listo()
                        Keys.onEnterPressed: listo()
                        Keys.onEscapePressed: { text = taller.cara.nombre; hoja.forceActiveFocus(); }
                        Timer { id: escribe; interval: 420; onTriggered: taller.vestir({ nombre: nombre.text }) }
                    }
                }
                Tecla {
                    id: hecho
                    anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                    u: taller.u
                    principal: true
                    icono: "listo"
                    texto: efecto.t("Listo", "Done")
                    color: taller.luz
                    onTocada: taller.listo()
                }
            }

            // ── La luz ──
            Column {
                width: parent.width
                spacing: 6 * taller.u
                Rotulo { text: efecto.t("La luz de sus aristas", "The light of its edges") }
                Grid {
                    id: tubos
                    columns: 3
                    width: parent.width
                    Repeater {
                        model: taller.luces
                        ShaderEffect {
                            id: tubo
                            required property string modelData
                            readonly property color de: modelData
                            readonly property bool puesta: taller.cara !== null && String(taller.cara.luz) === modelData
                            readonly property vector2d medida: Qt.vector2d(width, height)
                            property real prendido: puesta ? 1 : prende.containsMouse || activeFocus ? 0.72 : 0.34
                            readonly property vector4d luz: Qt.vector4d(de.r, de.g, de.b, prendido)
                            readonly property real arcoiris: 0
                            readonly property real grueso: Math.max(5, 6.5 * taller.u)
                            width: tubos.width / 3
                            height: Math.max(40, 44 * taller.u)
                            vertexShader: "sombras/pasa.vert.qsb"
                            fragmentShader: "sombras/tubo.frag.qsb"
                            activeFocusOnTab: true
                            Accessible.role: Accessible.RadioButton
                            Accessible.name: efecto.t("Luz %1", "Light %1").arg(modelData)
                            Accessible.checked: puesta
                            Accessible.onPressAction: taller.vestir({ luz: modelData })
                            Keys.onReturnPressed: taller.vestir({ luz: modelData })
                            Keys.onSpacePressed: taller.vestir({ luz: modelData })
                            Behavior on prendido { enabled: !taller.quieto; NumberAnimation { duration: 160 } }
                            MouseArea { id: prende; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: taller.vestir({ luz: tubo.modelData }) }
                        }
                    }
                }
                ShaderEffect {
                    id: todas
                    readonly property vector2d medida: Qt.vector2d(width, height)
                    readonly property vector4d luz: Qt.vector4d(1, 1, 1, escoge.containsMouse || escoge.pressed ? 1 : 0.62)
                    readonly property real arcoiris: 1
                    readonly property real grueso: Math.max(6, 7.5 * taller.u)
                    width: parent.width
                    height: Math.max(42, 48 * taller.u)
                    vertexShader: "sombras/pasa.vert.qsb"
                    fragmentShader: "sombras/tubo.frag.qsb"
                    function de(x) {
                        const medio = width / 2 - grueso * 2, h = Math.max(0, Math.min(1, (x - width / 2 + medio) / (2 * medio)));
                        // La misma cuenta que hace el dibujo: así escoges la luz que ves.
                        const c = [0, 4, 2].map((n) => Math.max(0, Math.min(1, Math.abs((h * 6 + n) % 6 - 3) - 1)) * 0.62 + 0.38);
                        return "#" + [c[0], c[1] * 0.97, c[2]].map((v) => Math.round(v * 255).toString(16).padStart(2, "0")).join("");
                    }
                    MouseArea {
                        id: escoge
                        anchors.fill: parent
                        hoverEnabled: true
                        preventStealing: true
                        cursorShape: Qt.PointingHandCursor
                        onPressed: (m) => taller.vestir({ luz: todas.de(m.x) })
                        onPositionChanged: (m) => {
                            if (pressed && !espera.running) {
                                taller.vestir({ luz: todas.de(m.x) });
                                espera.start();
                            }
                        }
                        onReleased: (m) => taller.vestir({ luz: todas.de(m.x) })
                        Timer { id: espera; interval: 70 }
                    }
                }
            }

            // ── El marco ──
            Column {
                width: parent.width
                spacing: 10 * taller.u
                Rotulo { text: efecto.t("Su marco", "Its frame") }
                Grid {
                    id: muestras
                    columns: 3
                    width: parent.width
                    rowSpacing: 6 * taller.u
                    Repeater {
                        model: 9
                        Item {
                            id: muestra
                            required property int index
                            readonly property bool puesta: taller.cara !== null && taller.cara.moldura === index
                            width: muestras.width / 3
                            height: 116 * taller.u + letra.height
                            activeFocusOnTab: true
                            Accessible.role: Accessible.RadioButton
                            Accessible.name: taller.marcos[index]
                            Accessible.checked: puesta
                            Accessible.onPressAction: escogida()
                            Keys.onReturnPressed: escogida()
                            Keys.onSpacePressed: escogida()
                            function escogida() { taller.vestir({ marco: efecto.datos.marcos[index] }); }
                            ShaderEffect {
                                readonly property vector2d medida: Qt.vector2d(width, height)
                                readonly property real moldura: muestra.index
                                readonly property real ancho: 33 * taller.u
                                readonly property real orilla: 13 * taller.u
                                property real puesta: muestra.puesta ? 1 : 0
                                readonly property vector4d luz: Qt.vector4d(taller.luz.r, taller.luz.g, taller.luz.b, puesta)
                                property real encima: descuelga.containsMouse || muestra.activeFocus ? 1 : 0
                                readonly property var marcos: molduras
                                readonly property var relieve: susRelieves
                                anchors.horizontalCenter: parent.horizontalCenter
                                width: 146 * taller.u
                                height: 112 * taller.u
                                vertexShader: "sombras/pasa.vert.qsb"
                                fragmentShader: "sombras/muestra.frag.qsb"
                                Behavior on puesta { enabled: !taller.quieto; NumberAnimation { duration: 180 } }
                                Behavior on encima { NumberAnimation { duration: 140 } }
                            }
                            Text {
                                id: letra
                                anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
                                text: taller.marcos[muestra.index]
                                color: muestra.puesta ? "#ffffff" : "#b6abd6"
                                font { family: "Tomorrow"; pixelSize: Math.max(12, Math.round(15 * taller.u)); weight: muestra.puesta ? Font.DemiBold : Font.Normal }
                            }
                            MouseArea { id: descuelga; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: muestra.escogida() }
                        }
                    }
                }
            }

            // ── Solo en las tuyas: su tema y su fondo ──
            Column {
                visible: taller.propia
                width: parent.width
                spacing: 12 * taller.u
                Rotulo { text: efecto.t("Su tema", "Its theme") }
                Grid {
                    id: losTemas
                    width: parent.width
                    columns: 3
                    spacing: 12 * taller.u
                    Repeater {
                        model: taller.propia ? efecto.datos.temas : []
                        Estampa {
                            required property var modelData
                            width: (losTemas.width - 2 * losTemas.spacing) / 3
                            vista: modelData.vista
                            nombre: modelData.nombre
                            puesta: taller.propia && taller.cara.tema === modelData.id
                            onTocada: taller.vestir({ tema: modelData.id })
                        }
                    }
                }
            }
            Column {
                visible: taller.propia
                width: parent.width
                spacing: 12 * taller.u
                Rotulo { text: efecto.t("Su fondo", "Its wallpaper") }
                Grid {
                    id: losFondos
                    width: parent.width
                    columns: 3
                    spacing: 12 * taller.u
                    Repeater {
                        model: taller.propia ? efecto.datos.fondos : []
                        Estampa {
                            required property var modelData
                            width: (losFondos.width - 2 * losFondos.spacing) / 3
                            vista: modelData.vista || (efecto.datos.fondos.find((x) => taller.cara && x.id === "tema:" + taller.cara.tema) || { vista: "" }).vista
                            nombre: modelData.nombre
                            puesta: taller.propia && taller.cara.fondo === modelData.id
                            onTocada: taller.vestir({ fondo: modelData.id })
                        }
                    }
                }
                Text {
                    width: parent.width
                    wrapMode: Text.WordWrap
                    text: efecto.t("O una foto tuya: ya adentro, cámbiale el fondo como en cualquier escritorio, con clic derecho.", "Or a photo of yours: once inside, change its wallpaper as on any desktop, with a right click.")
                    color: "#a79dc8"
                    font { family: "Tomorrow"; pixelSize: Math.max(12, Math.round(14.5 * taller.u)) }
                }
            }

            // ── Al entrar ──
            Column {
                id: alEntrar
                readonly property var c: taller.cara ? taller.cara.condiciones : ({})
                width: parent.width
                spacing: 14 * taller.u
                visible: c.energia !== undefined
                Rotulo { text: efecto.t("Al entrar", "When you enter") }
                Canal {
                    visible: taller.propia
                    width: parent.width
                    u: taller.u
                    luz: taller.luz
                    texto: efecto.t("Recordar sus ventanas", "Remember its windows")
                    detalle: efecto.t("Si apagas el equipo, al volver se abren otra vez donde estaban.", "If you turn off the computer, they open again where they were.")
                    puesto: taller.propia && taller.cara.recuerda === true
                    onTocado: (si) => taller.vestir({ recuerda: si })
                }
                Canal {
                    width: parent.width
                    u: taller.u
                    luz: taller.luz
                    texto: efecto.t("Dejar pasar los avisos", "Let notifications through")
                    detalle: puesto ? "" : efecto.t("Te esperan en el escritorio.", "They wait for you on the desktop.")
                    puesto: alEntrar.c.avisos === true
                    onTocado: (si) => taller.ajustar({ avisos: si })
                }
                Canal {
                    width: parent.width
                    u: taller.u
                    luz: taller.luz
                    texto: efecto.t("Con internet", "With internet")
                    detalle: puesto ? "" : efecto.t("El Wi-Fi sigue conectado: solo tus programas se quedan sin salida.", "Wi-Fi stays connected: only your apps are kept in.")
                    puesto: alEntrar.c.internet === "normal"
                    onTocado: (si) => taller.ajustar({ internet: si ? "normal" : "no" })
                }
                Row {
                    id: energias
                    width: parent.width
                    spacing: 10 * taller.u
                    Repeater {
                        model: [["ahorro", efecto.t("Ahorrar", "Save power")], ["equilibrada", efecto.t("Como siempre", "As usual")], ["toda", efecto.t("Toda la fuerza", "Full power")]]
                        Tecla {
                            required property var modelData
                            u: taller.u * 0.86
                            width: (energias.width - 2 * energias.spacing) / 3
                            texto: modelData[1]
                            color: taller.luz
                            escogida: alEntrar.c.energia === modelData[0]
                            onTocada: taller.ajustar({ energia: modelData[0] })
                        }
                    }
                }
            }

            // ── Su lugar ──
            Column {
                id: suLugar
                width: parent.width
                spacing: 12 * taller.u
                Rotulo { width: parent.width; wrapMode: Text.WordWrap; text: taller.cambiando ? efecto.t("¿Con cuál cambia de lugar?", "Which one does it trade places with?") : efecto.t("Su lugar: es la cara %1, y enfrente está %2", "Its place: it is face %1, across from %2").arg(taller.lugar + 1).arg(taller.caras[5 - taller.lugar] ? taller.caras[5 - taller.lugar].nombre : "") }
                Desdoblado {
                    visible: taller.cambiando
                    u: taller.u * 0.92
                    caras: taller.caras
                    retratos: taller.retratos
                    mirada: taller.lugar
                    onTocada: (i) => { taller.cambiando = false; if (i !== taller.lugar) taller.cambiar(i); }
                }
                Tecla {
                    u: taller.u * 0.9
                    icono: "cambia"
                    texto: taller.cambiando ? efecto.t("Dejarla donde está", "Leave it where it is") : efecto.t("Cambiarla de lugar", "Move it")
                    color: taller.luz
                    onTocada: {
                        taller.cambiando = !taller.cambiando;
                        Qt.callLater(() => {
                            // Que las seis se vean enteras.
                            const hasta = Math.min(hoja.contentHeight - hoja.height, suLugar.y + todo.y + suLugar.height + 24 * taller.u - hoja.height);
                            if (taller.cambiando && hasta > hoja.contentY) {
                                hastaAbajo.to = hasta;
                                hastaAbajo.restart();
                            }
                        });
                    }
                }
            }

            // ── Todo el Cubo ──
            Canal {
                width: parent.width
                u: taller.u
                luz: taller.luz
                texto: efecto.t("Música al girar", "Music when it spins")
                detalle: efecto.t("Cada cara es una nota.", "Each face is a note.")
                puesto: efecto.datos !== null && efecto.datos.notas === true
                onTocado: (si) => taller.notas(si)
            }
            Tecla {
                visible: taller.propia
                u: taller.u * 0.9
                icono: "tirar"
                texto: taller.seguro ? efecto.t("Sí, tirar este escritorio", "Yes, throw this desktop away") : efecto.t("Vaciar esta cara", "Empty this face")
                color: taller.seguro ? "#ff5470" : taller.luz
                escogida: taller.seguro
                onTocada: taller.siDeVeras(() => taller.vaciar())
            }
            Tecla {
                visible: taller.cara !== null && taller.cara.cambiada
                u: taller.u * 0.9
                texto: taller.seguro ? efecto.t("Sí, como venía", "Yes, as it came") : efecto.t("Dejar esta cara como venía", "Put this face back as it came")
                color: taller.luz
                escogida: taller.seguro
                onTocada: taller.siDeVeras(() => {
                    taller.vestir({ nombre: "", luz: "", marco: "" });
                    nombre.text = taller.cara.original;
                })
            }
        }
    }
    Image { id: molduras; visible: false; source: "imagenes/marcos.webp"; mipmap: true }
    Image { id: susRelieves; visible: false; source: "imagenes/marcos-r.webp"; mipmap: true }
}
