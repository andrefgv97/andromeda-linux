/*
    El ritmo del Estudio, visto desde una cara: qué tiene, si suena y por dónde va. Lo guarda y lo
    toca org.andromedalinux.Consola, que D-Bus despierta cuando se le pide algo.

    Con «mira» llegan además los cuadros, unas treinta veces por segundo: el paso y las dos agujas.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.workspace.dbus as DBus

Item {
    id: ritmo

    property bool mira: false
    property var r: null                         // el ritmo: { bpm, eco, monitor, vol, mudo, acordes, … }
    property bool suena: false
    property int paso: -1
    property int compas: 0
    property real izquierda: 0
    property real derecha: 0
    property bool sinMotor: false                // no hubo cómo encender el sonido

    readonly property string nombre: "org.andromedalinux.Consola"

    visible: false

    function pedir(miembro, firma, argumentos, alTerminar) {
        DBus.SessionBus.asyncCall({ service: nombre, path: "/org/andromedalinux/Consola", iface: nombre, member: miembro, arguments: argumentos, signature: firma },
            (respuesta) => {
                sinMotor = false;
                if (alTerminar) {
                    let datos = null;
                    try {
                        datos = JSON.parse(String(respuesta.value));
                    } catch (e) {
                        datos = { error: "?" };
                    }
                    alTerminar(datos);
                }
            }, (error) => {
                sinMotor = String(error && error.error ? error.error.name || error.error : error).indexOf("SinMotor") >= 0;
                if (alTerminar) {
                    alTerminar({ error: "?" });
                }
            });
    }

    // Lo que cambias se ve al momento; el servicio lo confirma después. Mientras mueves algo, su
    // respuesta llega tarde y no debe regresarte la perilla.
    property real tocado: 0

    function recibir(d) {
        if (!d || d.error) {
            return;
        }
        suena = d.suena === true;
        if (!suena) {
            paso = -1;
        }
        if (Date.now() - tocado < 400) {
            confirmar.restart();
        } else {
            r = d;
        }
    }

    function leer() {
        pedir("Estado", "", [], recibir);
    }

    function cambiar(cambios) {
        r = Object.assign({}, r, cambios);
        tocado = Date.now();
        pendiente = Object.assign(pendiente, cambios);
        if (!junta.running) {
            junta.start();
        }
    }

    function tocar(si) {
        suena = si;
        if (!si) {
            paso = -1;
        }
        pedir("Tocar", "(b)", [new DBus.bool(si)], recibir);
    }

    function probar(pista, valor) {
        pedir("Probar", "(ii)", [new DBus.int32(pista), new DBus.int32(valor)], null);
    }

    function nota(hz, volumen, dura, en, brillo) {
        pedir("Nota", "(ddddd)", [hz, volumen, dura, en, brillo].map((v) => new DBus.double(v)), null);
    }

    function golpe(volumen, hz) {
        pedir("Golpe", "(dd)", [new DBus.double(volumen), new DBus.double(hz)], null);
    }

    function voz(hz, volumen) {
        pedir("Voz", "(dd)", [new DBus.double(hz), new DBus.double(volumen)], null);
    }

    function guardar(alTerminar) {
        pedir("Guardar", "", [], alTerminar);
    }

    // Al girar una perilla salen decenas de cambios por segundo: se mandan juntos.
    property var pendiente: ({})
    Timer {
        id: junta
        interval: 25
        onTriggered: {
            const van = ritmo.pendiente;
            ritmo.pendiente = {};
            ritmo.pedir("Cambiar", "(s)", [new DBus.string(JSON.stringify(van))], null);
        }
    }
    Timer { id: confirmar; interval: 500; onTriggered: ritmo.leer() }

    onMiraChanged: pedir(mira ? "Mirar" : "Dejar", "", [], null)

    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: ritmo.nombre
        path: "/org/andromedalinux/Consola"
        iface: ritmo.nombre

        function dbusCuadro(texto) {
            const c = String(texto).split(" ");
            ritmo.izquierda = Number(c[2]);
            ritmo.derecha = Number(c[3]);
            ritmo.compas = Number(c[1]);
            ritmo.paso = ritmo.suena ? Number(c[0]) : -1;
        }

        function dbusCambio(texto) {
            try {
                ritmo.recibir(JSON.parse(String(texto)));
            } catch (e) {
                // Un mensaje cortado: el siguiente trae todo otra vez.
            }
        }
    }

    // Si el servicio se cayó y volvió, hay que decirle otra vez que lo estamos viendo.
    DBus.DBusServiceWatcher {
        busType: DBus.BusType.Session
        watchedService: ritmo.nombre
        onRegisteredChanged: {
            if (registered) {
                // También al empezar, si ya estaba despierto: el ritmo puede venir sonando de otra cara.
                if (ritmo.mira) {
                    ritmo.pedir("Mirar", "", [], null);
                }
                ritmo.leer();
            } else {
                ritmo.suena = false;
                ritmo.paso = -1;
                ritmo.izquierda = ritmo.derecha = 0;
            }
        }
    }
}
