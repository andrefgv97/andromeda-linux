/*
    El reporte escrito en la hoja: los datos del archivo, cada hallazgo con sus pruebas, el
    consejo y, si se pide, el paso a paso o lo que explique una IA local. Nunca dice «seguro».

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Hoja {
    id: expediente

    property var informe: null
    property bool calma: false
    property bool pasos: false
    property bool explicando: false
    // Lo que el instalador dice de sí mismo, y cómo se instalaría de verdad.
    readonly property var paquete: informe && informe.paquete ? informe.paquete : ({})
    readonly property var despues: informe && informe.si_lo_usas && informe.si_lo_usas.orden ? informe.si_lo_usas : null
    readonly property var cuando: ({ "antes-de-todo": Estilo.t("Antes de todo", "Before everything"), "antes": Estilo.t("Antes de instalarse", "Before installing"),
                                     "despues": Estilo.t("Después de instalarse", "After installing"), "antes-de-quitar": Estilo.t("Antes de quitarlo", "Before removing it"),
                                     "al-quitar": Estilo.t("Al quitarlo", "When removing it") })
    readonly property var colores: ({ "peligroso": "#B00F2C", "sospechoso": "#A85607", "dato": "#4A4170" })
    signal foto(string archivo)

    onInformeChanged: copiar.hecho = false

    function sellar() {
        sello.caer();
    }

    Flickable {
        id: rollo
        anchors.fill: parent
        contentHeight: columna.height
        clip: true
        boundsBehavior: Flickable.StopAtBounds

        Column {
            id: columna
            width: rollo.width - 8
            spacing: 11

            Item {
                width: parent.width
                height: Math.max(cabeza.height, 96)

                Column {
                    id: cabeza
                    width: parent.width - 268
                    spacing: 3

                    Text {
                        width: parent.width
                        text: expediente.informe ? expediente.informe.archivo : ""
                        textFormat: Text.PlainText
                        color: expediente.tinta
                        font.family: expediente.maquina
                        font.pixelSize: 20
                        font.weight: Font.Bold
                        wrapMode: Text.WrapAnywhere
                        maximumLineCount: 2
                        elide: Text.ElideRight
                    }

                    Text {
                        width: parent.width
                        text: expediente.informe ? Estilo.t("Expediente ", "File no. ") + expediente.informe.id + "\n"
                                                   + Estilo.t("Huella ", "Hash ") + expediente.informe.sha256.substring(0, 24) + "…" : ""
                        color: expediente.tintaSuave
                        font.family: expediente.maquina
                        font.pixelSize: 12
                        font.weight: Font.Bold
                        lineHeight: 1.2
                    }
                }

                Sello {
                    id: sello
                    anchors.right: parent.right
                    anchors.rightMargin: 4
                    y: 17
                    height: 66
                    veredicto: expediente.informe ? expediente.informe.veredicto : ""
                    frase: expediente.informe ? expediente.informe.frase : ""
                    calma: expediente.calma
                }
            }

            Text {
                readonly property var partes: [[expediente.paquete.nombre, expediente.paquete.version].filter(Boolean).join(" "), expediente.paquete.resumen, expediente.paquete.de].filter(Boolean)
                visible: partes.length > 0
                width: parent.width
                text: Estilo.t("Dice que es: ", "It says it is: ") + partes.filter((x, i) => partes.indexOf(x) === i).join(" · ")
                textFormat: Text.PlainText
                color: expediente.tintaSuave
                font.family: expediente.maquina
                font.pixelSize: 13
                font.weight: Font.Bold
                wrapMode: Text.Wrap
                maximumLineCount: 3
                elide: Text.ElideRight
            }

            // La raya de la máquina de escribir.
            Text {
                width: parent.width
                text: "- ".repeat(120)
                color: expediente.tintaSuave
                font.family: expediente.maquina
                font.pixelSize: 12
                elide: Text.ElideNone
                clip: true
            }

            Repeater {
                model: expediente.informe && !expediente.pasos ? expediente.informe.hallazgos : []

                Row {
                    id: hallazgo
                    required property var modelData
                    width: columna.width
                    spacing: 10

                    Text {
                        width: 16
                        text: ({ "peligroso": "✗", "sospechoso": "?", "dato": "·" })[hallazgo.modelData.nivel] || "·"
                        color: expediente.colores[hallazgo.modelData.nivel] || expediente.tinta
                        horizontalAlignment: Text.AlignHCenter
                        font.family: expediente.maquina
                        font.pixelSize: 18
                        font.weight: Font.Bold
                    }

                    Column {
                        width: parent.width - 26
                        spacing: 2

                        Text {
                            width: parent.width
                            text: hallazgo.modelData.texto
                            textFormat: Text.PlainText
                            color: hallazgo.modelData.nivel === "dato" ? expediente.tintaSuave : expediente.tinta
                            font.family: expediente.maquina
                            font.pixelSize: 14
                            font.weight: Font.Bold
                            wrapMode: Text.Wrap
                            lineHeight: 1.08
                        }

                        Text {
                            width: parent.width
                            visible: text !== ""
                            text: hallazgo.modelData.pruebas.slice(0, 4).join("\n")
                                  + (hallazgo.modelData.pruebas.length > 4 ? "\n… " + (hallazgo.modelData.pruebas.length - 4) + Estilo.t(" más", " more") : "")
                            textFormat: Text.PlainText
                            color: Qt.rgba(0.165, 0.13, 0.27, 0.9)
                            font.family: expediente.maquina
                            font.pixelSize: 12
                            wrapMode: Text.WrapAnywhere
                        }
                    }
                }
            }

            Text {
                visible: !!expediente.informe && !expediente.pasos && expediente.informe.hallazgos.length === 0
                width: parent.width
                text: Estilo.t("No tocó las trampas ni buscó internet.", "It did not touch the traps or look for the internet.")
                color: expediente.tinta
                font.family: expediente.maquina
                font.pixelSize: 14
                font.weight: Font.Bold
                wrapMode: Text.Wrap
            }

            // Subrayado a mano: lo que conviene hacer.
            Item {
                visible: !expediente.pasos
                width: parent.width
                height: consejo.height + 8

                Text {
                    id: consejo
                    width: parent.width
                    text: expediente.informe ? expediente.informe.consejo : ""
                    color: expediente.tinta
                    font.family: expediente.maquina
                    font.pixelSize: 14
                    font.weight: Font.Bold
                    font.italic: true
                    wrapMode: Text.Wrap
                    lineHeight: 1.08
                }

                Rectangle {
                    anchors.bottom: parent.bottom
                    width: Math.min(parent.width, consejo.contentWidth)
                    height: 2
                    radius: 1
                    rotation: -0.25
                    color: expediente.informe ? expediente.colores[expediente.informe.veredicto] || "#1D5E86" : "transparent"
                    opacity: 0.55
                }
            }

            // Si aun así lo quiere: cómo ponerlo sin meterlo en el sistema.
            Column {
                visible: !expediente.pasos && !!expediente.despues
                width: parent.width
                spacing: 5

                Text {
                    width: parent.width
                    text: expediente.despues ? expediente.despues.texto : ""
                    color: expediente.tintaSuave
                    font.family: expediente.maquina
                    font.pixelSize: 13
                    font.weight: Font.Bold
                    wrapMode: Text.Wrap
                }

                Rectangle {
                    width: parent.width
                    height: orden.height + 16
                    radius: 3
                    color: Qt.rgba(0.165, 0.13, 0.27, 0.08)
                    border.width: 1
                    border.color: Qt.rgba(0.165, 0.13, 0.27, 0.22)

                    TextEdit {
                        id: orden
                        x: 10
                        y: 8
                        width: parent.width - copiar.width - 26
                        text: expediente.despues ? expediente.despues.orden : ""
                        textFormat: TextEdit.PlainText
                        readOnly: true
                        selectByMouse: true
                        color: expediente.tinta
                        selectionColor: "#C9BEF5"
                        selectedTextColor: expediente.tinta
                        font.family: expediente.maquina
                        font.pixelSize: 12
                        wrapMode: TextEdit.Wrap
                    }

                    Text {
                        id: copiar
                        property bool hecho: false
                        anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                        text: hecho ? Estilo.t("copiado", "copied") : Estilo.t("copiar", "copy")
                        color: "#1D5E86"
                        font.family: expediente.maquina
                        font.pixelSize: 12
                        font.weight: Font.Bold
                        font.underline: !hecho || activeFocus
                        activeFocusOnTab: true
                        Accessible.role: Accessible.Button
                        Accessible.name: text
                        Accessible.onPressAction: copiarlo()
                        Keys.onReturnPressed: copiarlo()

                        function copiarlo() {
                            orden.selectAll();
                            orden.copy();
                            orden.deselect();
                            hecho = true;
                        }

                        MouseArea {
                            anchors.fill: parent
                            anchors.margins: -10
                            cursorShape: Qt.PointingHandCursor
                            onClicked: copiar.copiarlo()
                        }
                    }
                }
            }

            // La nota de la IA, en un papelito aparte: ella explica, las reglas deciden.
            Rectangle {
                visible: !expediente.pasos && (expediente.explicando || !!(expediente.informe && expediente.informe.explicacion))
                width: parent.width
                height: nota.height + 22
                radius: 2
                rotation: 0.3
                gradient: Gradient {
                    GradientStop { position: 0; color: "#D9EEF4" }
                    GradientStop { position: 1; color: "#BFDDE8" }
                }

                Column {
                    id: nota
                    x: 14
                    y: 10
                    width: parent.width - 28
                    spacing: 4

                    Text {
                        width: parent.width
                        text: expediente.explicando ? Estilo.t("La IA de tu equipo está leyendo el reporte…", "The AI on your computer is reading the report…")
                                                    : expediente.informe && expediente.informe.explicacion ? expediente.informe.explicacion.texto : ""
                        textFormat: Text.PlainText
                        color: "#16324A"
                        font.family: Estilo.letra
                        font.pixelSize: 14
                        font.weight: Font.Medium
                        wrapMode: Text.Wrap
                        lineHeight: 1.15
                    }

                    Text {
                        visible: !expediente.explicando
                        text: expediente.informe && expediente.informe.explicacion
                              ? expediente.informe.explicacion.modelo + Estilo.t(", en tu equipo. Puede equivocarse; el sello lo pusieron las reglas.",
                                                                                 ", on your computer. It can be wrong; the rules put the stamp.") : ""
                        textFormat: Text.PlainText
                        color: Qt.rgba(0.09, 0.2, 0.29, 0.75)
                        font.family: Estilo.letra
                        font.pixelSize: 11
                    }
                }
            }

            Row {
                id: fotos
                visible: !expediente.pasos && !!expediente.informe && expediente.informe.fotos.length > 0
                spacing: 16
                topPadding: 4

                Repeater {
                    model: expediente.informe ? expediente.informe.fotos.slice(0, 4) : []

                    Polaroid {
                        required property var modelData
                        required property int index
                        archivo: modelData.archivo
                        pie: Estilo.t("foto ", "picture ") + (index + 1)
                        rotation: [-2.4, 1.6, -0.8, 2.2][index]
                        onElegida: expediente.foto(modelData.archivo)
                    }
                }
            }

            // Los guiones del paquete, tal cual: es lo que correría como administrador.
            Repeater {
                model: expediente.pasos ? expediente.paquete.guiones || [] : []

                Column {
                    id: guion
                    required property var modelData
                    width: columna.width
                    spacing: 4

                    Text {
                        width: parent.width
                        text: (expediente.cuando[guion.modelData.cuando] || guion.modelData.cuando) + Estilo.t(", como administrador:", ", as administrator:")
                        textFormat: Text.PlainText
                        color: expediente.tinta
                        font.family: expediente.maquina
                        font.pixelSize: 13
                        font.weight: Font.Bold
                        wrapMode: Text.Wrap
                    }

                    Rectangle {
                        width: parent.width
                        height: renglones.height + 16
                        radius: 3
                        color: Qt.rgba(0.165, 0.13, 0.27, 0.08)
                        border.width: 1
                        border.color: Qt.rgba(0.165, 0.13, 0.27, 0.22)

                        Text {
                            id: renglones
                            x: 10
                            y: 8
                            width: parent.width - 20
                            text: guion.modelData.texto.trim()
                            textFormat: Text.PlainText
                            color: expediente.tinta
                            font.family: expediente.maquina
                            font.pixelSize: 12
                            wrapMode: Text.WrapAnywhere
                            maximumLineCount: 40
                            elide: Text.ElideRight
                        }
                    }
                }
            }

            Repeater {
                model: expediente.informe && expediente.pasos ? expediente.informe.linea : []

                Row {
                    id: renglon
                    required property var modelData
                    width: columna.width
                    spacing: 12

                    Text {
                        width: 44
                        horizontalAlignment: Text.AlignRight
                        text: Estilo.minutos(renglon.modelData.hora - expediente.informe.linea[0].hora)
                        color: expediente.tintaSuave
                        font.family: expediente.maquina
                        font.pixelSize: 12
                        font.weight: Font.Bold
                    }

                    Text {
                        width: parent.width - 56
                        text: renglon.modelData.texto
                        textFormat: Text.PlainText
                        color: expediente.tinta
                        font.family: expediente.maquina
                        font.pixelSize: 13
                        font.weight: Font.Bold
                        wrapMode: Text.WrapAnywhere
                    }
                }
            }
        }
    }

    // Cuánto falta por leer.
    Rectangle {
        visible: rollo.contentHeight > rollo.height + 4
        anchors.right: rollo.right
        y: rollo.y + rollo.height * rollo.visibleArea.yPosition
        width: 3
        height: rollo.height * rollo.visibleArea.heightRatio
        radius: 2
        color: expediente.tintaSuave
        opacity: 0.5
    }

    function desde_arriba() {
        rollo.contentY = 0;
    }
}
