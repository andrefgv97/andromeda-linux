/*
    Estación 2, «Tu look»: el tema (cada uno cambia ventanas, barra, dock, letra, fondo, carpetas
    y sonidos), cuál de sus tres fondos lleva, cuánto se mueve y si suenan su ambiente y su música.
    Todo se aplica al momento.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.andromeda.estilo

Item {
    id: paso

    property var despegue
    readonly property var estado: despegue ? despegue.estado : ({})
    readonly property var temas: estado.temas || []
    readonly property string tema: estado.tema || ""
    readonly property string fondo: estado.fondo || ""
    readonly property string animacion: estado.animacion || "auto"
    readonly property bool sinTarjeta: estado.aceleracion === "no"
    readonly property string lengua: Estilo.espanol ? "es" : "en"
    // En una pantalla chica (1366 × 768) las explicaciones le dejan su lugar a las fotos de los temas.
    readonly property bool apretado: height < 440
    // El que se está poniendo: Plasma tarda uno o dos segundos en vestirse.
    property string poniendo: ""

    // Los tres del tema puesto.
    readonly property var fondos: (temas.find((x) => x.id === (tema || "cosmico")) || { fondos: [] }).fondos || []
    readonly property var movimientos: [
        { clave: "on", nombre: Estilo.t("Siempre", "Always"),
          texto: Estilo.t("Se mueve siempre, también sin aceleración gráfica.", "Always moves, even without graphics acceleration.") },
        { clave: "auto", nombre: Estilo.t("Automático", "Automatic"),
          texto: Estilo.t("Se mueve, salvo en máquinas virtuales sin aceleración gráfica.", "Moves, except in virtual machines without graphics acceleration.") },
        { clave: "off", nombre: Estilo.t("Quieto", "Still"), texto: Estilo.t("Se queda quieto.", "Stays still.") }
    ]

    function elegirTema(cual) {
        if (cual.id === tema || poniendo !== "") {
            return;
        }
        poniendo = cual.id;
        despegue.pedir("tema", cual.id);
    }

    onTemaChanged: poniendo = ""
    Connections {
        target: paso.despegue || null
        function onAvisoChanged() {
            if (paso.despegue.aviso !== "") {
                paso.poniendo = "";
            }
        }
    }

    ColumnLayout {
        // Lo que sobra al final también gasta un espacio: ese cae fuera.
        anchors { fill: parent; bottomMargin: -spacing }
        spacing: paso.apretado ? 11 : 14

        Encabezado {
            Layout.fillWidth: true
            titulo: Estilo.t("Tu look", "Your look")
            detalle: paso.apretado ? "" : Estilo.t("Cada tema cambia ventanas, barra, letra, fondo, carpetas y sonidos. Cámbialo cuando quieras.",
                              "Each theme changes windows, bar, fonts, wallpaper, folders and sounds. Switch whenever you like.")
        }

        GridLayout {
            id: rejilla
            readonly property int filas: Math.max(1, Math.ceil(paso.temas.length / columns))
            // Lo que pide una tarjeta: su foto, de 16 a 9, y dos renglones.
            readonly property real alto: ((width - columnSpacing * (columns - 1)) / columns - 14) * 9 / 16 + 66
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.maximumHeight: filas * alto + (filas - 1) * rowSpacing
            Layout.verticalStretchFactor: 1000
            columns: paso.temas.length <= 2 ? 2 : paso.temas.length > 6 ? 4 : 3
            columnSpacing: 12
            rowSpacing: 12

            Repeater {
                model: paso.temas

                Hueco {
                    id: opcion
                    required property var modelData
                    readonly property bool elegido: paso.tema === modelData.id
                    readonly property bool espera: paso.poniendo === modelData.id
                    readonly property var letra: Estilo.vestidos[modelData.id] || ({})
                    readonly property bool chica: height < 190
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.preferredWidth: 10
                    Layout.preferredHeight: 10
                    resaltado: elegido
                    vivo: zona.containsMouse
                    activeFocusOnTab: true
                    clip: true

                    Rectangle {
                        id: vista
                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 7 }
                        height: Math.min(width * 9 / 16, opcion.height - (opcion.chica ? 35 : 62))
                        color: "#120E2E"
                        clip: true

                        // La foto es del escritorio de verdad, con ese tema puesto.
                        Image {
                            anchors.fill: parent
                            source: "file:///usr/share/plasma/look-and-feel/" + opcion.modelData.global + "/contents/previews/preview.png"
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                            smooth: true
                            mipmap: true
                        }

                        Rectangle {
                            anchors.fill: parent
                            color: opcion.espera ? Qt.rgba(0.04, 0.03, 0.12, 0.66) : "transparent"
                            border.width: 1
                            border.color: Qt.rgba(1, 1, 1, 0.14)
                            Behavior on color { ColorAnimation { duration: 160 } }

                            Text {
                                anchors.centerIn: parent
                                visible: opcion.espera
                                text: Estilo.t("Poniéndolo…", "Dressing up…")
                                color: Estilo.texto
                                font.family: Estilo.letra
                                font.pixelSize: 14
                                font.weight: Font.DemiBold
                            }
                        }

                        // La marca de elegido.
                        Rectangle {
                            visible: opcion.elegido
                            anchors { right: parent.right; top: parent.top; margins: 7 }
                            width: 24
                            height: 24
                            radius: 12
                            color: Estilo.cian
                            border.width: 2
                            border.color: Qt.rgba(1, 1, 1, 0.7)

                            Palomita {
                                anchors.centerIn: parent
                                width: 13
                                height: 13
                                color: Estilo.noche
                                grosor: 2.6
                            }
                        }
                    }

                    Column {
                        anchors { left: parent.left; right: parent.right; top: vista.bottom; leftMargin: 12; rightMargin: 12; topMargin: opcion.chica ? 4 : 7 }
                        spacing: 2

                        Text {
                            width: parent.width
                            // En una tarjeta chica no cabe el apellido: «Andromeda cósmico» es «Cósmico».
                            text: opcion.chica ? opcion.modelData.nombre[paso.lengua].replace(/^Andromeda (.)/, (todo, letra) => letra.toUpperCase())
                                               : opcion.modelData.nombre[paso.lengua]
                            color: Estilo.texto
                            font.family: opcion.modelData.letras.titulos
                            font.weight: opcion.letra.pesoTitulos || Font.Normal
                            font.pixelSize: opcion.modelData.letras.titulos === "Syncopate" ? 12 : Math.round((opcion.chica ? 14 : 15) * (opcion.letra.talla || 1))
                            elide: Text.ElideRight
                        }

                        Text {
                            width: parent.width
                            visible: !opcion.chica
                            text: opcion.modelData.descripcion[paso.lengua]
                            color: Estilo.textoSuave
                            font.family: Estilo.letra
                            font.pixelSize: 12
                            elide: Text.ElideRight
                        }
                    }

                    MouseArea {
                        id: zona
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: paso.elegirTema(opcion.modelData)
                    }

                    Keys.onSpacePressed: paso.elegirTema(modelData)
                    Keys.onReturnPressed: paso.elegirTema(modelData)
                    Accessible.role: Accessible.RadioButton
                    Accessible.name: modelData.nombre[paso.lengua] + ". " + modelData.descripcion[paso.lengua]
                    Accessible.checkable: true
                    Accessible.checked: elegido
                    Accessible.onPressAction: paso.elegirTema(modelData)
                }
            }
        }

        // Sus fondos: cada tema se acuerda del que le elijas.
        RowLayout {
            Layout.fillWidth: true
            visible: paso.fondos.length > 0
            spacing: 10

            Text {
                Layout.preferredWidth: 72
                text: Estilo.t("Fondo", "Wallpaper")
                color: Estilo.texto
                font.family: Estilo.letra
                font.pixelSize: 14
                font.weight: Font.DemiBold
            }

            Repeater {
                model: paso.fondos

                FotoFondo {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 10
                    implicitHeight: paso.apretado ? 48 : 58
                    nombre: modelData.nombre[paso.lengua]
                    vista: modelData.vista
                    elegida: paso.fondo === modelData.id
                    onTocada: {
                        if (!elegida) {
                            paso.despegue.cambiar("fondo", modelData.id);
                            paso.despegue.pedir("fondo", modelData.id);
                        }
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            visible: paso.fondos.length > 0
            spacing: 10

            Text {
                Layout.preferredWidth: 72
                text: Estilo.t("Se mueve", "Motion")
                color: Estilo.texto
                font.family: Estilo.letra
                font.pixelSize: 14
                font.weight: Font.DemiBold
            }

            Riel {
                Layout.preferredWidth: 300
                opciones: paso.movimientos
                elegida: paso.animacion
                onElegir: (clave) => {
                    paso.despegue.cambiar("animacion", clave);
                    paso.despegue.pedir("animacion", clave);
                }
            }

            Text {
                Layout.fillWidth: true
                Layout.leftMargin: 6
                opacity: paso.apretado ? 0 : 1
                Layout.maximumHeight: paso.apretado ? 1 : Number.POSITIVE_INFINITY
                text: paso.sinTarjeta
                    ? Estilo.t("Este equipo dibuja sin tarjeta gráfica: en «Automático» verás la foto. Con «Siempre» se mueve, y el procesador trabaja más.",
                               "This computer draws without a graphics card: on “Automatic” you'll see a still. “Always” makes it move, and the processor works harder.")
                    : Estilo.t("Con una ventana encima o poca batería, el fondo descansa. Si tenías una foto tuya, ahí sigue.",
                               "Under a window or on low battery, the wallpaper rests. If you had a photo of your own, it is still there.")
                color: Estilo.textoTenue
                font.family: Estilo.letra
                font.pixelSize: 12
                wrapMode: Text.WordWrap
            }
        }

        // Lo que suena con el tema: viene apagado.
        RowLayout {
            Layout.fillWidth: true
            visible: lugar.nombre !== "" || pieza.nombre !== ""
            spacing: 10

            Text {
                Layout.preferredWidth: 72
                text: Estilo.t("Suena", "Sound")
                color: Estilo.texto
                font.family: Estilo.letra
                font.pixelSize: 14
                font.weight: Font.DemiBold
            }

            Suena {
                id: lugar
                Layout.fillWidth: true
                Layout.preferredWidth: 10
                cual: "ambiente"
                tema: paso.tema
                despegue: paso.despegue
            }

            Item { implicitWidth: 18 }

            Suena {
                id: pieza
                Layout.fillWidth: true
                Layout.preferredWidth: 10
                cual: "musica"
                tema: paso.tema
                despegue: paso.despegue
            }
        }

        // Con pocos temas, lo que sobra queda abajo y no entre renglón y renglón.
        Item {
            Layout.fillHeight: true
            Layout.verticalStretchFactor: 1
        }
    }
}
