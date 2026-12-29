/*
    La guantera: en la puerta de nogal se lee en qué modo está el equipo, y cada modo guarda ahí su botón. En el modo IA
    se abre sola y adentro está el cuadernillo de los modelos (Cartilla.qml).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: guantera

    property string titulo: ""
    property string texto: ""
    property var botones: []                     // [{texto, clave}]
    property var cuentas: null
    property bool abierta: false
    property bool calma: false
    property alias cartilla: cuaderno

    signal pulsado(string clave)
    signal cerrar()

    width: 272
    height: 276

    function imagen(nombre) {
        return Qt.resolvedUrl("../images/" + nombre + ".png");
    }

    property real abre: abierta ? 1 : 0
    Behavior on abre {
        enabled: !guantera.calma
        NumberAnimation { duration: 720; easing.type: guantera.abierta ? Easing.OutBounce : Easing.InOutQuad; easing.amplitude: 0.35 }
    }

    Cartilla {
        id: cuaderno
        x: 10
        y: 8
        visible: guantera.abre > 0.02
        cuentas: guantera.cuentas
        enabled: guantera.abre > 0.9
        opacity: Math.min(1, guantera.abre * 2)
        calma: guantera.calma
        onCerrar: guantera.cerrar()
    }

    // La puerta abatida, vista casi de canto.
    Image {
        x: 5
        y: 256
        width: 262
        height: 22
        visible: guantera.abre > 0.82
        source: guantera.imagen("guantera-abierta")
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: guantera.cerrar() }
    }

    Item {
        id: puerta
        x: 5
        y: 5
        width: 262
        height: 266
        visible: guantera.abre < 0.9
        enabled: guantera.abre < 0.1
        transform: Rotation {
            origin.x: 131
            origin.y: 264
            axis { x: 1; y: 0; z: 0 }
            angle: -96 * guantera.abre
        }

        Image { anchors.fill: parent; source: guantera.imagen("guantera-puerta"); antialiasing: true }

        // La sombra de la puerta al abatirse.
        Rectangle { anchors.fill: parent; radius: 9; color: "#0A0612"; opacity: 0.7 * guantera.abre }

        Image {
            id: placa
            x: 18
            y: 138
            width: 226
            height: 86
            source: guantera.imagen("guantera-placa")

            Column {
                anchors.centerIn: parent
                width: 176
                spacing: 3
                Escrito {
                    width: parent.width
                    horizontalAlignment: Text.AlignHCenter
                    text: guantera.titulo
                    color: "#1B1530"
                    font.pixelSize: guantera.titulo.length > 18 ? 13 : 16
                    font.weight: Font.Bold
                    wrapMode: Text.WordWrap
                    style: Text.Raised
                    styleColor: "#80FFFFFF"
                }
                Escrito {
                    width: parent.width
                    horizontalAlignment: Text.AlignHCenter
                    text: guantera.texto
                    color: "#2A2342"
                    font.pixelSize: guantera.texto.length > 70 ? 11 : 12
                    wrapMode: Text.WordWrap
                    maximumLineCount: 4
                    elide: Text.ElideRight
                    style: Text.Raised
                    styleColor: "#80FFFFFF"
                }
            }

            Accessible.role: Accessible.StaticText
            Accessible.name: guantera.titulo + ". " + guantera.texto
        }

        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 224
            spacing: 4
            Repeater {
                model: guantera.botones
                Tecla {
                    required property var modelData
                    texto: modelData.texto
                    ancho: guantera.botones.length > 1 ? 116 : 172
                    onPulsada: guantera.pulsado(modelData.clave)
                }
            }
        }
    }
}
