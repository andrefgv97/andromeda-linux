/*
    Modo Estudio: un previo de bulbos en rack. Subir la palanca enciende el modo; con la
    perilla se elige el buffer y con «Probar» se ve hasta dónde aguanta el equipo.

    En la barra es una luz piloto: apagada, un clic enciende el modo y abre el rack;
    encendida, el clic solo abre el rack (así nadie lo apaga sin querer a media toma). El
    clic de en medio lo enciende o lo apaga. Desde el menú se abre en su propia ventana
    (andromeda-ventana estudio). El trabajo lo hace /usr/bin/andromeda-estudio.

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

PlasmoidItem {
    id: raiz

    readonly property string programa: "/usr/bin/andromeda-estudio"
    readonly property bool enVentana: Qt.application.name !== "plasmashell"
    readonly property bool enBarra: Plasmoid.formFactor === PlasmaCore.Types.Horizontal || Plasmoid.formFactor === PlasmaCore.Types.Vertical
    // El rack está a la vista: solo entonces vale la pena leer cómo va cada segundo.
    readonly property bool aLaVista: !enBarra || expanded
    // El modo está encendido mientras su nombre tenga dueño en D-Bus: se sabe al momento.
    readonly property bool encendido: vigia.registered
    property string cambiando: ""                // "", "on" u "off": la palanca ya se movió, el equipo todavía no
    property var estado: ({})
    property var avance: null                    // cómo va la prueba de sonido
    property bool avanceAjeno: false             // la prueba la corrieron desde la terminal
    property var resultado: null                 // la última prueba
    property var puntos: []                      // la revisión del equipo
    property string aviso: ""
    property bool corteReciente: false           // hubo un corte hace menos de nueve segundos

    preferredRepresentation: enBarra ? compactRepresentation : fullRepresentation
    toolTipMainText: Estilo.t("Modo Estudio", "Studio Mode")
    toolTipSubText: {
        if (!encendido) {
            return Estilo.t("Apagado. Un clic y el equipo se dedica a grabar.", "Off. One click and the computer is all about recording.");
        }
        if (!estado.medido) {
            return Estilo.t("Esperando audio de PipeWire", "Waiting for PipeWire audio");
        }
        const cuanto = estado.buffer ? estado.buffer + Estilo.t(" muestras · ", " samples · ") + estado.ms + Estilo.t(" ms por ciclo", " ms per cycle") : "";
        const cortes = !estado.cortes ? Estilo.t("sin cortes", "no dropouts") : estado.cortes === 1 ? Estilo.t("1 corte", "1 dropout") : estado.cortes + Estilo.t(" cortes", " dropouts");
        return cuanto + (cuanto ? " · " : "") + cortes;
    }

    function encender(valor) {
        if (cambiando !== "" || valor === encendido) {
            return;
        }
        aviso = "";
        cambiando = valor ? "on" : "off";
        ordenes.leer([programa, cambiando, "--json"], (d) => {
            cambiando = "";
            recibir(d);
            if (d.error !== undefined) {
                avisar(Estilo.t("No se pudo encender.", "It could not turn on."));
            }
            revisar();
        });
    }

    function recibir(d) {
        if (d.activo === undefined) {
            return;
        }
        const falta = d.activo && d.ultimo ? 9000 - (Date.now() - 1000 * d.ultimo) : 0;
        corteReciente = falta > 0;
        if (corteReciente) {
            olvidarCorte.interval = falta;
            olvidarCorte.restart();
        }
        estado = d;
    }

    function leer() {
        ordenes.leer([programa, "estado", "--json"], recibir);
    }

    // Lo publica el servicio cada segundo; leer el archivo cuesta menos que correr el programa.
    // Detrás viene cómo va la prueba de sonido, por si la corrieron desde la terminal.
    function asomarse() {
        ordenes.correr("cd \"${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/andromeda\" && cat estudio.json 2>/dev/null; echo '\u001e'; cat estudio-prueba.json 2>/dev/null", (salida) => {
            const [modo, prueba] = salida.split("\u001e").map((x) => x.trim());
            try {
                if (modo) {
                    recibir(JSON.parse(modo));
                }
                if (prueba && (avance === null || avanceAjeno)) {
                    avanceAjeno = true;
                    avance = JSON.parse(prueba);
                }
            } catch (e) {
                // Se leyó justo al apagarse o entre un segundo y otro.
            }
            if (!prueba && avanceAjeno) {
                avanceAjeno = false;
                avance = null;
                leerResultado();
            }
        });
    }

    function revisar() {
        ordenes.leer([programa, "revisar", "--json"], (d) => { puntos = d.puntos || []; });
    }

    function leerResultado() {
        ordenes.leer([programa, "resultado"], (d) => { resultado = d.titulo ? d : null; });
    }

    function elegir(buffer) {
        estado = Object.assign({}, estado, { pedido: buffer });
        ordenes.leer([programa, "buffer", String(buffer), "--json"], recibir);
    }

    function probar() {
        if (avance) {
            ordenes.correr("pkill -TERM -u \"$(id -u)\" -f \"^/usr/bin/python3 /usr/bin/andromeda-estudio probar\"");
            return;
        }
        aviso = "";
        avance = { buffer: estado.pedido || 128, segundo: 0, total: 23, cortes: 0, escalon: 1, listos: [] };
        ordenes.leer([programa, "probar", "--json"], (d) => {
            avance = null;
            if (d.error !== undefined) {
                resultado = d.titulo ? d : null;
                avisar(d.error);
            } else {
                resultado = d;
                puntos = d.puntos || puntos;
            }
            leer();
        });
    }

    // Las luces que se pueden arreglar desde aquí (por ahora, el arranque) se arreglan con un clic.
    function arreglar() {
        ordenes.leer([programa, "arreglar", "--json"], (d) => {
            avisar(d.texto || d.error || Estilo.t("No se pudo arreglar.", "It could not be fixed."));
            revisar();
        });
    }

    function abrir(programa) {
        if (programa === "andromeda-preparar")
            ordenes.pedir(["/usr/libexec/andromeda-ventana", "preparar", "tocar"]);
        else
            ordenes.pedir(["kstart", "--application", programa]);
        expanded = false;
    }

    function avisar(texto) {
        aviso = texto;
        olvidarAviso.restart();
    }

    onEncendidoChanged: leer()
    onALaVistaChanged: {
        if (aLaVista) {
            leer();
            revisar();
            leerResultado();
        }
    }
    Component.onCompleted: {
        leer();
        if (aLaVista) {
            revisar();
            leerResultado();
        }
    }

    Ordenes { id: ordenes }

    DBus.DBusServiceWatcher {
        id: vigia
        busType: DBus.BusType.Session
        watchedService: "org.andromedalinux.Estudio"
    }

    // Con el rack a la vista, cada segundo; en la barra basta de vez en cuando, por los cortes.
    Timer {
        interval: raiz.aLaVista ? 1000 : 6000
        repeat: true
        running: raiz.encendido || raiz.avanceAjeno
        onTriggered: raiz.asomarse()
    }

    Timer {
        interval: 600
        repeat: true
        running: raiz.avance !== null && !raiz.avanceAjeno && raiz.aLaVista
        onTriggered: ordenes.correr("cat \"${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/andromeda/estudio-prueba.json\" 2>/dev/null", (salida) => {
            if (raiz.avance && salida !== "") {
                try {
                    raiz.avance = JSON.parse(salida);
                } catch (e) {
                    // Entre un segundo y otro.
                }
            }
        })
    }

    // Conectar o quitar la interfaz cambia la revisión.
    Timer {
        interval: 10000
        repeat: true
        running: raiz.aLaVista && raiz.avance === null
        onTriggered: raiz.revisar()
    }

    Timer { id: olvidarAviso; interval: 7000; onTriggered: raiz.aviso = "" }
    Timer { id: olvidarCorte; onTriggered: raiz.corteReciente = false }

    compactRepresentation: MouseArea {
        id: piloto
        Layout.minimumWidth: Plasmoid.formFactor === PlasmaCore.Types.Horizontal ? height : 0
        Layout.minimumHeight: Plasmoid.formFactor === PlasmaCore.Types.Vertical ? width : 0
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        hoverEnabled: true
        activeFocusOnTab: true

        function tocar() {
            if (!raiz.encendido && raiz.cambiando === "") {
                raiz.encender(true);
                raiz.expanded = true;
            } else {
                raiz.expanded = !raiz.expanded;
            }
        }

        onClicked: (m) => m.button === Qt.MiddleButton ? raiz.encender(!raiz.encendido) : tocar()
        Keys.onSpacePressed: tocar()
        Keys.onReturnPressed: tocar()

        Image {
            anchors.centerIn: parent
            width: Math.min(parent.width, parent.height) * 1.9
            height: width
            source: Qt.resolvedUrl("../images/halo.png")
            opacity: joya.prendida ? (piloto.containsMouse ? 1 : 0.85) : 0
            Behavior on opacity { NumberAnimation { duration: 260 } }
        }

        Image {
            id: joya
            readonly property bool prendida: raiz.cambiando === "on" || (raiz.encendido && raiz.cambiando !== "off")
            anchors.centerIn: parent
            width: Math.min(parent.width, parent.height, 34)
            height: width
            mipmap: true
            source: Qt.resolvedUrl(prendida ? "../images/joya-encendida.png" : "../images/joya-apagada.png")
        }

        // Un corte se nota: la joya se pone roja unos segundos.
        Rectangle {
            anchors.centerIn: parent
            width: joya.width * 0.62
            height: width
            radius: width / 2
            color: "#FF4D6D"
            opacity: raiz.encendido && raiz.corteReciente ? 0.78 : 0
            Behavior on opacity { NumberAnimation { duration: 300 } }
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
        readonly property bool calma: Kirigami.Units.longDuration < 1 || GraphicsInfo.api === GraphicsInfo.Software

        Layout.preferredWidth: raiz.enVentana ? 888 : 840
        Layout.preferredHeight: raiz.enVentana ? 594 : 546
        // Desde la barra, el mínimo es su tamaño natural (o lo que quepa): si la primera vez tarda en
        // dibujarse, KWin deja la ventanita en el mínimo que declare y ya no crece.
        Layout.minimumWidth: raiz.enVentana ? 760 : Math.min(840, Math.round(Screen.width * 0.9))
        Layout.minimumHeight: raiz.enVentana ? 500 : Math.min(546, Math.round(Screen.height * 0.8))

        // En su propia ventana, el rack flota en el cielo de las demás (a 24 de la orilla).
        Loader {
            anchors.fill: parent
            active: raiz.enVentana
            sourceComponent: Escenario {
                nombre: "estudio"
                anchoIdeal: 888
                altoIdeal: 594
                Layout.minimumWidth: 760
                Layout.minimumHeight: 500
            }
        }

        Rack {
            anchors.centerIn: parent
            scale: Math.min((hoja.width - (raiz.enVentana ? 48 : 0)) / width, (hoja.height - (raiz.enVentana ? 48 : 0)) / height)
            calma: hoja.calma
            encendido: raiz.encendido
            cambiando: raiz.cambiando
            estado: raiz.estado
            avance: raiz.avance
            resultado: raiz.resultado
            puntos: raiz.puntos
            aviso: raiz.aviso
            corteReciente: raiz.corteReciente
            onAlternar: (valor) => raiz.encender(valor)
            onElegir: (buffer) => raiz.elegir(buffer)
            onProbar: raiz.probar()
            onArreglar: raiz.arreglar()
            onAbrir: (programa) => raiz.abrir(programa)
        }
    }
}
