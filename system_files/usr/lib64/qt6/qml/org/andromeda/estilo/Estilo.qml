/*
    Estilo de los widgets de Andromeda: colores, letras e imágenes comunes.
    Las imágenes salen de assets/widgets/generar.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

pragma Singleton

import QtQuick

QtObject {
    readonly property color texto: "#E8E6FF"
    readonly property color textoSuave: Qt.rgba(0.91, 0.90, 1, 0.64)
    readonly property color textoTenue: Qt.rgba(0.91, 0.90, 1, 0.45)
    readonly property color violeta: "#8B5CF6"
    readonly property color cian: "#22D3EE"
    readonly property color rosa: "#F472B6"
    readonly property color noche: "#0B0B1E"
    readonly property color hueco: Qt.rgba(0.91, 0.90, 1, 0.07)
    readonly property color filo: Qt.rgba(0.91, 0.90, 1, 0.12)

    // Letras del tema: Syncopate para títulos y números grandes, Tomorrow para todo lo demás.
    readonly property string letraTitulos: "Syncopate"
    readonly property string letra: "Tomorrow"

    readonly property bool espanol: Qt.locale().name.startsWith("es")

    function t(es, en) {
        return espanol ? es : en;
    }

    // Ruta de una imagen del estilo; con pantallas de alta densidad Qt usa la @2x.
    function imagen(nombre) {
        return Qt.resolvedUrl(nombre + ".png");
    }

    // 3:48 a partir de segundos.
    function minutos(segundos) {
        const s = Math.max(0, Math.floor(segundos));
        return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
    }
}
