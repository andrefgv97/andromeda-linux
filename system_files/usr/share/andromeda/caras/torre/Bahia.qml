/*
    Una bahía: la charola de aluminio donde se acomodan las tiras, con su placa grabada.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick

Item {
    id: bahia

    required property QtObject luz
    required property string titulo
    property string vacia: ""
    property var tiras: []
    property bool invita: false                  // traes una tira en la mano y aquí se puede dejar
    property var cabinaDe: (nombre) => null
    property var destino: null
    property int enMano: -1                      // el número de la que anda en el aire
    signal tocada(var datos)
    signal mandada(var datos)
    signal tirada(var datos)
    signal agarrada(var datos, Item tira, real x, real y)
    signal movida(Item tira, real x, real y)
    signal dejada(bool vale)

    // Se acomodan por número, sin volver a hacer las que ya estaban: así cada una se desliza a su lugar.
    onTirasChanged: {
        for (let i = modelo.count - 1; i >= 0; --i) {
            if (!tiras.some((e) => e.numero === modelo.get(i).numero)) {
                modelo.remove(i);
            }
        }
        tiras.forEach((e, i) => {
            const texto = JSON.stringify(e);
            let esta = -1;
            for (let j = i; j < modelo.count; ++j) {
                if (modelo.get(j).numero === e.numero) {
                    esta = j;
                    break;
                }
            }
            if (esta < 0) {
                modelo.insert(i, { numero: e.numero, texto: texto });
            } else {
                if (esta !== i) {
                    modelo.move(esta, i, 1);
                }
                if (modelo.get(i).texto !== texto) {
                    modelo.setProperty(i, "texto", texto);
                }
            }
        });
    }
    ListModel { id: modelo }

    Pieza { anchors.fill: parent; cual: "bahia"; luz: bahia.luz; donde: Qt.vector2d(bahia.x, bahia.y); corte: Qt.vector4d(30, 30, 30, 30); sombra: 0.3 }
    Rectangle { anchors { fill: parent; margins: 13 } color: "transparent"; radius: 3; border { width: 2; color: "#ffd27a" } visible: bahia.invita }

    Text {
        anchors { centerIn: parent; verticalCenterOffset: 6 }
        width: parent.width - 80
        horizontalAlignment: Text.AlignHCenter
        visible: modelo.count === 0
        text: bahia.vacia
        wrapMode: Text.WordWrap
        color: bahia.luz.tinta(Qt.rgba(0.70, 0.76, 0.73, 1))
        font { family: "B612"; pixelSize: 14 }
    }

    ListView {
        id: lista
        anchors { fill: parent; leftMargin: 16; rightMargin: 16; topMargin: 16; bottomMargin: 13 }
        model: modelo
        clip: true
        interactive: false
        add: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 180 } }
        displaced: Transition { NumberAnimation { properties: "y"; duration: 260; easing.type: Easing.OutCubic } }
        delegate: Tira {
            id: suya
            required property int index
            required property int numero
            required property string texto

            width: lista.width
            luz: bahia.luz
            datos: JSON.parse(texto)
            cabina: bahia.cabinaDe(datos.cabina)
            destino: bahia.destino
            donde: Qt.vector2d(bahia.x + lista.x, bahia.y + lista.y + y - lista.contentY)
            opacity: bahia.enMano === numero ? 0.22 : 1
            onTocada: bahia.tocada(datos)
            onMandada: bahia.mandada(datos)
            onTirada: bahia.tirada(datos)
            onAgarrada: (x, y) => bahia.agarrada(datos, suya, x, y)
            onMovida: (x, y) => bahia.movida(suya, x, y)
            onDejada: (vale) => bahia.dejada(vale)
        }
        WheelHandler { onWheel: (r) => lista.contentY = Math.max(0, Math.min(Math.max(0, lista.contentHeight - lista.height), lista.contentY - r.angleDelta.y * 0.6)) }
    }
    // Hay más de las que caben.
    Text { anchors { right: parent.right; rightMargin: 22; bottom: parent.bottom; bottomMargin: 0 } visible: lista.contentHeight - lista.contentY > lista.height + 20; text: "+" + Math.ceil((lista.contentHeight - lista.contentY - lista.height) / 46); color: "#ffd27a"; font { family: "B612"; pixelSize: 11; bold: true } }

    Placa { x: 16; y: -13; luz: bahia.luz; donde: Qt.vector2d(bahia.x + x, bahia.y + y); texto: bahia.titulo }
}
