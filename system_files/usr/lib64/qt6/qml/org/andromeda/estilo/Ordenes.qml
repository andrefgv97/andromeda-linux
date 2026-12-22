/*
    Corre programas y entrega lo que contestan:

        Ordenes { id: ordenes }
        ordenes.pedir(["andromeda-ecos", "estado", "--json"], (salida, codigo) => { … });

    Cada argumento va entre comillas, así que un nombre de archivo con signos raros es solo
    un nombre de archivo. leer() es lo mismo, con la respuesta en JSON ya interpretada.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.plasma5support as P5Support

P5Support.DataSource {
    id: ordenes

    property var esperas: ({})
    property int numero: 0

    engine: "executable"
    connectedSources: []

    function comillas(texto) {
        return "'" + String(texto).replace(/'/g, "'\\''") + "'";
    }

    // El número al final es un comentario para la terminal: hace distinta cada petición.
    function pedir(partes, alTerminar) {
        return correr(partes.map(comillas).join(" "), alTerminar);
    }

    function correr(linea, alTerminar) {
        numero += 1;
        const orden = linea + " #" + numero;
        esperas[orden] = alTerminar || null;
        connectSource(orden);
        return orden;
    }

    function leer(partes, alTerminar) {
        return pedir(partes, (salida, codigo) => {
            let datos = null;
            try {
                datos = JSON.parse(salida);
            } catch (e) {
                datos = { error: Estilo.t("Algo no respondió como esperaba.", "Something did not answer as expected.") };
            }
            alTerminar(datos, codigo);
        });
    }

    onNewData: (fuente, datos) => {
        disconnectSource(fuente);
        const alTerminar = esperas[fuente];
        delete esperas[fuente];
        if (alTerminar) {
            alTerminar(String(datos["stdout"] || "").trim(), Number(datos["exit code"] || 0));
        }
    }
}
