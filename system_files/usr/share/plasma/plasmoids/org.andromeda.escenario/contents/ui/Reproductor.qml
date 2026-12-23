/*
    Qué canción suena en el equipo y por dónde va, según el reproductor (MPRIS). Entre una
    consulta y otra, la posición avanza con el reloj.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.private.mpris as Mpris

Item {
    id: reproductor

    readonly property var jugador: modelo.currentPlayer
    readonly property int estado: jugador ? jugador.playbackStatus : 0
    readonly property bool sonando: estado === Mpris.PlaybackStatus.Playing
    readonly property string titulo: jugador && estado > Mpris.PlaybackStatus.Stopped ? jugador.track : ""
    readonly property string artista: jugador ? jugador.artist : ""
    readonly property real leida: jugador ? jugador.position / 1000000 : 0
    property bool atento: false                  // si alguien necesita la posición
    property real posicion: 0
    property real base: 0
    property real marca: 0

    function anclar(donde) {
        base = donde;
        marca = Date.now();
        posicion = donde;
    }

    onLeidaChanged: anclar(leida)
    onSonandoChanged: anclar(posicion)
    onTituloChanged: anclar(leida)

    Mpris.Mpris2Model { id: modelo }

    Timer {
        interval: 1000
        repeat: true
        running: reproductor.atento && reproductor.sonando
        triggeredOnStart: true
        onTriggered: reproductor.jugador.updatePosition()
    }
    Timer {
        interval: 80
        repeat: true
        running: reproductor.atento && reproductor.sonando
        onTriggered: reproductor.posicion = reproductor.base + (Date.now() - reproductor.marca) / 1000
    }
}
