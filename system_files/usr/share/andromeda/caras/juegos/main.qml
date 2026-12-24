/*
    Juegos, la cara 6 del Cubo: una pared de teles de tubo, de noche. Cada canal es un juego.

    Salen los que ya están en el equipo (los de Steam, los de Lutris y los del menú de apps, que busca
    andromeda-cubo.service) y siete jueguitos que ya vienen. El último que jugaste queda en la tele
    grande. Se maneja con el ratón, con las flechas o con un control.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtMultimedia
import QtQuick
import QtQuick.Window
import org.andromeda.estilo
import org.kde.kirigami as Kirigami
import org.kde.plasma.workspace.dbus as DBus
import "../comun"
import "canales.js" as Canales

Window {
    id: raiz

    readonly property real u: Math.max(0.6, Math.min(width / 1600, height / 900))
    readonly property bool quieto: Kirigami.Units.longDuration < 1      // sin animaciones, como se eligió en Preferencias
    readonly property var a: servicio.ajustes
    readonly property bool ingles: Estilo.t("es", "en") === "en"
    readonly property var quitados: Array.isArray(a.quitados) ? a.quitados : []

    property var juegos: null                    // los que hay en el equipo; null si todavía no contesta
    property bool prendida: false                // las teles ya se encendieron
    property real tiempo: 0                      // el reloj de la pared
    property bool saliendo: false
    property bool lista: false
    property string aviso: ""

    visible: true
    visibility: Window.FullScreen
    width: 1600
    height: 900
    minimumWidth: 720
    minimumHeight: 480
    color: "#0a060d"
    title: Estilo.t("Juegos", "Games")

    Servicio { id: servicio; cara: "juegos"; onFuera: raiz.salir(true) }
    Ritmo { id: ritmo }

    readonly property var suena: ({
        nota: (hz, o) => ritmo.nota(hz, o.v || 0.1, o.d || 1.7, o.en || 0, o.br || 3200),
        golpe: (volumen, hz) => ritmo.golpe(volumen, hz),
        voz: (hz, volumen) => ritmo.voz(hz, volumen)
    })

    Component.onCompleted: servicio.entrar(() => {
        Canales.preparar(ingles, Object.assign({}, a.records), (cual, cuanto) => {
            nuevos[cual] = cuanto;
            anotar.restart();
        }, Qt.resolvedUrl("imagenes/trineo.webp"));
        listar(() => encender.start());
        escuchar();
    })

    function listar(alTerminar) {
        servicio.pedir(".Juegos", "Lista", "", [], (d) => {
            juegos = Array.isArray(d) ? d : juegos || [];
            alTerminar();
        });
    }

    property var nuevos: ({})
    Timer { id: anotar; interval: 700; onTriggered: { servicio.ajustar({ records: Object.assign({}, raiz.a.records, raiz.nuevos) }); raiz.nuevos = {}; } }
    // Si el servicio no contesta la lista, al menos están los jueguitos.
    Timer { interval: 4000; running: true; onTriggered: if (!raiz.juegos) { raiz.juegos = []; encender.start(); } }

    // ── Los canales ──────────────────────────────────────────────────────────
    readonly property var canales: {
        if (juegos === null) {
            return [];
        }
        const propios = a.canales === false ? [] : Object.keys(Canales.CANALES).map((id) => {
            const c = Canales.CANALES[id];
            return { id: id, tipo: "propio", nombre: c.nombre[ingles ? 1 : 0], dice: c.dice[ingles ? 1 : 0], manejo: c.manejo, luz: c.luz };
        });
        const suyos = juegos.map((j) => Object.assign({ tipo: "juego", luz: luzDe(j.id) }, j));
        const todos = [...suyos.filter((j) => !j.tienda), ...propios, ...suyos.filter((j) => j.tienda)].filter((c) => !quitados.includes(c.id));
        // En la grande va el que elegiste; si no, el último que jugaste.
        const g = todos.findIndex((c) => c.id === a.grande);
        if (g > 0) {
            todos.unshift(todos.splice(g, 1)[0]);
        } else if (g < 0 && todos.length && !todos[0].jugado) {
            const n = todos.findIndex((c) => c.id === "nochebuena");
            if (n > 0) {
                todos.unshift(todos.splice(n, 1)[0]);
            }
        }
        return todos;
    }

    function luzDe(id) {
        let n = 0;
        for (const c of id) {
            n = (n * 31 + c.charCodeAt(0)) % 9973;
        }
        return ["#96beff", "#ffb27a", "#a6ffcf", "#ff9ab8", "#cdb0ff", "#ffe08a"][n % 6];
    }

    // Cómo caben: cada pared tiene sus repisas, y en la primera la grande ocupa cuatro lugares.
    readonly property int columnas: Math.max(3, Math.floor((width / u - 110) / 368))
    readonly property int filas: Math.max(3, Math.floor((height / u - 104) / 258))
    readonly property real celda: 368 * u
    readonly property real hilera: (height - (104 + 40) * u) / filas
    readonly property real margen: (width - columnas * celda) / 2
    readonly property var paredes: {
        const sale = [], cabe = columnas * filas, quedan = canales.slice();
        do {
            const pared = [];
            for (let i = 0; i < cabe; ++i) {
                const fila = Math.floor(i / columnas), col = i % columnas;
                if (sale.length === 0 && fila < 2 && col < 2) {
                    if (i > 0) {
                        continue;
                    }
                    pared.push({ canal: quedan.shift() || vacio, fila: 1, col: 0, grande: true });
                } else if (quedan.length) {
                    pared.push({ canal: quedan.shift(), fila: fila, col: col, grande: false });
                } else {
                    pared.push({ canal: vacio, fila: fila, col: col, grande: false });
                    break;
                }
            }
            sale.push(pared);
        } while (quedan.length);
        return sale;
    }
    readonly property var vacio: ({ id: "vacio", tipo: "vacio", nombre: Estilo.t("SIN SEÑAL", "NO SIGNAL"), luz: "#c8cddc" })

    readonly property var muebles: ({
        arriba: ["petroleo", "roja", "celeste", "lila"],                    // con antena: no hay repisa encima
        otras: ["nogal", "crema", "naranja", "azul", "amarilla"]
    })
    function muebleDe(fila, col, pared) {
        return fila === 0 ? muebles.arriba[(col + pared) % 4] : muebles.otras[(fila * 3 + col * 2 + pared) % 5];
    }

    // ── Dónde estás ──────────────────────────────────────────────────────────
    property int pared: 0
    property int cual: 0
    readonly property var aqui: paredes[pared] ? paredes[pared][Math.min(cual, paredes[pared].length - 1)] : null

    function centro(t) {
        return t.grande ? [1, 1] : [t.col + 0.5, t.fila + 0.5];
    }

    function elegir(enPared, n) {
        if (enPared === pared && n === cual) {
            return;
        }
        pared = enPared;
        cual = n;
        tic.play();
    }

    // Con el ratón, solo si de veras se movió: al abrir, el ratón ya estaba en algún lado, y al pasar de
    // pared son las teles las que se le mueven debajo.
    property point raton: Qt.point(-1, -1)
    function apuntar(enPared, n, x, y) {
        const seMovio = raton.x >= 0 && Math.abs(x - raton.x) + Math.abs(y - raton.y) > 2;
        raton = Qt.point(x, y);
        if (seMovio && !cine.abierta) {
            elegir(enPared, n);
        }
    }

    function mover(dx, dy) {
        const estas = paredes[pared], yo = centro(aqui);
        let mejor = -1, cerca = 1e9;
        estas.forEach((t, i) => {
            const c = centro(t), x = c[0] - yo[0], y = c[1] - yo[1], va = dx * x + dy * y, desvia = Math.abs(dx ? y : x);
            if (i !== cual && va > 0.4 && desvia < 1.2 && va + desvia * 1.6 < cerca) {
                cerca = va + desvia * 1.6;
                mejor = i;
            }
        });
        if (mejor >= 0) {
            elegir(pared, mejor);
        } else if (dx && paredes[pared + dx]) {
            // Se acabó esta pared: sigue la de al lado, a la misma altura.
            const otra = paredes[pared + dx];
            let n = 0, junto = 1e9;
            otra.forEach((t, i) => {
                const c = centro(t), d = Math.abs(c[1] - yo[1]) * 3 + (dx > 0 ? c[0] : -c[0]);
                if (d < junto) {
                    junto = d;
                    n = i;
                }
            });
            elegir(pared + dx, n);
        }
    }

    // ── Jugar ────────────────────────────────────────────────────────────────
    property bool seFue: false                   // el juego ya se puso al frente

    function nacer(tele) {
        const p = tele ? tele.mapToItem(null, tele.width / 2, tele.height - 1.42 * tele.e) : null;
        cine.nace = p ? { x: p.x, y: p.y, ancho: 4 * tele.e } : null;
    }

    function jugar() {
        const c = aqui.canal;
        nacer(estante.itemAt(pared) ? estante.itemAt(pared).tele(cual) : null);
        clac.play();
        if (c.tipo === "vacio") {
            menuVacio();
        } else if (c.tipo === "propio") {
            cine.canal = c;
            cine.modo = "juego";
        } else {
            cine.canal = c;
            cine.modo = "abre";
            seFue = false;
            paciencia.restart();
            servicio.pedir(".Juegos", "Lanzar", "(s)", [new DBus.string(c.id)], (d) => {
                if (d !== true) {
                    volver();
                    decir(Estilo.t("No pude abrir %1.", "I could not open %1.").arg(c.nombre));
                }
            });
        }
    }

    function volver() {
        paciencia.stop();
        if (cine.abierta) {
            cine.modo = "";
            mesa.forceActiveFocus();
        }
    }

    onActiveChanged: {
        escuchar();
        if (cine.modo === "abre") {
            if (!active) {
                seFue = true;
            } else if (seFue) {
                regreso.start();
            }
        }
    }
    // De regreso de un juego: ya es el último que jugaste, así que pasa a la tele grande.
    Timer {
        id: regreso
        interval: 500
        onTriggered: {
            const id = cine.canal.id;
            raiz.listar(() => {
                raiz.paredes.forEach((estas, p) => estas.forEach((t, n) => {
                    if (t.canal.id === id) {
                        raiz.pared = p;
                        raiz.cual = n;
                    }
                }));
                raiz.volver();
            });
        }
    }
    Timer { id: paciencia; interval: 60000; onTriggered: raiz.volver() }

    // ── Los menús ────────────────────────────────────────────────────────────
    function siNo(v) {
        return v ? Estilo.t("sí", "yes") : "no";
    }

    function menuSala() {
        if (cine.abierta) {
            return;
        }
        nacer(null);
        const tapices = ["petroleo", "vino", "noche"], nombres = { petroleo: Estilo.t("petróleo", "teal"), vino: Estilo.t("vino", "wine"), noche: Estilo.t("noche", "night") };
        const cambia = (k, si, no) => () => servicio.ajustar({ [k]: a[k] === si ? no : si });
        const van = [
            { dice: Estilo.t("Papel tapiz", "Wallpaper"), varios: true, valor: () => nombres[a.tapiz || "petroleo"], cambiar: (d) => servicio.ajustar({ tapiz: tapices[(tapices.indexOf(a.tapiz || "petroleo") + d + 3) % 3] }) },
            { dice: Estilo.t("Teles de tubo", "Tube TVs"), valor: () => siNo(a.tubo !== false), cambiar: cambia("tubo", true, false) },
            { dice: Estilo.t("Los jueguitos", "The mini-games"), valor: () => siNo(a.canales !== false), cambiar: cambia("canales", true, false) },
            { dice: Estilo.t("Sin avisos", "No notifications"), valor: () => siNo(a.avisos === false), cambiar: cambia("avisos", false, true) },
            { dice: Estilo.t("Todo el rendimiento", "Full performance"), valor: () => siNo(a.energia === "toda"), cambiar: cambia("energia", "toda", "equilibrada") }
        ];
        if (quitados.length) {
            van.push({ dice: Estilo.t("Regresar los quitados", "Bring back removed ones"), valor: () => String(quitados.length), hacer: () => { servicio.ajustar({ quitados: [] }); volver(); } });
        }
        van.push({ dice: Estilo.t("Listo", "Done"), hacer: () => volver() });
        cine.titulo = Estilo.t("La sala", "The room");
        cine.opciones = van;
        cine.modo = "menu";
    }

    function menuCanal() {
        const c = aqui.canal;
        if (cine.abierta || c.tipo === "vacio") {
            return;
        }
        nacer(estante.itemAt(pared).tele(cual));
        const es = a.grande === c.id;
        cine.titulo = c.nombre;
        cine.opciones = [
            { dice: Estilo.t("Jugar", "Play"), hacer: () => { cine.modo = ""; jugar(); } },
            { dice: es ? Estilo.t("Que la grande siga al último", "Let the big one follow the last") : Estilo.t("Ponerlo en la tele grande", "Put it on the big TV"), hacer: () => { servicio.ajustar({ grande: es ? "" : c.id }); pared = cual = 0; volver(); } },
            { dice: Estilo.t("Quitar de la pared", "Take it off the wall"), hacer: () => { servicio.ajustar({ quitados: [...quitados, c.id] }); cual = Math.max(0, cual - 1); volver(); } },
            { dice: Estilo.t("Cancelar", "Cancel"), hacer: () => volver() }
        ];
        cine.modo = "menu";
    }

    function menuVacio() {
        const tiendas = (juegos || []).filter((j) => j.tienda);
        cine.titulo = Estilo.t("¿Qué ponemos aquí?", "What goes here?");
        cine.opciones = [
            ...tiendas.map((t) => ({ dice: Estilo.t("Abrir %1", "Open %1").arg(t.nombre), hacer: () => { cine.canal = Object.assign({ tipo: "juego" }, t); cine.modo = "abre"; seFue = false; paciencia.restart(); servicio.pedir(".Juegos", "Lanzar", "(s)", [new DBus.string(t.id)], null); } })),
            { dice: Estilo.t("Cancelar", "Cancel"), hacer: () => volver() }
        ];
        cine.modo = "menu";
    }

    function decir(texto) {
        aviso = texto;
        calla.restart();
    }
    Timer { id: calla; interval: 6000; onTriggered: raiz.aviso = "" }

    // ── El control ───────────────────────────────────────────────────────────
    // Con Steam abierto, un control también hace de teclado: cada botón llegaría dos veces.
    property var ultimo: ({ que: "", de: "", cuando: 0 })
    function eco(que, de) {
        const ahora = Date.now(), es = ultimo.que === que && ultimo.de !== de && ahora - ultimo.cuando < 150;
        ultimo = { que: es ? "" : que, de: de, cuando: ahora };
        return es;
    }

    function escuchar() {
        servicio.pedir(".Juegos", "Mando", "(b)", [new DBus.bool(active)], null);
    }

    property var insiste: null                   // la dirección que sigue apretada
    Timer {
        id: repite
        interval: 380
        repeat: true
        onTriggered: {
            interval = 130;
            if (raiz.insiste && !cine.jugando) {
                raiz.boton(raiz.insiste, true);
            }
        }
    }

    function boton(nombre, si) {
        const hacia = { arriba: [0, -1], abajo: [0, 1], izquierda: [-1, 0], derecha: [1, 0] }[nombre];
        if (cine.abierta) {
            if (hacia) {
                cine.direccion(nombre, si);
            } else if (nombre === "a") {
                cine.boton(si);
            } else if (si && nombre === "x") {
                cine.otroBoton();
            } else if (si && (nombre === "b" || nombre === "menu")) {
                volver();
            }
        } else if (!si) {
            return;
        } else if (hacia) {
            mover(hacia[0], hacia[1]);
        } else if (nombre === "a") {
            jugar();
        } else if (nombre === "y") {
            menuCanal();
        } else if (nombre === "menu") {
            menuSala();
        } else if (nombre === "antes" || nombre === "despues") {
            otraPared(nombre === "antes" ? -1 : 1);
        }
    }

    function otraPared(d) {
        if (paredes[pared + d]) {
            elegir(pared + d, 0);
        }
    }

    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: servicio.nombre
        path: "/org/andromedalinux/Cubo"
        iface: servicio.nombre + ".Juegos"

        function dbusBoton(nombre, apretado) {
            const n = String(nombre), si = apretado === true || String(apretado) === "true";
            if (si && raiz.eco(n, "control")) {
                return;
            }
            if (["arriba", "abajo", "izquierda", "derecha"].includes(n)) {
                raiz.insiste = si ? n : null;
                repite.stop();
                if (si) {
                    repite.interval = 380;
                    repite.start();
                }
            }
            raiz.boton(n, si);
        }
    }

    // ── Entrar y salir ───────────────────────────────────────────────────────
    function salir(yaFuera) {
        if (saliendo) {
            return;
        }
        saliendo = true;
        if (yaFuera === true) {
            irse();
        } else {
            servicio.salir(irse);
            prisa.start();
        }
    }

    function alCubo() {
        if (!saliendo) {
            servicio.girar(raiz, salir);
        }
    }

    // Al terminar el programa, Qt le pregunta a la ventana si se puede cerrar: ahora sí.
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

    // «andromeda cubo juegos selenite» abre ese canal.
    property string pedido: ""
    function llamada(argumento) {
        pedido = String(argumento || "").toLowerCase();
        atender();
    }
    function atender() {
        if (!pedido || !prendida) {
            return;
        }
        paredes.forEach((estas, p) => estas.forEach((t, n) => {
            if (pedido && t.canal.tipo !== "vacio" && [t.canal.id.toLowerCase(), String(t.canal.nombre).toLowerCase()].includes(pedido)) {
                pedido = "";
                volver();
                pared = p;
                cual = n;
                jugar();
            }
        }));
        pedido = "";
    }
    onPrendidaChanged: Qt.callLater(atender)

    Timer { id: prisa; interval: 6000; onTriggered: raiz.irse() }

    SoundEffect { id: tic; source: "sonidos/elige.wav"; volume: 0.55 }
    SoundEffect { id: clac; source: "sonidos/canal.wav"; volume: 0.7 }
    SoundEffect { id: prende; source: "sonidos/prende.wav"; volume: 0.7 }
    Timer { id: encender; interval: raiz.quieto ? 1 : 260; onTriggered: { raiz.prendida = true; prende.play(); } }

    // ── La sala ──────────────────────────────────────────────────────────────
    FocusScope {
        id: mesa
        anchors.fill: parent
        focus: true

        Keys.onPressed: (t) => {
            const que = { [Qt.Key_Up]: "arriba", [Qt.Key_Down]: "abajo", [Qt.Key_Left]: "izquierda", [Qt.Key_Right]: "derecha", [Qt.Key_Return]: "a", [Qt.Key_Enter]: "a", [Qt.Key_Space]: "a" }[t.key];
            if (que) {
                if ((que !== "a" || !t.isAutoRepeat) && !raiz.eco(que, "teclado")) {
                    raiz.boton(que, true);
                }
            } else if (t.key === Qt.Key_M || t.key === Qt.Key_Menu) {
                raiz.menuCanal();
            } else if (t.key === Qt.Key_PageDown || t.key === Qt.Key_PageUp) {
                raiz.otraPared(t.key === Qt.Key_PageDown ? 1 : -1);
            } else {
                return;
            }
            t.accepted = true;
        }

        Image {
            anchors.fill: parent
            source: "imagenes/tapiz-" + (raiz.a.tapiz || "petroleo") + ".webp"
            fillMode: Image.Tile
            horizontalAlignment: Image.AlignLeft
            verticalAlignment: Image.AlignTop
            scale: 1
        }
        Image { anchors.fill: parent; source: "imagenes/penumbra.webp"; fillMode: Image.Stretch; smooth: true }

        // Volver: el dado, en su sexta cara.
        Item {
            id: dado
            width: 58 * raiz.u
            height: width
            x: 34 * raiz.u
            y: 26 * raiz.u
            Accessible.role: Accessible.Button
            Accessible.name: Estilo.t("Volver al Cubo", "Back to the Cube")
            Accessible.onPressAction: raiz.alCubo()
            Image { width: parent.width * 1.62; height: width; x: -parent.width * 0.12; y: -parent.width * 0.10; source: "imagenes/dado.webp"; mipmap: true; scale: toqueDado.containsMouse ? 1.05 : 1; Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } } }
            MouseArea { id: toqueDado; anchors.fill: parent; anchors.margins: -10 * raiz.u; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: raiz.alCubo() }
        }

        // Las paredes, una junto a otra.
        Item {
            id: paseo
            width: parent.width
            height: parent.height
            x: -raiz.pared * width
            Behavior on x { enabled: !raiz.quieto; NumberAnimation { duration: 420; easing.type: Easing.InOutCubic } }

            // El letrero: parpadea al encenderse, como todos.
            Item {
                id: neon
                readonly property string cual: raiz.ingles ? "neon-en" : "neon-es"
                width: 372 * raiz.u
                height: width * 330 / 1100
                x: raiz.margen + raiz.celda - width / 2
                y: -2 * raiz.u
                Image { anchors.fill: parent; source: "imagenes/" + neon.cual + "-apagado.webp"; mipmap: true }
                Image {
                    id: gas
                    anchors.fill: parent
                    source: "imagenes/" + neon.cual + ".webp"
                    mipmap: true
                    opacity: raiz.prendida && raiz.quieto ? 1 : 0
                    SequentialAnimation {
                        running: raiz.prendida && !raiz.quieto
                        PropertyAction { target: gas; property: "opacity"; value: 0.7 }
                        PauseAnimation { duration: 60 }
                        PropertyAction { target: gas; property: "opacity"; value: 0.05 }
                        PauseAnimation { duration: 170 }
                        PropertyAction { target: gas; property: "opacity"; value: 0.85 }
                        PauseAnimation { duration: 90 }
                        PropertyAction { target: gas; property: "opacity"; value: 0.2 }
                        PauseAnimation { duration: 130 }
                        NumberAnimation { target: gas; property: "opacity"; to: 1; duration: 240 }
                    }
                }
            }

            Repeater {
                id: estante
                model: raiz.paredes.length
                Item {
                    id: unaPared
                    required property int index
                    readonly property var teles: raiz.paredes[index] || []
                    readonly property bool cerca: Math.abs(index - raiz.pared) < 2
                    x: index * paseo.width
                    width: paseo.width
                    height: paseo.height
                    visible: cerca

                    function tele(n) {
                        return losTeles.itemAt(n);
                    }
                    function repisaEn(fila) {
                        return 104 * raiz.u + (fila + 1) * raiz.hilera - 26 * raiz.u;
                    }

                    Repeater {
                        id: losTeles
                        model: unaPared.teles
                        Tele {
                            required property var modelData
                            required property int index
                            canal: modelData.canal
                            grande: modelData.grande
                            portatil: !grande && modelData.fila === 0
                            mueble: grande ? "grande" : raiz.muebleDe(modelData.fila, modelData.col, unaPared.index)
                            u: raiz.u
                            // La grande llena dos hileras; las demás, la suya, sin pasarse de su celda.
                            e: grande ? Math.min(raiz.celda * 2 - 70 * raiz.u, (raiz.hilera * 2 - 62 * raiz.u) * 4 / 2.84) / 4 : Math.min(raiz.celda - 36 * raiz.u, (raiz.hilera - 38 * raiz.u) * 4 / 2.84) / 4
                            width: (grande ? 2 : 1) * raiz.celda
                            height: (grande ? 2 : 1) * raiz.hilera - 26 * raiz.u
                            x: raiz.margen + modelData.col * raiz.celda
                            y: unaPared.repisaEn(modelData.fila) - height
                            elegida: unaPared.index === raiz.pared && index === raiz.cual
                            tiempo: unaPared.index === raiz.pared ? raiz.tiempo : 0
                            tubo: raiz.a.tubo !== false
                            quieto: raiz.quieto
                            encendida: seEnciende.listo
                            onTocada: { raiz.elegir(unaPared.index, index); raiz.jugar(); }
                            onApuntada: (enX, enY) => raiz.apuntar(unaPared.index, index, enX, enY)
                            onOpciones: { raiz.elegir(unaPared.index, index); raiz.menuCanal(); }
                            Timer { id: seEnciende; property bool listo: false; interval: raiz.quieto ? 1 : 60 + index * 85; running: raiz.prendida; onTriggered: listo = true }
                        }
                    }
                    Repeater {
                        model: raiz.filas
                        Item {
                            id: tabla
                            required property int index
                            // En la primera pared, la de arriba empieza después de la tele grande.
                            readonly property int desde: unaPared.index === 0 && index === 0 ? 2 : 0
                            x: raiz.margen + desde * raiz.celda - 18 * raiz.u
                            y: unaPared.repisaEn(index)
                            width: (raiz.columnas - desde) * raiz.celda + 36 * raiz.u
                            height: 26 * raiz.u
                            visible: raiz.columnas > desde
                            Image { width: parent.width; height: parent.height * 132 / 62; source: "imagenes/repisa.webp"; mipmap: true }
                        }
                    }
                    Repeater {
                        model: unaPared.teles
                        Plaquita {
                            required property var modelData
                            required property int index
                            u: raiz.u
                            dice: modelData.canal.tipo === "vacio" ? Estilo.t("Sin señal", "No signal") : modelData.canal.nombre
                            elegida: unaPared.index === raiz.pared && index === raiz.cual
                            x: raiz.margen + (modelData.col + (modelData.grande ? 1 : 0.5)) * raiz.celda - width / 2
                            y: unaPared.repisaEn(modelData.fila) + 1 * raiz.u
                            opacity: elegida ? 1 : 0.86
                        }
                    }
                }
            }
        }

        // Dos teles por cuadro bastan para que la pared se vea viva.
        Timer {
            property int turno: 0
            interval: 55                         // todas las teles laten juntas: 18 veces por segundo
            repeat: true
            running: raiz.active && raiz.prendida && !cine.abierta && !raiz.quieto
            onTriggered: {
                raiz.tiempo += 0.055;
                const p = estante.itemAt(raiz.pared), n = p ? p.teles.length : 0;
                for (let i = 0, van = 0; i < n && van < 2; ++i) {
                    const t = p.tele(turno++ % n);
                    if (t && t.canal.tipo === "propio") {
                        t.lienzo.avanzar(0.05 * Math.max(1, n / 4));
                        ++van;
                    }
                }
            }
        }

        // Abajo: cómo se maneja, cuántas paredes hay y el menú.
        Text {
            x: raiz.margen
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 13 * raiz.u
            text: Estilo.t("Entrar, jugar   ·   M, opciones   ·   Esc, volver al Cubo", "Enter, play   ·   M, options   ·   Esc, back to the Cube")
            color: "#a99cb0"
            font.family: "B612"
            font.pixelSize: Math.round(13 * raiz.u)
        }
        Row {
            visible: raiz.paredes.length > 1
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 15 * raiz.u
            spacing: 12 * raiz.u
            Repeater {
                model: raiz.paredes.length
                Rectangle {
                    required property int index
                    width: (index === raiz.pared ? 30 : 11) * raiz.u
                    height: 11 * raiz.u
                    radius: height / 2
                    color: index === raiz.pared ? "#ff4d6d" : "#55475c"
                    Behavior on width { NumberAnimation { duration: 180 } }
                    Accessible.role: Accessible.Button
                    Accessible.name: Estilo.t("Pared %1", "Wall %1").arg(index + 1)
                    MouseArea { anchors.fill: parent; anchors.margins: -8 * raiz.u; cursorShape: Qt.PointingHandCursor; onClicked: raiz.elegir(parent.index, 0) }
                }
            }
        }
        Plaquita {
            u: raiz.u
            dice: Estilo.t("La sala", "The room")
            x: parent.width - raiz.margen - width
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 10 * raiz.u
            Accessible.role: Accessible.Button
            Accessible.name: dice
            Accessible.onPressAction: raiz.menuSala()
            MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: raiz.menuSala() }
        }
    }

    Grande {
        id: cine
        anchors.fill: parent
        z: 10
        u: raiz.u
        quieto: raiz.quieto
        tubo: raiz.a.tubo !== false
        activa: raiz.active
        suena: raiz.suena
        records: raiz.a.records || ({})
        eco: raiz.eco
        onCerrar: raiz.volver()
    }

    // Lo que haya que decir.
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        y: raiz.height * 0.88
        z: 20
        width: loQueDice.implicitWidth + 44 * raiz.u
        height: loQueDice.implicitHeight + 22 * raiz.u
        color: "#1522a8"
        opacity: raiz.aviso ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 200 } }
        Text { id: loQueDice; property string ultimo: ""; anchors.centerIn: parent; text: (raiz.aviso || ultimo).toUpperCase(); onTextChanged: if (raiz.aviso) { ultimo = raiz.aviso; } color: "#ffffff"; font.family: "VT323"; font.pixelSize: Math.round(26 * raiz.u); Accessible.role: Accessible.AlertMessage; Accessible.name: text }
    }

    Shortcut { sequence: "Escape"; onActivated: raiz.eco("b", "teclado") ? undefined : cine.abierta ? raiz.volver() : raiz.alCubo() }
    Shortcut { sequence: "F10"; onActivated: raiz.menuSala() }
}
