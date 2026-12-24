/*
    Estudio, la cara 2 del Cubo: una consola con cinco canales que suena de verdad.

    Al entrar se enciende el Modo Estudio y se callan los avisos (andromeda-cubo.service). El ritmo lo
    guarda y lo toca org.andromedalinux.Consola, así que sigue sonando aunque esta ventana se cierre
    para pasar a otra cara. «Guardar idea» deja ocho compases en Música/Ideas, en WAV y en MIDI.

    Espacio toca y para; Entrar usa lo que tiene el foco; del 1 al 5 se callan los canales; T, varias
    veces al ritmo, marca el tempo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Window
import org.andromeda.estilo
import org.kde.kirigami as Kirigami
import "../comun"

Window {
    id: raiz

    readonly property real u: Math.max(0.6, Math.min(width / 1600, height / 900))
    readonly property bool quieto: Kirigami.Units.longDuration < 1      // sin animaciones, como se eligió en Preferencias
    readonly property var a: servicio.ajustes
    readonly property string panel: a.panel || "aluminio"
    readonly property color tinta: ({ aluminio: "#232229", negro: "#e9e3d6", crema: "#3b2a18" })[panel]
    readonly property color relieve: ({ aluminio: Qt.rgba(1, 1, 1, 0.62), negro: "transparent", crema: Qt.rgba(1, 1, 1, 0.55) })[panel]

    readonly property var fabrica: ({
        bpm: 88, eco: 34, monitor: 82, vol: [62, 54, 74, 90, 82], mudo: [0, 0, 0, 0, 0], acordes: [0, 1, 2, 3],
        platillos: [1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1, 1], caja: [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1],
        bombo: [1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0], bajo: [1, 0, 0, 1, 0, 0, 2, 0, 0, 0, 1, 0, 3, 0, 0, 0], bateria: "nebulosa"
    })
    readonly property var r: ritmo.r || fabrica
    readonly property var pistas: [
        { clave: "acordes", nombre: Estilo.t("Acordes", "Chords"), luz: "#7fe0a8" },
        { clave: "platillos", nombre: Estilo.t("Platillos", "Hi-hat"), luz: "#62d6ea" },
        { clave: "caja", nombre: Estilo.t("Caja", "Snare"), luz: "#ffc552" },
        { clave: "bombo", nombre: Estilo.t("Bombo", "Kick"), luz: "#ff6a48" },
        { clave: "bajo", nombre: Estilo.t("Bajo", "Bass"), luz: "#ab8dff" }
    ]
    readonly property var acordes: [["Lam", "Am"], ["Fa", "F"], ["Do", "C"], ["Sol", "G"], ["Rem", "Dm"], ["Mim", "Em"], ["—", "—"]]
    readonly property var grados: ["", "1", "5", "8"]

    readonly property string consejo: {
        const f = rejilla.sobreFila;
        if (f === 0) {
            return Estilo.t("Clic: otro acorde. Clic derecho: el anterior.", "Click: next chord. Right click: the previous one.");
        }
        if (f === 4) {
            return Estilo.t("Clic: raíz, quinta y octava del acorde. Arrastra para pintar.", "Click: root, fifth and octave of the chord. Drag to paint.");
        }
        if (f > 0) {
            return Estilo.t("Clic para poner o quitar. Arrastra para pintar.", "Click to add or remove. Drag to paint.");
        }
        if (tempo.encima) {
            return Estilo.t("Arrastra, o tócala al ritmo de tu canción (tecla T).", "Drag it, or tap it to the beat of your song (T key).");
        }
        if (eco.encima) {
            return Estilo.t("Cuánto se repiten los acordes, los platillos y la caja.", "How much the chords, hi-hat and snare repeat.");
        }
        if (monitor.encima) {
            return Estilo.t("Qué tan fuerte lo oyes. No cambia lo que guardas.", "How loud you hear it. It does not change what you save.");
        }
        if (play.encima) {
            return Estilo.t("Tocar y parar (barra espaciadora).", "Play and stop (space bar).");
        }
        if (guarda.encima) {
            return Estilo.t("Ocho compases en WAV, y las notas en MIDI, en Música/Ideas.", "Eight bars as WAV, and the notes as MIDI, in Music/Ideas.");
        }
        return "";
    }

    property string aviso: ""
    property string carpeta: ""                  // si el aviso es de algo guardado, dónde quedó
    property bool saliendo: false
    property bool lista: false

    visible: true
    visibility: Window.FullScreen
    width: 1600
    height: 900
    minimumWidth: 720
    minimumHeight: 480
    color: "#1a1311"
    title: Estilo.t("Estudio", "Studio")

    Servicio { id: servicio; cara: "consola"; onFuera: raiz.salir(true) }
    Ritmo { id: ritmo; mira: true; onSinMotorChanged: if (sinMotor) { raiz.decir(Estilo.t("No pude encender el sonido de la consola.", "I could not turn on the console’s sound.")); } }

    Component.onCompleted: {
        servicio.entrar();
        ritmo.leer();
        rejilla.forceActiveFocus();
    }

    // ── Lo que se hace ───────────────────────────────────────────────────────
    function decir(texto, donde) {
        aviso = texto;
        carpeta = donde || "";
        calla.restart();
    }

    function poner(pista, paso, valor) {
        const clave = pistas[pista].clave;
        if (r[clave][paso] === valor) {
            return;
        }
        const van = r[clave].slice();
        van[paso] = valor;
        ritmo.cambiar({ [clave]: van });
        if (ritmo.suena) {
            return;
        }
        // En pausa, se oye lo que acabas de poner.
        if (pista === 0) {
            if (valor < 6) {
                ritmo.probar(0, valor);
            }
        } else if (valor > 0) {
            const raices = [33, 29, 36, 31, 38, 28, 33];
            ritmo.probar(pista, pista === 4 ? raices[r.acordes[0]] + [0, 0, 7, 12][valor] : 0);
        }
    }

    function siguiente(pista, paso, cuanto) {
        const vueltas = pista === 0 ? 7 : pista === 4 ? 4 : 2;
        poner(pista, paso, (r[pistas[pista].clave][paso] + cuanto + vueltas) % vueltas);
    }

    function callar(pista) {
        const van = r.mudo.slice();
        van[pista] = van[pista] ? 0 : 1;
        ritmo.cambiar({ mudo: van });
    }

    // Tocar la perilla al ritmo: con tres golpes ya hay tempo.
    property var golpes: []
    function golpear() {
        const ahora = Date.now();
        golpes = golpes.filter((g) => ahora - g < 6000);
        if (golpes.length && ahora - golpes[golpes.length - 1] > 1600) {
            golpes = [];
        }
        golpes.push(ahora);
        golpes = golpes.slice(-6);
        if (golpes.length >= 3) {
            const entre = (golpes[golpes.length - 1] - golpes[0]) / (golpes.length - 1);
            ritmo.cambiar({ bpm: Math.max(40, Math.min(220, Math.round(60000 / entre))) });
        }
    }

    function guardarIdea() {
        ritmo.guardar((d) => {
            if (d.error) {
                decir(Estilo.t("No pude guardar la idea: ", "I could not save the idea: ") + d.error);
            } else {
                decir(Estilo.t("Guardada en Ideas: «%1», en WAV y en MIDI. Toca aquí para verla.", "Saved in Ideas: “%1”, as WAV and MIDI. Click here to see it.").arg(d.nombre), d.carpeta);
            }
        });
    }

    // «yaFuera»: ya estás en otra cara. Si esta ventana le dijera al Cubo que sales, te sacaría de esa.
    function salir(yaFuera) {
        if (saliendo) {
            return;
        }
        saliendo = true;
        if (yaFuera === true) {
            irse();
        } else {
            servicio.salir(irse);
            prisa.start();
        }
    }

    function alCubo() {
        if (!saliendo) {
            servicio.girar(raiz, salir);
        }
    }

    // Al terminar el programa, Qt le pregunta a la ventana si se puede cerrar: ahora sí.
    function irse() {
        lista = true;
        Qt.quit();
    }

    onClosing: (cierre) => {
        if (!lista) {
            cierre.accepted = false;
            salir();
        }
    }

    function llamada(argumento) {
    }

    Timer { id: calla; interval: 8000; onTriggered: raiz.aviso = "" }
    Timer { id: prisa; interval: 6000; onTriggered: raiz.irse() }

    // ── El mueble ────────────────────────────────────────────────────────────
    component Grabado: Text {
        color: raiz.tinta
        style: raiz.relieve.a > 0 ? Text.Raised : Text.Normal
        styleColor: raiz.relieve
        textFormat: Text.PlainText
    }

    Item {
        id: mueble
        anchors.fill: parent
        enabled: !acabados.abierta && !camino.abierta
        readonly property real costado: 54 * raiz.u

        Image {
            x: mueble.costado
            width: parent.width - 2 * x
            height: parent.height
            source: "imagenes/panel-" + raiz.panel + ".webp"
            fillMode: Image.PreserveAspectCrop
            verticalAlignment: Image.AlignTop
            mipmap: true
        }
        // La luz viene de arriba a la izquierda: el costado izquierdo da sombra sobre el metal.
        Rectangle {
            x: mueble.costado
            width: 26 * raiz.u
            height: parent.height
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.0; color: Qt.rgba(0.04, 0.01, 0, 0.62) }
                GradientStop { position: 0.35; color: Qt.rgba(0.04, 0.01, 0, 0.26) }
                GradientStop { position: 1.0; color: Qt.rgba(0.04, 0.01, 0, 0) }
            }
        }
        Repeater {
            model: 2
            Image {
                required property int index
                x: index ? mueble.width - width : 0
                width: mueble.costado
                height: mueble.height
                source: "imagenes/madera-" + (raiz.a.costados || "nogal") + ".webp"
                mipmap: true
                Rectangle { visible: parent.index === 1; x: -3 * raiz.u; width: 3 * raiz.u; height: parent.height; color: Qt.rgba(0.04, 0.01, 0, 0.5) }
            }
        }
        Repeater {
            model: 4
            Image {
                required property int index
                width: 31 * raiz.u
                height: width
                x: index % 2 ? mueble.width - mueble.costado - width - 12 * raiz.u : mueble.costado + 14 * raiz.u
                y: index > 1 ? mueble.height - height - 12 * raiz.u : 12 * raiz.u
                source: "imagenes/tornillo-" + [0, 1, 3, 2][index] + ".webp"
                mipmap: true
            }
        }

        // ── Arriba: volver, la marca, Sudo y las agujas ──────────────────────
        Item {
            id: cabecera
            x: mueble.costado + 52 * raiz.u
            width: parent.width - mueble.costado - 44 * raiz.u - x
            height: 150 * raiz.u

            Item {
                id: dado
                width: 62 * raiz.u
                height: width
                y: 40 * raiz.u
                activeFocusOnTab: true
                Accessible.role: Accessible.Button
                Accessible.name: Estilo.t("Volver al Cubo", "Back to the Cube")
                Accessible.onPressAction: raiz.alCubo()
                Keys.onReturnPressed: raiz.alCubo()
                Image { width: parent.width * 1.62; height: width; x: -parent.width * 0.12; y: -parent.width * 0.10; source: "imagenes/dado.webp"; mipmap: true; scale: toqueDado.containsMouse || dado.activeFocus ? 1.05 : 1; Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } } }
                Rectangle { visible: dado.activeFocus; anchors.fill: parent; anchors.margins: -8 * raiz.u; radius: 12 * raiz.u; color: "transparent"; border.width: 2.5; border.color: "#ff9a3d" }
                MouseArea { id: toqueDado; anchors.fill: parent; anchors.margins: -8 * raiz.u; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: raiz.alCubo() }
                Grabado {
                    visible: toqueDado.containsMouse || dado.activeFocus
                    anchors.top: parent.bottom
                    anchors.topMargin: 11 * raiz.u
                    x: -4 * raiz.u
                    text: dado.Accessible.name
                    font.family: "B612"
                    font.pixelSize: Math.round(13 * raiz.u)
                }
            }
            Column {
                x: dado.width + 30 * raiz.u
                y: 46 * raiz.u
                spacing: 3 * raiz.u
                Grabado { text: "ANDROMEDA"; font.family: "Michroma"; font.pixelSize: Math.round(29 * raiz.u); font.letterSpacing: 5 * raiz.u }
                // Debajo de la marca, para qué sirve lo que tienes bajo el puntero.
                Item {
                    width: 1
                    height: 20 * raiz.u
                    Grabado { visible: raiz.consejo === ""; text: Estilo.t("Consola de ideas", "Idea console"); font.family: "Michroma"; font.pixelSize: Math.round(12.5 * raiz.u); opacity: 0.86 }
                    Grabado { visible: raiz.consejo !== ""; y: -1 * raiz.u; text: raiz.consejo; font.family: "B612"; font.pixelSize: Math.round(14 * raiz.u) }
                }
            }

            Image {
                id: calcomania
                height: 152 * raiz.u
                width: height * 375 / 411
                x: agujas.x - width - 46 * raiz.u
                y: 4 * raiz.u
                rotation: -7
                source: "imagenes/calcomania.webp"
                mipmap: true
                antialiasing: true
            }

            Row {
                id: agujas
                anchors.right: parent.right
                y: 4 * raiz.u
                spacing: 2 * raiz.u
                Repeater {
                    model: 2
                    Aguja {
                        required property int index
                        width: 212 * raiz.u
                        valor: index ? ritmo.derecha : ritmo.izquierda
                        prendido: ritmo.suena || ritmo.izquierda > 0.02
                        quieto: raiz.quieto
                        Accessible.ignored: true
                    }
                }
            }
        }

        // ── Los cinco canales ────────────────────────────────────────────────
        readonly property real arriba: cabecera.height + 6 * raiz.u
        readonly property real fila: (height - arriba - pie.height) / 5
        readonly property real tira: 296 * raiz.u

        Repeater {
            model: raiz.pistas
            Item {
                id: canal
                required property var modelData
                required property int index
                readonly property bool callado: raiz.r.mudo[index] === 1
                x: cabecera.x
                y: mueble.arriba + index * mueble.fila
                width: mueble.tira
                height: mueble.fila - 8 * raiz.u

                Item {
                    id: mudo
                    width: 34 * raiz.u
                    height: 30 * raiz.u
                    y: (parent.height - 84 * raiz.u) / 2
                    activeFocusOnTab: true
                    Accessible.role: Accessible.CheckBox
                    Accessible.name: (canal.callado ? Estilo.t("%1, callado", "%1, muted") : Estilo.t("%1, abierto", "%1, open")).arg(canal.modelData.nombre)
                    Accessible.checked: !canal.callado
                    Accessible.onPressAction: raiz.callar(canal.index)
                    Keys.onReturnPressed: raiz.callar(canal.index)
                    Keys.onEnterPressed: raiz.callar(canal.index)
                    Tecla { anchors.fill: parent; luz: canal.modelData.clave; puesta: !canal.callado; quieta: raiz.quieto; u: raiz.u; encima: toqueMudo.containsMouse; enfocada: mudo.activeFocus }
                    MouseArea { id: toqueMudo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: raiz.callar(canal.index) }
                }
                // El nombre va con plumón, en cinta de papel: así se marca una consola.
                Image {
                    readonly property real k: 152 * raiz.u / 368
                    width: 420 * k
                    height: 104 * k
                    x: 46 * raiz.u - 26 * k
                    y: mudo.y + mudo.height / 2 - 52 * k
                    rotation: [-1.1, 0.7, -0.4, 1.2, -0.8][canal.index]
                    source: "imagenes/cinta-" + (canal.index % 3 + 1) + ".webp"
                    mipmap: true
                    antialiasing: true
                    Text {
                        anchors.centerIn: parent
                        anchors.verticalCenterOffset: -1 * raiz.u
                        text: canal.modelData.nombre
                        color: "#1d1a22"
                        opacity: canal.callado ? 0.42 : 0.94
                        font.family: "Permanent Marker"
                        font.pixelSize: Math.round(19.5 * raiz.u)
                        textFormat: Text.PlainText
                    }
                }
                Deslizador {
                    x: -8 * raiz.u
                    y: mudo.y + mudo.height + 13 * raiz.u
                    width: parent.width - 6 * raiz.u
                    u: raiz.u
                    nombre: Estilo.t("Volumen de %1", "%1 volume").arg(canal.modelData.nombre)
                    valor: raiz.r.vol[canal.index]
                    fabrica: raiz.fabrica.vol[canal.index]
                    luz: canal.modelData.luz
                    tinta: raiz.tinta
                    callado: canal.callado
                    onMovido: (v) => {
                        const van = raiz.r.vol.slice();
                        van[canal.index] = v;
                        ritmo.cambiar({ vol: van });
                    }
                }
            }
        }

        // ── Las teclas ───────────────────────────────────────────────────────
        // Con el teclado: flechas para moverse y Entrar para usar la tecla.
        Item {
            id: rejilla
            readonly property real hueco: 7 * raiz.u
            readonly property real grupo: 7 * raiz.u              // de más, cada cuatro pasos
            readonly property real lado: (width - 15 * hueco - 3 * grupo) / 16
            property int fila: 0                                  // dónde está el foco del teclado
            property int col: 0
            property int sobreFila: -1
            property int sobreCol: -1

            x: cabecera.x + mueble.tira + 22 * raiz.u
            y: mueble.arriba
            width: cabecera.x + cabecera.width - x
            height: mueble.fila * 5

            function equis(paso) {
                return paso * (lado + hueco) + Math.floor(paso / 4) * grupo;
            }

            // Qué tecla hay en un punto: [canal, paso], o null.
            function cual(px, py) {
                const f = Math.floor(py / mueble.fila);
                if (f < 0 || f > 4 || px < 0 || px >= width) {
                    return null;
                }
                if (f === 0) {
                    return [0, Math.min(3, Math.floor(px / (4 * (lado + hueco) + grupo)))];
                }
                for (let p = 15; p >= 0; --p) {
                    if (px >= equis(p) - hueco / 2) {
                        return [f, p];
                    }
                }
                return [f, 0];
            }

            activeFocusOnTab: true
            Accessible.role: Accessible.Table
            Accessible.name: Estilo.t("Las teclas: flechas para moverte y Entrar para usarlas", "The pads: arrows to move and Enter to use them")
            Keys.onPressed: (t) => {
                const cols = fila === 0 ? 4 : 16;
                if (t.key === Qt.Key_Right) {
                    col = (col + 1) % cols;
                } else if (t.key === Qt.Key_Left) {
                    col = (col + cols - 1) % cols;
                } else if (t.key === Qt.Key_Down && fila < 4) {
                    col = fila === 0 ? col * 4 : col;
                    fila += 1;
                } else if (t.key === Qt.Key_Up && fila > 0) {
                    fila -= 1;
                    col = fila === 0 ? Math.floor(col / 4) : col;
                } else if (t.key === Qt.Key_Return || t.key === Qt.Key_Enter) {
                    raiz.siguiente(fila, col, t.modifiers & Qt.ShiftModifier ? -1 : 1);
                } else {
                    return;
                }
                conTeclado = true;
                t.accepted = true;
            }
            property bool conTeclado: false

            Repeater {
                model: 4
                Tecla {
                    required property int index
                    readonly property int cual: raiz.r.acordes[index]
                    clase: "acorde"
                    luz: "acordes"
                    x: rejilla.equis(index * 4)
                    width: 4 * rejilla.lado + 3 * rejilla.hueco
                    height: mueble.fila - 8 * raiz.u
                    u: raiz.u
                    quieta: raiz.quieto
                    puesta: cual < 6
                    callada: raiz.r.mudo[0] === 1
                    ahora: ritmo.suena && ritmo.paso >= 0 && ritmo.compas === index
                    encima: rejilla.sobreFila === 0 && rejilla.sobreCol === index
                    enfocada: rejilla.activeFocus && rejilla.conTeclado && rejilla.fila === 0 && rejilla.col === index
                    letra: 25
                    letrero: Estilo.t(raiz.acordes[cual][0], raiz.acordes[cual][1])
                    esquina: index + 1
                    Accessible.role: Accessible.Button
                    Accessible.name: Estilo.t("Acorde del compás %1: %2", "Chord for bar %1: %2").arg(index + 1).arg(cual < 6 ? letrero : Estilo.t("ninguno", "none"))
                    Accessible.onPressAction: raiz.siguiente(0, index, 1)
                }
            }
            Repeater {
                model: 64
                Tecla {
                    required property int index
                    readonly property int pista: Math.floor(index / 16) + 1
                    readonly property int paso: index % 16
                    readonly property int valor: raiz.r[raiz.pistas[pista].clave][paso]
                    luz: raiz.pistas[pista].clave
                    x: rejilla.equis(paso)
                    y: pista * mueble.fila
                    width: rejilla.lado
                    height: mueble.fila - 8 * raiz.u
                    u: raiz.u
                    quieta: raiz.quieto
                    puesta: valor > 0
                    callada: raiz.r.mudo[pista] === 1
                    ahora: ritmo.suena && ritmo.paso === paso
                    encima: rejilla.sobreFila === pista && rejilla.sobreCol === paso
                    enfocada: rejilla.activeFocus && rejilla.conTeclado && rejilla.fila === pista && rejilla.col === paso
                    letra: 19
                    letrero: pista === 4 ? raiz.grados[valor] : ""
                    Accessible.role: Accessible.CheckBox
                    Accessible.name: Estilo.t("%1, paso %2", "%1, step %2").arg(raiz.pistas[pista].nombre).arg(paso + 1) + (letrero ? ", " + letrero : "")
                    Accessible.checked: puesta
                    Accessible.onPressAction: raiz.siguiente(pista, paso, 1)
                }
            }

            // Se tocan, o se pintan arrastrando.
            MouseArea {
                property int pinta: -1                            // en qué canal se está pintando
                property int valor: 0
                property int ultima: -1
                anchors.fill: parent
                hoverEnabled: true
                preventStealing: true
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                cursorShape: Qt.PointingHandCursor
                onPressed: (r) => {
                    const t = rejilla.cual(r.x, r.y);
                    rejilla.conTeclado = false;
                    rejilla.forceActiveFocus(Qt.MouseFocusReason);
                    if (!t) {
                        return;
                    }
                    rejilla.fila = t[0];
                    rejilla.col = t[1];
                    raiz.siguiente(t[0], t[1], r.button === Qt.RightButton ? -1 : 1);
                    if (t[0] > 0) {
                        pinta = t[0];
                        ultima = t[1];
                        valor = raiz.r[raiz.pistas[t[0]].clave][t[1]] > 0 ? 1 : 0;
                    }
                }
                onPositionChanged: (r) => {
                    const t = rejilla.cual(r.x, r.y);
                    rejilla.sobreFila = t ? t[0] : -1;
                    rejilla.sobreCol = t ? t[1] : -1;
                    if (pinta < 0 || !t || t[0] !== pinta || t[1] === ultima) {
                        return;
                    }
                    ultima = t[1];
                    if ((raiz.r[raiz.pistas[pinta].clave][ultima] > 0) !== (valor > 0)) {
                        raiz.poner(pinta, ultima, valor);
                    }
                }
                onReleased: pinta = -1
                onCanceled: pinta = -1
                onExited: rejilla.sobreFila = rejilla.sobreCol = -1
                onWheel: (r) => {
                    const t = rejilla.cual(r.x, r.y);
                    if (t && (t[0] === 0 || t[0] === 4) && Math.abs(r.angleDelta.y) >= 60) {
                        raiz.siguiente(t[0], t[1], r.angleDelta.y > 0 ? 1 : -1);
                    }
                }
            }
        }

        // ── Abajo: tocar, las perillas, la batería y lo demás ────────────────
        Item {
            id: pie
            x: cabecera.x
            width: cabecera.width
            height: 142 * raiz.u
            anchors.bottom: parent.bottom

            Baquelita {
                id: play
                u: raiz.u
                width: 118 * raiz.u
                height: 76 * raiz.u
                y: 24 * raiz.u
                puesto: ritmo.suena
                Accessible.name: ritmo.suena ? Estilo.t("Parar", "Stop") : Estilo.t("Tocar", "Play")
                onTocado: ritmo.tocar(!ritmo.suena)
                Canvas {
                    id: signo
                    readonly property bool suena: ritmo.suena
                    anchors.centerIn: parent
                    width: 34 * raiz.u
                    height: 34 * raiz.u
                    onSuenaChanged: requestPaint()
                    onWidthChanged: requestPaint()
                    onPaint: {
                        const c = getContext("2d"), w = width;
                        c.reset();
                        c.lineJoin = "round";
                        c.lineWidth = w * 0.14;
                        c.fillStyle = c.strokeStyle = suena ? "#8dffb0" : "#5f8a6d";
                        if (suena) {
                            c.shadowColor = "#4dff88";
                            c.shadowBlur = w * 0.4;
                        }
                        c.beginPath();
                        c.moveTo(w * 0.26, w * 0.18);
                        c.lineTo(w * 0.82, w * 0.5);
                        c.lineTo(w * 0.26, w * 0.82);
                        c.closePath();
                        c.fill();
                        c.stroke();
                    }
                }
            }
            Row {
                id: perillas
                x: play.width + 24 * raiz.u
                y: 10 * raiz.u
                spacing: 6 * raiz.u
                Perilla {
                    id: tempo
                    u: raiz.u; tinta: raiz.tinta; relieve: raiz.relieve
                    nombre: "Tempo"; unidad: "ppm"; menos: 40; mas: 220; valor: raiz.r.bpm; fabrica: raiz.fabrica.bpm
                    late: ritmo.suena && ritmo.paso >= 0 && ritmo.paso % 4 === 0
                    onMovida: (v) => ritmo.cambiar({ bpm: v })
                    onTocada: raiz.golpear()
                }
                Perilla {
                    id: eco
                    u: raiz.u; tinta: raiz.tinta; relieve: raiz.relieve
                    nombre: Estilo.t("Eco", "Echo"); valor: raiz.r.eco; fabrica: raiz.fabrica.eco
                    onMovida: (v) => ritmo.cambiar({ eco: v })
                }
                Perilla {
                    id: monitor
                    u: raiz.u; tinta: raiz.tinta; relieve: raiz.relieve
                    nombre: "Monitor"; valor: raiz.r.monitor; fabrica: raiz.fabrica.monitor
                    onMovida: (v) => ritmo.cambiar({ monitor: v })
                }
            }
            Column {
                x: perillas.x + perillas.width + 26 * raiz.u
                y: 27 * raiz.u
                spacing: 9 * raiz.u
                Grabado { text: Estilo.t("Batería", "Drums"); x: 3 * raiz.u; font.family: "B612"; font.pixelSize: Math.round(14 * raiz.u) }
                Row {
                    spacing: 6 * raiz.u
                    Repeater {
                        model: [["nebulosa", Estilo.t("Nebulosa", "Nebula")], ["vinilo", Estilo.t("Vinilo", "Vinyl")], ["reactor", "Reactor"]]
                        Baquelita {
                            required property var modelData
                            u: raiz.u
                            letra: 14
                            elegible: true
                            implicitHeight: 46 * raiz.u
                            dice: modelData[1]
                            puesto: raiz.r.bateria === modelData[0]
                            onTocado: ritmo.cambiar({ bateria: modelData[0] })
                        }
                    }
                }
            }
            Row {
                anchors.right: parent.right
                y: 44 * raiz.u
                spacing: 9 * raiz.u
                Baquelita { u: raiz.u; dice: Estilo.t("Acabados", "Finishes"); onTocado: acabados.abierta = true }
                Baquelita { id: guarda; u: raiz.u; dice: Estilo.t("Guardar idea", "Save idea"); onTocado: raiz.guardarIdea() }
                Baquelita { u: raiz.u; material: "ambar"; dice: Estilo.t("¿Por qué no suena?", "Why no sound?"); onTocado: camino.abierta = true }
            }
        }
    }

    // Lo que haya que decir, en un pedazo de cinta.
    Item {
        id: letrero
        visible: opacity > 0
        opacity: raiz.aviso ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 200 } }
        anchors.horizontalCenter: parent.horizontalCenter
        y: raiz.height - pie.height - height / 2 - 4 * raiz.u
        width: Math.min(raiz.width * 0.86, loQueDice.implicitWidth + 74 * raiz.u)
        height: 46 * raiz.u
        rotation: -0.5
        z: 40
        BorderImage {
            readonly property real k: parent.height / 72
            x: -26 * k
            y: -16 * k
            width: parent.width / k + 52
            height: 104
            scale: k
            transformOrigin: Item.TopLeft
            source: "imagenes/cinta-2.webp"
            border { left: 60; right: 60 }
            horizontalTileMode: BorderImage.Repeat
        }
        Text {
            id: loQueDice
            property string ultimo: ""
            anchors.centerIn: parent
            width: Math.min(implicitWidth, raiz.width * 0.86 - 74 * raiz.u)
            text: raiz.aviso || ultimo
            onTextChanged: ultimo = text
            color: "#1d1a22"
            font.family: "B612"
            font.weight: Font.Bold
            font.pixelSize: Math.round(16 * raiz.u)
            elide: Text.ElideMiddle
            textFormat: Text.PlainText
            Accessible.role: Accessible.AlertMessage
            Accessible.name: text
        }
        MouseArea {
            anchors.fill: parent
            cursorShape: raiz.carpeta ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: {
                if (raiz.carpeta) {
                    Qt.openUrlExternally("file://" + raiz.carpeta.split("/").map(encodeURIComponent).join("/"));
                }
                raiz.aviso = "";
            }
        }
    }

    Acabados {
        id: acabados
        u: raiz.u
        quieta: raiz.quieto
        ajustes: raiz.a
        onCambio: (cambios) => servicio.ajustar(cambios)
        onCerrada: rejilla.forceActiveFocus()
    }
    Camino {
        id: camino
        u: raiz.u
        quieta: raiz.quieto
        r: raiz.r
        suena: ritmo.suena
        fabrica: raiz.fabrica
        onTocar: ritmo.tocar(true)
        onArregla: (cambios) => ritmo.cambiar(cambios)
        onCerrada: rejilla.forceActiveFocus()
    }

    Shortcut { sequence: "Escape"; onActivated: acabados.abierta ? acabados.cerrar() : camino.abierta ? camino.cerrar() : raiz.alCubo() }
    Shortcut { sequence: "Space"; enabled: mueble.enabled; onActivated: ritmo.tocar(!ritmo.suena) }
    Shortcut { sequence: "T"; enabled: mueble.enabled; onActivated: raiz.golpear() }
    Shortcut { sequences: [StandardKey.Save]; enabled: mueble.enabled; onActivated: raiz.guardarIdea() }
    Repeater {
        model: 5
        Item {
            id: numero
            required property int index
            Shortcut { sequence: String(numero.index + 1); enabled: mueble.enabled; onActivated: raiz.callar(numero.index) }
        }
    }
}
