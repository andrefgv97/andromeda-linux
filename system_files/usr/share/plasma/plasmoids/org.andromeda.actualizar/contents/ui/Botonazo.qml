/*
    El botón de «Actualizar ahora»: un aro de latón y una tapa de esmalte que baja al apretarla.
    Mientras se trabaja se queda abajo y se va encendiendo de izquierda a derecha con el avance.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Templates as T
import org.andromeda.estilo

T.AbstractButton {
    id: boton

    property bool prendido: false                // hay algo que hacer: la tapa brilla
    property bool abajo: false                   // trabajando: no se puede volver a apretar
    property real lleno: 1                       // cuánto de la tapa está encendido, de 0 a 1
    property bool girando: false
    property bool calma: false

    width: 390
    height: 84
    enabled: !abajo
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()
    Accessible.name: text

    // Las imágenes traen 18 de margen para la sombra y el resplandor.
    background: Item {
        Image {
            x: -18
            y: -18
            width: 426
            height: 120
            source: Qt.resolvedUrl("../images/boton-aro.png")
            mipmap: true
        }

        // Con el teclado se ve dónde se está.
        Rectangle {
            anchors { fill: parent; margins: -5 }
            radius: height / 2
            color: "transparent"
            border { color: "#F6FFFF"; width: 2 }
            visible: boton.visualFocus
        }
    }

    contentItem: Item {
        Item {
            x: -18
            y: -18 + (boton.down || boton.abajo ? 3 : 0)
            width: 426
            height: 120
            Behavior on y { NumberAnimation { duration: 70 } }

            Image {
                anchors.fill: parent
                source: Qt.resolvedUrl("../images/boton-tapa.png")
                mipmap: true
            }

            Item {
                width: boton.lleno >= 1 ? parent.width : 30 + 366 * boton.lleno
                height: parent.height
                clip: boton.lleno < 1
                Behavior on width { enabled: !boton.calma; NumberAnimation { duration: 450 } }

                Image {
                    property real fuerza: 0.86
                    width: 426
                    height: 120
                    source: Qt.resolvedUrl("../images/boton-tapa-luz.png")
                    mipmap: true
                    opacity: !boton.prendido ? 0 : boton.hovered && !boton.abajo ? 1 : latido.running ? fuerza : 0.86

                    // Respira despacio mientras espera que lo aprieten.
                    SequentialAnimation on fuerza {
                        id: latido
                        running: boton.prendido && !boton.abajo && !boton.calma && boton.visible
                        loops: Animation.Infinite
                        NumberAnimation { from: 0.86; to: 0.50; duration: 1500; easing.type: Easing.InOutSine }
                        NumberAnimation { from: 0.50; to: 0.86; duration: 1500; easing.type: Easing.InOutSine }
                    }
                }
            }

            Row {
                anchors { centerIn: parent; verticalCenterOffset: -2 }
                spacing: 14

                Image {
                    id: flecha
                    width: 44
                    height: 44
                    anchors.verticalCenter: parent.verticalCenter
                    source: Qt.resolvedUrl("../images/barra-flecha.png")
                    mipmap: true

                    RotationAnimator {
                        target: flecha
                        running: boton.girando && !boton.calma && boton.visible
                        from: 0
                        to: 360
                        duration: 1900
                        loops: Animation.Infinite
                        onStopped: Qt.callLater(() => { flecha.rotation = 0; })
                    }
                }

                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    width: Math.min(implicitWidth, 292)
                    text: boton.text
                    textFormat: Text.PlainText
                    color: "#F6FFFF"
                    style: Text.Raised
                    styleColor: Qt.rgba(0.01, 0.16, 0.19, 0.9)
                    font { family: Estilo.letra; pixelSize: 26; weight: Font.DemiBold }
                    fontSizeMode: Text.HorizontalFit
                    minimumPixelSize: 17
                }
            }
        }
    }

    HoverHandler { cursorShape: boton.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor }
}
