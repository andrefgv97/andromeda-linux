/*
    ¿Por qué no suena?: una pedalera que se enciende por donde pasa el sonido. Donde la luz se
    apaga está el problema; pisar ese pedal (o el botón de abajo) lo arregla.

    Se abre en su propia ventana (andromeda-ventana suena). Quien escucha, mide y arregla es
    el servicio org.andromedalinux.Suena (/usr/bin/andromeda-suena servir): D-Bus lo enciende
    con la primera llamada y se apaga solo al cerrarse la ventana.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.workspace.dbus as DBus
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    property var estado: ({ estaciones: [], cables: [], opciones: [], salidas: [], modo: "programa" })
    property bool listo: false
    property bool ocupado: false
    property string aviso: ""
    property var luces: [0, 0, 0, 0]             // lo que suena en cada estación, de 0 a 1
    property bool calma: false
    property var juntas: [0, 0, 0, 0]            // en calma, lo más fuerte de cada tres lecturas
    property int lectura: 0

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "andromeda-suena"
    toolTipMainText: Estilo.t("¿Por qué no suena?", "Why Is There No Sound?")

    function pedir(que, argumentos, firma, alTerminar) {
        DBus.SessionBus.asyncCall({
            service: "org.andromedalinux.Suena",
            path: "/org/andromedalinux/Suena",
            iface: "org.andromedalinux.Suena",
            member: que,
            arguments: argumentos,
            signature: firma
        }, (respuesta) => alTerminar && alTerminar(respuesta), () => alTerminar && alTerminar(null));
    }

    function recibir(texto) {
        try {
            estado = JSON.parse(texto);
            listo = true;
        } catch (e) {
            // La siguiente mirada lo corrige.
        }
    }

    function avisar(texto) {
        aviso = texto;
        olvidar.restart();
    }

    function arreglar() {
        if (ocupado || !estado.corte || !estado.corte.arreglo) {
            return;
        }
        ocupado = true;
        paciencia.restart();
        pedir("Arreglar", [], "", (r) => {
            ocupado = false;
            if (r === null || r === false) {
                avisar(Estilo.t("No se pudo. Mira si el programa sigue abierto e inténtalo otra vez.", "It did not work. Check that the program is still open and try again."));
            }
        });
    }

    // Los números y textos van con su tipo de D-Bus: si no, el servicio no reconoce la llamada.
    function elegir(ident) {
        pedir("Elegir", [new DBus.string(ident)], "(s)");
    }

    function pisar(estacion) {
        if (estado.corte && estado.corte.lugar === estacion && estado.corte.arreglo) {
            arreglar();
        } else {
            pedir("Pisar", [new DBus.string(estacion)], "(s)");
        }
    }

    // −54 dB es apagado y −6 dB, todo encendido.
    function fuerza(db) {
        return Math.max(0, Math.min(1, (db + 54) / 48));
    }

    Timer { id: olvidar; interval: 7000; onTriggered: raiz.aviso = "" }
    Timer { id: paciencia; interval: 12000; onTriggered: raiz.ocupado = false }

    DBus.SignalWatcher {
        enabled: true
        busType: DBus.BusType.Session
        service: "org.andromedalinux.Suena"
        path: "/org/andromedalinux/Suena"
        iface: "org.andromedalinux.Suena"

        function dbusCambio(texto) {
            raiz.recibir(String(texto));
        }

        // Suben de golpe y bajan con calma, como cualquier medidor.
        function dbusNiveles(a, b, c, d) {
            const nuevas = [a, b, c, d].map((x) => raiz.fuerza(Number(x)));
            raiz.juntas = nuevas.map((x, i) => Math.max(x, raiz.juntas[i]));
            raiz.lectura += 1;
            if (raiz.calma && raiz.lectura % 3 !== 0) {
                return;
            }
            const baja = raiz.calma ? 0.16 : 0.055;
            raiz.luces = raiz.juntas.map((x, i) => Math.max(x, raiz.luces[i] - baja));
            raiz.juntas = [0, 0, 0, 0];
        }
    }

    // Si el servicio se cae, se vuelve a llamar: la ventana nunca se queda congelada.
    DBus.DBusServiceWatcher {
        id: vigia
        busType: DBus.BusType.Session
        watchedService: "org.andromedalinux.Suena"
        onRegisteredChanged: if (!registered) { llamar.restart(); }
    }
    Timer { id: llamar; interval: 900; onTriggered: raiz.pedir("Mirar", [], "") }
    Component.onCompleted: pedir("Mirar", [], "")

    fullRepresentation: Escenario {
        id: ventana
        nombre: "suena"
        onCalmaChanged: raiz.calma = calma
        Component.onCompleted: raiz.calma = calma
        // Con «instrumento», empieza por tu guitarra; con otra cosa, busca ese programa.
        onArgumento: (que) => raiz.elegir(que === "instrumento" ? "e:" : "p:" + que)

        Pedalera {
            anchors.centerIn: parent
            scale: Math.min(ventana.width / width, ventana.height / height)
            calma: ventana.calma
            estado: raiz.estado
            listo: raiz.listo
            ocupado: raiz.ocupado
            aviso: raiz.aviso
            luces: raiz.luces
            onElegir: (ident) => raiz.elegir(ident)
            onArreglar: raiz.arreglar()
            onPisar: (estacion) => raiz.pisar(estacion)
            onVolumen: (estacion, valor) => raiz.pedir("Volumen", [new DBus.string(estacion), new DBus.double(valor)], "(sd)")
            onProbar: (salida) => raiz.pedir("Probar", [new DBus.int32(salida)], "(i)")
            onUsar: (salida) => raiz.pedir("Usar", [new DBus.int32(salida)], "(i)")
        }
    }
}
