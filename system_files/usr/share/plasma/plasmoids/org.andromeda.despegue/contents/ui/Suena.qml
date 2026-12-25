/*
    El ambiente o la música del tema, para encenderlo aquí mismo: su iconito de la barra, cómo se llama y su
    interruptor. Lo usan «Tu look» y las novedades.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.andromeda.estilo

RowLayout {
    id: suena

    property string cual: "ambiente"             // o «musica»
    property var despegue
    property string tema: ""                     // el que está puesto (o por ponerse)

    readonly property var suyo: (despegue && despegue.estado.suena || {})[cual] || ({})
    readonly property bool encendido: suyo.encendido === true
    readonly property string titulo: cual === "musica" ? Estilo.t("Música", "Music") : Estilo.t("Ambiente", "Ambience")
    readonly property string nombre: {
        const cual = suyo.de || tema || suyo.tema;
        const este = (suyo.lista || []).find((x) => x[0] === cual);
        return este ? este[1] : suyo.nombre || "";
    }

    visible: nombre !== ""
    spacing: 9

    Item {
        implicitWidth: 34
        implicitHeight: 34

        Repeater {
            model: ["no", "si"]

            Image {
                required property string modelData
                anchors.fill: parent
                source: "file:///usr/share/plasma/plasmoids/org.andromeda.ambiente/contents/images/barra-" + (suena.cual === "musica" ? "cajita" : "caracol") + "-" + modelData + ".webp"
                mipmap: true
                opacity: (modelData === "si") === suena.encendido ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 260 } }
            }
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 0

        Text {
            Layout.fillWidth: true
            text: suena.titulo
            color: Estilo.textoSuave
            font.family: Estilo.letra
            font.pixelSize: 12
            elide: Text.ElideRight
        }

        Text {
            Layout.fillWidth: true
            text: suena.nombre
            color: Estilo.texto
            font.family: Estilo.letra
            font.pixelSize: 14
            font.weight: Font.DemiBold
            elide: Text.ElideRight
        }
    }

    Interruptor {
        encendido: suena.encendido
        descripcion: suena.titulo + ": " + suena.nombre
        onCambiado: (valor) => {
            const nuevo = Object.assign({}, suena.despegue.estado.suena);
            nuevo[suena.cual] = Object.assign({}, suena.suyo, { encendido: valor });
            suena.despegue.cambiar("suena", nuevo);
            suena.despegue.pedir(suena.cual, valor ? "on" : "off");
        }
    }
}
