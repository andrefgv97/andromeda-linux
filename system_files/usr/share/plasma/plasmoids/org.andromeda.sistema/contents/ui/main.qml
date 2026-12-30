/*
    Medidores del sistema de Andromeda: procesador, memoria y temperatura en agujas
    de consola de grabación. Sin sensor de temperatura (en una máquina virtual, por
    ejemplo), el tercer medidor muestra el disco. Descansan mientras andromeda-modo está activo.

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

    property int cpuValor: 0
    property int memoriaValor: 0
    property int temperaturaValor: 0
    property int discoValor: 0
    readonly property bool hayTemperatura: temperatura.status === Sensors.Sensor.Ready
        && Number(temperatura.value) > 0
    readonly property bool descansa: reposo.puesto
    onDescansaChanged: {
        if (descansa) {
            cpuValor = memoriaValor = temperaturaValor = discoValor = 0;
        }
    }

    Reposo { id: reposo }

    // Las tres agujas leen juntas, cada dos segundos: se mueven a la vez y descansan a la vez.
    Timer {
        interval: 2000
        repeat: true
        running: !raiz.descansa
        triggeredOnStart: true
        onTriggered: {
            raiz.cpuValor = Math.round(Number(cpu.value) || 0);
            raiz.memoriaValor = Math.round(Number(memoria.value) || 0);
            raiz.temperaturaValor = Math.round(Number(temperatura.value) || 0);
            raiz.discoValor = Math.round(Number(disco.value) || 0);
        }
    }

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "utilities-system-monitor"
    toolTipMainText: Estilo.t("Sistema", "System")
    toolTipSubText: descansa ? Estilo.t("En pausa mientras dura el modo", "Paused while the mode lasts") : "CPU " + cpuValor + " % · " + Estilo.t("Memoria", "Memory") + " " + memoriaValor + " %"

    Sensors.Sensor {
        id: cpu
        sensorId: "cpu/all/usage"
        enabled: !raiz.descansa
        updateRateLimit: 1000
    }

    Sensors.Sensor {
        id: memoria
        sensorId: "memory/physical/usedPercent"
        enabled: !raiz.descansa
        updateRateLimit: 2000
    }

    Sensors.Sensor {
        id: temperatura
        sensorId: "cpu/all/averageTemperature"
        enabled: !raiz.descansa
        updateRateLimit: 2000
    }

    Sensors.Sensor {
        id: disco
        sensorId: "disk/all/usedPercent"
        enabled: !raiz.descansa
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
                    text: raiz.descansa ? Estilo.t("Sistema · en pausa", "System · paused") : Estilo.t("Sistema", "System")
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
                        lectura: raiz.descansa ? "—" : raiz.cpuValor + " %"
                    }

                    Medidor {
                        Layout.fillWidth: true
                        enPlaca: true
                        nombre: Estilo.t("Memoria", "Memory")
                        valor: raiz.memoriaValor
                        lectura: raiz.descansa ? "—" : raiz.memoriaValor + " %"
                    }

                    Medidor {
                        Layout.fillWidth: true
                        enPlaca: true
                        nombre: raiz.hayTemperatura ? Estilo.t("Temp.", "Temp.") : Estilo.t("Disco", "Disk")
                        valor: raiz.hayTemperatura ? raiz.temperaturaValor : raiz.discoValor
                        lectura: raiz.descansa ? "—" : raiz.hayTemperatura ? raiz.temperaturaValor + " °C"
                                                                          : raiz.discoValor + " %"
                    }
                }
            }
        }
    }
}
