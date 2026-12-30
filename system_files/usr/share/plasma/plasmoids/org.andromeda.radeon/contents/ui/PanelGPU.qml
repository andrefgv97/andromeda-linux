/*
    Un registro de carga de 30 lecturas. Nunca activa perfiles ni lanza la prueba al abrir.
    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC
import org.andromeda.estilo
import "telemetria.js" as Telemetria

Rectangle {
    id: panel

    property var registro: ({datos: {}, carga: [], prueba: null, fallo: false})
    readonly property var datos: registro.datos
    readonly property var prueba: registro.prueba
    readonly property var controles: datos.controles || ({})
    readonly property string fecha: prueba && Number.isFinite(prueba.cuando)
        ? Qt.formatDateTime(new Date(1000 * prueba.cuando), "yyyy-MM-dd HH:mm") : ""
    readonly property bool compatible: datos.compatible === true
    property string trabajo: ""
    property string aviso: ""
    property var pendiente: null
    readonly property bool probando: trabajo === "probar"
    readonly property bool disponible: compatible && !pendiente && (trabajo === "" || trabajo === "estado")
    readonly property color cobre: "#ffb88b"
    readonly property color agua: "#89f6e0"
    readonly property color plata: "#c4c7d4"

    signal solicitar(var argumentos)

    function consultar(args) {
        if (args[0] === "estado") {
            if (trabajo) return;
        } else {
            if (!disponible) return;
            // Si el usuario pulsa mientras se refrescan los datos, conserva una sola petición.
            if (trabajo === "estado") {
                pendiente = args;
                return;
            }
        }
        trabajo = args[0];
        if (trabajo !== "estado") aviso = "";
        solicitar(args);
    }

    function recibir(accion, lectura) {
        if (trabajo !== accion) return;
        const previo = registro;
        registro = Telemetria.recibir(previo, lectura, accion);
        trabajo = "";
        if (registro.fallo || (lectura && lectura.error)) {
            aviso = (lectura && (lectura.texto || lectura.error)) || Estilo.t("Sin respuesta del monitor.", "Monitor unavailable.");
        } else if (accion !== "estado" || previo.fallo) {
            aviso = "";
        }
        if (pendiente) {
            const args = pendiente;
            pendiente = null;
            if (compatible && !lectura.error && datos.modelo === previo.datos.modelo && datos.cpu === previo.datos.cpu && datos.pci === previo.datos.pci)
                consultar(args);
        }
    }

    function ver(tecla) {
        if (!tecla.activeFocus) return;
        const distancia = tecla.mapToItem(contenido, 0, 0).y;
        if (distancia < cuerpo.contentY) cuerpo.contentY = distancia;
        if (distancia + tecla.height > cuerpo.contentY + cuerpo.height)
            cuerpo.contentY = distancia + tecla.height - cuerpo.height;
    }

    gradient: Gradient {
        GradientStop { position: 0; color: "#302433" }
        GradientStop { position: 0.22; color: "#191927" }
        GradientStop { position: 1; color: "#0d111d" }
    }

    component Linea: Text {
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        textFormat: Text.PlainText
        color: "#f3eff4"
        wrapMode: Text.Wrap
        font.family: Estilo.letra
        font.pixelSize: 14
        Accessible.role: Accessible.StaticText
        Accessible.name: text
    }

    component Dato: ColumnLayout {
        property string titulo: ""
        property string valor: ""
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        spacing: 4
        Linea {
            text: parent.titulo
            font.pixelSize: 13
            font.weight: Font.DemiBold
            color: panel.plata
        }
        Linea {
            text: parent.valor
            font.pixelSize: panel.width >= 780 ? 23 : 20
            font.weight: Font.DemiBold
            minimumPixelSize: 14
            fontSizeMode: Text.HorizontalFit
            maximumLineCount: 1
            color: panel.agua
        }
    }

    RowLayout {
        id: frente
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 20 }
        spacing: 14
        Image {
            source: "../../../../../icons/hicolor/scalable/apps/andromeda-radeon.svg"
            Layout.preferredWidth: 53
            Layout.preferredHeight: 53
            sourceSize: Qt.size(106, 106)
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 4
            Linea {
                text: panel.datos.modelo || Estilo.t("Rendimiento Radeon", "Radeon performance")
                font.pixelSize: 22
                font.weight: Font.Bold
                color: panel.cobre
            }
            Linea { text: panel.datos.cpu || Estilo.t("Monitor de GPU", "GPU monitor"); color: panel.plata }
        }
        Rectangle {
            implicitHeight: 32
            implicitWidth: rotulo.implicitWidth + 28
            radius: 6
            color: "#16151c"
            border.color: panel.datos.activo ? panel.agua : "#685866"
            Linea {
                id: rotulo
                anchors.centerIn: parent
                text: panel.probando ? Estilo.t("Midiendo…", "Measuring…")
                    : !panel.compatible ? Estilo.t("Lectura", "Monitor")
                    : panel.datos.activo ? Estilo.t("Perfil alto", "High profile")
                    : panel.datos.automatico ? Estilo.t("En espera", "Standby") : Estilo.t("De fábrica", "Default")
                color: panel.datos.activo ? panel.agua : panel.plata
                font.weight: Font.DemiBold
            }
        }
    }

    Flickable {
        id: cuerpo
        anchors { left: parent.left; right: parent.right; top: frente.bottom; bottom: parent.bottom; margins: 18 }
        clip: true
        contentWidth: width
        contentHeight: contenido.implicitHeight
        boundsBehavior: Flickable.StopAtBounds
        QQC.ScrollBar.vertical: QQC.ScrollBar {
            policy: cuerpo.contentHeight > cuerpo.height ? QQC.ScrollBar.AlwaysOn : QQC.ScrollBar.AlwaysOff
        }

        ColumnLayout {
            id: contenido
            width: Math.max(1, cuerpo.width - (cuerpo.contentHeight > cuerpo.height ? 16 : 0))
            spacing: 14

            Rectangle {
                Layout.fillWidth: true
                implicitHeight: instrumentos.implicitHeight + 28
                radius: 10
                color: "#080f19"
                border.color: "#414452"

                ColumnLayout {
                    id: instrumentos
                    anchors { top: parent.top; left: parent.left; right: parent.right; margins: 14 }
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 14
                        Dato {
                            Layout.preferredWidth: 90
                            titulo: Estilo.t("Uso de GPU", "GPU load")
                            valor: Telemetria.numero(Telemetria.muestra(panel.datos.uso), 0, " %")
                        }
                        Dato {
                            Layout.preferredWidth: 110
                            titulo: Estilo.t("Frecuencia", "Frequency")
                            valor: Telemetria.numero(panel.datos.mhz, 0, " MHz")
                        }
                        Dato {
                            Layout.preferredWidth: 102
                            titulo: Estilo.t("Temperatura", "Temperature")
                            valor: Telemetria.numero(panel.datos.temperatura, 1, " °C")
                        }
                        Dato {
                            Layout.preferredWidth: 184
                            titulo: Estilo.t("GTT usada / límite", "GTT used / limit")
                            valor: Telemetria.memoria(panel.datos.gtt_usada, panel.datos.gtt_total)
                        }
                    }

                    Canvas {
                        id: trazo
                        Layout.fillWidth: true
                        Layout.preferredHeight: panel.height < 540 ? 68 : 96
                        readonly property var carga: panel.registro.carga
                        onCargaChanged: requestPaint()
                        onWidthChanged: requestPaint()
                        onHeightChanged: requestPaint()
                        onPaint: {
                            const ctx = getContext("2d");
                            if (!ctx || width < 2 || height < 2) return;
                            ctx.clearRect(0, 0, width, height);
                            const alto = height - 6;
                            const paso = width / 30;
                            ctx.strokeStyle = "#263244";
                            ctx.lineWidth = 1;
                            ctx.beginPath();
                            for (let k = 0; k <= 4; ++k) {
                                const y = Math.floor(3 + k * alto / 4) + 0.5;
                                ctx.moveTo(0, y);
                                ctx.lineTo(width, y);
                            }
                            for (let j = 0; j <= 30; ++j) {
                                const x = Math.floor(j * paso) + 0.5;
                                ctx.moveTo(x, 3);
                                ctx.lineTo(x, height - 3);
                            }
                            ctx.stroke();
                            const relleno = ctx.createLinearGradient(0, 0, 0, height);
                            relleno.addColorStop(0, "#ffad78");
                            relleno.addColorStop(1, "#87324f");
                            for (let i = 0; i < carga.length; ++i) {
                                if (carga[i] === null) continue;
                                const x = (30 - carga.length + i) * paso + 2;
                                const h = alto * carga[i] / 100;
                                ctx.fillStyle = relleno;
                                ctx.fillRect(x, height - h - 3, paso - 4, h);
                                ctx.fillStyle = "#ffcc9f";
                                ctx.fillRect(x, height - h - 4, paso - 4, 2);
                            }
                        }
                    }
                    Linea {
                        color: panel.plata
                        font.pixelSize: 13
                        text: panel.probando ? Estilo.t("Lecturas en pausa durante la prueba.", "Readings paused during the test.")
                            : Estilo.t("Uso de GPU · 0 a 100 % · Últimas 30 lecturas cada 2 s · Un guion indica un dato ausente.",
                                       "GPU load · 0 to 100% · Last 30 readings every 2 s · A dash means data is missing.")
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 12
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4
                    Linea {
                        text: Estilo.t("Rendimiento automático", "Automatic performance")
                        font.pixelSize: 17
                        font.weight: Font.DemiBold
                    }
                    Linea {
                        color: panel.aviso ? panel.cobre : panel.agua
                        text: panel.aviso || panel.datos.motivo || (panel.trabajo === "estado" ? Estilo.t("Leyendo…", "Reading…") :
                            panel.compatible ? "" : Estilo.t("No hay una GPU compatible.", "No supported GPU detected."))
                    }
                }
                Boton {
                    texto: panel.datos.automatico ? Estilo.t("Desactivar", "Disable") : Estilo.t("Activar", "Enable")
                    descripcion: texto + " · " + Estilo.t("Rendimiento automático", "Automatic performance")
                    enabled: panel.disponible
                    opacity: enabled ? 1 : 0.55
                    implicitHeight: 38
                    letra: 14
                    onActiveFocusChanged: panel.ver(this)
                    onClicked: panel.consultar(["auto", panel.datos.automatico ? "off" : "on"])
                }
            }
            Linea {
                visible: panel.compatible
                color: panel.plata
                text: Estilo.t("Solicita el perfil alto con carga sostenida. Cede ante calor, batería, grabación y los modos Eco, Estudio o Escenario.",
                               "Requests the high profile under sustained load. Backs off for heat, battery, recording, Eco, Studio or Stage Mode.")
            }
            Linea {
                visible: panel.compatible && panel.controles.overdrive_visible === true
                color: panel.cobre
                text: Estilo.t("OverDrive · Solo lectura", "OverDrive · Read only")
                    + (panel.controles.rango_mhz ? "   ·   " + panel.controles.rango_mhz.join(" – ") + " MHz" : "")
                    + (panel.controles.dpm ? "   ·   DPM " + panel.controles.dpm : "")
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: "#494050" }
            RowLayout {
                Layout.fillWidth: true
                spacing: 14
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    Linea {
                        color: panel.cobre
                        font.pixelSize: 17
                        font.weight: Font.DemiBold
                        text: Estilo.t("Cálculo FP32 con Vulkan", "Vulkan FP32 compute")
                    }
                    Linea {
                        text: Estilo.t("Máximos teóricos en TFLOPS", "Theoretical peaks in TFLOPS")
                            + "   ·   " + Telemetria.numero(panel.datos.simple, 2) + Estilo.t(" simple", " single issue")
                            + "   ·   " + Telemetria.numero(panel.datos.doble, 2) + Estilo.t(" doble emisión", " dual issue")
                    }
                    Linea {
                        color: panel.probando || Telemetria.resultado(panel.prueba) ? panel.agua : panel.cobre
                        text: panel.probando ? Estilo.t("Midiendo la GPU…", "Measuring the GPU…")
                            : Telemetria.resultado(panel.prueba) ? (panel.fecha || Estilo.t("Última prueba", "Last run")) + "   ·   "
                                + Telemetria.numero(panel.prueba.tflops, 3, " TFLOPS") + "   ·   "
                                + Telemetria.numero(panel.prueba.mediana_ms, 2, " ms") + Estilo.t(" de mediana", " median")
                            : (panel.prueba && panel.prueba.error) || Estilo.t("Sin medición válida", "No valid measurement")
                    }
                }
                Boton {
                    texto: panel.probando ? Estilo.t("En curso…", "Running…") : Estilo.t("Medir con Vulkan", "Run Vulkan test")
                    implicitHeight: 42
                    letra: 14
                    destacado: true
                    enabled: panel.disponible
                    opacity: enabled ? 1 : 0.55
                    onActiveFocusChanged: panel.ver(this)
                    onClicked: panel.consultar(["probar"])
                }
            }
            Linea {
                color: panel.plata
                text: Estilo.t("La prueba carga la GPU y puede elevar la temperatura. Mide operaciones por segundo. Los FPS de cada juego dependen también de la memoria, la resolución y la CPU.",
                               "The test loads the GPU and may increase its temperature. It measures operations per second. Game FPS also depend on memory, resolution and CPU.")
            }
            Linea {
                visible: panel.compatible
                color: panel.plata
                text: Estilo.t("Para elegir la Radeon al abrir una app, usa «andromeda gpu 3d -- programa» en la terminal. Cambia 3d por juegos o ia según la tarea.",
                               "To choose the Radeon for an app, run “andromeda gpu 3d -- program” in a terminal. Replace 3d with games or ai for games or AI.")
            }
        }
    }
}
