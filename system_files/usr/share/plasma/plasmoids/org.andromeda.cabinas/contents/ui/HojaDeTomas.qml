/*
    La hoja de tomas, como la de los estudios: lo que se intentó en cada una, con su foto. Tu
    carpeta no se toca hasta que circulas la buena con el lápiz rojo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Shapes
import org.andromeda.estilo

Item {
    id: hoja

    property var lista: []                       // las tomas, como las da «andromeda cabina tomas --json»
    property string titulo: ""
    property bool abierta: false                 // la cabina está trabajando
    property bool ocupada: false
    property bool calma: false
    property var tuyos: []                       // lo que también cambiaste tú: se anota en rojo, para que lo revises
    property bool alRegresar: false              // salió al dejar la carpeta como estaba, no al elegir
    property int mirada: 0
    property int circulando: 0                   // la que se está circulando en este momento
    readonly property var esta: lista.find((x) => x.numero === mirada) || lista.find((x) => x.elegida) || lista[lista.length - 1] || null
    readonly property var buena: lista.find((x) => x.elegida) || null
    onMiradaChanged: archivos.positionViewAtBeginning()
    signal elegir(int numero)
    signal otra()
    signal borrar(int numero)
    signal regresar()
    signal abrir(string ruta)
    signal cerrar()

    readonly property color tinta: "#1E2A2C"
    readonly property color impreso: "#2F6B57"       // lo que ya venía en el papel
    readonly property color lapiz: "#C71A1F"
    readonly property string maquina: "Nimbus Mono PS"
    readonly property string imprenta: "Young Serif"

    width: 820
    height: 623

    function empezar() {
        mirada = 0;
        tuyos = [];
        circulando = 0;
        tomas.positionViewAtEnd();
    }

    function cuantos(n, uno, varios) {
        return n + " " + (n === 1 ? uno : varios);
    }

    component Impreso: Text {
        color: hoja.impreso
        font.family: hoja.imprenta
        font.pixelSize: 13
    }

    component Tecleado: Text {
        textFormat: Text.PlainText
        color: hoja.tinta
        font.family: hoja.maquina
        font.pixelSize: 14
        font.weight: Font.Bold
    }

    // Un recuadro impreso en la hoja, que se llena de tinta al apretarlo.
    component Casilla: Item {
        id: casilla
        property string texto: ""
        property bool llena: false
        property color tono: hoja.impreso
        signal clicked()
        implicitWidth: letrero.implicitWidth + 30
        implicitHeight: 38
        opacity: enabled ? 1 : 0.38
        activeFocusOnTab: enabled

        Rectangle {
            anchors.fill: parent
            radius: 5
            color: casilla.llena ? Qt.darker(casilla.tono, dedo.pressed ? 1.25 : dedo.containsMouse ? 0.92 : 1) : Qt.rgba(casilla.tono.r, casilla.tono.g, casilla.tono.b, dedo.pressed ? 0.24 : dedo.containsMouse ? 0.13 : 0)
            border.width: 1.6
            border.color: casilla.tono
        }

        Rectangle { anchors.fill: parent; anchors.margins: -3; radius: 8; color: "transparent"; border.width: 2; border.color: "#1D6FA8"; visible: casilla.activeFocus }

        Text {
            id: letrero
            anchors.centerIn: parent
            text: casilla.texto
            color: casilla.llena ? "#F3F6E6" : casilla.tono
            font.family: hoja.imprenta
            font.pixelSize: 14
        }

        MouseArea { id: dedo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: casilla.clicked() }
        Keys.onReturnPressed: clicked()
        Keys.onSpacePressed: clicked()
        Accessible.role: Accessible.Button
        Accessible.name: texto
        Accessible.onPressAction: clicked()
    }

    // Cuánto de una lista se está viendo: una raya impresa en el margen.
    component Raya: Rectangle {
        required property ListView de
        x: de.x + de.width - 1
        y: de.y + de.visibleArea.yPosition * de.height
        width: 3
        height: de.visibleArea.heightRatio * de.height
        radius: 1.5
        color: hoja.impreso
        opacity: 0.55
        visible: de.visible && de.visibleArea.heightRatio < 1
    }

    BorderImage {
        anchors.fill: parent
        anchors.margins: -44
        source: Estilo.imagen("sombra")
        border { left: 72; top: 72; right: 72; bottom: 72 }
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/hoja.png")
        mipmap: true
    }

    // Que un clic en el papel no llegue a lo de atrás.
    MouseArea { anchors.fill: parent }

    // ── El encabezado ──
    Impreso { x: 54; y: 24; text: Estilo.t("Hoja de tomas", "Take sheet"); font.pixelSize: 25 }
    Impreso { id: deQuien; anchors { right: parent.right; rightMargin: 34 } y: 24; text: Estilo.t("Cabina", "Booth") }
    Tecleado { anchors { right: parent.right; rightMargin: 34 } y: 40; width: 300; horizontalAlignment: Text.AlignRight; text: hoja.titulo; font.pixelSize: 16; elide: Text.ElideRight }
    Rectangle { x: 54; y: 64; width: parent.width - 88; height: 2; color: hoja.impreso }
    Rectangle { x: 54; y: 68; width: parent.width - 88; height: 0.8; color: hoja.impreso }

    Impreso { x: 62; y: 76; text: Estilo.t("Toma", "Take") }
    Impreso { x: 254; y: 76; text: Estilo.t("Qué tiene de distinto", "What is different") }
    Impreso { x: 536; y: 76; text: hoja.esta ? Estilo.t("Qué hizo en la toma ", "What it did in take ") + hoja.esta.numero : "" }
    Rectangle { x: 54; y: 98; width: parent.width - 88; height: 0.8; color: hoja.impreso; opacity: 0.8 }
    Rectangle { x: 520; y: 70; width: 0.8; height: 448; color: hoja.impreso; opacity: 0.8 }

    // ── Las tomas ──
    ListView {
        id: tomas
        x: 54
        y: 99
        width: 462
        height: 418
        clip: true
        // Solo cuántas: así, cuando algo cambia en una, la lista no brinca al principio.
        model: hoja.lista.length
        onCountChanged: Qt.callLater(positionViewAtEnd)
        boundsBehavior: Flickable.StopAtBounds

        delegate: Item {
            id: fila
            required property int index
            readonly property var modelData: hoja.lista[index] || { numero: 0, nota: "", foto: "", cambios: 0, faltan: 0, de: 0, actual: false, elegida: false }
            readonly property bool mirada: !!hoja.esta && hoja.esta.numero === modelData.numero
            readonly property real giro: [-1.8, 1.3, -0.7, 2.1][modelData.numero % 4]
            width: tomas.width
            height: 104
            activeFocusOnTab: true

            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 0.8; color: hoja.impreso; opacity: 0.42 }

            // La que se está viendo, con marcatextos.
            Rectangle {
                visible: fila.mirada
                x: 192
                y: 11
                width: parent.width - 200
                height: 78
                radius: 4
                rotation: -0.35
                color: "#F2DE5E"
                opacity: 0.5
            }

            Tecleado {
                id: numero
                x: 0
                width: 64
                y: 30
                horizontalAlignment: Text.AlignHCenter
                text: fila.modelData.numero
                font.pixelSize: 34
            }

            // El círculo: se traza al elegirla y ahí se queda.
            Image {
                id: circulo
                anchors { horizontalCenter: numero.horizontalCenter; horizontalCenterOffset: 1; verticalCenter: numero.verticalCenter }
                width: 66
                height: 57
                source: Qt.resolvedUrl("../images/circulo.png")
                visible: fila.modelData.elegida && hoja.circulando !== fila.modelData.numero
                mipmap: true
            }

            Shape {
                id: vuelta
                property real avance: 0
                anchors.fill: circulo
                visible: hoja.circulando === fila.modelData.numero
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: hoja.lapiz
                    strokeWidth: 2.8
                    fillColor: "transparent"
                    capStyle: ShapePath.RoundCap
                    trim.end: vuelta.avance
                    PathPolyline {
                        // La misma vuelta con la que se dibujó la imagen (assets/ventanas/generar.py).
                        path: Array.from({ length: 90 }, (_, i) => {
                            const f = i / 89, a = -2.35 + 2 * Math.PI * 1.09 * f;
                            return Qt.point((110 + (88 + 9 * f) * Math.cos(a) + 3 * Math.sin(2 * a)) * 0.3, (95 + (68 + 7 * f) * Math.sin(a) + 3 * Math.cos(3 * a)) * 0.3);
                        })
                    }
                }
                NumberAnimation on avance {
                    from: 0
                    to: 1
                    duration: hoja.calma ? 1 : 520
                    easing.type: Easing.InOutQuad
                    running: hoja.circulando === fila.modelData.numero
                    onFinished: hoja.circulando = 0
                }
            }

            // La foto, pegada con cinta.
            Item {
                x: 72
                y: 14
                width: 110
                height: 76
                rotation: fila.giro

                Rectangle { anchors.fill: parent; anchors.topMargin: 3; anchors.bottomMargin: -3; radius: 2; antialiasing: true; color: Qt.rgba(0.08, 0.12, 0.10, 0.28) }
                Rectangle {
                    anchors.fill: parent
                    radius: 1.5
                    antialiasing: true
                    gradient: Gradient {
                        GradientStop { position: 0; color: "#FFFEF8" }
                        GradientStop { position: 1; color: "#E8E6D8" }
                    }
                }
                Rectangle {
                    anchors.fill: parent
                    anchors.margins: 5
                    color: "#1B1740"
                    antialiasing: true
                    Image {
                        anchors.fill: parent
                        source: fila.modelData.foto === "" ? "" : "file://" + fila.modelData.foto + "?" + (fila.modelData.termino || 0)
                        sourceSize.width: 320
                        fillMode: Image.PreserveAspectCrop
                        asynchronous: true
                        mipmap: true
                        antialiasing: true
                    }
                    Text {
                        visible: fila.modelData.foto === ""
                        anchors.centerIn: parent
                        width: parent.width - 8
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        text: Estilo.t("sin revelar", "not developed")
                        color: Qt.rgba(1, 1, 1, 0.5)
                        font.family: hoja.maquina
                        font.pixelSize: 11
                    }
                    Rectangle {
                        anchors.fill: parent
                        antialiasing: true
                        gradient: Gradient {
                            orientation: Gradient.Horizontal
                            GradientStop { position: 0.15; color: Qt.rgba(1, 1, 1, 0.16) }
                            GradientStop { position: 0.5; color: Qt.rgba(1, 1, 1, 0) }
                        }
                    }
                }
                Image { source: Qt.resolvedUrl("../images/cinta.png"); width: 48; height: 15; anchors.horizontalCenter: parent.horizontalCenter; y: -8; rotation: -fila.giro * 2.5; mipmap: true; antialiasing: true }
            }

            Tecleado {
                x: 200
                y: 17
                width: parent.width - 214
                text: fila.modelData.nota !== "" ? fila.modelData.nota : fila.modelData.actual && hoja.abierta ? Estilo.t("En eso está…", "Working on it…") : Estilo.t("El agente no dejó nota.", "The agent left no note.")
                opacity: fila.modelData.nota !== "" ? 1 : 0.62
                wrapMode: Text.Wrap
                maximumLineCount: 3
                elide: Text.ElideRight
                lineHeight: 1.02
            }

            Row {
                x: 200
                y: 72
                spacing: 6
                Rectangle { visible: fila.modelData.actual && hoja.abierta; width: 8; height: 8; radius: 4; anchors.verticalCenter: parent.verticalCenter; color: hoja.lapiz }
                Impreso {
                    text: hoja.cuantos(fila.modelData.cambios, Estilo.t("cambio", "change"), Estilo.t("cambios", "changes"))
                          + (fila.modelData.elegida ? Estilo.t(" · ya está en tu carpeta", " · already in your folder") : fila.modelData.actual && hoja.abierta ? Estilo.t(" · grabando", " · recording") : "")
                          + (fila.modelData.de > 0 ? Estilo.t(" · sale de la ", " · from take ") + fila.modelData.de : "")
                    font.pixelSize: 12
                }
            }

            Rectangle { anchors.fill: parent; anchors.margins: 3; radius: 6; color: "transparent"; border.width: 2; border.color: "#1D6FA8"; visible: fila.activeFocus }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: hoja.mirada = fila.modelData.numero }
            Keys.onReturnPressed: hoja.mirada = modelData.numero
            Keys.onSpacePressed: hoja.mirada = modelData.numero
            Accessible.role: Accessible.RadioButton
            Accessible.checked: mirada
            Accessible.name: Estilo.t("Toma ", "Take ") + modelData.numero + ". " + modelData.nota
            Accessible.onPressAction: hoja.mirada = modelData.numero
        }
    }

    Raya { de: tomas }

    // ── Lo que hizo en la que estás viendo ──
    ListView {
        id: archivos
        x: 536
        y: 106
        width: hoja.width - 536 - 30
        height: hoja.tuyos.length > 0 ? 236 : 404
        clip: true
        spacing: 1
        model: hoja.esta ? hoja.esta.archivos.length : 0
        boundsBehavior: Flickable.StopAtBounds

        delegate: Item {
            id: archivo
            required property int index
            readonly property var modelData: (hoja.esta && hoja.esta.archivos[index]) || { que: "", ruta: "", aqui: "" }
            readonly property var marca: ({ "nuevo": ["+", "#1E6B3A"], "cambiado": ["~", "#8A5A00"], "borrado": ["−", hoja.lapiz] })[modelData.que] || ["·", hoja.tinta]
            readonly property bool seAbre: modelData.aqui !== ""
            width: archivos.width - 6
            height: ruta.implicitHeight + 7
            activeFocusOnTab: seAbre

            Rectangle { anchors.fill: parent; radius: 3; color: hoja.impreso; opacity: sobre.containsMouse || archivo.activeFocus ? 0.12 : 0 }
            Tecleado { x: 2; y: 2; width: 14; horizontalAlignment: Text.AlignHCenter; text: archivo.marca[0]; color: archivo.marca[1]; font.pixelSize: 16 }
            Tecleado {
                id: ruta
                x: 20
                y: 3
                width: parent.width - 22
                text: archivo.modelData.ruta
                font.pixelSize: 13
                font.strikeout: archivo.modelData.que === "borrado"
                font.underline: archivo.seAbre && (sobre.containsMouse || archivo.activeFocus)
                wrapMode: Text.WrapAnywhere
                maximumLineCount: 2
                elide: Text.ElideRight
            }
            MouseArea { id: sobre; anchors.fill: parent; hoverEnabled: true; enabled: archivo.seAbre; cursorShape: Qt.PointingHandCursor; onClicked: hoja.abrir(archivo.modelData.aqui) }
            Keys.onReturnPressed: hoja.abrir(modelData.aqui)
            Accessible.role: seAbre ? Accessible.Button : Accessible.StaticText
            Accessible.name: modelData.ruta
            Accessible.onPressAction: hoja.abrir(modelData.aqui)
        }
    }

    Raya { de: archivos }

    Tecleado {
        visible: !!hoja.esta && hoja.esta.archivos.length === 0
        x: 540
        y: 112
        width: archivos.width - 8
        text: Estilo.t("Nada todavía.", "Nothing yet.")
        opacity: 0.6
        font.pixelSize: 13
    }

    // Lo que también cambiaste tú, anotado en rojo.
    Column {
        visible: hoja.tuyos.length > 0
        x: 536
        y: 352
        width: archivos.width
        spacing: 3
        Tecleado {
            width: parent.width
            bottomPadding: 3
            color: hoja.lapiz
            font.pixelSize: 12
            wrapMode: Text.Wrap
            text: hoja.alRegresar ? Estilo.t("Esto lo cambiaste tú después, así que se queda como está. Cómo estaba antes quedó en la papelera:", "You changed these afterwards, so they stay as they are. How they were before is in the trash:")
                                  : Estilo.t("Tú también cambiaste esto. Lo tuyo se quedó, y lo de la toma va junto:", "You changed these too. Yours stayed, and the take's is next to it:")
        }
        Repeater {
            model: hoja.tuyos.slice(0, 4)
            Tecleado {
                id: tuyo
                required property var modelData
                width: parent.width
                text: modelData.junto ? modelData.junto : modelData.junto === "" ? modelData.ruta + Estilo.t(" (la toma lo borraba)", " (the take deleted it)") : modelData.ruta
                font.pixelSize: 12
                font.underline: encima.containsMouse || activeFocus
                elide: Text.ElideMiddle
                activeFocusOnTab: true
                MouseArea { id: encima; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: hoja.abrir(tuyo.modelData.completa) }
                Keys.onReturnPressed: hoja.abrir(modelData.completa)
                Accessible.role: Accessible.Button
                Accessible.name: text
                Accessible.onPressAction: hoja.abrir(modelData.completa)
            }
        }
        Tecleado { visible: hoja.tuyos.length > 4; text: "… " + (hoja.tuyos.length - 4) + Estilo.t(" más", " more"); font.pixelSize: 12 }
    }

    // ── Al pie ──
    Rectangle { x: 54; y: 518; width: parent.width - 88; height: 2; color: hoja.impreso }

    Impreso {
        x: 54
        y: 528
        width: 600
        text: hoja.buena ? Estilo.t("La toma " + hoja.buena.numero + " está en tu carpeta. Puedes circular otra cuando quieras.", "Take " + hoja.buena.numero + " is in your folder. You can circle another one whenever you like.")
                         : Estilo.t("Tu carpeta no se toca hasta que circulas una.", "Your folder is not touched until you circle one.")
        elide: Text.ElideRight
    }

    Row {
        x: 54
        y: 556
        spacing: 10
        Casilla { texto: Estilo.t("Cerrar la hoja", "Close the sheet"); onClicked: hoja.cerrar() }
        Casilla {
            visible: !!hoja.esta && !(hoja.esta.actual && hoja.abierta)
            enabled: !hoja.ocupada
            tono: hoja.lapiz
            texto: Estilo.t("Tirar la ", "Bin take ") + (hoja.esta ? hoja.esta.numero : "")
            onClicked: hoja.borrar(hoja.esta.numero)
        }
        Casilla { visible: !!hoja.buena; enabled: !hoja.ocupada; texto: Estilo.t("Dejar mi carpeta como estaba", "Put my folder back"); onClicked: hoja.regresar() }
    }

    Row {
        anchors { right: parent.right; rightMargin: 34 }
        y: 556
        spacing: 10
        Casilla { enabled: !hoja.ocupada; texto: Estilo.t("Otra toma", "Another take"); onClicked: hoja.otra() }
        Casilla {
            visible: !!hoja.esta
            enabled: !hoja.ocupada && hoja.esta !== null && hoja.esta.faltan > 0
            llena: true
            texto: !hoja.esta ? "" : hoja.esta.elegida ? (hoja.esta.faltan > 0 ? Estilo.t("Pasar lo nuevo", "Bring over what is new") : Estilo.t("Ya la tienes", "You have it"))
                                                       : Estilo.t("Quedarme con la ", "Keep take ") + hoja.esta.numero
            onClicked: hoja.elegir(hoja.esta.numero)
        }
    }
}
