/*
    La pantalla de la guantera para Creación 3D y Equilibrio.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Templates as T
import org.andromeda.estilo
import "lecturas.js" as Lecturas

Rectangle {
    id: panel
    width: 262
    height: 266
    radius: 10
    color: "#080B17"
    border.width: 2
    border.color: "#766E88"

    property string perfil: ""
    property var informe: null
    property bool esperando: false
    property bool midiendo: false
    property bool guardando: false
    property string abriendo: ""
    property bool hayRadeon: false

    signal elegir(string modo)
    signal pulsado(string clave)

    readonly property bool mezcla: perfil === "equilibrio"
    readonly property color luz: mezcla ? "#FFABD6" : "#69E9EF"
    readonly property var datos: informe || ({})
    readonly property var tareas: datos.tareas || []
    readonly property bool sinDatos: !informe && !midiendo && !esperando
    readonly property string precaucion: Estilo.t("Poca memoria. Guarda tu trabajo.", "Low memory. Save your work.")

    Rectangle {
        anchors.fill: parent
        anchors.margins: 6
        radius: 6
        gradient: Gradient {
            GradientStop { position: 0; color: panel.mezcla ? "#372441" : "#193341" }
            GradientStop { position: 1; color: "#131627" }
        }
    }

    component Boton: T.Button {
        id: boton
        width: 113
        height: 33
        property bool opcion: false
        property bool marcado: false
        property string ayuda: ""
        hoverEnabled: true
        focusPolicy: Qt.StrongFocus
        Accessible.role: opcion ? (panel.mezcla ? Accessible.CheckBox : Accessible.RadioButton) : Accessible.Button
        Accessible.name: text
        Accessible.description: ayuda
        Accessible.checkable: opcion
        Accessible.checked: marcado
        Keys.onReturnPressed: click()
        Keys.onEnterPressed: click()
        background: Rectangle {
            radius: 5
            color: boton.down ? "#F6FDFF" : boton.marcado ? panel.luz : boton.hovered ? "#414865" : "#161A2B"
            border.color: boton.activeFocus ? "#FFFFFF" : boton.marcado ? panel.luz : boton.enabled ? "#818DA4" : "#4D576D"
            border.width: boton.activeFocus ? 3 : 1
        }
        contentItem: Escrito {
            text: (boton.marcado ? "✓  " : "") + boton.text
            font.pixelSize: 13
            font.weight: Font.Bold
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            color: boton.down || boton.marcado ? "#101423" : boton.enabled ? "#F1F7FF" : "#BCC0D0"
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: 10
        }
    }

    Escrito {
        x: 16; y: 13
        text: panel.mezcla ? Estilo.t("Equilibrio", "Balance") : Estilo.t("Creación 3D", "3D creation")
        font.pixelSize: 18
        font.weight: Font.Bold
        color: panel.luz
        Accessible.role: Accessible.Heading
        Accessible.name: text
    }
    Boton {
        x: 167; y: 10
        width: 80; height: 27
        text: panel.midiendo ? "…" : Estilo.t("Medir", "Measure")
        ayuda: Estilo.t("Actualizar los datos de memoria", "Refresh memory readings")
        enabled: !panel.midiendo && !panel.esperando
        onClicked: panel.pulsado("medir")
    }

    Grid {
        x: 15; y: 44
        columns: 2
        spacing: 6
        Repeater {
            model: panel.mezcla ? ["ia", "3d", "musica", "juegos"] : ["creacion", "render"]
            Boton {
                required property string modelData
                opcion: true
                marcado: panel.mezcla ? panel.tareas.includes(modelData) : panel.perfil === modelData
                text: ({ creacion: Estilo.t("Edición", "Edit"), render: "Render", ia: Estilo.t("IA", "AI"),
                    "3d": "3D", musica: Estilo.t("Música", "Music"), juegos: Estilo.t("Juegos", "Games") })[modelData]
                readonly property bool unica: panel.mezcla && marcado && panel.tareas.length === 1
                ayuda: unica ? Estilo.t("Elige otra tarea antes de quitar esta", "Pick a second task before removing this one")
                    : panel.mezcla ? Estilo.t("Incluir en el reparto automático", "Include in automatic balancing")
                    : modelData === "render" ? Estilo.t("Pausa actualizaciones y pide evitar la suspensión", "Pause updates and request that the system stay awake")
                    : Estilo.t("Preparar el equipo para editar en 3D", "Prepare the computer for 3D editing")
                enabled: !panel.esperando && !panel.guardando && (!panel.mezcla || (!!panel.informe && !unica))
                onClicked: panel.mezcla ? panel.pulsado("tarea:" + modelData) : panel.elegir(modelData)
            }
        }
    }

    component Leyenda: Escrito {
        x: 15
        width: 232
        color: "#E4EAF6"
        font.pixelSize: 12
        wrapMode: Text.WordWrap
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
        textFormat: Text.PlainText
        Accessible.role: Accessible.StaticText
        Accessible.name: text
    }

    // 3D. El reloj de la izquierda muestra la RAM disponible.
    Item {
        anchors.fill: parent
        visible: !panel.mezcla
        readonly property var gtt: Lecturas.medida(panel.datos.gtt_usada, panel.datos.gtt_total)
        id: taller
        readonly property var juegos: panel.datos.partidas || ({})
        Leyenda {
            y: 79; height: 37
            maximumLineCount: 2
            color: panel.datos.alerta ? "#FFD299" : "#D5DFEF"
            text: panel.esperando ? Estilo.t("Cambiando…", "Switching…")
                : panel.sinDatos ? Estilo.t("Sin datos. Vuelve a medir.", "No data. Measure again.")
                : panel.datos.alerta ? panel.precaucion
                : panel.perfil === "render" ? Estilo.t("Pausa las actualizaciones y evita la suspensión.", "Pauses updates and requests that the system stay awake.")
                : taller.juegos.gamemode > 0 ? Estilo.t("Prueba de juego · GameMode", "Playtest · GameMode")
                : taller.juegos.ajustadas > 0 ? Estilo.t("Prueba de juego · CPU ajustada", "Playtest · CPU adjusted")
                : Estilo.t("Edición a resolución nativa. Se conservan avisos y respaldos.", "Native resolution. Notifications and backups stay on.")
        }
        Leyenda {
            y: 116
            text: taller.gtt ? Estilo.t("GTT usada", "GTT used") + "   " + taller.gtt.cantidad.toFixed(1) + " / " + taller.gtt.total.toFixed(1) + " GiB"
                             : Estilo.t("GTT sin lectura", "GTT unavailable")
            font.weight: Font.Bold
        }
        Rectangle {
            x: 15; y: 137; width: 232; height: 5; radius: 2
            color: "#464D65"
            Rectangle {
                height: parent.height
                width: taller.gtt ? parent.width * taller.gtt.fraccion : 0
                radius: 2
                color: panel.datos.alerta ? "#FFD299" : panel.luz
            }
        }
        Grid {
            x: 15; y: 151
            columns: 2; spacing: 6
            Repeater {
                model: ["prisma", "engine", "godot", "blender"]
                Boton {
                    required property string modelData
                    height: 30
                    readonly property string nombre: modelData === "engine" && panel.datos.tipo_engine === "godot" ? "Godot 4.8"
                        : modelData.charAt(0).toUpperCase() + modelData.slice(1)
                    readonly property bool instalado: panel.datos[modelData] === true
                    readonly property bool propio: modelData === "prisma" || modelData === "engine"
                    text: panel.abriendo === modelData ? Estilo.t("Abriendo…", "Opening…")
                        : instalado ? Estilo.t("Abrir ", "Open ") + nombre : nombre + (propio ? "  +" : "  —")
                    ayuda: instalado ? "" : propio ? Estilo.t("Instalar o vincular", "Install or link") : Estilo.t("Aplicación no detectada", "Application not detected")
                    enabled: (instalado || propio) && !panel.esperando && !panel.abriendo
                    onClicked: panel.pulsado(instalado ? "3d:" + modelData : "creadores")
                }
            }
        }
        Boton {
            x: 15; y: 226; width: panel.hayRadeon ? 148 : 232; height: 26
            text: Estilo.t("Conectar proyecto", "Connect project")
            onClicked: panel.pulsado("creadores")
        }
        Boton {
            x: 169; y: 226
            width: 78; height: 26
            visible: panel.hayRadeon
            text: "Radeon"
            ayuda: Estilo.t("Abrir el monitor de la GPU", "Open the GPU monitor")
            onClicked: panel.pulsado("radeon")
        }
    }

    // Equilibrio. El servicio decide el perfil y explica el motivo en el idioma de la sesión.
    Item {
        anchors.fill: parent
        visible: panel.mezcla
        Leyenda {
            y: 123; height: 24
            color: panel.luz
            font.weight: Font.Bold
            font.pixelSize: 14
            maximumLineCount: 1
            text: panel.esperando || panel.guardando ? Estilo.t("Ajustando…", "Adjusting…")
                : panel.sinDatos ? Estilo.t("Sin datos", "No data") : panel.datos.perfil || "…"
        }
        Leyenda {
            y: 147; height: 51
            maximumLineCount: 3
            text: panel.sinDatos ? Estilo.t("Vuelve a medir para ver el reparto.", "Measure again to check resource sharing.") : panel.datos.motivo || ""
        }
        Rectangle { x: 15; y: 202; width: 232; height: 1; color: "#526383" }
        Leyenda {
            y: 208
            text: "GPU  " + (Number.isInteger(panel.datos.gpu) ? panel.datos.gpu + " %" : "—") + "     ·     "
                + Estilo.t("Grupos ajustados", "Groups adjusted") + "  " + (panel.informe ? panel.datos.ajustadas : "—")
        }
        Leyenda {
            y: 228; height: 24
            color: panel.datos.alerta ? "#FFD299" : "#BDF7EC"
            font.weight: Font.Bold
            text: !panel.informe ? "" : panel.datos.alerta ? panel.precaucion : panel.datos.grabando ? Estilo.t("Grabación en curso", "Recording in progress")
                : panel.tareas.length === 1 ? Estilo.t("Mantén al menos una tarea.", "Keep at least one task selected.") : Estilo.t("Ajuste automático", "Automatic balancing")
        }
    }
}
