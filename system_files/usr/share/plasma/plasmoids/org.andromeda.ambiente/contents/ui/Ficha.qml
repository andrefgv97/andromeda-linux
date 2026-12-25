/*
    La ficha de cada pieza, como en un museo: qué es, cómo se llama, su interruptor y las flechas para poner la de
    otro tema.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.andromeda.estilo

ColumnLayout {
    id: ficha

    property string titulo: ""
    property var datos: ({})                     // lo que dice el servicio de esta pieza
    property bool ocupado: false

    readonly property var lista: datos.lista || []
    readonly property int lugar: lista.findIndex((x) => x[0] === datos.tema)

    signal encender(bool valor)
    signal otra(string tema)

    spacing: 0

    function pasar(cuanto) {
        if (lista.length > 0) {
            otra(lista[(Math.max(0, lugar) + cuanto + lista.length) % lista.length][0]);
        }
    }

    RowLayout {
        Layout.fillWidth: true
        Layout.preferredHeight: 24
        spacing: 2

        Etiqueta {
            Layout.fillWidth: true
            text: ficha.titulo
        }

        Repeater {
            model: [-1, 1]

            Item {
                id: flecha
                required property int modelData
                implicitWidth: 26
                implicitHeight: 24
                visible: ficha.lista.length > 1
                activeFocusOnTab: true

                Rectangle {
                    anchors.fill: parent
                    radius: 7
                    color: zona.pressed ? Estilo.velo(0.20) : zona.containsMouse ? Estilo.velo(0.12) : "transparent"
                    border.width: flecha.activeFocus ? 2 : 0
                    border.color: Estilo.cian
                }

                // Una punta de flecha: dos trazos.
                Repeater {
                    model: [-1, 1]

                    Rectangle {
                        required property int modelData
                        width: 8
                        height: 2
                        radius: 1
                        antialiasing: true
                        color: zona.containsMouse || flecha.activeFocus ? Estilo.texto : Estilo.textoSuave
                        x: 9
                        y: 11 + modelData * 2.5
                        rotation: -45 * modelData * flecha.modelData
                    }
                }

                MouseArea {
                    id: zona
                    anchors.fill: parent
                    anchors.margins: -3
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: ficha.pasar(flecha.modelData)
                }

                Keys.onReturnPressed: ficha.pasar(modelData)
                Keys.onSpacePressed: ficha.pasar(modelData)
                Accessible.role: Accessible.Button
                Accessible.name: modelData < 0 ? Estilo.t("Anterior", "Previous") : Estilo.t("Siguiente", "Next")
                Accessible.description: ficha.titulo
                Accessible.onPressAction: ficha.pasar(modelData)
            }
        }
    }

    Text {
        Layout.fillWidth: true
        Layout.preferredHeight: 42
        text: ficha.datos.nombre || ""
        color: Estilo.texto
        style: Estilo.grabado(color)
        styleColor: Estilo.este.relieve || "transparent"
        wrapMode: Text.WordWrap
        maximumLineCount: 2
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
        lineHeight: 0.96
        font.family: Estilo.letraTitulos
        font.weight: Estilo.este.pesoTitulos || Font.Normal
        font.pixelSize: Math.round((Estilo.letraTitulos === "Syncopate" ? 12 : 17) * (Estilo.este.talla || 1))
    }

    RowLayout {
        Layout.fillWidth: true
        Layout.topMargin: 4
        spacing: 10

        Interruptor {
            encendido: ficha.datos.encendido === true
            ocupado: ficha.ocupado
            descripcion: ficha.titulo + (ficha.datos.nombre ? ": " + ficha.datos.nombre : "")
            onCambiado: (valor) => ficha.encender(valor)
        }

        Text {
            Layout.fillWidth: true
            readonly property string cuanto: ficha.datos.encendido ? ficha.datos.volumen + " %" : Estilo.t("en silencio", "silent")
            text: cuanto + (ficha.datos.de ? Estilo.t(" · siempre este", " · always this one") : "")
            color: Estilo.textoSuave
            elide: Text.ElideRight
            font.family: Estilo.letra
            font.pixelSize: 13
        }
    }
}
