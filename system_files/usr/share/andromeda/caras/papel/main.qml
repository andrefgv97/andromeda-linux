/*
    Papel, la cara 5 del Cubo: una mesa, una hoja y un café. No hay nada más.

    Al entrar se apagan los avisos y el internet, y el equipo ahorra energía (andromeda-cubo.service).
    Las hojas son archivos .txt en Documentos/Hojas y se guardan solas. Al margen, con lápiz, van las
    sílabas y las rimas de cada verso (metrica.js). La taza es un reloj sin números.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtMultimedia
import QtQuick
import QtQuick.Window
import org.andromeda.cara
import org.andromeda.estilo
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.mpris as Mpris
import org.kde.plasma.workspace.dbus as DBus
import "../comun"
import "metrica.js" as Metrica

Window {
    id: raiz

    readonly property real u: Math.max(0.7, Math.min(width / 1600, height / 900))
    readonly property bool quieto: Kirigami.Units.longDuration < 1      // sin animaciones, como se eligió en Preferencias
    readonly property var a: servicio.ajustes
    readonly property string papel: a.hoja || "blanca"
    readonly property bool noche: papel === "noche"
    readonly property color tinta: noche ? "#e9e4d4" : "#2a231c"
    readonly property color grafito: noche ? "#a9a7b8" : "#77736e"
    readonly property bool contar: a.contar !== false
    readonly property var letra: ({ maquina: ["Courier Prime", 20], libro: ["Newsreader", 23], mano: ["Kalam", 22] })[a.letra || "maquina"]
    readonly property bool sinInternet: a.internet === "no"

    // La hoja que está en la mesa.
    property string nombre: ""
    property real cuando: 0                      // de cuándo es lo que se leyó, para no pisar otro cambio
    property bool sucia: false                   // hay algo sin guardar
    property bool guardando: false
    property bool saliendo: false
    property string aviso: ""
    property bool mudo: true                     // mientras se pone el texto desde un archivo

    visible: true
    visibility: Window.FullScreen
    width: 1600
    height: 900
    minimumWidth: 640
    minimumHeight: 480
    color: "#1c0f07"
    title: nombre ? nombre + " — " + Estilo.t("Papel", "Paper") : Estilo.t("Papel", "Paper")

    Servicio { id: servicio; cara: "papel"; onFuera: raiz.salir(true) }
    Ritmo { id: ritmo }

    Component.onCompleted: servicio.entrar((d) => {
        if (d.error) {
            decir(Estilo.t("El Cubo no contestó. Tus hojas no se pueden abrir.", "The Cube did not answer. Your sheets cannot be opened."));
            return;
        }
        abrir(a.abierta || "");
        reloj.mirar();
    })

    // ── Las hojas ────────────────────────────────────────────────────────────
    function decir(texto) {
        aviso = texto;
        calla.restart();
    }

    function abrir(cual) {
        if (!cual) {
            poner({ nombre: "", texto: "", cuando: 0 });
            return;
        }
        servicio.pedir(".Papel", "Leer", "(s)", [new DBus.string(cual)], (d) => poner(d.error ? { nombre: "", texto: "", cuando: 0 } : d));
    }

    function poner(d) {
        mudo = true;
        nombre = d.nombre;
        cuando = d.cuando || 0;
        titulo.text = d.nombre;
        texto.text = d.texto || "";
        Cara.renglones(texto.textDocument, 100 * 1.72);
        texto.cursorPosition = texto.length;
        sucia = false;
        mudo = false;
        medir();
        rollo.contentY = 0;
        if (a.abierta !== nombre) {
            servicio.ajustar({ abierta: nombre });
        }
        texto.forceActiveFocus();
    }

    // Guarda y luego hace lo que siga. Una hoja vacía y sin título no se guarda.
    function guardar(despues) {
        guardarPronto.stop();
        if (!sucia || (!nombre && texto.text.trim() === "" && titulo.text.trim() === "")) {
            if (despues) {
                despues();
            }
            return;
        }
        if (guardando) {
            espera.push(despues || null);
            return;
        }
        guardando = true;
        sucia = false;
        const propuesto = nombre || titulo.text.trim();
        servicio.pedir(".Papel", "Guardar", "(ssd)", [new DBus.string(propuesto), new DBus.string(texto.text), new DBus.double(nombre ? cuando : 0)], (d) => {
            guardando = false;
            if (d.error) {
                sucia = true;
                decir(Estilo.t("No pude guardar la hoja: ", "I could not save the sheet: ") + d.error);
            } else {
                if (nombre && d.nombre !== nombre) {
                    decir(Estilo.t("Otro programa cambió esta hoja. La tuya quedó aparte, como «%1».", "Another program changed this sheet. Yours was kept apart, as “%1”.").arg(d.nombre));
                }
                const antes = nombre;
                nombre = d.nombre;
                cuando = d.cuando;
                if (!titulo.activeFocus) {
                    titulo.text = nombre;
                }
                if (antes !== nombre) {
                    servicio.ajustar({ abierta: nombre });
                }
            }
            const siguen = espera;
            espera = [];
            if (sucia && !d.error) {
                guardar(() => siguen.forEach((f) => f && f()));
            } else {
                siguen.forEach((f) => f && f());
            }
            if (despues) {
                despues();
            }
        });
    }

    property var espera: []

    function renombrar() {
        const nuevo = titulo.text.trim();
        if (nuevo === nombre) {
            return;
        }
        if (!nombre) {
            if (nuevo) {
                sucia = true;
                guardar();
            }
            return;
        }
        if (!nuevo) {
            titulo.text = nombre;
            return;
        }
        guardar(() => servicio.pedir(".Papel", "Renombrar", "(ss)", [new DBus.string(nombre), new DBus.string(nuevo)], (d) => {
            if (!d.error && d.nombre) {
                nombre = d.nombre;
                cuando = d.cuando || cuando;
                servicio.ajustar({ abierta: nombre });
            }
            titulo.text = nombre;
        }));
    }

    function verPila() {
        guardar(() => servicio.pedir(".Papel", "Hojas", "", [], (d) => {
            pila.hojas = Array.isArray(d) ? d : [];
            pila.visible = true;
        }));
    }

    function refrescarPila() {
        servicio.pedir(".Papel", "Hojas", "", [], (d) => pila.hojas = Array.isArray(d) ? d : []);
    }

    // «yaFuera»: ya estás en otra cara. Si esta ventana le dijera al Cubo que sales, te sacaría de esa.
    function salir(yaFuera) {
        if (saliendo) {
            return;
        }
        saliendo = true;
        guardar(() => yaFuera === true ? irse() : servicio.salir(irse));
        prisa.start();
    }

    // Al terminar el programa, Qt le pregunta a la ventana si se puede cerrar: ahora sí.
    property bool lista: false

    function alCubo() {
        if (!saliendo) {
            servicio.girar(raiz, salir);
        }
    }

    function irse() {
        lista = true;
        Qt.quit();
    }

    onClosing: (cierre) => {
        if (!lista) {
            cierre.accepted = false;
            salir();
        }
    }

    // La vuelven a abrir desde el menú: ya está al frente, no hay nada más que hacer.
    function llamada(argumento) {
    }

    // ── La medida de los versos ──────────────────────────────────────────────
    property var medidas: []

    function medir() {
        if (!contar) {
            medidas = [];
            return;
        }
        const renglones = texto.text.split("\n"), m = Metrica.medir(renglones), sale = [];
        let desde = 0;
        renglones.forEach((r, i) => {
            if (m[i]) {
                const donde = texto.positionToRectangle(desde);
                sale.push(Object.assign({ y: donde.y, alto: donde.height }, m[i]));
            }
            desde += r.length + 1;
        });
        medidas = sale;
    }

    onContarChanged: medir()
    onLetraChanged: Qt.callLater(() => {
        const donde = texto.cursorPosition;
        Cara.renglones(texto.textDocument, 100 * 1.72);
        texto.cursorPosition = donde;
        medir();
    })
    onUChanged: Qt.callLater(medir)

    // ── Tiempos ──────────────────────────────────────────────────────────────
    Timer { id: guardarPronto; interval: 500; onTriggered: raiz.guardar() }
    Timer { id: medirPronto; interval: 40; onTriggered: raiz.medir() }
    Timer { id: calla; interval: 7000; onTriggered: raiz.aviso = "" }
    // Si el servicio no contesta al salir, no se queda encerrada.
    Timer { id: prisa; interval: 6000; onTriggered: raiz.irse() }

    // El café: 25 minutos. Se recuerda aunque salgas y vuelvas.
    Timer {
        id: reloj
        readonly property real dura: 25 * 60
        property bool acabado: true
        interval: 1000
        repeat: true
        running: true
        triggeredOnStart: false
        onTriggered: mirar()

        function mirar() {
            const servido = Number(raiz.a.cafe || 0), queda = servido > 0 ? 1 - (Date.now() / 1000 - servido) / dura : 0;
            taza.nivel = Math.max(0, Math.min(1, queda));
            if (servido > 0 && queda > 0) {
                acabado = false;
            } else if (servido > 0) {
                const solo = !acabado;                // se acabó mientras escribías
                acabado = true;
                raiz.terminarCafe(solo);
            }
        }
    }

    function hoy() {
        return Qt.formatDate(new Date(), "yyyy-MM-dd");
    }

    readonly property int aros: Array.isArray(a.aros) && a.aros[0] === hoy() ? Number(a.aros[1]) : 0

    function servirCafe() {
        if (taza.nivel > 0) {
            // Un trago largo: se acaba cuatro minutos antes.
            servicio.ajustar({ cafe: Number(a.cafe) - 4 * 60 });
        } else {
            servicio.ajustar({ cafe: Date.now() / 1000 });
        }
        reloj.mirar();
    }

    function terminarCafe(conCampana) {
        servicio.ajustar({ cafe: 0, aros: [hoy(), Math.min(12, aros + 1)] });
        if (conCampana) {
            finCafe.play();
            decir(Estilo.t("Se acabó el café. Estira las piernas.", "The coffee is gone. Stretch your legs."));
        }
    }

    SoundEffect { id: finCafe; source: "sonidos/cafe.wav"; volume: 0.8 }
    SoundEffect { id: campana; source: "sonidos/campana.wav"; volume: 0.8 }
    Repeater {
        id: teclas
        model: 4
        Item {
            id: tecla
            required property int index
            function golpe() { golpeado.play(); }
            SoundEffect { id: golpeado; source: "sonidos/tecla-" + (tecla.index + 1) + ".wav" }
        }
    }

    Mpris.Mpris2Model { id: musica }
    readonly property var cancion: musica.currentPlayer
    readonly property bool suena: cancion !== null && cancion !== undefined && cancion.playbackStatus === Mpris.PlaybackStatus.Playing

    // ── La mesa ──────────────────────────────────────────────────────────────
    Item {
        id: mesa
        anchors.fill: parent
        enabled: !pila.visible

        Image {
            anchors.fill: parent
            source: "imagenes/mesa.webp"
            fillMode: Image.PreserveAspectCrop
            smooth: true
            mipmap: true
        }

        // Un aro por cada café de hoy.
        Repeater {
            model: raiz.aros
            Image {
                required property int index
                readonly property var lugar: [[0.82, 0.80], [0.875, 0.845], [0.775, 0.875], [0.92, 0.77], [0.855, 0.915], [0.745, 0.80], [0.94, 0.88], [0.80, 0.955], [0.89, 0.955], [0.735, 0.93], [0.955, 0.965], [0.84, 0.73]][index]
                width: 172 * raiz.u
                height: width
                x: raiz.width * lugar[0] - width / 2
                y: raiz.height * lugar[1] - height / 2
                rotation: index * 137
                source: "imagenes/aro-" + (index % 3 + 1) + ".webp"
                mipmap: true
            }
        }

        readonly property real ladera: (width - hoja.width) / 2          // lo que queda de mesa a cada lado
        readonly property real k: raiz.u * Math.min(1, ladera / (330 * raiz.u))
        readonly property real izquierda: ladera / 2
        readonly property real derecha: width - ladera / 2

        // Volver: un dado que dice en qué cara estás.
        Objeto {
            id: dado
            u: mesa.k
            conLetrero: encima
            dice: Estilo.t("Volver al Cubo", "Back to the Cube")
            width: 92 * mesa.k
            height: 92 * mesa.k
            x: 34 * raiz.u
            y: 28 * raiz.u
            onTocado: raiz.alCubo()
            Image { width: parent.width * 1.42; height: width; x: -parent.width * 0.075; y: -parent.width * 0.06; source: "imagenes/dado.webp"; mipmap: true }
        }

        // Las hojas: un montoncito, y encima la que está en la mesa.
        Objeto {
            id: monton
            u: mesa.k
            dice: Estilo.t("Mis hojas", "My sheets")
            baja: 14
            width: 132 * mesa.k
            height: 176 * mesa.k
            x: mesa.izquierda - width / 2
            y: raiz.height * 0.355 - height / 2
            onTocado: raiz.verPila()
            Repeater {
                model: [[-5, -4, 2], [4, 5, 0], [-0.8, 0, 0]]
                Item {
                    required property var modelData
                    required property int index
                    width: monton.width
                    height: monton.height
                    x: modelData[1] * mesa.k
                    y: modelData[2] * mesa.k
                    rotation: modelData[0]
                    BorderImage { anchors.fill: parent; anchors.margins: -64 * 0.5; source: "imagenes/sombra.webp"; opacity: 0.75; border { left: 80; right: 80; top: 80; bottom: 80 } }
                    Image { anchors.fill: parent; source: "imagenes/papel-" + raiz.papel + ".webp"; fillMode: Image.Tile; antialiasing: true }
                    Text {
                        visible: parent.index === 2
                        anchors.fill: parent
                        anchors.margins: 14 * mesa.k
                        clip: true
                        text: texto.text || "\n\n—"
                        color: raiz.tinta
                        opacity: 0.8
                        font.family: raiz.letra[0]
                        font.pixelSize: Math.max(3, 6.2 * mesa.k)
                        lineHeight: 1.5
                        wrapMode: Text.Wrap
                        textFormat: Text.PlainText
                    }
                }
            }
        }

        // El lápiz: medir los versos, o no.
        Objeto {
            id: lapiz
            u: mesa.k
            activo: raiz.contar
            dice: raiz.contar ? Estilo.t("Midiendo versos", "Measuring verses (in Spanish)") : Estilo.t("Medir versos", "Measure verses (in Spanish)")
            Accessible.checkable: true
            Accessible.checked: raiz.contar
            width: 236 * mesa.k
            height: 118 * mesa.k
            x: mesa.izquierda - width / 2
            y: raiz.height * 0.655 - height / 2
            onTocado: {
                servicio.ajustar({ contar: !raiz.contar });
                raya.restart();
                texto.forceActiveFocus();
            }
            Image {
                id: palo
                width: 282 * mesa.k
                height: width / 6
                anchors.centerIn: parent
                rotation: -26
                source: "imagenes/lapiz.webp"
                mipmap: true
                SequentialAnimation {
                    id: raya
                    NumberAnimation { target: palo; property: "rotation"; to: -31; duration: 90 }
                    NumberAnimation { target: palo; property: "rotation"; to: -23; duration: 110 }
                    NumberAnimation { target: palo; property: "rotation"; to: -26; duration: 130; easing.type: Easing.OutBack }
                }
            }
        }

        // El cable de red: desconectado, nadie te busca.
        Objeto {
            id: red
            u: mesa.k
            readonly property bool puesta: !raiz.sinInternet
            dice: raiz.sinInternet ? servicio.puesto.internet === false && servicio.listo && !tarda.running ? Estilo.t("El internet sigue encendido", "The internet is still on") : Estilo.t("Sin internet", "No internet") : Estilo.t("Con internet", "Internet on")
            Accessible.checkable: true
            Accessible.checked: puesta
            width: 230 * mesa.k
            height: 96 * mesa.k
            x: mesa.izquierda - width / 2
            y: raiz.height * 0.852 - height / 2
            onTocado: {
                tarda.restart();
                servicio.ajustar({ internet: raiz.sinInternet ? "normal" : "no" });
                texto.forceActiveFocus();
            }
            Timer { id: tarda; interval: 5000; running: true }
            Image {
                // La escala del enchufe y la del cable es la misma: 200 pixeles por unidad.
                readonly property real e: 0.44 * mesa.k
                width: 620 * e
                height: width
                x: (red.puesta ? 78 : 122) * mesa.k - 40 * e
                y: parent.height / 2 - 120 * e
                source: "imagenes/clavija.webp"
                mipmap: true
                Behavior on x { NumberAnimation { duration: 260; easing.type: Easing.InOutCubic } }
            }
            Image {
                readonly property real e: 0.44 * mesa.k
                width: 340 * e
                height: width
                x: 44 * mesa.k - 158 * e
                y: parent.height / 2 - 156 * e
                source: "imagenes/enchufe.webp"
                mipmap: true
            }
        }

        // El café.
        Objeto {
            id: cafe
            u: mesa.k
            readonly property int minutos: Math.ceil(taza.nivel * 25)
            dice: taza.nivel > 0 ? minutos > 1 ? Estilo.t("Quedan %1 minutos", "%1 minutes left").arg(minutos) : Estilo.t("El último trago", "The last sip") : raiz.aros > 0 ? Estilo.t("¿Otro café?", "Another coffee?") : Estilo.t("Café de 25 minutos", "A 25-minute coffee")
            width: 190 * mesa.k
            height: 150 * mesa.k
            x: mesa.derecha - width / 2
            y: raiz.height * 0.165 - height / 2
            onTocado: {
                raiz.servirCafe();
                texto.forceActiveFocus();
            }
            Taza {
                id: taza
                quieta: raiz.quieto
                width: 330 * mesa.k
                height: width
                // El centro de la taza está en 275, 292 de los 760 de la imagen.
                x: parent.width * 0.42 - width * 275 / 760
                y: parent.height / 2 - height * 292 / 760
            }
        }

        // Los audífonos: la música que ya tenías abierta.
        Objeto {
            id: audifonos
            u: mesa.k
            activo: raiz.suena || ritmo.suena
            dice: ritmo.suena ? Estilo.t("Tu ritmo del Estudio", "Your beat from the Studio") : raiz.suena ? raiz.cancion.track || Estilo.t("Sonando", "Playing") : raiz.cancion ? Estilo.t("Ponerle play a tu música", "Play your music") : Estilo.t("Oír tu ritmo del Estudio", "Hear your beat from the Studio")
            baja: 16
            width: 176 * mesa.k
            height: 184 * mesa.k
            x: mesa.derecha - width / 2
            y: raiz.height * 0.525 - height / 2
            onTocado: {
                if (ritmo.suena || !raiz.cancion) {
                    ritmo.tocar(!ritmo.suena);
                } else {
                    raiz.cancion.PlayPause();
                }
                texto.forceActiveFocus();
            }
            Image {
                width: 258 * mesa.k
                height: width
                x: parent.width / 2 - width * 354 / 760
                y: parent.height / 2 - height * 348 / 760
                source: "imagenes/audifonos.webp"
                mipmap: true
                rotation: -7
            }
        }

        // ── La hoja ──────────────────────────────────────────────────────────
        Flickable {
            id: rollo
            anchors.horizontalCenter: parent.horizontalCenter
            width: hoja.width + 140 * raiz.u
            height: parent.height
            contentWidth: width
            contentHeight: hoja.y + hoja.height + 46 * raiz.u
            boundsBehavior: Flickable.StopAtBounds
            interactive: false                    // arrastrar selecciona texto; se mueve con la rueda y con el cursor

            Behavior on contentY { enabled: !raiz.quieto; NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }

            function ir(y) {
                contentY = Math.max(0, Math.min(contentHeight - height, y));
            }

            WheelHandler {
                acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
                onWheel: (r) => rollo.ir(rollo.contentY - (r.pixelDelta.y || r.angleDelta.y))
            }

            Item {
                id: hoja
                x: 70 * raiz.u
                y: 52 * raiz.u
                parent: rollo.contentItem
                width: Math.min(680 * raiz.u, raiz.width * 0.60)
                height: Math.max(raiz.height - y + 40 * raiz.u, texto.y + texto.height + 170 * raiz.u)

                // Las dos de abajo, un poco chuecas.
                Repeater {
                    model: [[0.55, 9, 7], [-0.35, -5, 3]]
                    Item {
                        required property var modelData
                        anchors.fill: parent
                        transform: [Rotation { angle: modelData[0]; origin.x: hoja.width / 2; origin.y: 260 * raiz.u }, Translate { x: modelData[1] * raiz.u; y: modelData[2] * raiz.u }]
                        BorderImage { anchors.fill: parent; anchors.margins: -64; source: "imagenes/sombra.webp"; border { left: 80; right: 80; top: 80; bottom: 80 } }
                        Image { anchors.fill: parent; source: "imagenes/papel-" + raiz.papel + ".webp"; fillMode: Image.Tile; antialiasing: true }
                        Rectangle { anchors.fill: parent; color: Qt.rgba(0.10, 0.04, 0, 0.10); antialiasing: true }
                    }
                }
                BorderImage { anchors.fill: parent; anchors.margins: -64; source: "imagenes/sombra.webp"; border { left: 80; right: 80; top: 80; bottom: 80 } }
                Image { anchors.fill: parent; source: "imagenes/papel-" + raiz.papel + ".webp"; fillMode: Image.Tile }
                // La lámpara está arriba a la izquierda.
                Rectangle {
                    anchors.fill: parent
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0.0; color: Qt.rgba(1, 0.86, 0.60, raiz.noche ? 0.05 : 0.13) }
                        GradientStop { position: 0.45; color: Qt.rgba(1, 0.86, 0.60, 0) }
                        GradientStop { position: 1.0; color: Qt.rgba(0.22, 0.10, 0.02, 0.13) }
                    }
                }

                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.IBeamCursor
                    onPressed: (r) => {
                        const p = mapToItem(texto, r.x, r.y);
                        if (r.y > texto.y - 20 * raiz.u) {
                            texto.forceActiveFocus();
                            texto.cursorPosition = texto.positionAt(p.x, p.y);
                        }
                    }
                }

                TextInput {
                    id: titulo
                    x: 72 * raiz.u
                    y: 54 * raiz.u
                    topPadding: 12 * raiz.u                 // que quepan los acentos de las mayúsculas
                    width: parent.width - 2 * x
                    color: raiz.tinta
                    selectionColor: raiz.noche ? "#5b4bb0" : "#ffe08a"
                    selectedTextColor: raiz.noche ? "#ffffff" : "#1c140c"
                    font.family: "Newsreader"
                    font.weight: Font.DemiBold
                    font.pixelSize: Math.round(34 * raiz.u)
                    selectByMouse: true
                    maximumLength: 80
                    clip: true
                    Accessible.name: Estilo.t("Título", "Title")
                    onEditingFinished: raiz.renombrar()
                    Keys.onReturnPressed: texto.forceActiveFocus()
                    Keys.onEnterPressed: texto.forceActiveFocus()
                    Keys.onDownPressed: texto.forceActiveFocus()
                    KeyNavigation.tab: texto
                    cursorDelegate: Plumilla { tinta: raiz.tinta; dueno: titulo }
                    Text {
                        visible: !parent.text && !parent.preeditText
                        text: Estilo.t("Sin título", "Untitled")
                        topPadding: 12 * raiz.u
                        color: raiz.tinta
                        opacity: 0.34
                        font: parent.font
                    }
                    HoverHandler { cursorShape: Qt.IBeamCursor }
                }

                TextEdit {
                    id: texto
                    x: 72 * raiz.u
                    y: 138 * raiz.u
                    width: parent.width - x - 118 * raiz.u
                    color: raiz.tinta
                    selectionColor: raiz.noche ? "#5b4bb0" : "#ffe08a"
                    selectedTextColor: raiz.noche ? "#ffffff" : "#1c140c"
                    font.family: raiz.letra[0]
                    font.pixelSize: Math.round(raiz.letra[1] * raiz.u)
                    textFormat: TextEdit.PlainText
                    wrapMode: TextEdit.Wrap
                    selectByMouse: true
                    persistentSelection: true
                    Accessible.name: Estilo.t("Tu texto", "Your text")
                    cursorDelegate: Plumilla { tinta: raiz.tinta; dueno: texto }

                    onTextChanged: {
                        if (raiz.mudo) {
                            return;
                        }
                        raiz.sucia = true;
                        guardarPronto.restart();
                        medirPronto.restart();
                    }
                    onWidthChanged: medirPronto.restart()
                    // Que el renglón donde escribes nunca se salga de la vista.
                    onCursorRectangleChanged: {
                        const arriba = hoja.y + y + cursorRectangle.y, abajo = arriba + cursorRectangle.height;
                        if (abajo > rollo.contentY + rollo.height - 130 * raiz.u) {
                            rollo.ir(abajo - rollo.height + 220 * raiz.u);
                        } else if (arriba < rollo.contentY + 40 * raiz.u) {
                            rollo.ir(arriba - 150 * raiz.u);
                        }
                    }
                    Keys.onPressed: (t) => {
                        escondido.restart();
                        if (raiz.a.teclas && (t.text.length > 0 || t.key === Qt.Key_Backspace)) {
                            if (t.key === Qt.Key_Return || t.key === Qt.Key_Enter) {
                                campana.play();
                            }
                            teclas.itemAt(Math.floor(Math.random() * 4)).golpe();
                        }
                        if (t.key === Qt.Key_Up && cursorRectangle.y < 4) {
                            titulo.forceActiveFocus();
                            t.accepted = true;
                        }
                    }
                    Text {
                        visible: texto.length === 0 && !texto.preeditText
                        y: texto.cursorRectangle.y
                        text: Estilo.t("Escribe el primer verso.", "Write the first line.")
                        color: raiz.tinta
                        opacity: 0.36
                        font: texto.font
                    }
                    HoverHandler { cursorShape: escondido.running || !raiz.escribio ? Qt.IBeamCursor : Qt.BlankCursor }
                }

                // Al margen, con lápiz: cuántas sílabas, y con quién rima.
                Repeater {
                    model: raiz.medidas
                    Item {
                        id: nota
                        required property var modelData
                        x: hoja.width - 104 * raiz.u
                        y: texto.y + modelData.y
                        width: 80 * raiz.u
                        height: modelData.alto
                        Text {
                            id: cuantas
                            anchors.right: parent.horizontalCenter
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.verticalCenterOffset: 3 * raiz.u
                            text: nota.modelData.silabas
                            color: raiz.grafito
                            font.family: "Reenie Beanie"
                            font.pixelSize: Math.round(33 * raiz.u)
                            rotation: -4
                        }
                        // El que se sale de la medida queda encerrado en un círculo.
                        Canvas {
                            visible: nota.modelData.raro
                            anchors.centerIn: cuantas
                            width: 46 * raiz.u
                            height: 38 * raiz.u
                            onPaint: {
                                const c = getContext("2d"), w = width, h = height;
                                c.reset();
                                c.strokeStyle = raiz.noche ? "rgba(255,140,120,.8)" : "rgba(179,38,30,.72)";
                                c.lineWidth = 1.5 * raiz.u;
                                c.lineCap = "round";
                                c.beginPath();
                                for (let i = 0; i <= 44; ++i) {
                                    const g = i / 40 * Math.PI * 2 - 2.2, r = 1 - 0.10 * Math.sin(g * 2 + 1) + i * 0.0016;
                                    const px = w / 2 + Math.cos(g) * w * 0.43 * r, py = h / 2 + Math.sin(g) * h * 0.40 * r;
                                    i ? c.lineTo(px, py) : c.moveTo(px, py);
                                }
                                c.stroke();
                            }
                        }
                        Text {
                            anchors.left: parent.horizontalCenter
                            anchors.leftMargin: 12 * raiz.u
                            anchors.verticalCenter: cuantas.verticalCenter
                            text: nota.modelData.letra
                            color: nota.modelData.grupo < 0 ? raiz.grafito : (raiz.noche ? ["#ff8d7e", "#8db8ff", "#7fd99b", "#ffbb74", "#c7a1ff", "#74d6da", "#ff97bf", "#d6d06a"] : ["#b3261e", "#1f56a8", "#23733c", "#a2560b", "#6d3aa8", "#0d7377", "#97295e", "#5b5a14"])[nota.modelData.grupo % 8]
                            font.family: "Reenie Beanie"
                            font.pixelSize: Math.round(33 * raiz.u)
                            rotation: 3
                        }
                    }
                }

                // El listón: cómo es la hoja y qué se apaga al entrar.
                Liston {
                    u: raiz.u
                    x: hoja.width - 64 * raiz.u
                    y: -14 * raiz.u
                    ajustes: raiz.a
                    onCambio: (cambios) => servicio.ajustar(cambios)
                    onCerrado: texto.forceActiveFocus()
                }
            }
        }
    }

    // El puntero se esconde mientras escribes; vuelve con el primer movimiento.
    property bool escribio: false
    Timer { id: escondido; interval: 900; onTriggered: raiz.escribio = true }
    HoverHandler { onPointChanged: raiz.escribio = false }

    Pila {
        id: pila
        anchors.fill: parent
        visible: false
        u: raiz.u
        letra: raiz.letra[0]
        papel: raiz.papel
        tinta: raiz.tinta
        onCerrada: { visible = false; texto.forceActiveFocus(); }
        onNueva: { visible = false; raiz.poner({ nombre: "", texto: "", cuando: 0 }); }
        onElegida: (cual) => { visible = false; raiz.abrir(cual); }
        onTirar: (cual) => servicio.pedir(".Papel", "Tirar", "(s)", [new DBus.string(cual)], (d) => {
            if (d.tirada) {
                if (cual === raiz.nombre) {
                    raiz.poner({ nombre: "", texto: "", cuando: 0 });
                    pila.visible = true;
                }
                raiz.decir(Estilo.t("«%1» está en la papelera.", "“%1” is in the trash.").arg(cual));
            } else {
                raiz.decir(Estilo.t("No la pude tirar.", "I could not bin it."));
            }
            raiz.refrescarPila();
        })
        onALetras: (cual) => servicio.pedir(".Papel", "ALetras", "(s)", [new DBus.string(cual)], (d) => raiz.decir(d.copiada
            ? Estilo.t("«%1» ya está en tus letras: sale en el widget Letra y en el Modo Escenario.", "“%1” is now in your lyrics: the Lyrics widget and Stage Mode can show it.").arg(cual)
            : Estilo.t("No la pude copiar.", "I could not copy it.")))
    }

    // Lo que haya que decir, en un papelito abajo.
    Item {
        id: papelito
        visible: opacity > 0
        opacity: raiz.aviso ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 220 } }
        anchors.horizontalCenter: parent.horizontalCenter
        y: raiz.height - height - 34 * raiz.u
        width: Math.min(raiz.width * 0.8, loQueDice.implicitWidth + 52 * raiz.u)
        height: loQueDice.height + 26 * raiz.u
        rotation: -0.6
        BorderImage { anchors.fill: parent; anchors.margins: -64; source: "imagenes/sombra.webp"; border { left: 80; right: 80; top: 80; bottom: 80 } }
        Image { anchors.fill: parent; source: "imagenes/papel-crema.webp"; fillMode: Image.Tile; antialiasing: true }
        Text {
            id: loQueDice
            property string ultimo: ""
            anchors.centerIn: parent
            width: Math.min(implicitWidth, raiz.width * 0.8 - 52 * raiz.u)
            text: raiz.aviso || ultimo
            onTextChanged: ultimo = text
            color: "#2a231c"
            font.family: "Newsreader"
            font.weight: Font.Medium
            font.pixelSize: Math.round(18 * raiz.u)
            wrapMode: Text.Wrap
            textFormat: Text.PlainText
            Accessible.role: Accessible.AlertMessage
            Accessible.name: text
        }
    }

    Shortcut { sequences: ["Escape"]; onActivated: pila.visible ? pila.cerrada() : raiz.alCubo() }
    Shortcut { sequences: [StandardKey.New]; onActivated: raiz.guardar(() => raiz.poner({ nombre: "", texto: "", cuando: 0 })) }
    Shortcut { sequences: [StandardKey.Open]; onActivated: raiz.verPila() }
    Shortcut { sequences: [StandardKey.Save]; onActivated: raiz.guardar(() => raiz.decir(Estilo.t("Guardada. De todos modos se guarda sola.", "Saved. It saves itself anyway."))) }
}
