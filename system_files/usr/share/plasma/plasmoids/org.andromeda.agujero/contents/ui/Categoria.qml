/*
    Una de las cosas que se traga: su dibujo, su nombre, cuántas van hoy y su interruptor.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: categoria

    property string cual: ""
    property string nombre: ""
    property string detalle: ""
    property int hoy: 0
    property bool encendida: false
    property bool activa: true                   // con el agujero dormido no se puede cambiar
    signal cambiada(bool valor)

    Image {
        id: dibujo
        width: 38
        height: 38
        anchors.verticalCenter: parent.verticalCenter
        source: Qt.resolvedUrl("../images/tipo-" + categoria.cual + ".png")
        mipmap: true
        opacity: categoria.encendida ? 1 : 0.36
        // Lo que se va a tragar ya se inclina hacia el agujero.
        rotation: categoria.encendida ? -9 : 0
        x: categoria.encendida ? -3 : 2
        Behavior on rotation { NumberAnimation { duration: 420; easing.type: Easing.OutBack } }
        Behavior on x { NumberAnimation { duration: 420; easing.type: Easing.OutBack } }
        Behavior on opacity { NumberAnimation { duration: 260 } }
    }

    Column {
        anchors { left: parent.left; leftMargin: 48; right: cuenta.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
        spacing: 1

        Text {
            width: parent.width
            text: categoria.nombre
            color: categoria.encendida ? Estilo.texto : Qt.rgba(0.91, 0.90, 1, 0.80)
            font.family: Estilo.letra
            font.pixelSize: 14
            font.weight: Font.DemiBold
            elide: Text.ElideRight
        }
        Text {
            width: parent.width
            text: categoria.detalle
            color: Qt.rgba(0.91, 0.90, 1, 0.66)
            font.family: Estilo.letra
            font.pixelSize: 11
            elide: Text.ElideRight
        }
    }

    Text {
        id: cuenta
        anchors { right: interruptor.left; rightMargin: 10; verticalCenter: parent.verticalCenter }
        text: categoria.hoy > 0 ? Number(categoria.hoy).toLocaleString(Qt.locale(), "f", 0) : ""
        color: "#FDBFDD"
        font.family: Estilo.letra
        font.pixelSize: 13
        font.weight: Font.DemiBold
        font.features: { "tnum": 1 }
    }

    Interruptor {
        id: interruptor
        anchors { right: parent.right; verticalCenter: parent.verticalCenter }
        width: 46
        height: 26
        encendido: categoria.encendida
        ocupado: !categoria.activa
        descripcion: categoria.nombre
        onCambiado: (valor) => categoria.cambiada(valor)
    }
}
