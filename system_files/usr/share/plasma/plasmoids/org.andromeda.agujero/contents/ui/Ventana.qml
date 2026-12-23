/*
    La ventana de Agujero Negro: el agujero con su cuenta del día y, a la derecha, la placa de
    meteorito con los controles, en dos caras: qué se traga y qué deja pasar.

    Mientras está abierta, cada nombre que cae llega por el bus de la sesión (andromeda-agujero
    mirar --senales) y suelta un anuncio en la escena. Los nombres no se guardan en ningún lado.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Controls as QQC
import org.kde.kirigami as Kirigami
import org.kde.plasma.workspace.dbus as DBus
import org.andromeda.estilo

Item {
    id: ventana

    required property var agujero
    property bool calma: false
    property int cara: 0                         // 0: qué se traga · 1: qué deja pasar
    property var vistos: []                      // [{ nombre, cual, veces }], el último primero
    property bool mirando: false
    property string porQueNo: ""

    readonly property var estado: agujero.estado
    readonly property bool encendido: agujero.encendido
    readonly property var categorias: [
        { cual: "anuncios", nombre: Estilo.t("Anuncios y rastreadores", "Ads and trackers"), detalle: Estilo.t("Banners, y quien te sigue de sitio en sitio", "Banners, and whoever follows you around") },
        { cual: "malware", nombre: Estilo.t("Virus y estafas", "Viruses and scams"), detalle: Estilo.t("Premios falsos y robo de contraseñas", "Fake prizes and stolen passwords") },
        { cual: "adultos", nombre: Estilo.t("Contenido para adultos", "Adult content"), detalle: Estilo.t("Para un equipo que también usan niños", "For a computer that children use too") },
        { cual: "apuestas", nombre: Estilo.t("Apuestas", "Gambling"), detalle: Estilo.t("Casinos y quinielas en línea", "Online casinos and betting") },
        { cual: "social", nombre: Estilo.t("Redes sociales", "Social networks"), detalle: Estilo.t("Para concentrarte: Instagram, TikTok, X…", "To focus: Instagram, TikTok, X…") }
    ]

    // ── Lo que va cayendo ──
    function caer(nombre, cual) {
        const dibujo = { malware: 4, adultos: 5, apuestas: 6, social: 7 }[cual];
        hoyo.tragar(dibujo !== undefined ? dibujo : Math.floor(Math.random() * 4));
        const lista = vistos.filter((v) => v.nombre !== nombre), antes = vistos.find((v) => v.nombre === nombre);
        lista.unshift({ nombre: nombre, cual: cual, veces: antes ? antes.veces + 1 : 1 });
        vistos = lista.slice(0, 60);
    }

    function mirar() {
        if (mirando || !encendido) {
            return;
        }
        mirando = true;
        ordenes.pedir([agujero.programa, "mirar", "--senales", "--json"], (salida) => {
            mirando = false;                     // terminó: se apagó el agujero, o no se puede
            try {
                porQueNo = JSON.parse(salida).mensaje || "";
            } catch (e) {
                porQueNo = "";
            }
        });
    }
    // Quien no puede ver los nombres, al menos ve caer lo que dice la cuenta.
    property int antes: -1
    Connections {
        target: ventana.agujero
        function onTragadasChanged() {
            const nuevas = Math.min(4, ventana.agujero.tragadas - ventana.antes);
            ventana.antes = ventana.agujero.tragadas;
            for (let i = 0; i < nuevas && !ventana.mirando; ++i) {
                hoyo.tragar(Math.floor(Math.random() * 4));
            }
        }
    }
    onEncendidoChanged: despues.start()
    Component.onCompleted: { antes = agujero.tragadas; mirar(); }
    Timer { id: despues; interval: 900; onTriggered: ventana.mirar() }

    Ordenes { id: ordenes }

    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: "org.andromedalinux.Agujero"
        path: "/org/andromedalinux/Agujero"
        iface: "org.andromedalinux.Agujero"
        function dbusTragado(nombre, cual) {
            ventana.caer(String(nombre), String(cual));
        }
    }

    // ── La escena ──
    readonly property real libre: width - placa.width + 26
    readonly property real masa: ({ suave: 0.90, normal: 1.0, estricta: 1.11 })[estado.nivel] || 1

    Hoyo {
        id: hoyo
        anchors.fill: parent
        encendido: ventana.encendido
        pausado: ventana.agujero.pausado
        brillo: ventana.agujero.brillo
        calma: ventana.calma
        corre: ventana.Window.visibility !== Window.Minimized && ventana.Window.visibility !== Window.Hidden
        cuadros: ventana.Window.active || cayendo ? 30 : 12        // si estás en otra cosa, que no le quite nada
        centro: Qt.point(ventana.libre * 0.505, ventana.height * 0.445)
        escala: Math.min(ventana.libre / 21.8, ventana.height / 21.5) * ventana.masa
        altura: 0.21 + (ventana.calma || !puntero.hovered ? 0 : 0.10 * (puntero.point.position.y / ventana.height - 0.5))
        vuelta: ventana.calma || !puntero.hovered ? 0 : 0.26 * (0.5 - puntero.point.position.x / ventana.width)
        Behavior on escala { enabled: !ventana.calma; NumberAnimation { duration: 1100; easing.type: Easing.InOutCubic } }
        Behavior on altura { SmoothedAnimation { velocity: 0.12; duration: 700 } }
        Behavior on vuelta { SmoothedAnimation { velocity: 0.30; duration: 700 } }
    }
    HoverHandler { id: puntero }

    // Un poco de noche detrás de los números, para que se lean sobre lo que sea.
    Rectangle {
        anchors { left: parent.left; right: placa.left; rightMargin: -60; bottom: parent.bottom }
        height: 250
        gradient: Gradient {
            GradientStop { position: 0; color: "transparent" }
            GradientStop { position: 0.55; color: Qt.rgba(0.02, 0.015, 0.06, 0.55) }
            GradientStop { position: 1; color: Qt.rgba(0.02, 0.015, 0.06, 0.82) }
        }
    }

    // Lo que dejas pasar no cae: da vueltas, como cualquier luna.
    Repeater {
        model: ventana.encendido ? ventana.estado.permitidos.slice(0, 5) : []

        Item {
            id: luna
            required property string modelData
            required property int index
            readonly property real radio: Math.min(11.4, (hoyo.centro.x - 16) / hoyo.escala) - 0.5 * index
            readonly property real angulo: index * 2.2 + 0.4 + hoyo.tiempo * 0.9 / Math.pow(radio, 1.1)
            readonly property real fondo: Math.sin(angulo)
            // Cuando pasa por detrás, el agujero dobla su luz y se ve rodeándolo: lo que se movería
            // en una lente de un solo punto (anillo de Einstein).
            readonly property real lejos: 30 / (30 + radio * fondo)
            readonly property real recto: Math.hypot(Math.cos(angulo), fondo * Math.sin(hoyo.altura)) * radio * lejos
            readonly property real doblado: fondo > 0 ? (1 + Math.sqrt(1 + 8 * radio * fondo * lejos / (recto * recto))) / 2 : 1
            readonly property real px: radio * Math.cos(angulo) * lejos * doblado * hoyo.escala
            readonly property real py: -radio * fondo * Math.sin(hoyo.altura) * lejos * doblado * hoyo.escala
            x: hoyo.centro.x + px * Math.cos(-hoyo.ladeo) - py * Math.sin(-hoyo.ladeo)
            y: hoyo.centro.y + px * Math.sin(-hoyo.ladeo) + py * Math.cos(-hoyo.ladeo)
            opacity: 0.92 - 0.24 * fondo

            Image {
                anchors.centerIn: parent
                width: 18 * (1 - 0.26 * luna.fondo)
                height: width
                source: Qt.resolvedUrl("../images/luna.png")
            }
            Text {
                // El nombre va del lado del agujero: así no se sale ni se mete debajo de la placa.
                x: luna.px < 0 ? 13 : -13 - width
                Behavior on x { NumberAnimation { duration: 700; easing.type: Easing.InOutCubic } }
                anchors.verticalCenter: parent.verticalCenter
                width: Math.min(implicitWidth, 170)
                elide: Text.ElideMiddle
                text: luna.modelData
                color: "#D9F7FF"
                font.family: Estilo.letra
                font.pixelSize: 12
                style: Text.Outline
                styleColor: Qt.rgba(0.02, 0.015, 0.06, 0.55)
            }
        }
    }

    // ── La cuenta del día ──
    Item {
        id: cuenta
        anchors { left: parent.left; leftMargin: 34; right: placa.left; rightMargin: 12; bottom: parent.bottom; bottomMargin: 28 }
        height: 118

        // Dormido: qué hace y cómo despertarlo.
        Column {
            visible: !ventana.encendido
            anchors { left: parent.left; bottom: parent.bottom }
            width: Math.min(parent.width, 590)
            spacing: 10

            Text {
                text: Estilo.t("Dormido", "Asleep")
                color: "#FFFFFF"
                font.family: Estilo.letraTitulos
                font.pixelSize: 26
            }
            Text {
                width: parent.width
                text: Estilo.t("Despierto, contesta que los anuncios y las estafas no existen: en el navegador, las apps, los juegos y la terminal. No le cuenta a nadie qué visitas.",
                               "When awake, it answers that ads and scams do not exist: in the browser, apps, games and the terminal. It tells no one what you visit.")
                color: Qt.rgba(0.91, 0.90, 1, 0.88)
                font.family: Estilo.letra
                font.pixelSize: 14
                lineHeight: 1.15
                wrapMode: Text.WordWrap
            }
            Boton {
                destacado: true
                letra: 15
                implicitHeight: 38
                texto: ventana.agujero.ocupado === "todo" ? Estilo.t("Esperando tu contraseña…", "Waiting for your password…") : Estilo.t("Despertarlo", "Wake it up")
                enabled: ventana.agujero.ocupado === ""
                onClicked: ventana.agujero.encender(true)
            }
        }

        Column {
            id: numeros
            visible: ventana.encendido
            anchors { left: parent.left; bottom: parent.bottom }
            spacing: 2

            Text {
                text: ventana.agujero.pausado ? Estilo.minutos(ventana.agujero.falta) : ventana.agujero.numero(ventana.agujero.tragadas)
                color: "#FFFFFF"
                font.family: Estilo.letraTitulos
                font.pixelSize: 50
            }
            Text {
                readonly property int cada: ventana.agujero.tragadas > 0 ? Math.round(ventana.agujero.preguntas / ventana.agujero.tragadas) : 0
                text: ventana.agujero.pausado ? Estilo.t("en pausa: todo pasa", "paused: everything goes through")
                    : Estilo.t("tragados hoy", "swallowed today") + (cada < 1 || cada > 99 || cuenta.width <= 560 ? ""
                        : cada === 1 ? Estilo.t(" · casi todo lo que se pide", " · almost everything requested")
                        : Estilo.t(" · uno de cada ", " · one in every ") + cada + Estilo.t(" que se piden", " requests"))
                color: Qt.rgba(0.91, 0.90, 1, 0.88)
                font.family: Estilo.letra
                font.pixelSize: 14
            }
            Item { width: 1; height: 6 }
            Boton {
                texto: ventana.agujero.pausado ? Estilo.t("Seguir tragando", "Resume") : Estilo.t("Pausar 5 minutos", "Pause for 5 minutes")
                icono: ventana.agujero.pausado ? "media-playback-start" : "media-playback-pause"
                destacado: ventana.agujero.pausado
                onClicked: ventana.agujero.pausar(!ventana.agujero.pausado)
            }
        }

        Column {
            visible: ventana.encendido && cuenta.width > 440
            anchors { right: parent.right; rightMargin: 26; bottom: parent.bottom }
            width: 214
            spacing: 6

            Text {
                width: parent.width
                horizontalAlignment: Text.AlignRight
                text: {
                    const i = semana.senalado, d = semana.dias[i];
                    if (!d) {
                        return Estilo.t("Los últimos siete días", "The last seven days");
                    }
                    const n = i === semana.dias.length - 1 ? semana.hoy : d[1];
                    return new Date(d[0] + "T12:00:00").toLocaleDateString(Qt.locale(), "dddd") + ": " + ventana.agujero.numero(n);
                }
                color: Qt.rgba(0.91, 0.90, 1, 0.84)
                font.family: Estilo.letra
                font.pixelSize: 12
            }
            Semana {
                id: semana
                width: parent.width
                height: 82
                dias: ventana.estado.semana || []
                hoy: ventana.agujero.tragadas
            }
        }
    }

    // Lo que no salió bien.
    Rectangle {
        anchors { left: parent.left; leftMargin: 30; top: parent.top; topMargin: 26 }
        visible: ventana.agujero.mensaje !== ""
        width: Math.min(aviso.implicitWidth + 32, ventana.libre - 70)
        height: aviso.height + 20
        radius: 12
        color: Qt.rgba(0.16, 0.04, 0.10, 0.88)
        border.width: 1
        border.color: Qt.rgba(0.96, 0.45, 0.62, 0.62)

        Text {
            id: aviso
            anchors.centerIn: parent
            width: Math.min(implicitWidth, ventana.libre - 102)
            text: ventana.agujero.mensaje
            color: "#FFE4EC"
            font.family: Estilo.letra
            font.pixelSize: 13
            wrapMode: Text.WordWrap
            Accessible.role: Accessible.AlertMessage
            Accessible.name: text
        }
    }

    // Si te quedas mirando el agujero, te cuenta de su vecino.
    Text {
        readonly property bool cerca: puntero.hovered && Math.hypot(puntero.point.position.x - hoyo.centro.x, puntero.point.position.y - hoyo.centro.y) < hoyo.escala * 2.7
        onCercaChanged: { espera.stop(); if (cerca) { espera.start(); } else { opacity = 0; } }
        Timer { id: espera; interval: 1400; onTriggered: parent.opacity = 1 }
        x: hoyo.centro.x - width / 2
        y: hoyo.centro.y - height / 2
        width: hoyo.escala * 4.3
        opacity: 0
        text: Estilo.t("El del centro de Andrómeda pesa 140 millones de soles. Este, 5 MB.", "The one at the heart of Andromeda weighs 140 million suns. This one, 5 MB.")
        color: "#F9C9E2"
        font.family: Estilo.letra
        font.pixelSize: 12
        lineHeight: 1.15
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        Behavior on opacity { NumberAnimation { duration: 700 } }
    }

    // ── La placa ──
    Placa {
        id: placa
        anchors { right: parent.right; top: parent.top; bottom: parent.bottom }
        brillo: ventana.encendido ? hoyo.luz * hoyo.prende + 0.25 * hoyo.chispazo : 0
        frio: hoyo.frio
        centro: Qt.point(hoyo.centro.x - x, hoyo.centro.y)
        mira: ventana.calma || !puntero.hovered ? 0.55 : 0.55 + 1.25 * (puntero.point.position.x / ventana.width - 0.5) + 0.7 * (puntero.point.position.y / ventana.height - 0.5)
        Behavior on mira { SmoothedAnimation { velocity: 1.4; duration: 600 } }

        readonly property int orilla: 54

        // El nombre, grabado en su chapa, como en las vitrinas de un museo.
        Chapa {
            x: placa.orilla
            y: 20
            width: pestanas.width - 80
            height: 36
            texto: Estilo.t("Agujero Negro", "Black Hole")
            letra.family: Estilo.letraTitulos
            letra.pixelSize: 19
        }
        Interruptor {
            anchors.right: parent.right
            y: 22
            anchors.rightMargin: 26
            width: 58
            height: 32
            encendido: ventana.encendido
            ocupado: ventana.agujero.ocupado === "todo"
            descripcion: Estilo.t("Agujero Negro en todo el equipo", "Black Hole for the whole computer")
            onCambiado: (valor) => ventana.agujero.encender(valor)

            Rectangle {                          // el corte donde va montado
                z: -1
                anchors.fill: parent
                anchors.margins: -5
                radius: height / 2
                color: Qt.rgba(0.04, 0.03, 0.08, 0.92)
                border.width: 1
                border.color: Qt.rgba(1, 1, 1, 0.28)
            }
        }

        // Las dos caras.
        Row {
            id: pestanas
            x: placa.orilla
            y: 70
            width: placa.width - placa.orilla - 20
            height: 38

            Repeater {
                model: [Estilo.t("Qué se traga", "What it swallows"), Estilo.t("Qué deja pasar", "What it lets through")]

                Item {
                    id: pestana
                    required property string modelData
                    required property int index
                    readonly property bool puesta: ventana.cara === index
                    width: pestanas.width / 2
                    height: pestanas.height
                    activeFocusOnTab: true
                    Accessible.role: Accessible.PageTab
                    Accessible.name: modelData
                    Accessible.selected: puesta
                    Accessible.onPressAction: ventana.cara = index
                    Keys.onSpacePressed: ventana.cara = index
                    Keys.onReturnPressed: ventana.cara = index
                    Keys.onLeftPressed: ventana.cara = 0
                    Keys.onRightPressed: ventana.cara = 1

                    // La que está puesta se hunde; la otra es una tecla de metal.
                    Hueco { anchors.fill: parent; visible: pestana.puesta }
                    Chapa {
                        anchors { fill: parent; margins: 3 }
                        visible: !pestana.puesta
                        texto: pestana.modelData
                        letra.underline: pestana.activeFocus
                    }
                    Text {
                        anchors.centerIn: parent
                        visible: pestana.puesta
                        text: pestana.modelData
                        color: "#FFFFFF"
                        font.family: Estilo.letra
                        font.pixelSize: 15
                        font.weight: Font.Bold
                        font.underline: pestana.activeFocus
                    }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: ventana.cara = pestana.index }
                }
            }
        }

        // ── Qué se traga ──
        Item {
            id: traga
            x: placa.orilla
            y: 114
            width: pestanas.width
            height: parent.height - y - 20
            visible: ventana.cara === 0
            readonly property int fila: Math.max(40, Math.min(50, (height - 298) / 5))

            Hueco {
                id: lista
                width: parent.width
                height: 5 * traga.fila + 20
                relleno: 10

                Column {
                    anchors.fill: parent
                    Repeater {
                        model: ventana.categorias
                        Categoria {
                            required property var modelData
                            width: parent.width
                            height: traga.fila
                            cual: modelData.cual
                            nombre: modelData.nombre
                            detalle: modelData.detalle
                            hoy: ventana.encendido && ventana.estado.por ? ventana.estado.por[modelData.cual] || 0 : 0
                            encendida: ventana.estado.categorias[modelData.cual] === true
                            activa: ventana.encendido
                            opacity: ventana.encendido ? 1 : 0.62
                            onCambiada: (valor) => ventana.agujero.cambiar([modelData.cual, valor ? "on" : "off"])
                        }
                    }
                }
            }

            Hueco {
                id: repisa
                anchors { left: parent.left; right: parent.right; top: lista.bottom; topMargin: 8 }
                height: 152
                relleno: 8

                Pesas {
                    anchors.fill: parent
                    nivel: ventana.estado.nivel
                    activa: ventana.encendido
                    calma: ventana.calma
                    opacity: ventana.encendido ? 1 : 0.62
                    onElegida: (cual) => ventana.agujero.cambiar(["nivel", cual])
                }
            }

            Hueco {
                id: zorro
                anchors { left: parent.left; right: parent.right; top: repisa.bottom; topMargin: 8 }
                height: 110
                relleno: 12

                Kirigami.Icon {
                    id: iconoZorro
                    width: 34
                    height: 34
                    y: 8
                    source: "org.mozilla.firefox"
                    fallback: "internet-web-browser"
                }
                Column {
                    anchors { left: iconoZorro.right; leftMargin: 12; right: enFirefox.left; rightMargin: 12; verticalCenter: iconoZorro.verticalCenter }
                    spacing: 2
                    Text {
                        width: parent.width
                        text: Estilo.t("uBlock Origin en Firefox", "uBlock Origin in Firefox")
                        color: Estilo.texto
                        font.family: Estilo.letra
                        font.pixelSize: 14
                        font.weight: Font.DemiBold
                        elide: Text.ElideRight
                    }
                    Text {
                        width: parent.width
                        text: Estilo.t("Para los que un filtro de nombres no distingue, como los de YouTube.", "For the ones a name filter cannot tell apart, like those on YouTube.")
                        color: Qt.rgba(0.91, 0.90, 1, 0.70)
                        font.family: Estilo.letra
                        font.pixelSize: 11
                        wrapMode: Text.WordWrap
                        maximumLineCount: 2
                        elide: Text.ElideRight
                    }
                }
                Interruptor {
                    id: enFirefox
                    anchors { right: parent.right; verticalCenter: iconoZorro.verticalCenter }
                    width: 46
                    height: 26
                    encendido: ventana.estado.navegador === true
                    ocupado: ventana.agujero.ocupado === "navegador"
                    descripcion: Estilo.t("uBlock Origin en Firefox", "uBlock Origin in Firefox")
                    onCambiado: (valor) => ventana.agujero.navegador(valor)
                }

                Rectangle { y: 53; width: parent.width; height: 1; color: Qt.rgba(0.91, 0.90, 1, 0.10) }
                Text {
                    anchors { left: parent.left; right: parent.right; bottom: parent.bottom; bottomMargin: -2 }
                    text: Estilo.t("El Navegador Phantom va sin bloqueador a propósito: lo haría reconocible.", "Phantom Browser has no blocker on purpose: it would make you recognizable.")
                    color: Qt.rgba(0.91, 0.90, 1, 0.70)
                    font.family: Estilo.letra
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                }
            }
        }

        // ── Qué deja pasar ──
        Item {
            id: pasa
            x: placa.orilla
            y: 114
            width: pestanas.width
            height: parent.height - y - 20
            visible: ventana.cara === 1

            Hueco {
                id: vivo
                width: parent.width
                height: parent.height - orbita.height - 8
                relleno: 14

                Text {
                    id: tituloVivo
                    text: Estilo.t("Lo que se va tragando", "What it is swallowing")
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 14
                    font.weight: Font.DemiBold
                }

                Text {
                    anchors { left: parent.left; right: parent.right; top: tituloVivo.bottom; topMargin: 6 }
                    visible: ventana.vistos.length === 0
                    text: !ventana.encendido ? Estilo.t("Dormido no se traga nada.", "Asleep, it swallows nothing.")
                        : ventana.porQueNo !== "" ? ventana.porQueNo
                        : Estilo.t("Abre una página y mira aquí lo que cae. Los nombres solo se ven con esta ventana abierta: no se guardan.", "Open a page and watch what falls in. Names are only shown while this window is open: they are not kept.")
                    color: Qt.rgba(0.91, 0.90, 1, 0.76)
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    lineHeight: 1.15
                    wrapMode: Text.WordWrap
                }

                ListView {
                    id: nombres
                    anchors { left: parent.left; right: parent.right; top: tituloVivo.bottom; topMargin: 8; bottom: parent.bottom }
                    clip: true
                    model: ventana.vistos
                    boundsBehavior: Flickable.StopAtBounds
                    QQC.ScrollBar.vertical: QQC.ScrollBar { policy: nombres.contentHeight > nombres.height ? QQC.ScrollBar.AsNeeded : QQC.ScrollBar.AlwaysOff }

                    delegate: Item {
                        id: renglon
                        required property var modelData
                        required property int index
                        width: ListView.view.width - 8
                        height: 36

                        Image {
                            width: 20
                            height: 20
                            anchors.verticalCenter: parent.verticalCenter
                            source: Qt.resolvedUrl("../images/tipo-" + renglon.modelData.cual + ".png")
                            mipmap: true
                        }
                        Text {
                            anchors { left: parent.left; leftMargin: 28; right: dejar.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
                            text: renglon.modelData.nombre + (renglon.modelData.veces > 1 ? "  ×" + renglon.modelData.veces : "")
                            color: Estilo.texto
                            font.family: Estilo.letra
                            font.pixelSize: 13
                            elide: Text.ElideMiddle
                        }
                        Boton {
                            id: dejar
                            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                            implicitHeight: 26
                            letra: 12
                            texto: Estilo.t("Dejar pasar", "Let through")
                            descripcion: Estilo.t("Dejar pasar ", "Let through ") + renglon.modelData.nombre
                            onClicked: {
                                ventana.agujero.cambiar(["permitir", renglon.modelData.nombre]);
                                ventana.vistos = ventana.vistos.filter((v) => v.nombre !== renglon.modelData.nombre);
                            }
                        }
                        Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 1; color: Qt.rgba(0.91, 0.90, 1, 0.08) }
                    }
                }
            }

            Hueco {
                id: orbita
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                height: Math.min(292, 164 + Math.min(3, Math.ceil(ventana.estado.permitidos.length / 2)) * 36)
                relleno: 14

                Text {
                    id: tituloOrbita
                    text: Estilo.t("En órbita: esto no se lo traga", "In orbit: these it never swallows")
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 14
                    font.weight: Font.DemiBold
                }

                Flickable {
                    id: sitios
                    anchors { left: parent.left; right: parent.right; top: tituloOrbita.bottom; topMargin: 10; bottom: campo.top; bottomMargin: 8 }
                    contentHeight: flujo.height
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds

                    Flow {
                        id: flujo
                        width: sitios.width
                        spacing: 6

                        Repeater {
                            model: ventana.estado.permitidos

                            Rectangle {
                                id: ficha
                                required property string modelData
                                width: Math.min(flujo.width, rotulo.implicitWidth + 44)
                                height: 30
                                radius: 15
                                color: Qt.rgba(0.13, 0.83, 0.93, 0.13)
                                border.width: 1
                                border.color: Qt.rgba(0.13, 0.83, 0.93, 0.42)

                                Text {
                                    id: rotulo
                                    anchors { left: parent.left; leftMargin: 12; right: quita.left; verticalCenter: parent.verticalCenter }
                                    text: ficha.modelData
                                    color: Estilo.texto
                                    font.family: Estilo.letra
                                    font.pixelSize: 13
                                    elide: Text.ElideMiddle
                                }
                                Boton {
                                    id: quita
                                    anchors { right: parent.right; rightMargin: 3; verticalCenter: parent.verticalCenter }
                                    redondo: true
                                    implicitHeight: 24
                                    icono: "window-close-symbolic"
                                    descripcion: Estilo.t("Ya no dejar pasar ", "Stop letting through ") + ficha.modelData
                                    onClicked: ventana.agujero.cambiar(["quitar", ficha.modelData])
                                }
                            }
                        }
                    }
                }

                Row {
                    id: campo
                    anchors { left: parent.left; right: parent.right; bottom: ayuda.top; bottomMargin: 8 }
                    spacing: 8

                    QQC.TextField {
                        id: sitio
                        width: parent.width - agrega.width - 8
                        height: 34
                        enabled: ventana.encendido
                        placeholderText: Estilo.t("ejemplo.com, o pega la dirección", "example.com, or paste the address")
                        placeholderTextColor: Qt.rgba(0.91, 0.90, 1, 0.60)
                        color: Estilo.texto
                        font.family: Estilo.letra
                        font.pixelSize: 13
                        leftPadding: 12
                        background: Rectangle { radius: 9; color: Qt.rgba(0.91, 0.90, 1, 0.08); border.width: sitio.activeFocus ? 2 : 1; border.color: sitio.activeFocus ? Estilo.cian : Qt.rgba(1, 1, 1, 0.18) }
                        onAccepted: agrega.agregar()
                    }
                    Boton {
                        id: agrega
                        implicitHeight: 34
                        texto: Estilo.t("Dejar pasar", "Let through")
                        enabled: ventana.encendido && sitio.text.trim() !== ""
                        opacity: enabled ? 1 : 0.5
                        function agregar() {
                            if (enabled) {
                                ventana.agujero.cambiar(["permitir", sitio.text.trim()]);
                                sitio.text = "";
                            }
                        }
                        onClicked: agregar()
                    }
                }

                Text {
                    id: ayuda
                    anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                    text: Estilo.t("¿Una página se ve rara? Pausa 5 minutos y recárgala. Si se arregla, deja pasar lo que le falta.", "Does a page look broken? Pause for 5 minutes and reload it. If that fixes it, let through what it is missing.")
                    color: Qt.rgba(0.91, 0.90, 1, 0.72)
                    font.family: Estilo.letra
                    font.pixelSize: 12
                    lineHeight: 1.1
                    wrapMode: Text.WordWrap
                }
            }
        }
    }
}
