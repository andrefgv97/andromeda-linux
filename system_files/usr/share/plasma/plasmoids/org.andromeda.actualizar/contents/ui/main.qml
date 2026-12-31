/*
    Actualizar ahora: trae la versión nueva sin esperar a la actualización automática.

    En la barra es un botoncito de esmalte: gira mientras se baja una versión y brilla cuando
    hay una lista para el siguiente reinicio. Un clic abre el correo neumático, que pregunta si
    hay una nueva, dice qué trae y cuánto pesa, y la baja con el botón grande; el clic de en
    medio empieza de una vez. Desde el menú se abre en su propia ventana (andromeda-ventana
    actualizar). El trabajo lo hace andromeda-actualizar.service, que publica su avance en
    /run/andromeda/actualizar.json: cerrar esto no lo detiene.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import Qt.labs.folderlistmodel
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.kde.notification
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    readonly property string programa: "/usr/bin/andromeda-actualizar"
    readonly property bool enVentana: Qt.application.name !== "plasmashell"
    readonly property bool enBarra: Plasmoid.formFactor === PlasmaCore.Types.Horizontal || Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property bool aLaVista: !enBarra || expanded
    // El sistema avisa cuando aparecen o desaparecen estos dos archivos: no hay que estar preguntando.
    readonly property bool enMarcha: senal.count > 0
    readonly property bool enEspera: guardada.count > 0

    property var equipo: ({})                    // la versión de hoy, la que espera, lo último que llegó
    property var aviso: null                     // lo que contestó «buscar»
    property var avance: ({})
    property bool mirando: false
    property bool pedida: false                  // ya se apretó el botón y el servicio va encendiendo
    property string mensaje: ""                  // por qué no se pudo
    property real buscado: 0
    property bool laPedi: false                  // la empezó este botón: al terminar, avisa
    property bool parada: false                  // la detuvo la persona: no es una falla
    property real apretado: 0

    readonly property var pasos: ["empezando", "buscando", "bajando", "preparando", "esperando"]
    readonly property bool hayOtra: aviso !== null && aviso.hay === true && aviso.lista !== true
    readonly property string fase: {
        if (pedida || enMarcha) {
            return pasos.includes(avance.fase) ? avance.fase : "empezando";
        }
        if (parada) {
            return "parada";
        }
        if (mensaje !== "") {
            return "fallo";
        }
        if (enEspera && !hayOtra) {
            return "lista";
        }
        if (aviso === null) {
            return "mirando";
        }
        return aviso.hay ? (aviso.lista ? "lista" : "nueva") : "al-dia";
    }

    // De la que ya está esperando el reinicio, el equipo mismo sabe qué trae.
    readonly property var loNuevo: {
        const e = equipo.espera;
        if (fase === "lista" && e && (aviso === null || !aviso.version || aviso.huella !== e.huella)) {
            return { version: e.version, cuando: 0, novedades: e.novedades || [] };
        }
        return aviso || {};
    }

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.icon: "andromeda-actualizar"
    preferredRepresentation: enBarra ? compactRepresentation : fullRepresentation
    toolTipMainText: Estilo.t("Actualizar ahora", "Update now")
    toolTipSubText: {
        if (enMarcha) {
            return avance.fase === "bajando" && avance.porcentaje ? Estilo.t("Bajando la versión nueva: ", "Downloading the new version: ") + Math.floor(avance.porcentaje) + " %" : Estilo.t("Trayendo la versión nueva…", "Getting the new version…");
        }
        return enEspera ? Estilo.t("Hay una versión lista: entra al reiniciar.", "A new version is ready: it starts on reboot.") : Estilo.t("Mira si hay una versión nueva y tráela sin esperar.", "See if there is a new version and get it without waiting.");
    }

    Plasmoid.contextualActions: [
        PlasmaCore.Action {
            text: Estilo.t("Actualizar ahora", "Update now")
            icon.name: "andromeda-actualizar"
            enabled: !raiz.enMarcha && !raiz.pedida
            onTriggered: { raiz.actualizar(); raiz.expanded = true; }
        },
        PlasmaCore.Action {
            text: Estilo.t("Reiniciar con la versión nueva", "Reboot into the new version")
            icon.name: "system-reboot"
            visible: raiz.enEspera && !raiz.enMarcha
            onTriggered: raiz.reiniciar()
        }
    ]

    // ── Preguntar ──
    function leerEquipo() {
        ordenes.leer([programa, "estado", "--json"], (d) => {
            if (d.error === undefined) {
                equipo = d;
            }
        });
    }

    function buscar() {
        if (mirando || enMarcha || pedida) {
            return;
        }
        mirando = true;
        mensaje = "";
        parada = false;
        ordenes.leer([programa, "buscar", "--json"], (d) => {
            mirando = false;
            if (enMarcha || pedida) {
                return;
            }
            if (d.error !== undefined) {
                if (aviso === null && !enEspera) {
                    mensaje = d.mensaje || d.error;
                }
                return;
            }
            aviso = d;
            buscado = Date.now();
        });
    }

    // Al abrirse: cómo está el equipo y, si no se acaba de preguntar, si hay algo nuevo.
    function abrirse() {
        leerEquipo();
        if (enMarcha) {
            leerAvance();
        } else if (Date.now() - buscado > 120000 || mensaje !== "") {
            buscar();
        }
    }

    // ── Hacer ──
    function actualizar() {
        if (pedida || enMarcha) {
            return;
        }
        mensaje = "";
        parada = false;
        avance = {};
        apretado = Date.now();
        pedida = true;
        laPedi = true;
        paciencia.restart();
        if (aviso === null) {
            // Para que el papel diga qué viene, aunque se haya empezado sin mirar.
            ordenes.leer([programa, "buscar", "--json"], (d) => { if (d.error === undefined) { aviso = d; buscado = Date.now(); } });
        }
        ordenes.leer([programa, "ya", "--json"], (d) => {
            if (d.listo !== true) {
                pedida = false;
                mensaje = d.mensaje || d.error || Estilo.t("No se pudo empezar.", "It could not start.");
                return;
            }
            leerAvance();
        });
    }

    function detener() {
        parada = true;                           // se nota en cuanto el servicio se detiene
        laPedi = false;
        ordenes.pedir([programa, "detener", "--json"]);
    }

    function reiniciar() {
        expanded = false;
        ordenes.pedir([programa, "reiniciar"]);
    }

    function leerAvance() {
        ordenes.correr("cat /run/andromeda/actualizar.json 2>/dev/null", (salida) => {
            let d;
            try {
                d = JSON.parse(salida);
            } catch (e) {
                return;                          // todavía no lo escribe, o se leyó a medias
            }
            if (pedida && d.empezo * 1000 < apretado - 1500) {
                return;                          // es el de la vez pasada
            }
            avance = d;
            if (enMarcha) {
                pedida = false;
            } else if (pedida && !pasos.includes(d.fase)) {
                pedida = false;                  // acabó antes de que se notara la señal
                terminar(d);
            }
        });
    }

    // Terminó: se lee el final y se dice.
    function terminar(d) {
        if (d.fase === "fallo" || pasos.includes(d.fase)) {      // a medias también es falla: se cerró de golpe
            if (parada) {
                return;
            }
            ordenes.leer([programa, "estado", "--json"], (e) => {
                equipo = e.error === undefined ? e : equipo;
                mensaje = (e.avance && e.avance.mensaje) || Estilo.t("La actualización no terminó.", "The update did not finish.");
                avisar(Estilo.t("La versión nueva no se pudo traer", "Could not get the new version"), mensaje, false);
            });
            return;
        }
        parada = false;
        leerEquipo();
        if (d.fase === "al-dia") {
            aviso = { hay: false, lista: false, version: "", novedades: [] };
            buscado = Date.now();
        } else if (d.fase === "lista") {
            if (aviso !== null) {
                aviso = Object.assign({}, aviso, { lista: true });
            }
            avisar(Estilo.t("Versión nueva lista", "New version ready"), Estilo.t("Entra la próxima vez que reinicies. Tus archivos no se tocan.", "It starts the next time you reboot. Your files are untouched."), true);
        }
    }

    // Solo avisa el de la barra, y solo si nadie está mirando.
    function avisar(titulo, texto, conReinicio) {
        if (!enBarra || expanded || !laPedi) {
            laPedi = false;
            return;
        }
        laPedi = false;
        noticia.title = titulo;
        noticia.text = texto;
        noticia.actions = conReinicio ? [irse] : [];
        noticia.sendEvent();
    }

    onEnMarchaChanged: {
        if (enMarcha) {
            mensaje = "";
            parada = false;
            pedida = false;
            leerAvance();
        } else {
            ordenes.correr("cat /run/andromeda/actualizar.json 2>/dev/null", (salida) => {
                try {
                    avance = JSON.parse(salida);
                } catch (e) {
                    avance = { fase: "fallo" };
                }
                terminar(avance);
            });
        }
    }
    onALaVistaChanged: if (aLaVista) { abrirse(); }
    Component.onCompleted: if (aLaVista) { abrirse(); }

    Ordenes { id: ordenes }

    FolderListModel { id: senal; folder: "file:///run/andromeda"; nameFilters: ["actualizando"]; showDirs: false }
    FolderListModel { id: guardada; folder: "file:///run/ostree"; nameFilters: ["staged-deployment"]; showDirs: false }

    // El avance se lee solo mientras hay alguien viéndolo.
    Timer {
        interval: 500
        repeat: true
        running: (raiz.enMarcha || raiz.pedida) && raiz.aLaVista
        onTriggered: raiz.leerAvance()
    }
    Timer {
        interval: 1500
        repeat: true
        running: !raiz.enMarcha && raiz.avance.apps === "en-marcha" && raiz.aLaVista
        onTriggered: raiz.leerAvance()
    }
    // Si el servicio nunca contesta, el botón no se queda abajo para siempre.
    Timer { id: paciencia; interval: 20000; onTriggered: if (raiz.pedida) { raiz.pedida = false; raiz.mensaje = Estilo.t("No respondió. Inténtalo otra vez.", "It did not answer. Try again."); } }

    Notification {
        id: noticia
        componentName: "plasma_workspace"
        eventId: "notification"
        iconName: "andromeda-actualizar"
        autoDelete: false
    }
    NotificationAction { id: irse; label: Estilo.t("Reiniciar ahora", "Reboot now"); onActivated: raiz.reiniciar() }

    compactRepresentation: MouseArea {
        id: botoncito
        readonly property bool calma: Kirigami.Units.longDuration < 1 || GraphicsInfo.api === GraphicsInfo.Software
        Layout.minimumWidth: Plasmoid.formFactor === PlasmaCore.Types.Horizontal ? height : 0
        Layout.minimumHeight: Plasmoid.formFactor === PlasmaCore.Types.Vertical ? width : 0
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        hoverEnabled: true
        activeFocusOnTab: true

        function tocar() {
            raiz.expanded = !raiz.expanded;
        }

        onClicked: (m) => {
            if (m.button === Qt.MiddleButton) {
                raiz.actualizar();
                raiz.expanded = true;
            } else {
                tocar();
            }
        }
        Keys.onSpacePressed: tocar()
        Keys.onReturnPressed: tocar()

        Item {
            id: boton
            anchors.centerIn: parent
            width: Math.min(parent.width, parent.height, 34)
            height: width

            Image {
                anchors.fill: parent
                source: Qt.resolvedUrl("../images/barra.png")
                mipmap: true
            }
            Image {
                anchors.fill: parent
                source: Qt.resolvedUrl("../images/barra-luz.png")
                mipmap: true
                opacity: raiz.enEspera || raiz.enMarcha ? 0.9 : botoncito.containsMouse ? 0.45 : 0
                Behavior on opacity { NumberAnimation { duration: 260 } }
            }
            Image {
                id: flecha
                anchors.fill: parent
                source: Qt.resolvedUrl("../images/barra-flecha.png")
                mipmap: true
                RotationAnimator {
                    target: flecha
                    running: raiz.enMarcha && !botoncito.calma
                    from: 0
                    to: 360
                    duration: 1900
                    loops: Animation.Infinite
                    onStopped: Qt.callLater(() => { flecha.rotation = 0; })
                }
            }
        }

        Accessible.role: Accessible.Button
        Accessible.name: raiz.toolTipMainText
        Accessible.description: raiz.toolTipSubText
        Accessible.onPressAction: tocar()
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
        // Con el tamaño natural como mínimo: si la primera vez tarda en dibujarse, KWin deja la
        // ventanita de la barra en el mínimo que declare y ya no crece.
        Layout.preferredWidth: raiz.enVentana ? 960 : 864
        Layout.preferredHeight: raiz.enVentana ? 620 : 540
        Layout.minimumWidth: raiz.enVentana ? 940 : Math.min(864, Math.round(Screen.width * 0.9))
        Layout.minimumHeight: raiz.enVentana ? 620 : Math.min(540, Math.round(Screen.height * 0.8))
        clip: true

        Component.onCompleted: correo.tomarFoco()
        Connections {
            target: raiz
            function onExpandedChanged() {
                if (raiz.expanded) {
                    correo.tomarFoco();
                }
            }
        }

        Loader {
            id: marco
            anchors.fill: parent
            active: raiz.enVentana
            sourceComponent: Escenario {
                nombre: "actualizar"
                conCielo: false                  // la pared lo tapa
                anchoIdeal: 1080
                altoIdeal: 675
                onArgumento: (que) => { if (que === "ya") { raiz.actualizar(); } }
            }
        }

        Correo {
            id: correo
            readonly property real escala: Math.min(hoja.width / width, hoja.height / height)
            anchors.centerIn: parent
            scale: escala
            sobra: Qt.size((hoja.width / escala - width) / 2, (hoja.height / escala - height) / 2)
            calma: marco.item ? marco.item.calma : Kirigami.Units.longDuration < 1 || GraphicsInfo.api === GraphicsInfo.Software
            fase: raiz.fase
            aviso: raiz.loNuevo
            avance: raiz.avance
            actual: raiz.equipo.actual ? raiz.equipo.actual.version : ""
            actualCuando: raiz.equipo.actual ? raiz.equipo.actual.cuando : 0
            recientes: raiz.equipo.novedades || []
            advertencia: raiz.equipo.advertencia_texto || ""
            mensaje: raiz.mensaje
            onActualizar: raiz.actualizar()
            onDetener: raiz.detener()
            onReiniciar: raiz.reiniciar()
            onCerrar: {
                if (marco.item) {
                    marco.item.cerrar();
                } else {
                    raiz.expanded = false;
                }
            }
        }
    }
}
