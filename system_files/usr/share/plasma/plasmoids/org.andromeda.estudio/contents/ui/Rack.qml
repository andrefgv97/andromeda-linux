/*
    El frente del aparato: tres unidades de rack de 840 × 546. Todo va en su lugar sobre la
    imagen del frente (assets/estudio/generar.py), así que se agranda o se achica entero.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: rack

    property bool encendido: false
    property string cambiando: ""
    property var estado: ({})
    property var avance: null
    property var resultado: null
    property var puntos: []
    property string aviso: ""
    property bool corteReciente: false
    property bool calma: false

    signal alternar(bool valor)
    signal elegir(int buffer)
    signal probar()
    signal arreglar()
    signal abrir(string programa)

    // La palanca responde al dedo; los bulbos y la joya, al equipo.
    readonly property bool arriba: cambiando === "on" || (encendido && cambiando !== "off")
    readonly property var topes: [64, 128, 256, 512]
    readonly property int pedido: estado.pedido || 128
    // Durante la prueba la perilla gira sola a cada tamaño.
    readonly property int marcado: avance && topes.includes(avance.buffer) ? avance.buffer : pedido
    readonly property color crema: "#F1EBDA"
    property var leyendo: null               // la luz de la revisión que se está mirando

    width: 840
    height: 546

    function imagen(nombre) {
        return Qt.resolvedUrl("../images/" + nombre + ".png");
    }

    Image { anchors.fill: parent; source: rack.imagen("frente"); mipmap: true }

    // ── Los bulbos ──
    Image {
        x: 58; y: 58; width: 240; height: 188
        source: rack.imagen("bulbos-luz")
        opacity: rack.encendido ? 1 : rack.cambiando === "on" ? 0.18 : 0
        // Se calientan despacio y se enfrían más rápido, como los de verdad.
        Behavior on opacity { NumberAnimation { duration: rack.arriba ? 2600 : 900; easing.type: Easing.InOutSine } }
    }
    Image { x: 58; y: 58; width: 240; height: 188; source: rack.imagen("rejilla") }

    Text {
        x: 58; y: 17
        text: Estilo.t("MODO ESTUDIO", "STUDIO MODE")
        color: rack.crema
        font.family: Estilo.letraTitulos
        font.pixelSize: 14
        font.weight: Font.Bold
        font.letterSpacing: 1
    }

    // ── El medidor de carga ──
    Item {
        x: 326; y: 58; width: 210; height: 120
        clip: true

        readonly property real carga: rack.encendido ? Math.max(0, Math.min(100, rack.estado.carga || 0)) : 0

        Image { anchors.fill: parent; source: rack.imagen("medidor-luz"); opacity: rack.arriba ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 500 } } }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 66
            text: Estilo.t("CARGA %", "LOAD %")
            color: "#3A2A24"
            font.family: Estilo.letra
            font.pixelSize: 11
            font.weight: Font.DemiBold
            font.letterSpacing: 1.5
        }

        Rectangle {
            x: 104; y: 145 - height
            width: 2; height: 128; radius: 1
            antialiasing: true
            color: "#1B1024"
            transformOrigin: Item.Bottom
            rotation: -46 + 92 * parent.carga / 100
            Behavior on rotation { SpringAnimation { spring: 2.2; damping: 0.28; epsilon: 0.05 } }
        }

        Image { anchors.fill: parent; source: rack.imagen("medidor-vidrio") }

        Accessible.role: Accessible.Indicator
        Accessible.name: Estilo.t("Carga de audio: ", "Audio load: ") + Math.round(carga) + " %"
    }

    // ── El contador de cinta: minutos y segundos seguidos sin cortes ──
    Item {
        id: contador
        readonly property int racha: rack.encendido ? Math.min(59999, rack.estado.racha || 0) : 0
        readonly property string cifras: String(Math.floor(racha / 60)).padStart(3, "0") + String(racha % 60).padStart(2, "0")

        Repeater {
            model: [330, 365, 400, 459, 494]
            Rueda {
                required property int index
                required property int modelData
                x: modelData; y: 200
                tira: rack.imagen(index < 3 ? "rueda-minutos" : "rueda-segundos")
                curva: rack.imagen("rueda-curva")
                cifra: Number(contador.cifras[index])
                calma: rack.calma
            }
        }

        Accessible.role: Accessible.Indicator
        Accessible.name: Estilo.t("Sin cortes: ", "Clean: ") + Estilo.minutos(racha)
    }

    Text {
        x: 326; y: 259; width: 210
        horizontalAlignment: Text.AlignHCenter
        text: Estilo.t("MINUTOS SIN CORTES", "MINUTES WITHOUT DROPOUTS")
        color: rack.crema
        font.family: Estilo.letra
        font.pixelSize: 11
        font.weight: Font.DemiBold
        font.letterSpacing: 1
    }

    // ── La perilla del buffer ──
    FocusScope {
        id: perilla
        x: 548; y: 46; width: 160; height: 216
        activeFocusOnTab: true
        readonly property int tope: Math.max(0, rack.topes.indexOf(rack.marcado))

        function mover(pasos) {
            const nuevo = Math.max(0, Math.min(rack.topes.length - 1, tope + pasos));
            if (nuevo !== tope && !rack.avance) {
                rack.elegir(rack.topes[nuevo]);
            }
        }

        Keys.onLeftPressed: mover(-1)
        Keys.onDownPressed: mover(-1)
        Keys.onRightPressed: mover(1)
        Keys.onUpPressed: mover(1)

        Rectangle {
            anchors.centerIn: cuerpo
            width: 112; height: 112; radius: 56
            color: "transparent"
            border.width: perilla.activeFocus ? 2 : 0
            border.color: Estilo.cian
        }

        Image { id: cuerpo; x: 16; y: 16; width: 128; height: 128; source: rack.imagen("perilla") }
        Image {
            anchors.fill: cuerpo
            source: rack.imagen("perilla-marca")
            smooth: true
            rotation: -66 + 44 * perilla.tope
            Behavior on rotation { SpringAnimation { spring: 5; damping: 0.42; epsilon: 0.1 } }
        }

        MouseArea {
            anchors.fill: cuerpo
            anchors.margins: 12
            cursorShape: Qt.PointingHandCursor
            property real acumulado: 0
            // Un clic a la derecha de la perilla sube un tope; a la izquierda, lo baja.
            onClicked: (m) => perilla.mover(m.x > width / 2 ? 1 : -1)
            onWheel: (r) => {
                acumulado += r.angleDelta.y;
                if (Math.abs(acumulado) >= 120) {
                    perilla.mover(acumulado > 0 ? 1 : -1);
                    acumulado = 0;
                }
            }
        }

        Repeater {
            model: rack.topes
            Text {
                id: numero
                required property int index
                required property int modelData
                readonly property real angulo: (-66 + 44 * index) * Math.PI / 180
                x: 80 + 77 * Math.sin(angulo) - width / 2
                y: 80 - 75 * Math.cos(angulo) - height / 2
                text: modelData
                color: index === perilla.tope ? "#FFFFFF" : rack.crema
                opacity: index === perilla.tope ? 1 : 0.8
                font.family: Estilo.letra
                font.pixelSize: 13
                font.weight: index === perilla.tope ? Font.Bold : Font.Medium

                MouseArea {
                    anchors.fill: parent
                    anchors.margins: -9
                    cursorShape: Qt.PointingHandCursor
                    onClicked: if (!rack.avance) rack.elegir(numero.modelData)
                }
            }
        }

        Text {
            y: 158; width: parent.width
            horizontalAlignment: Text.AlignHCenter
            text: "BUFFER"
            color: rack.crema
            font.family: Estilo.letra
            font.pixelSize: 11
            font.weight: Font.DemiBold
            font.letterSpacing: 1.5
        }

        Text {
            y: 174; width: parent.width
            horizontalAlignment: Text.AlignHCenter
            readonly property int real: rack.avance ? rack.avance.buffer : rack.encendido ? (rack.estado.buffer || rack.pedido) : rack.pedido
            readonly property int hz: rack.avance ? (rack.avance.tasa || 0) : rack.encendido && rack.estado.medido ? rack.estado.tasa : 0
            text: real + " · " + (hz ? (Math.round(10000 * real / hz) / 10) + Estilo.t(" ms/ciclo", " ms/cycle") : "— ms")
            fontSizeMode: Text.Fit
            minimumPixelSize: 12
            color: "#FFFFFF"
            font.family: Estilo.letra
            font.pixelSize: 16
            font.weight: Font.DemiBold
            font.features: { "tnum": 1 }
        }

        Accessible.role: Accessible.SpinBox
        Accessible.name: Estilo.t("Buffer: ", "Buffer: ") + rack.pedido + Estilo.t(" muestras", " samples")
        Accessible.onIncreaseAction: mover(1)
        Accessible.onDecreaseAction: mover(-1)
    }

    // ── La joya y la palanca ──
    Image {
        x: 673; y: 3; width: 150; height: 150
        source: rack.imagen("halo")
        opacity: rack.encendido ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 400 } }
    }
    Image { x: 722; y: 52; width: 52; height: 52; source: rack.imagen(rack.encendido ? "joya-encendida" : "joya-apagada") }

    FocusScope {
        id: palanca
        x: 708; y: 106; width: 80; height: 152
        activeFocusOnTab: true

        Rectangle {
            x: 6; y: 18; width: 68; height: 112; radius: 12
            color: "transparent"
            border.width: palanca.activeFocus ? 2 : 0
            border.color: Estilo.cian
        }

        Image { x: 4; y: 14; width: 72; height: 116; source: rack.imagen(rack.arriba ? "palanca-arriba" : "palanca-abajo") }

        Text {
            width: parent.width; y: 2
            horizontalAlignment: Text.AlignHCenter
            text: Estilo.t("ENCENDIDO", "ON")
            color: rack.arriba ? "#FFFFFF" : rack.crema
            opacity: rack.arriba ? 1 : 0.75
            font { family: Estilo.letra; pixelSize: 11; weight: Font.DemiBold; letterSpacing: 1 }
        }
        Text {
            width: parent.width; y: 134
            horizontalAlignment: Text.AlignHCenter
            text: Estilo.t("APAGADO", "OFF")
            color: rack.arriba ? rack.crema : "#FFFFFF"
            opacity: rack.arriba ? 0.75 : 1
            font { family: Estilo.letra; pixelSize: 11; weight: Font.DemiBold; letterSpacing: 1 }
        }

        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: rack.alternar(!rack.encendido)
        }

        Keys.onSpacePressed: rack.alternar(!rack.encendido)
        Keys.onReturnPressed: rack.alternar(!rack.encendido)
        Accessible.role: Accessible.CheckBox
        Accessible.name: Estilo.t("Modo Estudio", "Studio Mode")
        Accessible.checkable: true
        Accessible.checked: rack.encendido
        Accessible.onToggleAction: rack.alternar(!rack.encendido)
        Accessible.onPressAction: rack.alternar(!rack.encendido)
    }

    // ── La entrada: con una interfaz conectada, el plug está puesto ──
    Item {
        readonly property var punto: rack.puntos.find((p) => p.clave === "interfaz") || null
        readonly property bool hay: !!punto && punto.como === "bien"
        readonly property string nombre: hay ? punto.texto : (rack.encendido && rack.estado.interfaz ? rack.estado.interfaz : Estilo.t("Sin interfaz", "No interface"))

        // El cable cuelga por enfrente y se sale de la ventana, mida lo que mida.
        Image { x: 58; y: 332; width: 76; height: 226; source: rack.imagen("enchufe"); visible: parent.hay }
        Image { x: 78; y: 558; width: 40; height: 1600; source: rack.imagen("cable"); fillMode: Image.TileVertically; visible: parent.hay }

        Image {
            x: 126; y: 341; width: 150; height: 30
            source: rack.imagen("cinta")
            rotation: -1.2

            Text {
                anchors { fill: parent; leftMargin: 14; rightMargin: 14 }
                verticalAlignment: Text.AlignVCenter
                horizontalAlignment: Text.AlignHCenter
                text: parent.parent.nombre
                color: "#33203F"
                font { family: Estilo.letra; pixelSize: 13; weight: Font.Medium; italic: true }
                elide: Text.ElideRight
            }
        }

        Accessible.role: Accessible.StaticText
        Accessible.name: nombre
    }

    // Sudo ya pasó por aquí.
    Image { x: 158; y: 380; width: 80; height: 96; rotation: -7; source: rack.imagen("calcomania"); smooth: true; mipmap: true }

    // ── La pantalla ──
    Pantalla {
        x: 290; y: 318; width: 350; height: 76
        rack: rack
    }

    // ── Las luces de la revisión ──
    Row {
        x: 290; y: 402; width: 350; height: 62

        Repeater {
            model: rack.puntos.filter((p) => p.clave !== "virtual" || rack.puntos.length < 6).slice(0, 5)

            Item {
                id: luz
                required property var modelData
                readonly property var archivos: ({ bien: "luz-verde", aviso: "luz-ambar", mal: "luz-roja", igual: "luz-apagada" })
                readonly property bool arreglable: modelData.arreglo !== ""
                width: 350 / Math.max(1, Math.min(5, rack.puntos.length))
                height: 62
                activeFocusOnTab: true
                onActiveFocusChanged: rack.leyendo = activeFocus ? modelData : null

                Image { anchors.horizontalCenter: parent.horizontalCenter; y: 6; width: 28; height: 28; source: rack.imagen(luz.archivos[luz.modelData.como]) }

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 36
                    width: parent.width - 4
                    horizontalAlignment: Text.AlignHCenter
                    text: luz.modelData.nombre
                    color: rack.crema
                    font { family: Estilo.letra; pixelSize: 11; weight: Font.Medium; underline: luz.activeFocus }
                    elide: Text.ElideRight
                }

                MouseArea {
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: luz.arreglable ? Qt.PointingHandCursor : Qt.ArrowCursor
                    onEntered: rack.leyendo = luz.modelData
                    onExited: rack.leyendo = null
                    onClicked: if (luz.arreglable) rack.arreglar()
                }

                Keys.onSpacePressed: if (arreglable) rack.arreglar()
                Keys.onReturnPressed: if (arreglable) rack.arreglar()
                Accessible.role: arreglable ? Accessible.Button : Accessible.StaticText
                Accessible.name: modelData.nombre + ": " + modelData.texto
                Accessible.onPressAction: if (arreglable) rack.arreglar()
            }
        }
    }

    // ── La prueba de sonido ──
    FocusScope {
        id: pulsador
        x: 664; y: 318; width: 120; height: 76
        activeFocusOnTab: true
        readonly property bool probando: rack.avance !== null

        Image {
            anchors.fill: parent
            source: rack.imagen(pulsador.probando ? "probar-encendido" : "probar-apagado")
            transform: Translate { y: toque.pressed ? 1.5 : 0 }
        }
        Text {
            anchors.centerIn: parent
            anchors.verticalCenterOffset: toque.pressed ? 0 : -1.5
            text: pulsador.probando ? Estilo.t("Parar", "Stop") : Estilo.t("Probar", "Test")
            color: pulsador.probando ? "#2A1657" : "#FFFFFF"
            style: pulsador.probando ? Text.Normal : Text.Raised
            styleColor: "#2B2060"
            font { family: Estilo.letra; pixelSize: 18; weight: Font.DemiBold }
        }
        Rectangle { anchors.fill: parent; anchors.margins: 2; radius: 9; color: "transparent"; border.width: pulsador.activeFocus ? 2 : 0; border.color: Estilo.cian }
        MouseArea { id: toque; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: rack.probar() }

        Keys.onSpacePressed: rack.probar()
        Keys.onReturnPressed: rack.probar()
        Accessible.role: Accessible.Button
        Accessible.name: Estilo.t("Prueba de sonido", "Sound test")
        Accessible.onPressAction: rack.probar()
    }

    Text {
        x: 652; y: 402; width: 144
        horizontalAlignment: Text.AlignHCenter
        text: Estilo.t("PRUEBA DE SONIDO", "SOUND TEST")
        color: rack.crema
        font { family: Estilo.letra; pixelSize: 11; weight: Font.DemiBold; letterSpacing: 1 }
    }
    Text {
        x: 652; y: 418; width: 144
        horizontalAlignment: Text.AlignHCenter
        text: Estilo.t("1 minuto, en silencio", "1 minute, silent")
        color: rack.crema
        opacity: 0.85
        font { family: Estilo.letra; pixelSize: 11 }
    }

    // ── Los programas ──
    Row {
        x: 60; y: 493
        spacing: 5

        Repeater {
            model: [
                { nombre: "Ardour", detalle: Estilo.t("grabar y mezclar", "record and mix"), icono: "ardour9", programa: "ardour9" },
                { nombre: "Guitarix", detalle: Estilo.t("tu amplificador", "your amp"), icono: "gx_head", programa: "guitarix" },
                { nombre: "Andromeda", detalle: Estilo.t("FX y música 3D", "FX and 3D audio"), icono: "andromeda-estudio", programa: "andromeda-preparar" },
                { nombre: Estilo.t("Conexiones", "Patchbay"), detalle: Estilo.t("rutas de audio", "audio routing"), icono: "org.rncbc.qpwgraph", programa: "org.rncbc.qpwgraph" },
                { nombre: Estilo.t("¿No suena?", "No sound?"), detalle: Estilo.t("sigue el sonido", "follow the sound"), icono: "andromeda-suena", programa: "andromeda-suena" }
            ]
            Tecla {
                required property var modelData
                width: 140
                fondo: rack.imagen("tecla")
                nombre: modelData.nombre
                detalle: modelData.detalle
                icono: modelData.icono
                onClicked: rack.abrir(modelData.programa)
            }
        }
    }
}
