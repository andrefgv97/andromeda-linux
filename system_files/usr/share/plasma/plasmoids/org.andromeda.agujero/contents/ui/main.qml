/*
    Agujero Negro: se traga anuncios, rastreadores y estafas en todo el equipo.

    En el escritorio es un widget: el agujero y cuántas lleva hoy. Desde el menú se abre en su
    propia ventana (andromeda-ventana agujero): a la izquierda, el agujero, que brilla más
    mientras más se ha tragado; a la derecha, una rebanada de meteorito con los controles. El
    trabajo lo hace andromeda-agujero.service; aquí solo se le pregunta y se le pide. Cuántas
    van lo dice el nombre de un archivo, /run/andromeda/agujero.TRAGADAS.PREGUNTAS.PAUSA.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import QtQml.Models
import Qt.labs.folderlistmodel
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    readonly property string programa: "/usr/bin/andromeda-agujero"
    readonly property bool enVentana: Qt.application.name !== "plasmashell"

    // ── Lo que dice la señal ──
    property string marca: ""
    readonly property var numeros: marca.split(".").slice(1).map(Number)
    readonly property bool encendido: marca !== ""
    readonly property int tragadas: numeros[0] || 0
    readonly property int preguntas: numeros[1] || 0
    readonly property real pausaHasta: numeros[2] || 0
    property real ahora: Date.now() / 1000
    readonly property bool pausado: encendido && pausaHasta > ahora
    readonly property int falta: Math.max(0, Math.ceil(pausaHasta - ahora))
    // Mil o dos mil en un día es lo normal al navegar: ahí ya brilla casi todo.
    readonly property real brillo: Math.min(1, 0.10 + 0.90 * Math.pow(tragadas / 2500, 0.42))

    // ── Lo que contesta el programa ──
    property var estado: ({ nivel: "normal", categorias: { anuncios: true, malware: true, adultos: false, apuestas: false, social: false }, permitidos: [], por: {}, semana: [], navegador: false })
    property string ocupado: ""                  // "todo" o "navegador": esperando la contraseña
    property string mensaje: ""

    signal cayo(string cual)

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.icon: "andromeda-agujero"
    preferredRepresentation: fullRepresentation
    toolTipMainText: Estilo.t("Agujero Negro", "Black Hole")
    toolTipSubText: !encendido ? Estilo.t("Dormido: los anuncios pasan de largo.", "Asleep: ads go right past it.")
        : pausado ? Estilo.t("En pausa", "Paused") : Estilo.t("Hoy se tragó ", "Swallowed today: ") + numero(tragadas)

    Plasmoid.contextualActions: [
        PlasmaCore.Action {
            text: raiz.pausado ? Estilo.t("Seguir tragando", "Resume") : Estilo.t("Pausar 5 minutos", "Pause for 5 minutes")
            icon.name: raiz.pausado ? "media-playback-start" : "media-playback-pause"
            visible: raiz.encendido
            onTriggered: raiz.pausar(!raiz.pausado)
        },
        PlasmaCore.Action {
            text: Estilo.t("Abrir Agujero Negro", "Open Black Hole")
            icon.name: "andromeda-agujero"
            onTriggered: raiz.abrirVentana()
        }
    ]

    function numero(n) {
        return Number(n).toLocaleString(Qt.locale(), "f", 0);
    }

    function abrirVentana() {
        ordenes.pedir(["/usr/libexec/andromeda-ventana", "agujero"]);
    }

    function recibir(d) {
        if (d.error !== undefined) {
            mensaje = d.mensaje || d.error;
            return false;
        }
        mensaje = "";
        estado = d;
        return true;
    }

    function leer() {
        ordenes.leer([programa, "estado", "--json"], (d) => { if (d.error === undefined) { estado = d; } });
    }

    function cambiar(partes) {
        ordenes.leer([programa].concat(partes).concat(["--json"]), (d) => {
            if (!recibir(d)) {
                leer();                          // lo que se tocó vuelve a como estaba
            }
        });
    }

    function pausar(valor) {
        cambiar(valor ? ["pausa"] : ["seguir"]);
    }

    // Esto pide contraseña: mientras, el interruptor espera.
    function encender(valor) {
        ocupado = "todo";
        ordenes.leer([programa, valor ? "on" : "off", "--json"], (d) => { ocupado = ""; recibir(d); });
    }

    function navegador(valor) {
        ocupado = "navegador";
        ordenes.leer([programa, "navegador", valor ? "on" : "off", "--json"], (d) => { ocupado = ""; recibir(d); });
    }

    onTragadasChanged: refresca.start()
    onEncendidoChanged: refresca.start()
    Component.onCompleted: leer()

    Timer { id: refresca; interval: 1200; onTriggered: if (raiz.enVentana) { raiz.leer(); } }
    Timer { interval: 1000; repeat: true; running: raiz.pausaHasta > raiz.ahora; onTriggered: raiz.ahora = Date.now() / 1000 }
    onPausaHastaChanged: ahora = Date.now() / 1000

    Ordenes { id: ordenes }

    // El sistema avisa cuando la señal cambia de nombre: no hay que estar preguntando.
    FolderListModel { id: senal; folder: "file:///run/andromeda"; nameFilters: ["agujero.*"]; showDirs: false; onCountChanged: if (count === 0) { raiz.marca = ""; } }
    Instantiator {
        model: senal
        delegate: QtObject {
            required property string fileName
            onFileNameChanged: raiz.marca = fileName
            Component.onCompleted: raiz.marca = fileName
        }
    }

    fullRepresentation: Item {
        id: hoja
        Layout.preferredWidth: raiz.enVentana ? 1120 : 224
        Layout.preferredHeight: raiz.enVentana ? 700 : 224
        Layout.minimumWidth: raiz.enVentana ? 960 : 150
        Layout.minimumHeight: raiz.enVentana ? 640 : 150

        Loader {
            anchors.fill: parent
            sourceComponent: raiz.enVentana ? ventana : widget
        }
    }

    Component {
        id: ventana
        Escenario {
            id: marco
            nombre: "agujero"
            conCielo: false
            anchoIdeal: 1120
            altoIdeal: 700
            onArgumento: (que) => { if (que === "pasa") { cuerpo.cara = 1; } }     // andromeda-ventana agujero pasa

            Ventana {
                id: cuerpo
                anchors.fill: parent
                calma: marco.calma
                agujero: raiz
            }
        }
    }

    Component {
        id: widget
        Widget {
            agujero: raiz
        }
    }
}
