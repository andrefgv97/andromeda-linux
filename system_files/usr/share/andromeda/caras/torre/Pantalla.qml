/*
    Lo que se ve en un monitor: el escritorio de una cabina, en vivo, con el cursor de quien la usa. En el
    grande, con el control en la mano, tu ratón y tu teclado pasan a la cabina.

    La imagen llega por PipeWire directo de la cabina; el control va directo a ella (ver cabina_servicio.py).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo
import org.kde.pipewire as PipeWire
import org.kde.plasma.workspace.dbus as DBus
import "../../../plasma/plasmoids/org.andromeda.cabinas/contents/ui" as Cabinas

Item {
    id: pantalla

    property var cabina: null
    property bool grande: false
    property bool mando: false
    property bool quieto: false
    property bool conTira: false
    property bool abriendo: false
    readonly property var estado: cabina ? cabina.estado : null
    readonly property bool abierta: estado !== null && estado !== undefined && estado.lista === true
    readonly property bool enPausa: abierta && estado.pausa !== ""
    readonly property string quien: abierta ? cabina.nombre : ""
    readonly property int ancho: cabina ? cabina.ancho : 1280
    readonly property int alto: cabina ? cabina.alto : 800
    readonly property string servicio: cabina ? "org.andromedalinux.Cabina.c_" + cabina.nombre.replace(/-/g, "_") : ""
    readonly property color verde: "#bfe6d3"
    property real uso: 0                         // cuánto del procesador usa
    property string foto: ""                     // si no hay con qué pintarla en vivo, la última que se le tomó
    readonly property bool enVivo: vivo.item !== null && vivo.item.ready === true
    readonly property alias cartel: elCartel
    signal soltar()
    signal pideFoto()
    signal pideControl()

    clip: true

    function llamar(que, argumentos, firma) {
        DBus.SessionBus.asyncCall({ service: servicio, path: "/org/andromedalinux/Cabina", iface: "org.andromedalinux.Cabina", member: que, arguments: argumentos, signature: firma });
    }

    Rectangle { anchors.fill: parent; color: "#070b0c" }

    Item {
        id: escritorio
        anchors.centerIn: parent
        width: Math.min(parent.width, parent.height * pantalla.ancho / pantalla.alto)
        height: width * pantalla.alto / pantalla.ancho

        Image { anchors.fill: parent; visible: pantalla.abierta && !pantalla.enVivo && pantalla.foto !== ""; source: visible ? pantalla.foto : ""; cache: false; mipmap: true; retainWhileLoading: true }
        Loader {
            id: vivo
            anchors.fill: parent
            active: pantalla.abierta && pantalla.estado.nodo > 0
            sourceComponent: PipeWire.PipeWireSourceItem {
                nodeId: pantalla.estado ? pantalla.estado.nodo : 0
                objectSerial: pantalla.estado ? pantalla.estado.serie : 0
            }
        }

        Cabinas.Cursor {
            id: cursor
            property real px: pantalla.ancho / 2
            property real py: pantalla.alto / 2

            visible: pantalla.abierta && !pantalla.enPausa
            nombre: pantalla.mando ? Estilo.t("Tú", "You") : pantalla.cabina ? pantalla.cabina.titulo : ""
            tono: pantalla.mando ? "#FF3D6E" : pantalla.cabina ? pantalla.cabina.tono : "white"
            chico: !pantalla.grande
            calma: pantalla.quieto
            x: px * escritorio.width / pantalla.ancho
            y: py * escritorio.height / pantalla.alto
        }

        MouseArea {
            id: raton
            property real px: 0
            property real py: 0
            property bool pendiente: false

            anchors.fill: parent
            enabled: pantalla.grande && pantalla.mando
            hoverEnabled: enabled
            acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
            cursorShape: enabled ? Qt.BlankCursor : Qt.ArrowCursor

            function llevar(m) {
                px = m.x * pantalla.ancho / width;
                py = m.y * pantalla.alto / height;
                pendiente = true;
                cursor.px = px;
                cursor.py = py;
            }
            function mandar() {
                if (pendiente) {
                    pendiente = false;
                    pantalla.llamar("Raton", [new DBus.double(px), new DBus.double(py)], "(dd)");
                }
            }
            function boton(m, abajo) {
                pantalla.forceActiveFocus();
                llevar(m);
                mandar();
                pantalla.llamar("Boton", [new DBus.int32(m.button), new DBus.bool(abajo)], "(ib)");
            }
            onPositionChanged: (m) => llevar(m)
            onPressed: (m) => boton(m, true)
            onReleased: (m) => boton(m, false)
            onWheel: (r) => pantalla.llamar("Rueda", [new DBus.double(-r.angleDelta.x / 8), new DBus.double(-r.angleDelta.y / 8)], "(dd)")

            Timer { interval: 14; repeat: true; running: raton.enabled; onTriggered: raton.mandar() }
        }
    }

    // Lo que corre en su terminal, impreso.
    Cabinas.Teletipo {
        id: teletipo
        readonly property real lejos: pantalla.grande ? 1 : 0.34
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
        transformOrigin: Item.Bottom
        scale: lejos
        width: Math.min(parent.width / lejos - 40, 760)
        alto: parent.height / lejos * 0.8
        orden: pantalla.abierta && pantalla.estado.terminal ? pantalla.estado.terminal : null
        corto: pantalla.abierta && pantalla.estado.ventanas > 0
        escondido: pantalla.mando && corto || elCartel.puesto           // con el control en la mano, la pantalla es tuya
        calma: pantalla.quieto
    }

    // Apagada, cerrada o sin nada que hacer: lo dice con pocas palabras.
    Column {
        anchors { centerIn: parent; verticalCenterOffset: pantalla.abierta ? -parent.height * 0.17 : 0 }     // sin encimarse al cursor, que empieza en medio
        width: parent.width * 0.8
        spacing: pantalla.grande ? 10 : 2
        visible: pantalla.cabina !== null && (!pantalla.abierta || pantalla.grande && pantalla.estado.ventanas === 0 && !pantalla.conTira && !teletipo.puesto && !elCartel.puesto)

        Text {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            text: pantalla.abierta ? Estilo.t("Escritorio vacío", "Empty desktop") : pantalla.abriendo ? Estilo.t("Abriendo…", "Opening…") : Estilo.t("Cerrada", "Closed")
            color: pantalla.abierta ? "#ffffff" : pantalla.verde
            opacity: pantalla.grande ? 0.95 : 0.62
            font { family: "B612"; pixelSize: pantalla.grande ? 22 : 12; bold: pantalla.grande }
        }
        Text {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            visible: pantalla.grande && text !== ""
            text: pantalla.abierta ? Estilo.t("Mándale un encargo, o toma el control y ábrele algo.", "Send it a request, or take control and open something.") : pantalla.cabina && pantalla.cabina.fallo ? pantalla.cabina.fallo : ""
            textFormat: Text.PlainText
            wrapMode: Text.WordWrap
            color: pantalla.abierta ? "#e4eeea" : "#ffc861"
            font { family: "B612"; pixelSize: 15 }
        }
    }

    // En pausa, queda en penumbra.
    Rectangle {
        anchors.fill: parent
        color: "#05080a"
        opacity: pantalla.enPausa ? 0.62 : 0
        Behavior on opacity { NumberAnimation { duration: pantalla.quieto ? 0 : 260 } }
    }
    Row {
        anchors.centerIn: parent
        spacing: pantalla.grande ? 14 : 5
        visible: pantalla.enPausa
        Repeater { model: 2; Rectangle { width: pantalla.grande ? 16 : 5; height: pantalla.grande ? 58 : 18; radius: 2; color: "#ffc861" } }
    }

    // Lo que te pide su agente, si levantó la mano.
    Cabinas.Cartel {
        id: elCartel
        anchors.fill: parent
        mano: pantalla.abierta && pantalla.estado.mano ? pantalla.estado.mano : null
        grande: pantalla.grande
        escondido: pantalla.mando
        calma: pantalla.quieto
        onContestado: (texto) => pantalla.llamar("Contestar", [new DBus.int32(mano.numero), new DBus.string(texto)], "(is)")
        onAhoraNo: pantalla.llamar("AhoraNo", [new DBus.int32(mano.numero)], "(i)")
        onControl: pantalla.pideControl()
    }

    DBus.SignalWatcher {
        enabled: pantalla.abierta
        busType: DBus.BusType.Session
        service: pantalla.servicio
        path: "/org/andromedalinux/Cabina"
        iface: "org.andromedalinux.Cabina"

        function dbusPuntero(x, y) {
            if (!pantalla.mando) {
                cursor.px = Number(x);
                cursor.py = Number(y);
            }
        }
        function dbusPulso(x, y, boton) {
            cursor.pulsar();
        }
        function dbusUso(cuanto) {
            pantalla.uso = Number(cuanto);
        }
        function dbusMemoria(usada, tope) {}
        function dbusCambio(estado) {} // lo demás llega ya contado por el Cubo
    }
    onAbiertaChanged: uso = 0
    // El cursor aparece donde se quedó; de ahí en adelante, la cabina avisa cada vez que se mueve.
    onQuienChanged: {
        if (quien !== "" && !mando && estado.x !== undefined) {
            cursor.px = estado.x;
            cursor.py = estado.y;
        }
    }
    Timer { interval: pantalla.grande ? 1000 : 4000; repeat: true; triggeredOnStart: true; running: pantalla.abierta && pantalla.visible && !pantalla.enVivo; onTriggered: pantalla.pideFoto() }

    // Las teclas pasan por su número físico: así valen los atajos. Qué letra es cada una lo decide la cabina, que
    // mientras tienes el control usa tu distribución (teclado.py).
    // Ctrl + Alt + Esc devuelve el control.
    Keys.enabled: grande && mando
    onActiveFocusChanged: {
        if (grande && mando) {
            llamar("Atento", [new DBus.bool(activeFocus)], "(b)");       // al irte con Alt + Tab, el Alt se quedaría apretado allá
        }
    }
    Keys.onPressed: (ev) => {
        if (ev.key === Qt.Key_Escape && (ev.modifiers & Qt.ControlModifier) && (ev.modifiers & Qt.AltModifier)) {
            soltar();
        } else if (ev.nativeScanCode > 8 && !ev.isAutoRepeat) {
            llamar("Tecla", [new DBus.int32(ev.nativeScanCode - 8), new DBus.bool(true)], "(ib)");
        }
        ev.accepted = true;
    }
    Keys.onReleased: (ev) => {
        if (ev.nativeScanCode > 8 && !ev.isAutoRepeat) {
            llamar("Tecla", [new DBus.int32(ev.nativeScanCode - 8), new DBus.bool(false)], "(ib)");
        }
        ev.accepted = true;
    }

    // El vidrio: más claro arriba, por el ventanal.
    Rectangle {
        anchors.fill: parent
        opacity: pantalla.mando ? 0.3 : 1
        gradient: Gradient {
            GradientStop { position: 0; color: "#1effffff" }
            GradientStop { position: 0.16; color: "#0cffffff" }
            GradientStop { position: 0.42; color: "#00ffffff" }
        }
    }

    Accessible.role: Accessible.Graphic
    Accessible.name: cabina ? Estilo.t("Escritorio de %1", "Desktop of %1").arg(cabina.titulo) : ""
}
