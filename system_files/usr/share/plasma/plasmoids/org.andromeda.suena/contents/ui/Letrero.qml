/*
    La pantalla de abajo: qué pasa, en palabras sencillas, y el botón que lo arregla. Cuando
    todo está encendido, ofrece probar las demás salidas una por una.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: letrero

    property var estado: ({})
    property bool listo: false                   // ya llegó la primera mirada
    property bool ocupado: false                 // arreglando
    property string aviso: ""
    property bool calma: false
    readonly property var corte: estado.corte || null
    readonly property bool probando: estado.probando !== null && estado.probando !== undefined
    readonly property bool todoBien: listo && !corte && !estado.espera
    readonly property var otras: (estado.salidas || []).filter((s) => s.id !== estado.salida || probando)
    readonly property color tono: !listo ? Estilo.textoSuave : corte ? (corte.aviso ? "#FFC860" : "#FF7E8D") : estado.espera ? "#C4B0FF" : Estilo.cian
    readonly property bool conBoton: corte !== null && corte.boton !== ""
    readonly property bool conPruebas: !conBoton && (todoBien || probando)
    readonly property var sonando: probando ? (estado.salidas || []).find((s) => s.id === estado.salida) : null

    // La última salida que se probó, si no es la de siempre: se pregunta si se oyó y se espera la respuesta.
    property var probada: null
    readonly property bool pregunta: probada !== null && (probando || todoBien)
    onSonandoChanged: {
        if (sonando) {
            probada = sonando.id !== estado.puesta ? sonando : null;
            olvido.restart();
        }
    }
    Timer { id: olvido; interval: 30000; onTriggered: letrero.probada = null }

    signal arreglar()
    signal probar(int salida)
    signal usar(int salida)

    width: 1008
    height: 164

    Image { x: -20; y: -20; width: 1048; height: 204; source: Qt.resolvedUrl("../images/letrero.png"); mipmap: true }

    // La luz del color de lo que pasa se asoma por la orilla izquierda.
    Rectangle {
        x: 9
        y: 9
        width: 260
        height: parent.height - 18
        radius: 6
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Qt.alpha(letrero.tono, 0.22) }
            GradientStop { position: 1; color: Qt.alpha(letrero.tono, 0) }
        }
        Rectangle { width: 3; height: parent.height; radius: 1.5; color: letrero.tono }
    }

    Column {
        id: dicho
        x: 34
        anchors.verticalCenter: parent.verticalCenter
        width: letrero.conBoton || letrero.conPruebas ? acciones.x - x - 30 : parent.width - 68
        spacing: 9

        Text {
            width: parent.width
            text: !letrero.listo ? Estilo.t("ESCUCHANDO…", "LISTENING…")
                : letrero.probando ? Estilo.t("PRUEBA DE SONIDO", "SOUND TEST")
                : letrero.pregunta ? Estilo.t("¿SE OYÓ?", "DID YOU HEAR IT?")
                : letrero.corte ? (letrero.corte.aviso ? Estilo.t("OJO AQUÍ", "CHECK THIS") : Estilo.t("AQUÍ SE CORTA", "IT STOPS HERE"))
                : letrero.estado.espera ? Estilo.t("TOCA ALGO", "PLAY SOMETHING")
                : Estilo.t("TODO ENCENDIDO", "ALL LIT UP")
            color: letrero.tono
            font.family: Estilo.letraTitulos
            font.pixelSize: 18
            font.weight: Font.Bold
            font.letterSpacing: 0.6
            elide: Text.ElideRight
        }

        Text {
            width: parent.width
            text: letrero.aviso !== "" ? letrero.aviso
                : !letrero.listo ? Estilo.t("Sigo el sonido desde quien lo hace hasta tus bocinas.", "Following the sound from its source to your speakers.")
                : letrero.corte ? letrero.corte.texto
                : letrero.probando ? Estilo.t("Suenan tres cuerdas: primero a la izquierda, luego a la derecha y al final las dos.", "Three plucks: first on the left, then on the right, and both at the end.")
                : letrero.pregunta ? Estilo.t("Sonaron tres cuerdas en ", "Three plucks played on ") + letrero.probada.nombre
                    + Estilo.t(". Si ahí las oíste, déjala puesta; si no, prueba otra.", ". If you heard them there, keep it; if not, try another one.")
                : letrero.estado.espera ? letrero.estado.espera
                : Estilo.t("El sonido llega hasta ", "The sound reaches ") + letrero.estado.llega
                    + Estilo.t(". Si no lo oyes, está de ahí para allá: el volumen o el botón de encendido de tus bocinas, o un cable flojo.",
                               ". If you cannot hear it, the problem is past that point: your speakers’ volume or power button, or a loose cable.")
            color: Estilo.texto
            wrapMode: Text.WordWrap
            font.family: Estilo.letra
            font.pixelSize: 16
            lineHeight: 1.16
            maximumLineCount: 5
            elide: Text.ElideRight
        }

        Boton {
            visible: letrero.pregunta
            destacado: true
            letra: 14
            texto: Estilo.t("Ahí sí: usar esta siempre", "That one: always use it")
            onClicked: {
                letrero.usar(letrero.probada.id);
                letrero.probada = null;
            }
        }
    }

    Item {
        id: acciones
        anchors { right: parent.right; rightMargin: 30; verticalCenter: parent.verticalCenter }
        width: letrero.conBoton ? Math.max(200, Math.min(340, boton.implicitWidth)) : 340
        height: letrero.conBoton ? 48 : pruebas.implicitHeight

        Boton {
            id: boton
            anchors.fill: parent
            visible: letrero.conBoton
            destacado: true
            letra: 15
            texto: letrero.ocupado ? Estilo.t("Un momento…", "One moment…") : letrero.corte ? letrero.corte.boton : ""
            opacity: letrero.ocupado ? 0.7 : 1
            onClicked: letrero.arreglar()
        }

        // Todo llega, pero no se oye: a lo mejor suena en otro lado.
        Column {
            id: pruebas
            width: parent.width
            visible: letrero.conPruebas
            spacing: 9

            Text {
                width: parent.width
                text: letrero.probando && letrero.sonando ? Estilo.t("Sonando en ", "Playing on ") + letrero.sonando.nombre
                    : letrero.otras.length > 0 ? Estilo.t("¿No lo oyes? Prueba cada salida:", "Can’t hear it? Try each output:") : Estilo.t("¿No lo oyes?", "Can’t hear it?")
                color: Estilo.textoSuave
                font.family: Estilo.letra
                font.pixelSize: 14
                elide: Text.ElideRight
            }

            Flow {
                width: parent.width
                spacing: 7
                Repeater {
                    model: (letrero.estado.salidas || []).slice(0, 4)
                    Boton {
                        required property var modelData
                        readonly property bool suya: letrero.probando && modelData.id === letrero.estado.salida
                        texto: modelData.nombre.length > 20 ? modelData.nombre.substring(0, 19) + "…" : modelData.nombre
                        icono: suya ? "audio-volume-high-symbolic" : "media-playback-start-symbolic"
                        descripcion: Estilo.t("Probar ", "Test ") + modelData.nombre
                        opacity: modelData.disponible ? 1 : 0.5
                        border.color: suya ? Estilo.cian : activeFocus ? Estilo.cian : Qt.rgba(1, 1, 1, 0.1)
                        onClicked: letrero.probar(modelData.id)
                    }
                }
            }
        }
    }
}
