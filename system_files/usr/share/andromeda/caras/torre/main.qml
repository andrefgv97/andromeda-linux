/*
    Cabinas, la cara 3 del Cubo: la sala de control de una estación espacial. Tú encargas y tus agentes trabajan,
    cada quien en su cabina. (Por dentro se llama «torre»: empezó como la torre de control de un aeropuerto.)

    Un encargo es una tira de vuelo: sale de la impresora, espera en la bahía y se manda a una cabina. Entonces
    su nave se suelta del muelle y, en cuanto el agente la lee, sale; al entregarla regresa, se acopla y queda
    para que la revises. Allá abajo es la hora que es.

    Lo de las tiras y las cabinas lo lleva andromeda-cubo.service (ver torre.py y encargos.py).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtMultimedia
import QtQuick
import QtQuick.Dialogs
import QtQuick.Window
import org.andromeda.estilo
import org.kde.kirigami as Kirigami
import org.kde.plasma.workspace.dbus as DBus
import "../comun"

Window {
    id: raiz

    readonly property bool quieto: Kirigami.Units.longDuration < 1      // sin animaciones, como se eligió en Preferencias
    readonly property var a: servicio.ajustes
    readonly property var tonos: ({ violeta: "#8B5CF6", cian: "#22D3EE", rosa: "#F472B6", ambar: "#FBBF24", verde: "#34D399", coral: "#FB7162" })
    readonly property var conocidos: ({ "claude-code": "Claude Code", "claude-ai": "Claude", "codex-mcp-client": "Codex", "gemini-cli-mcp-client": "Gemini CLI" })
    readonly property var pinturas: ({ verde: "#6b9a86", azul: "#5f83a6", arena: "#b99d72" })

    property var vista: ({ cabinas: [], tiras: [], pilotos: [], siguiente: 1, examen: { va: false, marcas: [], ultimo: 0, fallo: "" } })
    property bool vio: false
    property bool saliendo: false
    property bool lista: false
    property string dicho: ""
    property string mando: ""                    // la cabina de la que tienes el control
    property var abriendo: ({})
    property string pagina: ""                   // "nueva" o "quien", en el monitor grande
    property var entregada: null
    property var hojeada: null                   // la libreta de tropiezos, abierta
    property var boleta: null                    // la de los exámenes

    readonly property var cabinas: vista.cabinas.map((c) => Object.assign({}, c, { tono: Qt.color(tonos[c.color] || tonos.violeta) }))
    readonly property var grande: cabinas.find((c) => c.nombre === a.grande) || cabinas[0] || null
    readonly property var tiraDe: {
        const de = {};
        for (const e of vista.tiras) {
            if (e.estado === "vuela") {
                de[e.cabina] = e;
            }
        }
        return de;
    }
    readonly property var esperan: vista.tiras.filter((e) => e.estado === "espera")
    readonly property var llegaron: vista.tiras.filter((e) => e.estado === "llego").sort((x, y) => y.llego - x.llego)
    readonly property var destino: cabinas.filter((c) => !tiraDe[c.nombre] && !c.examen).sort((x, y) => (y === grande) - (x === grande))[0] || null      // la grande, si está libre
    readonly property bool alto: cabinas.some((c) => c.estado && c.estado.pausa === "persona")
        && cabinas.every((c) => !c.estado || !c.estado.lista || c.estado.pausa === "persona" || c.estado.control === "persona")

    visible: true
    visibility: Window.FullScreen
    width: 1600
    height: 900
    minimumWidth: 720
    minimumHeight: 480
    color: "#0a0e0d"
    title: Estilo.t("Cabinas", "Booths")

    Servicio { id: servicio; cara: "torre"; onFuera: raiz.salir(true) }

    Component.onCompleted: servicio.entrar((d) => {
        if (d.error) {
            decir(Estilo.t("El Cubo no contestó. Cierra esta ventana y vuelve a abrirla.", "The Cube did not answer. Close this window and open it again."), 9);
        }
        mirar();
    });

    function decir(texto, segundos) {
        dicho = texto;
        calla.interval = (segundos || 5) * 1000;
        calla.restart();
    }
    Timer { id: calla; onTriggered: raiz.dicho = "" }

    // ── Lo que pasa allá afuera ──────────────────────────────────────────────
    function recibir(d) {
        if (!d || d.error || !d.cabinas) {
            return;
        }
        const antes = {}, pedian = {};
        for (const e of vista.tiras) {
            antes[e.numero] = e;
        }
        for (const c of vista.cabinas) {
            pedian[c.nombre] = c.estado && c.estado.mano ? c.estado.mano.numero : 0;
        }
        // La cabina de un examen no te habla a cada encargo: se dice una vez, al final.
        const callan = vista.cabinas.concat(d.cabinas).filter((c) => c.examen).map((c) => c.nombre);
        if (vio && d.examen.ultimo > vista.examen.ultimo) {
            suenaRadio.play();
            if (!boleta) {
                decir(Estilo.t("El examen ya está: %1 de %2 bien. Tócalo en la repisa para verlo.", "The exam is done: %1 of %2 right. Tap it on the sill to see it.").arg(d.examen.marcas.filter((m) => m).length).arg(d.examen.marcas.length), 9);
            }
        } else if (vio && d.examen.fallo && d.examen.fallo !== vista.examen.fallo) {
            suenaFalla.play();
            if (!boleta) {
                decir(d.examen.fallo, 9);
            }
        }
        vista = d;
        for (const e of d.tiras) {
            const era = antes[e.numero];
            if (vio && era && era.estado === "vuela" && e.estado === "llego" && !callan.includes(e.cabina)) {
                const c = cabinas.find((x) => x.nombre === e.cabina);
                decir((e.fallo ? Estilo.t("%1 no llegó: %2", "%1 did not make it: %2") : Estilo.t("%1 terminó: %2", "%1 is done: %2")).arg(c ? c.titulo : e.cabina).arg(e.fallo || e.texto.split("\n")[0]), 9);
                (e.fallo ? suenaFalla : suenaRadio).play();
            }
        }
        for (const c of d.cabinas) {
            if (vio && c.estado && c.estado.mano && c.estado.mano.numero !== pedian[c.nombre] && !c.examen) {
                decir(Estilo.t("%1 levantó la mano: %2", "%1 raised its hand: %2").arg(c.titulo).arg(c.estado.mano.pregunta), 9);
                suenaRadio.play();
            }
        }
        vio = true;
        const quedan = Object.assign({}, abriendo);
        for (const c of d.cabinas) {
            if (c.estado || c.fallo) {
                delete quedan[c.nombre];
            }
        }
        abriendo = quedan;
        refrescarBoleta();                                       // se va llenando mientras la ves
        if (mando && !cabinas.some((c) => c.nombre === mando && c.estado && c.estado.control === "persona") && !tomando.running) {
            mando = "";
        }
    }
    function mirar() {
        servicio.pedir(".Torre", "Mirar", "", [], recibir);
    }
    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: servicio.nombre
        path: "/org/andromedalinux/Cubo"
        iface: servicio.nombre + ".Torre"
        function dbusVista(texto) {
            try {
                raiz.recibir(JSON.parse(String(texto)));
            } catch (e) {
                raiz.mirar();
            }
        }
    }

    function hacer(orden, datos, alTerminar) {
        servicio.pedir(".Torre", "Hacer", "(ss)", [new DBus.string(orden), new DBus.string(JSON.stringify(datos))], (r) => {
            if (r.error) {
                decir(r.mensaje || Estilo.t("Algo no salió bien.", "Something went wrong."), 8);
                suenaFalla.play();
            } else if (alTerminar) {
                alTerminar(r.listo);
            }
            mirar();
        });
    }

    // Una foto de cada pantalla, para cuando no se puede ver en vivo (sin tarjeta gráfica, por ejemplo).
    property var fotos: ({})
    property var tomandoFoto: ({})
    function retratar(nombre) {
        if (tomandoFoto[nombre]) {
            return;
        }
        tomandoFoto[nombre] = true;
        servicio.pedir(".Torre", "Hacer", "(ss)", [new DBus.string("foto"), new DBus.string(JSON.stringify({ cabina: nombre }))], (r) => {
            tomandoFoto[nombre] = false;
            if (r.listo) {
                fotos = Object.assign({}, fotos, { [nombre]: "file://" + r.listo + "?" + Date.now() });
            }
        });
    }

    // ── Lo que haces tú ──────────────────────────────────────────────────────
    function encargar(texto) {
        if (!texto.trim()) {
            return;
        }
        suenaImprime.play();
        hacer("encargar", { texto: texto }, null);
    }
    function mandar(tira, cabina) {
        if (!cabina) {
            decir(cabinas.length ? Estilo.t("Todas tus cabinas están ocupadas. Espera a que una termine.", "All your booths are busy. Wait for one to finish.") : Estilo.t("Primero abre una cabina: ahí trabaja quien haga tu encargo.", "First open a booth: that is where your request gets done."), 7);
            if (!cabinas.length) {
                pagina = "nueva";
            }
            return;
        }
        if (tiraDe[cabina.nombre]) {
            decir(Estilo.t("%1 está con otra cosa.", "%1 is on something else.").arg(cabina.titulo));
            suenaFalla.play();
            return;
        }
        suenaRiel.play();
        if (!cabina.estado) {
            abriendo = Object.assign({}, abriendo, { [cabina.nombre]: true });
        }
        hacer("mandar", { numero: tira.numero, cabina: cabina.nombre }, () => {
            if (!cabina.piloto && !cabina.agente) {
                decir(Estilo.t("%1 todavía no tiene quien la atienda. Toca «Quién atiende».", "%1 has nobody in charge yet. Touch “In charge”.").arg(cabina.titulo), 9);
            }
        });
    }
    function verGrande(nombre) {
        if (mando && mando !== nombre) {
            soltar();
        }
        pagina = "";
        servicio.ajustar({ grande: nombre });
        suenaTecla.play();
    }
    function pausar(cabina) {
        suenaTecla.play();
        if (!cabina.estado) {
            abriendo = Object.assign({}, abriendo, { [cabina.nombre]: true });
            hacer("abrir", { cabina: cabina.nombre }, null);
        } else {
            pantalla.llamar("Pausar", [new DBus.bool(!cabina.estado.pausa)], "(b)");
        }
    }
    function tomar() {
        suenaTecla.play();
        if (mando) {
            soltar();
            return;
        }
        mando = grande.nombre;
        tomando.restart();
        pantalla.llamar("TomarControl", [new DBus.bool(true)], "(b)");
        pantalla.forceActiveFocus();
        decir(Estilo.t("Tu ratón y tu teclado están en %1. Ctrl + Alt + Esc te los devuelve.", "Your mouse and keyboard are in %1. Ctrl + Alt + Esc gives them back.").arg(grande.titulo), 7);
    }
    function soltar() {
        pantalla.llamar("TomarControl", [new DBus.bool(false)], "(b)");
        mando = "";
        decir(Estilo.t("Tu ratón y tu teclado están contigo otra vez.", "Your mouse and keyboard are yours again."));
    }
    Timer { id: tomando; interval: 1500 }
    function frenar() {
        suenaAlto.play();
        const v = !alto;
        hacer("alto", { valor: v }, () => decir(v ? Estilo.t("Todas quietas. Nada se mueve hasta que tú digas.", "Everyone holds. Nothing moves until you say so.") : Estilo.t("Que sigan.", "Carry on.")));
    }
    function hojear() {
        suenaRiel.play();
        hacer("libreta", {}, (d) => hojeada = d);
    }
    function verBoleta() {
        suenaRiel.play();
        hacer("boleta", {}, (d) => boleta = d);
    }
    function refrescarBoleta() {
        if (boleta) {                            // sin «hacer», que al terminar vuelve a mirar, y así sin fin
            servicio.pedir(".Torre", "Hacer", "(ss)", [new DBus.string("boleta"), new DBus.string("{}")], (r) => {
                if (boleta && r.listo) {
                    boleta = r.listo;
                }
            });
        }
    }
    // Si el examen se muere de golpe, nadie avisa: por eso se vuelve a preguntar.
    Timer { interval: 5000; repeat: true; running: raiz.boleta !== null && raiz.boleta.va !== null && !raiz.boleta.va.fallo; onTriggered: raiz.refrescarBoleta() }
    function revisar(tira) {
        suenaRiel.play();
        hacer("entrega", { numero: tira.numero }, (d) => entregada = d);
    }

    // ── Salir ────────────────────────────────────────────────────────────────
    // «yaFuera»: ya estás en otra cara. Si esta ventana le dijera al Cubo que sales, te sacaría de esa.
    function salir(yaFuera) {
        if (saliendo) {
            return;
        }
        saliendo = true;
        prisa.start();
        if (mando) {
            soltar();
        }
        if (yaFuera === true) {
            irse();
        } else {
            servicio.salir(irse);
        }
    }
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
    Timer { id: prisa; interval: 6000; onTriggered: raiz.irse() }

    // La abren desde un aviso: «torre 7» enseña la entrega 7.
    function llamada(argumento) {
        const n = parseInt(argumento, 10);
        if (n > 0) {
            hacer("entrega", { numero: n }, (d) => entregada = d);
        }
    }

    SoundEffect { id: suenaImprime; source: "sonidos/imprime.wav" }
    SoundEffect { id: suenaRiel; source: "sonidos/riel.wav" }
    SoundEffect { id: suenaTecla; source: "sonidos/tecla.wav" }
    SoundEffect { id: suenaAlto; source: "sonidos/alto.wav" }
    SoundEffect { id: suenaRadio; source: "sonidos/radio.wav" }
    SoundEffect { id: suenaFalla; source: "sonidos/falla.wav" }
    SoundEffect { id: suenaAcopla; source: "sonidos/acopla.wav" }
    SoundEffect { id: suenaSello; source: "sonidos/sello.wav" }

    // ── El cuarto ────────────────────────────────────────────────────────────
    // Se mide en sus propias unidades: en una pantalla de 1080 renglones, una es un pixel.
    Item {
        id: cuarto

        readonly property real u: Math.max(0.42, Math.min(raiz.height / 1080, raiz.width / 1700))
        readonly property real fino: u * Screen.devicePixelRatio       // pixeles de la pantalla por unidad
        readonly property real repisa: height - 690
        // En las pantallas muy anchas, el tablero no se estira: se queda al centro.
        readonly property real ancho: Math.min(width, 2140)
        readonly property real iz: (width - ancho) / 2 + 40
        readonly property real de: (width + ancho) / 2 - 40
        readonly property real chicosX: de - 430
        readonly property real centroX: iz + 462 + 34
        readonly property real centroW: chicosX - 34 - centroX
        property real tarda: 0                                           // milisegundos en dibujarse, más o menos
        property real nitidez: 1

        width: raiz.width / u
        height: raiz.height / u
        scale: u
        transformOrigin: Item.TopLeft

        Luz {
            id: laLuz
            repisa: cuarto.repisa
            foco1: Qt.vector4d(cuarto.iz + 250, cuarto.repisa + 250, 460, focos)
            foco2: Qt.vector4d(cuarto.de - 220, cuarto.repisa + 300, 460, focos)
            pantalla: Qt.vector4d(vidrio.enX + vidrio.width / 2, vidrio.enY + vidrio.height / 2, vidrio.width / 2, vidrio.height / 2)
            resplandor: Qt.vector4d(0.40, 0.46, 1.0, raiz.grande && raiz.grande.estado ? 0.20 + 0.75 * (1 - paso(-6, 10, sol)) : 0.05)
        }
        function queHora() {
            const f = new Date();
            laLuz.hora = f.getHours() + f.getMinutes() / 60 + f.getSeconds() / 3600;
        }
        // Cada cinco segundos el planeta gira menos de un pixel: así no se le notan los pasos.
        Timer { interval: cuarto.nitidez < 1 ? 60000 : 5000; repeat: true; running: raiz.visible; triggeredOnStart: true; onTriggered: cuarto.queHora() }

        // Sin tarjeta gráfica, lo de afuera se dibuja con menos detalle antes que ir a tirones, y las luces de
        // las naves acopladas parpadean cada segundo. Los primeros cuadros no cuentan: ahí carga todo.
        Connections {
            target: raiz
            property real empezo: 0
            property int cuadros: 0
            function onAfterAnimating() { empezo = Date.now(); }
            function onFrameSwapped() {
                if (++cuadros < 12) {
                    return;
                }
                cuarto.tarda += (Math.min(600, Date.now() - empezo) - cuarto.tarda) * 0.12;
                if (cuarto.tarda > 90 && cuarto.nitidez > 0.5) {
                    cuarto.nitidez = cuarto.nitidez > 0.7 ? 0.7 : 0.5;
                    cuarto.tarda = 0;
                }
            }
        }

        Ventanal {
            id: ventanal
            width: parent.width
            height: cuarto.repisa
            luz: laLuz
            fino: cuarto.fino
            nitidez: cuarto.nitidez
            sinPrisa: cuarto.nitidez < 1
            quieto: raiz.quieto
            activa: raiz.active || raiz.visible && raiz.visibility !== Window.Minimized
            cabinas: raiz.cabinas.slice(0, 6).map((c) => {
                const e = raiz.tiraDe[c.nombre];
                return { nombre: c.nombre, titulo: c.titulo, tono: c.tono, quiere: !e ? "puerta" : e.leido ? "aire" : "listo", quieta: !!(c.estado && c.estado.pausa),
                         falla: raiz.llegaron.some((x) => x.cabina === c.nombre && x.fallo) };
            })
            onTocado: (nombre) => raiz.verGrande(nombre)
            onLlego: {
                suenaAcopla.play();
                sudo.saludar();
            }
        }

        // Los tubos que separan los vidrios.
        Repeater {
            model: [cuarto.width * 0.235, cuarto.width * 0.765]
            Item {
                id: tubo
                required property real modelData
                x: modelData - 25
                y: -10
                width: 50
                height: cuarto.repisa + 10
                clip: true
                // En tramos de su tamaño, de la repisa hacia arriba: estirado, sus tornillos salían ovalados.
                Repeater {
                    model: Math.ceil(tubo.height / 200)
                    Pieza { required property int index; y: tubo.height - 200 * (index + 1); width: 50; height: 200; donde: Qt.vector2d(tubo.x, tubo.y + y); cual: "parteluz"; luz: laLuz; sombra: 0 }
                }
            }
        }

        // ── El tablero ──
        Item {
            y: cuarto.repisa
            width: parent.width
            height: parent.height - y
            layer.enabled: true
            layer.smooth: true
            layer.textureSize: Qt.size(Math.ceil(width * cuarto.fino), Math.ceil(height * cuarto.fino))

            Image { id: martillado; visible: false; source: "imagenes/martillado.webp" }
            ShaderEffectSource { id: esmalte; sourceItem: martillado; width: 1; height: 1; wrapMode: ShaderEffectSource.Repeat; live: false; smooth: true; mipmap: true }
            ShaderEffect {
                readonly property vector2d medida: Qt.vector2d(width, height)
                readonly property vector2d donde: Qt.vector2d(0, cuarto.repisa)
                readonly property color pinta: raiz.pinturas[raiz.a.pintura] || raiz.pinturas.verde
                readonly property vector4d pintura: Qt.vector4d(Math.pow(pinta.r, 2.2), Math.pow(pinta.g, 2.2), Math.pow(pinta.b, 2.2), 1)
                readonly property vector4d juntas: Qt.vector4d(cuarto.centroX - 17, cuarto.chicosX - 17, 0, 0)
                readonly property real repisa: laLuz.repisa
                readonly property real inclina: laLuz.inclina
                readonly property vector4d ventana: laLuz.ventana
                readonly property vector4d foco1: laLuz.foco1
                readonly property vector4d foco2: laLuz.foco2
                readonly property vector4d pantalla: laLuz.pantalla
                readonly property vector4d resplandor: laLuz.resplandor
                readonly property var martillado: esmalte
                anchors.fill: parent
                fragmentShader: "sombras/tablero.frag.qsb"
            }
        }
        Row {
            y: cuarto.repisa - 34
            Repeater { model: Math.ceil(cuarto.width / 200); Pieza { required property int index; width: 200; height: 56; cual: "repisa"; luz: laLuz; donde: Qt.vector2d(index * 200, cuarto.repisa - 34); sombra: 0 } }
        }

        // ── A la izquierda: la impresora y las dos bahías ──
        Pieza {
            id: impresora
            x: cuarto.iz
            y: cuarto.repisa + 34
            width: 462
            height: 136
            cual: "impresora"
            luz: laLuz
            escala: 1.05
            tinte: "#e4dcc6"
            pinta: 1
            sombra: 0.6
            despega: 0.15
            Text { x: 30; y: 78; width: 172; height: 28; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; text: Estilo.t("ENCARGA ALGO", "ASK FOR SOMETHING"); color: laLuz.tinta(Qt.rgba(0.20, 0.23, 0.21, 1)); font { family: "B612"; pixelSize: 13; bold: true; letterSpacing: 0.6 } }
        }

        Bahia {
            id: porAsignar
            x: cuarto.iz
            y: impresora.y + 204
            width: 462
            height: 29 + 46 * 4
            luz: laLuz
            titulo: Estilo.t("POR ASIGNAR", "WAITING")
            vacia: raiz.vista.tiras.length ? Estilo.t("No queda nada por asignar.", "Nothing left to assign.") : Estilo.t("Escribe arriba qué quieres que haga un agente. Aquí espera su turno.", "Type above what you want an agent to do. It waits here for its turn.")
            tiras: raiz.esperan
            cabinaDe: (n) => raiz.cabinas.find((c) => c.nombre === n) || null
            destino: raiz.destino
            enMano: aire.datos ? aire.datos.numero : -1
            invita: aire.datos !== null && aire.datos.estado !== "espera"
            onTocada: (d) => raiz.mandar(d, raiz.destino)
            onMandada: (d) => raiz.mandar(d, raiz.destino)
            onTirada: (d) => { suenaRiel.play(); raiz.hacer("tirar", { numero: d.numero }, null); }
            onAgarrada: (d, tira, x, y) => aire.agarrar(d, tira, x, y)
            onMovida: (tira, x, y) => aire.llevar(tira, x, y)
            onDejada: (vale) => aire.dejar(vale)
        }

        Bahia {
            id: llegadas
            x: cuarto.iz
            y: porAsignar.y + porAsignar.height + 28
            width: 462
            height: cuarto.height - y - 22
            luz: laLuz
            titulo: Estilo.t("LLEGADAS", "ARRIVALS")
            vacia: Estilo.t("Lo que terminen llega aquí, para que lo revises.", "What they finish arrives here, for you to review.")
            tiras: raiz.llegaron
            cabinaDe: (n) => raiz.cabinas.find((c) => c.nombre === n) || null
            enMano: aire.datos ? aire.datos.numero : -1
            onTocada: (d) => raiz.revisar(d)
            onAgarrada: (d, tira, x, y) => aire.agarrar(d, tira, x, y)
            onMovida: (tira, x, y) => aire.llevar(tira, x, y)
            onDejada: (vale) => aire.dejar(vale)
        }

        // El papel que va saliendo: ahí se escribe. (Ojo con su nombre: un id tapa a la propiedad que se llame igual, y «saliendo» es de la ventana.)
        Item {
            id: papelNuevo
            x: cuarto.iz + 27
            y: impresora.y + 122
            width: 408
            height: 46
            clip: true

            Tira {
                id: hoja
                width: parent.width
                y: 0
                escribe: true
                suelta: false
                luz: laLuz
                datos: ({ numero: raiz.vista.siguiente || 1, texto: "", estado: "espera" })
                NumberAnimation on y { id: avanza; from: -46; to: 0; duration: raiz.quieto ? 0 : 340; easing.type: Easing.OutCubic }
            }
            TextInput {
                id: escrito
                anchors { fill: parent; leftMargin: 54; rightMargin: 12 }
                y: hoja.y
                verticalAlignment: TextInput.AlignVCenter
                maximumLength: 4000
                clip: true
                selectByMouse: true
                focus: true
                color: hoja.letra
                selectionColor: "#f2a71b"
                font { family: "B612"; pixelSize: 15 }
                onAccepted: {
                    if (text.trim()) {
                        raiz.encargar(text);
                        clear();
                        avanza.restart();
                    }
                }
                Accessible.name: Estilo.t("Encargo nuevo", "New request")
                Text { anchors.fill: parent; verticalAlignment: Text.AlignVCenter; visible: escrito.text === ""; text: Estilo.t("¿Qué quieres que haga?", "What should it do?"); color: Qt.alpha(hoja.letra, 0.5); font: escrito.font }
            }
        }
        // La sombra de la impresora sobre el papel.
        Rectangle { x: papelNuevo.x; y: papelNuevo.y; width: papelNuevo.width; height: 12; gradient: Gradient { GradientStop { position: 0; color: "#90000000" } GradientStop { position: 1; color: "#00000000" } } }

        // ── En medio: el monitor grande ──
        Item {
            id: monitor
            readonly property real labio: 92     // el de abajo: lo que mide en su imagen
            readonly property real cabe: Math.min(cuarto.centroW, (690 - 34 - 74 - 38 - labio) * 1.6 + 76)
            x: cuarto.centroX + (cuarto.centroW - width) / 2
            y: cuarto.repisa + 34 + (690 - 34 - 74 - height) / 2
            width: cabe
            height: (width - 76) / 1.6 + 38 + labio

            Pieza { anchors.fill: parent; cual: "monitor-grande"; luz: laLuz; donde: Qt.vector2d(monitor.x, monitor.y); corte: Qt.vector4d(60, 60, 60, monitor.labio + 16); sombra: 0.62; despega: 0.12 }

            Item {
                id: vidrio
                readonly property real enX: monitor.x + x
                readonly property real enY: monitor.y + y
                x: 38
                y: 38
                width: parent.width - 76
                height: width / 1.6

                Pantalla {
                    id: pantalla
                    anchors.fill: parent
                    grande: true
                    cabina: raiz.grande
                    mando: raiz.mando !== "" && raiz.grande !== null && raiz.mando === raiz.grande.nombre
                    quieto: raiz.quieto
                    conTira: raiz.grande !== null && raiz.tiraDe[raiz.grande.nombre] !== undefined
                    abriendo: raiz.grande !== null && raiz.abriendo[raiz.grande.nombre] === true
                    foto: raiz.grande ? raiz.fotos[raiz.grande.nombre] || "" : ""
                    onPideFoto: raiz.retratar(raiz.grande.nombre)
                    onSoltar: raiz.soltar()
                    onPideControl: raiz.tomar()
                }
                Rectangle { anchors.fill: parent; visible: pantalla.mando; color: "transparent"; border { width: 3; color: "#FF5C86" } }
                Rectangle { anchors.fill: parent; visible: aire.sobre !== null && raiz.grande !== null && aire.sobre.nombre === raiz.grande.nombre && aire.enGrande; color: raiz.grande ? Qt.alpha(raiz.grande.tono, 0.22) : "transparent"; border { width: 4; color: raiz.grande ? raiz.grande.tono : "white" } }

                Nueva {
                    anchors.fill: parent
                    abierta: raiz.vio && (raiz.pagina === "nueva" || raiz.cabinas.length === 0)
                    primera: raiz.cabinas.length === 0
                    pilotos: raiz.vista.pilotos
                    onCerrada: raiz.pagina = ""
                    onPedida: (datos) => raiz.hacer("nueva", datos, (d) => {
                        raiz.pagina = "";
                        servicio.ajustar({ grande: d.nombre });
                        escrito.forceActiveFocus();
                    })
                }
                Quien {
                    anchors.fill: parent
                    abierta: raiz.pagina === "quien" && raiz.grande !== null
                    cabina: raiz.grande
                    pilotos: raiz.vista.pilotos
                    onCerrada: raiz.pagina = ""
                    onEscogido: (cual) => raiz.hacer("piloto", { cabina: raiz.grande.nombre, cual: cual }, null)
                }
            }

            // El labio de abajo: su nombre y sus teclas, en lo plano (los 20 de arriba bajan hacia la pantalla).
            Rectangle {
                id: cinta
                x: 50
                anchors.verticalCenter: teclas.verticalCenter
                visible: raiz.grande !== null
                width: Math.min(nombreGrande.implicitWidth + 26, 220)
                height: 28
                radius: 2
                gradient: Gradient {
                    GradientStop { position: 0; color: raiz.grande ? Qt.lighter(laLuz.tinta(raiz.grande.tono), 1.18) : "black" }
                    GradientStop { position: 0.3; color: raiz.grande ? laLuz.tinta(raiz.grande.tono) : "black" }
                    GradientStop { position: 1; color: raiz.grande ? Qt.darker(laLuz.tinta(raiz.grande.tono), 1.2) : "black" }
                }
                Text { id: nombreGrande; anchors.centerIn: parent; width: Math.min(implicitWidth, 196); elide: Text.ElideRight; text: raiz.grande ? raiz.grande.titulo.toUpperCase() : ""; textFormat: Text.PlainText; color: "#0d1412"; font { family: "B612"; pixelSize: 16; bold: true; letterSpacing: 1 } }
            }
            Text {
                anchors { left: cinta.right; leftMargin: 16; right: teclas.left; rightMargin: 14; verticalCenter: cinta.verticalCenter }
                visible: raiz.grande !== null
                text: !raiz.grande ? "" : raiz.grande.agente ? Estilo.t("Atiende %1", "%1 in charge").arg(raiz.conocidos[raiz.grande.agente] || raiz.grande.agente) : raiz.grande.piloto ? Estilo.t("La atiende %1", "%1 in charge").arg(raiz.vista.pilotos.find((p) => p.id === raiz.grande.piloto)?.nombre ?? raiz.grande.piloto) : Estilo.t("Nadie la atiende", "Nobody in charge")
                textFormat: Text.PlainText
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                elide: Text.ElideRight
                color: laLuz.tinta(Qt.rgba(0.78, 0.84, 0.81, 1))
                font { family: "B612"; pixelSize: width < 110 ? 11 : 13 }
            }
            Row {
                id: teclas
                anchors { right: parent.right; rightMargin: 46; bottom: parent.bottom; bottomMargin: (monitor.labio - 20 + 6 - height) / 2 }
                spacing: 8
                readonly property bool abierta: raiz.grande !== null && raiz.grande.estado !== null
                Tecla { luz: laLuz; donde: Qt.vector2d(monitor.x + teclas.x + x, monitor.y + teclas.y); puede: raiz.grande !== null; texto: !teclas.abierta ? Estilo.t("ABRIR", "OPEN") : raiz.grande.estado.pausa ? Estilo.t("SIGUE", "RESUME") : Estilo.t("PAUSA", "PAUSE"); tono: "#ffb52e"; prendida: teclas.abierta && raiz.grande.estado.pausa !== ""; onTocada: raiz.pausar(raiz.grande) }
                Tecla { luz: laLuz; donde: Qt.vector2d(monitor.x + teclas.x + x, monitor.y + teclas.y); puede: teclas.abierta; texto: pantalla.mando ? Estilo.t("DEVOLVER", "GIVE BACK") : Estilo.t("TOMAR EL\nCONTROL", "TAKE\nCONTROL"); tono: "#ff5c86"; prendida: pantalla.mando; onTocada: raiz.tomar() }
                Tecla { luz: laLuz; donde: Qt.vector2d(monitor.x + teclas.x + x, monitor.y + teclas.y); puede: raiz.grande !== null; texto: Estilo.t("QUIÉN\nATIENDE", "IN\nCHARGE"); tono: "#46f0a0"; prendida: raiz.pagina === "quien"; onTocada: { suenaTecla.play(); raiz.pagina = raiz.pagina === "quien" ? "" : "quien"; } }
                Tecla { luz: laLuz; donde: Qt.vector2d(monitor.x + teclas.x + x, monitor.y + teclas.y); puede: raiz.grande !== null; texto: Estilo.t("LO DEMÁS", "MORE"); dice: Estilo.t("Abre la ventana de Cabinas: apps, tomas, cambios y su fuerza.", "Opens the Booths window: apps, takes, changes and its strength."); onTocada: { suenaTecla.play(); raiz.hacer("ventana", { cabina: raiz.grande.nombre }, null); } }
            }
        }

        // La tira que tiene en vuelo, en su riel.
        Item {
            id: riel
            x: monitor.x
            y: monitor.y + monitor.height + 14
            width: monitor.width
            height: 46
            readonly property var tira: raiz.grande ? raiz.tiraDe[raiz.grande.nombre] || null : null

            Rectangle { anchors { fill: parent; margins: 3 } radius: 6; color: "#30000000"; border { width: 1; color: "#38000000" } visible: riel.tira === null || aire.datos && riel.tira && aire.datos.numero === riel.tira.numero }
            Text { anchors.centerIn: parent; visible: riel.tira === null; text: raiz.grande === null ? "" : raiz.esperan.length ? Estilo.t("Arrastra aquí una tira", "Drag a strip here") : Estilo.t("Sin encargo", "No request"); color: laLuz.tinta(Qt.rgba(0.97, 0.98, 0.94, 1)); opacity: 0.9; font { family: "B612"; pixelSize: 14 } }
            Loader {
                id: puesta
                anchors.fill: parent
                active: riel.tira !== null
                sourceComponent: Tira {
                    id: suya
                    luz: laLuz
                    donde: Qt.vector2d(riel.x, riel.y)
                    datos: riel.tira || ({ numero: 0, texto: "", estado: "vuela" })
                    cabina: raiz.grande
                    opacity: aire.datos && riel.tira && aire.datos.numero === riel.tira.numero ? 0.22 : 1
                    onTocada: raiz.pagina = raiz.pagina === "quien" ? "" : riel.tira && !riel.tira.leido ? "quien" : ""
                    onAgarrada: (x, y) => aire.agarrar(datos, suya, x, y)
                    onMovida: (x, y) => aire.llevar(suya, x, y)
                    onDejada: (vale) => aire.dejar(vale)
                }
            }
        }

        // ── A la derecha: las demás, y el botón rojo ──
        Grid {
            id: chicos
            x: cuarto.chicosX
            y: cuarto.repisa + 34
            columns: 2
            columnSpacing: 14
            rowSpacing: 10
            Repeater {
                model: Math.min(6, raiz.cabinas.length + 1)
                Chico {
                    required property int index
                    width: 208
                    height: 148
                    luz: laLuz
                    donde: Qt.vector2d(chicos.x + x, chicos.y + y)
                    cabina: raiz.cabinas[index] || null
                    tira: cabina ? raiz.tiraDe[cabina.nombre] || null : null
                    quieto: raiz.quieto
                    abriendo: cabina !== null && raiz.abriendo[cabina.nombre] === true
                    foto: cabina ? raiz.fotos[cabina.nombre] || "" : ""
                    onPideFoto: raiz.retratar(cabina.nombre)
                    elegida: cabina !== null && raiz.grande !== null && cabina.nombre === raiz.grande.nombre && raiz.pagina !== "nueva"
                    invita: aire.datos !== null && cabina !== null && !tira
                    encima: aire.sobre !== null && cabina !== null && aire.sobre.nombre === cabina.nombre && !aire.enGrande
                    onTocado: {
                        if (cabina) {
                            raiz.verGrande(cabina.nombre);
                        } else {
                            suenaTecla.play();
                            raiz.pagina = raiz.pagina === "nueva" ? "" : "nueva";
                        }
                    }
                }
            }
        }

        Item {
            id: rojo
            x: cuarto.chicosX + 6
            y: cuarto.height - 172
            width: 148
            height: 148
            activeFocusOnTab: true
            Pieza { anchors.fill: parent; cual: dedoRojo.pressed || raiz.alto ? "hongo1" : "hongo0"; luz: laLuz; donde: Qt.vector2d(rojo.x, rojo.y); escala: 0.74; prende: "#ff3a20"; fuerza: raiz.alto ? 0.9 : 0; sombra: 0.6; despega: 0.1 }
            Rectangle { anchors { fill: parent; margins: -4 } visible: rojo.activeFocus; radius: 16; color: "transparent"; border { width: 3; color: "#ffffff" } }
            MouseArea { id: dedoRojo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: raiz.frenar() }
            Keys.onReturnPressed: raiz.frenar()
            Keys.onSpacePressed: raiz.frenar()
            Accessible.role: Accessible.Button
            Accessible.name: raiz.alto ? Estilo.t("Que sigan", "Carry on") : Estilo.t("Alto a todas", "Stop them all")
            Accessible.onPressAction: raiz.frenar()
        }
        Placa { x: rojo.x + 162; y: rojo.y + 10; luz: laLuz; texto: raiz.alto ? Estilo.t("QUE SIGAN", "CARRY ON") : Estilo.t("ALTO A TODAS", "STOP THEM ALL") }

        // La pintura del tablero: tres muestras.
        Row {
            x: rojo.x + 162
            y: rojo.y + 104
            spacing: 10
            Repeater {
                model: [["verde", Estilo.t("Pintura verde", "Green paint")], ["azul", Estilo.t("Pintura azul", "Blue paint")], ["arena", Estilo.t("Pintura arena", "Sand paint")]]
                Rectangle {
                    id: muestra
                    required property var modelData
                    readonly property color suya: laLuz.tinta(Qt.color(raiz.pinturas[modelData[0]]))
                    width: 34
                    height: 34
                    radius: 7
                    activeFocusOnTab: true
                    border { width: activeFocus ? 3 : 1.5; color: activeFocus ? "#ffffff" : (raiz.a.pintura || "verde") === modelData[0] ? "#f6f2e2" : "#70000000" }
                    gradient: Gradient { GradientStop { position: 0; color: Qt.lighter(muestra.suya, 1.22) } GradientStop { position: 1; color: Qt.darker(muestra.suya, 1.16) } }
                    function pintar() { suenaTecla.play(); servicio.ajustar({ pintura: modelData[0] }); }
                    MouseArea { anchors { fill: parent; margins: -5 } cursorShape: Qt.PointingHandCursor; onClicked: muestra.pintar() }
                    Keys.onReturnPressed: pintar()
                    Keys.onSpacePressed: pintar()
                    Accessible.role: Accessible.RadioButton
                    Accessible.name: modelData[1]
                    Accessible.checked: raiz.a.pintura === modelData[0]
                    Accessible.onPressAction: pintar()
                }
            }
        }

        // El dado: por aquí se regresa.
        Item {
            id: dado
            x: cuarto.de - 86
            y: cuarto.height - 104
            width: 84
            height: 84
            activeFocusOnTab: true
            Image { anchors.fill: parent; source: "imagenes/dado.webp"; mipmap: true; opacity: 1; scale: tocaDado.containsMouse ? 1.06 : 1; Behavior on scale { NumberAnimation { duration: 120 } } }
            Rectangle { anchors.fill: parent; visible: dado.activeFocus; radius: 14; color: "transparent"; border { width: 3; color: "#ffffff" } }
            MouseArea { id: tocaDado; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: raiz.alCubo() }
            Keys.onReturnPressed: raiz.alCubo()
            Keys.onSpacePressed: raiz.alCubo()
            Accessible.role: Accessible.Button
            Accessible.name: Estilo.t("Volver al Cubo", "Back to the Cube")
            Accessible.onPressAction: raiz.alCubo()
        }

        // ── La libreta de tropiezos, recargada en el ventanal ──
        Item {
            id: cuaderno
            readonly property int nuevas: raiz.vista.libreta ? raiz.vista.libreta.nuevas : 0
            readonly property bool encima: tocaCuaderno.containsMouse || activeFocus

            x: cuarto.iz + 16
            y: cuarto.repisa - 17 - height
            width: 136
            height: 152
            rotation: encima ? -1.5 : -4
            transformOrigin: Item.BottomLeft
            activeFocusOnTab: true
            Behavior on rotation { enabled: !raiz.quieto; NumberAnimation { duration: 120 } }

            // Cuántas no has visto, en una pestañita que se asoma.
            Rectangle {
                x: 112
                y: 74
                width: 34
                height: 25
                radius: 2
                visible: cuaderno.nuevas > 0
                gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0.2; color: laLuz.tinta(Qt.rgba(0.80, 0.66, 0.10, 1)) } GradientStop { position: 0.6; color: laLuz.tinta(Qt.rgba(1.0, 0.86, 0.26, 1)) } }
                Text { anchors { right: parent.right; rightMargin: 7; verticalCenter: parent.verticalCenter; verticalCenterOffset: 1 } text: cuaderno.nuevas; color: "#1d3a7a"; font { family: "Kalam"; pixelSize: 18; bold: true } }
            }
            Pieza { anchors.fill: parent; cual: "libreta"; luz: laLuz; donde: Qt.vector2d(cuaderno.x, cuaderno.y); escala: 0.8; sombra: 0 }
            Text { x: 31; y: 50; width: 65; height: 27; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; text: Estilo.t("Tropiezos", "Snags"); color: laLuz.tinta(Qt.rgba(0.11, 0.20, 0.42, 1)); font { family: "Kalam"; pixelSize: Estilo.t(14, 18) } }
            Rectangle { anchors { fill: parent; margins: 6; topMargin: 2 } visible: cuaderno.activeFocus; radius: 9; color: "transparent"; border { width: 3; color: "#ffffff" } }
            MouseArea { id: tocaCuaderno; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: raiz.hojear() }
            Keys.onReturnPressed: raiz.hojear()
            Keys.onSpacePressed: raiz.hojear()
            Accessible.role: Accessible.Button
            Accessible.name: Estilo.t("Libreta de tropiezos", "Notebook of snags")
            Accessible.description: nuevas > 0 ? Estilo.t("%1 sin ver", "%1 not seen yet").arg(nuevas) : ""
            Accessible.onPressAction: raiz.hojear()
        }

        // ── Los exámenes, a su lado ──
        Tablilla {
            x: cuarto.iz + 170
            y: cuarto.repisa - 16 - height
            luz: laLuz
            quieto: raiz.quieto
            marcas: raiz.vista.examen.marcas
            va: raiz.vista.examen.va
            onTocada: raiz.verBoleta()
        }

        // ── Sudo, de turno ──
        Item {
            id: sudo
            readonly property string fotos: "../../../plasma/plasmoids/org.andromeda.despegue/contents/images/"
            property bool saluda: false
            property bool parpadea: false
            function saludar() { saluda = true; yaSaludo.restart(); }

            x: cuarto.de - 152
            y: cuarto.repisa - 176
            width: 130
            height: 160
            Image { anchors.fill: parent; source: sudo.fotos + (sudo.saluda ? "sudo-piloto-saluda.png" : "sudo-piloto.png"); sourceSize.height: 320; mipmap: true }
            Image { anchors.fill: parent; visible: sudo.parpadea; source: sudo.fotos + (sudo.saluda ? "sudo-piloto-saluda-parpadea.png" : "sudo-piloto-parpadea.png"); sourceSize.height: 320; mipmap: true }
            Rectangle { anchors.fill: parent; color: "transparent" }
            Timer { id: yaSaludo; interval: 5200; onTriggered: sudo.saluda = false }
            Timer { interval: 3800; repeat: true; running: raiz.active && !raiz.quieto; onTriggered: { sudo.parpadea = true; abreOjos.restart(); interval = 2600 + Math.random() * 3800; } }
            Timer { id: abreOjos; interval: 130; onTriggered: sudo.parpadea = false }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: sudo.saludar() }
        }

        // Lo que se oye por la radio, escrito.
        Rectangle {
            id: radio
            anchors.horizontalCenter: parent.horizontalCenter
            y: cuarto.repisa - 34 - height - 14
            width: Math.min(loDicho.implicitWidth + 36, cuarto.width - 520)
            height: loDicho.implicitHeight + 16
            radius: 4
            color: "#c8060c0b"
            opacity: raiz.dicho ? 1 : 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: raiz.quieto ? 0 : 160 } }
            property string ultimo: ""
            Text { id: loDicho; anchors.centerIn: parent; width: Math.min(implicitWidth, cuarto.width - 556); text: raiz.dicho || radio.ultimo; onTextChanged: if (raiz.dicho) { radio.ultimo = raiz.dicho; } textFormat: Text.PlainText; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; color: "#eaf7f0"; font { family: "B612"; pixelSize: 16 } Accessible.role: Accessible.AlertMessage; Accessible.name: text }
        }

        // ── La tira que traes en la mano ──
        Item {
            id: aire
            property var datos: null
            property point agarre
            property var sobre: null                         // la cabina en la que caería
            property bool enGrande: false
            property bool aBahia: false

            function agarrar(d, tira, x, y) {
                datos = d;
                agarre = Qt.point(Math.min(x, 200), y);
                llevar(tira, x, y);
                suenaRiel.play();
            }
            function llevar(tira, x, y) {
                const p = tira.mapToItem(cuarto, x, y);
                volada.x = p.x - agarre.x;
                volada.y = p.y - agarre.y;
                sobre = null;
                enGrande = p.x > monitor.x && p.x < monitor.x + monitor.width && p.y > monitor.y && p.y < riel.y + riel.height;
                aBahia = p.x > porAsignar.x && p.x < porAsignar.x + porAsignar.width && p.y > porAsignar.y && p.y < porAsignar.y + porAsignar.height;
                if (enGrande) {
                    sobre = raiz.grande;
                } else {
                    for (let i = 0; i < chicos.children.length; ++i) {
                        const c = chicos.children[i];
                        if (c.cabina && p.x > chicos.x + c.x && p.x < chicos.x + c.x + c.width && p.y > chicos.y + c.y && p.y < chicos.y + c.y + c.height) {
                            sobre = c.cabina;
                        }
                    }
                }
            }
            function dejar(vale) {
                const d = datos, c = sobre, atras = aBahia;
                datos = null;
                sobre = null;
                enGrande = false;
                aBahia = false;
                if (!vale || !d) {
                    return;
                }
                if (c && !(d.estado === "vuela" && d.cabina === c.nombre)) {
                    raiz.mandar(d, c);
                } else if (atras && d.estado !== "espera") {
                    suenaRiel.play();
                    raiz.hacer("regresar", { numero: d.numero }, null);
                }
            }

            Tira {
                id: volada
                visible: aire.datos !== null
                width: 430
                luz: laLuz
                suelta: false
                levantada: 1
                rotation: -2
                datos: aire.datos || ({ numero: 0, texto: "", estado: "espera" })
                cabina: aire.datos ? raiz.cabinas.find((c) => c.nombre === aire.datos.cabina) || null : null
            }
        }

        Entrega {
            id: tabla
            anchors.fill: parent
            luz: laLuz
            quieto: raiz.quieto
            datos: raiz.entregada
            focus: abierta
            onGolpe: suenaSello.play()
            onCerrada: raiz.entregada = null
            onQuedada: raiz.hacer("quedarme", { numero: raiz.entregada.numero }, () => { raiz.entregada = null; raiz.decir(Estilo.t("Tuyo. Lo que haya hecho en una copia ya está en tu carpeta.", "Yours. Anything done on a copy is now in your folder.")); })
            onRepetida: (nota) => raiz.hacer("repetir", { numero: raiz.entregada.numero, nota: nota }, () => raiz.entregada = null)
            onRechazada: raiz.hacer("no-sirve", { numero: raiz.entregada.numero }, () => { raiz.entregada = null; raiz.decir(Estilo.t("Tus carpetas quedaron como estaban.", "Your folders are back to how they were.")); })
        }

        Libreta {
            anchors.fill: parent
            luz: laLuz
            quieto: raiz.quieto
            datos: raiz.hojeada
            tonos: raiz.tonos
            conocidos: raiz.conocidos
            focus: abierta
            onRaspa: suenaImprime.play()
            onTachada: (numero) => raiz.hacer("tachar", { numero: numero }, (d) => raiz.hojeada = d)
            onVaciada: raiz.hacer("vaciar", {}, () => raiz.hojeada = { notas: [], texto: "" })
            onCerrada: raiz.hojeada = null
        }

        Boleta {
            id: laBoleta
            anchors.fill: parent
            luz: laLuz
            quieto: raiz.quieto
            datos: raiz.boleta
            pilotos: raiz.vista.pilotos
            focus: abierta
            onGolpe: suenaSello.play()
            onPedida: (cual) => raiz.hacer("examinar", { cual: cual }, (d) => raiz.boleta = d)
            onParada: raiz.hacer("parar-examen", {}, (d) => raiz.boleta = d)
            onCerrada: raiz.boleta = null
        }
    }

    Shortcut {
        sequences: ["Escape"]
        enabled: !raiz.mando
        onActivated: raiz.boleta ? laBoleta.atras() : raiz.hojeada ? raiz.hojeada = null : raiz.entregada ? raiz.entregada = null : raiz.pagina ? raiz.pagina = "" : raiz.alCubo()
    }
}
