/*
    Lo que se ve en una tele: el jueguito que se juega solo, las imágenes que Steam o Lutris ya bajaron
    de un juego, o su ícono sobre una carta de ajuste.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.kirigami as Kirigami

Item {
    id: programa

    property var canal: ({})
    property real tiempo: 0
    property bool grande: false
    readonly property var arte: canal.arte || ({})
    // Lo que se pasea y lo que se mece, con el mismo reloj que las demás teles.
    readonly property real pasea: (1 - Math.cos(tiempo * Math.PI / 26)) / 2
    readonly property bool propio: canal.tipo === "propio"
    readonly property alias lienzo: previa

    function direccion(ruta) {
        return ruta ? "file://" + ruta.split("/").map(encodeURIComponent).join("/") : "";
    }

    clip: true

    // Sin señal no hay fondo: ahí va la nieve (ver pantalla.frag).
    Rectangle { anchors.fill: parent; visible: programa.canal.tipo !== "vacio"; color: "#08070d" }

    Lienzo {
        id: previa
        visible: programa.propio
        cual: programa.propio ? programa.canal.id : ""
        solo: programa.grande ? 2 : 1
        width: 240
        height: 180
        scale: programa.width / width
        transformOrigin: Item.TopLeft
        transform: Scale { yScale: (programa.height / 180) / (programa.width / 240) }
        smooth: true
    }

    // La panorámica, que se pasea despacio, con el nombre del juego encima.
    Image {
        id: heroe
        readonly property bool lista: status === Image.Ready
        visible: lista
        x: Math.min(0, programa.width - width) * programa.pasea
        source: programa.direccion(programa.arte.heroe)
        asynchronous: true
        height: parent.height
        width: lista ? height * implicitWidth / implicitHeight : height
        sourceSize.height: programa.grande ? 620 : 310
    }
    Rectangle {
        visible: heroe.lista && nombre.status === Image.Ready
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.35; color: "transparent" }
            GradientStop { position: 1.0; color: Qt.rgba(0, 0, 0, 0.62) }
        }
    }
    Image {
        id: nombre
        visible: heroe.lista && status === Image.Ready
        source: programa.arte.heroe ? programa.direccion(programa.arte.logo) : ""
        asynchronous: true
        fillMode: Image.PreserveAspectFit
        width: parent.width * 0.72
        height: parent.height * 0.42
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: parent.height * 0.09
        sourceSize.width: 640
        mipmap: true
    }

    // Sin panorámica: la portada que haya, acercándose un poquito.
    Image {
        id: portada
        readonly property bool lista: !programa.arte.heroe && status === Image.Ready
        visible: lista
        scale: 1 + 0.10 * programa.pasea
        source: programa.arte.heroe ? "" : programa.direccion(programa.arte.cabeza || programa.arte.cartel)
        asynchronous: true
        anchors.fill: parent
        fillMode: Image.PreserveAspectCrop
        verticalAlignment: Image.AlignTop
        sourceSize.width: 720
    }

    // Sin ninguna imagen: su ícono, en una carta de ajuste.
    Item {
        id: carta
        visible: !programa.propio && programa.canal.tipo !== "vacio" && !heroe.lista && !portada.lista
        anchors.fill: parent
        Repeater {
            model: ["#c9c9c9", "#c9c23f", "#3fc0c9", "#3fbf46", "#c13fc4", "#c53d36", "#3a49c4"]
            Rectangle {
                required property string modelData
                required property int index
                x: Math.floor(index * carta.width / 7)
                width: Math.ceil(carta.width / 7) + 1
                height: carta.height * 0.70
                color: modelData
            }
        }
        Rectangle { y: parent.height * 0.70; width: parent.width; height: parent.height * 0.30; color: "#14121b" }
        Row {
            y: parent.height * 0.70
            Repeater {
                model: 7
                Rectangle { required property int index; width: carta.width / 7 + 1; height: carta.height * 0.09; color: index % 2 ? "#14121b" : ["#3a49c4", "", "#c13fc4", "", "#3fc0c9", "", "#c9c9c9"][index] }
            }
        }
        Rectangle {
            id: hoja
            anchors.centerIn: parent
            anchors.verticalCenterOffset: -parent.height * 0.04
            height: parent.height * 0.62
            width: height
            radius: width / 2
            color: "#0d0b14"
            border.width: Math.max(2, width * 0.022)
            border.color: "#f4f1e8"
            Kirigami.Icon {
                anchors.centerIn: parent
                width: parent.width * 0.60
                height: width
                source: programa.canal.icono || "applications-games"
                fallback: "applications-games"
                rotation: 4 * Math.sin(programa.tiempo * 1.2)
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.815
            width: parent.width * 0.86
            horizontalAlignment: Text.AlignHCenter
            text: (programa.canal.nombre || "").toUpperCase()
            color: "#ffd98a"
            font.family: "VT323"
            font.pixelSize: Math.round(parent.height * 0.125)
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: 8
            elide: Text.ElideRight
        }
    }

    Text {
        visible: programa.canal.tipo === "vacio"
        anchors.centerIn: parent
        text: programa.canal.nombre || ""
        color: "#ffffff"
        style: Text.Outline
        styleColor: "#000000"
        font.family: "VT323"
        font.pixelSize: Math.round(parent.height * 0.17)
    }
}
