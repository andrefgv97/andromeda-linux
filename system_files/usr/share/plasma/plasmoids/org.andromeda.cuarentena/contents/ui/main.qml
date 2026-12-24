/*
    Cuarentena: suelta un programa dudoso en la cápsula, mira qué hace en una máquina
    desechable y lee su expediente. Se abre en su propia ventana (andromeda-ventana
    cuarentena). Todo el trabajo lo hace /usr/bin/andromeda-cuarentena.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.andromeda.estilo
import "file:///usr/share/plasma/plasmoids/org.andromeda.despegue/contents/ui" as Despegue

PlasmoidItem {
    id: raiz

    readonly property string programa: "/usr/bin/andromeda-cuarentena"
    readonly property string demo: "/usr/share/andromeda/cuarentena/sintetizador-gratis.py"
    property string modo: "espera"          // espera, corriendo o reporte
    property string actual: ""              // el número de la prueba que corre
    property string archivo: ""
    property var vivo: ({})
    property var informe: null
    property var informes: []
    property var faltan: []
    property bool kvm: true
    property string aviso: ""
    property bool reciente: false
    property string pendiente: ""           // un programa de Windows que espera a que haya Wine
    property bool bajando: false            // Wine viene en camino
    readonly property string sesion: "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/andromeda/cuarentena/"

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "andromeda-cuarentena"
    toolTipMainText: Estilo.t("Cuarentena", "Quarantine")

    function nombreDe(ruta) {
        return ruta.substring(ruta.lastIndexOf("/") + 1);
    }

    function iconoDe(nombre) {
        const n = nombre.toLowerCase();
        return n.endsWith(".appimage") ? "application-vnd.appimage" : n.endsWith(".py") ? "text-x-python" : n.endsWith(".jar") ? "application-x-java-archive"
             : n.endsWith(".rpm") ? "application-x-rpm" : n.endsWith(".deb") ? "application-x-deb" : n.endsWith(".flatpak") ? "application-vnd.flatpak"
             : /\.(exe|msi)$/.test(n) ? "application-x-ms-dos-executable" : n.endsWith(".sh") || n.endsWith(".run") ? "application-x-shellscript" : n.endsWith(".desktop") ? "application-x-desktop"
             : /\.(zip|tgz|gz|xz|zst|tar|bz2)$/.test(n) ? "package-x-generic" : "application-x-executable";
    }

    function refrescar() {
        ordenes.leer([programa, "reportes", "--json"], (d) => {
            if (d.informes !== undefined) {
                informes = d.informes;
                faltan = d.faltan;
                kvm = d.kvm;
            }
        });
    }

    function probar(ruta) {
        if (modo === "corriendo" || ruta === "") {
            return;
        }
        aviso = "";
        pendiente = "";
        archivo = nombreDe(ruta);
        actual = Qt.formatDateTime(new Date(), "yyyyMMdd-HHmmss") + "-" + Math.floor(Math.random() * 65536).toString(16).padStart(4, "0");
        vivo = {};
        informe = null;
        modo = "corriendo";
        const segundos = ruta === demo ? "20" : "60";
        ordenes.leer([programa, ruta, "--json", "--segundos", segundos, "--id", actual], (d) => {
            refrescar();
            if (d.veredicto !== undefined) {
                informe = d;
                reciente = true;
                modo = "reporte";
            } else {
                pendiente = d.falta === "wine" ? ruta : "";
                aviso = pendiente !== "" ? Estilo.t("Es un programa de Windows. Para abrirlo hace falta Wine: es gratis y viene de Flathub (unos 330 MB).",
                                                    "It is a Windows program. Opening it takes Wine: it is free and comes from Flathub (about 330 MB).")
                                         : d.error || Estilo.t("No se pudo.", "It did not work.");
                archivo = pendiente !== "" ? archivo : "";
                modo = "espera";
            }
        });
    }

    function ponerWine() {
        bajando = true;
        aviso = Estilo.t("Bajando Wine de Flathub. Tarda unos minutos; al terminar abro tu programa.", "Getting Wine from Flathub. It takes a few minutes; I will open your program when it is done.");
        ordenes.leer([programa, "wine", "--json"], (d) => {
            const ruta = pendiente;
            bajando = false;
            if (d.wine) {
                probar(ruta);
            } else {
                aviso = d.error || Estilo.t("No se pudo instalar Wine.", "Wine could not be installed.");
            }
        });
    }

    function ordenar(orden) {
        ordenes.pedir([programa, "orden", actual, JSON.stringify(orden)]);
    }

    function abrirReporte(id) {
        ordenes.leer([programa, "ver", id, "--json"], (d) => {
            if (d.veredicto !== undefined) {
                informe = d;
                archivo = d.archivo;
                reciente = false;
                modo = "reporte";
            }
        });
    }

    function explicar() {
        const de = informe.id;
        explicando = true;
        aviso = "";
        ordenes.leer([programa, "explicar", de, "--json"], (d) => {
            explicando = false;
            if (d.texto !== undefined && informe && informe.id === de) {
                informe = Object.assign({}, informe, { explicacion: d });
            } else if (d.error) {
                aviso = d.error;
            }
        });
    }
    property bool explicando: false

    function volver() {
        modo = "espera";
        informe = null;
        archivo = "";
        aviso = "";
    }

    Component.onCompleted: refrescar()

    Ordenes { id: ordenes }

    Timer {
        interval: 700
        repeat: true
        running: raiz.modo === "corriendo"
        onTriggered: ordenes.correr("cat \"" + raiz.sesion + raiz.actual + "/estado.json\" 2>/dev/null", (salida) => {
            try {
                const d = JSON.parse(salida);
                if (d.id === raiz.actual) {
                    raiz.vivo = d;
                }
            } catch (e) {
                // Todavía no empieza, o ya terminó.
            }
        })
    }

    fullRepresentation: Escenario {
        id: ventana
        nombre: "cuarentena"
        // Un archivo para probar o «expediente:NÚMERO», para abrir un reporte.
        onArgumento: (que) => que.startsWith("expediente:") ? raiz.abrirReporte(que.substring(11)) : raiz.probar(que)

        readonly property string como: raiz.modo === "corriendo" ? "observando" : raiz.modo === "reporte" && raiz.informe ? raiz.informe.veredicto : "vacia"
        readonly property var dichos: ({
            "vacia": Estilo.t("Tráeme lo que no te dé confianza. Yo lo abro por ti.", "Bring me what you don't trust. I'll open it for you."),
            "observando": Estilo.t("Shhh… cree que está en una computadora de verdad.", "Shhh… it thinks this is a real computer."),
            "peligroso": Estilo.t("¡Qué bueno que no lo abriste tú!", "Good thing you didn't open it!"),
            "sospechoso": Estilo.t("Mmm. Algo no me huele bien.", "Hmm. Something smells fishy."),
            "nada-raro": Estilo.t("Se portó bien… mientras lo veía.", "It behaved… while I was watching."),
            "sin-probar": Estilo.t("No quiso abrir. No meto la aleta al fuego por él.", "It would not open. I can't vouch for it.")
        })

        DropArea {
            id: caida
            anchors.fill: parent
            enabled: raiz.modo !== "corriendo"
            onDropped: (d) => {
                if (d.hasUrls && d.urls.length > 0) {
                    raiz.probar(decodeURIComponent(String(d.urls[0]).replace(/^file:\/\//, "")));
                }
            }
        }

        Despegue.Encabezado {
            x: 40
            y: 24
            width: 560
            titulo: Estilo.t("CUARENTENA", "QUARANTINE")
            detalle: Estilo.t("Abre programas dudosos en una máquina que se desecha", "Opens doubtful programs in a machine that gets thrown away")
        }

        // ── A la izquierda: la cápsula, su base y Sudo de guardia ──
        Image {
            x: 26
            y: 476
            width: 316
            height: 30
            source: Qt.resolvedUrl("../images/franjas.png")
            fillMode: Image.Tile
            opacity: 0.92
            Rectangle { width: parent.width; height: 2; color: Qt.rgba(1, 1, 1, 0.35) }
            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 3; color: Qt.rgba(0, 0, 0, 0.5) }
        }

        Capsula {
            id: capsula
            x: 58
            y: 86
            width: 252
            height: width * 900 / 560
            calma: ventana.calma
            como: ventana.como
            encima: caida.containsDrag
            icono: raiz.archivo === "" ? "" : raiz.iconoDe(raiz.archivo)

            MouseArea {
                anchors.fill: parent
                enabled: raiz.modo === "espera"
                cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                onClicked: elegir.open()
            }
        }

        Despegue.Sudo {
            x: 196
            y: ventana.height - height + 4
            width: 158
            height: width * 320 / 260
            pose: "superusuario"
            quieto: ventana.calma
        }

        // Lo que dice Sudo va a su lado: arriba está la cápsula.
        Rectangle {
            id: globo
            x: 24
            y: ventana.height - height - 92
            width: 176
            height: dicho.implicitHeight + 24
            radius: 16
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, 0.75)
            gradient: Gradient {
                GradientStop { position: 0; color: "#F6F4FF" }
                GradientStop { position: 1; color: "#DCD5FF" }
            }

            Rectangle {
                z: -1
                x: parent.width - 9
                y: parent.height - 34
                width: 16
                height: 16
                rotation: 45
                color: "#DFD9FF"
                border.width: 1
                border.color: Qt.rgba(1, 1, 1, 0.75)
            }

            Text {
                id: dicho
                x: 14
                y: 12
                width: parent.width - 26
                text: raiz.modo === "espera" && raiz.pendiente !== "" ? (raiz.bajando ? Estilo.t("Ya viene en camino…", "It's on its way…") : Estilo.t("Ese habla Windows. Con Wine ya le entiendo.", "That one speaks Windows. With Wine I can understand it."))
                                                                        : ventana.dichos[ventana.como] || ""
                wrapMode: Text.WordWrap
                color: "#1A1545"
                font.family: Estilo.letra
                font.pixelSize: 14
                font.weight: Font.DemiBold
                lineHeight: 1.08
            }
        }

        // ── A la derecha, según el momento ──
        Item {
            id: derecha
            x: 374
            y: 92
            width: parent.width - x - 36
            height: parent.height - y - 80

            // En espera: los expedientes anteriores.
            Tarjeta {
                anchors.fill: parent
                visible: raiz.modo === "espera"
                relleno: 22

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 14

                    Text {
                        Layout.fillWidth: true
                        text: raiz.informes.length > 0 ? Estilo.t("Expedientes", "Case files") : Estilo.t("Así funciona", "How it works")
                        color: Estilo.texto
                        font.family: Estilo.letra
                        font.pixelSize: 20
                        font.weight: Font.DemiBold
                    }

                    Text {
                        Layout.fillWidth: true
                        visible: raiz.informes.length === 0
                        text: Estilo.t("El programa se abre en una computadora de mentira, con contraseñas, fotos y canciones inventadas y un internet que no va a ningún lado.\n\nSudo anota todo: qué archivos abre, a quién llama, qué se lleva. Al final la computadora desaparece, con el programa adentro, y te queda el expediente.\n\nAcepta programas de Linux, instaladores (.rpm, .deb, .flatpak) y programas de Windows (.exe, .msi).\n\nNunca te va a decir que algo es seguro: hay programas que se portan bien cuando los observan.",
                                       "The program opens in a pretend computer, with made-up passwords, pictures and songs and an internet that goes nowhere.\n\nSudo writes everything down: which files it opens, who it calls, what it takes. At the end the computer disappears, with the program inside, and you keep the case file.\n\nIt takes Linux programs, installers (.rpm, .deb, .flatpak) and Windows programs (.exe, .msi).\n\nIt will never tell you something is safe: some programs behave well while being watched.")
                        color: Estilo.textoSuave
                        font.family: Estilo.letra
                        font.pixelSize: 15
                        wrapMode: Text.WordWrap
                        lineHeight: 1.22
                    }

                    ListView {
                        id: lista
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        visible: raiz.informes.length > 0
                        clip: true
                        spacing: 8
                        model: raiz.informes
                        boundsBehavior: Flickable.StopAtBounds

                        delegate: Rectangle {
                            id: ficha
                            required property var modelData
                            width: lista.width
                            height: 58
                            radius: 10
                            activeFocusOnTab: true
                            color: toque.containsMouse ? Qt.rgba(0.91, 0.90, 1, 0.13) : Estilo.hueco
                            border.width: activeFocus ? 2 : 1
                            border.color: activeFocus ? Estilo.cian : Estilo.filo

                            Kirigami.Icon {
                                id: dibujo
                                anchors { left: parent.left; leftMargin: 14; verticalCenter: parent.verticalCenter }
                                width: 32
                                height: 32
                                source: raiz.iconoDe(ficha.modelData.archivo)
                                fallback: "application-x-executable"
                            }

                            Column {
                                anchors { left: dibujo.right; leftMargin: 12; right: etiqueta.left; rightMargin: 12; verticalCenter: parent.verticalCenter }
                                spacing: 2

                                Text {
                                    width: parent.width
                                    text: ficha.modelData.archivo
                                    textFormat: Text.PlainText
                                    color: Estilo.texto
                                    font.family: Estilo.letra
                                    font.pixelSize: 15
                                    font.weight: Font.Medium
                                    elide: Text.ElideMiddle
                                }

                                Text {
                                    width: parent.width
                                    text: ficha.modelData.fecha + (ficha.modelData.alertas > 0 ? " · " + ficha.modelData.alertas + (ficha.modelData.alertas === 1 ? Estilo.t(" alerta", " alert") : Estilo.t(" alertas", " alerts")) : "")
                                    color: Estilo.textoSuave
                                    font.family: Estilo.letra
                                    font.pixelSize: 12
                                    elide: Text.ElideRight
                                }
                            }

                            Rectangle {
                                id: etiqueta
                                readonly property color tono: ({ "peligroso": "#FF4D7A", "sospechoso": "#F5A524", "nada-raro": "#38BDF8", "sin-probar": "#A9A3C9" })[ficha.modelData.veredicto]
                                anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
                                width: palabra.implicitWidth + 22
                                height: 26
                                radius: 5
                                rotation: -2
                                color: Qt.rgba(tono.r, tono.g, tono.b, 0.13)
                                border.width: 2
                                border.color: Qt.rgba(tono.r, tono.g, tono.b, 0.75)

                                Text {
                                    id: palabra
                                    anchors.centerIn: parent
                                    text: ficha.modelData.frase
                                    color: Qt.lighter(etiqueta.tono, 1.18)
                                    font.family: Estilo.letra
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                }
                            }

                            MouseArea {
                                id: toque
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: raiz.abrirReporte(ficha.modelData.id)
                            }

                            Keys.onReturnPressed: raiz.abrirReporte(modelData.id)
                            Accessible.role: Accessible.Button
                            Accessible.name: modelData.archivo + ": " + modelData.frase
                            Accessible.onPressAction: raiz.abrirReporte(modelData.id)
                        }
                    }

                    Text {
                        Layout.fillWidth: true
                        visible: !raiz.kvm && raiz.faltan.length === 0
                        text: Estilo.t("Este equipo no presta su aceleración (KVM), así que cada prueba tarda un par de minutos.", "This computer does not offer acceleration (KVM), so each test takes a couple of minutes.")
                        color: "#F5C56B"
                        font.family: Estilo.letra
                        font.pixelSize: 13
                        wrapMode: Text.WordWrap
                    }
                }
            }

            // Corriendo: el monitor arriba y la hoja que se va escribiendo.
            Item {
                anchors.fill: parent
                visible: raiz.modo === "corriendo"
                readonly property bool conPantalla: !!raiz.vivo.pantalla
                id: corriendo

                Hoja {
                    id: borrador
                    width: parent.width
                    y: corriendo.conPantalla ? monitor.height + 34 : 14
                    height: parent.height - y
                    Behavior on y { NumberAnimation { duration: ventana.calma ? 0 : 420; easing.type: Easing.OutCubic } }

                    Column {
                        anchors.fill: parent
                        spacing: 5

                        Text {
                            width: parent.width
                            text: raiz.archivo
                            textFormat: Text.PlainText
                            color: borrador.tinta
                            font.family: borrador.maquina
                            font.pixelSize: 18
                            font.weight: Font.Bold
                            elide: Text.ElideMiddle
                        }

                        Text {
                            width: parent.width
                            text: ({ "armando": Estilo.t("Poniendo las trampas…", "Setting the traps…"),
                                     "windows": Estilo.t("Armando una computadora de Windows…", "Setting up a Windows computer…"),
                                     "instalando": Estilo.t("Instalándolo ahí adentro…", "Installing it in there…"),
                                     "observando": Estilo.t("Abierto. Lleva ", "Open. ") + Estilo.minutos(raiz.vivo.van || 0) + Estilo.t(" de ", " of ") + Estilo.minutos(raiz.vivo.segundos || 0),
                                     "terminando": Estilo.t("Contando los daños…", "Counting the damage…") })[raiz.vivo.paso] || Estilo.t("Encendiendo la máquina…", "Starting the machine…")
                            color: borrador.tintaSuave
                            font.family: borrador.maquina
                            font.pixelSize: 13
                            font.weight: Font.Bold
                        }

                        Item { width: 1; height: 2 }

                        Repeater {
                            model: {
                                const todos = raiz.vivo.ultimos || [];
                                return todos.slice(-Math.max(2, Math.floor((borrador.height - 132) / 22)));
                            }

                            Text {
                                required property var modelData
                                required property int index
                                width: borrador.area.width
                                text: modelData.texto
                                textFormat: Text.PlainText
                                color: borrador.tinta
                                font.family: borrador.maquina
                                font.pixelSize: 13
                                font.weight: Font.Bold
                                elide: Text.ElideRight
                            }
                        }
                    }
                }

                Monitor {
                    id: monitor
                    visible: corriendo.conPantalla
                    height: Math.min(parent.height * 0.55, parent.width * 0.625)
                    width: (height - 46) * 1.6 + 28
                    x: (parent.width - width) / 2
                    calma: ventana.calma
                    archivo: raiz.vivo.pantalla || ""
                    numero: raiz.vivo.fotos || 0
                    onClic: (x, y, boton) => raiz.ordenar({ que: "clic", x: Math.round(x), y: Math.round(y), boton: boton })
                    onTecla: (nombre) => raiz.ordenar({ que: "tecla", tecla: nombre })
                    onTexto: (letras) => raiz.ordenar({ que: "texto", texto: letras })
                }
            }

            // El expediente terminado.
            Expediente {
                id: expediente
                anchors.fill: parent
                anchors.topMargin: 14
                visible: raiz.modo === "reporte"
                informe: raiz.informe
                calma: ventana.calma
                explicando: raiz.explicando
                onFoto: (ruta) => { ampliada.archivo = ruta; }
                onInformeChanged: {
                    if (informe && raiz.reciente) {
                        raiz.reciente = false;
                        desde_arriba();
                        pasos = false;
                        sellar();
                    }
                }
            }
        }

        // ── Abajo: lo que se puede hacer ──
        RowLayout {
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 374; rightMargin: 36; bottomMargin: 24 }
            spacing: 10

            Text {
                Layout.fillWidth: true
                text: raiz.aviso !== "" ? raiz.aviso : raiz.faltan.length > 0 ? Estilo.t("A este sistema le falta: ", "This system is missing: ") + raiz.faltan.join(", ") : ""
                color: "#FFB4C8"
                font.family: Estilo.letra
                font.pixelSize: 13
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }

            Boton {
                visible: raiz.modo === "espera" && raiz.pendiente !== ""
                enabled: !raiz.bajando
                implicitHeight: 40
                texto: raiz.bajando ? Estilo.t("Bajando…", "Downloading…") : Estilo.t("Poner Wine", "Get Wine")
                onClicked: raiz.ponerWine()
            }

            Boton {
                visible: raiz.modo === "espera" && raiz.pendiente === ""
                implicitHeight: 40
                texto: Estilo.t("Ver cómo funciona", "See how it works")
                onClicked: raiz.probar(raiz.demo)
            }

            Boton {
                visible: raiz.modo === "espera"
                destacado: true
                implicitHeight: 40
                texto: Estilo.t("Elegir un programa", "Choose a program")
                onClicked: elegir.open()
            }

            Boton {
                visible: raiz.modo === "corriendo"
                implicitHeight: 40
                texto: Estilo.t("Ya vi suficiente", "I have seen enough")
                onClicked: raiz.ordenar({ que: "terminar" })
            }

            Boton {
                visible: raiz.modo === "corriendo"
                implicitHeight: 40
                texto: Estilo.t("Cancelar", "Cancel")
                onClicked: raiz.ordenar({ que: "cancelar" })
            }

            Boton {
                visible: raiz.modo === "reporte"
                implicitHeight: 40
                texto: Estilo.t("Borrar", "Delete")
                onClicked: ordenes.pedir([raiz.programa, "borrar", raiz.informe.id], () => { raiz.refrescar(); raiz.volver(); })
            }

            Boton {
                visible: raiz.modo === "reporte"
                implicitHeight: 40
                texto: expediente.pasos ? Estilo.t("El resumen", "The summary") : Estilo.t("Paso a paso", "Step by step")
                onClicked: { expediente.pasos = !expediente.pasos; expediente.desde_arriba(); }
            }

            Boton {
                visible: raiz.modo === "reporte" && !!raiz.informe && !raiz.informe.explicacion && !raiz.explicando
                implicitHeight: 40
                texto: Estilo.t("Que me lo explique la IA", "Have the AI explain it")
                onClicked: raiz.explicar()
            }

            Boton {
                visible: raiz.modo === "reporte"
                destacado: true
                implicitHeight: 40
                texto: Estilo.t("Probar otro", "Try another")
                onClicked: raiz.volver()
            }
        }

        // Una foto en grande.
        Rectangle {
            id: ampliada
            property string archivo: ""
            anchors.fill: parent
            visible: archivo !== ""
            color: Qt.rgba(0.02, 0.015, 0.06, 0.86)

            Image {
                anchors.centerIn: parent
                width: Math.min(parent.width - 80, 1024)
                height: width * 0.625
                source: ampliada.archivo === "" ? "" : "file://" + ampliada.archivo
                fillMode: Image.PreserveAspectFit
                mipmap: true
            }

            MouseArea {
                anchors.fill: parent
                onClicked: ampliada.archivo = ""
            }
        }

        FileDialog {
            id: elegir
            title: Estilo.t("¿Qué programa quieres probar?", "Which program do you want to try?")
            onAccepted: raiz.probar(decodeURIComponent(String(selectedFile).replace(/^file:\/\//, "")))
        }
    }
}
