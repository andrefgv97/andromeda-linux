/*
    La tarjeta de los widgets. En Andromeda cósmico es de cristal violeta: un anillo translúcido
    (bisel), la tarjeta con grano y un filo de luz arriba, y su sombra. En los demás temas es del
    material de sus menús (cuero cosido, aluminio…), y `placa` pide la de metal con tornillos.
    Lo que se pone adentro ocupa el área útil, ya sin bisel ni relleno.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.ksvg as KSvg

Item {
    id: tarjeta

    default property alias contenido: area.data
    property int relleno: 16
    // Un color que tiñe la parte de arriba de la tarjeta (la de la letra va en rosa).
    property color tinte: "transparent"
    property bool placa: false

    Loader {
        anchors.fill: parent
        sourceComponent: !Estilo.vestido ? cristal : placa && Estilo.este.placa ? metal : material
    }

    Letra {}

    // Cada marco es de un solo archivo: si pasa de uno a otro, KSvg mide el borde de arriba con el tamaño del primero
    // y lo estira.
    component Marco: Item {
        id: marco

        property string pieza

        KSvg.FrameSvgItem {
            anchors.fill: parent
            anchors.margins: -38
            imagePath: Estilo.mudando ? "" : marco.pieza
            prefix: "shadow"
        }

        KSvg.FrameSvgItem {
            anchors.fill: parent
            imagePath: Estilo.mudando ? "" : marco.pieza
            // A dos tarjetas del mismo tamaño KSvg les da un solo marco, y a la segunda no le avisa que ya cambió: se
            // quedaba dibujada como si no tuviera archivo, sin el vidrio de la orilla. Quitarle y ponerle los bordes
            // la obliga a volver a verlo.
            onImagePathChanged: {
                if (imagePath !== "") {
                    enabledBorders = KSvg.FrameSvg.NoBorder;
                    enabledBorders = KSvg.FrameSvg.AllBorders;
                }
            }
        }
    }

    Component {
        id: material

        Marco {
            pieza: "widgets/background"
        }
    }

    Component {
        id: metal

        Marco {
            pieza: "widgets/andromeda-placa"
        }
    }

    Component {
        id: cristal

        Item {
            BorderImage {
                // La sombra cae por fuera de la tarjeta, sobre todo hacia abajo.
                anchors.fill: parent
                anchors.margins: -48
                source: Estilo.imagen("sombra")
                border { left: 72; top: 72; right: 72; bottom: 72 }
                horizontalTileMode: BorderImage.Stretch
                verticalTileMode: BorderImage.Stretch
            }

            BorderImage {
                anchors.fill: parent
                source: Estilo.imagen("tarjeta")
                border { left: 40; top: 40; right: 40; bottom: 40 }
                // El grano se repite en vez de estirarse.
                horizontalTileMode: BorderImage.Repeat
                verticalTileMode: BorderImage.Repeat
            }

            // La luz: más clara arriba y un poco más oscura abajo, a la altura de cada tarjeta.
            Rectangle {
                anchors.fill: parent
                anchors.margins: 6
                radius: 16
                gradient: Gradient {
                    GradientStop { position: 0; color: Qt.rgba(0.62, 0.56, 1, 0.11) }
                    GradientStop { position: 0.5; color: Qt.rgba(0.62, 0.56, 1, 0) }
                    GradientStop { position: 1; color: Qt.rgba(0, 0, 0.05, 0.14) }
                }
            }

            Rectangle {
                anchors.fill: parent
                anchors.margins: 6
                radius: 16
                visible: tarjeta.tinte.a > 0
                gradient: Gradient {
                    GradientStop { position: 0; color: tarjeta.tinte }
                    GradientStop { position: 0.4; color: Qt.rgba(tarjeta.tinte.r, tarjeta.tinte.g, tarjeta.tinte.b, 0) }
                }
            }
        }
    }

    Item {
        id: area
        anchors.fill: parent
        anchors.margins: 6 + tarjeta.relleno
    }
}
