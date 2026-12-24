/*
    Estación 2, «Tu look»: el tema (cada uno cambia ventanas, barra, dock, letra, fondo, carpetas
    y sonidos) y, en Andromeda cósmico, qué fondo lleva y cuánto se mueve. Todo se aplica al
    momento, con «andromeda tema».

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
    readonly property string lengua: Estilo.espanol ? "es" : "en"
    // El que se está poniendo: Plasma tarda uno o dos segundos en vestirse.
    property string poniendo: ""

    readonly property var fondos: [
        { clave: "org.andromeda.cosmos", nombre: Estilo.t("Galaxia", "Galaxy") },
        { clave: "org.andromeda.lluvia", nombre: Estilo.t("Lluvia de notas", "Notes rain") }
    ]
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
        anchors.fill: parent
        spacing: 14

        Encabezado {
            Layout.fillWidth: true
            titulo: Estilo.t("Tu look", "Your look")
            detalle: Estilo.t("Cada tema cambia ventanas, barra, letra, fondo, carpetas y sonidos. Cámbialo cuando quieras.",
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
                        height: Math.min(width * 9 / 16, opcion.height - (opcion.height < 190 ? 40 : 62))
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
                        anchors { left: parent.left; right: parent.right; top: vista.bottom; leftMargin: 12; rightMargin: 12; topMargin: 7 }
                        spacing: 2

                        Text {
                            width: parent.width
                            text: opcion.modelData.nombre[paso.lengua]
                            color: Estilo.texto
                            font.family: opcion.modelData.letras.titulos
                            font.weight: opcion.letra.pesoTitulos || Font.Normal
                            font.pixelSize: opcion.modelData.letras.titulos === "Syncopate" ? 12 : Math.round(15 * (opcion.letra.talla || 1))
                            // Un nombre largo pasa a otro renglón donde no va la descripción.
                            wrapMode: Text.WordWrap
                            maximumLineCount: opcion.height >= 190 ? 1 : 2
                            lineHeight: 0.96
                            elide: Text.ElideRight
                        }

                        Text {
                            width: parent.width
                            visible: opcion.height >= 190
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

        // Lo que se puede elegir del fondo: solo en Andromeda cósmico, que es el que gira solo.
        RowLayout {
            Layout.fillWidth: true
            visible: paso.tema === "cosmico" || paso.tema === ""
            spacing: 12

            Text {
                text: Estilo.t("Fondo", "Wallpaper")
                color: Estilo.texto
                font.family: Estilo.letra
                font.pixelSize: 14
                font.weight: Font.DemiBold
            }

            Riel {
                Layout.fillWidth: true
                Layout.preferredWidth: 240
                opciones: paso.fondos
                elegida: paso.fondo
                onElegir: (clave) => {
                    paso.despegue.cambiar("fondo", clave);
                    paso.despegue.pedir("fondo", clave === "org.andromeda.lluvia" ? "lluvia" : "galaxia");
                }
            }

            Text {
                Layout.leftMargin: 6
                text: Estilo.t("Se mueve", "Motion")
                color: Estilo.texto
                font.family: Estilo.letra
                font.pixelSize: 14
                font.weight: Font.DemiBold
            }

            Riel {
                Layout.fillWidth: true
                Layout.preferredWidth: 300
                opciones: paso.movimientos
                elegida: paso.animacion
                onElegir: (clave) => {
                    paso.despegue.cambiar("animacion", clave);
                    paso.despegue.pedir("animacion", clave);
                }
            }
        }

        Text {
            Layout.fillWidth: true
            text: paso.tema === "cosmico" || paso.tema === ""
                ? Estilo.t("Con una ventana encima o poca batería, el fondo siempre se pausa.", "Under a window or on low battery, the wallpaper always pauses.")
                : Estilo.t("Si tenías una foto tuya de fondo, ahí sigue. Las apps abiertas estrenan la letra al volver a abrirlas.",
                           "If you had your own photo as wallpaper, it is still there. Open apps pick up the new fonts when you reopen them.")
            color: Estilo.textoTenue
            font.family: Estilo.letra
            font.pixelSize: 12
            wrapMode: Text.WordWrap
        }

        // Con pocos temas, lo que sobra queda abajo y no entre renglón y renglón.
        Item {
            Layout.fillHeight: true
            Layout.verticalStretchFactor: 1
        }
    }
}
