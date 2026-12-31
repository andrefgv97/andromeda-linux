/*
    Ambiente y música: el lugar y la pieza de cada tema, en un caracol y una cajita de música.

    En la barra son dos iconitos. Un clic enciende el suyo y abre la vitrina un momento, para ver qué está sonando
    (se cierra sola si no entras); otro clic lo apaga. Con la rueda se sube y se baja, y con el botón de en medio se
    callan los dos. También se puede poner en el escritorio.

    Quien toca es andromeda-ambiente.service; con los dos apagados no hay nada corriendo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.workspace.dbus as DBus
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    readonly property string servicio: "org.andromedalinux.Ambiente"
    readonly property string objeto: "/org/andromedalinux/Ambiente"
    readonly property bool enBarra: Plasmoid.formFactor === PlasmaCore.Types.Horizontal || Plasmoid.formFactor === PlasmaCore.Types.Vertical
    property var estado: ({ ambiente: {}, musica: {}, ignorar: [] })
    property bool sabido: false                  // ya se preguntó cómo se llaman las cosas
    property string encima: ""                   // sobre cuál de los dos está el puntero, en la barra
    property bool sola: false                    // la vitrina se abrió sola: también se va sola
    property bool sinAceleracion: false
    property var pendiente: ({})

    readonly property var callado: estado.callado || null
    readonly property bool encendido: estado.ambiente.encendido === true || estado.musica.encendido === true

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.icon: "andromeda-ambiente"
    preferredRepresentation: enBarra ? compactRepresentation : fullRepresentation
    toolTipMainText: encima === "" ? Estilo.t("Ambiente y música", "Ambience and music") : estado[encima].nombre || titulo(encima)
    toolTipSubText: {
        if (encima === "") {
            return "";
        }
        const suyo = estado[encima];
        if (!suyo.encendido) {
            return titulo(encima) + Estilo.t(". Un clic para oírlo.", ". Click to hear it.");
        }
        return (callado ? callado.dice : suyo.volumen + " %") + Estilo.t(". Clic: apagar. Rueda: volumen.", ". Click: turn off. Wheel: volume.");
    }

    function titulo(cual) {
        return cual === "musica" ? Estilo.t("Música", "Music") : Estilo.t("Ambiente", "Ambience");
    }

    // ── El servicio ──────────────────────────────────────────────────────────
    function llamar(que, argumentos, firma, alTerminar) {
        DBus.SessionBus.asyncCall({
            service: servicio, path: objeto, iface: servicio, member: que, arguments: argumentos, signature: firma
        }, (r) => alTerminar && alTerminar(r.value), () => alTerminar && alTerminar(null));
    }

    function recibir(texto) {
        try {
            const nuevo = JSON.parse(String(texto));
            // Lo que se acaba de mover manda sobre lo que el servicio todavía no sabe.
            for (const cual in pendiente) {
                nuevo[cual] = Object.assign({}, nuevo[cual], pendiente[cual]);
            }
            estado = nuevo;
            sabido = true;
        } catch (e) {
            // El siguiente aviso lo corrige.
        }
    }

    // Con el servicio dormido se pregunta al programa, que lee los archivos sin despertarlo.
    function preguntar() {
        if (vigia.registered) {
            llamar("Estado", [], "", (r) => r !== null && recibir(r));
        } else {
            ordenes.leer(["/usr/bin/andromeda-ambiente", "--json"], (d) => d.ambiente && recibir(JSON.stringify(d)));
        }
    }

    function cambiar(cual, que) {
        const nuevo = Object.assign({}, estado);
        nuevo[cual] = Object.assign({}, estado[cual], que);
        estado = nuevo;
        const falta = Object.assign({}, pendiente);
        falta[cual] = Object.assign({}, falta[cual], que);
        pendiente = falta;
        if (!mandar.running) {
            mandar.start();
        }
    }

    function encender(cual, si) {
        cambiar(cual, { encendido: si });
    }

    function subir(cual, volumen) {
        cambiar(cual, { volumen: Math.round(volumen), encendido: true });
    }

    function poner(cual, tema) {
        const como = (estado[cual].lista || []).find((x) => x[0] === tema);
        // El del tema puesto no se fija: así vuelve a seguir al tema.
        cambiar(cual, { de: tema === estado.tema ? "" : tema, tema: tema, nombre: como ? como[1] : "" });
    }

    function ignorar(clave, si) {
        const lista = (estado.ignorar || []).filter((x) => x !== clave);
        llamar("Cambiar", [new DBus.string(JSON.stringify({ ignorar: si ? lista.concat(clave) : lista }))], "(s)", (r) => r !== null && recibir(r));
    }

    // Al arrastrar no se le habla al servicio por cada punto: cada siete centésimas, con lo último.
    Timer {
        id: mandar
        interval: 70
        onTriggered: {
            const va = raiz.pendiente;
            const pide = {};
            for (const cual in va) {
                pide[cual] = {};
                for (const clave of ["encendido", "volumen", "de"]) {
                    if (va[cual][clave] !== undefined) {
                        pide[cual][clave] = va[cual][clave];
                    }
                }
            }
            raiz.pendiente = ({});
            raiz.llamar("Cambiar", [new DBus.string(JSON.stringify(pide))], "(s)", (r) => {
                if (r !== null) {
                    raiz.recibir(r);
                } else {
                    raiz.preguntar();
                }
            });
        }
    }

    Ordenes { id: ordenes }

    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: raiz.servicio
        path: raiz.objeto
        iface: raiz.servicio
        function dbusCambio(texto) {
            raiz.recibir(texto);
        }
    }

    DBus.DBusServiceWatcher {
        id: vigia
        busType: DBus.BusType.Session
        watchedService: raiz.servicio
        onRegisteredChanged: {
            if (registered) {
                raiz.preguntar();
            } else if (raiz.encendido) {
                raiz.preguntar();                // se cayó o se reinicia
            }
        }
    }

    Component.onCompleted: {
        if (vigia.registered || !enBarra) {
            preguntar();
        }
        ordenes.correr("/usr/libexec/andromeda-aceleracion-grafica", (salida) => { sinAceleracion = salida === "no"; });
    }

    onExpandedChanged: {
        if (raiz.expanded) {
            preguntar();
        } else {
            sola = false;
        }
    }
    onEncimaChanged: {
        if (encima !== "" && !sabido) {
            preguntar();
        }
    }

    // ── En la barra ──────────────────────────────────────────────────────────
    Timer {
        id: despedida
        interval: 5200
        onTriggered: {
            if (raiz.sola) {
                raiz.expanded = false;
            }
        }
    }

    function tocar(cual) {
        const si = estado[cual].encendido !== true;
        encender(cual, si);
        if (si && !expanded) {
            sola = true;
            expanded = true;
        }
        if (sola) {
            despedida.restart();
        }
    }

    function rodar(cual, arriba) {
        const suyo = estado[cual];
        const volumen = Math.max(0, Math.min(100, (suyo.encendido ? suyo.volumen || 0 : 0) + (arriba ? 5 : -5)));
        if (volumen === 0) {
            encender(cual, false);
        } else {
            subir(cual, volumen);
        }
        // El letrerito de siempre, con el nombre de lo que suena.
        DBus.SessionBus.asyncCall({
            service: "org.kde.plasmashell", path: "/org/kde/osdService", iface: "org.kde.osdService", member: "mediaPlayerVolumeChanged",
            arguments: [new DBus.int32(volumen), new DBus.string(suyo.nombre || titulo(cual)), new DBus.string("andromeda-ambiente")], signature: "(iss)"
        });
    }

    Plasmoid.contextualActions: [
        PlasmaCore.Action {
            text: Estilo.t("Callar los dos", "Silence both")
            icon.name: "audio-volume-muted"
            visible: raiz.encendido
            onTriggered: {
                raiz.encender("ambiente", false);
                raiz.encender("musica", false);
            }
        },
        PlasmaCore.Action {
            text: Estilo.t("Abrir la vitrina", "Open the display case")
            icon.name: "andromeda-ambiente"
            visible: raiz.enBarra
            onTriggered: raiz.expanded = true
        }
    ]

    compactRepresentation: Item {
        id: iconitos
        readonly property bool echado: Plasmoid.formFactor !== PlasmaCore.Types.Vertical
        readonly property real lado: Math.min(34, echado ? height : width)
        readonly property real paso: lado * 0.94 + 2

        Layout.minimumWidth: echado ? paso * 2 + 4 : 0
        Layout.maximumWidth: echado ? paso * 2 + 4 : Infinity
        Layout.minimumHeight: echado ? 0 : paso * 2 + 4
        Layout.maximumHeight: echado ? Infinity : paso * 2 + 4

        Repeater {
            model: ["ambiente", "musica"]

            MouseArea {
                id: uno
                required property string modelData
                required property int index
                readonly property bool prendido: raiz.estado[modelData].encendido === true

                x: iconitos.echado ? 2 + index * iconitos.paso : 0
                y: iconitos.echado ? 0 : 2 + index * iconitos.paso
                width: iconitos.echado ? iconitos.paso : iconitos.width
                height: iconitos.echado ? iconitos.height : iconitos.paso
                acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                hoverEnabled: true
                activeFocusOnTab: true

                onContainsMouseChanged: {
                    if (containsMouse) {
                        raiz.encima = modelData;
                    } else if (raiz.encima === modelData) {
                        raiz.encima = "";
                    }
                }
                onClicked: (m) => {
                    if (m.button === Qt.MiddleButton) {
                        raiz.encender("ambiente", false);
                        raiz.encender("musica", false);
                    } else {
                        raiz.tocar(modelData);
                    }
                }
                property int vuelo: 0
                onWheel: (rueda) => {
                    vuelo += rueda.angleDelta.y;
                    while (Math.abs(vuelo) >= 120) {
                        raiz.rodar(modelData, vuelo > 0);
                        vuelo -= vuelo > 0 ? 120 : -120;
                    }
                }
                Keys.onSpacePressed: raiz.tocar(modelData)
                Keys.onReturnPressed: raiz.tocar(modelData)
                Keys.onUpPressed: raiz.rodar(modelData, true)
                Keys.onDownPressed: raiz.rodar(modelData, false)

                Repeater {
                    model: ["no", "si"]

                    Image {
                        required property string modelData
                        readonly property bool este: (modelData === "si") === uno.prendido
                        anchors.centerIn: parent
                        width: iconitos.lado * (uno.pressed ? 0.88 : 0.94)
                        height: width
                        mipmap: true
                        source: Qt.resolvedUrl("../images/barra-" + (uno.modelData === "musica" ? "cajita" : "caracol") + "-" + modelData + ".webp")
                        // Callado sigue encendido, pero a media luz.
                        opacity: modelData === "no" ? (este || raiz.callado && uno.modelData === "ambiente" ? 1 : 0) : este ? raiz.callado ? 0.55 : 1 : 0
                        visible: opacity > 0.01
                        Behavior on opacity { NumberAnimation { duration: 220 } }
                    }
                }

                Rectangle {
                    anchors.fill: parent
                    anchors.margins: 1
                    visible: uno.activeFocus
                    radius: 6
                    color: "transparent"
                    border.width: 2
                    border.color: Kirigami.Theme.highlightColor
                }

                Accessible.role: Accessible.CheckBox
                Accessible.name: raiz.titulo(modelData) + (raiz.estado[modelData].nombre ? ": " + raiz.estado[modelData].nombre : "")
                Accessible.checkable: true
                Accessible.checked: prendido
                Accessible.onPressAction: raiz.tocar(modelData)
                Accessible.onToggleAction: raiz.tocar(modelData)
            }
        }
    }

    // ── La vitrina ───────────────────────────────────────────────────────────
    fullRepresentation: Globo {
        enBarra: raiz.enBarra
        abierto: raiz.expanded
        boton: raiz.compactRepresentationItem
        sourceComponent: raiz.lamina
    }
    preloadFullRepresentation: enBarra
    readonly property Component lamina: Item {
        id: vitrina
        readonly property bool calma: Kirigami.Units.longDuration < 1 || GraphicsInfo.api === GraphicsInfo.Software || raiz.sinAceleracion
        readonly property bool aLaVista: raiz.enBarra ? raiz.expanded : visible
        // En la barra el globo ya trae su propio marco; en el escritorio lleva su tarjeta.
        readonly property int orilla: raiz.enBarra ? 6 : 28

        Layout.preferredWidth: 520 + orilla * 2
        Layout.preferredHeight: 400 + orilla * 2 + (raiz.enBarra ? 0 : 6)
        Layout.minimumWidth: Layout.preferredWidth
        Layout.minimumHeight: Layout.preferredHeight
        Layout.maximumWidth: raiz.enBarra ? Layout.preferredWidth : Infinity
        Layout.maximumHeight: raiz.enBarra ? Layout.preferredHeight : Infinity

        // Entrar es quedarse: ya no se cierra sola.
        HoverHandler {
            onHoveredChanged: {
                if (hovered) {
                    raiz.sola = false;
                }
            }
        }

        Loader {
            active: !raiz.enBarra
            anchors.fill: parent
            anchors.margins: 12
            anchors.bottomMargin: 18
            sourceComponent: Tarjeta {}
        }

        Item {
            id: mueble
            width: 520
            height: 400
            anchors.horizontalCenter: parent.horizontalCenter
            y: Math.max(vitrina.orilla, (parent.height - height - (raiz.enBarra ? 0 : 6)) / 2)

            // El estante: su cara de arriba, el canto y la sombra que echa.
            Item {
                id: estante
                x: raiz.enBarra ? -vitrina.orilla : -10
                width: parent.width - x * 2
                y: 172

                Rectangle {
                    x: 5
                    width: parent.width - 10
                    height: 78
                    gradient: Gradient {
                        GradientStop { position: 0; color: Estilo.velo(0) }
                        GradientStop { position: 1; color: Estilo.velo(0.12) }
                    }
                }
                // La sombra, más angosta mientras más abajo.
                Repeater {
                    model: 7

                    Rectangle {
                        required property int index
                        x: 5 + index * 2
                        y: 86 + index * 2
                        width: estante.width - x * 2
                        height: 2
                        color: Qt.rgba(0, 0, 0, 0.27 * Math.pow(1 - index / 7, 1.5))
                    }
                }
                // La moldura del canto, que sobresale un poco de los lados.
                Rectangle {
                    y: 77
                    width: parent.width
                    height: 9
                    radius: 3
                    gradient: Gradient {
                        GradientStop { position: 0; color: Estilo.velo(0.36) }
                        GradientStop { position: 0.2; color: Estilo.velo(0.22) }
                        GradientStop { position: 0.8; color: Estilo.velo(0.15) }
                        GradientStop { position: 1; color: Estilo.velo(0.30) }
                    }
                }
            }

            Caracol {
                y: -12
                calma: vitrina.calma
                aLaVista: vitrina.aLaVista
                encendido: raiz.estado.ambiente.encendido === true
                volumen: raiz.estado.ambiente.volumen || 60
                callado: raiz.callado !== null
                nombre: raiz.estado.ambiente.nombre || ""
                onSubido: (v) => raiz.subir("ambiente", v)
                onAlternado: raiz.encender("ambiente", !encendido)
            }

            Cajita {
                x: parent.width - width
                y: -12
                calma: vitrina.calma
                aLaVista: vitrina.aLaVista
                encendido: raiz.estado.musica.encendido === true
                volumen: raiz.estado.musica.volumen || 60
                callado: raiz.callado !== null
                nombre: raiz.estado.musica.nombre || ""
                pieza: raiz.estado.musica.tema || ""
                onSubido: (v) => raiz.subir("musica", v)
                onAlternado: raiz.encender("musica", !encendido)
            }

            RowLayout {
                x: 10
                width: parent.width - 20
                y: 274
                spacing: 30

                Repeater {
                    model: ["ambiente", "musica"]

                    Ficha {
                        required property string modelData
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        titulo: raiz.titulo(modelData)
                        datos: raiz.estado[modelData]
                        onEncender: (valor) => raiz.encender(modelData, valor)
                        onOtra: (tema) => raiz.poner(modelData, tema)
                    }
                }
            }

            // Por qué está en silencio, y cómo evitarlo.
            Row {
                x: 10
                anchors.bottom: parent.bottom
                spacing: 8

                Text {
                    text: {
                        if (raiz.estado.error) {
                            return Estilo.t("No se pudo tocar: ", "It could not play: ") + raiz.estado.error;
                        }
                        if (raiz.callado) {
                            return raiz.callado.dice + ".";
                        }
                        const sigue = raiz.estado.ignorar || [];
                        return raiz.encendido && sigue.length > 0 ? Estilo.t("No se calla por: ", "Keeps playing over: ") + sigue.join(", ")
                            : Estilo.t("Se callan solos si suena otra cosa o usas el micrófono.", "They go quiet when something else plays or you use the microphone.");
                    }
                    color: raiz.callado || raiz.estado.error ? Estilo.texto : Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 13
                }

                Text {
                    id: liga
                    readonly property bool puede: raiz.callado !== null && raiz.callado.por === "otro"
                    visible: puede || raiz.callado === null && raiz.encendido && (raiz.estado.ignorar || []).length > 0
                    text: puede ? Estilo.t("Seguir aunque suene", "Keep playing anyway") : Estilo.t("quitar", "remove")
                    color: zonaLiga.containsMouse || activeFocus ? Estilo.texto : Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    font.underline: true
                    activeFocusOnTab: true

                    function hacer() {
                        if (puede) {
                            raiz.ignorar(raiz.callado.clave, true);
                        } else {
                            raiz.ignorar(raiz.estado.ignorar[raiz.estado.ignorar.length - 1], false);
                        }
                    }

                    MouseArea {
                        id: zonaLiga
                        anchors.fill: parent
                        anchors.margins: -8
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: liga.hacer()
                    }

                    Keys.onReturnPressed: hacer()
                    Keys.onSpacePressed: hacer()
                    Accessible.role: Accessible.Button
                    Accessible.name: text
                    Accessible.onPressAction: hacer()
                }
            }
        }
    }
}
