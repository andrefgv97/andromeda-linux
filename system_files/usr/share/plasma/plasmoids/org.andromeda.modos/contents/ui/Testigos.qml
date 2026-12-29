/*
    Los diez testigos del tablero: qué le cambió al equipo cada modo, y el fusible. Verde, puesto; ámbar, esperando o con falla; apenas
    encendido, cuando el modo lo pide pero aquí no hay qué cambiar. Debajo se lee lo que significa el que se toca.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

FocusScope {
    id: testigos

    property var luces: []                       // [{clave, como, dice}], como las manda andromeda-modo
    property bool prueba: false                  // la prueba de luces: todas un momento, al abrir
    property bool calma: false
    property string resumen: ""
    property int viendo: -1

    readonly property var claves: ["energia", "imagen", "pantalla", "dormir", "avisos", "fondo", "ambiente", "actualizar", "servicios", "fusible"]
    // En qué renglón de la hoja está cada luz: apagada, verde, ámbar o tenue.
    readonly property var renglon: ({ no: 0, puesto: 1, espera: 2, falla: 2, fundido: 2, bateria: 3, nada: 3 })

    width: 314
    height: 72
    activeFocusOnTab: true
    onActiveFocusChanged: viendo = activeFocus ? Math.max(0, viendo) : -1
    Keys.onLeftPressed: viendo = Math.max(0, viendo - 1)
    Keys.onRightPressed: viendo = Math.min(claves.length - 1, viendo + 1)

    Repeater {
        model: testigos.claves
        Item {
            id: testigo
            required property int index
            required property string modelData
            readonly property var luz: testigos.luces.find((l) => l.clave === modelData) || { como: "no", dice: "" }
            readonly property int renglon: testigos.prueba ? 1 : testigos.renglon[luz.como] || 0

            x: 2 + 31 * index
            width: 31
            height: 36

            component Hoja: Item {
                property int fila: 0
                anchors.fill: parent
                clip: true
                Image { x: -31 * testigo.index; y: -36 * parent.fila; width: 310; height: 144; source: Qt.resolvedUrl("../images/testigos.png") }
            }

            Hoja { opacity: testigo.renglon === 0 ? 1 : 0.5 }
            Hoja {
                id: encendida
                property int ultima: 1
                fila: ultima
                opacity: testigo.renglon === 0 ? 0 : testigo.luz.como === "espera" && !testigos.prueba ? late.nivel : 1
                Behavior on opacity { enabled: !testigos.calma && testigo.luz.como !== "espera"; NumberAnimation { duration: 240 } }
                Connections {
                    target: testigo
                    function onRenglonChanged() {
                        // Al apagarse conserva su color hasta que termina de irse.
                        if (testigo.renglon > 0) {
                            encendida.ultima = testigo.renglon;
                        }
                    }
                }
                Component.onCompleted: ultima = Math.max(1, testigo.renglon)
            }

            Rectangle {
                anchors.fill: parent
                anchors.margins: 1
                radius: 8
                color: "transparent"
                border.width: testigos.viendo === testigo.index ? 1.5 : 0
                border.color: testigos.activeFocus ? Estilo.cian : "#66FFFFFF"
            }

            MouseArea {
                anchors.fill: parent
                hoverEnabled: true
                onEntered: testigos.viendo = testigo.index
                onExited: if (testigos.viendo === testigo.index && !testigos.activeFocus) { testigos.viendo = -1; }
                onClicked: testigos.viendo = testigo.index
            }

            Accessible.role: Accessible.StaticText
            Accessible.name: luz.dice
        }
    }

    QtObject {
        id: late
        property real nivel: 1
        property SequentialAnimation anima: SequentialAnimation {
            running: !testigos.calma && testigos.luces.some((l) => l.como === "espera")
            loops: Animation.Infinite
            NumberAnimation { target: late; property: "nivel"; to: 0.25; duration: 420; easing.type: Easing.InOutSine }
            NumberAnimation { target: late; property: "nivel"; to: 1; duration: 420; easing.type: Easing.InOutSine }
        }
    }

    Escrito {
        readonly property var luz: testigos.viendo >= 0 ? testigos.luces.find((l) => l.clave === testigos.claves[testigos.viendo]) : null
        x: 4
        y: 40
        width: 306
        height: 30
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        wrapMode: Text.WordWrap
        maximumLineCount: 2
        elide: Text.ElideRight
        fontSizeMode: Text.Fit
        minimumPixelSize: 10
        lineHeight: 0.95
        text: luz ? luz.dice : testigos.resumen
        color: luz ? "#F1ECFF" : "#C4BCDA"
        font.pixelSize: 12
    }
}
