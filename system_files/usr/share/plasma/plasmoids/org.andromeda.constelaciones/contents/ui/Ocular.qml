/*
    El ocular del telescopio: por aquí se ve viva la constelación que en el atlas está impresa.
    Dormida, sus estrellas apenas brillan; al abrir la canción se encienden conforme aparece cada
    ventana, y se unen.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo
import "figura.js" as Figura

Item {
    id: ocular

    property string cancion: ""                  // de aquí sale su figura
    property string titulo: ""
    property string pie: ""
    // [{ nombre, archivo, como }]: dormida, esperando, abriendo, puesta, falta, cerrada o suelta
    property var estrellas: []
    property bool eligiendo: false               // se puede tocar cada una para unirla o soltarla
    property bool calma: false
    readonly property real lente: width * 0.3653
    readonly property var lugares: Figura.puntos(cancion, Math.max(estrellas.length, 1))
    readonly property var unidas: estrellas.map((e, i) => i).filter((i) => estrellas[i].como !== "suelta")
    readonly property var trazos: Figura.trazos(lugares, unidas)
    readonly property var lados: Figura.lados(lugares, estrellas.map((e) => [e.nombre ? Math.min(150, 26 + Math.max(e.nombre.length * 8, (e.archivo || "").length * 6)) : 0, e.archivo ? 40 : 23]), lente)
    readonly property bool viva: estrellas.some((e) => e.como === "puesta" || e.como === "abriendo")
    signal alternar(int cual)

    implicitHeight: width

    function brilla(i) {
        return !!estrellas[i] && estrellas[i].como === "puesta";
    }

    Image {
        id: cielo
        anchors.centerIn: parent
        width: ocular.lente * 2.06
        height: width
        source: Qt.resolvedUrl("../images/cielo.png")
        sourceSize.width: 860
        mipmap: true
        opacity: ocular.viva || ocular.eligiendo ? 1 : 0.62
        Behavior on opacity { NumberAnimation { duration: 700 } }
        // El cielo gira, muy despacio, mientras la canción está abierta.
        RotationAnimation on rotation { from: 0; to: 360; duration: 900000; loops: Animation.Infinite; running: ocular.viva && !ocular.calma && ocular.visible }
    }

    Rectangle { anchors.fill: cielo; anchors.margins: 1; radius: width / 2; color: "#070B1C"; z: -1 }

    Item {
        id: centro
        x: ocular.width / 2
        y: ocular.height / 2

        Repeater {
            model: ocular.trazos

            Item {
                id: trazo
                required property var modelData
                readonly property var a: ocular.lugares[modelData[0]] || { x: 0, y: 0 }
                readonly property var b: ocular.lugares[modelData[1]] || { x: 0, y: 0 }
                readonly property real r: ocular.lente * 0.80
                readonly property real largo: Math.hypot(b.x - a.x, b.y - a.y) * r
                readonly property bool encendido: ocular.brilla(modelData[0]) && ocular.brilla(modelData[1])
                property real cuanto: encendido ? 1 : 0
                x: a.x * r
                y: a.y * r
                rotation: Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI
                transformOrigin: Item.TopLeft
                Behavior on cuanto { NumberAnimation { duration: ocular.calma ? 0 : 520; easing.type: Easing.InOutQuad } }

                Rectangle { x: 15; y: -0.5; width: Math.max(0, trazo.largo - 30); height: 1; color: "#E2BF73"; opacity: 0.34; antialiasing: true }
                Rectangle { x: 15; y: -2.5; width: Math.max(0, trazo.largo - 30) * trazo.cuanto; height: 5; radius: 2.5; color: "#7FB8FF"; opacity: 0.22; antialiasing: true }
                Rectangle { x: 15; y: -0.8; width: Math.max(0, trazo.largo - 30) * trazo.cuanto; height: 1.6; color: "#DCEBFF"; opacity: 0.9; antialiasing: true }
            }
        }

        Repeater {
            model: ocular.estrellas.length

            Item {
                id: estrella
                required property int index
                readonly property var datos: ocular.estrellas[index] || { nombre: "", archivo: "", como: "dormida" }
                readonly property var lugar: ocular.lugares[index] || { x: 0, y: 0 }
                readonly property bool suelta: datos.como === "suelta"
                readonly property bool encendida: datos.como === "puesta"
                readonly property real tamano: [124, 100, 88, 96, 80][index % 5]
                x: lugar.x * ocular.lente * 0.80
                y: lugar.y * ocular.lente * 0.80

                onEncendidaChanged: if (encendida && !ocular.calma) prende.restart()

                // Al encenderse suelta un aro de luz.
                Rectangle {
                    id: aro
                    anchors.centerIn: parent
                    width: 20
                    height: width
                    radius: width / 2
                    color: "transparent"
                    border.width: 2
                    border.color: "#CFE6FF"
                    opacity: 0
                }

                ParallelAnimation {
                    id: prende
                    NumberAnimation { target: aro; property: "width"; from: 12; to: 118; duration: 720; easing.type: Easing.OutCubic }
                    NumberAnimation { target: aro; property: "opacity"; from: 0.85; to: 0; duration: 720; easing.type: Easing.OutQuad }
                    SequentialAnimation {
                        NumberAnimation { target: luz; property: "scale"; from: 0.3; to: 1.35; duration: 220; easing.type: Easing.OutQuad }
                        NumberAnimation { target: luz; property: "scale"; to: 1; duration: 340; easing.type: Easing.InOutQuad }
                    }
                }

                Image {
                    id: luz
                    anchors.centerIn: parent
                    width: estrella.tamano
                    height: width
                    source: Qt.resolvedUrl("../images/estrella-" + ["fria", "tibia", "blanca"][estrella.index % 3] + ".png")
                    mipmap: true
                    opacity: ({ "puesta": 1, "abriendo": 0.55, "dormida": 0.50, "esperando": 0.26, "suelta": 0.30, "cerrada": 0.26, "falta": 0.16 })[estrella.datos.como] || 0.5
                    Behavior on opacity { NumberAnimation { duration: ocular.calma ? 0 : 420 } }
                    // Mientras su ventana llega, late.
                    SequentialAnimation on scale {
                        running: estrella.datos.como === "abriendo" && !ocular.calma
                        loops: Animation.Infinite
                        alwaysRunToEnd: true
                        NumberAnimation { to: 0.62; duration: 480; easing.type: Easing.InOutSine }
                        NumberAnimation { to: 1; duration: 480; easing.type: Easing.InOutSine }
                    }
                }

                // Su letra griega, como las nombró Bayer en 1603, y de quién es.
                Column {
                    id: rotulo
                    visible: estrella.datos.nombre !== ""
                    readonly property real borde: Math.abs(estrella.y + y + height / 2) + height / 2
                    readonly property real tope: Math.sqrt(Math.max(400, Math.pow(ocular.lente - 8, 2) - borde * borde))
                    x: Math.max(-tope - estrella.x, Math.min(tope - estrella.x - width, -width / 2))
                    y: ocular.lados[estrella.index] < 0 ? -height - 12 : 12
                    spacing: -3

                    Row {
                        anchors.horizontalCenter: parent.horizontalCenter
                        spacing: 5
                        Text { text: Figura.GRIEGAS[estrella.index % 24]; color: quien.color; style: Text.Outline; styleColor: "#B0050818"; font.family: "Nimbus Roman"; font.italic: true; font.pixelSize: 17; anchors.baseline: quien.baseline }
                        Text {
                            id: quien
                            width: Math.min(implicitWidth, 150)
                            elide: Text.ElideRight
                            text: estrella.datos.nombre
                            color: estrella.datos.como === "falta" ? "#FF9C8A" : estrella.encendida || estrella.datos.como === "dormida" ? "#F8EED6" : "#B9AE93"
                            style: Text.Outline
                            styleColor: "#B0050818"
                            font.family: "IM FELL English"
                            font.italic: true
                            font.pixelSize: 18
                        }
                    }
                    Text {
                        visible: text !== ""
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: Math.min(implicitWidth, 140)
                        elide: Text.ElideMiddle
                        text: estrella.datos.como === "falta" ? Estilo.t("no abrió", "did not open") : estrella.datos.archivo
                        color: "#C9B98F"
                        style: Text.Outline
                        styleColor: "#B0050818"
                        font.family: "IM FELL English"
                        font.italic: true
                        font.pixelSize: 14
                    }
                }

                Rectangle { anchors.centerIn: parent; width: 44; height: 44; radius: 22; color: "transparent"; border.width: 2; border.color: "#CFE6FF"; visible: estrella.activeFocus || ocular.eligiendo && toque.containsMouse; opacity: estrella.activeFocus ? 1 : 0.6 }
                activeFocusOnTab: ocular.eligiendo
                MouseArea { id: toque; anchors.centerIn: parent; width: 60; height: 60; enabled: ocular.eligiendo; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ocular.alternar(estrella.index) }
                Keys.onSpacePressed: if (ocular.eligiendo) ocular.alternar(index)
                Keys.onReturnPressed: if (ocular.eligiendo) ocular.alternar(index)
                Accessible.role: ocular.eligiendo ? Accessible.CheckBox : Accessible.StaticText
                Accessible.checked: !suelta
                Accessible.name: datos.nombre + (datos.archivo ? ", " + datos.archivo : "")
                Accessible.onPressAction: ocular.alternar(index)
            }
        }
    }

    Image { anchors.centerIn: parent; width: ocular.lente * 2.05; height: width; source: Qt.resolvedUrl("../images/vidrio.png"); mipmap: true }
    Image { anchors.fill: parent; source: Qt.resolvedUrl("../images/ocular.png"); mipmap: true }

    Arco { x: parent.width / 2; y: parent.height / 2; radio: ocular.width * 0.4150; talla: Math.round(ocular.width * 0.050); texto: ocular.titulo; aire: 3 }
    Arco { x: parent.width / 2; y: parent.height / 2; radio: ocular.width * 0.4140; talla: Math.round(ocular.width * 0.036); texto: ocular.pie; abajo: true; aire: 1.4 }
}
