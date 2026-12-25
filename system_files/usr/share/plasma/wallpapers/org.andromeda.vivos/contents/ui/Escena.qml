/*
    Lo que toda escena recibe del motor (Motor.qml): la hora de su propio reloj, dónde anda el puntero, si
    es de noche, con qué colores va y con cuántos puntos se dibuja lo pesado.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Window

Item {
    property real reloj: 0              // segundos; solo avanza cuando el fondo se mueve
    property bool vivo: true            // si ahora se mueve
    property bool anima: true           // si se mueve cuando nada lo detiene
    property real px: 0                 // el puntero, de −1 a 1 desde el centro
    property real py: 0
    property real hora: 12              // la hora del día, con decimales
    property real noche: 0              // 0 de día, 1 de noche
    property real horaReal: hora        // la del reloj de verdad, aunque el fondo no cambie con la hora
    property bool enVivo: false         // si es el escritorio y no una muestra: puede oír lo que suena
    property bool fugaces: true
    property string variante: ""

    property real nitidez: 1            // baja sola si la tarjeta gráfica no alcanza
    readonly property real densidad: Screen.devicePixelRatio
    readonly property real proporcion: width / Math.max(1, height)
    // Los puntos de lo que se dibuja con sombreadores: los de la pantalla, sin pasar de los de una de 1440.
    readonly property real cuantos: Math.min(1, Math.sqrt(3686400 / Math.max(1, width * height * densidad * densidad))) * nitidez
    readonly property size puntos: Qt.size(Math.max(2, Math.round(width * densidad * cuantos)), Math.max(2, Math.round(height * densidad * cuantos)))
}
