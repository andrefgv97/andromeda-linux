/*
    Constelaciones: el atlas de tus canciones. Cada una guarda las ventanas con que la trabajas, sus
    cables de audio y una nota; al abrirla, su dibujo se enciende y todo vuelve a su lugar.
    Se abre en su propia ventana (andromeda-ventana constelaciones). El trabajo lo hace
    /usr/bin/andromeda-constelacion.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Dialogs
import QtCore
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    readonly property string programa: "/usr/bin/andromeda-constelacion"
    property var todas: []
    property bool cargada: false
    property var abierta: null                   // lo que publica el servicio de la que está abierta
    property string elegida: ""
    property string modo: ""                     // "", nueva, dejar o borrar
    property var ventanas: []                    // las que hay abiertas, para elegir cuáles entran
    property var dentro: ({})                    // cuáles entran: { número de ventana: sí o no }
    property string carpeta: ""
    property bool carpetaAMano: false
    property bool ocupada: false
    property string aviso: ""
    readonly property var actual: todas.find((c) => c.nombre === elegida) || todas.find((c) => abierta && c.nombre === abierta.nombre)
                                || todas.reduce((m, c) => !m || c.ultima > m.ultima ? c : m, null)
    readonly property bool esLaAbierta: !!abierta && !!actual && abierta.nombre === actual.nombre
    readonly property string momento: esLaAbierta ? abierta.momento : ""

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "andromeda-constelaciones"
    toolTipMainText: Estilo.t("Constelaciones", "Constellations")

    function base(ruta) {
        return String(ruta || "").replace(/\/$/, "").split("/").pop();
    }

    // Además de sus ventanas: los cables, la tonalidad y el modo. Una figura tiene cuatro estrellas o más.
    function completa(estrellas, c, como) {
        const salida = estrellas.slice();
        if (c.cables > 0) {
            salida.push({ nombre: c.cables + " " + (c.cables === 1 ? Estilo.t("cable", "cable") : Estilo.t("cables", "cables")), archivo: "", como: como });
        }
        if (c.tono) {
            salida.push({ nombre: c.tono, archivo: "", como: como });
        }
        if (c.estudio) {
            salida.push({ nombre: Estilo.t("Modo Estudio", "Studio Mode"), archivo: "", como: como });
        }
        while (salida.length < 4) {
            salida.push({ nombre: "", archivo: "", como: como });
        }
        return salida;
    }

    readonly property var estrellas: {
        if (modo === "nueva" || modo === "dejar") {
            return ventanas.map((v) => ({ id: v.id, nombre: v.nombre, archivo: base(v.archivo), como: dentro[v.id] ? "puesta" : "suelta" }));
        }
        if (!actual) {
            return [];
        }
        if (esLaAbierta) {
            const lista = abierta.momento === "lista", mas = Object.assign({}, actual, { cables: abierta.cables.total });
            return completa(abierta.estrellas.map((e) => ({ nombre: e.nombre, archivo: base(e.archivo), como: e.como })), mas, lista ? "puesta" : abierta.momento === "cerrando" ? "cerrada" : "esperando");
        }
        return completa(actual.estrellas.map((e) => ({ nombre: e.nombre, archivo: e.archivo, como: "dormida" })), actual, "dormida");
    }

    function refrescar(luego) {
        ordenes.leer([programa, "--json"], (d) => {
            if (d.constelaciones === undefined) {
                aviso = d.mensaje || d.error;
                return;
            }
            const nuevas = d.constelaciones.map((c) => Object.assign({}, c, { cuantas: completa(c.estrellas, c, "").length }));
            // Solo si algo cambió: si no, el atlas se volvería a dibujar en cada repaso.
            if (JSON.stringify(nuevas) !== JSON.stringify(todas)) {
                todas = nuevas;
            }
            if (JSON.stringify(d.abierta) !== JSON.stringify(abierta)) {
                abierta = d.abierta;
            }
            cargada = true;
            if (luego) {
                luego();
            }
        });
    }

    function mandar(partes, luego) {
        ocupada = true;
        aviso = "";
        ordenes.leer([programa].concat(partes, "--json"), (d) => {
            ocupada = false;
            if (d.error !== undefined) {
                aviso = d.mensaje || d.error;
            } else if (luego) {
                luego(d);
            }
            refrescar();
        });
    }

    function mirarVentanas() {
        const para = modo;
        ordenes.leer([programa, "ventanas"].concat(para === "dejar" ? [actual.nombre] : []), (d) => {
            if (para !== modo) {
                return;
            }
            if (d.estrellas === undefined) {
                aviso = d.mensaje || d.error;
                return;
            }
            const elegidas = Object.assign({}, dentro);
            for (const v of d.estrellas) {
                if (elegidas[v.id] === undefined) {
                    elegidas[v.id] = v.suya;
                }
            }
            if (JSON.stringify(elegidas) !== JSON.stringify(dentro)) {
                dentro = elegidas;
            }
            if (JSON.stringify(d.estrellas) !== JSON.stringify(ventanas)) {
                ventanas = d.estrellas;
            }
            if (!carpetaAMano) {
                carpeta = d.carpeta;
            }
        });
    }

    function entrar(cual) {
        modo = cual;
        aviso = "";
        ventanas = [];
        dentro = {};
        carpeta = "";
        carpetaAMano = false;
        if (cual === "nueva" || cual === "dejar") {
            mirarVentanas();
        }
    }

    readonly property var cuales: ventanas.filter((v) => dentro[v.id]).map((v) => v.id)

    Component.onCompleted: refrescar()

    Ordenes { id: ordenes }

    Timer { interval: raiz.abierta && raiz.abierta.momento !== "lista" ? 350 : 3000; repeat: true; running: true; onTriggered: raiz.refrescar() }
    Timer { interval: 2500; repeat: true; running: raiz.modo === "nueva" || raiz.modo === "dejar"; onTriggered: raiz.mirarVentanas() }

    fullRepresentation: Escenario {
        id: sala
        nombre: "constelaciones"
        conCielo: false
        anchoIdeal: 1180
        altoIdeal: 760
        onArgumento: (cual) => { raiz.elegida = cual; raiz.refrescar(); }

        readonly property real aro: Math.min(height * 0.605, width * 0.42, 580)

        Shortcut { sequence: "Escape"; enabled: raiz.modo !== ""; onActivated: raiz.entrar("") }

        Lamina {
            anchors.fill: parent
            ancho: parent.width - sala.aro - 46
            lista: raiz.todas
            elegida: raiz.modo === "nueva" || !raiz.actual ? "" : raiz.actual.nombre
            abierta: raiz.abierta ? raiz.abierta.nombre : ""
            puedeDibujar: raiz.cargada && raiz.modo !== "nueva" && !raiz.abierta && raiz.todas.length > 0
            onElegir: (nombre) => { if (raiz.modo !== "") { raiz.entrar(""); } raiz.elegida = nombre; raiz.aviso = ""; }
            onDibujar: raiz.entrar("nueva")
        }

        Ocular {
            id: ocular
            width: sala.aro
            height: width
            x: parent.width - width - 34
            y: 24
            calma: sala.calma
            cancion: raiz.modo === "nueva" ? "nueva" : raiz.actual ? raiz.actual.nombre : ""
            eligiendo: raiz.modo === "nueva" || raiz.modo === "dejar"
            estrellas: raiz.estrellas
            titulo: raiz.modo === "nueva" ? (nota.texto.trim() || Estilo.t("Una nueva", "A new one")) : raiz.actual ? raiz.actual.titulo : ""
            pie: {
                if (eligiendo) {
                    const n = raiz.cuales.length;
                    if (raiz.ventanas.length === 0) {
                        return Estilo.t("abre las cosas de tu canción y aquí aparecen", "open what your song needs and it shows up here");
                    }
                    return n + " " + (n === 1 ? Estilo.t("ventana", "window") : Estilo.t("ventanas", "windows")) + Estilo.t(" · toca una para unirla o soltarla", " · touch one to join it or let it go");
                }
                const c = raiz.actual;
                if (!c) {
                    return "";
                }
                if (raiz.momento === "abriendo") {
                    return raiz.abierta.estrellas.filter((e) => e.como === "puesta").length + Estilo.t(" de ", " of ") + raiz.abierta.estrellas.length;
                }
                if (raiz.momento === "lista" && raiz.abierta.cables.sueltos.length > 0) {
                    const n = raiz.abierta.cables.sueltos.length;
                    return n + " " + (n === 1 ? Estilo.t("cable sin su aparato", "cable without its device") : Estilo.t("cables sin su aparato", "cables without their device"));
                }
                return [c.noches + " " + (c.noches === 1 ? Estilo.t("noche", "night") : Estilo.t("noches", "nights")), c.tiempo, raiz.esLaAbierta ? Estilo.t("abierta", "open") : c.hace].filter((x) => x).join(" · ");
            }
            onAlternar: (i) => {
                const v = raiz.ventanas[i], otras = Object.assign({}, raiz.dentro);
                otras[v.id] = !otras[v.id];
                raiz.dentro = otras;
            }
        }

        Nota {
            id: nota
            property string deQuien: (raiz.modo || "ver") + (raiz.modo === "nueva" ? "" : ":" + (raiz.actual ? raiz.actual.nombre : ""))
            property bool poniendo: false
            property bool sucia: false           // escribiste algo que todavía no se guarda
            width: Math.min(sala.aro * 0.90, 446)
            height: Math.min(220, abajo.y - y - 9)
            x: ocular.x + (ocular.width - width) / 2
            y: ocular.y + ocular.height * 0.972
            visible: raiz.cargada
            unRenglon: raiz.modo === "nueva"
            tope: unRenglon ? 60 : 600
            editable: !!raiz.actual && raiz.modo !== "borrar" && raiz.momento !== "abriendo" && raiz.momento !== "cerrando" || raiz.modo === "nueva"
            encabezado: raiz.modo === "nueva" ? Estilo.t("¿Cómo se llama la canción?", "What is the song called?")
                      : raiz.modo === "dejar" ? Estilo.t("¿En qué te quedaste?", "Where did you leave off?")
                      : !raiz.actual ? Estilo.t("Tu atlas está en blanco", "Your atlas is blank")
                      : raiz.actual.nota ? Estilo.t("Te quedaste en", "You left off at") : Estilo.t("Para la próxima", "For next time")
            fecha: raiz.modo === "" && raiz.actual && raiz.actual.nota ? raiz.actual.nota_hace : ""
            sugerencia: raiz.modo === "nueva" ? Estilo.t("Órbita, Sin título 4…", "Orbit, Untitled 4…")
                      : raiz.actual ? Estilo.t("Falta regrabar el coro, el bajo entra tarde…", "Chorus needs another take, the bass comes in late…")
                                    : Estilo.t("Abre tu canción como te gusta trabajarla: el proyecto, la letra, tus efectos. Luego la dibujas aquí y mañana vuelve igualita.", "Open your song the way you like to work on it: the project, the lyrics, your effects. Then draw it here, and tomorrow it comes back just the same.")

            function poner() {
                poniendo = true;
                texto = raiz.modo === "" && raiz.actual ? raiz.actual.nota : "";
                poniendo = sucia = false;
            }
            onDeQuienChanged: {
                if (sucia) {
                    guardarNota.guardar();       // cambiaste de canción antes de que se guardara sola
                }
                poner();
                raiz.modo === "nueva" || raiz.modo === "dejar" ? escribir() : soltar();
            }
            onCambiada: if (!poniendo && raiz.modo === "" && raiz.actual) { sucia = true; guardarNota.nombre = raiz.actual.nombre; guardarNota.dice = texto; guardarNota.restart(); }
            onAceptada: principal.clicked()

            // Llegó otra nota (la escribiste en la terminal, o acabas de dejar la canción): se pone, si no estás a medias aquí.
            Connections { target: raiz; function onActualChanged() { if (raiz.modo === "" && !nota.sucia && raiz.actual && nota.texto !== raiz.actual.nota) { nota.poner(); } } }

            Timer {
                id: guardarNota
                property string nombre: ""
                property string dice: ""
                interval: 900
                onTriggered: guardar()
                function guardar() {
                    stop();
                    ordenes.pedir([raiz.programa, "nota", nombre, dice, "--json"], () => raiz.refrescar(() => { if (!running) { nota.sucia = false; } }));
                }
            }
        }

        // Lo que se puede hacer ahora.
        Row {
            id: abajo
            anchors { horizontalCenter: ocular.horizontalCenter; bottom: parent.bottom; bottomMargin: 60 }
            spacing: 26

            Renglon {
                anchors.verticalCenter: parent.verticalCenter
                visible: text !== ""
                text: raiz.modo === "nueva" || raiz.modo === "borrar" ? Estilo.t("Mejor no", "Never mind") : raiz.modo === "dejar" ? Estilo.t("Todavía no", "Not yet")
                    : raiz.momento === "lista" ? Estilo.t("Guardar como está", "Save as it is") : raiz.actual && raiz.momento === "" ? Estilo.t("Borrar del atlas", "Erase from the atlas") : ""
                onClicked: raiz.modo !== "" ? raiz.entrar("") : raiz.momento === "lista" ? raiz.mandar(["guardar"], () => { raiz.aviso = Estilo.t("Guardada como está.", "Saved as it is."); }) : raiz.entrar("borrar")
            }

            Placa {
                id: principal
                visible: raiz.cargada
                enabled: !raiz.ocupada && (raiz.modo === "nueva" ? raiz.cuales.length > 0 && nota.texto.trim() !== "" : raiz.modo !== "" || raiz.momento !== "abriendo" && (raiz.esLaAbierta || !raiz.abierta))
                texto: raiz.modo === "nueva" ? Estilo.t("Dibujarla", "Draw it") : raiz.modo === "dejar" ? Estilo.t("Hasta mañana", "Until tomorrow") : raiz.modo === "borrar" ? Estilo.t("Borrarla", "Erase it")
                     : !raiz.actual ? Estilo.t("Dibujar la primera", "Draw the first one") : raiz.momento === "abriendo" ? Estilo.t("Encendiendo…", "Lighting up…")
                     : raiz.momento === "lista" ? Estilo.t("Dejar para mañana", "Leave for tomorrow") : raiz.momento === "cerrando" ? Estilo.t("Seguir con ella", "Carry on with it") : Estilo.t("Abrir", "Open")
                onClicked: {
                    if (!enabled) {
                        return;
                    }
                    const este = raiz.actual ? raiz.actual.nombre : "";
                    if (raiz.modo === "nueva") {
                        raiz.mandar(["nueva", nota.texto.trim(), raiz.carpeta, "--ventanas=" + JSON.stringify(raiz.cuales)], (d) => { raiz.entrar(""); raiz.elegida = d.nombre; });
                    } else if (raiz.modo === "dejar") {
                        raiz.mandar(["dejar", nota.texto.trim(), "--ventanas=" + JSON.stringify(raiz.cuales)], () => raiz.entrar(""));
                    } else if (raiz.modo === "borrar") {
                        raiz.mandar(["quitar", este], () => { raiz.entrar(""); raiz.elegida = ""; });
                    } else if (!raiz.actual) {
                        raiz.entrar("nueva");
                    } else if (raiz.momento === "lista") {
                        raiz.entrar("dejar");
                    } else {
                        raiz.mandar(["abrir", este]);
                    }
                }
            }
        }

        // Una línea debajo: dónde vive la canción, qué falta o qué salió mal.
        Renglon {
            anchors { horizontalCenter: ocular.horizontalCenter; top: abajo.bottom; topMargin: 5 }
            width: Math.min(implicitWidth, sala.aro)
            elide: Text.ElideMiddle
            horizontalAlignment: Text.AlignHCenter
            font.pixelSize: 16
            readonly property bool esCarpeta: raiz.aviso === "" && raiz.modo === "nueva"
            readonly property bool hayOtra: raiz.aviso === "" && raiz.modo === "" && !!raiz.abierta && !raiz.esLaAbierta
            enabled: esCarpeta || hayOtra
            opacity: 1
            text: raiz.aviso !== "" ? raiz.aviso
                : esCarpeta ? (raiz.carpeta ? Estilo.t("vive en ", "lives in ") + raiz.carpeta.replace(/^(\/var)?\/home\/[^/]+(?=\/)/, "~") : Estilo.t("elegir su carpeta", "choose its folder"))
                : raiz.modo === "borrar" ? Estilo.t("Tus archivos no se tocan.", "Your files are not touched.")
                : hayOtra ? Estilo.t("Primero deja «" + raiz.abierta.titulo + "» para mañana.", "First leave “" + raiz.abierta.titulo + "” for tomorrow.")
                : raiz.momento === "cerrando" && raiz.abierta.quedan.length > 0 ? Estilo.t("Sigue abierta: ", "Still open: ") + raiz.abierta.quedan.join(", ") + Estilo.t(". Quizá te pregunta algo.", ". It may be asking you something.") : ""
            onClicked: esCarpeta ? carpetas.open() : raiz.elegida = raiz.abierta.nombre
        }

        FolderDialog {
            id: carpetas
            title: Estilo.t("¿Dónde vive la canción?", "Where does the song live?")
            currentFolder: raiz.carpeta ? "file://" + raiz.carpeta : StandardPaths.writableLocation(StandardPaths.MusicLocation)
            onAccepted: { raiz.carpeta = decodeURIComponent(String(selectedFolder).replace(/^file:\/\//, "")); raiz.carpetaAMano = true; }
        }
    }
}
