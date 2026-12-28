/*
    La ventana de una cabina: marco de nogal, vidrio doble y, del otro lado, el escritorio
    del agente en vivo. Con el control en la mano, el ratón y el teclado de la persona pasan
    a la cabina; sin él, solo se mira.

    La imagen llega por PipeWire. Si no hay con qué pintarla en vivo, se pide una foto cada
    segundo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.pipewire as PipeWire
import org.andromeda.estilo
import org.kde.plasma.workspace.dbus as DBus

Item {
    id: ventanal

    property var cabina: null          // lo que cuenta «andromeda cabina lista --json», con su estado
    property bool calma: false
    property bool grande: true
    property bool mando: false         // la persona tiene el control
    property real e: grande ? 0.5 : 0.28
    readonly property var estado: cabina && cabina.estado ? cabina.estado : null
    readonly property bool abierta: !!estado && estado.lista === true
    readonly property int ancho: estado ? estado.ancho : 1280
    readonly property int alto: estado ? estado.alto : 800
    readonly property bool enVivo: vivo.item !== null && vivo.item.ready === true
    readonly property string carpetaFotos: "file://" + sesion
    property string sesion: ""         // $XDG_RUNTIME_DIR
    property color tono: Estilo.violeta
    readonly property string servicio: cabina ? "org.andromedalinux.Cabina.c_" + cabina.nombre.replace(/-/g, "_") : ""
    property int toma: 0
    signal pedirFoto()
    signal cambio(var nuevo)           // la cabina avisa en cuanto cambia su estado
    signal pideControl()               // aceptaste hacer tú lo que te pidió

    readonly property real borde: 72 * e
    readonly property real proporcion: ancho / alto

    activeFocusOnTab: grande

    // El cuarto, visto por el vidrio, cuando está a oscuras.
    Rectangle {
        anchors.fill: parent
        anchors.margins: ventanal.borde - 2
        color: "#070514"
    }

    Item {
        id: hueco
        anchors.fill: parent
        anchors.margins: ventanal.borde - 1
        clip: true

        Item {
            id: escritorio
            anchors.centerIn: parent
            width: Math.min(parent.width, parent.height * ventanal.proporcion)
            height: width / ventanal.proporcion

            Image {
                anchors.fill: parent
                visible: ventanal.abierta && !ventanal.enVivo
                source: ventanal.abierta && ventanal.sesion !== "" && ventanal.toma > 0
                        ? ventanal.carpetaFotos + "/andromeda/cabinas/" + ventanal.cabina.nombre + "/captura.png?" + ventanal.toma : ""
                cache: false
                mipmap: true
            }

            Loader {
                id: vivo
                anchors.fill: parent
                active: ventanal.abierta && ventanal.estado.nodo > 0 && ventanal.visible
                sourceComponent: PipeWire.PipeWireSourceItem {
                    nodeId: ventanal.estado ? ventanal.estado.nodo : 0
                    objectSerial: ventanal.estado ? ventanal.estado.serie : 0
                }
            }

            // El cursor del agente (o el tuyo, si tienes el control), con el nombre de la cabina.
            Cursor {
                id: cursor
                visible: ventanal.abierta
                nombre: ventanal.mando ? Estilo.t("Tú", "You") : ventanal.cabina ? ventanal.cabina.titulo : ""
                tono: ventanal.mando ? "#FF3D6E" : ventanal.tono
                chico: !ventanal.grande
                calma: ventanal.calma
                property real px: ventanal.ancho / 2
                property real py: ventanal.alto / 2
                x: px * escritorio.width / ventanal.ancho
                y: py * escritorio.height / ventanal.alto
            }

            MouseArea {
                id: raton
                anchors.fill: parent
                enabled: ventanal.grande && ventanal.mando
                hoverEnabled: true
                acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
                cursorShape: enabled ? Qt.BlankCursor : Qt.ArrowCursor
                property real px: 0
                property real py: 0
                property bool pendiente: false

                function llevar(m) {
                    px = m.x * ventanal.ancho / width;
                    py = m.y * ventanal.alto / height;
                    pendiente = true;
                    cursor.px = px;
                    cursor.py = py;
                }

                function soltarPendiente() {
                    if (pendiente) {
                        pendiente = false;
                        ventanal.llamar("Raton", [new DBus.double(px), new DBus.double(py)], "(dd)");
                    }
                }

                onPositionChanged: (m) => llevar(m)
                onPressed: (m) => {
                    ventanal.forceActiveFocus();
                    llevar(m);
                    soltarPendiente();
                    ventanal.llamar("Boton", [new DBus.int32(m.button), new DBus.bool(true)], "(ib)");
                }
                onReleased: (m) => {
                    llevar(m);
                    soltarPendiente();
                    ventanal.llamar("Boton", [new DBus.int32(m.button), new DBus.bool(false)], "(ib)");
                }
                onWheel: (r) => ventanal.llamar("Rueda", [new DBus.double(-r.angleDelta.x / 8), new DBus.double(-r.angleDelta.y / 8)], "(dd)")

                Timer {
                    interval: 14
                    repeat: true
                    running: raton.enabled
                    onTriggered: raton.soltarPendiente()
                }
            }
        }

        // Lo que corre en su terminal, impreso. De lejos se ve igual, solo que chico.
        Teletipo {
            id: teletipo
            readonly property real lejos: ventanal.grande ? 1 : 0.34
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
            transformOrigin: Item.Bottom
            scale: lejos
            width: Math.min(parent.width / lejos - 40, 760)
            alto: parent.height / lejos * 0.8
            orden: ventanal.abierta && ventanal.estado.terminal ? ventanal.estado.terminal : null
            corto: ventanal.abierta && ventanal.estado.ventanas > 0
            escondido: ventanal.mando && corto || cartel.puesto       // con el control en la mano, la pantalla es tuya
            calma: ventanal.calma
        }

        // Cerrada: el cuarto a oscuras. Si se cerró sola, dice por qué.
        Column {
            anchors.centerIn: parent
            width: parent.width - 60
            visible: !ventanal.abierta && ventanal.grande
            spacing: 8

            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: Estilo.t("La cabina está cerrada", "The booth is closed")
                color: Estilo.textoTenue
                font.family: Estilo.letra
                font.pixelSize: 17
            }

            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                visible: text !== ""
                text: ventanal.cabina && ventanal.cabina.fallo ? ventanal.cabina.fallo : ""
                textFormat: Text.PlainText
                wrapMode: Text.WordWrap
                color: "#FBBF24"
                font.family: Estilo.letra
                font.pixelSize: 14
            }
        }

        // Abierta, pero sin nada en la pantalla: qué se puede hacer con ella.
        Column {
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.verticalCenter; bottomMargin: 34 }
            width: Math.min(parent.width - 60, 430)
            visible: ventanal.abierta && ventanal.grande && ventanal.estado.ventanas === 0 && !teletipo.puesto && !cartel.puesto
            spacing: 8

            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: Estilo.t("Un escritorio vacío, con su propio ratón", "An empty desktop with its own mouse")
                color: Estilo.texto
                font.family: Estilo.letra
                font.pixelSize: 18
                font.weight: Font.DemiBold
                wrapMode: Text.WordWrap
            }

            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: Estilo.t("Conéctale un agente para que trabaje aquí, o ábrele una app y toma el control para probarlo tú.",
                               "Connect an agent to work here, or open an app and take control to try it yourself.")
                color: Estilo.textoSuave
                font.family: Estilo.letra
                font.pixelSize: 14
                wrapMode: Text.WordWrap
                lineHeight: 1.15
            }
        }

        // En pausa: el cuarto queda en penumbra.
        Rectangle {
            anchors.fill: parent
            color: "#0B0820"
            opacity: ventanal.abierta && ventanal.estado.pausa !== "" ? 0.58 : 0
            Behavior on opacity { NumberAnimation { duration: ventanal.calma ? 0 : 300 } }
        }

        // Lo que te pide, si levantó la mano. También en pausa se puede contestar.
        Cartel {
            id: cartel
            anchors.fill: parent
            mano: ventanal.abierta && ventanal.estado.mano ? ventanal.estado.mano : null
            grande: ventanal.grande
            escondido: ventanal.mando
            calma: ventanal.calma
            onContestado: (texto) => ventanal.llamar("Contestar", [new DBus.int32(mano.numero), new DBus.string(texto)], "(is)")
            onAhoraNo: ventanal.llamar("AhoraNo", [new DBus.int32(mano.numero)], "(i)")
            onControl: ventanal.pideControl()
        }

        Image {
            anchors.fill: parent
            source: Qt.resolvedUrl("../images/vidrio.png")
            opacity: ventanal.mando ? 0.25 : 0.8
        }
    }

    BorderImage {
        width: parent.width / ventanal.e
        height: parent.height / ventanal.e
        scale: ventanal.e
        transformOrigin: Item.TopLeft
        source: Qt.resolvedUrl("../images/marco.png")
        border { left: 110; top: 110; right: 110; bottom: 110 }
        horizontalTileMode: BorderImage.Stretch
        verticalTileMode: BorderImage.Stretch
    }

    // El filo se enciende cuando el control es tuyo.
    Rectangle {
        anchors.fill: parent
        anchors.margins: ventanal.borde - 3
        radius: 2
        visible: ventanal.grande && (ventanal.mando || ventanal.activeFocus)
        color: "transparent"
        border.width: 2
        border.color: ventanal.mando ? "#FF5C86" : Estilo.cian
    }

    Timer {
        interval: 1000
        repeat: true
        triggeredOnStart: true
        running: ventanal.abierta && ventanal.visible && !ventanal.enVivo
        onTriggered: ventanal.pedirFoto()
    }

    function llamar(que, argumentos, firma) {
        DBus.SessionBus.asyncCall({
            service: servicio,
            path: "/org/andromedalinux/Cabina",
            iface: "org.andromedalinux.Cabina",
            member: que,
            arguments: argumentos,
            signature: firma
        });
    }

    onEstadoChanged: {
        if (estado && !mando && estado.x !== undefined && Date.now() - ultimoAviso > 1200) {
            cursor.px = estado.x;
            cursor.py = estado.y;
        }
    }
    property real ultimoAviso: 0
    property real uso: 0                         // lo que usa del procesador, de 0 a 100
    property real memoria: 0                     // la que usan sus apps, en octetos
    onAbiertaChanged: { uso = 0; memoria = abierta && estado.memoria || 0; }

    DBus.SignalWatcher {
        enabled: ventanal.abierta
        busType: DBus.BusType.Session
        service: ventanal.servicio
        path: "/org/andromedalinux/Cabina"
        iface: "org.andromedalinux.Cabina"

        function dbusCambio(texto) {
            try {
                ventanal.cambio(JSON.parse(String(texto)));
            } catch (e) {
                // El repaso de cada segundo y medio lo corrige.
            }
        }

        function dbusPuntero(x, y) {
            if (!ventanal.mando) {
                ventanal.ultimoAviso = Date.now();
                cursor.px = Number(x);
                cursor.py = Number(y);
            }
        }

        function dbusPulso(x, y, boton) {
            cursor.pulsar();
        }

        function dbusUso(cuanto) {
            ventanal.uso = Number(cuanto);
        }

        function dbusMemoria(usada, tope) {
            ventanal.memoria = Number(usada);
        }
    }

    // Las teclas pasan por su número físico: así valen los atajos. Qué letra es cada una lo decide la cabina, que
    // mientras tienes el control usa tu distribución (teclado.py).
    // Ctrl + Alt + Esc devuelve el control.
    signal soltar()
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

    Accessible.role: Accessible.Graphic
    Accessible.name: cabina ? Estilo.t("Escritorio de la cabina ", "Desktop of the booth ") + cabina.titulo : ""
}
