/*
    Ecos: tu carpeta personal, en el tiempo. El disco tiene un surco por cada copia: gíralo
    hacia atrás, mira cómo estaban tus carpetas ese día y trae de vuelta lo que quieras. Las
    copias pueden estar en un disco externo, en este mismo equipo (cada hora) o en los dos. Se
    abre en su propia ventana (andromeda-ventana ecos). El trabajo lo hace
    /usr/bin/andromeda-ecos.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import QtMultimedia
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.andromeda.estilo
import "file:///usr/share/plasma/plasmoids/org.andromeda.despegue/contents/ui" as Despegue

PlasmoidItem {
    id: raiz

    readonly property string programa: "/usr/bin/andromeda-ecos"
    property var estado: ({})
    property bool cargado: false
    property var copias: []
    property int elegida: -1               // -1 es hoy
    property string ruta: ""
    property var carpeta: ({ entradas: [] })
    property bool buscando: false
    property var tocado: null              // el archivo elegido
    property string aviso: ""
    property string listo: ""
    property bool ocupado: false
    property string clave: ""
    property string hoja: ""
    property var otra: null                // unas copias de antes que se van a abrir con su clave
    property bool anadiendo: false         // eligiendo un disco, con las de cada hora ya encendidas
    property bool cambiando: false         // se está pidiendo la contraseña para las de cada hora
    property bool preguntando: false       // apagarlas las borra: antes se pregunta
    readonly property bool configurado: estado.configurado === true
    readonly property bool conectado: configurado && estado.conectado === true
    // Las de cada hora, en este mismo disco.
    readonly property var horas: estado.horas || ({ encendido: false, puede: "no", copias: 0, ultima: 0 })
    readonly property bool conHoras: horas.encendido === true
    readonly property bool hayDonde: conectado || conHoras
    readonly property var avance: estado.avance || null
    readonly property bool copiando: !!avance
    readonly property var copia: elegida >= 0 && elegida < copias.length ? copias[elegida] : null
    readonly property string casa: estado.casa || ""

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "andromeda-ecos"
    toolTipMainText: "Ecos"

    function tamano(n) {
        const u = ["B", "kB", "MB", "GB", "TB"];
        let i = 0;
        while (n >= 1000 && i < 4) { n /= 1000; i += 1; }
        return (i < 3 ? Math.round(n) : n.toFixed(1)) + " " + u[i];
    }

    function dia(s) {
        return new Date(s * 1000).toLocaleDateString(Qt.locale(), "d MMM yyyy").replace(/\./g, "");
    }

    function hora(s) {
        return Qt.formatDateTime(new Date(s * 1000), "H:mm");
    }

    function hace(s) {
        const d = Math.max(0, Date.now() / 1000 - s);
        const n = (v, es1, es, en1, en) => Estilo.t("hace " + v + " " + (v === 1 ? es1 : es), v + " " + (v === 1 ? en1 : en) + " ago");
        return d < 60 ? Estilo.t("hace un momento", "just now") : d < 3600 ? n(Math.floor(d / 60), "minuto", "minutos", "minute", "minutes")
             : d < 86400 ? n(Math.floor(d / 3600), "hora", "horas", "hour", "hours") : d < 86400 * 60 ? n(Math.floor(d / 86400), "día", "días", "day", "days")
             : n(Math.floor(d / 2592000), "mes", "meses", "month", "months");
    }

    function refrescar() {
        ordenes.leer([programa, "estado", "--json"], (d) => {
            if (d.configurado === undefined) {
                return;
            }
            const antes = copiando;
            const estaba = conectado + ":" + horas.copias + ":" + horas.ultima;
            estado = d;
            cargado = true;
            if (ruta === "") {
                ruta = d.casa;
                asomarse();
            }
            if (hayDonde && (estaba !== conectado + ":" + horas.copias + ":" + horas.ultima || (antes && !copiando))) {
                traerFechas();
            } else if (!hayDonde && copias.length > 0) {
                copias = [];
                if (elegida >= 0) {
                    elegirFecha(-1);
                }
            }
        });
    }

    function traerFechas() {
        ordenes.leer([programa, "fechas", "--json"], (d) => {
            if (d.copias !== undefined) {
                const cual = copia ? copia.id : "";
                copias = d.copias;
                elegida = cual === "" ? -1 : copias.findIndex((c) => c.id === cual);
            }
        });
    }

    // Son de todas las cuentas, así que piden la contraseña de un administrador.
    function ponerHoras(valor) {
        preguntando = false;
        cambiando = true;
        aviso = "";
        ordenes.leer([programa, "horas", valor ? "on" : "off", "--json"], (d) => {
            cambiando = false;
            if (d.error !== undefined && d.error !== "permiso") {
                aviso = d.mensaje || d.error;
            }
            refrescar();
        });
    }

    // De dónde es una copia, para decirlo junto a su hora.
    function lugar(c) {
        return c.donde === "aqui" ? Estilo.t("en este equipo", "on this computer") : Estilo.t("en «" + estado.nombre + "»", "on “" + estado.nombre + "”");
    }

    property int pedido: 0
    function asomarse() {
        pedido += 1;
        const este = pedido;
        buscando = true;
        tocado = null;
        musica.stop();
        const partes = [programa, "asomarse", ruta];
        if (copia) {
            partes.push(copia.id);
        }
        ordenes.leer(partes.concat(["--json"]), (d) => {
            if (este !== pedido) {
                return;                    // ya se pidió otra fecha
            }
            buscando = false;
            if (d.entradas !== undefined) {
                carpeta = d;
                aviso = "";
            } else {
                aviso = d.mensaje || d.error || "";
            }
        });
    }

    function elegirFecha(cual) {
        elegida = cual;
        listo = "";
        espera.restart();
    }

    // Mientras el disco va girando no se busca en cada fecha, solo donde se detiene.
    Timer {
        id: espera
        interval: 260
        onTriggered: raiz.asomarse()
    }

    function entrar(nueva) {
        ruta = nueva;
        listo = "";
        asomarse();
    }

    function recuperar(que) {
        ocupado = true;
        listo = "";
        aviso = "";
        ordenes.leer([programa, "recuperar", que, copia.id, "--json"], (d) => {
            ocupado = false;
            if (d.ruta !== undefined) {
                asomarse();
                listo = d.ruta;
            } else {
                aviso = d.mensaje || d.error || "";
            }
        });
    }

    function copiarAhora() {
        aviso = "";
        ordenes.leer([programa, "copiar", "--json"], (d) => {
            if (d.error !== undefined) {
                aviso = d.mensaje || d.error;
            }
            refrescar();
        });
        refrescar();
    }

    function preparar(disco) {
        ocupado = true;
        aviso = "";
        ordenes.leer([programa, "preparar", disco.punto !== "" ? disco.punto : "uuid:" + disco.uuid, "--json"], (d) => {
            ocupado = false;
            if (d.clave !== undefined) {
                anadiendo = false;
                clave = d.clave;
                hoja = d.hoja || "";
                refrescar();
                copiarAhora();             // la primera copia empieza mientras anotas la clave
            } else {
                aviso = d.mensaje || d.error || "";
            }
        });
    }

    // La clave entra por la tubería: no queda en ningún archivo.
    function abrirOtra(clave_, seguir, alFallar) {
        ocupado = true;
        const partes = [programa, "abrir", otra.ruta, "--json"].concat(seguir ? ["--seguir"] : []);
        ordenes.correr("printf '%s\\n' " + ordenes.comillas(clave_) + " | " + partes.map(ordenes.comillas).join(" "), (salida) => {
            ocupado = false;
            let d = {};
            try {
                d = JSON.parse(salida);
            } catch (e) {
                d = { mensaje: Estilo.t("Algo no respondió como esperaba.", "Something did not answer as expected.") };
            }
            if (d.listo === true) {
                otra = null;
                refrescar();
            } else {
                alFallar(d.mensaje || d.error || "");
            }
        });
    }

    function esAudio(nombre) {
        return /\.(flac|wav|mp3|ogg|opus|m4a|aiff?)$/i.test(nombre || "");
    }

    function esImagen(nombre) {
        return /\.(jpe?g|png|webp|gif|svg)$/i.test(nombre || "");
    }

    function url(r) {
        return "file://" + r.split("/").map(encodeURIComponent).join("/");
    }

    Component.onCompleted: refrescar()
    Component.onDestruction: ordenes.pedir([programa, "cerrar"])

    Ordenes { id: ordenes }

    Timer {
        interval: raiz.copiando ? 1200 : 4000
        repeat: true
        running: true
        onTriggered: raiz.refrescar()
    }

    // El de antes y el de ahora, en el mismo punto de la canción.
    MediaPlayer {
        id: musica
        property string cual: ""           // «antes» o «ahora»
        audioOutput: AudioOutput {}
        onPlaybackStateChanged: if (playbackState === MediaPlayer.StoppedState) cual = ""

        function poner(otro) {
            const donde = cual === "" ? 0 : position;
            if (cual === otro) {
                stop();
                return;
            }
            cual = "";
            source = raiz.url((otro === "antes" ? raiz.carpeta.dentro : raiz.carpeta.ruta) + "/" + raiz.tocado.nombre);
            play();
            cual = otro;
            if (donde > 0) {
                position = donde;
            }
        }
    }

    fullRepresentation: Escenario {
        id: ventana
        nombre: "ecos"
        onArgumento: (r) => raiz.entrar(r)

        Keys.onLeftPressed: disco.ir(raiz.elegida + 1)
        Keys.onRightPressed: disco.ir(raiz.elegida - 1)

        Despegue.Encabezado {
            x: 40
            y: 24
            width: 420
            titulo: "ECOS"
            detalle: Estilo.t("Tu carpeta personal, en el tiempo", "Your home folder, through time")
        }

        Disco {
            id: disco
            readonly property real lado: Math.min(ventana.height - 178 - (cadaHora.visible ? 50 : 0), ventana.width * 0.5)
            x: 26
            y: 98
            width: lado
            height: lado
            calma: ventana.calma
            cuantas: raiz.hayDonde ? raiz.copias.length : 0
            lugares: raiz.copias.map((c) => c.donde)
            elegida: raiz.elegida
            copiando: raiz.copiando
            disponible: raiz.hayDonde
            opacity: raiz.configurado && !raiz.hayDonde ? 0.55 : 1
            onElegir: (cual) => raiz.elegirFecha(cual)
        }

        // ── Debajo del disco: las de cada hora, en este equipo ──
        RowLayout {
            id: cadaHora
            x: 40
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 74
            width: disco.width - 10
            spacing: 14
            visible: raiz.cargado && (raiz.conHoras || raiz.horas.puede === "si")

            Interruptor {
                visible: !raiz.preguntando
                encendido: raiz.conHoras
                ocupado: raiz.cambiando
                descripcion: Estilo.t("Copias de cada hora en este equipo", "Hourly copies on this computer")
                onCambiado: (valor) => { if (valor) { raiz.ponerHoras(true); } else { raiz.preguntando = true; } }
            }

            Column {
                Layout.fillWidth: true
                spacing: 2

                Text {
                    width: parent.width
                    text: raiz.preguntando ? raiz.horas.copias === 1 ? Estilo.t("¿Borrar la copia?", "Delete the copy?") : Estilo.t("¿Borrar las " + raiz.horas.copias + " copias?", "Delete the " + raiz.horas.copias + " copies?")
                                           : Estilo.t("Cada hora, en este equipo", "Every hour, on this computer")
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 15
                    font.weight: Font.DemiBold
                    elide: Text.ElideRight
                }

                Text {
                    width: parent.width
                    text: raiz.preguntando ? raiz.configurado ? Estilo.t("Las del disco externo se quedan.", "Those on the external disk stay.") : Estilo.t("Al apagarlas se van.", "Turning them off removes them.")
                          : raiz.conHoras ? (raiz.horas.copias === 1 ? Estilo.t("1 copia", "1 copy") : raiz.horas.copias + Estilo.t(" copias", " copies")) + (raiz.horas.ultima ? " · " + raiz.hace(raiz.horas.ultima) : "")
                          : Estilo.t("Para deshacer un error sin conectar nada.", "To undo a mistake without plugging anything in.")
                    color: Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    elide: Text.ElideRight
                }
            }

            Boton {
                visible: raiz.preguntando
                implicitHeight: 38
                texto: Estilo.t("Dejarlas", "Keep them")
                onClicked: raiz.preguntando = false
            }

            Boton {
                visible: raiz.preguntando
                implicitHeight: 38
                destacado: true
                texto: Estilo.t("Borrarlas", "Delete them")
                onClicked: raiz.ponerHoras(false)
            }
        }

        // Con las de cada hora pero sin disco: lo que falta para que sea un respaldo.
        RowLayout {
            x: 40
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 22
            width: disco.width - 10
            spacing: 10
            visible: raiz.conHoras && !raiz.configurado

            Text {
                Layout.fillWidth: true
                text: Estilo.t("Si este disco falla, se van con él: para eso es uno externo.", "If this disk fails, they go with it: that is what an external one is for.")
                color: "#F5C56B"
                font.family: Estilo.letra
                font.pixelSize: 13
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }

            Boton {
                implicitHeight: 38
                destacado: !raiz.anadiendo
                texto: raiz.anadiendo ? Estilo.t("Ahora no", "Not now") : Estilo.t("Añadir un disco", "Add a disk")
                onClicked: raiz.anadiendo = !raiz.anadiendo
            }
        }

        // ── Y cómo va el disco de verdad ──
        RowLayout {
            x: 40
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 22
            width: disco.width - 10
            spacing: 10
            visible: raiz.configurado

            Column {
                Layout.fillWidth: true
                spacing: 2

                Text {
                    width: parent.width
                    text: raiz.copiando ? (raiz.avance.porcentaje !== undefined ? Estilo.t("Copiando… ", "Copying… ") + Math.round(raiz.avance.porcentaje) + " %" : raiz.avance.fase === "esperando"
                                           ? Estilo.t("Espero a que termines de grabar", "Waiting until you finish recording") : Estilo.t("Buscando lo que cambió…", "Looking for what changed…"))
                          : raiz.conectado ? raiz.estado.nombre + Estilo.t(", conectado", ", connected") : raiz.estado.nombre + Estilo.t(", desconectado", ", disconnected")
                    textFormat: Text.PlainText
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 15
                    font.weight: Font.DemiBold
                    elide: Text.ElideRight
                }

                Text {
                    width: parent.width
                    readonly property int suyas: raiz.copias.filter((c) => c.donde !== "aqui").length
                    text: raiz.conectado ? raiz.tamano(raiz.estado.libre || 0) + Estilo.t(" libres", " free") + (suyas > 0 ? " · " + suyas + (suyas === 1 ? Estilo.t(" copia", " copy") : Estilo.t(" copias", " copies")) : "")
                          : raiz.estado.estado && raiz.estado.estado.ultima ? Estilo.t("Última copia: ", "Last copy: ") + raiz.hace(raiz.estado.estado.ultima.cuando) : Estilo.t("Conéctalo y la copia se hace sola.", "Connect it and the copy makes itself.")
                    color: Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    elide: Text.ElideRight
                }
            }

            Boton {
                visible: raiz.conectado && raiz.estado.expulsable === true && !raiz.copiando
                implicitHeight: 38
                texto: Estilo.t("Expulsar", "Eject")
                onClicked: ordenes.pedir([raiz.programa, "expulsar"], () => { raiz.copias = []; raiz.elegida = -1; raiz.refrescar(); raiz.traerFechas(); raiz.asomarse(); })
            }

            Boton {
                visible: raiz.conectado && !raiz.copiando
                implicitHeight: 38
                destacado: raiz.elegida < 0
                texto: Estilo.t("Copiar ahora", "Copy now")
                onClicked: raiz.copiarAhora()
            }
        }

        // ── A la derecha: la carpeta en esa fecha ──
        Tarjeta {
            id: panel
            x: disco.x + disco.width + 92
            y: 34
            width: parent.width - x - 32
            height: parent.height - y - 26
            relleno: 20
            visible: (raiz.configurado || raiz.conHoras) && raiz.clave === "" && !raiz.anadiendo

            ColumnLayout {
                anchors.fill: parent
                spacing: 10

                Column {
                    Layout.fillWidth: true
                    spacing: 4

                    Text {
                        width: parent.width
                        text: raiz.copia ? raiz.dia(raiz.copia.cuando) : Estilo.t("Hoy", "Today")
                        color: raiz.copia ? "#7FF3FF" : Estilo.texto
                        font.family: Estilo.letraTitulos
                        font.pixelSize: 23
                        font.weight: Font.Bold
                        font.capitalization: Font.AllUppercase
                        elide: Text.ElideRight
                    }

                    Text {
                        width: parent.width
                        text: raiz.copia ? raiz.hora(raiz.copia.cuando) + " · " + raiz.hace(raiz.copia.cuando) + " · " + raiz.lugar(raiz.copia)
                              : !raiz.hayDonde ? Estilo.t("Conecta «" + raiz.estado.nombre + "» para volver en el tiempo.", "Connect “" + raiz.estado.nombre + "” to go back in time.")
                              : raiz.copias.length > 0 ? Estilo.t("Gira el disco hacia atrás para ver otra fecha.", "Spin the record back to see another date.") : Estilo.t("Todavía no hay copias.", "There are no copies yet.")
                        color: Estilo.textoSuave
                        font.family: Estilo.letra
                        font.pixelSize: 14
                        wrapMode: Text.WordWrap
                    }
                }

                // Por dónde vas.
                Flow {
                    Layout.fillWidth: true
                    spacing: 3

                    Repeater {
                        model: {
                            const casa = raiz.casa;
                            const dentro = raiz.ruta === casa ? [] : raiz.ruta.startsWith(casa + "/") ? raiz.ruta.substring(casa.length + 1).split("/") : raiz.ruta.substring(1).split("/");
                            const base = raiz.ruta === casa || raiz.ruta.startsWith(casa + "/") ? casa : "";
                            const pasos = [{ nombre: base === "" ? "/" : Estilo.t("Mi carpeta", "My folder"), ruta: base === "" ? "/" : base }];
                            let van = base;
                            for (const p of dentro) {
                                van += "/" + p;
                                pasos.push({ nombre: p, ruta: van });
                            }
                            return pasos.length > 4 ? [pasos[0], { nombre: "…", ruta: pasos[pasos.length - 3].ruta }].concat(pasos.slice(-2)) : pasos;
                        }

                        Text {
                            id: miga
                            required property var modelData
                            required property int index
                            text: (index > 0 ? "›  " : "") + modelData.nombre + "  "
                            textFormat: Text.PlainText
                            color: pasar.containsMouse ? Estilo.cian : modelData.ruta === raiz.ruta ? Estilo.texto : Estilo.textoSuave
                            font.family: Estilo.letra
                            font.pixelSize: 14
                            font.weight: modelData.ruta === raiz.ruta ? Font.DemiBold : Font.Normal
                            width: Math.min(implicitWidth, 190)
                            elide: Text.ElideMiddle
                            MouseArea {
                                id: pasar
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: raiz.entrar(miga.modelData.ruta)
                            }
                            Accessible.role: Accessible.Link
                            Accessible.name: modelData.nombre
                            Accessible.onPressAction: raiz.entrar(modelData.ruta)
                        }
                    }
                }

                ListView {
                    id: lista
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    spacing: 1
                    model: raiz.carpeta.entradas
                    boundsBehavior: Flickable.StopAtBounds
                    opacity: raiz.buscando ? 0.45 : 1
                    Behavior on opacity { NumberAnimation { duration: ventana.calma ? 0 : 140 } }

                    delegate: Renglon {
                        required property var modelData
                        width: lista.width - 6
                        dato: modelData
                        pasado: !!raiz.copia
                        elegido: !!raiz.tocado && raiz.tocado.nombre === modelData.nombre
                        onTocar: { musica.stop(); raiz.listo = ""; raiz.tocado = modelData; aLaVista.restart(); }
                        onAbrir: raiz.entrar(raiz.carpeta.ruta + (raiz.carpeta.ruta === "/" ? "" : "/") + modelData.nombre)
                    }

                    // Al salir el comparador la lista se encoge: que lo elegido no quede tapado.
                    Timer {
                        id: aLaVista
                        interval: 40
                        onTriggered: lista.positionViewAtIndex(raiz.carpeta.entradas.findIndex((e) => raiz.tocado && e.nombre === raiz.tocado.nombre), ListView.Contain)
                    }

                    Text {
                        anchors.centerIn: parent
                        visible: !raiz.buscando && lista.count === 0
                        width: parent.width - 40
                        horizontalAlignment: Text.AlignHCenter
                        text: raiz.copia && raiz.carpeta.estaba === false ? Estilo.t("Esta carpeta no existía en esa fecha.", "This folder did not exist on that date.") : Estilo.t("Aquí no hay nada.", "There is nothing here.")
                        color: Estilo.textoTenue
                        font.family: Estilo.letra
                        font.pixelSize: 15
                        wrapMode: Text.WordWrap
                    }

                    Rectangle {
                        anchors.right: parent.right
                        visible: lista.contentHeight > lista.height + 2
                        y: lista.height * lista.visibleArea.yPosition
                        width: 3
                        height: lista.height * lista.visibleArea.heightRatio
                        radius: 2
                        color: Qt.rgba(0.91, 0.90, 1, 0.35)
                    }
                }

                // Antes y ahora: para oír o ver las dos versiones.
                Rectangle {
                    id: comparar
                    readonly property bool audio: !!raiz.tocado && raiz.esAudio(raiz.tocado.nombre)
                    readonly property bool imagen: !!raiz.tocado && raiz.esImagen(raiz.tocado.nombre)
                    readonly property bool dos: !!raiz.tocado && raiz.tocado.estado === "cambio"
                    Layout.fillWidth: true
                    implicitHeight: imagen ? 124 : 62
                    visible: !!raiz.copia && !!raiz.tocado && raiz.tocado.estado !== "nuevo" && (audio || imagen)
                    radius: 11
                    color: Qt.rgba(0, 0, 0, 0.26)
                    border.width: 1
                    border.color: Estilo.filo

                    RowLayout {
                        anchors { fill: parent; margins: 11 }
                        spacing: 10
                        visible: comparar.audio

                        Boton {
                            implicitHeight: 40
                            implicitWidth: 118
                            destacado: musica.cual === "antes"
                            icono: musica.cual === "antes" ? "media-playback-stop-symbolic" : "media-playback-start-symbolic"
                            texto: Estilo.t("Antes", "Then")
                            descripcion: Estilo.t("Escuchar la versión de esa fecha", "Listen to the version of that date")
                            onClicked: musica.poner("antes")
                        }

                        Boton {
                            visible: comparar.dos
                            implicitHeight: 40
                            implicitWidth: 118
                            destacado: musica.cual === "ahora"
                            icono: musica.cual === "ahora" ? "media-playback-stop-symbolic" : "media-playback-start-symbolic"
                            texto: Estilo.t("Ahora", "Now")
                            descripcion: Estilo.t("Escuchar la versión de hoy", "Listen to today's version")
                            onClicked: musica.poner("ahora")
                        }

                        Item {
                            Layout.fillWidth: true
                            implicitHeight: 40
                            Rectangle {
                                anchors.verticalCenter: parent.verticalCenter
                                width: parent.width
                                height: 5
                                radius: 3
                                color: Qt.rgba(0.91, 0.90, 1, 0.14)
                                Rectangle {
                                    width: parent.width * (musica.duration > 0 ? musica.position / musica.duration : 0)
                                    height: parent.height
                                    radius: 3
                                    color: musica.cual === "ahora" ? Estilo.rosa : Estilo.cian
                                }
                            }
                        }
                    }

                    Row {
                        anchors { fill: parent; margins: 9 }
                        spacing: 12
                        visible: comparar.imagen

                        Repeater {
                            model: comparar.imagen ? (comparar.dos ? ["antes", "ahora"] : ["antes"]) : []
                            Item {
                                id: cuadro
                                required property string modelData
                                width: 170
                                height: 106
                                Rectangle { anchors.fill: parent; radius: 5; color: "#080616" }
                                Image {
                                    anchors.fill: parent
                                    anchors.margins: 2
                                    source: raiz.tocado ? raiz.url((cuadro.modelData === "antes" ? raiz.carpeta.dentro : raiz.carpeta.ruta) + "/" + raiz.tocado.nombre) : ""
                                    sourceSize.width: 400
                                    fillMode: Image.PreserveAspectFit
                                    asynchronous: true
                                }
                                Text { x: 8; y: 5; text: cuadro.modelData === "antes" ? Estilo.t("Antes", "Then") : Estilo.t("Ahora", "Now"); color: "#FFFFFF"; style: Text.Outline; styleColor: "#0B0820"; font.family: Estilo.letra; font.pixelSize: 12; font.weight: Font.Bold }
                            }
                        }
                    }
                }

                Text {
                    Layout.fillWidth: true
                    visible: text !== ""
                    text: raiz.aviso !== "" ? raiz.aviso : raiz.listo !== "" ? Estilo.t("Ya está en su carpeta: ", "It is back in its folder: ") + raiz.listo.split("/").pop() : ""
                    textFormat: Text.PlainText
                    color: raiz.aviso !== "" ? "#FFB4C8" : "#7CF0C0"
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    wrapMode: Text.Wrap
                    maximumLineCount: 3
                    elide: Text.ElideRight
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    visible: !!raiz.copia

                    Boton {
                        implicitHeight: 40
                        texto: Estilo.t("Volver a hoy", "Back to today")
                        onClicked: disco.ir(-1)
                    }

                    Item { Layout.fillWidth: true }

                    Boton {
                        readonly property bool archivo: !!raiz.tocado && raiz.tocado.estado !== "nuevo"
                        visible: raiz.carpeta.estaba === true && (archivo || raiz.ruta !== raiz.casa)
                        implicitHeight: 40
                        destacado: true
                        opacity: raiz.ocupado ? 0.6 : 1
                        texto: raiz.ocupado ? Estilo.t("Trayendo…", "Bringing…") : archivo ? Estilo.t("Traer de vuelta", "Bring it back") : Estilo.t("Traer esta carpeta", "Bring this folder")
                        onClicked: if (!raiz.ocupado) raiz.recuperar(archivo ? raiz.carpeta.ruta + "/" + raiz.tocado.nombre : raiz.ruta)
                    }
                }
            }
        }

        // ── La primera vez: elegir el disco ──
        Tarjeta {
            x: panel.x
            y: panel.y
            width: panel.width
            height: panel.height
            relleno: 24
            visible: raiz.cargado && !raiz.configurado && (!raiz.conHoras || raiz.anadiendo) && raiz.clave === "" && raiz.otra === null

            ColumnLayout {
                anchors.fill: parent
                spacing: 14

                Text {
                    Layout.fillWidth: true
                    text: Estilo.t("Elige un disco externo", "Pick an external disk")
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 22
                    font.weight: Font.DemiBold
                    wrapMode: Text.WordWrap
                }

                Text {
                    Layout.fillWidth: true
                    text: Estilo.t("Cada vez que lo conectes, Ecos guarda solo lo que cambió, cifrado y en una carpeta propia. No formatea el disco ni toca lo que ya tenga.",
                                   "Every time you connect it, Ecos saves only what changed, encrypted and in its own folder. It does not format the disk or touch what is already there.")
                    color: Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 14
                    wrapMode: Text.WordWrap
                    lineHeight: 1.2
                }

                ListView {
                    id: listaDiscos
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    spacing: 8
                    model: raiz.estado.discos || []

                    delegate: Rectangle {
                        id: unDisco
                        required property var modelData
                        readonly property bool sirve: modelData.escribible || modelData.punto === ""
                        width: listaDiscos.width
                        height: 62
                        radius: 11
                        color: Estilo.hueco
                        border.width: 1
                        border.color: Estilo.filo

                        Column {
                            anchors { left: parent.left; leftMargin: 16; right: usar.left; rightMargin: 10; verticalCenter: parent.verticalCenter }
                            spacing: 2
                            Text { width: parent.width; text: unDisco.modelData.nombre; textFormat: Text.PlainText; color: Estilo.texto; font.family: Estilo.letra; font.pixelSize: 16; font.weight: Font.Medium; elide: Text.ElideRight }
                            Text {
                                width: parent.width
                                text: !unDisco.sirve ? Estilo.t("Solo se puede leer", "Read only") : raiz.tamano(unDisco.modelData.tamano) + (unDisco.modelData.libre ? " · " + raiz.tamano(unDisco.modelData.libre) + Estilo.t(" libres", " free") : "")
                                color: Estilo.textoSuave
                                font.family: Estilo.letra
                                font.pixelSize: 12
                            }
                        }

                        Boton {
                            id: usar
                            anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                            visible: unDisco.sirve
                            implicitHeight: 38
                            destacado: true
                            opacity: raiz.ocupado ? 0.6 : 1
                            texto: raiz.ocupado ? Estilo.t("Preparando…", "Preparing…") : Estilo.t("Usar este", "Use this one")
                            onClicked: if (!raiz.ocupado) raiz.preparar(unDisco.modelData)
                        }
                    }

                    Text {
                        anchors.centerIn: parent
                        visible: listaDiscos.count === 0
                        width: parent.width - 30
                        horizontalAlignment: Text.AlignHCenter
                        text: Estilo.t("Conecta un disco externo: aparece aquí solo.", "Connect an external disk: it shows up here by itself.")
                        color: Estilo.textoTenue
                        font.family: Estilo.letra
                        font.pixelSize: 16
                        wrapMode: Text.WordWrap
                    }
                }

                // Copias que ya estaban: de otra computadora, o de esta antes de reinstalar.
                Repeater {
                    model: (raiz.estado.otras || []).slice(0, 3)

                    RowLayout {
                        id: deAntes
                        required property var modelData
                        Layout.fillWidth: true
                        spacing: 12

                        Text {
                            Layout.fillWidth: true
                            text: Estilo.t("En «" + deAntes.modelData.disco + "» ya hay copias de «" + deAntes.modelData.nombre + "».",
                                           "“" + deAntes.modelData.disco + "” already holds copies of “" + deAntes.modelData.nombre + "”.")
                            textFormat: Text.PlainText
                            color: "#F5C56B"
                            font.family: Estilo.letra
                            font.pixelSize: 13
                            wrapMode: Text.WordWrap
                        }

                        Boton {
                            implicitHeight: 36
                            texto: Estilo.t("Abrirlas", "Open them")
                            onClicked: { raiz.otra = deAntes.modelData; puerta.empezar(); }
                        }
                    }
                }

                Text {
                    Layout.fillWidth: true
                    visible: raiz.aviso !== ""
                    text: raiz.aviso
                    textFormat: Text.PlainText
                    color: "#FFB4C8"
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    wrapMode: Text.WordWrap
                }
            }
        }

        Abrir {
            id: puerta
            x: panel.x
            y: panel.y
            width: panel.width
            height: panel.height
            visible: raiz.otra !== null && !raiz.configurado
            copias: raiz.otra
            ocupada: raiz.ocupado
            onCerrar: raiz.otra = null
            onAbrir: (clave_, seguir) => { aviso = ""; raiz.abrirOtra(clave_, seguir, (porque) => { aviso = porque; }); }
        }

        // ── La clave, una sola vez ──
        Tarjeta {
            x: panel.x - 46
            y: panel.y
            width: panel.width + 46
            height: panel.height
            relleno: 26
            visible: raiz.clave !== ""

            ColumnLayout {
                anchors.fill: parent
                spacing: 18

                Text {
                    Layout.fillWidth: true
                    text: Estilo.t("Guarda esta clave lejos del disco", "Keep this key away from the disk")
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 22
                    font.weight: Font.DemiBold
                    wrapMode: Text.WordWrap
                }

                Boleto {
                    Layout.fillWidth: true
                    clave: raiz.clave
                }

                Text {
                    Layout.fillWidth: true
                    Layout.topMargin: 6
                    text: Estilo.t("Aquí no te hace falta: esta computadora abre tus ecos sola. Es para el día que no la tengas. Si pierdes la computadora y la clave, nadie puede abrirlos, ni nosotros.",
                                   "You do not need it here: this computer opens your echoes by itself. It is for the day you do not have it. If you lose both the computer and the key, nobody can open them, not even us.")
                    color: Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 15
                    wrapMode: Text.WordWrap
                    lineHeight: 1.22
                }

                Item { Layout.fillHeight: true }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Boton {
                        implicitHeight: 40
                        visible: raiz.hoja !== ""
                        texto: Estilo.t("Imprimir la hoja", "Print the page")
                        onClicked: ordenes.pedir(["xdg-open", raiz.hoja])
                    }
                    Item { Layout.fillWidth: true }
                    Boton {
                        implicitHeight: 40
                        destacado: true
                        texto: Estilo.t("Ya la guardé", "I have saved it")
                        onClicked: { raiz.clave = ""; raiz.hoja = ""; }
                    }
                }
            }
        }
    }
}
