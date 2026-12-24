/*
    La ficha de la cara que miras: cómo se llama, qué es, qué cambia al entrar y el Cubo desdoblado.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Effects

Item {
    id: ficha

    property real u: 1
    property var cara: null
    property int lugar: 0
    property var caras: []
    property var retratos: null
    property bool pensando: false
    property bool quieto: false
    property string aviso: ""
    readonly property color luz: cara ? cara.luz : "#8b5cf6"
    signal entrar()
    signal personalizar()
    signal ver(int i)

    height: columna.height

    onLugarChanged: if (!quieto) llega.restart()
    onPensandoChanged: if (!pensando && !quieto) llega.restart()
    SequentialAnimation {
        id: llega
        ParallelAnimation {
            NumberAnimation { target: escrito; property: "opacity"; from: 0; to: 1; duration: 380; easing.type: Easing.OutCubic }
            NumberAnimation { target: escrito; property: "sube"; from: 16; to: 0; duration: 460; easing.type: Easing.OutCubic }
        }
    }

    Column {
        id: columna
        width: parent.width
        spacing: 30 * ficha.u

        Item {
            id: escrito
            property real sube: 0
            width: parent.width
            height: texto.height
            transform: Translate { y: escrito.sube * ficha.u }

            Column {
                id: texto
                width: parent.width
                spacing: 16 * ficha.u

                Text {
                    width: parent.width
                    text: ficha.pensando ? "…" : ficha.cara ? ficha.cara.nombre : ""
                    textFormat: Text.PlainText
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    fontSizeMode: Text.HorizontalFit
                    minimumPixelSize: 24
                    color: "#ffffff"
                    font {
                        family: ficha.cara ? ficha.cara.letra : "Tomorrow"
                        pixelSize: Math.round(94 * ficha.u * (ficha.cara ? ficha.cara.tam : 1))
                        bold: ficha.cara !== null && ["escritorio", "torre", ""].includes(ficha.cara.id)
                        italic: ficha.cara !== null && ficha.cara.id === "fantasma"
                    }
                    layer.enabled: true
                    layer.effect: MultiEffect { shadowEnabled: true; shadowColor: ficha.luz; shadowBlur: 1; blurMax: 48; shadowOpacity: 0.9; shadowScale: 1.0; autoPaddingEnabled: true }
                }
                Text {
                    width: parent.width
                    text: ficha.pensando ? efecto.t("El Cubo está pensando.", "The Cube is thinking.") : ficha.cara ? ficha.cara.lema : ""
                    textFormat: Text.PlainText
                    wrapMode: Text.WordWrap
                    lineHeight: 1.3
                    color: "#e2dbf6"
                    style: Text.Raised
                    styleColor: Qt.rgba(0.02, 0.01, 0.06, 0.8)
                    font { family: "Tomorrow"; pixelSize: Math.max(15, Math.round(22 * ficha.u)) }
                }
                Flow {
                    width: parent.width
                    spacing: 26 * ficha.u
                    visible: !ficha.pensando
                    Repeater {
                        model: ficha.cara ? ficha.cara.efectos : []
                        Row {
                            required property var modelData
                            spacing: 9 * ficha.u
                            Icono { anchors.verticalCenter: parent.verticalCenter; width: Math.max(17, 21 * ficha.u); height: width; cual: modelData[0]; color: Qt.tint("#ffffff", Qt.alpha(ficha.luz, 0.62)) }
                            Text { anchors.verticalCenter: parent.verticalCenter; text: modelData[1]; textFormat: Text.PlainText; color: "#c5bce2"; font { family: "Tomorrow"; pixelSize: Math.max(13, Math.round(16.5 * ficha.u)) } }
                        }
                    }
                }
            }
        }

        Row {
            spacing: 18 * ficha.u
            Tecla {
                u: ficha.u
                implicitHeight: Math.max(46, 60 * ficha.u)
                implicitWidth: (ficha.cara && ficha.cara.vacia ? 206 : 176) * ficha.u
                principal: true
                texto: ficha.cara && ficha.cara.vacia ? efecto.t("Estrenarla", "Make it yours") : efecto.t("Entrar", "Enter")
                color: ficha.luz
                onTocada: ficha.entrar()
            }
            Tecla {
                u: ficha.u
                implicitHeight: Math.max(46, 60 * ficha.u)
                visible: !ficha.cara || !ficha.cara.vacia
                icono: "pincel"
                texto: efecto.t("Personalizar", "Customize")
                color: ficha.luz
                onTocada: ficha.personalizar()
            }
        }
        Text {
            visible: text !== ""
            text: ficha.aviso
            textFormat: Text.PlainText
            color: "#ffd9a0"
            font { family: "Tomorrow"; pixelSize: Math.max(14, Math.round(17 * ficha.u)) }
        }

        Desdoblado {
            u: ficha.u
            caras: ficha.caras
            retratos: ficha.retratos
            mirada: ficha.lugar
            onTocada: (i) => ficha.ver(i)
        }
    }
}
