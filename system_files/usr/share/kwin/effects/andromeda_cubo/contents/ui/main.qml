/*
    El Cubo que gira: un efecto de KWin. Se abre encima de todo con Ctrl + Alt + C, desde el botón de la barra o
    con el dado de cualquier cara; con Ctrl + Alt + 1 a 6 va directo a una.

    Aquí solo está cuándo se abre y con quién habla. Lo que se ve está en Escena.qml, y cómo gira, en giro.js.
    Las caras, sus marcos y sus retratos se los dice org.andromedalinux.Cubo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.kwin as KWinComponents
import org.kde.plasma.workspace.dbus as DBus

KWinComponents.SceneEffect {
    id: efecto

    readonly property bool enEspanol: Qt.locale().name.startsWith("es")
    readonly property bool quieto: Kirigami.Units.longDuration < 2            // sin animaciones
    readonly property var ventanas: ["consola", "torre", "fantasma", "papel", "juegos"]

    property var datos: null                     // lo último que dijo el servicio
    property int cubo: 0                         // el que se ve, por su lugar en la repisa
    readonly property var suyo: datos ? datos.cubos[Math.min(cubo, datos.cubos.length - 1)] : null
    property string base: "escritorio"           // el escritorio donde estás, debajo de todo: el de siempre o uno propio
    property string viva: "escritorio"           // el que se enseña en vivo: ninguno, mientras te mudas
    property string desde: "escritorio"          // en qué cara estabas al abrirlo
    property var laDeDesde: null                 // y su ventana
    property string directo: ""                  // una cara a la que hay que ir sin preguntar
    property int asomo: -1                       // o un lugar vacío que hay que enseñar, para estrenarlo
    property var pantalla: null                  // donde se ve; en las demás solo queda el cielo
    property bool puesto: false
    property int escenas: 0                      // las que se alcanzaron a dibujar, una por pantalla
    property bool bloqueada: false               // la pantalla
    property bool sabeGirar: false               // ya lo giró una vez: no hace falta explicarle
    property real nitidez: 1                     // con cuánto detalle alcanzó a dibujarse la última vez
    property bool lento: false                   // ni con el mínimo alcanza: sin vuelos
    signal otraVez(string cual)                  // se volvió a llamar con el Cubo ya abierto
    signal llegaste(string cara)                 // ese escritorio ya se puede ver

    function t(es, en) {
        return enEspanol ? es : en;
    }

    delegate: Escena { }

    // ── Abrirlo y cerrarlo ───────────────────────────────────────────────────
    function caraDe(w) {
        const m = w ? /^andromeda-(consola|torre|fantasma|papel|juegos)$/.exec(String(w.resourceClass)) : null;
        return m ? m[1] : "";
    }
    // Un escritorio propio es una Actividad de Plasma.
    function propiaDe(actividad) {
        for (const c of datos ? datos.cubos : []) {
            const suya = c.caras.find((x) => x.propia && x.actividad !== "" && x.actividad === actividad);
            if (suya) {
                return suya.id;
            }
        }
        return "escritorio";
    }
    function cuboDe(cara) {
        return datos ? Math.max(0, datos.cubos.findIndex((c) => c.caras.some((x) => x.id === cara))) : 0;
    }
    function ubicar() {
        base = viva = propiaDe(KWinComponents.Workspace.currentActivity);
        desde = caraDe(laDeDesde) || base;
        cubo = cuboDe(desde);
    }
    Connections {
        target: KWinComponents.Workspace
        function onCurrentActivityChanged(actividad) {
            // Si fue por su cuenta, con Meta + Tab por ejemplo, su tema y lo demás van detrás. Siempre contesta Llegaste.
            efecto.base = efecto.propiaDe(actividad);
            efecto.viva = "";
            efecto.pedir("Sigue", "(s)", [String(actividad)], null);
        }
    }
    function abrir(cual) {
        if (puesto) {
            otraVez(cual);
            return;
        }
        if (bloqueada) {
            return;
        }
        const w = KWinComponents.Workspace.activeWindow;
        laDeDesde = caraDe(w) ? w : null;
        ubicar();
        if (cual !== "" && cual === desde) {
            return;                              // ya estás ahí
        }
        directo = cual;
        pantalla = KWinComponents.Workspace.activeScreen;
        puesto = true;
        leer();
        if (datos) {
            visible = true;
        }
    }
    // KWin no lo enseña si hay otro efecto a pantalla completa, y no avisa. Si se quedara «puesto», ya nunca abriría.
    Timer { interval: 8000; running: efecto.visible && efecto.escenas === 0; onTriggered: efecto.cerrar() }
    function cerrar() {
        puesto = false;
        visible = false;
        laDeDesde = null;
        directo = "";
        asomo = -1;
    }

    // ── El servicio ──────────────────────────────────────────────────────────
    function pedir(miembro, firma, argumentos, alTerminar) {
        const van = argumentos.map((v) => typeof v === "string" ? new DBus.string(v) : typeof v === "boolean" ? new DBus.bool(v) : new DBus.int32(v));
        DBus.SessionBus.asyncCall({ service: "org.andromedalinux.Cubo", path: "/org/andromedalinux/Cubo", iface: "org.andromedalinux.Cubo.Cubos", member: miembro, arguments: van, signature: firma },
            (r) => alTerminar && alTerminar(r.value), (e) => {
                console.warn("andromeda_cubo:", miembro, e && e.error ? e.error.message || e.error.name : e);
                if (alTerminar) {
                    alTerminar(null);
                }
            });
    }
    function recibir(texto) {
        let d = null;
        try {
            d = JSON.parse(String(texto));
        } catch (e) {
            d = null;
        }
        if (d && d.cubos) {
            datos = d;
        }
        if (puesto && !visible) {
            // La primera vez se espera a saber cómo va vestido; sin quien lo diga, no se abre a medias.
            if (datos) {
                ubicar();
                visible = true;
            } else {
                puesto = false;
            }
        }
    }
    function leer() {
        pedir("Cubos", "", [], recibir);
    }
    function vestir(cara, cambios) {
        pedir("Vestir", "(ss)", [cara, JSON.stringify(cambios)], recibir);
    }
    function ajustar(cara, cambios) {
        DBus.SessionBus.asyncCall({ service: "org.andromedalinux.Cubo", path: "/org/andromedalinux/Cubo", iface: "org.andromedalinux.Cubo", member: "Ajustar",
            arguments: [new DBus.string(cara), new DBus.string(JSON.stringify(cambios))], signature: "(ss)" }, () => leer(), () => {});
    }
    // Las notas salen del mismo motor que el Estudio. Si nunca se ha encendido, D-Bus lo despierta.
    function nota(hz, fuerza, dura, en, brillo) {
        if (datos && datos.notas) {
            DBus.SessionBus.asyncCall({ service: "org.andromedalinux.Consola", path: "/org/andromedalinux/Consola", iface: "org.andromedalinux.Consola", member: "Nota",
                arguments: [hz, fuerza, dura, en, brillo].map((v) => new DBus.double(v)), signature: "(ddddd)" }, () => {}, () => {});
        }
    }
    function golpe(fuerza, hz) {
        if (datos && datos.notas) {
            DBus.SessionBus.asyncCall({ service: "org.andromedalinux.Consola", path: "/org/andromedalinux/Consola", iface: "org.andromedalinux.Consola", member: "Golpe",
                arguments: [new DBus.double(fuerza), new DBus.double(hz)], signature: "(dd)" }, () => {}, () => {});
        }
    }

    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: "org.andromedalinux.Cubo"
        path: "/org/andromedalinux/Cubo"
        iface: "org.andromedalinux.Cubo.Cubos"
        function dbusLlegaste(cara) {
            const cual = String(cara);
            efecto.base = efecto.viva = cual;
            efecto.llegaste(cual);
            // La primera vez que se entra a uno, apenas nació su Actividad: hay que conocerla.
            efecto.pedir("Cubos", "", [], (texto) => {
                efecto.recibir(texto);
                if (efecto.viva === cual) {
                    efecto.base = efecto.viva = efecto.propiaDe(KWinComponents.Workspace.currentActivity);
                }
            });
        }
    }

    // Al bloquear la pantalla se quita de enmedio: nada de lo que enseña debe quedar encima del candado.
    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: "org.freedesktop.ScreenSaver"
        path: "/ScreenSaver"
        iface: "org.freedesktop.ScreenSaver"
        function dbusActiveChanged(si) {
            efecto.bloqueada = si === true;
            if (si) {
                efecto.cerrar();
            }
        }
    }

    // ── Los atajos ───────────────────────────────────────────────────────────
    KWinComponents.ShortcutHandler {
        name: "AndromedaCubo"
        text: efecto.t("El Cubo: abrirlo y girarlo", "The Cube: open it and spin it")
        sequence: "Ctrl+Alt+C"
        onActivated: efecto.abrir("")
    }
    Instantiator {
        model: 6
        KWinComponents.ShortcutHandler {
            required property int index
            name: "AndromedaCubo" + (index + 1)
            text: efecto.t("El Cubo: ir a la cara %1", "The Cube: go to face %1").arg(index + 1)
            sequence: "Ctrl+Alt+" + (index + 1)
            onActivated: efecto.irALaDe(index)
        }
    }
    // Las seis del cubo donde estás. Si esa está vacía, se abre el Cubo en ella.
    function irALaDe(lugar) {
        const va = () => {
            if (!puesto) {
                laDeDesde = null;
                ubicar();
                const w = KWinComponents.Workspace.activeWindow;
                cubo = cuboDe(caraDe(w) || base);
            }
            asomo = suyo.caras[lugar].id === "" ? lugar : -1;
            abrir(suyo.caras[lugar].id);
        };
        if (datos) {
            va();
        } else {
            pedir("Cubos", "", [], (texto) => {
                recibir(texto);
                if (datos) {
                    va();
                }
            });
        }
    }
}
