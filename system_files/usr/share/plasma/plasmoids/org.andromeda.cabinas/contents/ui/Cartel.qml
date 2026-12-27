/*
    El cartel: lo que un agente te pide cuando levanta la mano, escrito con plumón en un pedazo de caja y pegado
    por dentro del vidrio, como los músicos que se comunican así con quien los graba. Las respuestas son tiritas
    para arrancar; si hace falta escribir, hay una tira de papel. De lejos, solo se ve la mano.

    La usan la ventana de Cabinas y la torre de control del Cubo, encima de la pantalla de la cabina.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: cartel

    property var mano: null                      // «mano», de lo que publica la cabina
    property bool grande: true
    property bool escondido: false               // con el control en la mano, la pantalla es tuya
    property bool calma: false
    readonly property bool puesto: mano !== null && !escondido
    readonly property color plumon: "#17120F"
    readonly property color rojo: "#A60F33"
    property var decia: ({ numero: 0, pregunta: "", opciones: [], pantalla: false, delicada: false })       // para irse con lo que tenía escrito
    readonly property bool enSuPantalla: decia.pantalla || decia.delicada
    // En tiritas, si caben una junto a otra; si no, en lista.
    readonly property bool caben: decia.opciones.reduce((suma, o) => suma + regla.advanceWidth(o) + 33, 0) <= (enSuPantalla ? 180 : 402)
    property int arrancada: -1
    signal contestado(string texto)
    signal ahoraNo()
    signal control()

    onManoChanged: {
        if (mano !== null) {
            if (mano.numero !== decia.numero) {
                escrito.clear();
            }
            decia = mano;
        }
        arrancada = -1;
    }

    // Lo que hiciste, cuando la tirita ya cayó. Si no llegó a la cabina, la tirita vuelve a su lugar.
    function arrancar(cual, hacer) {
        if (arrancada >= 0 || mano === null) {
            return;
        }
        arrancada = cual;
        cayo.hacer = hacer;
        cayo.restart();
        regresa.restart();
    }
    function escribir() {
        if (escrito.text.trim() && mano !== null) {
            contestado(escrito.text);
        }
    }
    FontMetrics { id: regla; font { family: "Permanent Marker"; pixelSize: 17 } }
    Timer { id: cayo; property var hacer: null; interval: cartel.calma ? 1 : 230; onTriggered: hacer() }
    Timer { id: regresa; interval: 5000; onTriggered: cartel.arrancada = -1 }

    component Plumon: Text {
        textFormat: Text.PlainText
        color: cartel.plumon
        font.family: "Permanent Marker"
    }

    // Una respuesta, colgando de sus piquetes.
    component Tirita: Item {
        id: tirita
        required property int cual
        required property string texto
        property color tinta: cartel.plumon
        property int letra: 17
        readonly property bool ida: cartel.arrancada === cual
        signal elegida()

        width: Math.max(74, letrero.implicitWidth + 30)
        height: 48
        activeFocusOnTab: true
        z: tocada.containsMouse ? 1 : 0

        BorderImage {
            x: -8
            y: -28
            width: (parent.width + 16) * 2
            height: 174
            scale: 0.5
            transformOrigin: Item.TopLeft
            source: Qt.resolvedUrl("../images/tirita.png")
            border { left: 46; right: 46; top: 0; bottom: 0 }
        }
        Plumon {
            id: letrero
            anchors { centerIn: parent; verticalCenterOffset: -3 }
            text: tirita.texto
            color: tirita.tinta
            font.pixelSize: tirita.letra
        }
        Rectangle { anchors { fill: parent; leftMargin: 3; rightMargin: 3; topMargin: 4; bottomMargin: 6 } visible: tirita.activeFocus; radius: 5; color: "transparent"; border { width: 2.5; color: "#1D4FD8" } }

        // Al pasar por encima se dobla hacia ti; al apretarla se arranca.
        transform: [
            Rotation {
                origin { x: tirita.width / 2; y: 0 }
                axis { x: 1; y: 0; z: 0 }
                angle: tirita.ida || !tocada.containsMouse || cartel.calma ? 0 : tocada.pressed ? 24 : 14
                Behavior on angle { NumberAnimation { duration: 90 } }
            },
            Rotation { origin { x: 0; y: 0 } angle: tirita.ida ? 16 : 0; Behavior on angle { enabled: !cartel.calma; NumberAnimation { duration: 230; easing.type: Easing.InQuad } } },
            Translate { y: tirita.ida ? 92 : 0; Behavior on y { enabled: !cartel.calma; NumberAnimation { duration: 230; easing.type: Easing.InQuad } } }
        ]
        opacity: ida ? 0 : 1
        Behavior on opacity { enabled: !cartel.calma; NumberAnimation { duration: 230; easing.type: Easing.InCubic } }

        MouseArea { id: tocada; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: cartel.arrancar(tirita.cual, () => tirita.elegida()) }
        Keys.onReturnPressed: cartel.arrancar(cual, () => elegida())
        Keys.onSpacePressed: cartel.arrancar(cual, () => elegida())
        Accessible.role: Accessible.Button
        Accessible.name: texto
        Accessible.onPressAction: cartel.arrancar(cual, () => elegida())
    }

    Item {
        id: hoja
        readonly property real cabe: Math.min(cartel.grande ? 1 : 0.92, (cartel.width - 8) / width, (cartel.height - 8) / height)

        x: (parent.width - width) / 2
        y: (parent.height - height) / 2
        width: cartel.grande ? 588 : 172
        height: cuerpo.height + (cartel.grande ? 34 : 0)
        scale: cabe
        rotation: cartel.grande ? -0.7 : -5
        visible: baja.y < cartel.height
        enabled: cartel.puesto && cartel.grande      // ya abajo, ni las teclas lo alcanzan
        transform: Translate {
            id: baja
            y: cartel.puesto ? 0 : cartel.height + 4
            Behavior on y { enabled: !cartel.calma; NumberAnimation { duration: 340; easing { type: cartel.puesto ? Easing.OutBack : Easing.InCubic; overshoot: 0.8 } } }
        }

        // De lejos se mueve un poco, para que lo veas de reojo.
        SequentialAnimation on rotation {
            running: !cartel.grande && cartel.puesto && !cartel.calma && cartel.visible
            loops: Animation.Infinite
            NumberAnimation { to: 4; duration: 420; easing.type: Easing.InOutSine }
            NumberAnimation { to: -5; duration: 420; easing.type: Easing.InOutSine }
            NumberAnimation { to: 4; duration: 420; easing.type: Easing.InOutSine }
            NumberAnimation { to: -5; duration: 420; easing.type: Easing.InOutSine }
            PauseAnimation { duration: 2600 }
        }

        // Que un clic en el cartón no llegue a la cabina.
        MouseArea { anchors.fill: parent; enabled: cartel.grande; hoverEnabled: enabled }

        Item {
            id: cuerpo
            width: parent.width
            height: cartel.grande ? Math.max(148, dice.y + dice.height + 44) : 136

            BorderImage {
                width: parent.width * 2
                height: parent.height * 2
                scale: 0.5
                transformOrigin: Item.TopLeft
                source: Qt.resolvedUrl("../images/carton.png")
                border { left: 60; right: 60; top: 100; bottom: 100 }
                horizontalTileMode: BorderImage.Repeat
                verticalTileMode: BorderImage.Repeat
            }

            Image {
                x: cartel.grande ? 26 : (parent.width - width) / 2
                y: cartel.grande ? 20 : 15
                width: cartel.grande ? 100 : 106
                height: width
                source: Qt.resolvedUrl("../images/mano.png")
                mipmap: true
            }

            Column {
                id: dice
                x: 134
                y: 30
                width: parent.width - x - 44
                spacing: 9
                visible: cartel.grande

                Plumon {
                    readonly property int largo: text.length
                    width: parent.width
                    text: cartel.decia.pregunta
                    wrapMode: Text.Wrap
                    lineHeight: 0.96
                    font.pixelSize: largo < 45 ? 27 : largo < 100 ? 22 : largo < 200 ? 18 : 15
                }

                // Las que no caben en una tirita van en lista, con su cuadrito.
                Column {
                    width: parent.width
                    spacing: 3
                    visible: !cartel.caben
                    Repeater {
                        model: cartel.caben ? [] : cartel.decia.opciones
                        Item {
                            id: opcion
                            required property int index
                            required property string modelData
                            readonly property bool marcada: cartel.arrancada === index
                            width: parent.width
                            height: Math.max(28, suya.implicitHeight + 6)
                            activeFocusOnTab: true
                            function elegir() { cartel.arrancar(index, () => cartel.contestado(modelData)); }

                            Rectangle { x: 1; y: 6; width: 16; height: 16; rotation: [2, -3, 1.5, -1][opcion.index % 4]; antialiasing: true; radius: 2; color: "transparent"; border { width: 2.6; color: cartel.plumon } }
                            Plumon { x: 1; y: -4; text: "✓"; visible: opcion.marcada || dedo.containsMouse; opacity: opcion.marcada ? 1 : 0.45; color: cartel.rojo; font { family: "Kalam"; pixelSize: 26; bold: true } }
                            Plumon { id: suya; x: 28; y: 3; width: parent.width - x; text: opcion.modelData; wrapMode: Text.Wrap; font { pixelSize: 16; underline: dedo.containsMouse } }
                            Rectangle { anchors { fill: parent; margins: -2 } visible: opcion.activeFocus; radius: 5; color: "transparent"; border { width: 2.5; color: "#1D4FD8" } }
                            MouseArea { id: dedo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: opcion.elegir() }
                            Keys.onReturnPressed: elegir()
                            Keys.onSpacePressed: elegir()
                            Accessible.role: Accessible.Button
                            Accessible.name: modelData
                            Accessible.onPressAction: elegir()
                        }
                    }
                }

                // Lo que conviene saber antes de hacerle caso, a lápiz.
                Text {
                    width: parent.width
                    visible: text !== ""
                    text: cartel.decia.pantalla ? Estilo.t("Mientras tengas el control, el agente no ve la pantalla. Si entras a una cuenta, la sesión se queda en esta cabina y él podrá usarla.",
                                                           "While you have control, the agent cannot see the screen. If you sign in to an account, the session stays in this booth and the agent will be able to use it.")
                          : cartel.decia.delicada ? Estilo.t("Las contraseñas y los códigos no van aquí: toma el control y escríbelos en su pantalla.", "Passwords and codes do not go here: take control and type them on its screen.") : ""
                    wrapMode: Text.WordWrap
                    lineHeight: 0.92
                    color: "#3B2716"
                    font { family: "Kalam"; pixelSize: 15 }
                }

                Item {
                    width: parent.width
                    height: 40
                    visible: !cartel.decia.pantalla

                    BorderImage {
                        x: -7
                        y: -6
                        width: (parent.width + 14) * 2
                        height: 104
                        scale: 0.5
                        transformOrigin: Item.TopLeft
                        source: Qt.resolvedUrl("../images/papelito.png")
                        border { left: 30; right: 60; top: 0; bottom: 0 }
                    }
                    TextInput {
                        id: escrito
                        anchors { left: parent.left; right: mandar.left; top: parent.top; bottom: parent.bottom; leftMargin: 12; rightMargin: 10 }
                        verticalAlignment: TextInput.AlignVCenter
                        maximumLength: 2000
                        clip: true
                        selectByMouse: true
                        activeFocusOnTab: true
                        color: "#1D3A7A"
                        selectionColor: "#8FB4FF"
                        selectedTextColor: "#0D1B3D"
                        font { family: "Kalam"; pixelSize: 19 }
                        onAccepted: cartel.escribir()
                        // Esc deja de escribir; no cierra la ventana ni te saca de la torre.
                        Keys.onShortcutOverride: (e) => e.accepted = e.key === Qt.Key_Escape
                        Keys.onEscapePressed: focus = false
                        Accessible.name: Estilo.t("Tu respuesta", "Your answer")
                        Accessible.description: cartel.decia.pregunta
                        Text { anchors.fill: parent; verticalAlignment: Text.AlignVCenter; visible: escrito.text === ""; text: cartel.decia.opciones.length ? Estilo.t("U otra cosa…", "Or something else…") : Estilo.t("Tu respuesta…", "Your answer…"); color: Qt.rgba(0.11, 0.23, 0.48, 0.5); font: escrito.font }
                    }
                    Plumon {
                        id: mandar
                        readonly property bool puede: escrito.text.trim() !== ""
                        anchors { right: parent.right; rightMargin: 20; verticalCenter: parent.verticalCenter }
                        text: Estilo.t("Contestar", "Answer")
                        color: puede ? cartel.rojo : Qt.rgba(0.09, 0.07, 0.06, 0.42)
                        font { pixelSize: 15; underline: mandando.containsMouse && puede }
                        enabled: puede
                        activeFocusOnTab: true
                        Rectangle { anchors { fill: parent; margins: -5 } visible: mandar.activeFocus; radius: 5; color: "transparent"; border { width: 2; color: "#1D4FD8" } }
                        MouseArea { id: mandando; anchors { fill: parent; margins: -9 } hoverEnabled: true; enabled: mandar.puede; cursorShape: Qt.PointingHandCursor; onClicked: cartel.escribir() }
                        Keys.onReturnPressed: cartel.escribir()
                        Keys.onSpacePressed: cartel.escribir()
                        Accessible.role: Accessible.Button
                        Accessible.name: text
                        Accessible.onPressAction: cartel.escribir()
                    }
                }
            }
        }

        // Lo que se puede arrancar.
        Row {
            anchors { top: cuerpo.bottom; topMargin: -15; left: parent.left; leftMargin: 40 }
            spacing: 3
            visible: cartel.grande

            Repeater {
                model: cartel.decia.pantalla || !cartel.caben ? [] : cartel.decia.opciones
                Tirita { required property int index; required property string modelData; cual: index; texto: modelData; onElegida: cartel.contestado(modelData) }
            }
            Tirita { cual: 10; visible: cartel.enSuPantalla; texto: Estilo.t("Tomar el control", "Take control"); tinta: cartel.rojo; letra: 19; onElegida: cartel.control() }
        }
        Tirita {
            anchors { top: cuerpo.bottom; topMargin: -15; right: parent.right; rightMargin: 40 }
            visible: cartel.grande
            cual: 11
            texto: Estilo.t("Ahora no", "Not now")
            letra: 14
            onElegida: cartel.ahoraNo()
        }

        // La cinta que lo sostiene, del otro lado del vidrio.
        Repeater {
            model: cartel.grande ? [[-22, 8, -38], [512, 4, 34]] : [[42, -8, 3]]
            Image { required property var modelData; x: modelData[0]; y: modelData[1]; width: 98; height: 30; rotation: modelData[2]; source: Qt.resolvedUrl("../images/cinta.png"); opacity: 0.86; mipmap: true }
        }
    }

    Accessible.role: Accessible.AlertMessage
    Accessible.name: puesto ? Estilo.t("Levantó la mano: ", "Raised its hand: ") + decia.pregunta : ""
}
