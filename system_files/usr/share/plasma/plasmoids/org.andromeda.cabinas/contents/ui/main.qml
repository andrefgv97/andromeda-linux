/*
    Cabinas: la sala de control. Cada agente trabaja en su propia cabina, con su ratón y su
    teclado, y desde aquí los ves, los pausas, deshaces lo que hicieron o tomas el control.
    Se abre en su propia ventana (andromeda-ventana cabinas). El trabajo lo hace
    /usr/bin/andromeda-cabina.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.workspace.dbus as DBus
import org.andromeda.estilo
import "file:///usr/share/plasma/plasmoids/org.andromeda.despegue/contents/ui" as Despegue

PlasmoidItem {
    id: raiz

    readonly property string programa: "/usr/bin/andromeda-cabina"
    // Los mismos colores que llevan los cursores de los agentes (andromeda/cursores.py).
    readonly property var colores: ({ violeta: "#8B5CF6", cian: "#22D3EE", rosa: "#F472B6", ambar: "#FBBF24", verde: "#34D399", coral: "#FB7162" })
    property var cabinas: []
    // Solo cambia cuando hay una cabina más o una menos: si las miniaturas dependieran de
    // «cabinas», cada repaso cortaría y volvería a pedir su imagen en vivo.
    property var nombres: []
    property bool cargada: false
    property string elegida: ""
    readonly property var actual: cabinas.find((c) => c.nombre === elegida) || cabinas[0] || null
    readonly property bool mando: !!actual && !!actual.estado && actual.estado.control === "persona"
    property var cambios: []
    property bool mezclados: false
    property string sesion: ""
    property string panel: ""               // "", nueva, apps, cambios, tomas o conectar
    property var tomas: []                  // las de la cabina elegida, si trabaja en tomas
    readonly property bool enTomas: !!actual && actual.carpetas.some((c) => c.modo === "tomas")
    readonly property var tomaActual: tomas.find((x) => x.actual) || null
    property var apps: []                   // las que se pueden abrir en una cabina
    property bool ocupada: false
    property string aviso: ""
    readonly property var pide: actual && actual.estado && actual.estado.mano || null       // la elegida levantó la mano
    property var levantadas: []             // cuáles la tienen arriba; como «nombres», solo cambia si de verdad cambia
    property string tomarla: ""             // la llamaron desde un aviso para tomarle el control, en cuanto se sepa cómo está
    property int toma: 0

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "andromeda-cabinas"
    toolTipMainText: Estilo.t("Cabinas", "Booths")

    function tono(c) {
        return colores[c ? c.color : "violeta"] || colores.violeta;
    }

    function refrescar() {
        ordenes.leer([programa, "lista", "--json"], (d) => {
            if (d.cabinas !== undefined) {
                cabinas = d.cabinas;
                cargada = true;
                const n = cabinas.map((c) => c.nombre);
                if (n.join(" ") !== nombres.join(" ")) {
                    nombres = n;
                }
                mirarManos();
                if (!cabinas.some((c) => c.nombre === elegida)) {
                    elegida = cabinas.length > 0 ? cabinas[0].nombre : "";
                }
                if (tomarla !== "" && tomarla === elegida && actual && actual.estado) {
                    tomarla = "";
                    tomar(true);
                }
            }
        });
    }

    function mirarManos() {
        const arriba = cabinas.filter((c) => c.estado && c.estado.mano).map((c) => c.nombre);
        if (arriba.join(" ") !== levantadas.join(" ")) {
            levantadas = arriba;
        }
    }

    // Lo que avisa una cabina al momento: «trabajando», «en pausa», quién tiene el control.
    function actualizar(nuevo) {
        if (nuevo && nuevo.nombre) {
            cabinas = cabinas.map((c) => c.nombre === nuevo.nombre ? Object.assign({}, c, { estado: nuevo, abierta: true }) : c);
            mirarManos();
        }
    }

    function mirarCambios() {
        const de = elegida;
        if (de === "") {
            cambios = [];
            return;
        }
        ordenes.leer([programa, "cambios", de, "--json"], (d) => {
            if (de === elegida) {
                cambios = d.cambios || [];
                mezclados = d.mezclados === true;
            }
        });
    }

    function mirarTomas(alTerminar) {
        const de = elegida;
        if (!enTomas) {
            tomas = [];
            return;
        }
        ordenes.leer([programa, "tomas", de, "--json"], (d) => {
            // Solo si algo cambió: si no, la lista saltaría al principio en cada repaso.
            if (de === elegida && d.tomas && JSON.stringify(d.tomas) !== JSON.stringify(tomas)) {
                tomas = d.tomas;
            }
            if (alTerminar) {
                alTerminar();
            }
        });
    }

    function mandar(partes, alTerminar) {
        aviso = "";
        ordenes.leer([programa].concat(partes), (d, codigo) => {
            if (d.error !== undefined && codigo !== 0) {
                aviso = d.mensaje || d.error;
            }
            if (alTerminar) {
                alTerminar(d, codigo);
            }
            refrescar();
        });
    }

    function decirle(pedido) {
        if (actual) {
            mandar(["hacer", actual.nombre, JSON.stringify(pedido)]);
        }
    }

    function tomar(persona) {
        decirle({ hacer: "control", persona: persona });
    }

    onElegidaChanged: { tomas = []; mirarCambios(); mirarTomas(); }
    onEnTomasChanged: mirarTomas()

    Component.onCompleted: {
        ordenes.correr("echo \"${XDG_RUNTIME_DIR:-/run/user/$(id -u)}\"", (s) => { sesion = s; });
        refrescar();
    }

    Ordenes { id: ordenes }

    Timer {
        interval: 3500
        repeat: true
        running: true
        onTriggered: raiz.refrescar()
    }

    Timer {
        interval: 8000
        repeat: true
        running: raiz.panel === "" || raiz.panel === "tomas"
        onTriggered: { raiz.mirarCambios(); raiz.mirarTomas(); }
    }

    fullRepresentation: Escenario {
        id: sala
        nombre: "cabinas"
        // «cabinas mezcla» la elige; «cabinas mezcla:tomas» abre además su hoja, y «cabinas mezcla:control» te da el control.
        onArgumento: (cual) => {
            raiz.elegida = cual.split(":")[0];
            raiz.tomarla = cual.endsWith(":control") ? raiz.elegida : "";
            raiz.refrescar();
            if (cual.endsWith(":tomas")) {
                hojaDeTomas.empezar();
                raiz.panel = "tomas";
            }
        }

        Shortcut { sequence: "Escape"; enabled: raiz.panel !== ""; onActivated: raiz.panel = "" }

        // La pared: espuma acústica, con la lámpara arriba y los rincones a oscuras.
        Image {
            anchors.fill: parent
            source: Qt.resolvedUrl("../images/espuma.png")
            sourceSize.width: 192
            fillMode: Image.Tile
        }

        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: Qt.rgba(0.05, 0.03, 0.14, 0.15) }
                GradientStop { position: 0.55; color: Qt.rgba(0.04, 0.025, 0.12, 0.42) }
                GradientStop { position: 1; color: Qt.rgba(0.02, 0.01, 0.07, 0.85) }
            }
        }

        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Qt.rgba(0.02, 0.01, 0.07, 0.6) }
                GradientStop { position: 0.25; color: Qt.rgba(0.02, 0.01, 0.07, 0) }
                GradientStop { position: 0.75; color: Qt.rgba(0.02, 0.01, 0.07, 0) }
                GradientStop { position: 1; color: Qt.rgba(0.02, 0.01, 0.07, 0.6) }
            }
        }

        // ── La cabina elegida ──
        Letrero {
            id: letrero
            z: 2
            anchors.horizontalCenter: principal.horizontalCenter
            y: 16
            calma: sala.calma
            tono: !raiz.actual ? Estilo.violeta : raiz.mando ? "#FF3D6E" : raiz.pide ? "#E8D21D" : raiz.actual.estado && raiz.actual.estado.pausa !== "" ? "#F5A524" : raiz.tono(raiz.actual)
            encendido: !!raiz.actual && !!raiz.actual.estado
            texto: !raiz.actual ? Estilo.t("SIN CABINAS", "NO BOOTHS") : !raiz.actual.estado ? Estilo.t("CERRADA", "CLOSED") : raiz.mando ? Estilo.t("LA TIENES TÚ", "YOU ARE IN") : raiz.pide ? Estilo.t("LEVANTÓ LA MANO", "HAND RAISED")
                   : raiz.actual.estado.pausa === "grabando" ? Estilo.t("SILENCIO, GRABAS", "QUIET, RECORDING") : raiz.actual.estado.pausa !== "" ? Estilo.t("EN PAUSA", "PAUSED")
                   : raiz.actual.estado.haciendo !== "" || raiz.actual.estado.terminal && raiz.actual.estado.terminal.sigue ? Estilo.t("TRABAJANDO", "WORKING") : Estilo.t("LISTA", "READY")
        }

        Ventanal {
            id: principal
            visible: !!raiz.actual
            readonly property real anchoMaximo: parent.width - (raiz.cabinas.length > 1 ? 372 : 188)
            readonly property real altoMaximo: parent.height - 74 - 168
            height: Math.min(altoMaximo, (anchoMaximo - 2 * borde) / proporcion + 2 * borde)
            width: (height - 2 * borde) * proporcion + 2 * borde
            x: raiz.cabinas.length > 1 ? 36 + (anchoMaximo - width) / 2 : (parent.width - width - 92) / 2
            y: 70
            cabina: raiz.actual
            tono: raiz.tono(raiz.actual)
            sesion: raiz.sesion
            mando: raiz.mando
            calma: sala.calma
            toma: raiz.toma
            onPedirFoto: ordenes.pedir([raiz.programa, "hacer", raiz.actual.nombre, '{"hacer":"ver","persona":true,"sin_cursor":true}'], () => { raiz.toma += 1; })
            onCambio: (nuevo) => raiz.actualizar(nuevo)
            onSoltar: raiz.tomar(false)
            onPideControl: raiz.tomar(true)
            onMandoChanged: if (mando) forceActiveFocus()
        }

        Rotulo {
            visible: !!raiz.actual
            z: 2
            x: principal.x + 46
            y: principal.y + principal.height - 31
            rotation: -0.8
            texto: raiz.actual ? raiz.actual.titulo : ""
            tono: raiz.tono(raiz.actual)
            ancho: 300
        }

        // ── Su canal: cuánto del equipo le toca ──
        Canal {
            visible: !!raiz.actual
            x: principal.x + principal.width + 20
            y: principal.y + 4
            width: 68
            height: Math.min(principal.height - 8, 430)
            abierta: !!raiz.actual && !!raiz.actual.estado
            pausada: abierta && raiz.actual.estado.pausa !== ""
            tono: raiz.tono(raiz.actual)
            fuerza: raiz.actual ? (abierta && raiz.actual.estado.fuerza || raiz.actual.fuerza || 100) : 100
            uso: principal.uso
            memoria: principal.memoria
            tope: abierta && raiz.actual.estado.tope || 0
            haySolo: raiz.cabinas.filter((c) => c.estado).length > 1
            solo: haySolo && abierta && !pausada && raiz.cabinas.every((c) => c.nombre === raiz.elegida || !c.estado || c.estado.pausa !== "")
            // Mientras se mueve va directo a la cabina; al soltarlo se guarda.
            onMover: (f) => { if (abierta) { principal.llamar("Fuerza", [new DBus.int32(f)], "(i)"); } }
            onSoltar: (f) => raiz.mandar(["fuerza", raiz.actual.nombre, String(f), "--json"])
            onAlternarSolo: raiz.mandar(["solo", raiz.actual.nombre, "--json"])
        }

        // ── Las demás, en la pared ──
        Column {
            anchors { right: parent.right; rightMargin: 30; top: parent.top; topMargin: 70 }
            spacing: 22
            visible: raiz.cabinas.length > 1

            Repeater {
                model: {
                    const otras = raiz.nombres.filter((n) => n !== raiz.elegida);
                    return otras.length <= 3 ? otras : otras.filter((n) => raiz.levantadas.includes(n)).concat(otras.filter((n) => !raiz.levantadas.includes(n))).slice(0, 3);
                }

                Item {
                    id: otra
                    required property string modelData
                    readonly property var cabina: raiz.cabinas.find((c) => c.nombre === modelData) || null
                    property int fotos: 0
                    width: 196
                    height: 138
                    activeFocusOnTab: true

                    Ventanal {
                        anchors.fill: parent
                        grande: false
                        cabina: otra.cabina
                        tono: raiz.tono(otra.cabina)
                        sesion: raiz.sesion
                        calma: sala.calma
                        toma: otra.fotos
                        onCambio: (nuevo) => raiz.actualizar(nuevo)
                        onPedirFoto: ordenes.pedir([raiz.programa, "hacer", otra.modelData, '{"hacer":"ver","persona":true,"sin_cursor":true}'], () => { otra.fotos += 1; })
                    }

                    Rotulo {
                        x: 18
                        y: parent.height - 19
                        rotation: 0.9
                        letra: 11
                        ancho: 160
                        texto: otra.cabina ? otra.cabina.titulo : ""
                        tono: raiz.tono(otra.cabina)
                    }

                    // Un foquito con el color de la cabina: encendido si el agente trabaja, amarillo si te necesita.
                    Rectangle {
                        anchors { right: parent.right; rightMargin: 8; top: parent.top; topMargin: 5 }
                        width: 10
                        height: 10
                        radius: 5
                        color: !otra.cabina || !otra.cabina.estado ? "#2A2550" : otra.cabina.estado.mano ? "#FFE83D" : raiz.tono(otra.cabina)
                        border.width: 1
                        border.color: Qt.rgba(1, 1, 1, 0.4)
                    }

                    Rectangle {
                        anchors.fill: parent
                        anchors.margins: -3
                        radius: 8
                        visible: otra.activeFocus || zona.containsMouse
                        color: "transparent"
                        border.width: 2
                        border.color: otra.activeFocus ? Estilo.cian : Qt.rgba(1, 1, 1, 0.35)
                    }

                    MouseArea {
                        id: zona
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: raiz.elegida = otra.modelData
                    }

                    Keys.onReturnPressed: raiz.elegida = modelData
                    Accessible.role: Accessible.Button
                    Accessible.name: cabina ? cabina.titulo : ""
                    Accessible.onPressAction: raiz.elegida = modelData
                }
            }
        }

        // ── Todavía no hay ninguna: por el vidrio se ve la galaxia ──
        Item {
            visible: raiz.cargada && raiz.cabinas.length === 0
            anchors.horizontalCenter: parent.horizontalCenter
            y: 70
            width: Math.min(parent.width - 120, 780)
            height: parent.height - 74 - 168
            id: vacia

            Item {
                anchors.fill: parent
                anchors.margins: 34
                clip: true
                Despegue.Fondo { anchors.fill: parent; quieto: sala.calma; recorrido: 0 }
                Rectangle { anchors.fill: parent; color: Qt.rgba(0.03, 0.02, 0.1, 0.45) }

                Column {
                    anchors.centerIn: parent
                    width: parent.width - 120
                    spacing: 14

                    Text {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        text: Estilo.t("Tú con tu ratón, ellos con el suyo", "You with your mouse, they with theirs")
                        color: Estilo.texto
                        font.family: Estilo.letra
                        font.pixelSize: 25
                        font.weight: Font.DemiBold
                        wrapMode: Text.WordWrap
                    }

                    Text {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        text: Estilo.t("Cada agente trabaja en su propia cabina: un escritorio aparte que no mueve tu cursor ni tus ventanas, y que solo ve las carpetas que le compartas.",
                                       "Each agent works in its own booth: a separate desktop that does not move your cursor or your windows, and only sees the folders you share with it.")
                        color: Estilo.textoSuave
                        font.family: Estilo.letra
                        font.pixelSize: 15
                        wrapMode: Text.WordWrap
                        lineHeight: 1.2
                    }
                }

                Image { anchors.fill: parent; source: Qt.resolvedUrl("../images/vidrio.png"); opacity: 0.7 }
            }

            BorderImage {
                width: parent.width * 2
                height: parent.height * 2
                scale: 0.5
                transformOrigin: Item.TopLeft
                source: Qt.resolvedUrl("../images/marco.png")
                border { left: 110; top: 110; right: 110; bottom: 110 }
            }
        }

        // ── La consola ──
        Item {
            id: consola
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: 142

            Rectangle {
                anchors { left: parent.left; right: parent.right; bottom: parent.top }
                height: 26
                gradient: Gradient {
                    GradientStop { position: 0; color: Qt.rgba(0, 0, 0, 0) }
                    GradientStop { position: 1; color: Qt.rgba(0, 0, 0, 0.55) }
                }
            }

            Image {
                anchors.fill: parent
                source: Qt.resolvedUrl("../images/consola.png")
                sourceSize.height: 150
                fillMode: Image.TileHorizontally
            }

            Repeater {
                model: 4
                Image {
                    required property int index
                    width: 20
                    height: 20
                    x: index % 2 === 0 ? 12 : consola.width - 32
                    y: index < 2 ? 14 : consola.height - 32
                    rotation: index * 47
                    source: Qt.resolvedUrl("../images/tornillo.png")
                    mipmap: true
                }
            }

            // En una ventana angosta las teclas se juntan, para que quepan todas.
            RowLayout {
                readonly property bool angosta: consola.width < 1060
                readonly property int orilla: angosta ? 40 : 52
                anchors { fill: parent; leftMargin: orilla; rightMargin: orilla; topMargin: 18; bottomMargin: 12 }
                spacing: angosta ? 4 : 14

                Tecla {
                    redonda: true
                    luz: "#FFD3DF"
                    encendida: raiz.mando
                    disponible: !!raiz.actual && !!raiz.actual.estado
                    icono: raiz.mando ? "edit-undo-symbolic" : "input-mouse-symbolic"
                    texto: raiz.mando ? Estilo.t("Devolver el control", "Give it back") : Estilo.t("Tomar el control", "Take control")
                    onClicked: raiz.tomar(!raiz.mando)
                }

                Tecla {
                    readonly property bool pausada: !!raiz.actual && !!raiz.actual.estado && raiz.actual.estado.pausa !== ""
                    luz: "#F5A524"
                    encendida: pausada
                    disponible: !!raiz.actual && !!raiz.actual.estado && !raiz.mando
                    icono: pausada ? "media-playback-start-symbolic" : "media-playback-pause-symbolic"
                    texto: pausada ? Estilo.t("Seguir", "Resume") : Estilo.t("Pausa", "Pause")
                    onClicked: raiz.decirle({ hacer: "pausa", valor: !pausada })
                }

                // La pantallita de la consola: cuántos cambios hay en tus carpetas.
                Item {
                    Layout.preferredWidth: consola.width < 1060 ? 190 : 214
                    Layout.preferredHeight: 106

                    Rectangle {
                        width: parent.width
                        height: 72
                        y: 4
                        radius: 8
                        color: "#05040F"
                        border.width: 2
                        border.color: Qt.rgba(1, 1, 1, 0.16)

                        Rectangle {
                            anchors.fill: parent
                            anchors.margins: 5
                            radius: 4
                            gradient: Gradient {
                                GradientStop { position: 0; color: "#0E3A44" }
                                GradientStop { position: 1; color: "#0A2730" }
                            }
                        }

                        Column {
                            anchors.centerIn: parent
                            spacing: 0

                            Text {
                                anchors.horizontalCenter: parent.horizontalCenter
                                text: !raiz.enTomas ? raiz.cambios.length : Estilo.t("TOMA ", "TAKE ") + (raiz.tomaActual ? raiz.tomaActual.numero : 1)
                                color: "#7FF3FF"
                                font.family: Estilo.letraTitulos
                                font.pixelSize: raiz.enTomas ? 19 : 25
                                font.weight: Font.Bold
                            }

                            Text {
                                readonly property int hechos: raiz.enTomas ? (raiz.tomaActual ? raiz.tomaActual.cambios : 0) : raiz.cambios.length
                                anchors.horizontalCenter: parent.horizontalCenter
                                text: (raiz.enTomas ? hechos + " " : "") + (hechos === 1 ? Estilo.t("cambio", "change") : Estilo.t("cambios", "changes")) + (raiz.enTomas ? Estilo.t(" en la copia", " in the copy") : Estilo.t(" en tus carpetas", " in your folders"))
                                color: Qt.rgba(0.5, 0.95, 1, 0.8)
                                font.family: Estilo.letra
                                font.pixelSize: 12
                            }
                        }

                        Rectangle {
                            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 5 }
                            height: parent.height * 0.36
                            radius: 4
                            gradient: Gradient {
                                GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.16) }
                                GradientStop { position: 1; color: Qt.rgba(1, 1, 1, 0.01) }
                            }
                        }
                    }

                    Text {
                        readonly property bool pedido: raiz.aviso === "" && raiz.mando && raiz.pide !== null
                        anchors { bottom: parent.bottom; bottomMargin: pedido ? -4 : 0; horizontalCenter: parent.horizontalCenter }
                        width: parent.width + 30
                        height: pedido ? 32 : 24
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: pedido ? Text.WordWrap : Text.NoWrap
                        maximumLineCount: 2
                        lineHeight: 0.95
                        textFormat: Text.PlainText
                        text: raiz.aviso !== "" ? raiz.aviso : pedido ? raiz.pide.pregunta : raiz.mando ? Estilo.t("Ctrl + Alt + Esc para devolverlo", "Ctrl + Alt + Esc to give it back") : raiz.actual && raiz.actual.carpetas.length > 0
                              ? raiz.actual.carpetas.map((c) => c.dentro).join(", ") : Estilo.t("Sin carpetas compartidas", "No shared folders")
                        color: raiz.aviso !== "" ? "#FFB4C8" : pedido ? "#FFF08A" : Qt.rgba(0.91, 0.90, 1, 0.7)
                        font.family: Estilo.letra
                        font.pixelSize: 12
                        elide: Text.ElideRight
                    }
                }

                Tecla {
                    visible: raiz.enTomas
                    luz: "#7CF0C0"
                    encendida: raiz.tomas.some((x) => x.faltan > 0)
                    disponible: raiz.tomas.length > 0
                    icono: "view-list-details"
                    texto: Estilo.t("Hoja de tomas", "Take sheet")
                    onClicked: { hojaDeTomas.empezar(); raiz.panel = "tomas"; }
                }

                Tecla {
                    visible: !raiz.enTomas || raiz.actual.carpetas.some((c) => c.modo === "rw")
                    luz: "#7CF0C0"
                    encendida: raiz.cambios.length > 0
                    disponible: raiz.cambios.length > 0
                    icono: "edit-undo-history"
                    texto: Estilo.t("Revisar", "Review")
                    onClicked: raiz.panel = "cambios"
                }

                Item { Layout.fillWidth: true }

                Tecla {
                    luz: raiz.tono(raiz.actual)
                    disponible: !!raiz.actual && !!raiz.actual.estado && raiz.actual.estado.pausa === ""
                    icono: "view-app-grid-symbolic"
                    texto: Estilo.t("Abrir una app", "Open an app")
                    onClicked: {
                        estante.empezar();
                        raiz.panel = "apps";
                        ordenes.leer([raiz.programa, "hacer", raiz.actual.nombre, '{"hacer":"apps"}'], (d) => { raiz.apps = d.apps || []; });
                    }
                }

                Tecla {
                    luz: raiz.tono(raiz.actual)
                    disponible: !!raiz.actual
                    icono: "network-connect"
                    texto: Estilo.t("Conectar un agente", "Connect an agent")
                    onClicked: raiz.panel = "conectar"
                }

                Tecla {
                    luz: "#7CF0C0"
                    encendida: !!raiz.actual && !!raiz.actual.estado
                    disponible: !!raiz.actual && !raiz.ocupada
                    icono: "system-shutdown-symbolic"
                    texto: raiz.actual && raiz.actual.estado ? Estilo.t("Cerrar", "Close") : Estilo.t("Abrir", "Open")
                    onClicked: {
                        raiz.ocupada = true;
                        raiz.mandar([raiz.actual.estado ? "cerrar" : "abrir", raiz.actual.nombre, "--json"], () => { raiz.ocupada = false; });
                    }
                }

                Tecla {
                    icono: "list-add-symbolic"
                    texto: Estilo.t("Nueva cabina", "New booth")
                    onClicked: {
                        const usados = raiz.cabinas.map((c) => c.color);
                        nueva.empezar(Object.keys(raiz.colores).find((c) => !usados.includes(c)) || "violeta");
                        raiz.panel = "nueva";
                    }
                }
            }
        }

        // ── Lo que se abre encima ──
        Rectangle {
            anchors.fill: parent
            visible: raiz.panel !== ""
            z: 5
            color: Qt.rgba(0.02, 0.015, 0.06, 0.66)
            // Un clic fuera de la tarjeta la cierra; dentro, no.
            MouseArea {
                id: alrededor
                anchors.fill: parent
                onClicked: (m) => {
                    const tarjeta = [nueva, estante, revision, hojaDeTomas, conectar].find((t) => t.visible);
                    if (!tarjeta || !tarjeta.contains(mapToItem(tarjeta, m.x, m.y))) {
                        raiz.panel = "";
                    }
                }
            }
        }

        Nueva {
            id: nueva
            anchors.centerIn: parent
            z: 6
            visible: raiz.panel === "nueva"
            colores: raiz.colores
            ocupada: raiz.ocupada
            onCancelar: raiz.panel = ""
            onCrear: (o) => {
                raiz.ocupada = true;
                aviso = "";
                const partes = ["nueva", o.nombre, "--color", o.color, "--json"];
                if (o.carpeta !== "") {
                    partes.push({ rw: "--compartir", tomas: "--en-tomas", ro: "--solo-leer" }[o.modo], o.carpeta);
                }
                if (!o.internet) {
                    partes.push("--sin-internet");
                }
                raiz.mandar(partes, (d) => {
                    raiz.ocupada = false;
                    if (d.nombre !== undefined) {
                        raiz.elegida = d.nombre;
                        raiz.panel = "";
                    } else {
                        aviso = d.mensaje || d.error || "";
                    }
                });
            }
        }

        Apps {
            id: estante
            anchors.centerIn: parent
            z: 6
            visible: raiz.panel === "apps"
            lista: raiz.apps
            onCerrar: raiz.panel = ""
            onAbrir: (id) => {
                raiz.mandar(["hacer", raiz.actual.nombre, JSON.stringify({ hacer: "abrir", programa: id, persona: true })], (d) => {
                    if (d.error !== undefined) {
                        aviso = d.mensaje || d.error;
                    }
                });
                raiz.panel = "";
            }
        }

        Cambios {
            id: revision
            anchors.centerIn: parent
            z: 6
            visible: raiz.panel === "cambios"
            lista: raiz.cambios
            mezclados: raiz.mezclados
            ocupada: raiz.ocupada
            onCerrar: raiz.panel = ""
            function hacer(que) {
                raiz.ocupada = true;
                raiz.mandar([que, raiz.actual.nombre, "--json"], () => { raiz.ocupada = false; raiz.panel = ""; raiz.mirarCambios(); });
            }
            onDeshacer: hacer("deshacer")
            onAceptar: hacer("aceptar")
        }

        HojaDeTomas {
            id: hojaDeTomas
            anchors.centerIn: parent
            z: 6
            // En una ventana chica se ve entera, solo que más lejos.
            scale: Math.min(1, (parent.width - 40) / width, (parent.height - 40) / height)
            visible: raiz.panel === "tomas"
            lista: raiz.tomas
            titulo: raiz.actual ? raiz.actual.titulo : ""
            abierta: !!raiz.actual && !!raiz.actual.estado
            ocupada: raiz.ocupada
            calma: sala.calma
            onCerrar: raiz.panel = ""
            onAbrir: (ruta) => ordenes.pedir(["xdg-open", ruta])

            function hacer(partes, luego) {
                raiz.ocupada = true;
                raiz.mandar(partes.concat("--json"), (d) => {
                    raiz.mirarCambios();
                    raiz.mirarTomas(() => {
                        raiz.ocupada = false;
                        if (d.error === undefined && luego) {
                            luego(d);
                        }
                    });
                });
            }
            onElegir: (n) => hacer(["elegir", raiz.actual.nombre, String(n)], (d) => { circulando = n; alRegresar = false; tuyos = d.choques || []; })
            onOtra: hacer(["toma", raiz.actual.nombre], () => { mirada = 0; tuyos = []; if (abierta) { raiz.panel = ""; } })
            onBorrar: (n) => hacer(["borrar-toma", raiz.actual.nombre, String(n)], () => { mirada = 0; })
            onRegresar: hacer(["deshacer", raiz.actual.nombre, "--tomas"], (d) => { alRegresar = true; tuyos = d.tuyos || []; })
        }

        Tarjeta {
            id: conectar
            anchors.centerIn: parent
            z: 6
            visible: raiz.panel === "conectar"
            relleno: 26
            width: 600
            height: pasos.implicitHeight + 64
            property string agente: "claude"
            readonly property string orden: raiz.actual ? agente + " mcp add cabina-" + raiz.actual.nombre + " -- andromeda cabina mcp " + raiz.actual.nombre : ""

            ColumnLayout {
                id: pasos
                anchors { left: parent.left; right: parent.right; top: parent.top }
                spacing: 14

                Text {
                    text: Estilo.t("Conectar un agente", "Connect an agent")
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 21
                    font.weight: Font.DemiBold
                }

                Text {
                    Layout.fillWidth: true
                    text: Estilo.t("La cabina habla MCP, así que sirve con cualquier agente que use servidores MCP. Escoge el tuyo y pega esto en una terminal:",
                                   "The booth speaks MCP, so it works with any agent that uses MCP servers. Choose yours and paste this in a terminal:")
                    color: Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 14
                    wrapMode: Text.WordWrap
                    lineHeight: 1.15
                }

                RowLayout {
                    spacing: 10
                    Boton { implicitHeight: 40; texto: "Claude Code"; destacado: conectar.agente === "claude"; onClicked: conectar.agente = "claude" }
                    Boton { implicitHeight: 40; texto: "Codex"; destacado: conectar.agente === "codex"; onClicked: conectar.agente = "codex" }
                }

                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: ordenTexto.contentHeight + 24
                    radius: 9
                    color: Qt.rgba(0, 0, 0, 0.4)
                    border.width: 1
                    border.color: Estilo.filo

                    TextEdit {
                        id: ordenTexto
                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 12 }
                        text: conectar.orden
                        readOnly: true
                        selectByMouse: true
                        wrapMode: TextEdit.Wrap
                        color: "#9FEFFB"
                        selectionColor: Estilo.violeta
                        font.family: "Hack"
                        font.pixelSize: 13
                    }
                }

                Text {
                    Layout.fillWidth: true
                    text: Estilo.t("En otros agentes, el servidor es «andromeda» con los argumentos «cabina mcp " + (raiz.actual ? raiz.actual.nombre : "") + "».",
                                   "In other agents, the server is “andromeda” with the arguments “cabina mcp " + (raiz.actual ? raiz.actual.nombre : "") + "”.")
                    color: Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    wrapMode: Text.WordWrap
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Item { Layout.fillWidth: true }
                    Boton { implicitHeight: 40; texto: Estilo.t("Cerrar", "Close"); onClicked: raiz.panel = "" }
                    Boton {
                        implicitHeight: 40
                        destacado: true
                        texto: Estilo.t("Copiar la orden", "Copy the command")
                        onClicked: { ordenTexto.selectAll(); ordenTexto.copy(); ordenTexto.deselect(); raiz.panel = ""; }
                    }
                }
            }
        }
    }
}
