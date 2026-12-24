/*
    Avisa cuando el equipo trabaja con batería, para gastar menos, y cuando ya queda poca, para
    pausar el fondo. En equipos sin batería nunca avisa.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.plasma.plasma5support as P5Support

Item {
    id: bateria

    property bool baja: false
    property bool desconectada: false       // trabaja con batería

    function revisar() {
        const b = energia.data["Battery"];
        const ac = energia.data["AC Adapter"];
        const conectado = ac ? ac["Plugged in"] === true : true;
        const tiene = b ? b["Has Battery"] === true : false;
        const porcentaje = b ? Number(b["Percent"]) : 100;
        desconectada = tiene && !conectado;
        baja = desconectada && porcentaje <= 20;
    }

    P5Support.DataSource {
        id: energia
        engine: "powermanagement"
        connectedSources: ["Battery", "AC Adapter"]
        onNewData: (fuente, datos) => bateria.revisar()
    }

    Component.onCompleted: revisar()
}
