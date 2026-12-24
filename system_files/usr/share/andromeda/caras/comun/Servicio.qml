/*
    Lo que una cara del Cubo le pide a andromeda-cubo.service: que sostenga sus condiciones
    mientras está abierta, y que guarde sus ajustes. Si esta ventana se cierra o se cae, el
    servicio se da cuenta solo y devuelve todo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.workspace.dbus as DBus

Item {
    id: servicio

    required property string cara
    property var puesto: ({})                    // lo prestado: { avisos: true, internet: true, energia: false }
    property var esperando: []                   // lo que ya se pidió y todavía no contesta
    property var ajustes: ({})
    property bool listo: false

    readonly property string nombre: "org.andromedalinux.Cubo"

    // Alguien te sacó de la cara por otro lado: andromeda cubo salir, u otra cara que se abrió.
    signal fuera()

    visible: false

    // Llama a un método y entrega su respuesta, que siempre es JSON.
    function pedir(interfaz, miembro, firma, argumentos, alTerminar) {
        DBus.SessionBus.asyncCall({ service: nombre, path: "/org/andromedalinux/Cubo", iface: nombre + interfaz, member: miembro, arguments: argumentos, signature: firma },
            (r) => {
                if (!alTerminar) {
                    return;
                }
                let datos;
                try {
                    datos = JSON.parse(String(r.value));
                } catch (e) {
                    datos = { error: "?" };
                }
                alTerminar(datos);
            }, () => alTerminar && alTerminar({ error: "?" }));
    }

    function recibir(d) {
        if (d.error) {
            return;
        }
        if (d.cara !== cara) {
            if (listo) {
                fuera();
            }
            return;
        }
        puesto = d.puesto;
        esperando = d.esperando || [];
        if (d.ajustes) {
            ajustes = d.ajustes;
        }
        listo = true;
    }

    function entrar(alTerminar) {
        pedir("", "Entrar", "(s)", [new DBus.string(cara)], (d) => {
            recibir(d);
            if (alTerminar) {
                alTerminar(d);
            }
        });
    }

    function salir(alTerminar) {
        listo = false;
        pedir("", "Salir", "", [], alTerminar);
    }

    // El dado y Esc: el Cubo se abre encima, con esta cara al frente, y ahí se escoge a dónde ir. De paso le toma
    // su retrato, para que se vea así desde afuera. Si no hay quien lo haga girar, se sale al escritorio.
    function girar(ventana, siNoGira) {
        pedir(".Cubos", "Girar", "(s)", [new DBus.string(cara)], (d) => {
            if (d.gira !== true) {
                siNoGira();
            } else if (d.retrato) {
                ventana.contentItem.grabToImage((r) => r.saveToFile(d.retrato), Qt.size(1280, Math.round(1280 * ventana.height / Math.max(1, ventana.width))));
            }
        });
    }

    function ajustar(cambios) {
        ajustes = Object.assign({}, ajustes, cambios);
        pedir("", "Ajustar", "(ss)", [new DBus.string(cara), new DBus.string(JSON.stringify(cambios))], null);
    }

    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: servicio.nombre
        path: "/org/andromedalinux/Cubo"
        iface: servicio.nombre

        function dbusCambio(texto) {
            try {
                servicio.recibir(JSON.parse(String(texto)));
            } catch (e) {
                // Un mensaje cortado: el siguiente trae todo otra vez.
            }
        }
    }

    // Si el servicio se reinicia mientras la cara está abierta, se vuelve a pedir lo mismo.
    DBus.DBusServiceWatcher {
        property bool estuvo: false

        busType: DBus.BusType.Session
        watchedService: servicio.nombre
        onRegisteredChanged: {
            if (registered) {
                estuvo = true;
            } else if (estuvo && servicio.listo) {
                servicio.entrar();
            }
        }
    }
}
