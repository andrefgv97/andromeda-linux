/*
    Modo Escenario: para tocar en vivo. Esta ventana es el camerino (Camerino.qml): el
    repertorio, el visual y qué va en cada pantalla. Al salir a escena abre, a pantalla
    completa, el atril con la letra (Atril.qml) y el telón para el público (Telon.qml).

    Que nadie interrumpa es trabajo de andromeda-escenario.service, y el pulso de la música lo
    da el servicio org.andromedalinux.Pulso, que oye las bocinas del equipo o la entrada que
    se elija.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.workspace.dbus as DBus
import org.kde.kirigami as Kirigami
import org.andromeda.estilo
import "directo.js" as Directo

PlasmoidItem {
    id: raiz

    // Lo guardado: el repertorio y los ajustes.
    property var canciones: []
    property var biblioteca: []
    property string carpeta: ""
    property bool propio: false                  // si ya hay un repertorio, o van todas
    property var ajustes: ({ nombre: "", escena: "galaxia", fuente: "salida", tinta: "blanca", tamano: 1, letra_publico: false, pantallas: {} })
    property bool listo: false
    property var hojas: ({})
    property var avisos: []
    property var pausa: null
    property string huella: ""
    property int lectura: 0
    property int pedido: 0
    property bool confirmarToma: false
    property string proteccion: ""
    property var reparto: ({})

    // Lo que pasa ahora.
    property bool enEscena: false
    property bool ocupado: false
    property real desde: 0
    property string error: ""
    property int numero: 0                       // la canción que toca
    property var cancion: ({ titulo: "", artista: "", lineas: [], sincronizada: false })
    property int actual: -1                      // el renglón
    property real tocadoA: 0                     // cuándo se movió a mano
    property bool negro: false
    property bool muestraNombre: true
    property bool saliendo: false
    property bool calma: false
    property var ventana: null

    property var pulso: ({ volumen: 0, golpe: 0, chispa: 0, bandas: [0, 0, 0, 0, 0, 0, 0, 0] })
    property string onda: ""
    property var fuentes: []
    property var audio: ({})
    property bool oyendo: false
    readonly property bool faltaFuente: audio.disponible === false || audio.fuente === false || !oyendo
    readonly property string avisoEnVivo: {
        if (saliendo) {
            return Estilo.t("Esc otra vez para salir", "Esc again to leave");
        }
        if (proteccion === "avisos") {
            return Estilo.t("Los avisos aún pueden sonar", "Notifications may still sound");
        }
        if (proteccion === "pantalla") {
            return Estilo.t("Revisa el bloqueo y la suspensión", "Check screen lock and sleep");
        }
        if (proteccion === "marca") {
            return Estilo.t("No se pudo guardar la posición", "Could not save your place");
        }
        if (audio.salida === false) {
            return Estilo.t("Revisa la salida de audio", "Check audio output");
        }
        if (faltaFuente) {
            return Estilo.t("Visuales sin señal · Reconectando", "Visuals offline · Reconnecting");
        }
        if (Directo.sinTelon(Qt.application.screens, reparto)) {
            return Estilo.t("Telón desconectado", "Audience screen disconnected");
        }
        return "";
    }

    readonly property string siguiente: numero + 1 < canciones.length ? canciones[numero + 1].titulo : ""
    readonly property string verso: {
        const l = cancion.lineas || [];
        return ajustes.letra_publico && enEscena && actual >= 0 && actual < l.length && !l[actual].s ? l[actual].x : "";
    }

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "andromeda-escenario"
    toolTipMainText: Estilo.t("Modo Escenario", "Stage Mode")

    // ── Lo guardado ──────────────────────────────────────────────────────────
    function cargar(d) {
        if (!d || !d.canciones) {
            error = Estilo.t("No se pudo leer el repertorio. Vuelve a cargarlo.", "Could not read the setlist. Reload it.");
            return;
        }
        if (enEscena) {
            return;
        }
        error = "";
        hojas = d.hojas || {};
        avisos = d.avisos || [];
        pausa = d.retomar || null;
        huella = d.huella || "";
        canciones = d.canciones;
        biblioteca = d.biblioteca;
        carpeta = d.carpeta;
        propio = d.propio;
        if (!listo) {
            ajustes = d.ajustes;
            listo = true;
            fuente(ajustes.fuente);
        }
        ir(Math.min(numero, Math.max(0, canciones.length - 1)));
    }

    // Con la ventana ya abierta, lo que se haya cambiado desde la terminal también cuenta.
    function releer() {
        if (enEscena || ocupado) {
            return;
        }
        confirmarToma = false;
        error = "";
        listo = false;
        ordenes.leer(["/usr/bin/andromeda-escenario", "repertorio", "--json"], cargar);
    }

    function ordenar(titulos) {
        if (enEscena || ocupado) {
            return;
        }
        // Un renglón vacío, para que un repertorio sin canciones siga siendo un repertorio.
        ordenes.leer(["/usr/bin/andromeda-escenario", "repertorio", "--json"].concat(titulos.length ? titulos : [" "]), cargar);
    }

    function ajustar(cambios) {
        ajustes = Object.assign({}, ajustes, cambios);
        ordenes.pedir(["/usr/bin/andromeda-escenario", "ajustes", JSON.stringify(cambios)]);
    }

    // ── La canción ───────────────────────────────────────────────────────────
    function ir(cual, continuar) {
        const pedida = ++lectura;
        numero = Math.max(0, Math.min(canciones.length, cual));
        const c = canciones[numero];
        actual = -1;
        tocadoA = 0;
        function mostrar(d) {
            if (pedida !== lectura || !d || !d.lineas) {
                return;
            }
            cancion = d.titulo ? d : Object.assign({}, d, { titulo: c.titulo });
            const lugar = continuar >= 0 && continuar < d.lineas.length;
            actual = lugar ? continuar : Directo.siguiente(d.lineas, -1, 1);
            tocadoA = lugar ? Date.now() : 0;
        }
        if (c && hojas[c.archivo]) {
            mostrar(hojas[c.archivo]);
            return;
        }
        // No dejar el verso anterior en el telón ante una lectura lenta o fallida.
        cancion = { titulo: c ? c.titulo : "", artista: "", lineas: [], sincronizada: false };
        if (c && c.archivo && !avisos.some((a) => a.numero === numero && a.motivo !== "al_tocar")) {
            ordenes.leer(["/usr/bin/andromeda-escenario", "letra", c.archivo, c.titulo, "--json"], mostrar);
        }
    }

    function renglon(pasos) {
        const l = cancion.lineas || [];
        let i = actual;
        for (let n = 0; n < Math.abs(pasos); ++n) {
            i = Directo.siguiente(l, i, Math.sign(pasos));
        }
        ponerRenglon(i);
    }

    function ponerRenglon(i) {
        const l = cancion.lineas || [];
        while (i >= 0 && i < l.length && (l[i].s || (l[i].x === "" && !l[i].a))) {
            i += 1;
        }
        if (i >= 0 && i < l.length) {
            actual = i;
        }
        tocadoA = Date.now();
    }

    // Si la canción suena en el equipo y la letra trae sus horas, el verso va con ella.
    readonly property bool sigueSola: cancion.sincronizada === true && musica.sonando && canciones[numero] !== undefined && parecidas(musica.titulo, canciones[numero].titulo)

    function parecidas(a, b) {
        const n = (x) => String(x).normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
        return n(a) !== "" && n(a) === n(b);
    }

    Reproductor {
        id: musica
        atento: raiz.enEscena
        onTituloChanged: {
            const esta = raiz.canciones.findIndex((c) => raiz.parecidas(titulo, c.titulo));
            if (raiz.enEscena && esta >= 0 && esta !== raiz.numero) {
                raiz.ir(esta);
                raiz.muestraNombre = false;
            }
        }
        onPosicionChanged: {
            if (!raiz.sigueSola || Date.now() - raiz.tocadoA < 6000) {
                return;
            }
            const l = raiz.cancion.lineas;
            let i = -1;
            for (let j = 0; j < l.length && l[j].t <= posicion + 0.2; ++j) {
                i = j;
            }
            if (i >= 0) {
                raiz.actual = i;
            }
        }
    }

    // ── A escena ─────────────────────────────────────────────────────────────
    function salir(retomar) {
        if (ocupado || enEscena || !listo) {
            return;
        }
        const pantallas = repartir();
        if (!Object.values(pantallas).some((p) => p !== "nada")) {
            error = Estilo.t("Asigna una pantalla al atril o al telón.", "Assign a screen to lyrics or visuals.");
            return;
        }
        ocupado = true;
        error = "";
        const orden = ["/usr/bin/andromeda-escenario", "on", "--json", "--con-ventana"];
        if (confirmarToma) {
            orden.push("--aunque-grabe");
            confirmarToma = false;
        }
        paciencia.restart();
        const turno = ++pedido;
        ordenes.leer(orden, (d) => {
            if (turno !== pedido) {
                return;
            }
            if (!d || !d.activo) {
                paciencia.stop();
                ocupado = false;
                confirmarToma = !!d && d.error === "grabando";
                if (confirmarToma) {
                    cancelarToma.restart();
                }
                error = confirmarToma ? d.texto : Estilo.t("No se pudo encender. Inténtalo otra vez.", "It could not be turned on. Try again.");
                return;
            }
            // Solo se abre al público cuando el servicio ya vigila esta ventana.
            DBus.SessionBus.asyncCall({ service: "org.andromedalinux.Escenario", path: "/org/andromedalinux/Escenario", iface: "org.andromedalinux.Escenario", member: "Acompanar", arguments: [], signature: "" }, () => {
                if (turno !== pedido) {
                    return;
                }
                paciencia.stop();
                ocupado = false;
                desde = d.desde;
                proteccion = Directo.proteccion(d);
                reparto = pantallas;
                muestraNombre = true;
                negro = false;
                saliendo = false;
                if (retomar && pausa) {
                    ir(pausa.numero, pausa.renglon);
                    muestraNombre = false;
                }
                pausa = null;
                enEscena = true;
                marca.restart();
                if (proteccion) {
                    comprobar.restart();
                }
            }, () => {
                if (turno === pedido) {
                    paciencia.stop();
                    ocupado = false;
                    error = Estilo.t("No se pudo conectar con el servicio.", "Could not connect to the service.");
                }
            });
        });
    }

    function volver() {
        enEscena = false;
        saliendo = false;
        ocupado = true;
        paciencia.restart();
        const turno = ++pedido;
        ordenes.leer(["/usr/bin/andromeda-escenario", "off", "--json"], (d) => {
            if (turno === pedido) {
                paciencia.stop();
                ocupado = false;
                if (!d || d.error || d.activo) {
                    error = Estilo.t("Revisa el servicio con andromeda escenario off.", "Check the service with andromeda stage off.");
                }
            }
        });
        if (ventana) {
            ventana.requestActivate();
        }
    }

    Timer {
        id: paciencia
        interval: 45000
        onTriggered: {
            raiz.pedido += 1;
            raiz.ocupado = false;
            raiz.error = Estilo.t("Sin respuesta. Revisa el servicio con andromeda escenario off.", "No response. Check the service with andromeda stage off.");
        }
    }
    Timer { id: cancelarToma; interval: 10000; onTriggered: { if (raiz.confirmarToma) { raiz.confirmarToma = false; raiz.error = ""; } } }
    Timer {
        id: comprobar
        interval: 4000
        onTriggered: if (raiz.enEscena) {
            ordenes.leer(["/usr/bin/andromeda-escenario", "estado", "--json"], (d) => {
                if (d && d.activo && raiz.enEscena) {
                    raiz.proteccion = Directo.proteccion(d);
                    if (d.esperando.length) {
                        comprobar.restart();
                    }
                }
            });
        }
    }

    // El servicio guarda solo índice, verso y una huella del repertorio. Se borra con «off».
    onNumeroChanged: if (enEscena) { marca.restart(); }
    onActualChanged: if (enEscena) { marca.restart(); }
    Timer {
        id: marca
        interval: 250
        onTriggered: {
            if (!raiz.enEscena || raiz.numero >= raiz.canciones.length || !raiz.huella) {
                return;
            }
            DBus.SessionBus.asyncCall({ service: "org.andromedalinux.Escenario", path: "/org/andromedalinux/Escenario", iface: "org.andromedalinux.Escenario", member: "Marcar",
                arguments: [new DBus.string(raiz.huella), new DBus.int32(raiz.numero), new DBus.int32(raiz.actual)], signature: "(sii)" },
                (r) => {
                    if (!r.value && !raiz.proteccion) {
                        raiz.proteccion = "marca";
                    } else if (r.value && raiz.proteccion === "marca") {
                        raiz.proteccion = "";
                    }
                }, () => {});
        }
    }

    // Si alguien apaga el modo por otro lado (andromeda escenario off), aquí también se vuelve.
    DBus.DBusServiceWatcher {
        busType: DBus.BusType.Session
        watchedService: "org.andromedalinux.Escenario"
        onRegisteredChanged: {
            if (!registered && raiz.enEscena) {
                raiz.enEscena = false;
                raiz.saliendo = false;
                raiz.error = Estilo.t("Servicio detenido. Puedes volver al mismo verso.", "Service stopped. You can resume at this line.");
            }
        }
    }

    // Todo se maneja con el teclado, un pedal o un control de presentaciones, desde cualquier pantalla.
    function tecla(e) {
        const papel = atrilActivo;
        // Un pedal sostenido o mantener Esc pulsado no debe saltar canciones ni cerrar el concierto.
        if (e.isAutoRepeat && ![Qt.Key_Down, Qt.Key_Up, Qt.Key_Plus, Qt.Key_Minus, Qt.Key_Equal].includes(e.key)) {
            e.accepted = true;
            return;
        }
        if (e.key === Qt.Key_Escape) {
            if (saliendo) {
                volver();
            } else {
                saliendo = true;
                arrepentirse.restart();
            }
        } else if (e.key === Qt.Key_Down) {
            renglon(1);
        } else if (e.key === Qt.Key_Up) {
            renglon(-1);
        } else if (e.key === Qt.Key_Space || e.key === Qt.Key_Right || e.key === Qt.Key_PageDown || e.key === Qt.Key_Return) {
            pagina(papel, 1);
        } else if (e.key === Qt.Key_Left || e.key === Qt.Key_PageUp || e.key === Qt.Key_Backspace) {
            pagina(papel, -1);
        } else if (e.key === Qt.Key_N) {
            ir(numero + 1);
        } else if (e.key === Qt.Key_P) {
            ir(numero - 1);
        } else if (e.key === Qt.Key_Home) {
            actual = -1;
            renglon(1);
        } else if (e.key === Qt.Key_Plus || e.key === Qt.Key_Equal) {
            ajustar({ tamano: Math.min(2.2, Math.round((ajustes.tamano + 0.1) * 10) / 10) });
        } else if (e.key === Qt.Key_Minus) {
            ajustar({ tamano: Math.max(0.5, Math.round((ajustes.tamano - 0.1) * 10) / 10) });
        } else if (e.key === Qt.Key_1 || e.key === Qt.Key_2 || e.key === Qt.Key_3) {
            ajustar({ escena: ["galaxia", "luces", "surcos"][e.key - Qt.Key_1] });
        } else if (e.key === Qt.Key_B) {
            negro = !negro;
        } else if (e.key === Qt.Key_T) {
            muestraNombre = !muestraNombre;
        } else if (e.key === Qt.Key_L) {
            ajustar({ letra_publico: !ajustes.letra_publico });
        } else if (e.key === Qt.Key_C) {
            const t = ["blanca", "ambar", "cian"];
            ajustar({ tinta: t[(t.indexOf(ajustes.tinta) + 1) % 3] });
        } else {
            return;
        }
        e.accepted = true;
        // Con la canción andando, el nombre deja el lugar a los visuales.
        if ([Qt.Key_Down, Qt.Key_Space, Qt.Key_Right, Qt.Key_PageDown, Qt.Key_Return].indexOf(e.key) >= 0) {
            muestraNombre = false;
        }
    }

    property var atrilActivo: null
    function pagina(papel, cuanto) {
        const l = cancion.lineas || [];
        const ultima = l.length === 0 || actual >= l.length - 1 || l.slice(actual + 1).every((x) => x.s || (x.x === "" && !x.a));
        if (cuanto > 0 && ultima) {
            ir(numero + 1);                      // en el último renglón, el pedal pasa a la que sigue
        } else if (papel) {
            ponerRenglon(papel.enPantalla(cuanto));
        } else {
            renglon(4 * cuanto);
        }
    }

    Timer { id: arrepentirse; interval: 2200; onTriggered: raiz.saliendo = false }

    // ── El pulso de la música ────────────────────────────────────────────────
    function llamarPulso(que, argumentos, firma, alTerminar) {
        DBus.SessionBus.asyncCall({ service: "org.andromedalinux.Pulso", path: "/org/andromedalinux/Pulso", iface: "org.andromedalinux.Pulso", member: que, arguments: argumentos, signature: firma },
            (r) => alTerminar && alTerminar(r.value), () => alTerminar && alTerminar(null));
    }

    readonly property bool mirando: enEscena || (ventana !== null && ventana.visible && ventana.visibility !== Window.Minimized)
    onMirandoChanged: mirar()
    readonly property bool quiereOnda: ajustes.escena === "surcos"
    onQuiereOndaChanged: mirar()

    function mirar() {
        if (mirando) {
            llamarPulso("Mirar", [new DBus.bool(quiereOnda)], "(b)");
        } else {
            llamarPulso("Dejar", [], "");
        }
    }

    function recibirFuentes(r) {
        try {
            const d = JSON.parse(String(r));
            if (d.fuente === ajustes.fuente) {
                fuentes = d.fuentes;
                audio = d.audio;
                oyendo = d.oyendo;
            }
        } catch (e) {
            oyendo = false;
            if (mirando) {
                reintenta.restart();
            }
        }
    }

    function fuente(cual) {
        llamarPulso("Fuente", [new DBus.string(cual)], "(s)", recibirFuentes);
    }

    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: "org.andromedalinux.Pulso"
        path: "/org/andromedalinux/Pulso"
        iface: "org.andromedalinux.Pulso"

        function dbusFuentes(texto) { raiz.recibirFuentes(texto); }

        function dbusCuadro(texto) {
            const t = String(texto), n = (i) => parseInt(t.substr(i * 2, 2), 16) / 255;
            const bandas = [];
            for (let i = 3; i < 11; ++i) {
                bandas.push(n(i));
            }
            raiz.pulso = { volumen: n(0), golpe: n(1), chispa: n(2), bandas: bandas };
            if (t.length > 22) {
                raiz.onda = t.substr(22);
            }
        }
    }

    DBus.DBusServiceWatcher {
        busType: DBus.BusType.Session
        watchedService: "org.andromedalinux.Pulso"
        onRegisteredChanged: {
            if (!registered && raiz.mirando) {
                raiz.oyendo = false;
                raiz.pulso = { volumen: 0, golpe: 0, chispa: 0, bandas: [0, 0, 0, 0, 0, 0, 0, 0] };
                raiz.onda = "";
                reintenta.restart();
            }
        }
    }
    Timer { id: reintenta; interval: 1200; onTriggered: { raiz.fuente(raiz.ajustes.fuente); raiz.mirar(); } }

    // ── Las pantallas ────────────────────────────────────────────────────────
    // Con una sola, la letra. Con más, la letra donde está esta ventana y los visuales en las otras.
    function repartir() {
        const lista = Qt.application.screens;
        const aqui = ventana && ventana.screen ? ventana.screen.name : lista.length && lista[0] ? lista[0].name : "";
        return Directo.repartir(lista, aqui, ajustes.pantallas);
    }

    function papelDe(pantalla, lista) {
        return pantalla ? Directo.papel(pantalla.name, enEscena ? reparto : repartir(), enEscena) : "nada";
    }

    Instantiator {
        model: Qt.application.screens

        Window {
            id: escena
            required property var modelData
            readonly property string papel: raiz.papelDe(modelData, Qt.application.screens)

            screen: modelData
            x: modelData ? modelData.virtualX : 0
            y: modelData ? modelData.virtualY : 0
            width: modelData ? modelData.width : 1
            height: modelData ? modelData.height : 1
            color: "#000000"
            title: papel === "atril" ? Estilo.t("Atril", "Music stand") : Estilo.t("Visuales", "Visuals")
            flags: Qt.Window | Qt.FramelessWindowHint
            visibility: raiz.enEscena && papel !== "nada" ? Window.FullScreen : Window.Hidden
            onVisibleChanged: if (visible && papel === "atril") { requestActivate(); }

            Item {
                anchors.fill: parent
                focus: true
                Keys.onPressed: (e) => raiz.tecla(e)

                Loader {
                    anchors.fill: parent
                    active: escena.visible && escena.papel !== "negro"
                    sourceComponent: escena.papel === "atril" ? elAtril : elTelon
                    onLoaded: if (escena.papel === "atril") { raiz.atrilActivo = item; }
                }
            }
        }
    }

    Component {
        id: elAtril

        Atril {
            id: atril
            cancion: raiz.cancion
            numero: raiz.numero
            total: raiz.canciones.length
            siguiente: raiz.siguiente
            tinta: raiz.ajustes.tinta
            tamano: raiz.ajustes.tamano
            actual: raiz.actual
            desde: raiz.desde
            calma: raiz.calma
            aviso: raiz.avisoEnVivo
            onAvanzar: (cuanto) => raiz.pagina(atril, cuanto)
        }
    }

    Component {
        id: elTelon

        Telon {
            escena: raiz.ajustes.escena
            pulso: raiz.pulso
            onda: raiz.onda
            nombre: raiz.ajustes.nombre
            muestraNombre: raiz.muestraNombre
            verso: raiz.verso
            negro: raiz.negro
            calma: raiz.calma
            MouseArea { anchors.fill: parent; cursorShape: Qt.BlankCursor }
        }
    }

    Ordenes { id: ordenes }
    Component.onCompleted: releer()

    fullRepresentation: Escenario {
        id: hoja
        nombre: "escenario"
        anchoIdeal: 1080
        altoIdeal: 700
        onCalmaChanged: raiz.calma = calma
        onVentanaQtChanged: raiz.ventana = ventanaQt
        Component.onCompleted: raiz.calma = calma
        // andromeda escenario on: directo a escena, en cuanto se sepa qué se toca.
        onArgumento: (que) => {
            if (que === "escena" && !raiz.enEscena && !raiz.ocupado) {
                raiz.releer();
                espera.restart();
            }
        }
        Timer { id: espera; interval: 700; repeat: true; onTriggered: if (raiz.listo || raiz.error) { stop(); if (raiz.listo) { raiz.salir(); } } }

        Camerino {
            anchors.centerIn: parent
            scale: Math.min(hoja.width / width, hoja.height / height)
            modo: raiz
        }
    }
}
