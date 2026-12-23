/*
    Medidores del sistema de Andromeda: procesador, memoria y temperatura en agujas
    de consola de grabación. Sin sensor de temperatura (en una máquina virtual, por
    ejemplo), el tercer medidor muestra el disco.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.ksysguard.sensors as Sensors
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    readonly property real cpuValor: Number(cpu.value) || 0
    readonly property real memoriaValor: Number(memoria.value) || 0
    readonly property bool hayTemperatura: temperatura.status === Sensors.Sensor.Ready
        && Number(temperatura.value) > 0
    readonly property real temperaturaValor: Number(temperatura.value) || 0
    readonly property real discoValor: Number(disco.value) || 0

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "utilities-system-monitor"
    toolTipMainText: Estilo.t("Sistema", "System")
    toolTipSubText: "CPU " + Math.round(cpuValor) + " % · " + Estilo.t("Memoria", "Memory") + " " + Math.round(memoriaValor) + " %"

    Sensors.Sensor {
        id: cpu
        sensorId: "cpu/all/usage"
        updateRateLimit: 700
    }

    Sensors.Sensor {
        id: memoria
        sensorId: "memory/physical/usedPercent"
        updateRateLimit: 1500
    }

    Sensors.Sensor {
        id: temperatura
        sensorId: "cpu/all/averageTemperature"
        updateRateLimit: 2000
    }

    Sensors.Sensor {
        id: disco
        sensorId: "disk/all/usedPercent"
        updateRateLimit: 10000
    }

    fullRepresentation: Item {
        Layout.preferredWidth: 384
        Layout.preferredHeight: 182
        Layout.minimumWidth: 340
        Layout.minimumHeight: 170

        Tarjeta {
            anchors.fill: parent
            anchors.margins: 12
            anchors.bottomMargin: 18
            relleno: 14
            placa: true

            ColumnLayout {
                anchors.fill: parent
                spacing: 8

                Etiqueta {
                    enPlaca: true
                    text: Estilo.t("Sistema", "System")
                }

                RowLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    spacing: 10

                    Medidor {
                        Layout.fillWidth: true
                        enPlaca: true
                        nombre: "CPU"
                        valor: raiz.cpuValor
                        lectura: Math.round(raiz.cpuValor) + " %"
                    }

                    Medidor {
                        Layout.fillWidth: true
                        enPlaca: true
                        nombre: Estilo.t("Memoria", "Memory")
                        valor: raiz.memoriaValor
                        lectura: Math.round(raiz.memoriaValor) + " %"
                    }

                    Medidor {
                        Layout.fillWidth: true
                        enPlaca: true
                        nombre: raiz.hayTemperatura ? Estilo.t("Temp.", "Temp.") : Estilo.t("Disco", "Disk")
                        valor: raiz.hayTemperatura ? raiz.temperaturaValor : raiz.discoValor
                        lectura: raiz.hayTemperatura ? Math.round(raiz.temperaturaValor) + " °C"
                                                     : Math.round(raiz.discoValor) + " %"
                    }
                }
            }
        }
    }
}
