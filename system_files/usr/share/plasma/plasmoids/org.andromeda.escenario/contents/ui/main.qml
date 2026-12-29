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

PlasmoidItem {
    id: raiz

    // Lo guardado: el repertorio y los ajustes.
    property var canciones: []
    property var biblioteca: []
    property string carpeta: ""
    property bool propio: false                  // si ya hay un repertorio, o van todas
    property var ajustes: ({ nombre: "", escena: "galaxia", fuente: "salida", tinta: "blanca", tamano: 1, letra_publico: false, pantallas: {} })
    property bool listo: false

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
            return;
        }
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
        listo = false;
        ordenes.leer(["/usr/bin/andromeda-escenario", "repertorio", "--json"], cargar);
    }

    function ordenar(titulos) {
        // Un renglón vacío, para que un repertorio sin canciones siga siendo un repertorio.
        ordenes.leer(["/usr/bin/andromeda-escenario", "repertorio", "--json"].concat(titulos.length ? titulos : [" "]), cargar);
    }

    function ajustar(cambios) {
        ajustes = Object.assign({}, ajustes, cambios);
        ordenes.pedir(["/usr/bin/andromeda-escenario", "ajustes", JSON.stringify(cambios)]);
    }

    // ── La canción ───────────────────────────────────────────────────────────
    function ir(cual) {
        numero = Math.max(0, Math.min(canciones.length, cual));
        const c = canciones[numero];
        if (!c) {
            cancion = { titulo: "", artista: "", lineas: [], sincronizada: false };
            actual = -1;
            return;
        }
        if (c.archivo === "") {
            cancion = { titulo: c.titulo, artista: "", lineas: [], sincronizada: false };
            actual = -1;
            return;
        }
        const pedida = numero;
        ordenes.leer(["/usr/bin/andromeda-escenario", "letra", c.archivo, c.titulo, "--json"], (d) => {
            if (pedida === numero && d && d.lineas) {
                cancion = d;
                actual = -1;
                renglon(1);
                tocadoA = 0;
            }
        });
    }

    function renglon(pasos) {
        const l = cancion.lineas || [];
        let i = actual;
        for (let n = 0; n < Math.abs(pasos); ++n) {
            let j = i + Math.sign(pasos);
            while (j >= 0 && j < l.length && (l[j].x === "" && !l[j].a || l[j].s)) {
                j += Math.sign(pasos);
            }
            if (j < 0 || j >= l.length) {
                break;
            }
            i = j;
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
    function salir() {
        if (ocupado || enEscena) {
            return;
        }
        ocupado = true;
        error = "";
        paciencia.restart();
        ordenes.leer(["/usr/bin/andromeda-escenario", "on", "--json"], (d) => {
            ocupado = false;
            if (!d || !d.activo) {
                error = Estilo.t("No se pudo encender. Inténtalo otra vez.", "It could not be turned on. Try again.");
                return;
            }
            desde = d.desde;
            muestraNombre = true;
            negro = false;
            saliendo = false;
            acompanar();
            enEscena = true;
        });
    }

    function volver() {
        enEscena = false;
        saliendo = false;
        ocupado = true;
        paciencia.restart();
        ordenes.leer(["/usr/bin/andromeda-escenario", "off", "--json"], () => { ocupado = false; });
        if (ventana) {
            ventana.requestActivate();
        }
    }

    function acompanar() {
        DBus.SessionBus.asyncCall({ service: "org.andromedalinux.Escenario", path: "/org/andromedalinux/Escenario", iface: "org.andromedalinux.Escenario", member: "Acompanar", arguments: [], signature: "" }, () => {}, () => {});
    }

    Timer { id: paciencia; interval: 15000; onTriggered: raiz.ocupado = false }

    // Si alguien apaga el modo por otro lado (andromeda escenario off), aquí también se vuelve.
    DBus.DBusServiceWatcher {
        busType: DBus.BusType.Session
        watchedService: "org.andromedalinux.Escenario"
        onRegisteredChanged: {
            if (!registered && raiz.enEscena) {
                raiz.enEscena = false;
            }
        }
    }

    // Todo se maneja con el teclado, un pedal o un control de presentaciones, desde cualquier pantalla.
    function tecla(e) {
        const papel = atrilActivo;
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

    function fuente(cual) {
        llamarPulso("Fuente", [new DBus.string(cual)], "(s)", (r) => {
            try {
                const d = JSON.parse(String(r));
                fuentes = d.fuentes;
                if (d.fuente !== ajustes.fuente && cual === ajustes.fuente) {
                    ajustes = Object.assign({}, ajustes, { fuente: d.fuente });      // la que estaba guardada ya no está conectada
                }
            } catch (e) {
                // Sin sonido encendido no hay de dónde oír; los visuales se mueven solos.
            }
        });
    }

    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: "org.andromedalinux.Pulso"
        path: "/org/andromedalinux/Pulso"
        iface: "org.andromedalinux.Pulso"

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
                reintenta.restart();
            }
        }
    }
    Timer { id: reintenta; interval: 1200; onTriggered: { raiz.fuente(raiz.ajustes.fuente); raiz.mirar(); } }

    // ── Las pantallas ────────────────────────────────────────────────────────
    // Con una sola, la letra. Con más, la letra donde está esta ventana y los visuales en las otras.
    function papelDe(pantalla, lista) {
        if (!pantalla) {
            return "nada";                       // una que se acaba de desconectar
        }
        const guardado = ajustes.pantallas[pantalla.name];
        if (guardado) {
            return guardado;
        }
        if (lista.length < 2) {
            return "atril";
        }
        const aqui = ventana && ventana.screen ? ventana.screen.name : lista[0].name;
        return pantalla.name === aqui ? "atril" : "telon";
    }

    Instantiator {
        model: Qt.application.screens

        Window {
            id: escena
            required property var modelData
            readonly property string papel: raiz.papelDe(modelData, Qt.application.screens)

            screen: modelData
            x: modelData.virtualX
            y: modelData.virtualY
            width: modelData.width
            height: modelData.height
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
                    active: escena.visible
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
            aviso: raiz.saliendo ? Estilo.t("Esc otra vez para salir", "Esc again to leave") : ""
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
            if (que === "escena") {
                raiz.releer();
                espera.restart();
            }
        }
        Timer { id: espera; interval: 700; repeat: true; onTriggered: if (raiz.listo) { stop(); raiz.salir(); } }

        Camerino {
            anchors.centerIn: parent
            scale: Math.min(hoja.width / width, hoja.height / height)
            modo: raiz
        }
    }
}
