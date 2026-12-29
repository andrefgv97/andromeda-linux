/*
    La escena del Cubo en una pantalla: se aleja de donde estabas, lo giras, escoges una cara y entras en ella.
    En las pantallas donde no está el Cubo solo se ve su cielo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Effects
import org.kde.kwin as KWinComponents
import "giro.js" as Giro

Item {
    id: escena

    readonly property var pantalla: KWinComponents.SceneView.screen
    readonly property bool principal: pantalla !== null && efecto.pantalla !== null && pantalla.name === efecto.pantalla.name
    readonly property var caras: efecto.suyo ? efecto.suyo.caras : []
    readonly property bool parada: height > width * 1.05                     // una pantalla vertical
    readonly property real u: Math.max(0.6, parada ? Math.min(width / 940, height / 1500) : Math.min(width / 1920, height / 1080))
    readonly property bool quieto: efecto.quieto || efecto.lento

    property string modo: ""                     // sale: se aleja; cubo: se gira; entra: se acerca; espera: ya llegó, falta la ventana
    property real t: 1                           // 0, el Cubo entero; 1, la cara de enfrente llena la pantalla
    property var e: null                         // cómo va el giro
    property int mirada: 0
    property var ventanas: ({})                  // las caras que tienen su ventana abierta
    property string destino: ""                  // la cara a la que se está entrando
    property bool lista: false                   // ya se puede quitar el telón
    property bool taller: false
    property bool enRepisa: false                // a dónde va: a la repisa, o al centro
    property real r: 0                           // 0, el Cubo al centro; 1, de pie en su lugar de la repisa
    property string aviso: ""
    readonly property var cara: caras[mirada] || null
    readonly property color luz: cara ? cara.luz : "#8b5cf6"

    // Dónde descansa el Cubo, y de qué tamaño.
    readonly property real libre: parada ? width : width - (taller ? panel.width : ficha.width) - width * 0.07
    readonly property real ladoQuieto: parada ? Math.min(width * 0.56, height * 0.32) * (taller ? 0.86 : 1) : Math.min(height * 0.52, libre * 0.56)
    readonly property real xQuieto: libre * 0.5
    readonly property real yQuieto: parada ? height * (taller ? 0.245 : 0.27) : height * 0.505
    property real x_: xQuieto
    property real y_: yQuieto
    property real l_: ladoQuieto

    focus: true

    // ── Abrirse ──────────────────────────────────────────────────────────────
    Component.onDestruction: {
        if (efecto) {
            efecto.escenas--;
        }
    }
    Component.onCompleted: {
        efecto.escenas++;
        if (!principal) {
            return;
        }
        const i = Math.max(0, caras.findIndex((c) => c.id === efecto.desde));
        // Se empieza con un poco más de detalle que la última vez, por si ya no hay prisa.
        objeto.nitidez = efecto.nitidez = Math.min(1, efecto.nitidez / 0.72);
        e = Giro.nuevo(i);
        mirada = i;
        if (efecto.laDeDesde) {
            ventanas = { [efecto.desde]: efecto.laDeDesde };
        }
        t = 1;
        modo = "sale";
        sonar(i, 0.10, 1800);
        cuadro(0);
        forceActiveFocus();
    }
    Connections {
        target: efecto
        function onLlegaste(cual) {
            if (cual === escena.destino) {
                escena.lista = true;
            } else if (escena.modo === "cubo" && !efecto.laDeDesde) {
                efecto.desde = cual;             // lo cambiaron desde otro lado, con el Cubo abierto
            }
        }
        function onOtraVez(cual) {
            if (!escena.principal || escena.modo !== "cubo") {
                return;
            }
            if (efecto.asomo >= 0) {
                escena.ver(efecto.asomo);
                efecto.asomo = -1;
            } else if (cual === "") {
                escena.volver();
            } else {
                escena.ir(cual);
            }
        }
    }
    onCarasChanged: {
        // Cambió de lugar o de vestido mientras se veía: se queda mirando la misma.
        if (e && cambiando !== "") {
            const i = caras.findIndex((c) => c.id === cambiando);
            cambiando = "";
            if (i >= 0) {
                ver(i, true);
            }
        }
        objeto.repintar();
    }
    property string cambiando: ""

    // ── Sonar ────────────────────────────────────────────────────────────────
    readonly property var notas: [220, 261.63, 493.88, 146.83, 392, 329.63]
    function sonar(i, fuerza, brillo) {
        efecto.nota(notas[i], fuerza, 1.7, 0, brillo || 3200);
    }

    // ── Girar ────────────────────────────────────────────────────────────────
    function ver(i, callado) {
        if (!e || i < 0 || i > 5) {
            return;
        }
        const otra = i !== e.cara;
        Giro.ver(e, i, quieto);
        mirada = i;
        if (otra && !callado) {
            sonar(i, 0.17);
        }
    }
    function volver() {
        ir(efecto.desde);
    }
    function ir(cual) {
        if (modo !== "cubo" || enRepisa || r > 0) {
            return;
        }
        if (efecto.cuboDe(cual) !== efecto.cubo) {
            // Está en otro cubo: se cambia de golpe, con las aristas encendidas, y llega girando.
            efecto.cubo = efecto.cuboDe(cual);
            e = Giro.nuevo(5 - Math.max(0, caras.findIndex((c) => c.id === cual)));
            late = 1.6;
        }
        const i = caras.findIndex((c) => c.id === cual);
        if (i < 0) {
            return;
        }
        if (i === e.cara && Giro.falta(e) < 0.3) {
            entrar();
        } else {
            ver(i);
            alLlegar.restart();
        }
    }
    Timer { id: alLlegar; interval: escena.quieto ? 1 : 430; onTriggered: escena.entrar() }
    function tirar() {
        if (modo !== "cubo" || e.dado || enRepisa || r > 0) {
            return;
        }
        taller = false;
        // Los lienzos sin estrenar no cuentan, a menos que no haya otra cosa.
        const todas = [0, 1, 2, 3, 4, 5].filter((i) => i !== e.cara), llenas = todas.filter((i) => caras[i].id !== "");
        const otras = llenas.length ? llenas : todas, sale = otras[Math.floor(Math.random() * otras.length)];
        if (quieto) {
            ver(sale);
            return;
        }
        [0, 2, 4, 1, 3].forEach((k, n) => efecto.nota(notas[k] * 2, 0.055, 0.5, n * 0.09, 3200));
        Giro.tirar(e, sale, [Math.random(), Math.random(), Math.random(), Math.random()]);
        pensando = true;
    }
    property bool pensando: false

    // ── Entrar ───────────────────────────────────────────────────────────────
    function entrar() {
        if (modo !== "cubo" || e.dado || !cara || enRepisa || r > 0) {
            return;
        }
        if (cara.vacia) {
            estrenar();
            return;
        }
        taller = false;
        aviso = "";
        destino = cara.id;
        lista = false;
        const i = e.cara;
        efecto.nota(notas[i], 0.20, 2.4, 0, 3200);
        efecto.nota(notas[i] * 1.5, 0.12, 2.2, 0.09, 3200);
        efecto.nota(notas[i] * 2, 0.10, 2.2, 0.18, 3200);
        if (destino === "escritorio" || cara.propia === true) {
            if (destino === efecto.desde) {
                lista = true;                    // de ahí vienes
            } else {
                if (destino !== efecto.base) {
                    efecto.viva = "";            // mientras cambian el tema y el fondo, se ve su retrato
                }
                efecto.pedir("Abrir", "(s)", [destino], null);               // y avisa cuando llegaste
                impaciencia.restart();
            }
        } else if (ventanas[destino]) {
            lista = true;
        } else {
            efecto.pedir("Abrir", "(s)", [destino], (si) => {
                if (!si) {
                    escena.noAbrio();
                }
            });
            impaciencia.restart();
        }
        modo = "entra";
    }
    // Un lienzo se vuelve escritorio: nace con un nombre y el tema que tengas, y el taller se abre para cambiarlo.
    function estrenar() {
        efecto.golpe(0.3, 110);
        efecto.pedir("Estrenar", "(sis)", [efecto.suyo.id, mirada, "{}"], (texto) => {
            efecto.recibir(texto);
            if (cara && cara.propia) {
                sonar(mirada, 0.2);
                late = 1.1;
                taller = true;
                panel.nombrar();
            }
        });
    }

    // ── La repisa ────────────────────────────────────────────────────────────
    function subir() {
        if (modo !== "cubo" || !e || e.dado || enRepisa || r > 0) {
            return;
        }
        taller = false;
        if (e.cara === 2 || e.cara === 3) {      // de pie: la de arriba y la de abajo no quedan al frente
            ver(0, true);
        }
        repisa.poner(efecto.cubo, e.cara);
        repisa.cual = efecto.cubo;
        enRepisa = true;
        efecto.nota(notas[mirada] / 2, 0.14, 1.6, 0, 2200);
    }
    function bajar(i) {
        if (!enRepisa || r < 1 || i < 0 || i >= efecto.datos.cubos.length || baja.running) {
            return;
        }
        const alFrente = repisa.frenteDe(i);
        efecto.cubo = i;
        e = Giro.nuevo(alFrente);
        mirada = alFrente;
        sonar(alFrente, 0.17);
        baja.start();
    }
    Timer { id: baja; interval: 90; onTriggered: { escena.enRepisa = false; escena.forceActiveFocus(); } }

    // Una cara que no abre no te deja encerrado: se regresa al Cubo y se dice.
    Timer { id: impaciencia; interval: 20000; onTriggered: if (!escena.lista) escena.noAbrio() }
    function noAbrio() {
        if (modo === "entra" || modo === "espera") {
            modo = "sale";
            aviso = efecto.t("No abrió. Inténtalo otra vez.", "It did not open. Try again.");
        }
        destino = "";
    }
    Connections {
        target: KWinComponents.Workspace
        function onWindowAdded(w) {
            const cual = efecto.caraDe(w);
            if (cual !== "") {
                escena.ventanas = Object.assign({}, escena.ventanas, { [cual]: w });
                if (cual === escena.destino) {
                    asentada.restart();
                }
            }
        }
        function onWindowRemoved(w) {
            const cual = efecto.caraDe(w);
            if (cual !== "" && escena.ventanas[cual] === w) {
                const quedan = Object.assign({}, escena.ventanas);
                delete quedan[cual];
                escena.ventanas = quedan;
            }
        }
    }
    // Apenas aparece, a una ventana le faltan sus dibujos: se le da un momento detrás de su retrato.
    Timer { id: asentada; interval: 700; onTriggered: escena.lista = true }
    function terminar() {
        const w = ventanas[destino];
        if (w) {
            KWinComponents.Workspace.activeWindow = w;
        }
        modo = "";
        efecto.cerrar();
    }

    // ── Cada cuadro ──────────────────────────────────────────────────────────
    property int cuadros: 0
    property var ritmo: ({ n: 0, suma: 0, peor: 0, antes: 0, inutil: false })
    FrameAnimation {
        running: escena.visible
        onTriggered: {
            escena.afinar(Math.min(1, frameTime));
            escena.cuadro(Math.min(0.16, frameTime));
        }
    }
    // Con una tarjeta modesta, o sin ella, se dibuja con menos detalle antes que ir a tirones. Los primeros cuadros
    // no cuentan (ahí carga todo), ni el peor de cada tanda.
    function afinar(dt) {
        const r = ritmo;
        if (++cuadros < 6) {
            return;
        }
        r.n += 1;
        r.suma += dt;
        r.peor = Math.max(r.peor, dt);
        if (r.n < 3 || (r.n < 12 && r.suma < 0.45)) {
            return;
        }
        const va = (r.suma - r.peor) / (r.n - 1);
        let quiere = objeto.nitidez;
        r.n = r.suma = r.peor = 0;
        if (va > 0.055) {
            if (quiere > 0.36) {
                quiere = Math.max(0.35, quiere * 0.72);
            } else if (va > 0.2) {
                efecto.lento = true;             // ni así: se cambia de cara sin vuelo
            }
        } else if (va > 0.024 && quiere > 0.61 && !r.inutil) {
            if (r.antes > 0 && va > r.antes * 0.92) {
                r.inutil = true;                 // no era el dibujo: así de seguido se refresca esa pantalla
                quiere = Math.min(1, quiere / 0.84);
            } else {
                r.antes = va;
                quiere = Math.max(0.6, quiere * 0.84);
            }
        }
        if (quiere !== objeto.nitidez) {
            efecto.nitidez = objeto.nitidez = quiere;
            cuadros = 2;
        }
    }
    function cuadro(dt) {
        if (!quieto) {
            objeto.tiempo += dt;
        }
        if (!principal) {
            objeto.brilla = Math.min(1, objeto.brilla + dt * 2);
            return;
        }
        if (!e) {
            return;
        }
        if (modo === "sale") {
            // Si ya se sabe a dónde, empieza a girar antes de terminar de alejarse.
            if (efecto.directo !== "" && t < 0.42 && e.cara !== caras.findIndex((c) => c.id === efecto.directo)) {
                ver(caras.findIndex((c) => c.id === efecto.directo));
            }
            t = quieto ? 0 : Math.max(0, t - dt / (efecto.directo !== "" ? 0.70 : 0.95));
            if (t <= 0) {
                modo = "cubo";
                late = 0.55;
                if (efecto.directo !== "") {
                    alLlegar.interval = quieto ? 1 : 260;
                    alLlegar.restart();
                    efecto.directo = "";
                } else if (efecto.asomo >= 0) {
                    ver(efecto.asomo);
                    efecto.asomo = -1;
                }
            }
        } else if (modo === "entra" || modo === "espera") {
            t = quieto ? 1 : Math.min(1, t + dt / 1.05);
            if (t >= 1) {
                modo = "espera";
                if (lista) {
                    terminar();
                    return;
                }
            }
        }
        const pasa = Giro.paso(e, dt);
        if (pasa.golpe) {
            efecto.golpe(pasa.golpe === 1 ? 0.5 : 0.26, pasa.golpe === 1 ? 70 : 92);
            late = pasa.golpe === 1 ? 0.7 : 0.35;
        }
        if (pasa.cayo) {
            pensando = false;
            mirada = e.cara;
            sonar(e.cara, 0.2);
            efecto.nota(notas[e.cara] * 2, 0.08, 1.7, 0.07, 3200);
            late = 0.8;
        }
        const k = quieto ? 1 : 1 - Math.exp(-dt * 7), s = Giro.suave(t);
        x_ += (xQuieto - x_) * k;
        y_ += (yQuieto - y_) * k;
        l_ += (ladoQuieto - l_) * k;
        late *= Math.exp(-dt * 5);
        e.acerca = s;
        r = quieto ? (enRepisa ? 1 : 0) : Math.max(0, Math.min(1, r + (enRepisa ? dt : -dt) / 0.72));
        const sr = Giro.suave(r), sitio = r > 0 ? repisa.lugar(efecto.cubo) : null;
        const l = Giro.lado(s, l_, width, height) * (sitio ? Math.pow(repisa.lado / l_, sr) : 1), flota = quieto ? 0 : Math.sin(objeto.tiempo * 0.9) * 0.022 * (1 - s) * (1 - sr);
        objeto.lado = l;
        objeto.acerca = s;
        // Ya en su lugar, lo dibuja la repisa: el grande se queda fuera de cuadro.
        objeto.cx = r >= 1 ? -4 * width : x_ + (width / 2 - x_) * s + (sitio ? (sitio.x - x_) * sr : 0);
        objeto.cy = y_ + (height / 2 - y_) * s + (sitio ? (sitio.y - y_) * sr : 0) - (e.alto + flota) * l / 2;
        objeto.alto = Giro.alto(s, l, height);
        objeto.late = late;
        objeto.giro = Qt.matrix4x4(...Giro.matriz(e));
        const v = Giro.lleva(e.q, [0, 0, 1]);
        objeto.corre = Qt.vector4d(v[0] * 0.05, v[1] * 0.05, v[0], v[1]);
    }
    property real late: 0

    Objeto {
        id: objeto
        anchors.fill: parent
        caras: escena.caras
        ventanas: escena.ventanas
        pantalla: escena.pantalla
        fino: escena.pantalla ? escena.pantalla.devicePixelRatio : 1
        frente: escena.mirada
        yaAbierta: efecto.desde
        calma: escena.principal ? Qt.vector4d(ficha.x + ficha.width * 0.45, ficha.y + ficha.height * 0.42, ficha.width * 0.72, ficha.height * 0.62) : Qt.vector4d(-9999, -9999, 1, 1)
        tinte: escena.luz
        brilla: escena.principal ? 1 : 0
        // En una pantalla sin Cubo, el Cubo queda fuera de cuadro.
        cx: escena.principal ? 0 : -4 * width
        Behavior on tinte { enabled: !escena.quieto; ColorAnimation { duration: 620; easing.type: Easing.OutCubic } }
    }

    // ── Con el ratón y el teclado ────────────────────────────────────────────
    MouseArea {
        id: mano
        property real ax: 0
        property real ay: 0
        property real antes: 0
        property real anduvo: 0
        property int laDeAntes: 0
        property real rueda: 0

        anchors.fill: parent
        enabled: escena.principal && !escena.enRepisa && escena.r <= 0
        hoverEnabled: true
        cursorShape: escena.modo !== "cubo" ? Qt.ArrowCursor : pressed && anduvo > 6 ? Qt.ClosedHandCursor : Qt.OpenHandCursor
        onPressed: (m) => {
            escena.forceActiveFocus();
            if (escena.modo !== "cubo" || escena.e.dado) {
                return;
            }
            ax = m.x;
            ay = m.y;
            antes = Date.now();
            anduvo = 0;
            laDeAntes = escena.e.cara;
            Giro.tomar(escena.e);
        }
        onPositionChanged: (m) => {
            if (!pressed || !escena.e || !escena.e.tomado) {
                return;
            }
            const dx = m.x - ax, dy = m.y - ay, ahora = Date.now(), dt = Math.max(4, ahora - antes) / 1000;
            anduvo += Math.abs(dx) + Math.abs(dy);
            ax = m.x;
            ay = m.y;
            antes = ahora;
            if (anduvo > 6) {
                Giro.mover(escena.e, dx, dy, dt, escena.l_);
            }
        }
        onReleased: (m) => {
            if (!escena.e || !escena.e.tomado) {
                return;
            }
            if (anduvo <= 6) {
                const i = Giro.golpea(escena.e, m.x, m.y, { x: objeto.cx, y: objeto.cy, lado: objeto.lado, alta: escena.height });
                Giro.soltar(escena.e, true);
                Giro.ver(escena.e, laDeAntes);
                if (i === laDeAntes && !escena.taller) {
                    escena.entrar();
                } else if (i >= 0) {
                    escena.ver(i);
                }
                return;
            }
            const i = Giro.soltar(escena.e, Date.now() - antes > 90);
            escena.mirada = i;
            efecto.sabeGirar = true;
            if (i !== laDeAntes) {
                escena.sonar(i, 0.17);
            }
        }
        onCanceled: if (escena.e && escena.e.tomado) Giro.soltar(escena.e, true)
        onWheel: (r) => {
            const de = Math.abs(r.angleDelta.x) > Math.abs(r.angleDelta.y);
            rueda += de ? r.angleDelta.x : r.angleDelta.y;
            olvida.restart();
            if (escena.modo === "cubo" && Math.abs(rueda) >= 110) {
                escena.ver(Giro.vecina(escena.e, de ? -Math.sign(rueda) : 0, de ? 0 : Math.sign(rueda)));
                rueda = 0;
            }
        }
        Timer { id: olvida; interval: 260; onTriggered: mano.rueda = 0 }
    }
    Keys.onPressed: (k) => {
        if (modo !== "cubo") {
            k.accepted = true;
            return;
        }
        const f = { [Qt.Key_Left]: [-1, 0], [Qt.Key_Right]: [1, 0], [Qt.Key_Up]: [0, 1], [Qt.Key_Down]: [0, -1] }[k.key];
        k.accepted = true;
        if (enRepisa || r > 0) {
            if (f) {
                repisa.mover(f[0], -f[1]);
            } else if (k.key === Qt.Key_Return || k.key === Qt.Key_Enter || k.key === Qt.Key_Space) {
                bajar(repisa.cual);
            } else if (k.key === Qt.Key_Delete && !k.isAutoRepeat) {
                repisa.tirar();
            } else if (k.key === Qt.Key_Escape && repisa.seguro) {
                repisa.seguro = false;           // mejor no
            } else if (k.key === Qt.Key_Escape || k.key === Qt.Key_M) {
                bajar(efecto.cubo);
            }
            return;
        }
        if (f) {
            ver(Giro.vecina(e, f[0], f[1]));
            efecto.sabeGirar = true;
        } else if (k.key >= Qt.Key_1 && k.key <= Qt.Key_6) {
            ver(k.key - Qt.Key_1);
        } else if (k.key === Qt.Key_Return || k.key === Qt.Key_Enter || k.key === Qt.Key_Space) {
            if (!taller) {
                entrar();
            }
        } else if (k.key === Qt.Key_Escape) {
            if (taller) {
                taller = false;
            } else {
                volver();
            }
        } else if (k.key === Qt.Key_D) {
            tirar();
        } else if (k.key === Qt.Key_P) {
            taller = !taller && cara && !cara.vacia;
        } else if (k.key === Qt.Key_M) {
            subir();
        } else {
            k.accepted = false;
        }
    }

    // ── Lo que se lee ────────────────────────────────────────────────────────
    Item {
        id: letreros
        anchors.fill: parent
        readonly property bool toca: escena.modo === "cubo" && !escena.enRepisa && escena.r <= 0
        visible: escena.principal && opacity > 0
        enabled: toca
        opacity: toca ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: escena.quieto ? 0 : escena.modo === "cubo" ? 320 : 140 } }

        Ficha {
            id: ficha
            u: escena.u
            cara: escena.cara
            lugar: escena.mirada
            pensando: escena.pensando
            aviso: escena.aviso
            quieto: escena.quieto
            visible: opacity > 0
            opacity: escena.taller ? 0 : 1
            enabled: !escena.taller
            width: escena.parada ? parent.width * 0.86 : Math.max(330, Math.min(640 * escena.u, parent.width * 0.34))
            x: escena.parada ? parent.width * 0.07 : parent.width - width - parent.width * 0.06
            y: escena.parada ? parent.height * 0.49 : (parent.height - height) / 2 - 20 * escena.u
            retratos: objeto.retratos
            caras: escena.caras
            onEntrar: escena.entrar()
            onPersonalizar: if (escena.cara.vacia) escena.estrenar(); else escena.taller = true
            onVer: (i) => i === escena.mirada ? escena.entrar() : escena.ver(i)
            Behavior on opacity { NumberAnimation { duration: escena.quieto ? 0 : 180 } }
        }
        Taller {
            id: panel
            u: escena.u
            cara: escena.cara
            lugar: escena.mirada
            caras: escena.caras
            retratos: objeto.retratos
            quieto: escena.quieto
            visible: opacity > 0
            opacity: escena.taller ? 1 : 0
            enabled: escena.taller
            width: escena.parada ? parent.width : Math.max(400, Math.min(620 * escena.u, parent.width * 0.44))
            height: escena.parada ? parent.height * 0.54 : parent.height
            x: escena.parada ? 0 : parent.width - width + (escena.taller ? 0 : 40)
            y: escena.parada ? parent.height - height : 0
            onListo: { escena.taller = false; escena.forceActiveFocus(); }
            onVestir: (cambios) => {
                efecto.vestir(escena.cara.id, cambios);
                if (cambios.luz || cambios.marco) {
                    escena.late = 0.6;
                }
            }
            onAjustar: (cambios) => efecto.ajustar(escena.cara.id, cambios)
            onCambiar: (con) => {
                escena.cambiando = escena.cara.id;
                efecto.golpe(0.3, 90);
                efecto.pedir("CambiarLugar", "(sii)", [efecto.suyo.id, escena.mirada, con], efecto.recibir);
            }
            onNotas: (si) => {
                efecto.pedir("Notas", "(b)", [si], efecto.recibir);
            }
            onVaciar: {
                escena.taller = false;
                escena.forceActiveFocus();
                efecto.golpe(0.4, 60);
                efecto.pedir("Vaciar", "(s)", [escena.cara.id], efecto.recibir);
            }
            Behavior on opacity { NumberAnimation { duration: escena.quieto ? 0 : 200 } }
            Behavior on x { NumberAnimation { duration: escena.quieto ? 0 : 300; easing.type: Easing.OutCubic } }
        }

        Tecla {
            x: 26 * escena.u
            y: 26 * escena.u
            u: escena.u
            icono: "volver"
            color: escena.luz
            Accessible.name: efecto.t("Volver a donde estabas", "Back to where you were")
            onTocada: escena.volver()
        }
        Tecla {
            x: 26 * escena.u + implicitHeight + 16 * escena.u
            y: 26 * escena.u
            u: escena.u
            icono: "dado"
            texto: efecto.t("Que decida el Cubo", "Let the Cube decide")
            color: escena.luz
            onTocada: escena.tirar()
        }
        Tecla {
            x: parent.width - width - 26 * escena.u
            y: 26 * escena.u
            u: escena.u
            visible: opacity > 0
            opacity: escena.taller ? 0 : 1
            icono: "repisa"
            texto: efecto.t("Mis cubos", "My cubes")
            color: escena.luz
            onTocada: escena.subir()
            Behavior on opacity { NumberAnimation { duration: escena.quieto ? 0 : 160 } }
        }
        Text {
            x: escena.xQuieto - width / 2
            y: parent.height - 64 * escena.u
            visible: !escena.parada || !escena.taller
            opacity: efecto.sabeGirar ? 0 : 0.86
            text: efecto.t("Arrástralo para girarlo, o usa las flechas", "Drag it to spin it, or use the arrow keys")
            color: "#cfc6ec"
            font { family: "Tomorrow"; pixelSize: Math.max(13, Math.round(16 * escena.u)) }
            Behavior on opacity { NumberAnimation { duration: 700 } }
        }
    }
    Repisa {
        id: repisa
        anchors.fill: parent
        visible: escena.principal && escena.r > 0
        enabled: escena.enRepisa && escena.r >= 1
        opacity: Math.max(0, Math.min(1, escena.r * 1.7 - 0.7))
        u: escena.u
        cubos: efecto.datos ? efecto.datos.cubos : []
        caben: efecto.datos ? efecto.datos.caben : 6
        volando: escena.r < 1 ? efecto.cubo : -1
        objeto: objeto
        parada: escena.parada
        quieto: escena.quieto
        onEscoger: (i) => escena.bajar(i)
        onVolver: escena.bajar(efecto.cubo)
        onGolpe: (fuerza) => efecto.golpe(fuerza, 70)
        onAgregar: efecto.pedir("Agregar", "(s)", [""], (texto) => {
            efecto.recibir(texto);
            repisa.cual = efecto.datos.cubos.length - 1;
        })
        onQuitar: (i) => {
            efecto.golpe(0.3, 52);
            if (efecto.cubo >= i) {
                efecto.cubo = Math.max(0, efecto.cubo - 1);
            }
            efecto.pedir("Quitar", "(s)", [efecto.datos.cubos[i].id], efecto.recibir);
        }
        onBautizar: (i, nombre) => efecto.pedir("Bautizar", "(ss)", [efecto.datos.cubos[i].id, nombre], efecto.recibir)
    }
}
