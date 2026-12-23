/*
    La fiesta escondida de Despegue: arriba, arriba, abajo, abajo, izquierda, derecha,
    izquierda, derecha, B, A. Suena la música, giran las luces de una bola de espejos y todo
    brinca a 120 por minuto. Se acaba repitiendo la clave o cerrando la ventana.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtMultimedia
import org.andromeda.estilo

Item {
    id: fiesta

    // Sin luces en movimiento donde no hay aceleración gráfica o se pidió calma.
    property bool quieto: false
    property real tiempo: 0
    // 1 en cada golpe del bombo, y de ahí baja.
    readonly property real golpe: quieto ? 0 : Math.pow(1 - (tiempo % 0.5) / 0.5, 2.2)
    readonly property var colores: ["#FF6FB5", "#22D3EE", "#A78BFA", "#FBBF24"]

    MediaPlayer {
        id: musica
        source: Qt.resolvedUrl("../sounds/fiesta.oga")
        loops: MediaPlayer.Infinite
        audioOutput: AudioOutput { volume: 0.55 }
    }

    Component.onCompleted: musica.play()

    FrameAnimation {
        running: !fiesta.quieto
        onTriggered: fiesta.tiempo = musica.playbackState === MediaPlayer.PlayingState && Math.abs(musica.position / 1000 - fiesta.tiempo % 16) > 0.12
            ? musica.position / 1000 : fiesta.tiempo + frameTime
    }

    // Tres reflectores grandes que barren el escenario.
    Repeater {
        model: fiesta.quieto ? 0 : 3

        Image {
            required property int index
            readonly property real fase: fiesta.tiempo * (0.55 + 0.13 * index) + index * 2.1
            width: fiesta.width * 0.62
            height: width
            x: fiesta.width * (0.5 + 0.42 * Math.sin(fase)) - width / 2
            y: fiesta.height * (0.42 + 0.30 * Math.cos(fase * 1.31)) - height / 2
            source: Qt.resolvedUrl(index % 2 ? "../images/brillo-cian.png" : "../images/brillo-violeta.png")
            opacity: 0.45 + 0.55 * fiesta.golpe
            smooth: true
        }
    }

    // Los reflejos de la bola de espejos: cruzan de lado a lado, más anchos en las orillas.
    Repeater {
        model: fiesta.quieto ? 0 : 44

        Rectangle {
            required property int index
            readonly property int fila: index % 6
            readonly property real giro: (fiesta.tiempo * 0.11 + index * 0.381966) % 1
            readonly property real lado: 9 + 8 * Math.abs(giro - 0.5) * 2
            x: fiesta.width * (giro * 1.16 - 0.08)
            y: fiesta.height * (0.06 + 0.155 * fila) + 26 * Math.sin(giro * Math.PI) * (fila < 3 ? -1 : 1)
            width: lado * 1.5
            height: lado
            radius: 2.5
            rotation: 24 * (giro - 0.5)
            color: fiesta.colores[index % 4]
            opacity: (0.3 + 0.5 * fiesta.golpe) * Math.sin(giro * Math.PI)
        }
    }
}
