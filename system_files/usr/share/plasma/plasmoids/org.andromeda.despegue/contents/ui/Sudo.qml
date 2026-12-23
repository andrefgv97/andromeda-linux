/*
    Sudo, el pingüino espacial, con lo que dice en un globo.

    Cambia de traje según la estación (piloto, DJ o superusuario), flota despacio sobre
    su sombra y, con la mochila cohete puesta, sus llamas titilan. Cuando volando se
    vuelve true, arranca y sale disparado hacia arriba. El globo escribe lo que dice
    letra por letra, y él mueve el pico mientras tanto. De vez en cuando parpadea.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: sudo

    property string pose: "piloto"
    property string dicho: ""
    property bool volando: false
    // Llamas largas, como al subir en la intro.
    property bool impulso: false
    // Sin animaciones que se repiten (sin aceleración gráfica o con las animaciones apagadas).
    property bool quieto: false
    // Las llamas solo salen de la mochila cohete.
    readonly property bool conCohete: pose === "piloto"
    readonly property var trajes: ["piloto-saluda", "piloto", "dj", "superusuario"]
    // Las imágenes miden 260 × 320; todo lo demás se acomoda a esa escala.
    readonly property real escala: cuerpo.width / 260
    property int letras: 0
    property bool ojosCerrados: false
    property bool picoMovido: false
    // Qué tan largas salen las llamas: 1 flotando, 2.1 al subir o despegar.
    property real empuje: volando || impulso ? 2.1 : 1

    Behavior on empuje { NumberAnimation { duration: 280; easing.type: Easing.OutQuad } }

    function escapar(texto) {
        return texto.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    }

    component Gesto: Image {
        required property string nombre
        required property bool puesto

        anchors.fill: parent
        source: Qt.resolvedUrl("../images/sudo-" + parent.modelData + "-" + nombre + ".png")
        asynchronous: true
        smooth: true
        opacity: puesto ? 1 : 0
        visible: opacity > 0

        Behavior on opacity { NumberAnimation { duration: 45 } }
    }

    implicitWidth: 260
    implicitHeight: 320

    onDichoChanged: {
        letras = quieto ? dicho.length : 0;
        maquina.restart();
    }
    onPoseChanged: brinco.restart()
    onVolandoChanged: {
        if (volando) {
            despegue.restart();
        } else {
            despegue.stop();
            vuelo.y = 0;
            vuelo.x = 0;
        }
    }

    Timer {
        id: maquina
        interval: 26
        repeat: true
        running: sudo.letras < sudo.dicho.length
        onTriggered: sudo.letras += 1
    }

    // Parpadea: los ojos cerrados un instante; abiertos, unos segundos. A veces, dos seguidos.
    Timer {
        interval: 1800
        repeat: true
        running: !sudo.quieto && sudo.visible
        onTriggered: {
            sudo.ojosCerrados = !sudo.ojosCerrados;
            interval = sudo.ojosCerrados ? 110 : Math.random() < 0.2 ? 170 : 2000 + Math.random() * 3600;
        }
        onRunningChanged: if (!running) sudo.ojosCerrados = false
    }

    // Habla: mueve el pico mientras el globo escribe.
    Timer {
        interval: 105
        repeat: true
        running: maquina.running && !sudo.quieto && sudo.visible
        onTriggered: sudo.picoMovido = !sudo.picoMovido
        onRunningChanged: if (!running) sudo.picoMovido = false
    }

    // La sombra se queda en el suelo: se achica y se aclara cuando Sudo sube.
    Image {
        readonly property real altura: Math.min(1, Math.max(0, -(flotar.y + vuelo.y) / 60))
        width: 150 * sudo.escala * (1 - 0.35 * altura)
        height: 30 * sudo.escala * (1 - 0.35 * altura)
        x: (sudo.width - width) / 2
        y: sudo.height - 26 * sudo.escala - height / 2
        source: Qt.resolvedUrl("../images/sombra.png")
        opacity: 0.9 * (1 - altura)
    }

    Item {
        id: cuerpo
        width: sudo.width
        height: sudo.width * 320 / 260
        anchors.bottom: parent.bottom
        transform: [
            Translate { id: flotar },
            Translate { id: vuelo }
        ]

        // Las llamas, detrás del cuerpo, saliendo de las dos toberas.
        Repeater {
            model: [76, 186]

            Image {
                required property int modelData
                width: 26 * sudo.escala
                height: 64 * sudo.escala * sudo.empuje * pulso.valor
                x: modelData * sudo.escala - width / 2
                y: 234 * sudo.escala
                source: Qt.resolvedUrl("../images/llama.png")
                visible: sudo.conCohete
                opacity: 0.9
            }
        }

        Repeater {
            model: sudo.trajes

            Image {
                required property string modelData
                anchors.fill: parent
                source: Qt.resolvedUrl("../images/sudo-" + modelData + ".png")
                opacity: sudo.pose === modelData ? 1 : 0
                visible: opacity > 0
                smooth: true
                transformOrigin: Item.Bottom
                scale: brinco.escalaActual

                Behavior on opacity { NumberAnimation { duration: sudo.quieto ? 0 : 280 } }

                // Encima, solo lo que cambia: los ojos cerrados o el pico movido.
                Gesto { nombre: "parpadea"; puesto: sudo.ojosCerrados }
                Gesto { nombre: "habla"; puesto: sudo.picoMovido }
            }
        }
    }

    // El globo, arriba de la cabeza, con la cola hacia Sudo.
    Item {
        id: globo

        // Unos pixeles de sobra: la palabra a medio escribir va en dos partes y mide un pelo más.
        readonly property real ancho: Math.min(sudo.width - 4, medida.implicitWidth + 36)
        width: ancho
        height: texto.implicitHeight + 26
        x: 6
        y: cuerpo.y + 30 * sudo.escala - height - 14 + flotar.y + vuelo.y
        visible: sudo.dicho !== "" && !sudo.volando
        opacity: visible ? 1 : 0

        Behavior on opacity { NumberAnimation { duration: 200 } }

        Rectangle {
            anchors.fill: parent
            radius: 16
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, 0.75)
            gradient: Gradient {
                GradientStop { position: 0; color: "#F6F4FF" }
                GradientStop { position: 1; color: "#DCD5FF" }
            }
        }

        // La cola: un rombo girado que asoma por abajo, hacia la cabeza.
        Rectangle {
            width: 16
            height: 16
            x: Math.min(parent.width - 40, 110 * sudo.escala - 14)
            y: parent.height - 9
            rotation: 45
            color: "#DCD5FF"
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, 0.75)
            z: -1
        }

        Rectangle {
            width: 22
            height: 10
            x: Math.min(parent.width - 40, 110 * sudo.escala - 14) - 3
            y: parent.height - 11
            color: "#DCD5FF"
        }

        // Brillo de arriba, como de vidrio.
        Rectangle {
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 3 }
            height: parent.height * 0.45
            radius: 13
            gradient: Gradient {
                GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.55) }
                GradientStop { position: 1; color: Qt.rgba(1, 1, 1, 0) }
            }
        }

        // La medida del texto completo, para que el globo no crezca mientras escribe.
        Text {
            id: medida
            visible: false
            text: sudo.dicho
            font: texto.font
        }

        // Lo que aún no escribe va transparente: así las líneas no saltan mientras escribe.
        Text {
            id: texto
            x: 16
            y: 13
            width: parent.width - 32
            textFormat: Text.StyledText
            text: sudo.escapar(sudo.dicho.substring(0, sudo.letras))
                  + "<font color='#00000000'>" + sudo.escapar(sudo.dicho.substring(sudo.letras)) + "</font>"
            wrapMode: Text.WordWrap
            color: "#1A1545"
            font.family: Estilo.letra
            font.pixelSize: 15
            font.weight: Font.DemiBold
            lineHeight: 1.1
        }

        Accessible.role: Accessible.StaticText
        Accessible.name: sudo.dicho
    }

    // Flotar: sube y baja despacio.
    SequentialAnimation {
        running: !sudo.quieto && !sudo.volando && sudo.visible
        loops: Animation.Infinite
        NumberAnimation { target: flotar; property: "y"; to: -7; duration: 1500; easing.type: Easing.InOutSine }
        NumberAnimation { target: flotar; property: "y"; to: 0; duration: 1500; easing.type: Easing.InOutSine }
    }

    // El pulso de las llamas.
    QtObject {
        id: pulso
        property real valor: 1
    }

    SequentialAnimation {
        running: sudo.conCohete && !sudo.quieto && sudo.visible
        loops: Animation.Infinite
        NumberAnimation { target: pulso; property: "valor"; to: 1.16; duration: 90 }
        NumberAnimation { target: pulso; property: "valor"; to: 0.9; duration: 120 }
        NumberAnimation { target: pulso; property: "valor"; to: 1.08; duration: 80 }
        NumberAnimation { target: pulso; property: "valor"; to: 0.96; duration: 110 }
    }

    // Un brinquito al cambiar de traje.
    SequentialAnimation {
        id: brinco
        property real escalaActual: 1
        NumberAnimation { target: brinco; property: "escalaActual"; to: 0.95; duration: sudo.quieto ? 0 : 90 }
        NumberAnimation {
            target: brinco
            property: "escalaActual"
            to: 1
            duration: sudo.quieto ? 0 : 320
            easing.type: Easing.OutBack
            easing.overshoot: 2.2
        }
    }

    // El despegue: tiembla un instante y sale disparado hacia arriba.
    SequentialAnimation {
        id: despegue
        SequentialAnimation {
            loops: 4
            NumberAnimation { target: vuelo; property: "x"; to: 2; duration: 45 }
            NumberAnimation { target: vuelo; property: "x"; to: -2; duration: 45 }
        }
        NumberAnimation { target: vuelo; property: "x"; to: 0; duration: 30 }
        NumberAnimation {
            target: vuelo
            property: "y"
            to: -(sudo.y + sudo.height + 160)
            duration: 1300
            easing.type: Easing.InQuad
        }
    }
}
