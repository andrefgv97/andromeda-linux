/*
    Phantom, la cara 4 del Cubo: un teatro vacío y a oscuras. Solo se ve lo que toca tu luz.

    En los teatros, cuando ya no hay nadie, se deja un foco prendido en medio del foro: la luz del
    fantasma. En la puerta hay cuatro cerrojos (el micrófono, la cámara, el portapapeles y las memorias
    USB), bordado en el telón está el camino que sigue tu conexión por Tor, y por la mirilla se sale a
    ver la web sin que nadie te vea. En la pizarra se escribe con gis: no se guarda, y al salir se
    vuelve polvo.

    Los cerrojos y el camino los maneja andromeda-cubo.service (ver cerrojos.py).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtMultimedia
import QtQuick
import QtQuick.Effects
import QtQuick.Window
import org.andromeda.cara
import org.andromeda.estilo
import org.kde.kirigami as Kirigami
import org.kde.plasma.workspace.dbus as DBus
import "../comun"

Window {
    id: raiz

    readonly property bool quieto: Kirigami.Units.longDuration < 1      // sin animaciones, como se eligió en Preferencias
    readonly property var a: servicio.ajustes
    readonly property var abiertos: Array.isArray(a.abiertos) ? a.abiertos : []

    property var camino: ({ activo: false, tor: false, avance: 0, paises: [] })
    property bool pidiendo: false                // la contraseña para encender Tor
    property bool saliendo: false
    property bool lista: false
    property string dicho: ""                    // el letrero de abajo: lo que pasó
    property string explica: ""                  // y lo que explica de aquello en lo que estás

    visible: true
    visibility: Window.FullScreen
    width: 1600
    height: 900
    minimumWidth: 720
    minimumHeight: 480
    color: "#030206"
    title: "Phantom"

    Servicio { id: servicio; cara: "fantasma"; onFuera: raiz.salir(true) }

    Component.onCompleted: {
        Cara.reservada(true);
        servicio.entrar((d) => {
            if (d.error) {
                decir(Estilo.t("El Cubo no contestó: los cerrojos no están puestos.", "The Cube did not answer: the locks are not on."), 9);
            }
            foro.coser();
            verCamino();
        });
    }

    function decir(texto, segundos) {
        dicho = texto;
        calla.interval = (segundos || 4) * 1000;
        calla.restart();
    }
    Timer { id: calla; onTriggered: raiz.dicho = "" }

    // ── El camino por Tor ────────────────────────────────────────────────────
    function recibirCamino(d) {
        if (d.error && d.activo === undefined) {
            return;
        }
        if (d.activo) {
            pidiendo = false;
        }
        if (JSON.stringify(d) === JSON.stringify(camino)) {
            return;
        }
        const antes = foro.huella;
        camino = d;
        if (foro.huella !== antes) {
            foro.coser();
        }
    }

    function verCamino() {
        servicio.pedir(".Fantasma", "Camino", "", [], recibirCamino);
    }
    Timer { interval: raiz.camino.activo && raiz.camino.avance >= 100 ? 5000 : 1500; repeat: true; running: raiz.active && servicio.listo && !raiz.saliendo; onTriggered: raiz.verCamino() }

    function jalarCordon() {
        jala.restart();
        cordon.play();
        if (!camino.activo) {
            pidiendo = true;
            seRinde.restart();
            decir(Estilo.t("Escribe tu contraseña en la ventana que se abre: Tor es para todo el equipo.", "Type your password in the window that opens: Tor is for the whole computer."), 8);
            servicio.pedir(".Fantasma", "Tor", "(b)", [new DBus.bool(true)], null);
        } else if (camino.avance >= 100) {
            decir(Estilo.t("Otro camino, para lo que abras desde ahora.", "Another path, for whatever you open from now on."));
            servicio.pedir(".Fantasma", "OtroCamino", "", [], recibirCamino);
        } else {
            decir(Estilo.t("Tor todavía se está conectando.", "Tor is still connecting."));
        }
    }
    // Si cerraste la ventana de la contraseña, el cordón vuelve a ofrecerlo.
    Timer { id: seRinde; interval: 60000; onTriggered: raiz.pidiendo = false }

    function apagarTor() {
        decir(Estilo.t("Escribe tu contraseña para apagar Tor en todo el equipo.", "Type your password to turn Tor off for the whole computer."), 8);
        servicio.pedir(".Fantasma", "Tor", "(b)", [new DBus.bool(false)], null);
    }

    function asomarse() {
        decir(camino.activo ? Estilo.t("El Navegador Phantom sale por el Tor del equipo.", "The Phantom Browser goes out through the computer’s Tor.") : Estilo.t("El Navegador Phantom trae su propio Tor.", "The Phantom Browser brings its own Tor."), 6);
        servicio.pedir(".Fantasma", "Navegador", "", [], null);
    }

    // ── Los cerrojos ─────────────────────────────────────────────────────────
    readonly property var cerrojos: {
        const si = Estilo.t("cerrado", "locked"), no = Estilo.t("abierto", "open"), va = Estilo.t("cerrando…", "locking…"), falla = Estilo.t("sin cerrar", "not locked");
        const estados = { cerrado: si, abierto: no, cerrando: va, no: falla };
        return [
            { id: "microfono", nombre: Estilo.t("Micrófono", "Microphone"), estados: estados,
              cerrado: Estilo.t("Nadie te oye: todos los micrófonos están callados.", "Nobody hears you: every microphone is muted."),
              abierto: Estilo.t("Alguien podría oírte.", "Someone could hear you."),
              no: Estilo.t("Un micrófono tiene voz. Toca el cerrojo para callarlo otra vez.", "A microphone is live. Touch the lock to mute it again.") },
            { id: "camara", nombre: Estilo.t("Cámara", "Camera"), estados: estados,
              cerrado: Estilo.t("Nadie te ve: ningún programa puede abrir la cámara.", "Nobody sees you: no program can open the camera."),
              abierto: Estilo.t("Alguien podría verte.", "Someone could see you."),
              no: Estilo.t("La cámara no se dejó cerrar. Tápala.", "The camera would not lock. Cover it.") },
            { id: "portapapeles", nombre: Estilo.t("Portapapeles", "Clipboard"), estados: estados,
              cerrado: Estilo.t("De la pizarra no se copia nada.", "Nothing gets copied off the slate."),
              abierto: Estilo.t("Lo que copies de la pizarra no entra al historial, y se olvida en medio minuto.", "What you copy off the slate stays out of the history, and is forgotten in half a minute."), no: "" },
            { id: "usb", nombre: Estilo.t("Memorias USB", "USB drives"), estados: estados,
              cerrado: Estilo.t("Las memorias que conectes no entran. Las que ya estaban, siguen.", "Drives you plug in stay out. The ones already in, stay in."),
              abierto: Estilo.t("Las memorias que conectes entran como siempre.", "Drives you plug in work as usual."),
              no: Estilo.t("No se pudieron cerrar las memorias USB.", "The USB drives could not be locked.") }
        ];
    }

    function comoEsta(id) {
        if (abiertos.includes(id)) {
            return "abierto";
        }
        if (id === "portapapeles") {
            return "cerrado";
        }
        if (servicio.puesto[id] === undefined || servicio.esperando.includes(id)) {
            return "cerrando";
        }
        return servicio.puesto[id] ? "cerrado" : "no";
    }

    function tocarCerrojo(c) {
        const como = comoEsta(c.id), sin = abiertos.filter((x) => x !== c.id);
        if (como === "no") {
            // Abrir y volver a cerrar: así se vuelve a intentar.
            servicio.ajustar({ abiertos: [...sin, c.id] });
            servicio.ajustar({ abiertos: sin });
            cierra.play();
            return;
        }
        const abre_ = como !== "abierto";
        servicio.ajustar({ abiertos: abre_ ? [...sin, c.id] : sin });
        (abre_ ? abre : cierra).play();
        decir(abre_ ? c.abierto : c.cerrado, 5);
        if (!abre_ && c.id === "portapapeles") {
            Cara.olvidar();
        }
    }

    // ── La pizarra ───────────────────────────────────────────────────────────
    function copiar(corta) {
        if (!nota.selectedText) {
            return;
        }
        if (!abiertos.includes("portapapeles")) {
            decir(Estilo.t("El portapapeles está cerrado: de aquí no sale nada.", "The clipboard is locked: nothing leaves here."));
            return;
        }
        Cara.copiarEnSecreto(nota.selectedText);
        if (corta) {
            nota.remove(nota.selectionStart, nota.selectionEnd);
        }
        decir(Estilo.t("Copiado. Se olvida en medio minuto.", "Copied. Forgotten in half a minute."));
    }

    // ── Salir ────────────────────────────────────────────────────────────────
    // «yaFuera»: ya estás en otra cara. Si esta ventana le dijera al Cubo que sales, te sacaría de esa.
    function salir(yaFuera, deGolpe) {
        if (saliendo) {
            return;
        }
        saliendo = true;
        prisa.start();
        Cara.olvidar();
        const barre = !deGolpe && yaFuera !== true && !quieto && nota.text.trim() !== "";
        let faltan = barre ? 2 : 1;
        const listo = () => --faltan === 0 && irse();
        if (barre) {
            nota.focus = false;
            foro.irA(foro.pizarraX, foro.pizarraY - 40);
            sePolvea.finished.connect(listo);
            sePolvea.start();
            suenaPolvo.play();
        } else {
            nota.clear();
        }
        if (deGolpe) {
            raiz.visible = false;
            servicio.pedir(".Fantasma", "CerrarNavegador", "", [], null);
        }
        if (yaFuera === true) {
            listo();
        } else {
            servicio.salir(listo);
        }
    }

    function alCubo() {
        if (!saliendo) {
            servicio.girar(raiz, salir);
        }
    }

    function irse() {
        nota.clear();
        lista = true;
        Qt.quit();
    }

    // Al terminar el programa, Qt le pregunta a la ventana si se puede cerrar: ahora sí.
    onClosing: (cierre) => {
        if (!lista) {
            cierre.accepted = false;
            salir();
        }
    }
    // Si el servicio no contesta al salir, no se queda encerrada.
    Timer { id: prisa; interval: 6000; onTriggered: raiz.irse() }

    // La vuelven a abrir desde el menú: ya está al frente, no hay nada más que hacer.
    function llamada(argumento) {
    }

    SoundEffect { id: cierra; source: "sonidos/cierra.wav" }
    SoundEffect { id: abre; source: "sonidos/abre.wav" }
    SoundEffect { id: cordon; source: "sonidos/cordon.wav" }
    SoundEffect { id: suenaFoco; source: "sonidos/foco.wav" }
    SoundEffect { id: suenaPolvo; source: "sonidos/polvo.wav" }
    SoundEffect { id: suenaSudo; source: "sonidos/asoma.wav" }

    // ── El foro ──────────────────────────────────────────────────────────────
    // Se mide en sus propias unidades: en una pantalla de 1080 renglones, una es un pixel.
    Item {
        id: foro

        readonly property real u: Math.max(0.42, Math.min(raiz.height / 1080, raiz.width / 1700))
        readonly property real fino: u * Screen.devicePixelRatio       // pixeles de la pantalla por unidad
        readonly property bool quieto: raiz.quieto

        width: raiz.width / u
        height: raiz.height / u
        scale: u
        transformOrigin: Item.TopLeft

        readonly property real piso: height - 150
        readonly property real ala: width - 830                          // aquí acaba el telón y empieza el muro
        readonly property real puertaX: ala + 280
        readonly property real letreroY: piso - 750
        readonly property real cerrojoX: ala + 186
        readonly property var cerrojoY: [0, 1, 2, 3].map((i) => piso - 512 + i * 114)
        readonly property real lamparaX: ala + 42
        readonly property real bulboY: piso - 408
        readonly property real cordonX: ala - 62
        readonly property real cordonY: 352
        readonly property real mirillaX: ala - 122
        readonly property real mirillaY: 0.5 * (cordonY + 60 + piso - 110) + 24
        readonly property real cristalX: ala + 548
        readonly property real cristalY: piso - 82
        readonly property real dadoX: width - 92
        readonly property real dadoY: piso + 66
        property real jalon: 0

        // ── Lo que dicen los bordados ──
        readonly property bool conTor: raiz.camino.activo && raiz.camino.tor && raiz.camino.avance >= 100
        readonly property bool solo: conTor && como.every((c) => c === "cerrado")
        readonly property var cerrojos: raiz.cerrojos
        readonly property var como: raiz.cerrojos.map((c) => raiz.comoEsta(c.id))
        readonly property string dice: {
            const c = raiz.camino;
            if (conTor) {
                return Estilo.t("Nadie en el camino sabe las dos cosas: quién eres y a dónde vas.", "No one along the way knows both things: who you are and where you are going.");
            }
            if (c.activo) {
                return Estilo.t("Tor se está conectando: %1 %. Mientras tanto, nada sale del equipo.", "Tor is connecting: %1%. Meanwhile, nothing leaves the computer.").arg(c.avance);
            }
            return Estilo.t("Tu conexión va directa: cada página ve desde dónde entras.", "Your connection goes straight there: every page sees where you come from.");
        }
        readonly property string cordonDice: raiz.camino.activo ? Estilo.t("Cambiar de camino", "Change the path") : raiz.pidiendo ? Estilo.t("Esperando…", "Waiting…") : Estilo.t("Ir por Tor", "Go through Tor")
        readonly property string apagarDice: raiz.camino.activo ? Estilo.t("Apagar Tor", "Turn Tor off") : ""

        // El dibujo del camino sale de los países: el mismo camino, la misma constelación.
        readonly property string huella: raiz.camino.activo + "|" + (raiz.camino.paises || []).join("|")
        readonly property var estrellas: {
            let n = 7;
            for (const c of huella) {
                n = (n * 33 + c.charCodeAt(0)) % 100003;
            }
            const suerte = () => (n = (n * 7621 + 1) % 100003) / 100003;
            const x0 = 122, y0 = cordonY + 60, w = mirillaX - x0, h = piso - 150 - y0;
            const tu = { x: x0, y: y0 + h * 0.66, nombre: Estilo.t("Tú", "You"), papel: "", lado: "iz", orilla: true,
                         sabe: raiz.camino.activo ? Estilo.t("Tu proveedor de internet ve que usas Tor, pero no a dónde vas.", "Your internet provider sees that you use Tor, but not where you are going.") : Estilo.t("Tu proveedor de internet ve a dónde vas.", "Your internet provider sees where you are going.") };
            const p = raiz.camino.activo ? raiz.camino.paises || [] : [];
            const pagina = { x: mirillaX, y: mirillaY, nombre: Estilo.t("La página", "The page"), papel: "", lado: "de", mirilla: true, orilla: true };
            if (p.length < 3) {
                return [tu, pagina];
            }
            const medio = [
                { x: x0 + w * (0.24 + suerte() * 0.06), y: y0 + h * (0.24 + suerte() * 0.18), nombre: p[0], papel: Estilo.t("entrada", "entry"), alta: true, sabe: Estilo.t("La entrada sabe quién eres, pero no a dónde vas.", "The entry knows who you are, but not where you are going.") },
                { x: x0 + w * (0.47 + suerte() * 0.06), y: y0 + h * (0.72 + suerte() * 0.16), nombre: p[1], papel: Estilo.t("en medio", "middle"), sabe: Estilo.t("El de en medio no sabe ninguna de las dos cosas.", "The one in the middle knows neither thing.") },
                { x: x0 + w * (0.70 + suerte() * 0.05), y: y0 + h * (0.24 + suerte() * 0.18), nombre: p[2], papel: Estilo.t("salida", "exit"), alta: true, sabe: Estilo.t("La salida sabe a dónde vas, pero no quién eres. La página cree que estás aquí.", "The exit knows where you are going, but not who you are. The page thinks you are here.") }
            ];
            return [tu, ...medio, pagina];
        }
        readonly property var puntadas: {
            const sale = [], paso = raiz.camino.activo ? 15.5 : 25;
            for (let i = 1; i < estrellas.length; ++i) {
                const de = estrellas[i - 1], b = estrellas[i], dx = b.x - de.x, dy = b.y - de.y, largo = Math.hypot(dx, dy), desde = 30, hasta = largo - (b.mirilla ? 74 : 30);
                const n = Math.max(1, Math.floor((hasta - desde) / paso));
                for (let j = 0; j <= n; ++j) {
                    const t = (desde + (hasta - desde) * j / n) / largo;
                    sale.push({ x: de.x + dx * t, y: de.y + dy * t, r: Math.atan2(dy, dx) * 180 / Math.PI });
                }
            }
            return sale;
        }
        property real cosidas: 0
        function coser() {
            cose.restart();
        }
        NumberAnimation { id: cose; target: foro; property: "cosidas"; from: 0; to: 1; duration: raiz.quieto ? 1 : 1700; easing.type: Easing.InOutSine }

        // ── La luz que llevas ──
        readonly property var tintes: ({ luna: Qt.vector3d(0.745, 0.690, 1.0), vela: Qt.vector3d(1.0, 0.690, 0.390), neon: Qt.vector3d(0.330, 0.900, 1.0) })
        readonly property string tinte: raiz.a.tinte || "luna"
        readonly property var cristales: [{ id: "luna", nombre: Estilo.t("Luz de luna", "Moonlight") }, { id: "vela", nombre: Estilo.t("Luz de vela", "Candlelight") }, { id: "neon", nombre: Estilo.t("Luz de neón", "Neon light") }]
        property vector3d color: tintes[tinte] || tintes.luna
        Behavior on color { Vector3dAnimation { duration: raiz.quieto ? 0 : 420 } }
        property real radio: 330 * (({ chico: 0.72, medio: 1, grande: 1.5 })[raiz.a.farol || "medio"] || 1) * (escribiendo ? 1.2 : 1)
        Behavior on radio { NumberAnimation { duration: raiz.quieto ? 0 : 320; easing.type: Easing.OutCubic } }
        property real luzX: ala * 0.36
        property real luzY: 170
        property real vaX: luzX
        property real vaY: luzY
        property real fuerza: 0
        NumberAnimation on fuerza { from: 0; to: 1; duration: raiz.quieto ? 1 : 1100; easing.type: Easing.InOutSine; running: true }

        function irA(x, y) {
            vaX = x;
            vaY = y;
        }
        function cambiarFarol(d) {
            const v = ["chico", "medio", "grande"], i = v.indexOf(raiz.a.farol || "medio") + d;
            if (v[i]) {
                servicio.ajustar({ farol: v[i] });
            }
        }

        // La luz del teatro, la del foco.
        property bool prendido: false
        property real foco: prendido ? 1 : 0
        Behavior on foco { NumberAnimation { duration: raiz.quieto ? 0 : foro.prendido ? 520 : 260; easing.type: Easing.OutQuad } }

        // ── La pizarra ──
        readonly property bool escribiendo: nota.activeFocus
        property real cerca: escribiendo ? 1 : 0
        Behavior on cerca { NumberAnimation { duration: raiz.quieto ? 0 : 420; easing.type: Easing.InOutCubic } }
        readonly property real pizarraS: 1 + 0.62 * cerca
        readonly property real pizarraX: (width - 195) * (1 - cerca) + width * 0.5 * cerca
        readonly property real pizarraY: (piso - 370) * (1 - cerca) + height * 0.5 * cerca
        property real polvo: 0
        NumberAnimation { id: sePolvea; target: foro; property: "polvo"; from: 0; to: 1; duration: 1250 }

        // ── Sudo, debajo de su sábana ──
        // Huye de la luz por detrás del telón, y se le nota. A la cuarta se cansa.
        readonly property var escondites: [[0.30, piso - 128], [0.62, piso - 108], [0.86, piso - 120], [0.12, 420], [0.55, 420]].map(([x, y]) => ({ x: ala * x, y: y }))
        property int donde: 1
        property int veces: 0
        property bool cansado: false
        property real huyendo: 0                 // 0 quieto; de 0 a 1, por detrás del telón
        property point desde: Qt.point(0, 0)
        property real susto: 0
        property real sudoX: escondites[donde].x
        property real sudoY: escondites[donde].y
        property real sudoAncho: 176
        property real presencia: 0
        readonly property bool alumbrado: Math.hypot(sudoX - luzX, sudoY - luzY) < radio * 0.62

        // ── El reloj ──
        property real tiempo: 0
        property real junta: 0
        property real va: 0                      // lo que viaja por el camino
        property real quietud: 0

        // Sin tarjeta gráfica (en una máquina virtual, por ejemplo) alumbrar tanto pixel cuesta: si los cuadros
        // tardan, se alumbran menos. Se mira al principio; después, solo mientras siga lento.
        property real nitidez: 1
        property real tarda: 0
        property int cuadros: 0
        function medir(dt) {
            tarda = cuadros ? tarda * 0.8 + dt * 0.2 : 0;
            if (++cuadros > 10 && tarda > 0.075 && nitidez > 0.5) {
                nitidez = nitidez > 0.8 ? 0.7 : 0.5;
                cuadros = 0;
            }
        }

        function paso(dt) {
            quietud += dt;
            if (raiz.quieto) {
                luzX = vaX;
                luzY = vaY;
                presencia = 1;
                return;
            }
            const k = 1 - Math.exp(-dt * 12), dx = vaX - luzX, dy = vaY - luzY;
            if (Math.abs(dx) + Math.abs(dy) > 0.2) {
                luzX += dx * k;
                luzY += dy * k;
            }
            // Lo demás se mueve despacio: treinta cuadros por segundo le sobran.
            junta += dt;
            if (junta < 0.032) {
                return;
            }
            dt = junta;
            junta = 0;
            tiempo += dt;
            if (cosidas >= 1) {
                va = (va + dt * (conTor ? 0.42 : 0.30)) % (estrellas.length - 1 + 1.4);
            }
            espantar(dt);
            // Al llegar, la luz enseña el lugar ella sola; en cuanto mueves el ratón, es tuya.
            if (guia >= 0) {
                paseo += dt;
                const parada = guion[guia];
                if (paseo > parada[2]) {
                    paseo = 0;
                    guia = guia + 1 < guion.length ? guia + 1 : -1;
                    irA(guion[Math.max(guia, 0)][0], guion[Math.max(guia, 0)][1]);
                }
            }
        }
        property int guia: 0
        property real paseo: 0
        readonly property var guion: [[ala * 0.36, 170, 2.6], [ala * 0.46, 0.5 * (cordonY + piso), 2.4], [cerrojoX + 90, piso - 350, 2.4]]

        function espantar(dt) {
            if (huyendo > 0) {
                huyendo = Math.min(1, huyendo + dt / 0.95);
                presencia = Math.max(0, presencia - dt * 5);
                const t = huyendo * huyendo * (3 - 2 * huyendo), fin = escondites[donde];
                sudoX = desde.x + (fin.x - desde.x) * t;
                sudoY = desde.y + (fin.y - desde.y) * t - 46 * Math.sin(Math.PI * t);
                if (huyendo >= 1) {
                    huyendo = 0;
                }
                return;
            }
            presencia = Math.min(1, presencia + dt * 1.5);
            sudoY = escondites[donde].y + 5 * Math.sin(tiempo * 1.4);
            susto = alumbrado && !cansado && presencia > 0.9 ? susto + dt : Math.max(0, susto - dt);
            if (susto > 0.62) {
                susto = 0;
                if (++veces >= 4) {
                    cansado = true;
                    raiz.decir(Estilo.t("Ya, ya. Me viste.", "All right, all right. You saw me."));
                    return;
                }
                desde = Qt.point(sudoX, sudoY);
                // A uno de los que quedan más lejos de la luz.
                const lejos = escondites.map((e, i) => [Math.hypot(e.x - luzX, e.y - luzY), i]).filter(([, i]) => i !== donde).sort((a, b) => b[0] - a[0]);
                donde = lejos[Math.floor(Math.random() * 3)][1];
                huyendo = 0.001;
                suenaSudo.play();
            }
        }

        FrameAnimation {
            running: raiz.visible && (raiz.active || raiz.saliendo)
            onTriggered: {
                foro.medir(frameTime);
                foro.paso(Math.min(0.05, frameTime));
            }
        }

        // ── Las capas que no se ven: con ellas se arma la escena ──
        Hilos { id: hilos; f: foro; width: foro.ala; height: foro.piso }
        ShaderEffectSource { id: capaHilos; width: 1; height: 1; sourceItem: hilos; hideSource: true; textureSize: Qt.size(Math.ceil(hilos.width * foro.fino * foro.nitidez), Math.ceil(hilos.height * foro.fino * foro.nitidez)) }
        ShaderEffectSource { id: capaLetras; width: 1; height: 1; sourceItem: renglones; hideSource: true; textureSize: Qt.size(Math.ceil(280 * foro.fino * 1.62), Math.ceil(386 * foro.fino * 1.62)) }
        Image { id: granoSuelto; source: "imagenes/grano.webp"; width: 512; height: 512 }
        ShaderEffectSource { id: capaGrano; width: 1; height: 1; sourceItem: granoSuelto; hideSource: true; wrapMode: ShaderEffectSource.Repeat; mipmap: true; textureSize: Qt.size(512, 512) }
        Utileria { id: colores; f: foro; relieve: false; hilos: capaHilos; letras: capaLetras; grano: capaGrano; anchors.fill: parent }
        Utileria { id: relieves; f: foro; relieve: true; hilos: capaHilos; letras: capaLetras; grano: capaGrano; anchors.fill: parent }
        ShaderEffectSource { id: capaColores; width: 1; height: 1; sourceItem: colores; hideSource: true; textureSize: Qt.size(Math.ceil(foro.width * foro.fino * foro.nitidez), Math.ceil(foro.height * foro.fino * foro.nitidez)) }
        ShaderEffectSource { id: capaRelieves; width: 1; height: 1; sourceItem: relieves; hideSource: true; textureSize: capaColores.textureSize }
        Pieza { id: sudo; visible: false; cual: "sudo"; relieve: false }
        Pieza { id: sudoR; visible: false; cual: "sudo"; relieve: true }

        // ── La escena, ya con luz ──
        ShaderEffect {
            id: noche

            anchors.fill: parent
            blending: false
            fragmentShader: "sombras/noche.frag.qsb"
            layer { enabled: foro.nitidez < 1; smooth: true; textureSize: capaColores.textureSize }
            property var lienzo: capaColores
            property var relieve: capaRelieves
            property var grano: capaGrano
            property var espectro: sudo
            property var espectroR: sudoR

            property real tiempo: foro.tiempo
            property real ala: foro.ala
            property real piso: foro.piso
            property size medida: Qt.size(foro.width, foro.height)
            property point centro: Qt.point(foro.puertaX, 0)
            property vector4d farol: Qt.vector4d(foro.luzX, foro.luzY, 0.62 * foro.radio + 30, foro.radio)
            property vector4d tinte: Qt.vector4d(foro.color.x, foro.color.y, foro.color.z, foro.fuerza * (1 - 0.30 * foro.cerca) * (foro.tinte === "vela" && !foro.quieto ? 1 + 0.045 * Math.sin(foro.tiempo * 9) * Math.sin(foro.tiempo * 5.3) : 1))
            property vector4d foco: Qt.vector4d(foro.lamparaX, foro.bulboY, 210, foro.foco)
            property vector4d salida: Qt.vector4d(foro.puertaX, foro.letreroY, 108, 1)
            property vector4d ojal: Qt.vector4d(foro.mirillaX, foro.mirillaY, 46, 0.55 + 0.45 * publico.abre)
            property vector4d pulso: Qt.vector4d(foro.pulso.x, foro.pulso.y, 58, foro.pulso.z)
            property vector4d ojos: Qt.vector4d(...foro.rendijas)
            property vector4d ojosy: Qt.vector4d(...foro.cerrojoY)
            property real ojosx: foro.cerrojoX
            property vector4d bulto: Qt.vector4d(foro.sudoX, foro.sudoY + 6, 80, foro.huyendo > 0 ? 100 * Math.min(1, 4 * foro.huyendo, 4 * (1 - foro.huyendo)) : 0)
            property vector4d sudo: Qt.vector4d(foro.sudoX, foro.sudoY, foro.sudoAncho, foro.sudoAncho * 1.16)
            property real presencia: foro.presencia
            property vector4d pizarra: Qt.vector4d(foro.pizarraX, foro.pizarraY, 166 * foro.pizarraS, 221 * foro.pizarraS)
            property real cerca: foro.cerca
        }

        readonly property vector3d pulso: {
            const e = estrellas, s = Math.min(e.length - 1.001, va), i = Math.floor(s), t = s - i;
            if (raiz.quieto || cosidas < 1) {
                return Qt.vector3d(0, 0, 0);
            }
            return Qt.vector3d(e[i].x + (e[i + 1].x - e[i].x) * t, e[i].y + (e[i + 1].y - e[i].y) * t, Math.max(0, 1 - Math.max(0, va - e.length + 1) * 2.2));
        }
        readonly property var rendijas: como.map((c) => c === "abierto" || c === "no" ? 1 : 0)

        // Con la pizarra cerca, lo que brilla detrás no se ve a través de ella.
        function tapado(x, y) {
            return cerca > 0 && Math.abs(x - pizarraX) < 176 * pizarraS && Math.abs(y - pizarraY) < 232 * pizarraS ? 1 - cerca : 1;
        }

        // ── Lo que da luz ──
        ShaderEffect {
            id: publico
            property real tiempo: foro.tiempo
            property real abre: tocaMirilla.containsMouse || tocaMirilla.activeFocus ? 1 : 0
            Behavior on abre { NumberAnimation { duration: raiz.quieto ? 0 : 260; easing.type: Easing.OutCubic } }
            property point mira: Qt.point(Math.max(-1, Math.min(1, (foro.luzX - foro.mirillaX) / 420)), Math.max(-1, Math.min(1, (foro.luzY - foro.mirillaY) / 420)))
            x: foro.mirillaX - width / 2
            y: foro.mirillaY - height / 2
            width: 62
            height: 62
            opacity: foro.tapado(foro.mirillaX, foro.mirillaY)
            fragmentShader: "sombras/publico.frag.qsb"
        }
        Halo { x: foro.mirillaX - 80; y: foro.mirillaY - 80; width: 160; height: 160; de: "#ffb56a"; fuerza: (0.10 + 0.14 * publico.abre) * publico.opacity; centro: 0.30 }
        Halo { x: foro.pulso.x - 24; y: foro.pulso.y - 24; width: 48; height: 48; de: "#d9d0ff"; fuerza: foro.pulso.z * foro.tapado(foro.pulso.x, foro.pulso.y); centro: 0.07; rayos: 0.6 }
        Repeater {
            model: 4
            Halo { required property int index; x: foro.cerrojoX - 34; y: foro.cerrojoY[index] - 24; width: 68; height: 68; de: "#ffc987"; fuerza: 0.85 * foro.rendijas[index]; centro: 0.10; Behavior on fuerza { NumberAnimation { duration: 260 } } }
        }
        // Los ojos de Sudo, en lo oscuro.
        Repeater {
            model: 2
            Halo {
                required property int index
                x: foro.sudoX + (index ? 1 : -1) * 0.113 * foro.sudoAncho - 38
                y: foro.sudoY - 0.182 * foro.sudoAncho - 38
                width: 76
                height: 76
                de: "#35d8f2"
                centro: 0.13
                fuerza: foro.presencia * (foro.tiempo % 4.6 < 0.13 ? 0 : 1) * (1 - Math.max(foro.foco, foro.asomado)) * 0.95
            }
        }
        property real asomado: alumbrado ? 1 : 0
        Behavior on asomado { NumberAnimation { duration: 200 } }

        // El foco: su vidrio y su resplandor.
        Halo { x: foro.lamparaX - 210; y: foro.bulboY - 210; width: 420; height: 420; de: "#ffb45c"; fuerza: 1.15 * foro.foco; centro: 0.085 }

        // El letrero de salida: vidrio rojo con las letras caladas.
        Item {
            id: letrero
            x: foro.puertaX - 113
            y: foro.letreroY - 27
            width: 226
            height: 54
            Rectangle {
                anchors.fill: parent
                radius: 3
                gradient: Gradient {
                    GradientStop { position: 0; color: "#3b0507" }
                    GradientStop { position: 0.5; color: "#5c0a0b" }
                    GradientStop { position: 1; color: "#360405" }
                }
            }
            Text {
                id: letras
                anchors.centerIn: parent
                text: Estilo.t("SALIDA", "EXIT")
                color: "#ff5a4a"
                font { family: "B612"; bold: true; pixelSize: 40; letterSpacing: 7 }
            }
            MultiEffect { source: letras; anchors.fill: letras; autoPaddingEnabled: true; blurEnabled: true; blur: 1; blurMax: 32; brightness: 0.25; saturation: 0.3; opacity: 0.95 }
            Text { anchors.centerIn: parent; text: letras.text; font: letras.font; color: "#ffd9cf"; opacity: 0.88 }
            // El reflejo del vidrio.
            Rectangle { x: 3; y: 2; width: parent.width - 6; height: 17; radius: 2; gradient: Gradient { GradientStop { position: 0; color: "#30ffffff" } GradientStop { position: 1; color: "#00ffffff" } } }
        }

        // ── Lo que se dice ──
        Text {
            id: abajo
            readonly property string que: raiz.explica || raiz.dicho
            property string queda: ""
            onQueChanged: if (que) { queda = que; }
            anchors.horizontalCenter: parent.horizontalCenter
            y: foro.height - height - 14
            width: Math.min(foro.width - 420, 1200)
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.Wrap
            text: queda
            color: "#efeaff"
            style: Text.Outline
            styleColor: "#66000000"
            opacity: que ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 240 } }
            font { family: "IM FELL English"; italic: true; pixelSize: 33 }
            Accessible.role: Accessible.StatusBar
            Accessible.name: queda
        }

        // ── Las manos ────────────────────────────────────────────────────────
        HoverHandler {
            id: raton
            property point antes: Qt.point(-1, -1)
            cursorShape: foro.prendido ? Qt.ArrowCursor : Qt.BlankCursor
            onPointChanged: {
                const p = point.position;
                if (Math.abs(p.x - antes.x) + Math.abs(p.y - antes.y) < 1.5) {
                    return;
                }
                // El primer aviso llega sin que nadie lo haya movido.
                if (antes.x >= 0) {
                    foro.guia = -1;
                    foro.quietud = 0;
                    if (!foro.escribiendo) {
                        foro.irA(p.x, p.y);
                    }
                }
                antes = Qt.point(p.x, p.y);
            }
        }
        WheelHandler {
            property real junta: 0
            onWheel: (e) => {
                junta += e.angleDelta.y;
                if (Math.abs(junta) >= 120) {
                    foro.cambiarFarol(junta > 0 ? 1 : -1);
                    junta = 0;
                }
            }
        }
        TapHandler {
            acceptedButtons: Qt.RightButton
            onTapped: {
                const v = foro.cristales.map((f) => f.id);
                servicio.ajustar({ tinte: v[(v.indexOf(foro.tinte) + 1) % v.length] });
            }
        }

        component Mano: Toque {
            onMirado: (si) => {
                raiz.explica = si ? dice : raiz.explica === dice ? "" : raiz.explica;
                if (si && activeFocus && !containsMouse) {
                    foro.guia = -1;
                    foro.irA(x + width / 2, y + height / 2);
                }
            }
            onDiceChanged: if (containsMouse || activeFocus) { raiz.explica = dice; }
        }

        Item {
            id: manos
            anchors.fill: parent
            enabled: !raiz.saliendo

            Repeater {
                model: foro.estrellas
                Item {
                    required property var modelData
                    x: modelData.x - 60
                    y: modelData.y - (modelData.alta ? 78 : 32)
                    width: 120
                    height: 110
                    visible: !modelData.mirilla
                    HoverHandler { onHoveredChanged: raiz.explica = hovered ? parent.modelData.sabe : raiz.explica === parent.modelData.sabe ? "" : raiz.explica }
                }
            }
            Mano {
                x: foro.cordonX - 330
                y: foro.cordonY - 82
                width: 374
                height: 52
                nombre: foro.cordonDice
                dice: raiz.camino.activo ? Estilo.t("Cada página puede ir por su propio camino. Este es el último.", "Each page may take its own path. This is the latest one.") : Estilo.t("Todo el equipo saldrá por Tor, hasta que lo apagues.", "The whole computer will go out through Tor, until you turn it off.")
                onTocado: raiz.jalarCordon()
            }
            Mano {
                visible: raiz.camino.activo
                x: foro.cordonX - 200
                y: foro.cordonY - 28
                width: 160
                height: 36
                nombre: foro.apagarDice
                dice: Estilo.t("Tor sigue encendido aunque salgas de aquí, hasta que lo apagues.", "Tor stays on even if you leave here, until you turn it off.")
                onTocado: raiz.apagarTor()
            }
            Mano {
                id: tocaMirilla
                x: foro.mirillaX - 62
                y: foro.mirillaY - 62
                width: 124
                height: 124
                redondo: 62
                nombre: Estilo.t("Navegador Phantom", "Phantom Browser")
                dice: Estilo.t("La mirilla: asómate a la web sin que te vean. Abre el Navegador Phantom.", "The peephole: look out at the web unseen. Opens the Phantom Browser.")
                onTocado: raiz.asomarse()
            }
            Repeater {
                model: raiz.cerrojos
                Mano {
                    required property var modelData
                    required property int index
                    readonly property string esta: foro.como[index]
                    x: foro.cerrojoX - 40
                    y: foro.cerrojoY[index] - 50
                    width: 262
                    height: 100
                    nombre: modelData.nombre + ", " + modelData.estados[esta]
                    dice: esta === "cerrando" ? "" : modelData[esta]
                    onTocado: raiz.tocarCerrojo(modelData)
                }
            }
            Mano {
                x: foro.puertaX - 128
                y: foro.letreroY - 42
                width: 256
                height: 84
                nombre: Estilo.t("Salida rápida", "Quick exit")
                dice: Estilo.t("Salida rápida: borra la pizarra, cierra el Navegador Phantom y te saca de aquí.", "Quick exit: wipes the slate, closes the Phantom Browser and gets you out of here.")
                onTocado: raiz.salir(false, true)
            }
            Mano {
                x: foro.lamparaX - 56
                y: foro.bulboY - 88
                width: 112
                height: foro.piso + 84 - y
                redondo: 56
                nombre: foro.prendido ? Estilo.t("Apagar la luz", "Turn the light off") : Estilo.t("Encender la luz", "Turn the light on")
                dice: foro.prendido ? Estilo.t("Apagar la luz del teatro.", "Turn off the theatre light.") : Estilo.t("La luz del teatro, para ver todo junto.", "The theatre light, to see everything at once.")
                onTocado: {
                    foro.prendido = !foro.prendido;
                    suenaFoco.play();
                }
            }
            Repeater {
                model: foro.cristales
                Mano {
                    required property var modelData
                    required property int index
                    visible: foro.tinte !== modelData.id
                    x: foro.cristalX + index * 98 - 44
                    y: foro.cristalY - 48
                    width: 88
                    height: 96
                    nombre: modelData.nombre
                    dice: Estilo.t("%1. Con la rueda del ratón, tu luz crece.", "%1. The mouse wheel makes your light bigger.").arg(modelData.nombre)
                    onTocado: servicio.ajustar({ tinte: modelData.id })
                }
            }
            Mano {
                x: foro.dadoX - 56
                y: foro.dadoY - 56
                width: 112
                height: 112
                nombre: Estilo.t("Volver al Cubo", "Back to the Cube")
                dice: Estilo.t("Volver al Cubo. Al irte de aquí, lo que escribiste se vuelve polvo.", "Back to the Cube. When you leave, what you wrote turns to dust.")
                onTocado: raiz.alCubo()
            }

            // Con la pizarra cerca, tocar fuera la regresa a su clavo.
            MouseArea { anchors.fill: parent; visible: foro.cerca > 0.02; cursorShape: Qt.ArrowCursor; onClicked: soltarla.forceActiveFocus() }
            Item { id: soltarla }

            Item {
                x: foro.pizarraX - 185
                y: foro.pizarraY - 323
                width: 370
                height: 590
                scale: foro.pizarraS

                Item {
                    id: renglones
                    x: 45
                    y: 128
                    width: 280
                    height: 386
                    clip: true

                    Flickable {
                        id: rollo
                        x: 18
                        y: 14
                        width: 246
                        height: 358
                        contentHeight: nota.height
                        interactive: false

                        TextEdit {
                            id: nota
                            width: 246
                            wrapMode: TextEdit.Wrap
                            color: "#f4f3ee"
                            selectionColor: "#5a6a7c"
                            selectedTextColor: "#ffffff"
                            textFormat: TextEdit.PlainText
                            activeFocusOnTab: true
                            selectByMouse: true
                            inputMethodHints: Qt.ImhSensitiveData | Qt.ImhNoPredictiveText
                            font { family: "Kalam"; pixelSize: 21 }
                            Accessible.name: Estilo.t("Pizarra: lo que escribas no se guarda", "Slate: what you write is not saved")
                            onActiveFocusChanged: if (activeFocus) { foro.guia = -1; foro.irA(foro.width * 0.5, foro.height * 0.46); }
                            onCursorRectangleChanged: rollo.contentY = Math.max(0, Math.min(nota.height - rollo.height, cursorRectangle.y < rollo.contentY ? cursorRectangle.y : cursorRectangle.y + cursorRectangle.height > rollo.contentY + rollo.height ? cursorRectangle.y + cursorRectangle.height - rollo.height : rollo.contentY))
                            Keys.priority: Keys.BeforeItem
                            Keys.onPressed: (e) => {
                                if (e.matches(StandardKey.Copy) || e.matches(StandardKey.Cut)) {
                                    raiz.copiar(e.matches(StandardKey.Cut));
                                    e.accepted = true;
                                } else if (e.key === Qt.Key_Escape) {
                                    soltarla.forceActiveFocus();
                                    e.accepted = true;
                                }
                            }
                            HoverHandler { cursorShape: Qt.IBeamCursor }
                            cursorDelegate: Rectangle { width: 2.4; radius: 1.2; color: "#f4f3ee"; visible: nota.activeFocus && late; property bool late: true; Timer { interval: 540; repeat: true; running: nota.activeFocus; onTriggered: parent.late = !parent.late } }
                        }
                    }
                    Text {
                        x: 18
                        y: 14
                        width: 246
                        visible: nota.text === "" && !nota.preeditText
                        wrapMode: Text.Wrap
                        color: "#a4ffffff"
                        text: Estilo.t("Escribe aquí lo que quieras. No se guarda, y al salir se vuelve polvo.", "Write whatever you like here. It is not saved, and when you leave it turns to dust.")
                        font: nota.font
                    }
                }
                // De lejos, toda la pizarra es un botón; de cerca, solo atrapa los clics fuera de lo escrito.
                MouseArea {
                    z: foro.escribiendo ? -1 : 1
                    x: 18
                    y: 100
                    width: 334
                    height: 440
                    hoverEnabled: true
                    cursorShape: foro.escribiendo ? Qt.IBeamCursor : Qt.PointingHandCursor
                    onClicked: {
                        nota.forceActiveFocus();
                        nota.cursorPosition = nota.length;
                    }
                    onContainsMouseChanged: {
                        const dice = Estilo.t("La pizarra: escribe con gis. No se guarda en ningún lado.", "The slate: write in chalk. It is not saved anywhere.");
                        raiz.explica = containsMouse && !foro.escribiendo ? dice : raiz.explica === dice ? "" : raiz.explica;
                    }
                }
            }
        }

        SequentialAnimation {
            id: jala
            NumberAnimation { target: foro; property: "jalon"; to: 30; duration: raiz.quieto ? 0 : 130; easing.type: Easing.OutQuad }
            NumberAnimation { target: foro; property: "jalon"; to: 0; duration: raiz.quieto ? 0 : 620; easing.type: Easing.OutElastic; easing.amplitude: 1.1; easing.period: 0.42 }
        }

        focus: true
        Keys.onEscapePressed: raiz.alCubo()
    }

    // Lo primero que se dice, si la persona todavía no la mueve.
    Timer { interval: 1500; running: true; onTriggered: if (!raiz.dicho) { raiz.decir(Estilo.t("Mueve el ratón: es tu luz.", "Move the mouse: it is your light."), 6); } }
}
