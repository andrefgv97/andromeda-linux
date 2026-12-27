/*
    Quién atiende una cabina: el agente que conectes tú, o uno que se despierta con cada encargo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Pagina {
    id: quien

    property var cabina: null
    property var pilotos: []
    readonly property string nombre: cabina ? cabina.nombre : ""
    readonly property string orden: " mcp add cabina-" + nombre + " -- andromeda cabina mcp " + nombre
    readonly property string pide: Estilo.t("Atiende los encargos de tu cabina: léelos con «encargo» y entrégalos con «entregar». Cuando no haya, espera a que llegue otro.",
                                            "Handle your booth’s requests: read them with “encargo” and deliver them with “entregar”. When there are none, wait for another one.")
    signal escogido(string cual)

    titulo: cabina ? Estilo.t("¿Quién atiende %1?", "Who is in charge of %1?").arg(cabina.titulo) : ""
    dice: Estilo.t("Andromeda no trae ningún agente: tú decides si pones uno, y cuál.", "Andromeda ships with no agent: you decide whether to use one, and which.")

    Row {
        spacing: 14
        Opcion { texto: Estilo.t("El que conecte yo", "The one I connect"); elegido: quien.cabina !== null && quien.cabina.piloto === ""; tono: quien.verde; onTocado: quien.escogido("") }
        Repeater {
            model: quien.pilotos
            Opcion { required property var modelData; texto: modelData.nombre; puede: modelData.hay; elegido: quien.cabina !== null && quien.cabina.piloto === modelData.id; tono: quien.verde; onTocado: quien.escogido(modelData.id) }
        }
    }

    Column {
        width: parent.width
        spacing: 12
        visible: quien.cabina !== null && quien.cabina.piloto === ""
        Text { width: parent.width; text: Estilo.t("Escribe el tuyo una vez en la terminal: arriba, Claude Code; abajo, Codex.", "Type yours once in the terminal: Claude Code above, Codex below."); wrapMode: Text.WordWrap; color: quien.claro; font { family: "B612"; pixelSize: 15 } }
        Copia { width: parent.width; texto: "claude" + quien.orden }
        Copia { width: parent.width; texto: "codex" + quien.orden }
        Text { width: parent.width; text: Estilo.t("Y después pídele esto, para que se quede atento:", "Then ask it this, so it stays on watch:"); wrapMode: Text.WordWrap; color: quien.claro; font { family: "B612"; pixelSize: 15 } }
        Copia { width: parent.width; texto: quien.pide }
        Text { width: parent.width; text: Estilo.t("Sirve cualquier agente que use MCP: su orden es «andromeda cabina mcp %1».", "Any agent that uses MCP will do: its command is “andromeda cabina mcp %1”.").arg(quien.nombre); wrapMode: Text.WordWrap; color: Qt.alpha(quien.claro, 0.7); font { family: "B612"; pixelSize: 14 } }
    }
    Text {
        width: parent.width
        visible: quien.cabina !== null && quien.cabina.piloto !== ""
        text: Estilo.t("Cada encargo que mandes aquí lo despierta, con tu cuenta y lo que gaste ahí. Solo puede usar esta cabina: ni tus archivos, ni tu terminal, ni tu ratón. Al terminar se va.",
                       "Each request you send here wakes it up, with your account and whatever it spends there. It can only use this booth: not your files, your terminal or your mouse. When it is done, it leaves.")
        wrapMode: Text.WordWrap
        lineHeight: 1.2
        color: quien.claro
        font { family: "B612"; pixelSize: 15 }
    }
    Text {
        width: parent.width
        visible: quien.pilotos.some((p) => !p.hay)
        text: Estilo.t("Lo que se ve apagado no está instalado en este equipo.", "What looks dimmed is not installed on this computer.")
        wrapMode: Text.WordWrap
        color: Qt.alpha(quien.claro, 0.6)
        font { family: "B612"; pixelSize: 13 }
    }
}
