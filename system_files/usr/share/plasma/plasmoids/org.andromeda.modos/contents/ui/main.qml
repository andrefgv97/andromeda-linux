/*
    Los Modos: la perilla de un coche, para todo el equipo. Normal, Eco, IA, Juegos, Estudio, 3D y Equilibrio.

    En la barra es la perilla chica: un clic abre el tablero, la rueda la gira y el clic de en medio regresa a Normal.
    Desde el menú se abre en su propia ventana (andromeda-ventana modos). El trabajo lo hace /usr/bin/andromeda-modo.

    El modo puesto se sabe al momento por D-Bus: cada uno tiene su nombre mientras está encendido. Los números del reloj
    se leen solo con el tablero a la vista.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.workspace.dbus as DBus
import org.kde.kirigami as Kirigami
import org.andromeda.estilo
import "lecturas.js" as Lecturas

PlasmoidItem {
    id: raiz

    readonly property string programa: "/usr/bin/andromeda-modo"
    readonly property bool enVentana: Qt.application.name !== "plasmashell"
    readonly property bool enBarra: Plasmoid.formFactor === PlasmaCore.Types.Horizontal || Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property bool aLaVista: !enBarra || expanded
    // Su ventana, si se queda atrás de otra cosa, no se mueve ni pregunta tan seguido: puede haber un juego adelante.
    property bool atendida: true

    readonly property var modos: Lecturas.modos()
    readonly property var nombres: ({ normal: Estilo.t("Normal", "Normal"), eco: "Eco", ia: Estilo.t("IA", "AI"), juegos: Estilo.t("Juegos", "Games"), estudio: Estilo.t("Estudio", "Studio"), creacion: Estilo.t("Edición 3D", "3D editing"), render: Estilo.t("Render 3D", "3D render"), equilibrio: Estilo.t("Equilibrio", "Balance") })
    readonly property var para: ({
        normal: Estilo.t("El equipo, como siempre", "The computer, as always"),
        eco: Estilo.t("Gasta lo menos posible", "Uses as little power as it can"),
        ia: Estilo.t("Toda la memoria para tus modelos", "All the memory for your models"),
        juegos: Estilo.t("Todo para el juego, sin interrupciones", "Everything for the game, no interruptions"),
        estudio: Estilo.t("El equipo se dedica a grabar", "The computer is all about recording"),
        creacion: Estilo.t("Edita en Godot o Blender con menos tareas de fondo", "Edit in Godot or Blender with fewer background tasks"),
        render: Estilo.t("Pide evitar la suspensión y pausa las actualizaciones", "Requests sleep inhibition and pauses updates"),
        equilibrio: Estilo.t("Reparte los recursos entre las tareas que elijas", "Share resources across the tasks you pick")
    })

    // En cuál está de verdad, y a cuál se giró la perilla mientras el equipo termina de cambiar.
    readonly property string puesto: deEstudio.registered ? "estudio" : deRender.registered ? "render" : deCreacion.registered ? "creacion" : deEquilibrio.registered ? "equilibrio" : deJuegos.registered ? "juegos" : deIA.registered ? "ia" : deEco.registered ? "eco" : "normal"
    property string pedido: ""
    readonly property string modo: pedido !== "" ? pedido : puesto
    readonly property string posicion: Lecturas.posicion(modo)
    readonly property bool conConsola: posicion === "creacion" || posicion === "equilibrio"
    property bool corriendo: false

    property var estado: ({ luces: [] })
    // Las de un modo en el que ya no está, no.
    readonly property var luces: estado.modo === puesto ? estado.luces : []
    property var lectura: null
    property var memoria: ({})                   // lo que lecturas.js necesita recordar de una vez a otra
    property string leido: ""                    // de qué modo es esa memoria
    property var cuentas: null
    property bool guanteraCerrada: false         // la persona la cerró; se vuelve a abrir al regresar al modo IA
    property bool hayaSteam: false
    property bool hayRadeon: false
    property var aviso: null                     // { titulo, texto, botones }
    property bool corteReciente: false

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.icon: "andromeda-modos"
    preferredRepresentation: enBarra ? compactRepresentation : fullRepresentation
    toolTipMainText: Estilo.t("Modo " + nombres[modo], nombres[modo] + " mode")
    toolTipSubText: para[modo] + ".\n" + Estilo.t("Con la rueda del ratón se gira", "Turn it with the mouse wheel")

    // ── Girar ──
    // La perilla responde al momento; el equipo cambia cuando la mano se detiene. Así, pasar de Normal a Juegos no
    // enciende y apaga los de en medio.
    function elegir(cual) {
        if (cual === modo) {
            return;
        }
        aviso = null;
        // Con el Modo Estudio puesto no suena nada: puede haber un micrófono abierto.
        if (puesto !== "estudio") {
            ordenes.pedir(["pw-play", "--volume=0.30", Qt.resolvedUrl("../sounds/clac.oga").toString().replace("file://", "")]);
        }
        pedido = cual;
        asentar.restart();
    }

    function mover(pasos) {
        const indice = modos.indexOf(posicion);
        const siguiente = Math.max(0, Math.min(modos.length - 1, indice + pasos));
        if (indice !== siguiente) {
            elegir(modos[siguiente]);
        }
    }

    function aplicar(aunqueGrabe) {
        if (corriendo || pedido === "") {
            return;
        }
        if (pedido === puesto) {
            pedido = "";
            leerEstado();
            return;
        }
        corriendo = true;
        const cual = pedido;
        ordenes.leer([programa, cual, "--json"].concat(aunqueGrabe ? ["--aunque-grabe"] : []), (d) => {
            corriendo = false;
            if (pedido !== cual) {               // se giró otra vez mientras tanto
                aplicar(false);
                return;
            }
            pedido = "";
            if (d.luces) {
                estado = d;
            }
            contar(d, cual);
        });
    }

    // Lo que hay que decir después de girar: qué lo impidió, o qué pasó con los modelos al salir del modo IA.
    function contar(d, cual) {
        if (d.error === "grabando") {
            avisar(Estilo.t("Estás grabando", "You are recording"), d.texto, [{ texto: Estilo.t("Cambiar", "Change"), clave: "grabe:" + cual }, { texto: Estilo.t("Mejor no", "Never mind"), clave: "olvidar" }]);
        } else if (d.error !== undefined) {
            avisar(Estilo.t("No se pudo", "It could not be done"), d.texto || d.error, [{ texto: Estilo.t("Entendido", "Got it"), clave: "olvidar" }]);
        } else if ((d.quedan || []).length) {
            const m = d.quedan[0];
            avisar(Estilo.t("Un modelo sigue ahí", "A model is still there"),
                   Estilo.t(m.nombre + " no sale de la memoria hasta que " + m.motor + " se cierre.", m.nombre + " will not leave the memory until " + m.motor + " closes."),
                   [{ texto: Estilo.t("Cerrarlo", "Close it"), clave: "servidor:" + m.pid }, { texto: Estilo.t("Dejarlo", "Leave it"), clave: "olvidar" }]);
        } else if ((d.solto || []).length) {
            const m = d.solto[0], cuanto = m.bytes ? (m.bytes / 1e9).toFixed(1) + " GB" : "";
            avisar(Estilo.t("Memoria de vuelta", "Memory is back"), m.nombre + (cuanto ? Estilo.t(" salió: " + cuanto + " libres.", " left: " + cuanto + " free.") : Estilo.t(" salió de la memoria.", " left the memory.")), []);
        }
    }

    // Lo que solo se cuenta se quita solo; lo que pregunta espera respuesta.
    function avisar(titulo, texto, botones) {
        aviso = { titulo: titulo, texto: texto, botones: botones };
        if (botones.length) {
            olvidarAviso.stop();
        } else {
            olvidarAviso.restart();
        }
    }

    // ── Leer ──
    function leerEstado() {
        ordenes.leer([programa, "estado", "--json"], (d) => {
            if (d.luces) {
                estado = d;
            }
        });
    }

    property var informe: null
    property bool midiendo: false
    property bool guardando: false
    property string abriendo: ""
    property int peticion: 0

    // Una lectura compartida por el reloj y la consola. Un cambio de mezcla invalida
    // la consulta anterior para que nunca deshaga la selección al llegar tarde.
    function consultar(tareas) {
        if (!conConsola || modo !== puesto || guardando || (midiendo && !tareas)) {
            return;
        }
        const numero = ++peticion;
        midiendo = true;
        guardando = !!tareas;
        const args = ["/usr/bin/andromeda", posicion === "creacion" ? "3d" : "equilibrio"];
        ordenes.leer(args.concat(tareas ? ["elegir"].concat(tareas) : ["estado"], ["--json"]), (d, codigo) => {
            if (numero !== peticion) {
                return;
            }
            const fallo = codigo || !d || d.error || (posicion === "equilibrio" && !Array.isArray(d.tareas));
            midiendo = false;
            guardando = false;
            informe = fallo ? null : d;
            lectura = informe ? Lecturas.disponible(informe) : null;
            if (fallo && tareas) {
                avisar(Estilo.t("Equilibrio", "Balance"), (d && d.texto) || Estilo.t("No se guardaron las tareas.", "Could not save tasks."), [{ texto: Estilo.t("Entendido", "Got it"), clave: "olvidar" }]);
                consultar();
            }
        });
    }

    function medir() {
        if (conConsola) {
            consultar();
            return;
        }
        const de = modo;
        ordenes.correr(Lecturas.orden(de), (salida) => {
            if (de !== modo) {
                return;
            }
            const l = Lecturas.leer(de, salida, leido === de ? memoria : {});
            memoria = l.memoria;
            // El procesador se mide entre una lectura y otra: la primera todavía no dice nada.
            const primera = leido !== de;
            leido = de;
            if (!primera || (de !== "normal" && l.valor > 0)) {
                lectura = l;
            } else {
                otraVez.restart();
            }
        });
    }

    function contarMemoria() {
        if (contando) {
            return;
        }
        contando = true;
        const conApps = enApps;
        ordenes.leer([programa, "memoria", "estado", "--json"].concat(conApps ? ["--apps"] : []), (d) => {
            contando = false;
            if (d.memoria) {
                // Mientras se mira la otra hoja, las apps de la última vez se quedan.
                cuentas = Object.assign({ apps: cuentas ? cuentas.apps : null }, d);
            }
        });
    }
    property bool contando: false
    property bool enApps: false
    property bool ajustando: false               // rpm-ostree está preparando el próximo arranque
    property string problema: ""

    function hacer(clave) {
        const partes = clave.split(":"), que = partes[0], cual = partes.slice(1).join(":");
        if (que === "olvidar") {
            aviso = null;
        } else if (que === "grabe") {
            aviso = null;
            pedido = cual;
            aplicar(true);
        } else if (que === "servidor") {
            aviso = null;
            ordenes.pedir([programa, "memoria", "cerrar", "servidor", cual], () => despues.restart());
        } else if (que === "medir") {
            consultar();
        } else if (que === "tarea" && posicion === "equilibrio" && informe) {
            const nuevas = Lecturas.tareasConCambio(informe.tareas, cual);
            if (nuevas) consultar(nuevas);
        } else if (que === "3d" && posicion === "creacion" && !abriendo && ["prisma", "engine", "blender", "godot"].includes(cual)) {
            abriendo = cual;
            ordenes.pedir(["/usr/bin/andromeda", "3d", "abrir", cual], (salida, codigo) => {
                abriendo = "";
                if (codigo && posicion === "creacion") {
                    avisar(cual.charAt(0).toUpperCase() + cual.slice(1), Estilo.t("No se pudo abrir la aplicación.", "Could not open the application."), [{ texto: Estilo.t("Entendido", "Got it"), clave: "olvidar" }]);
                }
            });
        } else if (que === "creadores") {
            ordenes.pedir(["kstart", "--application", "andromeda-creadores"]);
        } else if (que === "steam") {
            ordenes.pedir([programa, "steam"]);
            expanded = false;
        } else if (que === "radeon") {
            ordenes.pedir(["kstart", "--application", "andromeda-radeon"]);
            expanded = false;
        } else if (que === "rack") {
            ordenes.pedir(["kstart", "--application", "andromeda-estudio"]);
            expanded = false;
        } else if (que === "abrir") {
            guanteraCerrada = false;
        }
    }

    readonly property bool abierta: modo === "ia" && !guanteraCerrada && aviso === null
    readonly property var botones: {
        if (aviso) {
            return aviso.botones;
        }
        if (modo === "juegos" || modo === "normal") {
            const teclas = modo === "juegos" && hayaSteam ? [{ texto: Estilo.t("Abrir Steam", "Open Steam"), clave: "steam" }] : [];
            if (hayRadeon) teclas.push({ texto: "Radeon", clave: "radeon" });
            return teclas;
        }
        if (modo === "estudio") {
            return [{ texto: Estilo.t("Abrir el rack", "Open the rack"), clave: "rack" }];
        }
        return modo === "ia" ? [{ texto: Estilo.t("Ver qué modelo cabe", "See which model fits"), clave: "abrir" }] : [];
    }

    onModoChanged: {
        ++peticion;
        midiendo = false;
        guardando = false;
        informe = null;
        lectura = null;
        guanteraCerrada = false;
        if (aLaVista) {
            Qt.callLater(medir);
        }
    }
    onPuestoChanged: {
        leerEstado();                            // sus luces, aunque algo todavía no conteste
        corteReciente = false;
        if (aLaVista && conConsola) {
            Qt.callLater(medir);
        }
    }
    onAbiertaChanged: {
        if (abierta && aLaVista) {
            contarMemoria();
        }
    }
    onALaVistaChanged: {
        if (aLaVista) {
            leerEstado();
            medir();
            if (abierta) {
                contarMemoria();
            }
        } else {
            lectura = null;
            informe = null;
            cuentas = null;
            leido = "";
        }
    }
    Component.onCompleted: {
        leerEstado();
        ordenes.leer(["/usr/bin/andromeda-gpu", "estado", "--json"], (d) => { hayRadeon = d.compatible === true; });
        ordenes.correr("command -v steam", (salida) => { hayaSteam = salida !== ""; });
        if (aLaVista) {
            medir();
        }
    }

    Ordenes { id: ordenes }

    component Vigia: DBus.DBusServiceWatcher { busType: DBus.BusType.Session }
    Vigia { id: deEco; watchedService: "org.andromedalinux.Modo.Eco" }
    Vigia { id: deIA; watchedService: "org.andromedalinux.Modo.IA" }
    Vigia { id: deJuegos; watchedService: "org.andromedalinux.Modo.Juegos" }
    Vigia { id: deCreacion; watchedService: "org.andromedalinux.Modo.Creacion" }
    Vigia { id: deRender; watchedService: "org.andromedalinux.Modo.Render" }
    Vigia { id: deEquilibrio; watchedService: "org.andromedalinux.Modo.Equilibrio" }
    Vigia { id: deEstudio; watchedService: "org.andromedalinux.Estudio" }

    Timer { id: asentar; interval: 420; onTriggered: raiz.aplicar(false) }
    Timer { id: otraVez; interval: 260; onTriggered: raiz.medir() }
    Timer { id: olvidarAviso; interval: 6500; onTriggered: raiz.aviso = null }
    Timer { id: despues; interval: 1600; onTriggered: raiz.contarMemoria() }
    Timer { interval: raiz.conConsola ? (raiz.atendida ? 4000 : 20000) : (raiz.atendida ? 1000 : 5000); repeat: true; running: raiz.aLaVista; onTriggered: raiz.medir() }
    // Las luces cambian solas pocas veces: al quitar la corriente, o cuando algo por fin contesta.
    Timer { interval: raiz.estado.luces.some((l) => l.como === "espera") ? 1500 : 12000; repeat: true; running: raiz.aLaVista && !raiz.corriendo; onTriggered: raiz.leerEstado() }
    Timer { interval: raiz.atendida ? 6000 : 20000; repeat: true; running: raiz.aLaVista && raiz.abierta; onTriggered: raiz.contarMemoria() }

    // Los cortes del Modo Estudio: en la barra, la perilla se pone roja un momento, como su luz de antes.
    Timer {
        interval: 6000
        repeat: true
        running: raiz.enBarra && raiz.puesto === "estudio"
        onTriggered: ordenes.correr("cat \"${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/andromeda/estudio.json\" 2>/dev/null", (salida) => {
            try {
                raiz.corteReciente = Date.now() - 1000 * (JSON.parse(salida).ultimo || 0) < 9000;
            } catch (e) {
                // Se está apagando.
            }
        })
    }

    compactRepresentation: MouseArea {
        id: chica
        Layout.minimumWidth: Plasmoid.formFactor === PlasmaCore.Types.Horizontal ? height : 0
        Layout.minimumHeight: Plasmoid.formFactor === PlasmaCore.Types.Vertical ? width : 0
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        hoverEnabled: true
        activeFocusOnTab: true
        property real acumulado: 0

        onClicked: (m) => {
            if (m.button === Qt.MiddleButton) {
                raiz.elegir("normal");
            } else {
                raiz.expanded = !raiz.expanded;
            }
        }
        onWheel: (r) => {
            acumulado += r.angleDelta.y;
            if (Math.abs(acumulado) >= 120) {
                raiz.mover(acumulado > 0 ? 1 : -1);
                acumulado = 0;
            }
        }
        Keys.onSpacePressed: raiz.expanded = !raiz.expanded
        Keys.onReturnPressed: raiz.expanded = !raiz.expanded
        Keys.onLeftPressed: raiz.mover(-1)
        Keys.onRightPressed: raiz.mover(1)

        // El resplandor dice en qué modo está. En Normal no hay ninguno.
        Image {
            anchors.centerIn: parent
            width: perillita.width * 1.66
            height: width
            source: raiz.posicion === "normal" ? "" : raiz.conConsola
                ? Qt.resolvedUrl("../images/foco-" + raiz.posicion + ".svg")
                : Qt.resolvedUrl("../images/barra-luz-" + raiz.posicion + ".png")
            opacity: chica.containsMouse ? 1 : 0.88
        }
        Item {
            id: perillita
            anchors.centerIn: parent
            // Su dibujo trae un margen para la sombra: así se ve del tamaño de sus vecinos.
            width: 1.16 * Math.min(parent.width, parent.height, 36)
            height: width
            Image { anchors.fill: parent; source: Qt.resolvedUrl("../images/barra.png"); mipmap: true }
            Image {
                anchors.fill: parent
                source: Qt.resolvedUrl("../images/barra-marca.png")
                mipmap: true
                antialiasing: true
                rotation: Lecturas.gradosDe(raiz.modos.indexOf(raiz.posicion))
                Behavior on rotation { enabled: Kirigami.Units.longDuration > 1; SpringAnimation { spring: 6; damping: 0.42; epsilon: 0.2 } }
            }
            // Un corte de audio se nota: la perilla se pone roja unos segundos.
            Rectangle {
                anchors.centerIn: parent
                width: parent.width * 0.66
                height: width
                radius: width / 2
                color: "#FF4D6D"
                opacity: raiz.corteReciente ? 0.80 : 0
                Behavior on opacity { NumberAnimation { duration: 300 } }
            }
        }

        Accessible.role: Accessible.Button
        Accessible.name: raiz.toolTipMainText
        Accessible.description: raiz.toolTipSubText
        Accessible.onPressAction: raiz.expanded = !raiz.expanded
    }

    fullRepresentation: Globo {
        enBarra: raiz.enBarra
        abierto: raiz.expanded
        boton: raiz.compactRepresentationItem
        sourceComponent: raiz.lamina
    }
    preloadFullRepresentation: enBarra
    readonly property Component lamina: Item {
        id: hoja
        readonly property bool calma: Kirigami.Units.longDuration < 1 || GraphicsInfo.api === GraphicsInfo.Software || sinAceleracion
        property bool sinAceleracion: false

        Binding { target: raiz; property: "atendida"; value: raiz.enBarra || hoja.Window.active }

        Layout.preferredWidth: raiz.enVentana ? 1008 : 960
        Layout.preferredHeight: raiz.enVentana ? 572 : 524
        // Desde la barra, el mínimo es su tamaño natural (o lo que quepa): si la primera vez tarda en
        // dibujarse, KWin deja la ventanita en el mínimo que declare y ya no crece.
        Layout.minimumWidth: raiz.enVentana ? 800 : Math.min(960, Math.round(Screen.width * 0.9))
        Layout.minimumHeight: raiz.enVentana ? 460 : Math.min(524, Math.round(Screen.height * 0.8))

        Loader {
            anchors.fill: parent
            active: raiz.enVentana
            sourceComponent: Escenario {
                nombre: "modos"
                anchoIdeal: 1008
                altoIdeal: 572
                Layout.minimumWidth: 800
                Layout.minimumHeight: 460
            }
        }

        Tablero {
            id: tablero
            anchors.centerIn: parent
            scale: Math.min((hoja.width - (raiz.enVentana ? 48 : 0)) / width, (hoja.height - (raiz.enVentana ? 48 : 0)) / height)
            focus: true
            calma: hoja.calma || raiz.conConsola
            aLaVista: raiz.aLaVista && raiz.atendida
            modo: raiz.posicion
            consola.perfil: raiz.conConsola && !raiz.aviso ? raiz.modo : ""
            consola.informe: raiz.informe
            consola.midiendo: raiz.midiendo
            consola.guardando: raiz.guardando
            consola.abriendo: raiz.abriendo
            consola.hayRadeon: raiz.hayRadeon
            esperando: raiz.corriendo || raiz.modo !== raiz.puesto
            luces: raiz.luces
            lectura: raiz.lectura
            cuentas: raiz.cuentas
            titulo: raiz.aviso ? raiz.aviso.titulo : Estilo.t("Modo " + raiz.nombres[raiz.modo], raiz.nombres[raiz.modo] + " mode")
            texto: raiz.aviso ? raiz.aviso.texto : raiz.para[raiz.modo]
            botones: raiz.botones
            abierta: raiz.abierta
            cartilla.ajustando: raiz.ajustando
            cartilla.problema: raiz.problema
            onElegir: (cual) => raiz.elegir(cual)
            onPulsado: (clave) => raiz.hacer(clave)
            onCerrarGuantera: raiz.guanteraCerrada = true

            Connections {
                target: tablero.cartilla
                function onContexto(tokens) {
                    raiz.cuentas = Object.assign({}, raiz.cuentas, { contexto: tokens });
                    ordenes.leer([raiz.programa, "memoria", "contexto", String(tokens), "--json"], (d) => {
                        if (d.memoria) {
                            raiz.cuentas = Object.assign({ apps: raiz.cuentas ? raiz.cuentas.apps : null }, d);
                        }
                    });
                }
                function onSoltar() {
                    ordenes.pedir([raiz.programa, "memoria", "soltar", "--json"], () => despues.restart());
                }
                function onCerrarApp(clave) {
                    ordenes.pedir([raiz.programa, "memoria", "cerrar", clave], () => despues.restart());
                }
                function onCerrarServidor(pid) {
                    ordenes.pedir([raiz.programa, "memoria", "cerrar", "servidor", String(pid)], () => despues.restart());
                }
                // La contraseña se pide en su propia ventana, y el tablero puede cerrarse mientras: por eso, además, avisa.
                function onGrafica(gigas) {
                    raiz.ajustando = true;
                    raiz.problema = "";
                    ordenes.leer([raiz.programa, "memoria", "grafica", String(gigas), "--json", "--aviso"], (d) => {
                        raiz.ajustando = false;
                        raiz.problema = d.error !== undefined ? d.texto || d.error : "";
                        if (raiz.aLaVista) {
                            raiz.contarMemoria();
                        }
                    });
                }
                function onHojaChanged() {
                    raiz.problema = "";
                    raiz.enApps = tablero.cartilla.hoja === 1;
                    if (raiz.enApps) {
                        raiz.contarMemoria();
                    }
                }
            }
        }

        Connections {
            target: raiz
            function onALaVistaChanged() {
                if (raiz.aLaVista) {
                    tablero.arrancar();
                }
            }
        }
        // La primera vez se arranca hasta saber si hay con qué moverlo.
        Component.onCompleted: ordenes.correr("/usr/libexec/andromeda-aceleracion-grafica", (salida) => {
            sinAceleracion = salida === "no";
            if (raiz.aLaVista) {
                tablero.arrancar();
            }
        })
    }
}
